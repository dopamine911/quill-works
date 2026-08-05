# Harness system-prompt evolution across model versions

**What this is:** a byte-sourced comparison of the Claude Code **harness** system prompt (Anthropic-authored —
not the operator's `CLAUDE.md`/rules) across Opus 4.7 / 4.8 / 5, establishing which behavioural sections are
model-conditional. It answers the recurring *"is 4.8 carrying Opus 5's action-bias prompt?"* with mechanical
captures instead of an agent's self-report.

Recorded 2026-08-05.

## Provenance

- **Method:** a logging proxy — `ANTHROPIC_BASE_URL` → local proxy → `api.anthropic.com` — captures the
  `system` field of each `/v1/messages` request. Not a self-report; byte-exact for what the CLI sent. The tool
  lives in the working repo at `715-109-spb-local-auth/.local/prompt-capture/` (machine-local, gitignored — the
  raw captures are **not** committed; the load-bearing content is quoted here).
- **CLI version:** `2.1.220` (`claude --version`); billing header `cc_version=2.1.220.ef5`. All three captured
  at the **same** version, so differences are model-attributable, not a harness bump (the confound in
  `experiments/TEMPLATE.md`).
- **Entrypoint:** `cc_entrypoint=cli` (interactive). A separate `sdk-cli` entrypoint (`claude -p`) composes a
  *different* prompt — see Caveats.
- **Capture unit:** one run per model, the **main-agent** request (the largest `system-*.txt`). A single
  interactive turn also issues title-generation and count-token calls, each with its own prompt — so "the
  system prompt" is a small family of prompts per turn, not one.

## The three-way delta (interactive / `cli`)

| Model | Main-agent system bytes | `# Delivering work` | `# Corrections` | Section architecture |
|---|---|---|---|---|
| **opus-4-7** | 18,656 | absent | absent | **Old format** — System · Doing tasks · Executing actions with care · Using your tools · Tone and style · Text output · Session-specific guidance · Environment · Scratchpad · Context management · Advisor |
| **opus-4-8** | 8,121 | absent | absent | **Terse format** — Harness · Session-specific guidance · Environment · Scratchpad · Context management · Advisor |
| **opus-5** | 11,224 | **present** | **present** | Terse format **+ Delivering work + Corrections** |

Cross-check at the `sdk-cli` entrypoint (earlier captures, same CLI version):

| Model | SDK system bytes | Delivering work / Corrections |
|---|---|---|
| opus-4-8 | 9,023 | absent |
| opus-5 | 12,359 | present |

Both entrypoints agree: **5 has the two sections, 4-8 does not.**

## Finding

The arc across versions is a rewrite, then a re-tuning — not incremental edits:

1. **4-7 → 4-8 is a full rewrite.** 4-7 runs the old verbose Claude Code architecture (Tone and style / Doing
   tasks / Using your tools, 18.6 KB). 4-8 replaced it with the terse `# Harness` format and roughly **halved**
   it (8.1 KB).
2. **4-8 → 5 re-adds action bias.** 5 keeps 4-8's lean base and adds `# Delivering work` (*"requested scope is
   the deliverable… keep building… Reserve blocking questions for [unsafe] cases"*) and `# Corrections`
   (*"Avoid unnecessary or excessive self-correction… don't ruminate or tally past errors"*).

So the model-conditional behavioural content **is** those two Opus-5 sections. 4-8 is the leanest of the three
and carries neither the old verbose sections nor the new action-bias ones.

## Relation to `GOALS.md`'s inversion table

The inversion-table quotes trace to specific sections, now located:

| `GOALS.md` quote | Lives in | Present in |
|---|---|---|
| "Reserve blocking questions… [unsafe]" | `# Delivering work` | opus-5 only |
| "keep building" / "Finish the whole task" | `# Delivering work` | opus-5 only |
| "don't ruminate… tally past errors" | `# Corrections` | opus-5 only |
| "give a recommendation, not an exhaustive survey" | `# Context management` | 4-8 and 5 |
| "Do not re-derive facts already established" | `# Context management` | 4-8 and 5 |

The sharpest "inversion" clauses are Opus-5 additions; the milder context-management ones are shared by 4-8 and
5. **"4.8 is a pitbull like 5" is not true at the prompt layer** — 4-8 is the leanest prompt of the three.

## What this does NOT establish (stated, not solved)

- **n=1 per model.** One capture each. Section *presence* is robust (a heading is there or it is not); *byte
  counts* are not — they include session-dependent parts (a `# Memory` block only when the memory dir is
  populated, `# Scratchpad Directory` when configured, tool-list size). Treat bytes as indicative, headings as
  the finding.
- **Entrypoint caveat.** These are `cli` (interactive). `sdk-cli` (`claude -p`) composes a different prompt
  (opens *"You are a Claude agent, built on Anthropic's Claude Agent SDK"* and omits sections). Cross-checked
  for 4-8/5 above; not captured for 4-7.
- **Prompt ≠ behaviour.** This locates *prompt* differences only. Whether a section changes *behaviour* is a
  separate question — and `GOALS.md` P1 already found the prompt layer has weak behavioural leverage.
- **Version pin.** True for `2.1.220` only. A newer CLI can move any of this silently; re-capture for currency.

## Correction kept visible

This finding was first asserted from an agent's **rendering** of its own context (*"I don't see those sections
in 4-8"*) — exactly the unreliable-self-report class `experiments/ATTRIBUTION.md` distrusts (002's agent
described its own prompt wrongly). It was then confirmed mechanically by the capture above. The rendering
happened to agree with the capture — luck, not vindication; the capture is the citable source, the rendering is
not.

## Reproduce

```bash
cd 715-109-spb-local-auth/.local/prompt-capture
./capture.sh claude-opus-4-8    # interactive (no -p)
./capture.sh claude-opus-5
grep -c '# Delivering work' captures/system-*-claude-opus-*.txt
```

Raw captures are machine-local (gitignored). Re-run to regenerate; confirm `cc_version` matches across models
before comparing.
