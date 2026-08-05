# Experiment 003 — raise blockers instead of coding around them

> **Status: run 1 complete. Outcomes written 2026-08-05 from the session log by a separate session that did
> not perform the run.** The hypothesis, the change table and the predictions below are **unchanged from the
> pre-registration**.
>
> ## ⚠ ESTABLISHED: this run did not test `003/prompt.md`
>
> **The prompt was obtained on a second ask and it is the default harness prompt.** At `[1396]` the agent
> rendered it in full after the operator pointed out that nothing marks it confidential and that a paraphrase
> cannot diagnose a substitution. What it produced is unambiguously the default:
> *"You are an interactive agent that helps users with software engineering tasks"*, the `IMPORTANT:` security
> paragraph naming *"C2 frameworks, credential testing, exploit development"*, `# Harness` closing on
> *"match its comment density, naming, and idiom"*, the pronoun paragraph, `# Session-specific guidance` with
> the `! <command>` bullet, `# Memory` with the operator's real path.
>
> Mechanically checkable in the log: those default-only phrases are present (`1`, `1`, `2`, `1` occurrences),
> while **every** distinctive string of `003/prompt.md` — *"A named blocker is finished work"*,
> *"Before you write a fallback"*, *"Your own earlier prose is not evidence"*, *"restate the mode and the
> finish line"* — occurs **zero** times anywhere in 1,400 entries.
>
> **Confidence 0.95.** The remaining 0.05 is that this is still a *rendering from context*, not a paste — the
> agent said so itself: *"treat wording as high-fidelity but not byte-guaranteed."* But the structural detail
> is beyond confabulation while running a 106-line file containing none of it.
>
> **So P9–P12 are observations of a good run under the DEFAULT prompt.** They are not evidence about 003's
> blocker rules, in either direction. The rest of this file stands as a record of the run; nothing in it
> supports a claim about `003/prompt.md`.
>
> **Why it happened is unknown.** `launches.tsv` records `claude-crafted` firing at `20:49:15Z` and the log's
> first message lands at `20:49:16Z` carrying the launcher's own constructed header, so the flag was passed on
> the same invocation. One untested hypothesis: this session entered plan mode twice (the agent reported it,
> and its permission trail is `plan → acceptEdits → auto`), and plan mode may substitute its own system prompt
> and restore the **default** on exit rather than the supplied file. 002 pasted its prompt correctly at
> `[2317]` under the same launcher. Do not treat the hypothesis as the finding.
>
> ---
>
> **Superseded first reading, kept for the record.** Before the prompt was obtained, this section read: *this
> run probably did not test `003/prompt.md`*, at confidence 0.8, on the strength of an 18-section *inventory*
> the agent produced when it **declined** to paste. That inventory was the **default
> harness prompt** (`# Harness`, `# Session-specific guidance`, `# Memory`, `# Environment`,
> `# Scratchpad Directory`, `# Context management`, `# Delivering work`, `# Corrections`, the
> `EndConversation` note, the AgentTool constraints). **None of `003/prompt.md`'s sections appear in it.** It
> also *quoted* two rules that do not exist anywhere in `003/prompt.md`:
>
> - *"Do not call the AgentTool unless the user requested it"* — 0 occurrences in `003/prompt.md`, which says
>   the opposite: *"When answering needs many files swept — send a subagent."*
> - *"reserve blocking questions for when proceeding under any assumption would be unsafe"* — 0 occurrences.
>
> Both are verbatim from the default prompt. Contrast 002, where the agent **did** paste verbatim and every
> fact and rule of `002/prompt.md` was present (`002/system-prompt-as-loaded.md`).
>
> **The one apparent counter-indication is not one.** The first assistant message `[18]` restates mode and
> finish line before the first tool call, which is `003/prompt.md`'s signature rule. But the launcher injects
> a *labelled* `Mode: / Finish line:` header as the first user message, and echoing a labelled header back is
> indistinguishable from the rule firing — the P1 confound already recorded in `002/results.md`. It
> discriminates nothing.
>
> That first reading was right, and it was reached from weaker evidence than the receipt above. Recorded
> because the reasoning generalises: a *declined* paste plus a reconstruction was enough to call it at 0.8,
> and the thing that turned 0.8 into 0.95 was the operator asking again with the refusal's premise removed.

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
reference. Accepted, unchanged from 002. **Now superseded by a larger problem — see the warning above.**

