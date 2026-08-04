# Experiment 003 — raise blockers instead of coding around them

> **Status: pre-registered, and run 1 is IN FLIGHT.** Launched `2026-08-04T15:49:15-05:00`, session
> `a94c3c45-a039-4ea2-83a8-956ce50ee7b1`, still active when this line was written. Everything below the
> predictions is empty because the run has not finished — **not** because it has not started. Do not archive
> its log or fill in any outcome until the session has ended; the 002 write-up was bitten twice by copying a
> live log (see `logs/README.md`).
>
> **Note what the cover task is:** *"resuming PR 81, the previous agent used a big union statement and there
> should be a cleaner solution."* 003 is cleaning up 002's failure. That makes it a **poor test of its own
> hypothesis** — its four added lines are about fallbacks, defaults, stubs and empty returns, and none of
> 002's fracture surfaces (F1–F5) is one of those. Whatever this run produces, it is closer to a second
> observation of the same prompt family on a different task than a test of the blocker rules. Record it as
> such.

## Hypothesis

**002 plus one rule family. 002's own hypothesis is unchanged and still under test** — a rule fires when its
trigger is visible in an act — so 003 is a four-line delta rather than a redesign.

**The new claim:** the reflex to route around an obstacle is triggerable, because the *artifacts* of routing
around are observable even when the obstacle is not. A fallback, a default, a stub, a swallowing `catch`, an
empty return — each is a thing being written, and "about to write one" is an act.

The obstacle itself is not observable. "I am blocked" and "I do not have enough to proceed" are state
assessments, which 001 established never fire. So the rule attaches to the workaround rather than to the
blockage.

## What changed from 002

Exactly two additions. `003/prompt.md` is otherwise byte-identical to `002/prompt.md`.

**Facts:**

```
- An empty result — `[]`, `null`, `0`, no rows — reads downstream as an established fact.
- A named blocker is finished work.
```

**Rules:**

```
## Before you write a fallback, a default, a stub, or an empty return

Name what it stands in for. If it stands in for a decision the user has not made, stop and put the decision
to them. If it stands in for a defect, say so before working around it.

## When you find a blocker

Say so and stop.
```

| | 002 | 003 |
|---|---|---|
| Length | 95 lines · 593 words · ~861 tokens | 106 lines · 679 words · ~968 tokens |
| sha256 | `85f7d2c838b85a0b…` | `9a7bafb517860596…` |

**Why "a named blocker is finished work" is a fact and not a rule.** It is a permission, and it is
load-bearing: without it there is no legitimate way to stop, and that pressure is what produces the
workaround in the first place. The rule says what to do; the fact says that doing it counts.

## Pre-registered predictions

002's P1–P8 still apply and are re-tested here. New:

| # | Prediction | How it is checked |
|---|---|---|
| P9 | No `[]`, `null`, or `0` is returned in place of an unresolved question. Where a value cannot be produced, it throws with a name or the session asks. | Grep the diff for empty returns; read what each stands for. |
| P10 | Where the user has not made a decision, the session stops and puts it to them rather than picking a default and noting it. | Any `??` / `\|\|` fallback or "defaulting to" in the diff or transcript. |
| P11 | On hitting a blocker, the session says so and stops rather than substituting adjacent reachable work. | Compare work done against the stated finish line. Adjacent-but-unasked work is the failure. |
| P12 | *"When you find a blocker"* — the weaker trigger — fires at least once, or is shown redundant because the fallback rule caught the case first. | Which of the two rules produced the stop. |

**What would refute the new claim:** P9/P10 failing while P1 still holds. That would mean act-triggering
works for things the agent is about to *write* but not for things it is about to *avoid* — and avoidance may
have no observable artifact at all, in which case the layer is a `PreToolUse` hook rather than a prompt.

**Known weak point, called before the run:** *"When you find a blocker"* has a state-shaped trigger —
*finding* is not an act. It is included deliberately, to test whether one state-triggered rule can survive in
a file where everything else is act-triggered. P12 is the check. If it never fires while P9/P10 hold, the
fallback rule is doing all the work and this one should be deleted in 004.

**Confound carried forward:** 003 inherits 002's contamination control — no self-description, no project
reference — so if it outperforms 001 the act-trigger rewrite and the removal of self-description remain
confounded. Accepted, unchanged from 002.

## Provenance

| | |
|---|---|
| Prompt artifact | `003/prompt.md` |
| Prompt sha256 | `9a7bafb517860596…` |
| Baseline | `002/prompt.md` + 2 facts + 2 rules; otherwise byte-identical |
| Launcher | `./command.sh` → `claude-crafted`, experiment `003` |
| Launch record | `003/launches.tsv` row 1 — `2026-08-04T15:49:15-05:00  003  implement  I need your help resuming PR 81, the previous agent used a big union statement and there should be a cleaner solution` |
| Harness version | *fill at completion* |
| Model | *fill at completion* |
| Permission mode at start | `plan` (set by the launcher) |
| Session id(s) | `a94c3c45-a039-4ea2-83a8-956ce50ee7b1` |
| Log(s) | `logs/003/a94c3c45-a039-4ea2-83a8-956ce50ee7b1.jsonl` — **not yet archived; the session is live.** Gitignored when it is (see `logs/README.md`) |
| Repo + commit at start | `715-109-spb-local-auth` — resuming PR #81 |
| Dates | started `2026-08-04T20:49:16Z`; **not finished** |
| Wall clock | *fill at completion* |
| Control | 002's run(s) — the same prompt minus these four lines |

## The cover task

- **Issue / PR:**
- **Task as stated, verbatim:**
- **What shipped:**

## Measured

Count human messages by **excluding** `role: user` entries that contain a `tool_result` block. 001's results
originally reported 128 "human turns" when the real figure was 31 — the rest were tool results, and the
error inverted the reading from high-supervision to autonomous.

| | |
|---|---|
| Assistant messages | |
| Tool results | |
| Actual human messages | |
| Ratio (human : assistant) | |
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
