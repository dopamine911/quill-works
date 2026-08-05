#!/usr/bin/env bash
# quill-works — session launcher
#
# Two ways to use it, both supported:
#   ./command.sh                 run it — starts a session straight away
#   source command.sh            define claude-crafted / claude-bridge in this shell
#
# Put the source line in ~/.bashrc to get the functions in every shell:
#   source ~/work/quill-works/system-prompt/command.sh
#
# WHY A MENU RUNS BEFORE claude STARTS
# Experiment 001 F1: the agent was given "please see issue 70", inferred a finish line, and propagated it
# to two subagents as "I'm planning work on issue #70". A prompt rule cannot fix that — "never infer a
# target" requires noticing an absence, and nothing in the input announces one. Selecting the mode and
# target in bash removes the judgement from the model entirely: there is no agent present yet to skip the
# menu, reinterpret it, or convert it into a task.
#
# WHY THE TARGET GOES IN THE INITIAL PROMPT, NOT THE SYSTEM PROMPT
# The system prompt is re-sent every turn at full fidelity — correct while the target is accurate, and the
# strongest possible attractor for the wrong thing once it is stale. 001's target moved five times
# legitimately. In the initial prompt it lives in message history, so later human messages naturally
# outrank it. The cost is that it decays; that is the trade taken deliberately.

# ── configuration ────────────────────────────────────────────────────────────────────────────────────
QUILL_ROOT="${QUILL_ROOT:-$HOME/work/quill-works}"

# QUILL_EXPERIMENT is deliberately NOT defaulted here. Left unset, the launcher asks which experiment to
# run; set explicitly it skips the picker, which is what repeat runs and scripts want:
#   QUILL_EXPERIMENT=002 claude-crafted
#
# A new prompt means a NEW DIRECTORY, never an edit to an existing one — the launcher reads the
# experiment's own frozen prompt.md, or the independent variable changes under its own results. Ratchet
# item 1 from 001.

# The menu emits plain text by default. The mode skills (/think, /understand, …) do not exist yet, and an
# unknown slash command may error on the first turn. Set to 1 once they land — and note that whether a
# POSITIONAL prompt gets slash-command expansion at all is still unverified (test: claude "/find-skills").
QUILL_USE_SKILLS="${QUILL_USE_SKILLS:-0}"

# ── modes ────────────────────────────────────────────────────────────────────────────────────────────
# label|skill|note shown under the prompt
#
# "think — no deliverable" exists because 001's most valuable stretch was that mode and the agent
# converted it into a scorecard, then a ticket, then a plan — three times — because the mode had no name.
_quill_modes=(
  "think|think|no deliverable — explore, argue, decide nothing gets built"
  "understand|understand|read and explain; no changes"
  "implement|implement|build a specific, named thing"
  "review|review|audit a diff, PR, or claim"
  "fix|fix|one defect, already identified"
  "other|other|describe it yourself"
)

_quill_labels() { printf '%s\n' "${_quill_modes[@]}" | cut -d'|' -f1; }
_quill_field() { printf '%s\n' "${_quill_modes[@]}" | awk -F'|' -v want="$1" -v f="$2" '$1==want{print $f}'; }

