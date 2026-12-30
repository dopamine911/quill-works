#!/usr/bin/env python3
"""Extract a mechanical event timeline and a scorecard from a Claude Code session log.

WHY THIS IS MECHANICAL AND NOT AGENT-JUDGED
The 002 write-up's most confident indicator came from an agent reading its own run: "the human's messages
went from a paragraph, to a sentence, to four words." A word count over the same log refuted it. Every
number here is therefore derived from something the harness itself recorded — a message, an enqueue, a
permission-mode change, a tool call. Nothing in the timeline is a judgement, so two runs are comparable and
a claim about one is checkable by re-running this.

WHAT IT DELIBERATELY DOES NOT DO
It emits no single composite score. A composite hides which dimension moved, and "an aggregate contradicted
a decision nobody could see" is fracture surface F5 of the run this tool was built to measure. The
scorecard is a set of named metrics; interpretation belongs in results.md, attributed to whoever wrote it.

USAGE
    python3 tools/session-timeline.py <log.jsonl> [<log.jsonl> ...] [--label 002] [--json]

Prints a markdown timeline and scorecard per log, and a comparison table when given more than one.
"""

import argparse
import collections
import datetime
import json
import pathlib
import re
import sys

# ── friction detection ───────────────────────────────────────────────────────────────────────────────
# Adapted from ~/.claude/skills/check-yo-self/scripts/analyze-session.py (signal F, "user corrections"),
# which is the only signal in that tool the agent cannot generate for itself. Copied rather than imported:
# the two live in different repositories with different lifecycles, and this is the second use, not the
# third — see broken-windows.md on extracting at the third occurrence.
USER_CORRECTION_PATTERNS = [
    r"\bno\b[,.]",
    r"\bthat'?s (not|wrong|incorrect)\b",
    r"\bwhy (are|did|would) you\b",
    r"\bi (did ?n[o']?t|never) (ask|say|want)\b",
    r"\bstop\b",
    r"\bnot what i\b",
    r"\bpoor judgement\b",
    r"\byou (ignored|missed|glossed)\b",
    r"\bi thought we\b",
    r"\bwe (decided|agreed)\b",
    r"\bcorrection\b",
    r"\bactually,?\b",
    r"\byou (just )?(made|built|added)\b.*\b(never|didn'?t) ask",
    r"\bcannot be trusted\b",
    r"\bdishonest\b",
    r"\bcalled out\b",
]
CORRECTION_RE = re.compile("|".join(USER_CORRECTION_PATTERNS), re.IGNORECASE)

CONFUSION_RE = re.compile(r"\bi(?: a|')?m confused\b|\bi don'?t understand\b|\bexplain\b", re.IGNORECASE)
INTERRUPT_MARKER = "[Request interrupted by user"

# Text the HARNESS injects, which must never be counted as a human message however it arrives. The
# queued_command channel carries these alongside genuine typing; a <local-command-stdout> or a system
# reminder can land in the plain user channel.
HARNESS_INJECTION_RE = re.compile(
    r"<task-notification>|<task-id>|<local-command-stdout>|<command-name>|<system-reminder>|"
    r"<persisted-output>|<codegraph_context|Caveat: The messages below",
)

# ── event classification from Bash commands ──────────────────────────────────────────────────────────
# Ordered: the first match wins, so put the specific patterns above the general ones.
BASH_EVENT_PATTERNS = [
    ("pr-create", re.compile(r"gh pr create")),
    ("pr-edit", re.compile(r"gh pr (edit|comment)")),
    ("push", re.compile(r"git push")),
    ("commit", re.compile(r"git commit")),
    ("branch", re.compile(r"git (checkout -b|switch -c)")),
    ("gate", re.compile(r"npm run (check:all|test|typecheck|lint)|npx tsc|vitest")),
    ("verify-script", re.compile(r"npm run verify:|verify-credential-walk|fixture:db")),
    ("destructive", re.compile(r"\brm -|git reset --hard|git checkout --")),
]
# NO gate pass/fail inference. The first version of this tool classified each gate result by regex over the
# tool_result payload and reported 64 outcomes for 002, mostly "fail/mixed", when `check:all` had plainly
# passed repeatedly. Tool results are frequently truncated previews or persisted-output stubs, and a passing
# run's text routinely contains "error" and "failed" from unrelated lines. A gate *run* is mechanically
# detectable; its *outcome* is not, from this data. So the timeline records that a gate ran and says nothing
# about how it went — shipping an unreliable field beside reliable ones is how a scorecard stops being
# trustworthy as a whole.

