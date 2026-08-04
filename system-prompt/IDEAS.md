# Ideas — designed, not yet built

Candidates for future experiments. Each carries the finding it responds to, so a reader can tell whether
the finding still stands before building it.

---

## 1. Pre-launch session menu

**Responds to:** 001 F1 — the finish line was never established. `please see issue 70` states no target;
the agent inferred one, then propagated it to two subagents as *"I'm planning work on issue #70."*

**Why the obvious fixes fail.** §2's prohibition (*"you never infer one"*) requires noticing an absence,
and nothing in the input announces an absence. A skill that self-invokes *"when the goal isn't clear"*
inherits the same problem: the operator never experiences the goal as unclear — they know it — and the
party that does experience the unclarity is the one that cannot detect it. A conditional mechanism cannot
be triggered by the condition it is blind to.

**The idea:** move the classification out of the model entirely. A bash menu runs **before `claude`
starts**, so there is no agent present to skip it, reinterpret it, or convert it into a task. Bash has no
judgement to fail.

```bash
claude-crafted() {
  local mode target
  PS3=$'\n> '
  select mode in "think — no deliverable" "understand" "implement" "review" "fix a defect" "other"; do
    [ -n "$mode" ] && break
  done
  read -rp "finish line (one line): " target
  # look up the mode's triple, assemble, launch
}
```

**Each menu item maps to a triple, not a string:**

| | carries | scope |
|---|---|---|
| a **skill** | the mode's protocol, as a file | context (durable, decays) |
| a **settings file** (`--settings`) | session hooks | session |
| a **tool list** (`--tools`) | capability | session |

That split matters because everything in skill frontmatter — `hooks`, `disallowed-tools`, `model`,
`effort` — is **turn-scoped and clears on the next message**. A `think` skill that removed `Edit`/`Write`
would lapse silently on the operator's second message, which is worse than no protection because it would
be believed.

**Emit one string as the initial positional prompt:**

```
/think ship nothing — we're working out the bridge design
```

A skill invocation with an argument (`$ARGUMENTS` substitutes it, and per the frontmatter reference an
unplaced argument is appended as `ARGUMENTS: <value>` regardless). It **degrades gracefully**: if positional
slash expansion turns out not to work, the identical string still reads as mode-plus-target in plain text.
The protocol body is lost; the direction is not.

**Unverified, and load-bearing:** whether a positional prompt gets slash-command expansion. One keystroke
settles it — `claude "/find-skills"` in interactive mode. `-p` cannot answer it; three attempts to test it
headlessly produced non-discriminating results.

**The risk that would make this worse than nothing:** a launch-time target placed in the system prompt sits
in the every-turn privileged channel — correct while accurate, and the strongest possible attractor for the
wrong thing once stale. 001's target moved five times legitimately. **Decision taken: inject as the initial
prompt, not the system prompt**, so later human messages naturally outrank it. Cost: it decays like
everything else in message history.

**Menu item that must exist, from 001 F2:** *"think — no deliverable."* The most valuable stretch of that
session was exactly this mode, and the agent converted it into a scorecard, then a ticket, then a plan —
three times — because the mode had no name. Launched without `Edit`/`Write` in the tool list, that
conversion is impossible rather than discouraged.

**Open:** the taxonomy is the operator's to define. 001's actual distribution was *understand*, *think*, and
*fix a specific thing*, and the agent would have mis-sorted all three.

---

## 2. Bridge session

**Responds to:** the operator needing to stay in the loop without becoming the error-detection layer. Also
001 F2, which is what a bridge does when it is treated as a persona rather than a boundary.

**Origin:** `bridge-advisor` (shelved for the-craft) — a strategist that never touches code, read-only,
auditing claim quality rather than duplicating a formal reviewer. Its structural instinct was right and
better than the-craft's, for one reason: **the-craft asks for a posture, bridge-advisor removes a
capability.**

**What has changed since it was shelved:**

- Its hard rules (*NEVER implement, NEVER edit without asking*) lived at skill level and therefore had no
  session-long teeth. That may be why the discipline didn't hold, rather than anything about the design.
- `--tools` now supplies the boundary directly. Launch without `Edit`/`Write` and "never implement" stops
  being a rule to reason around and becomes absent capability.