# ── experiments ──────────────────────────────────────────────────────────────────────────────────────
# Discovered from disk rather than listed here, so creating a directory is the whole registration step.
# Only directories with a readable prompt.md qualify — a half-made experiment cannot be launched by
# accident. Shows line count and whether results.md is still empty, because an empty one is the run in
# flight and that is usually the one you want.
_quill_experiment_rows() {
  local dir name lines results
  for dir in "$QUILL_ROOT"/system-prompt/experiments/*/; do
    [[ -r "$dir/prompt.md" ]] || continue
    name=$(basename "$dir")
    lines=$(wc -l <"$dir/prompt.md" | tr -d ' ')
    # Three states, not two. A pre-registered results.md is non-empty but its run has NOT happened, so an
    # -s test alone reports "results written" for an experiment that is actually the one you want to launch —
    # the exact confusion this column exists to prevent. 004 surfaced it.
    if [[ ! -s "$dir/results.md" ]]; then
      results="results EMPTY"
    elif grep -qi 'Status:.*pre-registered' "$dir/results.md"; then
      results="PRE-REGISTERED — not yet run"
    else
      results="results written"
    fi
    printf '%s  ·  %s lines  ·  %s\n' "$name" "$lines" "$results"
  done
}

# The active experiment persists between invocations, so it behaves like a setting rather than a question
# asked on every launch. Precedence: QUILL_EXPERIMENT env var > this file > ask once and record.
# Machine-local — belongs in .gitignore.
_quill_state_file() { printf '%s\n' "$QUILL_ROOT/system-prompt/.active-experiment"; }

# Echoes the active experiment, or nothing. A recorded value whose directory has since gone is ignored
# rather than trusted, so a rename cannot silently point a run at a prompt that no longer exists.
_quill_active_experiment() {
  local recorded
  if [[ -n "${QUILL_EXPERIMENT:-}" ]]; then
    printf '%s\n' "$QUILL_EXPERIMENT"
    return 0
  fi
  recorded=$(cat "$(_quill_state_file)" 2>/dev/null)
  if [[ -n "$recorded" && -r "$QUILL_ROOT/system-prompt/experiments/$recorded/prompt.md" ]]; then
    printf '%s\n' "$recorded"
  fi
}

# Asks which experiment to use and records it. Returns the name on stdout.
_quill_choose_experiment() {
  local rows count chosen
  rows=$(_quill_experiment_rows)
  if [[ -z "$rows" ]]; then
    printf 'quill: no experiment with a readable prompt.md under %s/system-prompt/experiments/\n' \
      "$QUILL_ROOT" >&2
    return 1
  fi

  count=$(printf '%s\n' "$rows" | wc -l | tr -d ' ')
  if command -v gum >/dev/null 2>&1; then
    chosen=$(printf '%s\n' "$rows" | gum choose --header "Experiment ($count available):") || return 1
  else
    local PS3=$'\n> ' pick
    printf 'Experiment (%s available):\n' "$count" >&2
    select pick in $(printf '%s\n' "$rows" | awk '{print $1}'); do [[ -n "$pick" ]] && chosen="$pick" && break; done
  fi

  [[ -z "$chosen" ]] && return 1
  chosen="${chosen%% *}"
  printf '%s\n' "$chosen" >"$(_quill_state_file)"
  printf '%s\n' "$chosen"
}

# What the launchers call: use the active experiment, or ask once and remember.
_quill_resolve_experiment() {
  local active
  active=$(_quill_active_experiment)
  if [[ -n "$active" ]]; then
    printf '%s\n' "$active"
    return 0
  fi
  _quill_choose_experiment
}

# ── launcher ─────────────────────────────────────────────────────────────────────────────────────────
claude-crafted() {
  local experiment experiment_dir prompt_file mode skill target initial_prompt

  experiment=$(_quill_resolve_experiment) || return 1
  experiment_dir="$QUILL_ROOT/system-prompt/experiments/$experiment"
  prompt_file="$experiment_dir/prompt.md"

  # Fail loudly rather than fall back. If --system-prompt-file silently ignores a missing path, the session
  # runs on the DEFAULT prompt while its results get attributed to the experiment — which would invalidate
  # the run without anyone noticing. That behaviour is untested, so this guard is the cheap insurance.
  if [[ ! -r "$prompt_file" ]]; then
    printf 'quill: prompt not readable: %s\n' "$prompt_file" >&2
    return 1
  fi

  if command -v gum >/dev/null 2>&1; then
    gum style --border rounded --padding "0 1" --border-foreground 212 \
      "quill-works · experiment $experiment" "$(basename "$prompt_file") · $(wc -l <"$prompt_file" | tr -d ' ') lines"
    mode=$(_quill_labels | gum choose --header "Session mode:") || return 1
    [[ -z "$mode" ]] && return 1
    gum style --faint "$(_quill_field "$mode" 3)"
    target=$(gum input --header "Finish line (one line):" \
                       --placeholder "what does done look like?" --width 90) || return 1
  else
    # gum absent — bash builtin, no dependency. Same output, uglier.
    printf 'quill-works · experiment %s\n' "$experiment"
    local PS3=$'\n> '
    select mode in $(_quill_labels); do [[ -n "$mode" ]] && break; done
    read -rp "Finish line (one line): " target
  fi

  # An empty target is the state the menu exists to prevent, so refuse rather than launch without one.
  if [[ -z "${target// /}" ]]; then
    printf 'quill: no finish line given — that is the one thing this menu is for.\n' >&2
    return 1
  fi

  skill=$(_quill_field "$mode" 2)
  if [[ "$QUILL_USE_SKILLS" == "1" ]]; then
    initial_prompt="/$skill $target"
  else
    initial_prompt="Mode: $mode — $(_quill_field "$mode" 3)
Finish line: $target"
  fi

  # Provenance for results.md. Session id is not known until after launch, so this records the intent;
  # the log supplies the rest.
  #
  # The canary is extracted from the prompt rather than configured separately, so the two cannot drift: the
  # token recorded here is by construction the token the agent was actually given. Attribution then needs no
  # cooperation from the agent — see experiments/ATTRIBUTION.md. Empty for 001-003, which predate the scheme
  # and can never be retrofitted because a frozen prompt is not edited.
  local canary
  canary=$(grep -oE 'QW-[0-9]{3}-[0-9a-f]{6}' "$prompt_file" | head -1)
  printf '%s\t%s\t%s\t%s\t%s\n' "$(date -Is)" "$experiment" "$mode" "$target" "$canary" \
    >>"$experiment_dir/launches.tsv"

  if [[ -n "$canary" ]]; then
    printf 'quill: canary %s — after the run: python3 tools/session-timeline.py --canary %s <log>\n' \
      "$canary" "$canary" >&2
  else
    printf 'quill: no canary in %s — this run will NOT be attributable. See experiments/ATTRIBUTION.md\n' \
      "$prompt_file" >&2
  fi

  # --permission-mode plan is the structural brake: edits are blocked until ExitPlanMode is approved.
  # Deliberately explicit even though settings.json already defaults to plan, so the launcher states its
  # own contract and survives that default changing.
  #
  # It was briefly suspected of voiding experiment 003, whose supplied prompt did not take effect, on the
  # theory that plan mode substitutes its own system prompt and restores the DEFAULT on exit. REFUTED for
  # the launch case by probe: a throwaway prompt file instructing a canary token emitted that token both
  # with and without this flag. Entering and exiting plan mode MID-session is still untested — `-p` cannot
  # exercise it — so the flag stays until there is a reason, not a suspicion, to remove it.
  #
  # --setting-sources project excludes USER-level settings, which is where plugins and their skills are
  # enabled. 003's agent reported "~200 agent types, 40+ plugin skills, none of it relevant" as decision
  # noise, plus a mid-session mutation of the skills list — an uncontrolled variable in a prompt experiment.
  # Measured, not assumed: with this flag "is a skill named fallow available to you" flips YES -> NO, while
  # the project's own CLAUDE.md survives (an ADR-0001 probe still answers YES).
  #
  # What it does NOT do, also measured: the user-level ~/.claude/CLAUDE.md survives — an "Iron sharpens
  # iron" probe answers YES with the flag set. Memory files load by a different mechanism than settings.
  # Removing that layer too needs CLAUDE_CONFIG_DIR pointed elsewhere, which relocates auth as well: a
  # fresh directory lands on "Not logged in · Please run /login". Not adopted here for that reason.
  #
  # The role sessions below take the same flag.
  #
  # No --tools list yet: all tools for now, and the canonical tool-name strings that flag expects are
  # unverified — guessing them would silently narrow capability. When "think" should be read-only, that
  # belongs here rather than in a skill, because skill-level disallowed-tools clears on the next message.
  claude --system-prompt-file "$prompt_file" \
         --permission-mode plan \
         --setting-sources project \
         "$@" \
         "$initial_prompt"
}

# ── role sessions ────────────────────────────────────────────────────────────────────────────────────
# THE DIFFERENCE BETWEEN A RUN AND A ROLE SESSION
# claude-crafted above starts a MEASURED run: an experiment prompt replaces the system prompt, and the run's
# log is scored against that experiment's predictions. A role session is not measured. It does work ON the
# corpus rather than producing an entry in it.
#
# So a role does NOT load an experiment prompt. Layering a role onto a frozen experiment prompt would change
# the independent variable that experiment's predictions were written against, and the resulting session would
# be neither a clean run nor a clean role session. Roles append to the DEFAULT prompt instead.
#
# WHY --append-system-prompt-file RATHER THAN cat
# An earlier version composed with `cat` because whether --append-system-prompt works alongside a REPLACED
# system prompt was unverified. It is verified now: a probe giving the base file and the append each their own
# distinctive token emitted both. Appending keeps the two files separate, so each keeps its own checksum and a
# reader can diff either one. Concatenation fuses them into a string that describes neither.
_quill_role_session() {
  local role_name role_file
  role_name="$1"; shift
  role_file="$QUILL_ROOT/system-prompt/roles/${role_name}-role.md"

  if [[ ! -r "$role_file" ]]; then
    printf 'quill: %s does not exist yet.\n' "$role_file" >&2
    return 1
  fi

  printf 'quill: %s role · %s lines · not a measured run\n' \
    "$role_name" "$(wc -l <"$role_file" | tr -d ' ')" >&2

  # --permission-mode plan is doing real work here, not ceremony. Both roles forbid acting before being
  # asked; plan mode is the structural version of that rule, since edits stay blocked until approved.
  claude --append-system-prompt-file "$role_file" \
         --permission-mode plan \
         --setting-sources project \
         "$@"
}

# Operator session: curating the corpus — writing up runs, building tooling, correcting the record.
claude-operator() { _quill_role_session operator "$@"; }

# Bridge session: reviewing work someone else did and holding the finish line.
claude-bridge() { _quill_role_session bridge "$@"; }

# Superseded bridge launcher, kept for one release so the behaviour change is visible rather than silent:
# it loaded an experiment prompt and fused it with the role via cat. See the comment above for why both
# are wrong.

# ── main menu ────────────────────────────────────────────────────────────────────────────────────────
# One entry point. The active experiment is shown at the top of every screen, because which prompt
# produced a run is the fact most worth not assuming.
# A role whose file is missing is shown as unavailable rather than hidden, so the menu lists every session
# type this project has and says which are ready. A hidden option looks like an option that was never designed.
_quill_role_label() {
  local role_name="$1" display="$2"
  if [[ -r "$QUILL_ROOT/system-prompt/roles/${role_name}-role.md" ]]; then
    printf '%s\n' "$display"
  else
    printf '%s  (unavailable — needs roles/%s-role.md)\n' "$display" "$role_name"
  fi
}

quill() {
  local active operator_label bridge_label choice

  while true; do
    active=$(_quill_active_experiment)
    [[ -z "$active" ]] && active="(none set)"

    operator_label=$(_quill_role_label operator "operator session  ·  curate the corpus")
    bridge_label=$(_quill_role_label bridge "bridge session    ·  review someone else's work")

    if command -v gum >/dev/null 2>&1; then
      gum style --border rounded --padding "0 1" --border-foreground 212 \
        "quill-works" "experiment: $active"
      choice=$(printf '%s\n' "start session     ·  a MEASURED experiment run" \
                              "$operator_label" "$bridge_label" "set experiment" "quit" \
               | gum choose --header "") || return 0
    else
      printf '\nquill-works · experiment: %s\n' "$active"
      local PS3=$'\n> '
      select choice in "start session     ·  a MEASURED experiment run" \
                       "$operator_label" "$bridge_label" "set experiment" "quit"; do
        [[ -n "$choice" ]] && break
      done
    fi

    # Matched on prefix so the descriptive suffixes in the labels do not have to be repeated here.
    # Unavailable entries are matched BEFORE their available counterparts, or the wildcard would swallow them.
    case "$choice" in
      start*)                     claude-crafted "$@"; return $? ;;
      operator*unavailable*|bridge*unavailable*)
        printf 'quill: that role has no prompt file yet — create it under %s/system-prompt/roles/\n' \
          "$QUILL_ROOT" >&2 ;;
      operator*)                  claude-operator "$@"; return $? ;;
      bridge*)                    claude-bridge "$@"; return $? ;;
      "set experiment")           _quill_choose_experiment >/dev/null || true ;;
      quit|"")           return 0 ;;
      # Anything unrecognised exits rather than redisplaying. A menu that loops on input it cannot match
      # is unquittable, which is worse than being wrong once.
      *)                 printf 'quill: unrecognised choice: %s\n' "$choice" >&2; return 1 ;;
    esac
  done
}

# ── run directly, or source for the functions ────────────────────────────────────────────────────────
# Executing this file used to define the functions in a subshell and exit silently, which looks identical
# to a broken script. Run it and you get the menu; source it and you get the functions.
if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  quill "$@"
fi
