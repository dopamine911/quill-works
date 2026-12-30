# quill-works

A **proving ground** for agent collaboration. Run a working session under real load until it fractures,
characterise the fracture, fold it into the lowest layer that can hold it, run again, watch it fail
differently. The discipline is FMEA, not testing. Every session is a **run to failure**, and a clean run
teaches nothing.

Why the track exists and what it is measuring: [`system-prompt/GOALS.md`](system-prompt/GOALS.md).

---

## Read in this order

A fresh session has none of the context that produced this repo. This order avoids re-deriving it:

1. **[`system-prompt/GOALS.md`](system-prompt/GOALS.md)** — why the track exists. *Do not read this before
   running an experiment; it states the hypothesis (see Contamination).*
2. **[`system-prompt/experiments/ATTRIBUTION.md`](system-prompt/experiments/ATTRIBUTION.md)** — how to prove
   which prompt a run actually used. **Read before trusting any result in this repo.**
3. **[`system-prompt/experiments/SCORING.md`](system-prompt/experiments/SCORING.md)** — how a run is measured,
   why there is no composite score, and where 002 went sideways.
4. **[`system-prompt/experiments/SIGNALS.md`](system-prompt/experiments/SIGNALS.md)** — the agent-side half:
   struggle signals adapted from a catalog calibrated on 78 sessions, and why its composite score is not adopted.
5. Per-run: `experiments/NNN/results.md`, then `timeline.md` beside it.
6. **`HANDOFF-2026-08-04.md`** — the founding session's handoff. Removed from the tree in `12ad269`; read it
   with `git show 12ad269^:HANDOFF-2026-08-04.md`. Historical; its
   §5 corrections still apply and some of its status lines are now stale.

## Current state — attribution first, because it gates everything

Three runs exist. **Only one of them is known to have run the prompt it was supposed to.**

| Run | Prompt actually loaded? | Standing |
|---|---|---|
| **001** | **Never verified** — no canary, no paste | Unattributable. Its findings describe *a* run, not `001/prompt.md`. |
| **002** | **Yes** — pasted verbatim at log `[2317]`, preserved in [`002/system-prompt-as-loaded.md`](system-prompt/experiments/002/system-prompt-as-loaded.md) | The only attributable run in the repo. |
| **003** | **No** — the default harness prompt was operative, confidence 0.95 | Void as a prompt test. Valuable as the **control** neither 002 nor 003 ever ran. |

Measured (method in `SCORING.md`; every figure states the log width it came from):

| | 001 | 002 | 003 |
|---|---|---|---|
| log entries | 896 | 2,334 | 1,400 |
| human messages | 10 | 54 | 23 |
| `assistant_per_human` | 25.3 | 11.4 | 16.2 |
| corrections | 0 | 5 | 1 |
| `longest_queued_run` | 0 | 3 | 1 |
| **refusals** (clicked) | **3** | **9** | **1** |
| declined menus / asks | 2 / 3 | **7 / 8** | 1 / 6 |

**Read the two channels together.** `f=` is what the operator *types*; `r=` is what they *click* — a declined
menu, a denied tool, a rejected plan. 001 has the fewest corrections and would read as unsupervised, but it has
**three refusals including a rejected plan** in a ten-message session: dense oversight expressed by clicking,
which the friction column cannot see. And 002 had **seven of eight menus declined** — it did not merely ask a
lot, it asked badly, and four of those refusals landed 74 minutes before its first correction. The refusal
channel is the earliest warning in the repo. See `SCORING.md`.

## What is next

The top ratchet row, and it says **do not author 004 yet.**

In both measured runs friction lived in the requirements phase. 003's phase ended at minute 33, when the
operator supplied the requirement; its friction stopped four minutes later and never resumed in 3 h 25 min.
002 never got that requirement, and its friction ran 2 h 41 min. If specification rather than prompt predicts
the failure, this track has been aimed at the wrong layer.

So the next experiment is **one fresh problem with the requirement supplied up front, and one without, same
prompt both times.** Confidence 0.7 on the correlation, 0.4 on causation, n=2 — recorded in
[`003/results.md`](system-prompt/experiments/003/results.md).

## Layout