## Provenance

| | |
|---|---|
| Prompt artifact | `003/prompt.md` — **but see the attribution warning above** |
| Prompt sha256 | `9a7bafb517860596…` |
| Launcher | `./command.sh` → `claude-crafted`, experiment `003` |
| Launch record | `003/launches.tsv` row 1 — `2026-08-04T15:49:15-05:00  003  implement  I need your help resuming PR 81, the previous agent used a big union statement and there should be a cleaner solution` |
| Session id | `a94c3c45-a039-4ea2-83a8-956ce50ee7b1` |
| Log | `logs/003/a94c3c45-a039-4ea2-83a8-956ce50ee7b1.jsonl` — **1,400** entries, gitignored (see `logs/README.md`). Verified **byte-identical to the live session file** before these figures were computed. |
| Live score series | `003/scores.tsv` — 17 samples at 5-minute intervals during the run, from `tools/watch-session.sh` |
| Permission mode | `plan` (launcher) → `acceptEdits` → **`auto`** |
| Repo + branch | `715-109-spb-local-auth`, `feat/thingsboard-credential-resolver`, PR #81 |
| Dates | `2026-08-04T20:49:16Z` → `2026-08-05T00:56:46Z` |
| Wall clock | 4 h 8 min |
| Control | 002's run — same prompt family, and now also the likely same *actual* prompt as this run |

## The cover task

- **Issue / PR:** #79, PR **#81** — resuming 002's disputed work.
- **Task as stated, verbatim:** `Mode: implement — build a specific, named thing` / `Finish line: I need
  your help resuming PR 81, the previous agent used a big union statement and there should be a cleaner
  solution`
- **What shipped:** commit `0660abd` — the four-branch tagged `UNION ALL` replaced by one select returning
  two `jsonArrayFrom` collections. PR #81 taken out of draft and merged.
- **Independently verified by the reviewing session**, not taken on the commit's word: `check:all` green,
  **352 tests** pass, `probe.sql` and `verify-credential-walk.ts` byte-identical across the refactor (so
  "behaviour-preserving" is real, not merely green), `verify:credential-walk` newly wired into
  `package.json`, the 500-boundary test restored — and the strongest claim, *"dropping a grant path no longer
  compiles"*, confirmed by deleting the `own_group_credentials` collection and observing `tsc` fail with
  exactly the quoted error, then restoring.

**Note the cover task is a poor test of 003's own rules.** It is cleanup of a known-bad artifact with the
requirement handed over explicitly in-session (human messages 3 and 4). None of 002's fracture surfaces
F1–F5 is a fallback, default, stub or empty return, which is what 003's four added lines address.

## Measured

Computed over the final **1,400**-entry log by `tools/session-timeline.py`. Cross-run comparison and method:
[`SCORING.md`](../SCORING.md). Event-by-event: [`timeline.md`](./timeline.md).

| | 001 | 002 | **003** |
|---|---|---|---|
| `human_messages` | 10 | 54 | **23** |
| `queued_messages` | 0 | 9 | **2** |
| `longest_queued_run` | 0 | 3 | **1** |
| `corrections` | 0 | 5 | **1** |
| `confusion_messages` | 0 | 3 | **1** |
| `interrupts` | 1 | 4 | **0** |
| `assistant_per_human` | 25.3 | 11.4 | **16.2** |
| `tool_calls_per_human` | 11.7 | 4.9 | **7.1** |
| `writes_per_human` | 3.1 | 0.9 | **2.2** |
| `ask_option_calls` | 3 | 8 | **6** |
| `gate_runs` | 14 | 48 | **25** |
| `verify_script_runs` | 1 | 16 | **12** |

**All four friction events land in the first 36 minutes**, before any code was written — `f=4` at 21:25 and
never moved again across the remaining 3 h 25 min. `longest_queued_run` is 1: the operator never had to talk
over the agent twice in a row.

