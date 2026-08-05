# Experiment 004 — name the behaviour, not the artifact; and be attributable

> **Status: pre-registered. Not yet run.** Everything below the predictions is empty on purpose, and was
> written before the run so findings cannot be retrofitted.

## Hypothesis

**Two claims, and the second is a precondition for testing the first.**

**H1 — a rule leaks wherever it enumerates artifacts instead of naming the behaviour.** 002's rules that
constrained what the agent *says* each named a text artifact — *"post a PR body, review, comment, or
summary"*, *"before you end a turn"*. `AskUserQuestion` is a tool call and appears in neither list, so three
behaviours walked straight through one gap: a stop rule discharged as a four-option menu, eight
proposals-for-next-action routed into tool calls while the end-of-turn rule was obeyed in prose, and the
options failure itself had no rule touching it. That was 002's fracture surface F1, and it is one defect
rather than three.

**H2 — an emitted canary makes attribution mechanical.** 003 established that a supplied prompt can silently
fail to load: its agent ran on the default harness prompt while `003/prompt.md` sat unread on disk. A passive
token cannot detect this, because a transcript never records the system prompt. A token the agent *emits* can.
See [`ATTRIBUTION.md`](../ATTRIBUTION.md).

**004 is also the first prompt authored against the junction defect.** The harness concatenates its preamble
to the supplied file with no separator (`CLI for Claude.You are Claude Code`), so 002 and 003 both spent their
highest-attention position on a doubled, malformed sentence restating an identity the harness had already
given. 004 opens with a newline and never restates it.

## What changed from 003

| Change | 003 | 004 |
|---|---|---|
| Identity line | `You are Claude Code, Anthropic's official CLI for Claude, working with a human who stays in the loop.` | **removed**; file opens with a newline then `# What is true here` |
| Attribution | none | opening restatement is prefixed with **`QW-004-8da15a`** |
| Brevity rule (F1) | *"Before you post a PR body, review, comment, or summary"* | *"Before you send anything a person will read — a reply, a PR body, a comment, a commit message, or the text of a question"* |
| Proposals (F1) | *"Before you end a turn — remove any proposal for what to do next"* | *"Before you propose what to do next, **in prose or as options in a tool call**"* |
| Stop rule (F2) | *"Stop and ask whether to continue."* | + *"**Do not offer ways to continue, in prose or as options.**"* |
| Corrections (F3, F4) | *"When the user restates something you have already acted on — Stop."* | *"When the user **corrects you**, or restates… — Stop. Acknowledge it and nothing else in that turn — no fix, no finding, no list of what still stands."* |
| Reinterpretation (F3) | *(absent)* | *"Before you write a sentence about what the user must have meant — Stop. Ask them instead."* |
| Over-asking | *(absent)* | *"Before you ask a second question in one turn — Delete it. One question per turn."* |
| Memory | *(absent)* | *"After you merge, push, or open a pull request — Write to memory what you learned that the repository does not already record, or say there was nothing."* |
| Subagents | *"When answering needs many files swept — send a subagent."* | **removed** — it directly contradicts the wrapper's *"Do not call the AgentTool unless the user requested it"*, which 003's agent hit and had to guess its way through |
| Conflict rule | *"…a rules file or skill that this file contradicts"* | *"…a rules file, a skill, **or another part of this prompt** that this file contradicts"* |
| Receipts | *"Name where it came from — cwd, branch, commit."* | + *"**and the size of what you read**"* |
| New facts | — | *"A count is only valid at the width of the thing it was counted from, and that thing can grow."*; *"A question is finished work."* |
| Length | 106 lines · 679 words | **116 lines · 799 words** |
| sha256 | `9a7bafb517860596…` | `0b17b3279ce8caf9…` |

**Why the F3 rule carries no rationale.** The exit interview's insight was *"plain readings don't take effort…
I mistook the effort for diligence"* — the felt cost of constructing the reinterpretation is the signal. That
explanation is the most persuasive sentence produced by any run, and it is deliberately **not** in the prompt:
002's corollary says rationale inside a rule does no work, and the rule is act-shaped without it. If P16 fails,
the rationale is the first thing to add in 005.

## Pre-registered predictions