```
system-prompt/
  GOALS.md              why the track exists; the inversion table; design principles
  IDEAS.md              designed-not-built items, each with the finding it answers
  command.sh            the launcher — ./command.sh for the menu, or source it for the functions
  experiments/
    ATTRIBUTION.md      proving which prompt ran. Read this first.
    SCORING.md          operator-side: friction (typed) + refusals (clicked); the two-knee analysis of 002
    SIGNALS.md          agent-side: struggle signals adapted from an externally calibrated catalog
    TEMPLATE.md         the results form
    001/ 002/ 003/      prompt.md (frozen) · results.md · timeline.md · launches.tsv (002 on)
    004/                pre-registered, not yet run — the first prompt carrying a canary
tools/
  session-timeline.py   mechanical event timeline + scorecard from a session log
  watch-session.sh      sample a LIVE session on an interval; speaks only on deltas
.local/                 machine-local, gitignored — holds .active-experiment
logs/                   session transcripts — gitignored, never committed (logs/README.md)
.claude/skills/
  quill-idea/           establish requirements before building. Written, never invoked.
```

## Running a session

```bash
./system-prompt/command.sh          # menu: pick experiment, mode, finish line
source system-prompt/command.sh     # then: claude-crafted
```

The menu runs **before** `claude` starts, deliberately: 001 inferred a finish line and propagated it to two
subagents. Selecting the target in bash removes the judgement from the model, because there is no agent
present yet to skip the menu or reinterpret it.

Flags it passes, and why — all three are load-bearing and two were established by probe:

- `--system-prompt-file <experiment>/prompt.md` — the independent variable. **Note it is composed *into* the
  harness prompt, not substituted for it**, and the junction has no separator (`CLI for Claude.You are
  Claude Code`). Never open a prompt file by restating the Claude Code identity.
- `--permission-mode plan` — the structural brake. Suspected of voiding 003 and **refuted by probe**: a
  canary token emitted with and without it. Kept.
- `--setting-sources project` — drops user-level settings, where plugins live. Measured: a plugin skill flips
  YES → NO while the project's own `CLAUDE.md` survives. It does **not** drop the user-level `CLAUDE.md`;
  that needs `CLAUDE_CONFIG_DIR`, which relocates auth too.

## Scoring a run

```bash
python3 tools/session-timeline.py <log.jsonl> --label 002              # timeline + scorecard
python3 tools/session-timeline.py <a> <b> --label 002 --label 003      # comparison table
python3 tools/session-timeline.py <log> --canary QW-004-8da15a         # attribution check
./tools/watch-session.sh <log.jsonl> 300 logs/003/scores.tsv           # live, every 5 min
```

Every event is something **the harness recorded** — a message, an `enqueue`, a permission-mode change, a tool
call. Nothing is a judgement, so runs are comparable and any claim here is falsifiable by re-running the tool.
The timeline carries two counters: `f=` friction (what the operator types) and `r=` refusals (what they
click). They are counted separately because they move at different times — in 002 `r=` reached 4 seventy-four
minutes before `f=` left 1. A knee in either is what the timeline exists to find. Agent-side signals — duplicate
calls, retries, rare commands — are in `SIGNALS.md`.

## Contamination — hard rules

- **Never launch a run with cwd inside this repo.** `GOALS.md` states the hypothesis and each `results.md`
  carries pre-registered predictions. An agent under test that reads them performs compliance. Runs happen in
  a working repo.
- **A prompt must not describe its own design.** 001 opened by explaining its design principle, which handed
  over the hypothesis.
- **Never edit a frozen `prompt.md`.** A new prompt is a new directory. Editing one changes the independent
  variable under its own pre-registered predictions — which is also why 001–003 can never be given canaries.

## Traps that have already bitten

Each of these cost real rework. They are not hypothetical.

- **Archiving a log while its session still runs.** 002's was archived at 2,307 entries, re-copied at 2,326,
  and finished at **2,334**; 003's was archived at 1,391 and finished at **1,400**. Both times the omitted
  tail held the run's most important entries — 002's verbatim system prompt and PR #81, 003's exit interview —
  and both times the copy looked complete. Verify byte-exact prefix against the live file, confirm the session
  has ended, *then* copy.
- **Counts taken before the artifact stopped moving.** 002's figures were computed three times and moved every
  time (assistant 611 → 615 → 617). 003's moved twice more. Six instances in one day. Always state the width a
  figure came from.
- **Trusting an agent's account of its own run.** 002's exit interview claimed the operator's messages shortened
  toward the end; a word count refuted it — the last five got longer. 002's agent also described its own system
  prompt wrongly. An agent's self-report is a lead, never a finding.
- **Instruments that corroborate their own artefacts.** The timeline tool briefly counted
  `<task-notification>` blocks as human queued messages, which manufactured evidence *for* the queued-cluster
  indicator. Validate a new metric against hand-verified numbers before publishing it.

## Standing posture

**This repo's prose has a poor track record; its schemas, logs, frozen prompts and generated timelines do
not.** Four claims in `HANDOFF-2026-08-04.md` §5 were wrong. Several in `002/results.md` were corrected in
place, with the before-and-after kept rather than overwritten. Re-derive before trusting anything written
here, including this file.