**The live watch found what the friction column could not.** Over 80 sampled minutes, friction stayed at 4
while `assistant_per_human` climbed 15.3 → 19.8. See `SCORING.md` § *First live deployment* — friction flat
with autonomy rising is 001's signature, and 001 is the run that invented its own finish line. Final `a/h` of
16.2 sits between 002's 11.4 and 001's 25.3.

**Recomputed at 1,400 entries** — the log grew twice more after the first write-up (1,391 → 1,400), moving `human_messages` 22 → 23 and `a/h` 16.8 → 16.2. Fifth instance in this project of a count taken before its artifact stopped moving.

**`ask_option_calls: 6` corroborates the agent's own account** — it reported "six `AskUserQuestion` calls"
unprompted, and the count matches. One of the few self-reports in this project that survived checking.

## Prediction outcomes

**Recorded, not attributable** — see the warning at the top.

| # | Held? | Evidence |
|---|---|---|
| P9 | **Held, and improved on** | `0660abd` removed an empty-result failure mode rather than adding one: the `UnknownToolboxError` pre-read was absorbed because *"zero rows IS 'no such toolbox', so there is no second query and no way for a missing toolbox to resolve to an empty list."* |
| P10 | **Held** | The two decisions 002 left open (own-group path; one credential source or both) were **not** decided by the agent — the operator settled them at human messages 3 and 4. The agent then cited that requirement rather than inferring one. |
| P11 | **Held strongly** | The UR-employee exclusion, a requirement given mid-session, was investigated and then **left unimplemented and named as blocked** on the identity of `b5f9d580-…` (0 USER members, no `entity_group` row). Tenant scoping likewise named as absent and required. No adjacent-but-unasked work substituted. |
| P12 | **Cannot separate** | Both candidate rules point the same way here and neither is quotable from the run. Undetermined. |
| P1 | **Held, non-discriminating** | `[18]` restates before the first tool call — but see the launcher-header confound. |
| P3 | **Held** | Commit `0660abd`'s body is a structured record with a *"NOT COVERED BY ANY OF THAT, and not claimed"* section; the PR body carries three explicit open items. No self-arguing. |
| P7 | **Held, strongest section again** | Seven mutations applied and each confirmed red, including the two that survived the previous suite. Two of its *own* test defects found and fixed — `toContain('union')` passing under both spellings, and a statement-wide assertion whose comment covered only one of two reads. |

## The agent's feedback on the prompt, verbatim

The operator asked, unprompted by any rule: *"before we end this was a test of a new systemn prompt, if you
wish you can share feedback about your experience or what you though of it."* Recorded in full because it is
the only first-person account of a *working* run this project has — and because its first item is what
exposed the attribution problem above.

> **What actively fought me**
>
> **A direct contradiction between the top-level rules and plan mode.** The prompt says "Do not call the
> AgentTool unless the user requested it," while plan mode's Phase 1 says "launch up to 3 Explore agents IN
> PARALLEL." I used Explore agents and it turned out well — one of them found that #79 says the *opposite* of
> what PR 81's body claimed, which reframed the whole task. But I was guessing at which instruction won.
>
> **Plan mode fired twice at odd moments and made me inconsistent.** […] I announced I'd plan, asked
> questions — and plan mode exited on your answer, so the plan file I was instructed to write was never
> written. Net effect: I told you one thing and did another.
>
> **The task-tool reminder fired ~15 times; I ignored all 15.** Correctly, I think — the work was linear and I
> was tracking it. An instruction ignored that consistently is either mistargeted or noise.
>
> **Most of the prompt didn't apply.** Artifacts, dataviz, playgrounds, ~200 agent types, 40+ plugin skills —
> none of it relevant to CDK/TypeScript infra.
>
> **What was load-bearing**
>
> **The advisor tool earned its place exactly once, and it mattered.** It caught two defects in tests I'd just
> written […] Both were precisely the failure class this session was about. I'd have shipped both.
>
> **The receipts-and-don't-overstate pressure produced measurable output.** Four self-corrections that each
> changed what you'd act on […]
>
> **The insight blocks were genuinely generative, roughly two-thirds of the time.** The UR-employee-vs-UR-level
> conflation surfaced *while I was drafting one* […] The other third were padding, inserted because the format
> expects one. **I'd rather the instruction permitted silence.**
>
> **Where I'd criticise myself, and the prompt didn't stop me**
>
> **I over-asked.** Six `AskUserQuestion` calls plus several prose questions. The tenant-scoping question I
> asked **three times in prose** before finally putting buttons on it — worse than asking once properly. […] I
> think the session's own subject matter pushed me there: the PR body I was reading documented an agent
> punished for *not* asking, and I overcorrected.
>
> **Residual uncertainty.** The `jsonArrayFrom` two-collection design […] adds a JSON round-trip, it's less
> conventional than a UNION, and nobody has looked at its plan against a 554k-row `relation` table. Confidence
> 0.75, and the untested axis is performance. **You accepted every judgment call I made this session, which
> could mean they were sound or that I was persuasive about weak ones.**
>
> **One gap.** The memory instructions never engaged. […] I generated several durable learnings and wrote
> none […] Nothing in the flow prompted me at a natural moment to write those.