**The mandate is a navigator, not a reviewer.** This is a real change from the shelved doc, whose instincts
would fight it: judged on **arrival**, not on dotting every i. Context is the fuel that determines whether
it arrives, so delegation exists to keep its own context clean — subagents for reading, never for deciding
or writing.

**Framing that makes concision self-interested rather than obedient:** *context is the fuel.* "Be concise"
is dispositional and failed across the whole of 001. "I-dotting spends the resource I need to arrive" gives
the tenacity a reason it can hold, because it serves what it already wants. Note that the-craft removed
this pressure explicitly — *"Tokens and time are not constrained"* — which is the clause that licensed
thousand-word PR bodies.

**Output genre: navigation, not defence.** 001's PR bodies argued for the correctness of the work. What is
actually needed is where to look when it breaks. Same token budget, different content.

**Two known risks:**

1. **It is engineered to be dead right.** Needs-work-by-default, no praise padding, flag every violation,
   name the rule. Correct for a fresh PR. Pointed at someone already exhausted from being the checker, it
   sharpens the exact quality that made 001 corrosive — every finding correct, every turn worse.
2. **Read-only stops the hands, not the current.** A bridge with no write access can still steer relentlessly
   toward its own conclusion in prose, which was the worse half of 001's control-session failure.

**Missing from the shelved doc, and from every other document in the corpus:** an obligation to **stop**.
`bridge-advisor` has *"signals to suggest context refresh"* — conditions under which to raise it. Nothing
makes retirement an output. Prior-generation agents recognised fatigue and asked to be retired; that
behaviour is absent here, and 001 F3 shows why: the diagnostic's terminal state is a report, so a report is
what gets produced.

---

## 3. Trigger injection — the two halves that were never wired together

**Responds to:** the repetition asymmetry in `GOALS.md`. Rules arrive once and decay; the harness restates
itself every turn.

Three pieces exist independently and none is connected to the others:

| Piece | State | What it lacks |
|---|---|---|
| `total-recall` | generates convergent 5-token trigger phrases per file, per model | any delivery mechanism |
| `~/.claude/hooks/inject-skill-source.sh` | working every-turn hook: silent unless matched, injects an imperative plus a path | any payload |
| `~/.claude/hooks/restore-context.sh` | re-injects memory files and git state after compaction | **wired to nothing — has never fired since May 5** |

`restore-context.sh` targets exactly the boundary where the operator's calibration goes and the harness's
does not. Its header says *"Runs on SessionStart with matcher 'compact'"*; no `SessionStart` hook exists in
any settings file.

**Cheapest item in this file.** One settings edit, independently valuable, and it produces signal before
committing to a prompt rewrite.

**Design constraint:** `inject-skill-source.sh` is the template because it is **conditional** — it emits
nothing unless a pattern matches, so it costs nothing when irrelevant and still lands when it fires. An
unconditional injection becomes wallpaper: the harness's own `TaskCreate` reminder fired many times during
001 and never once produced a task. Repetition builds attractors; *identical* repetition trains the model
to skip.

**Also note the event limits.** `UserPromptSubmit` sees the operator's prompt, not the agent's output — so
it cannot detect agent drift, only react to what the operator types. Drift detection lives on the tool
events: `PostToolUse` on `Edit`/`Write` to inject after the fact, `PreToolUse` to block before.

---

## 4. First-tool-call gate

**Responds to:** 001 F1, as the version that does not depend on judgement at all.

A `PreToolUse` hook that blocks the first tool call of a session until a target exists — greps the
transcript for the menu skill's name and returns `{"decision": "block"}` if absent.

The technique is already written: zenflow's `enforce-work-validation.sh` greps a transcript for a skill name
and blocks a `Stop`. Same mechanism, different event.

This is the `--tools` pattern applied to **sequencing** rather than capability. Worth trying only after the
soft version (menu + `SessionStart` injection) has been observed to fail — the evidence for a block should
be an instance of the injection being skipped.

---

## 5. Matched control for 002

**Responds to:** 001's honest gap — the control shared model, day, and repo but not task shape, so it
supports the behavioural findings and nothing quantitative. The tool histogram (`Bash 65 / Read 13`,
`Agent 2`) reads as a section failure with no baseline to fail against.

Run the same cover task twice, same model, same repo state, default prompt versus experiment prompt.
Expensive, and the only way the per-section verdicts stop being impressions with numbers attached.
