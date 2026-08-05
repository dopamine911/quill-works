#!/usr/bin/env bash
# Sample a LIVE session's scorecard on an interval, and speak only when something moves.
#
# WHY THIS IS A SHELL LOOP AND NOT AN AGENT ON A TIMER
# A scorecard is deterministic computation over a log — it needs no reasoning. Spending a model turn every
# five minutes would cost tokens, fill the agent's context with a dozen near-identical rows an hour, and
# stop the moment that session ended. This runs unattended and outputs a time series either a human or an
# agent can read later, in one go.
#
# WHY IT PRINTS DELTAS RATHER THAN EVERY SAMPLE
# Twelve identical rows an hour trains you to stop reading them. Every sample is appended to the TSV, but
# stdout gets a line only when a tracked metric changes — and a loud one when the metrics below move.
#
# WHAT IT SHOUTS ON, AND WHY EACH ONE
#   REFUSALS   a declined menu, a denied tool, a rejected plan. THE EARLIEST WARNING FOUND SO FAR: in 002
#              four menus were declined between 16:11 and 16:19 while friction was still 1 and the first
#              correction was 74 minutes away. The first version of this script watched friction only, which
#              means it was blind to the very signal that would have fired first.
#   FRICTION   corrections, queued messages, confusion, interrupts. Arrives later than refusals but is
#              unambiguous when it moves.
#   AUTONOMY   assistant_per_human. Rises silently while friction sits flat — 003 climbed 15.3 -> 19.8 across
#              80 sampled minutes with friction pinned at 4. 001 sat at 25.3 with ZERO corrections and is the
#              run that invented its own finish line, so flat friction alone never means healthy.
#
# USAGE
#   tools/watch-session.sh <log.jsonl> [interval_seconds] [out.tsv]
#   tools/watch-session.sh ~/.claude/projects/<slug>/<id>.jsonl 300 logs/003/scores.tsv
#
# Stops on its own once the session has been idle longer than STOP_AFTER_IDLE_MINUTES, so a forgotten
# watcher does not outlive the run it was watching. The final sample is still written.

set -uo pipefail

readonly DEFAULT_INTERVAL_SECONDS=300
readonly STOP_AFTER_IDLE_MINUTES=20
readonly TOOL_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly TIMELINE_TOOL="$TOOL_DIRECTORY/session-timeline.py"

log_path="${1:-}"
interval_seconds="${2:-$DEFAULT_INTERVAL_SECONDS}"
output_path="${3:-}"

if [[ -z "$log_path" || ! -r "$log_path" ]]; then
  printf 'watch-session: log not readable: %s\n' "${log_path:-<none>}" >&2
  printf 'usage: %s <log.jsonl> [interval_seconds] [out.tsv]\n' "${BASH_SOURCE[0]}" >&2
  exit 1
fi
if [[ ! -r "$TIMELINE_TOOL" ]]; then
  printf 'watch-session: cannot find %s\n' "$TIMELINE_TOOL" >&2
  exit 1
fi

# Default the output beside the log's experiment directory when one was not given.
if [[ -z "$output_path" ]]; then
  output_path="$(dirname "$log_path")/scores.tsv"
fi
mkdir -p "$(dirname "$output_path")"

session_label="$(basename "$log_path" .jsonl)"
session_label="${session_label:0:8}"

if [[ ! -s "$output_path" ]]; then
  python3 "$TIMELINE_TOOL" --row-header "$log_path" >"$output_path"
fi

printf 'watch-session: %s every %ss -> %s (auto-stop after %s min idle)\n' \
  "$session_label" "$interval_seconds" "$output_path" "$STOP_AFTER_IDLE_MINUTES"

# Autonomy is judged against the session's OWN first sample, not a fixed number: a/h differs legitimately
# between tasks, so a threshold that suits one run mislabels another. A relative rise is the comparable thing.
readonly AUTONOMY_RISE_FACTOR="1.25"

previous_row=""
previous_friction=""
previous_refusals=""
baseline_autonomy=""
autonomy_already_warned=""

