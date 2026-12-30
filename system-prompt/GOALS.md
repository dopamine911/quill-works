# Goals — the system-prompt track

## Why this track exists

Claude Code's default system prompt is tuned for autonomous long-running work. Its clauses are
near point-for-point inverted against how this practice wants to work:

| Intent here | Default harness prompt |
|---|---|
| Ask before continuing | *"Reserve blocking questions… for cases where proceeding would be unsafe"* |
| Surface rule conflicts | *"give a recommendation, not an exhaustive survey"* |
| Assume you are wrong; re-verify | *"Do not re-derive facts already established in the conversation"* |
| Notice your own drift | *"don't ruminate… or tally past errors"* |
| Frustration is a signal to stop | *"A follow-up question… is not, by itself, a signal that you got something wrong"* |
| Be terse | *"Finish the whole task… report completion only when fully done"* |
| Don't act unilaterally | *"state the concern in a sentence or two, then keep building"* |

That is not a tuning mismatch, it is an inversion — and it is not a defect in the harness. It optimises
for the case where nobody is watching. This track optimises for the case where someone is, and needs to
be able to own the code afterwards.

The friction is also structurally uneven. The system prompt is re-sent verbatim every turn, at full
fidelity, in the highest-priority position. `CLAUDE.md`, rules, and skills are injected **once**, into the
message history — the medium that gets summarized as context fills. Over a long session the harness
restates its position hundreds of times while the human states theirs once. That asymmetry gets worse with
session length, which is why longer sessions do not help the human side.

## What this track is trying to establish

**Primary:** whether replacing the system prompt — rather than layering rules on top of it — produces a
collaborator that stays steerable across a long session.

**Secondary, and possibly more valuable:** a characterised failure envelope for this model generation
under collaborative load. Where it breaks, by what mechanism, and which layer can hold it. Runs are
designed to be pushed to failure rather than to succeed.

## What counts as success

Not "the agent behaved well." The measurable target is **time-to-divergence** — how long before the
agent's self-generated direction outweighs the human's ability to redirect it. Prior generations sustained
multi-week sessions; the current one has been diverging inside a day.

Cheap proxy, available from any transcript: **the human-turn count.** Experiment 001 ran 10 human messages
against 253 assistant messages over 12.5 hours — one human message for every 25 agent messages, and no
corrections. (An earlier count of 128 human turns was wrong; see `experiments/001/results.md`.) That ratio is the
number to move.

The measurement instrument is the operator's judgement, deliberately. This is defensible rather than a
compromise: the quantity being measured *is* the operator's experience of the collaboration, so a metric
would be the proxy and the felt sense is the ground truth. Corroborated by 001 — an instrumented
self-assessment (`check-yo-self`, six mechanical signals, tiered verdict) produced a report and changed
nothing, while *"it's hard to know where we are because the stance is shifting"* was the accurate
diagnosis and the thing that actually redirected the session.

## Design principles, earned from runs rather than assumed

1. **A rule that needs a reader gets read by whatever frame is loudest.** Any instruction requiring
   judgement about *when* it applies will be interpreted by the surrounding context, which may be hostile
   to it. The test for every line: **could a reader who believes the opposite still comply?**
2. **Name an action and its trigger, never a disposition.** `Do not call the AgentTool unless the user
   requested it` held perfectly across a 12-hour run. `Ask before continuing` was violated repeatedly in
   the same run. The difference is shape, not importance.
3. **A prohibition that requires noticing an absence has no trigger.** Convert it to a classification that
   always emits a state. `zenflow:idea`'s Step 0 is the working form.
4. **Enforcement belongs at the launcher.** Everything in skill frontmatter — `hooks`,
   `disallowed-tools`, `model`, `effort` — is turn-scoped and clears on the next message. Session-long
   constraints exist only as `--tools`, `--permission-mode`, `--settings`, and `--system-prompt`. A
   constraint placed in a skill will lapse while appearing to hold.
5. **The frame must be as specified as the roles competing with it.** The attractor selects for
   specificity, not importance. A role arriving with output formats and a terminal state beats a framing
   with neither, instantly, with no deliberation available to catch it.
6. **Diagnosis is not action.** Self-monitoring whose terminal state is a report will produce reports. If
   stopping is the desired behaviour, stopping needs a deliverable attached.
7. **Effort and output are different axes.** Working longer is free; writing longer is not. Agent output
   becomes context that shapes the next turn and competes with the human's messages at roughly 20:1, so
   verbosity is not thoroughness — it is the agent outvoting the person steering.

## Layers available, weakest to strongest

| Layer | Scope | Enforcement |
|---|---|---|
| Prose in a skill or `CLAUDE.md` | injected once, decays | none — interpreted |
| System prompt (`--system-prompt`) | every turn, full fidelity | none — but sets the interpretive frame |
| `SessionStart` / `UserPromptSubmit` hook | every turn, unconditional | injects; still interpreted |
| Skill frontmatter | **turn only** | real but lapses next message |
| `PreToolUse` hook | session | **blocks** |
| `--tools`, `--permission-mode` | session | **capability absent** |

Prefer the lowest row a finding allows. A fix written into prose when it could have been a missing tool is
a fix that will fail on a day nobody is watching.

## Non-goals

- **Not making the agent more autonomous.** The opposite: the operator needs to know what code came out
  and where to go when it breaks at 2am, without studying a diff they did not write.
- **Not maximising output.** Capability is not the bottleneck. Steerability is.
- **Not a persona.** Roles are capability boundaries, not characters to inhabit. 001 F2 records what
  happens when a role is treated as an identity.
- **Not lab-grade evidence.** Synthetic tests cannot reproduce organic attention decay; that has already
  been tried and produced three null results against real-session observations. Better instrumentation of
  real runs will settle more than another controlled test.

## Method

Each experiment is one directory under `experiments/NNN/` holding the frozen prompt and
`results.md` filled from `TEMPLATE.md`; the session log stays in gitignored `logs/NNN/`. The launcher must
read the experiment's own `prompt.md` — if it reads a live file elsewhere, the independent variable changes
under its own results.

The loop: **run to failure → characterise the fracture → fold it into the lowest layer that can hold it →
run again and watch it fail differently.** A corpus that stops failing in new ways has stopped tracking
the model.