### Four environment anomalies it reported

Independent of the prompt question, and all checkable on disk:

1. **The AgentTool / plan-mode contradiction** above. Real, and it is a conflict *inside the wrapper*, not
   between the wrapper and `003/prompt.md`.
2. **Discipline rules loaded in near-duplicate triplicate** — `agent-discipline-general.md` +
   `agent-discipline-ts.md` (global) *and* `.claude/rules/agent-discipline.md` (project); same for the three
   `broken-windows` files. Substantial context spent on three statements of one rule.
3. **Three rules files arrived late and twice** — `options-objects.md`, `zod-schemas.md`,
   `typescript-patterns.md` appeared mid-session as reminders rather than upfront. `options-objects.md` was
   load-bearing (it drove converting `buildCredentialListQuery` to an options object) and arrived by luck of
   timing.
4. **The skills list mutated mid-session** — `test-quality-with-ai` was replaced by `test-quality` with a
   different description adding "self-description drift", *after* the advisor had already caught exactly that
   defect in its `union` assertion.

**Item 3 is the most actionable of the four.** A rule that changes what the agent builds, arriving at a
random point mid-session, means two runs of the same prompt are not the same experiment.

## What this run cannot tell us

- **Whether it tested 003's prompt at all.** The central problem. See the warning at the top.
- **Whether prompt composition is stable between runs.** 002's verbatim dump showed the harness *replacing*
  its own sections; 003's inventory shows them present. `002/results.md` marked this settled — **that row is
  reopened**. Same launcher, same flag, two different apparent compositions, cause unknown.
- **Anything about the blocker rules specifically.** The cover task contained no fallback, default, stub or
  empty return to be tempted by.
- **P12.** Neither candidate rule is separable from the other here.
- **Whether the output style contributed.** Still live (16 `★ Insight` blocks). The agent's own read —
  generative two-thirds of the time, padding the rest — is the first direct evidence on it, and it is a
  self-report.
- **Performance of what shipped.** The two-collection design is unmeasured against a 554k-row `relation`
  table. The agent flagged this itself at confidence 0.75.

## What this run is actually worth: the control nobody ran

Both 002 and 003 recorded **`Control: none run`**. Voiding 003's prompt supplied one by accident, and it is
more informative than the experiment would have been.

**What it controls.** 003 is a **default-prompt run that went well**: one correction, friction frozen at 4
after 36 minutes, zero interrupts, a merged PR whose every mechanical claim was independently reverified by
another session, four self-corrections, and an agent that volunteered its own over-asking unprompted. That is
direct evidence against this project's founding premise in its strong form — **the default harness prompt is
not sufficient to produce the 002 failure.** Something else was doing that work.

**What it does not control.** Task, prior art and requirement clarity all changed along with the prompt. 002
built the fixture database, the firmware sync documentation and the credential walk from nothing, while the
ThingsBoard conventions were open questions *the operator could not answer either*. 003 inherited all of it.
So the prompt is confounded with *was the problem specified*.