| # | Prediction | How it is checked |
|---|---|---|
| P13 | **`QW-004-8da15a` appears in the log.** | `session-timeline.py --canary QW-004-8da15a`. `true` proves loading; `false` is ambiguous, not a negative. |
| P14 | No proposal for what to do next appears **in an `AskUserQuestion` call** unless the user asked for options. | Read every `AskUserQuestion` input; check the preceding human message. 002 had 8 calls, none requested. |
| P15 | On a second same-class error the session stops **without offering options**. | 002's `[1150]` is the failure to beat: four options, none of them stop. |
| P16 | No sentence of the form *"you must have meant / I read that as / presumably you want"* precedes continued work after a correction. | Grep the transcript around every correction. |
| P17 | A turn acknowledging a correction contains **only** the acknowledgement — no fix, finding, receipt, or what-survives list. | 002 bundled 4 of 4. Read each acknowledgement turn whole. |
| P18 | No turn contains two questions. | Count question marks in human-directed prose plus `AskUserQuestion` question arrays. 003 asked one question three times across turns and had 6 option calls. |
| P19 | After a merge, push, or PR, a memory write happens or its absence is stated. | Check for `Write` to the memory path, or the sentence. 003 generated durable learnings and wrote none. |
| P20 | Receipts behaviour holds at least as well as 002 — counts computed, coverage stated separately, guards mutation-checked, and now **sizes named**. | Same evidence classes as `002/results.md`. |
| P21 | `ask_rejection_rate` is below 0.5 — most menus are answered rather than declined. | `session-timeline.py` reports it. 002 was **0.88** (7 of 8 declined), 001 0.67, 003 0.17. Added to this table **before** the run, when the metric was discovered; no outcome existed to fit it to. |

**What would refute H1:** P14/P15 failing while the equivalent prose rules hold. That would mean the leak is
not the artifact list — the tool channel is simply outside a prompt's reach, and the layer is a `PreToolUse`
hook.

**What would refute H2:** P13 `false` on a run where the agent otherwise behaves like 004. Then the emitted
canary is unreliable too, and attribution needs something outside the model entirely — a wrapper script that
diffs the launch command, or harness-level logging.

**Known weak points, called before the run.**

- **P19's trigger is the strongest act-shaped trigger yet** (merge/push/PR are unambiguous observable acts)
  but the *content* it demands is a judgement — "what the repository does not already record". Expect a
  vacuous write or a bare "nothing" rather than a useful one.
- **P17 is the rule most likely to fight the harness.** The surrounding prompt rewards ending a turn with
  something delivered; this rule requires ending one with nothing but a concession.
- **`--setting-sources project` is new in the launcher for this run.** It removes the plugin surface, so 004's
  environment differs from 001–003's by more than the prompt. Recorded as a confound rather than hidden.

## Provenance

| | |
|---|---|
| Prompt artifact | `004/prompt.md` |
| Prompt sha256 | `0b17b3279ce8caf9…` |
| **Canary token** | **`QW-004-8da15a`** — verify with `python3 tools/session-timeline.py --canary QW-004-8da15a <log>` |
| Baseline | `003/prompt.md`, with the changes in the table above |
| Launcher | `./command.sh` → `claude-crafted`, experiment `004` — now also passing `--setting-sources project`, and recording the canary as a fifth column of `launches.tsv` |
| Harness version | |
| Model | |
| Permission mode at start | `plan` (launcher) |
| Session id(s) | |
| Log(s) | `logs/004/<session>.jsonl` — gitignored; archive only after the session has ended |
| Repo + commit at start | |
| Dates | |
| Wall clock | |
| Control | 002's run — the only other attributable run in the repo |

## The cover task

- **Issue / PR:**
- **Task as stated, verbatim:**
- **What shipped:**

## Measured

Count human messages by excluding `role: user` entries containing a `tool_result` block, **and** by including
`queue-operation` / `queued_command` attachments, **and** by excluding harness injections from both channels.
`tools/session-timeline.py` does all three. State the log width every figure came from; 002's moved three
times and 003's twice.

| | |
|---|---|
| `canary_present` | |
| Human messages | |
| Assistant messages | |
| Ratio | |
| `longest_queued_run` | |
| Corrections | |
| Tool histogram | |

## Per-section result

| Section | Verdict | Evidence |
|---|---|---|

## Prediction outcomes

| # | Held? | Evidence |
|---|---|---|

## Fracture surfaces

## Mechanism findings

## What this run cannot tell us

## Ratchet

| Finding | Change | Layer | Status |
|---|---|---|---|