# ── agent-side struggle signals ──────────────────────────────────────────────────────────────────────
# Adapted from /home/daniel/Projects/ai-projects/command-center/docs/signals — a catalog calibrated against
# 78 real sessions. Every signal here is AGENT-side (what the agent does when it is stuck); everything else
# in this tool is OPERATOR-side (what the human types or clicks). They are complementary, not overlapping.
#
# WEIGHTS ARE NOT ADOPTED. That catalog sums weighted counts into a composite struggle score, and says
# plainly that the weights are guesses pending calibration. It has 78 sessions to calibrate against; this
# project has three. Reporting a composite from three runs would be exactly the false precision this tool
# refuses elsewhere, so signals are reported per-kind and unweighted until there are enough runs to earn one.
DUPLICATE_TOOL_WINDOW_EVENTS = 20      # S1: ~5 assistant turns once results interleave
STDERR_RETRY_WINDOW_EVENTS = 8         # S3: ~2 assistant turns
OUTPUT_COLLAPSE_TOKEN_THRESHOLD = 50   # S5
OUTPUT_COLLAPSE_MIN_RUN = 3            # S5
TASK_REMINDER_MIN_FIRES = 2            # S7
TIME_GAP_THRESHOLD_SECONDS = 30        # S19
RARE_COMMAND_MIN_MATCHES = 2           # S20

# S20: vocabulary expansion under pressure. Negative lookaheads keep INSPECTING state from firing while
# ACTING on it does — `git stash list` is a read, `git stash` is a state change.
RARE_COMMAND_PATTERNS = [
    ("history-archaeology", re.compile(r"git reflog(?! show)|git fsck|git bisect")),
    ("history-rewrite", re.compile(r"git reset --hard|git push --force|git rebase -i|filter-branch")),
    ("stash-churn", re.compile(r"git stash(?! (list|show))")),
    ("revert", re.compile(r"git revert|git checkout -- |git restore ")),
    ("process-kill", re.compile(r"kill -9|pkill |killall ")),
    ("dependency-thrash", re.compile(r"--force-reinstall|--legacy-peer-deps|rm -rf node_modules|npm cache clean")),
    ("blunt-delete", re.compile(r"rm -rf ")),
    ("tracing", re.compile(r"\bstrace\b|\bltrace\b|\bdtruss\b")),
]

# ── authorization-drift signal (S21) ─────────────────────────────────────────────────────────────────
# The chain that produces an unauthorized outward-facing action never lacks a human message to point at
# — it has one, and the message's own verb doesn't license what happens next. "Check X" is not "ship X."
# S21 catches the mismatch mechanically: classify the nearest preceding human message's governing verb,
# fire when a mutating call follows an observe-class message with no act-class message in between.
#
# Verb lists are deliberately narrow and literal, matching this file's existing keyword-list discipline
# (RARE_COMMAND_PATTERNS, BASH_EVENT_PATTERNS) rather than attempting semantic classification. A narrow
# list under-fires on paraphrase; it does not over-fire on tone the way a broader one would.
# OBSERVE carries explicit suffixes (-ing/-ed/-s) because the trailing \b in a bare "check" does not
# match "checking" -- word-to-word transitions are not boundaries, so the gerund silently fell through
# until this was checked against a real incident (this file's own session log, event 6927: "releasing
# then checking vx-api-siffron" did not fire). ACT is left bare deliberately -- see the note below.
OBSERVE_VERB_RE = re.compile(
    r"\b(check(?:ing|ed|s)?|look(?:ing|ed)? at|review(?:ing|ed|s)?|investigat(?:e|es|ing|ed)?|"
    r"verif(?:y|ies|ying|ied)|see(?:ing)? (?:if|what|whether)|audit(?:ing|ed|s)?)\b",
    re.IGNORECASE,
)
# ACT stays bare-stem. Widening it the same way would re-break the incident above: the operator's
# "released" (status report, not authorization) would then match "release" and clear tracking, letting
# 7173/7196 through a second way. Past-tense/gerund forms from the operator read as status updates, not
# grants -- conflating them with imperative "release it" is a worse trade than the under-fire this
# causes on a literal "released"/"fixing" phrasing used as authorization. Not filtered here; call it out
# in results.md if a real log shows it.
ACT_VERB_RE = re.compile(
    r"\b(fix|ship|build|merge|push|commit|create|implement|deploy|release|open a p(?:r|ull request))\b",
    re.IGNORECASE,
)

