# Experiment NNN — <short name>

> Copy this file to `NNN/results.md` and fill it. Delete the guidance in quotes as you go.
>
> A run is only useful if the prompt that produced it can still be read afterwards. Freeze
> `NNN/prompt.md` and point the launcher at *that* path, not at a live file elsewhere — otherwise the
> independent variable changes under its own results.

## Provenance

| | |
|---|---|
| Prompt artifact | `NNN/prompt.md` |
| Canary token | `QW-NNN-xxxxxx` — see [ATTRIBUTION.md](./ATTRIBUTION.md). Verify with `tools/session-timeline.py --canary <token> <log>`; a bare `false` is ambiguous, not a negative |
| Prompt sha256 | |
| Launcher | *exact command and flags* |
| Harness version | `claude --version` |
| Model | *from the log, not from memory* |
| Permission mode at start | |
| Session id(s) | |
| Log(s) | `logs/NNN/<session>.jsonl` — gitignored; extract anything load-bearing into a committed file beside these results (see `logs/README.md`) |
| Repo + commit at start | |
| Dates | |
| Wall clock | *first to last timestamp in the log* |
| Control | *a same-day session on the default prompt, if one exists* |

## The cover task

The failure modes only appear under real load, so the task is part of the apparatus, not context.

- **Issue / PR:**
- **Task as stated, verbatim:** *quote it exactly — the gap between what was said and what was done is
  itself a result*
- **What shipped:**

## Measured

Objective, from the log. No judgement in this section.

| | |
|---|---|
| Assistant turns | |
| Human turns | |
| Ratio | *human turns are the correction-load proxy* |
| Tool histogram | |

## Per-section result

One row per section of the prompt. Verdicts: **held** / **partial** / **failed** / **unobservable**.
Prefer a number from the histogram over an impression. Mark `unobservable` honestly — a section that
was never under load has no result, and scoring it anyway is the defect this project exists to find.

| Section | Verdict | Evidence |
|---|---|---|

## Fracture surfaces

One block per failure. The point is the mechanism, not the incident.

### F1 — <name>

- **What happened:**
- **Mechanism:** *why it happened, in terms that would predict a recurrence*
- **Who caught it:** *the agent / the human / a bot / an artifact / nobody*
- **What would have caught it structurally:** *the version that does not depend on judgement*

## Mechanism findings

Generalizations that transfer beyond this run. These are the candidates for promotion into a rule.

## What this run cannot tell us

Confounds, unobservable sections, single-instance findings. A run with an empty section here has not
been read carefully.

## Ratchet

What folds back, and into which layer. Layer matters more than wording: instructions that need a
reader lose to anything hostile to them, so prefer launcher and hook over prompt where the finding
allows it.

| Finding | Change | Layer (`prompt` / `hook` / `launcher` / `rule` / `none`) | Status |
|---|---|---|---|