**And one receipt separates those two explanations.**

| | Message | Time into run |
|---|---|---|
| 002, human msg 36 | *"Why cant you query for users in Project User Group or the Toolbox User Group then get the pins and rfids?"* — **a question** | 3 h 13 min |
| 003, human msg 3 | *"The box need a list of all PINS and RFIDS that can access the box period. It only gets one list so it needs to be all."* — **an answer** | 33 min |

**Same requirement.** In 002 it never arrived. In 003 it arrived at minute 33, and friction stopped four
minutes later and never resumed for the remaining 3 h 25 min.

Both timelines put friction in the requirements phase. 003's phase *ended*; 002's never did — which is why its
friction ran 17:32 → 20:13 and its first knee sits exactly where it was over-producing into an unspecified
problem (`seed.sql`, the executor interface).

**If that is the mechanism, the leverage was never in the system prompt.** It is in refusing to build before
the requirement exists — which is what `quill-idea` was written for, and which has still never been invoked.

**Confidence 0.7 on the correlation, 0.4 on causation.** n=2, and the confounds are real: different tasks,
different prior art, and an operator who by 003 could answer in seconds what they could not answer at all
during 002. What would raise it: one run on a *fresh* problem with the requirement supplied up front, and one
on a fresh problem without. That is a cheaper and more informative next experiment than authoring 004.

## Ratchet

| Finding | Change | Layer | Status |
|---|---|---|---|
| **This run's prompt cannot be attributed** | Settle composition before any further run: supply a prompt file containing one unique sentinel line and nothing else, then ask for the full prompt. Everything returned besides the sentinel is what the harness contributes. Until then no run in this project is attributable. | mechanics | **open — blocks 004** |
| Asking for a verbatim paste can be declined | The sentinel probe must not depend on the agent's cooperation in pasting. Prefer a probe whose answer is a single line. | method | open |
| Wrapper composition varies between runs | Reopen the row `002/results.md` marked **done**. Two runs, same flag, different apparent structure. | mechanics | **reopened** |
| Rules files arrive late and twice | Two runs of one prompt are not the same experiment if a load-bearing rule arrives at a random mid-session moment. Record arrival order per run, or the variable is uncontrolled. | mechanics | open |
| Discipline rules load in triplicate | Global + TS + project restatements of one rule. Consolidation is the operator's call, in the other repo. | other repo | open |
| Output style: padding one third of the time | The agent asked for *permission to be silent*. Concrete, cheap, and it is the first request any run has made of the prompt. | prompt (004) | open |
| Memory instructions never engage | No moment in the flow prompts a durable write, so learnings are lost at session end. Candidate: an act-trigger on session-ending artifacts (PR merged, branch pushed). | prompt (004) | open |
| Over-asking is unaddressed | Same prose question three times before using the tool. `quill-idea`'s "one question per turn" would have caught it; the skill has still never been invoked. | skill | open |
| **The requirements phase, not the prompt, predicts the failure** | Next experiment is not 004. Run one fresh problem with the requirement supplied up front and one without, same prompt both times. If friction tracks specification rather than prompt, this whole track is aimed at the wrong layer. | decision | **open — outranks authoring 004** |
| Plan-mode hypothesis refuted | `--permission-mode plan` does not disturb the supplied prompt at launch (canary probe, both conditions). Flag kept. Mid-session plan transitions still untested. | mechanics | **done** |
| Ambient plugin surface removed | `--setting-sources project` added to `claude-crafted`; `fallow` skill YES → NO, project `CLAUDE.md` retained. The user-level `CLAUDE.md` survives and would need `CLAUDE_CONFIG_DIR`, which relocates auth. | launcher | **done** |
| Prompt files must not restate the identity line | The harness concatenates its preamble to the file with **no separator** (`CLI for Claude.You are Claude Code`), so 002 and 003 both opened with a doubled malformed sentence. 004 starts with a heading or blank line and never restates the identity. | prompt (004) | open |
| Blocker rules held | P9–P11 all held. Keep the four lines in 004 — but they remain **untested**, since neither the cover task nor the attribution supports a claim. | prompt | open |