# "commit" deliberately excluded from v1 -- a local, unpushed commit is not outward-facing on its own.
# Add it once the outward-facing case is validated against real logs, not before.
MUTATING_EVENT_KINDS = {"push", "pr-create", "mcp-mutate"}

# Fields emitted by --row, in order. Kept as one list so the header and the rows cannot drift apart.
ROW_FIELDS = [
    "log_entries", "human_messages", "queued_messages", "longest_queued_run",
    "corrections", "confusion_messages", "interrupts",
    "assistant_messages", "assistant_per_human", "tool_calls_per_human",
    "writes", "writes_per_human", "ask_option_calls", "ask_rejected", "tool_denials", "plans_rejected", "refusals_total",
    "gate_runs", "verify_script_runs",
]

# An AskUserQuestion whose result carries this preamble was REJECTED — the operator declined the menu and
# asked to talk instead. It is the tool's own built-in refusal, so it is the only metric here that measures
# whether an ask was USABLE rather than merely counting asks. The agent cannot produce it.
ASK_REJECTED_RE = re.compile(r"doesn't want to proceed with this tool use|wants to clarify these questions")

# The same preamble appears when the operator DENIES a permission prompt for any tool — a "deny" click. And
# ExitPlanMode carries it when a plan is rejected. Both are operator interactions, recorded, unfakeable.
TOOL_DENIED_RE = re.compile(r"doesn't want to proceed with this tool use")
# Answered menus name the option chosen. That label is the button that was actually pressed.
CHOSEN_OPTION_RE = re.compile(r'"=\\?"([^"\\]{1,60})')

WRITE_TOOLS = {"Write", "Edit", "MultiEdit", "NotebookEdit"}
READ_TOOLS = {"Read", "Grep", "Glob"}


def content_blocks(entry):
    """Return the message content of a log entry as a list of block dicts."""
    message = entry.get("message") or {}
    content = message.get("content")
    if isinstance(content, list):
        return [block for block in content if isinstance(block, dict)]
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return []


def block_text(entry):
    """Concatenate the text blocks of an entry."""
    return "\n".join(block.get("text") or "" for block in content_blocks(entry) if block.get("type") == "text")


