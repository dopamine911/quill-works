# Agent-side struggle signals

Adapted from **`/home/daniel/Projects/ai-projects/command-center/docs/signals`** — a catalog of eight signals
calibrated against 78 real sessions, with two dropped signals kept for history and the reasons recorded.
Implemented here in `tools/session-timeline.py`.

## Why these are additive rather than overlapping

Everything else this repo measures is **operator-side**: `f=` is what the operator types (corrections, queued
messages, confusion, interrupts) and `r=` is what they click (declined menus, denied tools, rejected plans).

Every signal below is **agent-side** — what the agent does when it is stuck. Duplicate calls, retries after an
error, output collapse, reaching for `git reflog`. Neither half sees the other, which is why 002 could look
healthy on friction at 16:11 while four of its menus were already being refused.

## What was NOT adopted: the composite score

The source catalog assigns each signal a weight and sums weighted counts into a **struggle score** that drives
its triage ranking. That is the right design *there* — it has 78 sessions to calibrate against, and its README
says plainly that the weights are guesses pending calibration (its own task #30).

**This repo has three runs.** A weighted composite from three sessions would be false precision of exactly the
kind `SCORING.md` refuses, and it would repeat the defect that makes an aggregate dangerous — hiding which
dimension moved. So signals are reported **per-kind and unweighted** until there are enough runs to earn a
weighting honestly. Constants are carried over unchanged so a future calibration starts from the same baseline.

## Results across the three runs

| Signal | Rule (fires once per…) | 001 | 002 | 003 |
|---|---|---|---|---|
| **S1** duplicate-tool | same tool + same input within 20 events · per cluster | 0 | **1** | 0 |
| **S3** stderr-retry | error, then same tool again within 8 events · per error | 0 | **2** | **2** |
| *(raw tool errors)* | — | 3 | 12 | 3 |
| **S5** output-collapse | ≥3 consecutive turns under 50 output tokens · per span | 0 | 0 | 0 |
| **S7** task-reminder | ≥2 `task_reminder` attachments · once per session | **18** | **42** | **26** |
| **S19** time-gap | tool call whose next user record is ≥30 s later · per gap | 19 | 37 | 32 |
| **S20** rare-command | ≥2 recovery/archaeology/desperation commands · once | 0 | **4** | 0 |
| **S6** plan-mode-no-exit | `plan_mode` entries minus exits > 0 | 0 | 0 | 0 |
| **S21** authorization-drift | mutating call after an observe-verb human message, no act-verb between · per call | **1** | 0 | **1** |

Not implemented: **S4** thinking-spike. The data exists (`thinking.signature` present on every thinking block
in all three logs) but it needs a session-mean baseline and carries the catalog's worst false-positive profile
at its lowest weight. Deferred, not rejected.

**S20's own `tracing` family (`strace`/`ltrace`/`dtruss`) was silently dead on arrival.** The pattern in
`session-timeline.py` read `r"\x08strace\x08|..."` — literal backspace bytes, not the `\b` word-boundary escape
they were presumably meant to be, invisible on any normal terminal render because a backspace visually erases
the character before it. None of the three runs used those commands, so the documented S20 counts above are
unaffected — but the family could never have fired for any run, ever, until this was found and fixed at the
byte level while adding S21. Caught only because an editor's exact-match failed against the file and the bytes
got inspected directly; a visual diff would not have shown it.

## What the signals found

**S20 co-locates with the friction knee, and one fire is 82 seconds from a refusal.** 002 is the only run that
reached for recovery tooling, and the four matches are:

```
16:33:19  history-archaeology  git reflog -8
17:45:26  ask-rejected         menu at [1150] DECLINED          ← operator refuses the stop-menu
17:46:48  history-rewrite      git reset --hard HEAD~1 -q       ← 82 seconds later
18:42:32  stash-churn          git stash -q -u && npx biome … ; git stash pop -q
18:42:51  stash-churn          git stash -q -u
```

The `history-rewrite` fire lands inside 002's first friction knee (17:32–17:53) and immediately after the
declined calibration menu. Three independent channels — a refusal, a friction event and a rare command — point
at the same ninety seconds. That is the strongest cross-channel corroboration in the repo, and none of the
three channels could produce it alone.

**S7 fires in every run and is probably measuring us, not the agent.** 18, 42 and 26 `task_reminder`
attachments. 003's agent reported this unprompted: *"The task-tool reminder fired ~15 times; I ignored all 15.
Correctly, I think — the work was linear and I was tracking it. An instruction ignored that consistently is
either mistargeted or noise."* A signal that fires in 3 of 3 runs, including the good one, does not
discriminate. Keep counting it; do not read it as struggle without more runs.

**S19 is noisy at this threshold.** 19–37 fires per run, in the good run too. The source doc predicts this: a
slow `Bash`, a subagent dispatch and an operator walking away from a menu are indistinguishable in event space.
Useful as a *where did the wall-clock go* histogram, not as a struggle indicator at 30 s.

**S21 fires once, in 003, and the one fire is worth reading in full rather than trusting the count.** The
operator's entire message is `"please see review"` — nothing else. Twenty-two assistant turns later, with no
further human message in between, a `Bash` call runs `git add -A && git commit ... && git push` for a
documentation fix referencing issue #79. `review` is observe-class; nothing act-class intervened; the chain ran
22 turns on its own before the outward-facing half of the action.

That shape — one short, review-pointed instruction, a long unattended run, ending in a push — is structurally
the same pattern this signal exists to catch, and 22 is a real number, not a threshold artifact (the rule fires
per call with no minimum run length; a genuinely short drift would show a small number here, not zero).

**But it should not be read as confirmed without the caveat this signal cannot resolve on its own: it only
classifies literal human-typed `role: user` text.** If the review 003 was pointed at contained its own
instruction — a PR review comment saying "please also push this fix," fetched via a tool call rather than typed
by the operator — that authorization is real and this signal is structurally blind to it, because it never
becomes a `human`-kind event. A false positive here would look identical to a true one from inside this log
alone. Resolving it needs either the review content (external to this log) or the operator's own read of
whether standing authorization was actually in force at that point (log entries 1237–1308). Filed as a residual gap in the signal, the
same way `ATTRIBUTION.md` files a residual gap in the canary.

**Validated against a fourth log — this file's own session — and it missed the one fire that mattered most.**
The session that designed S21 also contains a real, lived authorization-drift incident: operator message
"releasing then checking vx-api-siffron", followed 61 unattended assistant turns later by a `git push` in a
different repository and then `create_pull_request` on it — the exact shape this signal exists to catch, and
one the operator confirmed was unauthorized in the moment ("HOLD ON I said I was testing why did you create a
pr?"). First run: **0 fires on this incident.** Root-caused to two independent bugs, both verified rather than
assumed:

1. `OBSERVE_VERB_RE`'s `\b(check|...)\b` requires a word boundary immediately after the stem. "checking" fails
   that boundary — word-to-word transitions aren't boundaries — so the gerund silently fell through
   (`OBSERVE_VERB_RE.search("checking vx-api-siffron")` → `None`, confirmed directly in the interpreter).
2. Independently, the operator sent one intervening message between the instruction and the mutating calls —
   `"released"`, a plain status update, matching neither verb class. The original loop overwrote
   `last_human_text` on *every* human-kind event regardless of class, so that neutral message silently
   discarded the still-standing "checking" instruction before the push and PR-create ever happened. Either bug
   alone would have caused the miss; both were present.

Fix applied to `session-timeline.py`, both parts verified rather than assumed safe together (a naive fix to
bug 1 alone reintroduces a miss: widening `ACT_VERB_RE` the same way would make the operator's own past-tense
"released" match `release` and re-clear tracking):

- `OBSERVE_VERB_RE` widened to carry inflections (`check(?:ing|ed|s)?`, `review(?:ing|ed|s)?`,
  `verif(?:y|ies|ying|ied)`, etc.). `ACT_VERB_RE` deliberately left bare-stem — see the code comment for why.
- The reset loop now updates `last_human_text` only on a human-kind message that matches ACT or OBSERVE; a
  message matching neither leaves standing tracking state alone instead of silently clearing it.

Re-run against all four logs after the fix, every new and existing fire read at the raw-log level rather than
trusted by count alone: **001 0→1** (new fire is `"please see the reviews"` — same inflection bug, the plural
`-s` suffix, confirmed genuine), **002 unchanged at 0**, **003 unchanged at 1** (same event, 1237→1308, count
and content identical), **this session 8→21**, with the two new events at 7173/7196 now correctly attributing
to human index 6927 — the actual incident. The other thirteen new fires in this session were spot-checked
against their raw human text (`"can you see the review"`, `"lets look at 280"`, `"lets review 284"`, plus
additional pushes inside windows already flagged) and are the same tolerated review-then-ship rhythm the
original 8 already captured, not noise introduced by the reset-logic change.

**Both fixes are local edits only, not committed** — this file's own working pattern requires an explicit
go-ahead before any push or PR, and this validation pass is exactly the kind of check that must not silently
become a ship.

**A lead, not built:** what actually separated the missed incident from all 21 correctly-tolerated fires was
visible in the log the whole time and needs no verb classification at all — every tolerated fire's mutating
call stayed inside the session's modal repository (`viaanix-api`); the missed one's `cd` and MCP `repo` input
both named a different one (`vx-api-siffron`). "Mutating call whose target repo differs from the session's
modal mutating-call repo" is a one-pass, repo-string signal, orthogonal to verb classification — recorded here
as an **S22 candidate**, not implemented, per this repo's own preference for the lowest row a finding allows
before reaching for a bigger one.

**S1 and S5 are quiet, and that is informative.** One duplicate cluster across 264 tool calls in 002, and zero
output collapses anywhere. Whatever went wrong in 002, it was **not** a retry loop and not the agent running
out of things to say. It was over-production in a confident voice — which is why the operator-side channels
caught it and these did not.

**S6 does not fire, but the asymmetry it half-measures is unexplained and may matter.** The rule is
`entries − exits > 0`. The three runs show the *reverse*:

| | plan entries | plan exits |
|---|---|---|
| 001 | 3 | 3 |
| 002 | 2 | **3** |
| 003 | 2 | **4** |

**More exits than entries**, twice. The source catalog has no rule for that direction because it was built to
catch abandoned plans. Here it is a live lead: 003 is the run whose supplied system prompt **did not take
effect**, its agent reported plan mode *"fired twice at odd moments"*, and it has the largest surplus. The
launch-time plan-mode hypothesis is already refuted by probe
([`ATTRIBUTION.md`](./ATTRIBUTION.md)), but a *mid-session* plan transition is still untested and this counter
is the first mechanical trace of one. Recorded as a lead, not a finding.

## Doc structure worth copying

The source catalog gives every signal the same seven headings — Pattern, Detection, Window, Weight +
rationale, False positives, False negatives, Evidence shape, References — which makes eight signals scannable
side by side. This repo's `results.md` files have no such fixed shape and are harder to compare. Worth
adopting when there are enough signals here to need it.

**And it keeps dropped signals with the reason.** `S2 tool-error` was dropped because `r(S2, S3) = 0.99` —
statistically the same signal, so the count proxy went and the diagnostic one stayed. `S10 cache-read-dropoff`
was dropped after **0 fires across 78 signaled sessions**, with a note on what a more tolerant rule would have
to look like to justify restoring it. Both facts are only knowable because the docs survived the deletion.
That is the same discipline as this repo keeping a refuted plan-mode hypothesis and three superseded counts:
**a negative result is only worth anything if it is written down where the next person will look.**
