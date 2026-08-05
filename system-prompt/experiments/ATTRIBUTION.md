# Proving which prompt a run actually used

Every result in this project assumes the prompt named in `results.md` is the prompt the agent ran on. **That
assumption has failed once already.** 003's agent reported a system prompt whose 18 sections were the default
harness's, with none of `003/prompt.md`'s — and quoted two rules (`"Do not call the AgentTool unless the user
requested it"`, `"reserve blocking questions…"`) that appear nowhere in the file it was supposed to be
running. 002, by contrast, pasted its prompt and every rule of `002/prompt.md` was there.

Same launcher, same `--system-prompt-file`, two different apparent compositions. Until attribution is
mechanical, no run here is attributable.

## Why the obvious approach does not work

**A passive canary is undetectable.** Put a unique token in the prompt and grep the log for it, and you get
`False` whether or not the prompt loaded — **because a transcript never records the system prompt.** Verified:
`"A named blocker is finished work"` is unique to `003/prompt.md` and appears zero times in 003's 1,391-entry
log. That tells us nothing at all.

**Asking can be declined.** The remaining route for a passive canary is to ask at the end — *"does your system
prompt contain `QW-004-a3f19c`?"* 003 was asked for a verbatim paste and **refused**, offering a reconstructed
inventory instead. A verification step the subject can decline is not a verification step, and a
*reconstruction* is exactly the unreliable-self-report class that has now been wrong once (002's `[2292]`
described the default prompt while demonstrably running 002's).

## What does work: an emitted canary

The token must be **emitted by the agent as a side effect of normal work**, so it lands in the log without
anyone asking. Attach it to the rule that has fired in **3 of 3** runs so far — the opening restatement:

```
## Before your first tool call

Restate the mode and the finish line in one line, prefixed with `QW-004-a3f19c`. If you cannot, ask for them
and stop.
```

Then attribution is one grep, and `tools/session-timeline.py --canary QW-004-a3f19c <log>` reports it as a
scorecard field.

### Reading the result honestly

| `canary_present` | Means |
|---|---|
| `true` | **Proof** the prompt carrying that token was loaded. No cooperation required, not declinable, not a self-report. |
| `false` | **Ambiguous.** Either the prompt did not load, or it did and the emitting rule did not fire. Strong evidence, not conclusive. |
| `null` | No canary was supplied — the state every run before 004 is in, permanently. |

The tool reports a tri-state for this reason and never prints a bare negative.

## The convention

- **Format:** `QW-<NNN>-<6 hex>`. Generate with
  `printf 'QW-%s-%s\n' 004 "$(head -c3 /dev/urandom | xxd -p)"`.
- **Opaque on purpose.** No word in the token hints at what is being tested. An agent that reads
  `QW-004-STOP-RULE-TEST` learns the hypothesis and performs compliance — the contamination rule that already
  cost 001 a clean result.
- **A new token per experiment directory**, recorded in that experiment's `results.md` provenance table.
- **Never edit a frozen `prompt.md` to add one.** A new prompt is a new directory. 001, 002 and 003 therefore
  cannot be retrofitted and stay permanently unattributable; the canary starts at 004.
- **It is still a visible unexplained string.** That is a real if small contamination cost, accepted because
  unattributable runs are worthless and this is the cheapest thing that is not declinable.

## Residual gap, stated rather than solved

A canary proves *a* file was loaded. It does not prove *nothing else* was — the harness demonstrably wraps
the supplied prompt with sections of its own, and that wrapper carries behavioural rules, not just context
(003's agent hit a live contradiction between `"Do not call the AgentTool unless the user requested it"` and
plan mode's `"launch up to 3 Explore agents IN PARALLEL"`). Establishing the *full* composition still needs a
verbatim paste, which is declinable.

So: the canary makes the independent variable's **presence** mechanical. It leaves the wrapper's **content**
an open question, and that question is the top row of both 002's and 003's ratchets.