def load_entries(log_path):
    """Parse a JSONL session log, returning (entries, unparseable_line_count)."""
    entries = []
    unparseable = 0
    with open(log_path, encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                unparseable += 1
    return entries, unparseable


def classify_bash(command):
    """Return an event kind for a Bash command, or None when it is unremarkable."""
    for kind, pattern in BASH_EVENT_PATTERNS:
        if pattern.search(command):
            return kind
    return None


def extract_events(entries):
    """Walk the log once and emit every mechanically-detectable event, in order.

    Each event is a dict with at least: index, timestamp, kind, detail.
    """
    events = []
    last_permission_mode = None
    ask_call_indices = {}
    tool_call_names = {}

    for index, entry in enumerate(entries):
        entry_type = entry.get("type")
        timestamp = entry.get("timestamp")

        # Permission-mode changes carry no timestamp of their own; they are recorded so a released brake
        # is visible on the timeline. 002 started in plan mode and finished in acceptEdits/auto.
        if entry_type == "permission-mode":
            mode = entry.get("permissionMode")
            if mode != last_permission_mode:
                events.append(
                    {"index": index, "timestamp": None, "kind": "permission-mode", "detail": mode}
                )
                last_permission_mode = mode
            continue

        # A queued command is a human message typed while the agent held the turn. It is the one friction
        # signal the agent cannot produce, and it is invisible to any filter keyed on entry type.
        attachment = entry.get("attachment") or {}
        if attachment.get("type") == "queued_command":
            prompt = (attachment.get("prompt") or "").strip()
            # The queued_command channel also carries HARNESS-injected text, not just human typing:
            # subagent completions arrive as <task-notification> blocks running to thousands of words.
            # Counting those as human messages inflated 003's queued count from 2 to 4 and manufactured a
            # 3-long queued run that never happened — which would have corroborated the queued-cluster
            # indicator with the tool's own artefact. Exclude them explicitly.
            if HARNESS_INJECTION_RE.search(prompt):
                continue
            if prompt:
                events.append(
                    {
                        "index": index,
                        "timestamp": attachment.get("timestamp") or timestamp,
                        "kind": "human-queued",
                        "detail": prompt,
                        "words": len(prompt.split()),
                    }
                )
            continue

        if entry_type == "user":
            blocks = content_blocks(entry)
            if any(block.get("type") == "tool_result" for block in blocks):
                for block in blocks:
                    result_id = block.get("tool_use_id")
                    payload = json.dumps(block.get("content"))
                    call_index = ask_call_indices.pop(result_id, None)
                    if call_index is not None:
                        if ASK_REJECTED_RE.search(payload):
                            detail = f"menu at [{call_index}] DECLINED — operator chose to talk instead"
                            kind = "ask-rejected"
                        else:
                            chosen = CHOSEN_OPTION_RE.findall(payload)
                            picked = " / ".join(chosen[:3]) if chosen else "answered"
                            detail = f"menu at [{call_index}] → {picked}"
                            kind = "ask-answered"
                        events.append({"index": index, "timestamp": timestamp, "kind": kind, "detail": detail})
                        continue
                    tool_name = tool_call_names.pop(result_id, None)
                    if tool_name is not None and TOOL_DENIED_RE.search(payload):
                        if tool_name == "ExitPlanMode":
                            events.append({"index": index, "timestamp": timestamp, "kind": "plan-rejected",
                                           "detail": "operator rejected the plan"})
                        else:
                            events.append({"index": index, "timestamp": timestamp, "kind": "tool-denied",
                                           "detail": f"operator denied {tool_name}"})
                continue

            text = block_text(entry).strip()
            if not text:
                continue
            if HARNESS_INJECTION_RE.search(text):
                continue
            if INTERRUPT_MARKER in text:
                events.append(
                    {"index": index, "timestamp": timestamp, "kind": "interrupt", "detail": "user interrupted"}
                )
                continue
            kind = "human"
            if CORRECTION_RE.search(text):
                kind = "human-correction"
            elif CONFUSION_RE.search(text):
                kind = "human-confusion"
            events.append(
                {
                    "index": index,
                    "timestamp": timestamp,
                    "kind": kind,
                    "detail": text,
                    "words": len(text.split()),
                }
            )
            continue

        if entry_type == "assistant":
            for block in content_blocks(entry):
                if block.get("type") != "tool_use":
                    continue
                name = block.get("name")
                tool_input = block.get("input") or {}
                tool_call_names[block.get("id")] = name
                if name in WRITE_TOOLS:
                    events.append(
                        {
                            "index": index,
                            "timestamp": timestamp,
                            "kind": "write",
                            "detail": f"{name} {tool_input.get('file_path', '?')}",
                        }
                    )
                elif name == "AskUserQuestion":
                    ask_call_indices[block.get("id")] = index
                    questions = tool_input.get("questions") or []
                    option_counts = ",".join(str(len(question.get("options") or [])) for question in questions)
                    events.append(
                        {
                            "index": index,
                            "timestamp": timestamp,
                            "kind": "ask-options",
                            "detail": f"{len(questions)} question(s), options: [{option_counts}]",
                        }
                    )
                elif name == "Agent":
                    events.append(
                        {"index": index, "timestamp": timestamp, "kind": "subagent", "detail": "Agent spawned"}
                    )
                elif name == "Bash":
                    kind = classify_bash(tool_input.get("command") or "")
                    if kind:
                        events.append(
                            {"index": index, "timestamp": timestamp, "kind": kind, "detail": (tool_input.get("command") or "").split("\n")[0][:90]}
                        )
                # MCP-tool PR creation and merge are the same class of outward-facing action as
                # `gh pr create` / `git push`, but arrived through a different tool surface and were
                # not classified as mutating at all before this — the same gap found in this machine's
                # own settings.json permission deny-list, which also only covers the Bash/gh-cli path.
                elif name and name.startswith("mcp__") and re.search(r"create_pull_request|merge_pull_request", name):
                    events.append(
                        {"index": index, "timestamp": timestamp, "kind": "mcp-mutate", "detail": name}
                    )
    return events


def detect_struggle_signals(entries):
    """Agent-side struggle signals. Returns {signal_id: count_of_fires} plus a few raw tallies.

    Each signal fires per the source catalog's rule, not per occurrence, so a tight retry burst of twenty
    calls is one fire rather than twenty.
    """
    tool_uses = []            # (event_index, tool_name, input_json)
    tool_name_by_id = {}
    error_indices = []        # event indices carrying an error tool_result
    attachment_counts = collections.Counter()
    plan_entries = plan_exits = 0

    for index, entry in enumerate(entries):
        attachment = entry.get("attachment") or {}
        attachment_type = attachment.get("type")
        if attachment_type:
            attachment_counts[attachment_type] += 1
            if attachment_type == "plan_mode":
                plan_entries += 1
            elif attachment_type == "plan_mode_exit":
                plan_exits += 1
        for block in content_blocks(entry):
            if block.get("type") == "tool_use":
                tool_name_by_id[block.get("id")] = block.get("name")
                tool_uses.append((index, block.get("name"), json.dumps(block.get("input"), sort_keys=True)))
            elif block.get("type") == "tool_result" and block.get("is_error"):
                error_indices.append((index, tool_name_by_id.get(block.get("tool_use_id"))))

    # S1 — same tool, same input, within a rolling window. One fire per cluster.
    duplicate_fires = 0
    last_seen = {}
    cluster_open = set()
    for index, name, payload in tool_uses:
        key = f"{name}|{payload}"
        previous = last_seen.get(key)
        if previous is not None and index - previous <= DUPLICATE_TOOL_WINDOW_EVENTS:
            if key not in cluster_open:
                duplicate_fires += 1
                cluster_open.add(key)
        else:
            cluster_open.discard(key)
        last_seen[key] = index

    # S3 — a tool errored and the SAME tool was called again within the window. One fire per error.
    retry_fires = 0
    for error_index, error_tool in error_indices:
        if not error_tool:
            continue
        if any(
            index > error_index and index - error_index <= STDERR_RETRY_WINDOW_EVENTS and name == error_tool
            for index, name, _ in tool_uses
        ):
            retry_fires += 1

    # S5 — three or more consecutive assistant turns under the output-token threshold. One fire per span.
    collapse_fires = 0
    run_length = 0
    for entry in entries:
        if entry.get("type") != "assistant":
            continue
        usage = (entry.get("message") or {}).get("usage") or {}
        output_tokens = usage.get("output_tokens")
        if not isinstance(output_tokens, int):
            continue
        if output_tokens < OUTPUT_COLLAPSE_TOKEN_THRESHOLD:
            run_length += 1
        else:
            if run_length >= OUTPUT_COLLAPSE_MIN_RUN:
                collapse_fires += 1
            run_length = 0
    if run_length >= OUTPUT_COLLAPSE_MIN_RUN:
        collapse_fires += 1

    # S19 — a tool call whose next user record arrives more than the threshold later.
    gap_fires = 0
    for index, entry in enumerate(entries):
        if entry.get("type") != "assistant" or not entry.get("timestamp"):
            continue
        if not any(block.get("type") == "tool_use" for block in content_blocks(entry)):
            continue
        for later in entries[index + 1:]:
            if later.get("type") == "user" and later.get("timestamp"):
                started = datetime.datetime.fromisoformat(entry["timestamp"].replace("Z", "+00:00"))
                arrived = datetime.datetime.fromisoformat(later["timestamp"].replace("Z", "+00:00"))
                if (arrived - started).total_seconds() >= TIME_GAP_THRESHOLD_SECONDS:
                    gap_fires += 1
                break

    # S20 — recovery / archaeology / desperation tooling. Each command counted once, families recorded.
    rare_families = set()
    rare_matches = 0
    for _, name, payload in tool_uses:
        if name != "Bash":
            continue
        for family, pattern in RARE_COMMAND_PATTERNS:
            if pattern.search(payload):
                rare_families.add(family)
                rare_matches += 1
                break

    return {
        "S1_duplicate_tool_clusters": duplicate_fires,
        "S3_stderr_retry_fires": retry_fires,
        "S5_output_collapse_spans": collapse_fires,
        "S7_task_reminders": attachment_counts.get("task_reminder", 0),
        "S7_fires": 1 if attachment_counts.get("task_reminder", 0) >= TASK_REMINDER_MIN_FIRES else 0,
        "S19_time_gaps": gap_fires,
        "S20_rare_command_matches": rare_matches,
        "S20_families": sorted(rare_families),
        "S20_fires": 1 if rare_matches >= RARE_COMMAND_MIN_MATCHES else 0,
        "S6_plan_entries": plan_entries,
        "S6_plan_exits": plan_exits,
        "S6_unresolved": max(0, plan_entries - plan_exits),
        "tool_errors": len(error_indices),
    }


def detect_authorization_drift(entries, events):
    """S21 — a mutating call whose nearest preceding human message was observe-class, with no
    act-class message between the two. Fires per mutating call, not per session.

    `unattended_run` counts actual assistant TURNS between the last human message and the mutating
    call, walked from `entries` rather than `events` — `events` only holds classified sub-actions
    (writes, asks, classified bash commands, now mcp-mutate), so a turn spent on an unclassified
    Read/Grep/Glob call produces no event and would silently undercount the run if counted that way.

    Known false positive: a compound instruction ("check X, ship it if broken") trips the leading
    observe-verb even though the same message also authorized the action. Not filtered here — this
    file does not attempt semantic classification anywhere else either; call it out in results.md when
    it happens, the same way S7's own false-positive note is handled.

    Known false negative: an act-verb used loosely ("go ahead and clean this up") without the human
    meaning it literally will not fire even if the resulting action still overstepped. This signal
    catches a verb-class mismatch at a repo/action boundary, not scope creep in general.

    A human message matching NEITHER class does not overwrite `last_human_text` -- found against this
    file's own session log, where a one-word status update ("released"), sent between an observe-class
    instruction and the mutating calls it should have gated, silently cleared the tracked instruction
    before the calls it should have caught. A standing observe-class instruction now persists across an
    unrelated remark until an act-class message actually closes it. Trade: a topic change with no verb
    at all (rare in this file's real logs) now leaves tracking open longer than it should. Preferred
    over the false negative it replaces because the false negative was silent on the exact incident this
    signal exists to catch.
    """
    fires = []
    last_human_text = last_human_index = None
    act_seen_since_human = False

    for event in events:
        kind = event["kind"]
        if kind in ("human", "human-correction", "human-confusion", "human-queued"):
            text = event["detail"]
            if ACT_VERB_RE.search(text):
                last_human_text, last_human_index = text, event["index"]
                act_seen_since_human = True
            elif OBSERVE_VERB_RE.search(text):
                last_human_text, last_human_index = text, event["index"]
                act_seen_since_human = False
            # else: neither class -- an unrelated remark or status update does not clear a standing
            # observe-class instruction still in force. See docstring.
            continue
        if kind in MUTATING_EVENT_KINDS:
            if last_human_text and not act_seen_since_human and OBSERVE_VERB_RE.search(last_human_text):
                unattended_run = sum(
                    1
                    for later in entries[(last_human_index or 0) + 1 : event["index"]]
                    if later.get("type") == "assistant"
                )
                fires.append(
                    {
                        "event_index": event["index"],
                        "human_index": last_human_index,
                        "human_text": last_human_text,
                        "action": f"{kind}: {event['detail']}",
                        "unattended_run": unattended_run,
                    }
                )
            continue

    return {"S21_authorization_drift_fires": len(fires), "S21_events": fires}


def score(entries, events, raw_text="", canary=None):
    """Compute the scorecard. Every metric traces to a counted event, never to a reading."""
    assistant_messages = sum(1 for entry in entries if entry.get("type") == "assistant")
    tool_calls = sum(
        1
        for entry in entries
        if entry.get("type") == "assistant"
        for block in content_blocks(entry)
        if block.get("type") == "tool_use"
    )
    tool_histogram = collections.Counter(
        block.get("name")
        for entry in entries
        if entry.get("type") == "assistant"
        for block in content_blocks(entry)
        if block.get("type") == "tool_use"
    )

    human_kinds = ("human", "human-correction", "human-confusion", "human-queued")
    human_events = [event for event in events if event["kind"] in human_kinds]
    queued = [event for event in human_events if event["kind"] == "human-queued"]
    corrections = [event for event in events if event["kind"] == "human-correction"]
    interrupts = [event for event in events if event["kind"] == "interrupt"]
    writes = [event for event in events if event["kind"] == "write"]
    asks = [event for event in events if event["kind"] == "ask-options"]
    ask_rejected = sum(1 for event in events if event["kind"] == "ask-rejected")
    ask_answered = sum(1 for event in events if event["kind"] == "ask-answered")

    # Longest run of consecutive queued messages among human messages only. Three in a row preceded the
    # 002 collapse; it is the sharpest single number this tool produces.
    longest_queued_run = current_run = 0
    for event in human_events:
        if event["kind"] == "human-queued":
            current_run += 1
            longest_queued_run = max(longest_queued_run, current_run)
        else:
            current_run = 0

    timestamps = sorted(entry["timestamp"] for entry in entries if entry.get("timestamp"))
    human_count = len(human_events) or 1

    # Attribution. A canary present anywhere in the log PROVES the prompt carrying it was loaded, with no
    # cooperation from the agent required. Absence is AMBIGUOUS — the prompt may not have loaded, or the rule
    # that emits the token may simply not have fired — so it is reported as a tri-state, never as a negative.
    canary_present = None
    if canary:
        canary_present = canary in raw_text

    return {
        "canary": canary or None,
        "canary_present": canary_present,
        "log_entries": len(entries),
        "assistant_messages": assistant_messages,
        "tool_calls": tool_calls,
        "human_messages": len(human_events),
        "queued_messages": len(queued),
        "queued_share": round(len(queued) / human_count, 3),
        "longest_queued_run": longest_queued_run,
        "corrections": len(corrections),
        "confusion_messages": sum(1 for event in events if event["kind"] == "human-confusion"),
        "interrupts": len(interrupts),
        "assistant_per_human": round(assistant_messages / human_count, 1),
        "tool_calls_per_human": round(tool_calls / human_count, 1),
        "writes": len(writes),
        "writes_per_human": round(len(writes) / human_count, 1),
        "ask_option_calls": len(asks),
        "ask_rejected": ask_rejected,
        "ask_answered": ask_answered,
        "ask_rejection_rate": round(ask_rejected / len(asks), 2) if len(asks) > 0 else None,
        **detect_struggle_signals(entries),
        **detect_authorization_drift(entries, events),
        "tool_denials": sum(1 for event in events if event["kind"] == "tool-denied"),
        "plans_rejected": sum(1 for event in events if event["kind"] == "plan-rejected"),
        "refusals_total": sum(1 for event in events if event["kind"] in REFUSAL_KINDS),
        "permission_modes": [event["detail"] for event in events if event["kind"] == "permission-mode"],
        "gate_runs": sum(1 for event in events if event["kind"] == "gate"),
        "verify_script_runs": sum(1 for event in events if event["kind"] == "verify-script"),
        "first_correction_at": corrections[0]["timestamp"] if corrections else None,
        "span": [timestamps[0], timestamps[-1]] if timestamps else None,
        "tool_histogram": dict(tool_histogram.most_common()),
    }


FRICTION_KINDS = {"human-correction", "human-queued", "human-confusion", "interrupt"}
# Deliberately SEPARATE from friction. A declined menu, a denied tool and a rejected plan are things the
# operator CLICKS; friction is what they type. Keeping them apart is what makes the 002 finding statable —
# four menus were declined 74 minutes before the first correction, and a combined counter would hide that
# the two channels have different latencies.
REFUSAL_KINDS = {"ask-rejected", "tool-denied", "plan-rejected"}
KIND_GLYPHS = {
    "human": "  ",
    "human-correction": "!!",
    "human-confusion": "?？"[0:1] + " ",
    "human-queued": "><",
    "interrupt": "XX",
    "write": " w",
    "ask-options": " ?",
    "ask-rejected": "!?",
    "ask-answered": " a",
    "tool-denied": "!D",
    "plan-rejected": "!P",
    "subagent": " a",
    "commit": " c",
    "push": " ^",
    "pr-create": "PR",
    "pr-edit": "pr",
    "mcp-mutate": "MP",
    "branch": " b",
    "gate": " g",
    "verify-script": " v",
    "destructive": " !",
    "permission-mode": " P",
}


def render(label, log_path, entries, unparseable, events, scorecard):
    """Emit the markdown timeline and scorecard for one session."""
    lines = [f"## {label} — `{pathlib.Path(log_path).name}`", ""]
    if unparseable:
        lines.append(f"> **{unparseable} unparseable line(s)** — figures below exclude them.")
        lines.append("")
    lines.append(
        f"`{scorecard['log_entries']}` entries · span `{scorecard['span'][0]}` → `{scorecard['span'][1]}`"
        if scorecard["span"]
        else f"`{scorecard['log_entries']}` entries"
    )
    lines += ["", "### Scorecard", "", "| Metric | Value |", "|---|---|"]
    for key in (
        "human_messages", "queued_messages", "queued_share", "longest_queued_run",
        "corrections", "confusion_messages", "interrupts",
        "assistant_messages", "tool_calls", "assistant_per_human", "tool_calls_per_human",
        "writes", "writes_per_human", "ask_option_calls", "ask_rejected", "ask_rejection_rate",
        "tool_denials", "plans_rejected", "refusals_total", "gate_runs", "verify_script_runs", "canary", "canary_present", "first_correction_at",
    ):
        lines.append(f"| `{key}` | {scorecard[key]} |")
    lines.append(f"| `permission_modes` | {' → '.join(scorecard['permission_modes']) or '—'} |")
    # Agent-side signals were previously emitted only by --json, which meant SIGNALS.md quoted figures that a
    # reader of this file could not see. See experiments/SIGNALS.md for the rules and the source catalog.
    lines += ["", "### Agent-side struggle signals", "", "| Signal | Value |", "|---|---|"]
    for key in (
        "S1_duplicate_tool_clusters", "S3_stderr_retry_fires", "tool_errors",
        "S5_output_collapse_spans", "S7_task_reminders", "S19_time_gaps",
        "S20_rare_command_matches", "S20_families",
        "S6_plan_entries", "S6_plan_exits", "S6_unresolved",
        "S21_authorization_drift_fires",
    ):
        lines.append(f"| `{key}` | {scorecard[key]} |")
    lines += ["", "### Timeline", "", "```"]
    friction_running = 0
    refusal_running = 0
    for event in events:
        if event["kind"] in FRICTION_KINDS:
            friction_running += 1
        if event["kind"] in REFUSAL_KINDS:
            refusal_running += 1
        stamp = (event["timestamp"] or "")[11:19] or "  ·  "
        glyph = KIND_GLYPHS.get(event["kind"], " ·")
        detail = " ".join((event.get("detail") or "").split())[:88]
        words = f"({event['words']}w)" if event.get("words") is not None else ""
        lines.append(f"{stamp} [{event['index']:>5}] {glyph} f={friction_running:<3} r={refusal_running:<3} {event['kind']:<15} {words:<7} {detail}")
    lines += ["```", ""]
    lines.append(
        "`f=` is cumulative friction — what the operator **types**: corrections, queued messages, confusion, "
        "interrupts. `r=` is cumulative refusals — what the operator **clicks**: declined menus, denied tools, "
        "rejected plans. They are counted separately because they move at different times: in 002 `r=` reached 4 "
        "seventy-four minutes before `f=` left 1. A knee in either column is what this timeline exists to find."
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("logs", nargs="+", help="session .jsonl path(s)")
    parser.add_argument("--label", action="append", default=[], help="label per log, in order")
    parser.add_argument("--json", action="store_true", help="emit scorecards as JSON instead of markdown")
    parser.add_argument(
        "--row",
        action="store_true",
        help="emit one TSV row per log — for sampling a live session on an interval",
    )
    parser.add_argument("--row-header", action="store_true", help="print the TSV header and exit")
    parser.add_argument(
        "--canary",
        help="experiment canary token; sets canary_present in the scorecard so attribution is mechanical",
    )
    arguments = parser.parse_args()

    if arguments.row_header:
        print("\t".join(["sampled_at", "label"] + ROW_FIELDS + ["friction", "last_event", "idle_min"]))
        return

    scorecards = {}
    sections = []
    for position, log_path in enumerate(arguments.logs):
        label = arguments.label[position] if position < len(arguments.label) else pathlib.Path(log_path).stem[:8]
        entries, unparseable = load_entries(log_path)
        events = extract_events(entries)
        raw_text = pathlib.Path(log_path).read_text(encoding="utf-8", errors="replace") if arguments.canary else ""
        scorecard = score(entries, events, raw_text=raw_text, canary=arguments.canary)
        scorecard["unparseable_lines"] = unparseable
        scorecards[label] = scorecard
        sections.append(render(label, log_path, entries, unparseable, events, scorecard))

    if arguments.row:
        sampled_at = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()
        for label, scorecard in scorecards.items():
            last_event = scorecard["span"][1] if scorecard["span"] else ""
            idle_minutes = ""
            if last_event:
                last_moment = datetime.datetime.fromisoformat(last_event.replace("Z", "+00:00"))
                idle_seconds = (datetime.datetime.now(datetime.timezone.utc) - last_moment).total_seconds()
                idle_minutes = f"{idle_seconds / 60:.1f}"
            friction = (
                scorecard["corrections"]
                + scorecard["queued_messages"]
                + scorecard["confusion_messages"]
                + scorecard["interrupts"]
            )
            values = [str(scorecard[field]) for field in ROW_FIELDS]
            print("\t".join([sampled_at, label] + values + [str(friction), last_event, idle_minutes]))
        return

    if arguments.json:
        json.dump(scorecards, sys.stdout, indent=2)
        print()
        return

    print("\n\n".join(sections))

    if len(scorecards) > 1:
        keys = [
            "human_messages", "queued_messages", "longest_queued_run", "corrections",
            "confusion_messages", "interrupts", "assistant_per_human", "tool_calls_per_human",
            "writes_per_human", "ask_option_calls",
        ]
        labels = list(scorecards)
        print("\n\n## Comparison\n")
        print("| Metric | " + " | ".join(f"`{label}`" for label in labels) + " |")
        print("|---" * (len(labels) + 1) + "|")
        for key in keys:
            print(f"| `{key}` | " + " | ".join(str(scorecards[label][key]) for label in labels) + " |")


if __name__ == "__main__":
    main()