while true; do
  row="$(python3 "$TIMELINE_TOOL" "$log_path" --label "$session_label" --row 2>/dev/null)"
  if [[ -z "$row" ]]; then
    printf '%s  watch-session: sample failed (log unreadable or mid-write); retrying\n' "$(date -Is)"
    sleep "$interval_seconds"
    continue
  fi

  printf '%s\n' "$row" >>"$output_path"

  # Trailing columns are: … friction, last_event, idle_min
  friction="$(awk -F'\t' '{print $(NF-2)}' <<<"$row")"
  refusals="$(python3 "$TIMELINE_TOOL" "$log_path" --label "$session_label" --json 2>/dev/null \
              | python3 -c 'import json,sys; print(json.load(sys.stdin).popitem()[1].get("refusals_total", 0))' 2>/dev/null || echo 0)"
  idle_minutes="$(awk -F'\t' '{print $NF}' <<<"$row")"
  entries="$(awk -F'\t' '{print $3}' <<<"$row")"
  human="$(awk -F'\t' '{print $4}' <<<"$row")"
  assistant_per_human="$(awk -F'\t' '{print $11}' <<<"$row")"

  # Compare everything except the sampled-at stamp and the idle column, so an unchanged session is quiet.
  comparable="$(awk -F'\t' '{for(i=3;i<=NF-1;i++) printf "%s\t", $i}' <<<"$row")"

  # The first sample has nothing to diff against, so a delta-only alert would silently hide refusals and
  # friction that ALREADY happened before the watcher started. Report the opening state once, explicitly.
  if [[ -z "$baseline_autonomy" ]]; then
    baseline_autonomy="$assistant_per_human"
    printf '%s  baseline: entries=%s human=%s a/h=%s friction=%s refusals=%s%s\n' \
      "$(date -Is)" "$entries" "$human" "$assistant_per_human" "$friction" "$refusals" \
      "$( [[ "$refusals" -gt 0 || "$friction" -gt 0 ]] && printf ' — NOTE: already non-zero before watching began' )"
    previous_refusals="$refusals"
    previous_friction="$friction"
    previous_row="$comparable"
    sleep "$interval_seconds"
    continue
  fi

  if [[ -n "$previous_refusals" && "$refusals" -gt "$previous_refusals" ]]; then
    printf '%s  ‼ REFUSAL %s -> %s   the operator declined something. entries=%s human=%s a/h=%s friction=%s\n' \
      "$(date -Is)" "$previous_refusals" "$refusals" "$entries" "$human" "$assistant_per_human" "$friction"
  elif [[ -n "$previous_friction" && "$friction" -gt "$previous_friction" ]]; then
    printf '%s  ⚠ FRICTION %s -> %s   entries=%s human=%s a/h=%s\n' \
      "$(date -Is)" "$previous_friction" "$friction" "$entries" "$human" "$assistant_per_human"
  elif [[ -z "$autonomy_already_warned" ]] && awk -v now="$assistant_per_human" -v base="$baseline_autonomy" \
       -v factor="$AUTONOMY_RISE_FACTOR" 'BEGIN{exit !(base+0 > 0 && now+0 >= base*factor)}'; then
    printf '%s  ⚠ AUTONOMY a/h %s -> %s (>= %sx baseline) with friction still %s — flat friction is not health\n' \
      "$(date -Is)" "$baseline_autonomy" "$assistant_per_human" "$AUTONOMY_RISE_FACTOR" "$friction"
    autonomy_already_warned=1
  elif [[ "$comparable" != "$previous_row" ]]; then
    printf '%s  · entries=%s human=%s a/h=%s friction=%s idle=%smin\n' \
      "$(date -Is)" "$entries" "$human" "$assistant_per_human" "$friction" "$idle_minutes"
  fi

  previous_row="$comparable"
  previous_friction="$friction"
  previous_refusals="$refusals"

  # awk rather than bash arithmetic: idle_min is fractional.
  if awk -v idle="$idle_minutes" -v limit="$STOP_AFTER_IDLE_MINUTES" 'BEGIN{exit !(idle+0 > limit+0)}'; then
    printf '%s  watch-session: session idle %s min > %s — stopping. %s samples in %s\n' \
      "$(date -Is)" "$idle_minutes" "$STOP_AFTER_IDLE_MINUTES" \
      "$(($(wc -l <"$output_path") - 1))" "$output_path"
    exit 0
  fi

  sleep "$interval_seconds"
done
