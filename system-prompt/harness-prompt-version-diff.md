# What changes between model versions in the harness prompt

A line-level comparison of the Claude Code harness system prompt across twelve model ids, derived from the
**clean** captures in `tools/prompt-capture/captures/clean/`. Companion to
[`harness-prompt-evolution.md`](./harness-prompt-evolution.md), which establishes the corpus and its provenance;
this file is only about the deltas.

Recorded 2026-08-05.

## Method

- **Corpus:** clean captures only — `capture.sh` with `--exclude-dynamic-system-prompt-sections`, so cwd, env,
  memory paths and git status are stripped and byte counts are comparable across models. CLI `2.1.220`,
  `cc_entrypoint=sdk-cli` throughout.
- **Selection:** the largest non-empty `system-*.txt` per model directory.
- **Normalisation before diffing:** the model id replaced with `MODEL_ID`, the *"the model named X."* phrase with
  `MODEL_NAME`, and the billing header line dropped. Without this every pair differs trivially and the real
  deltas are buried.
- **Counts** are unified-diff added/removed lines at zero context.

## Every model is distinct

Twelve ids, twelve different normalised hashes. **No two models share a prompt**, even after removing the id and
the self-description. Any expectation that several ids alias to one prompt is wrong for this corpus.

## Three architectures, not two

| Architecture | Headings | Models |
|---|---|---|
| **Verbose** | `# System` · `# Doing tasks` · `# Executing actions with care` · `# Using your tools` · `# Tone and style` · `# Text output` · `# Session-specific guidance` · `# Environment` · `# Context management` (+ `# Advisor Tool` in some) | opus-4-5, 4-6, 4-7 · sonnet-4-5, 4-5-20250929, 4-6, 4-8, 5 · haiku-4-5 |
| **Terse** | `# Harness` · `# Environment` · `# Context management` · `# Advisor Tool` | opus-4-8, opus-5 (+2 sections) |
| **Terse-Fable** | `# Harness` · **`# Communicating with the user`** · `# Environment` · `# Context management` | fable-5 |

`# Session-specific guidance` is in **every** verbose prompt and **no** terse one. `# Communicating with the
user` appears in **fable-5 only** — no other model has it. The earlier two-cluster reading missed that.

## Version-to-version deltas

| Transition | + | − | Lines | What it is |
|---|---|---|---|---|
| opus-4-5 → 4-6 | 18 | 1 | 84 → 101 | Gains `# Advisor Tool` |
| opus-4-6 → 4-7 | 2 | 2 | 101 → 101 | **Two lines. Effectively identical** |
| **opus-4-7 → 4-8** | **10** | **64** | **101 → 47** | **The rewrite.** Verbose architecture deleted wholesale |
| **opus-4-8 → 5** | **20** | **5** | **47 → 62** | Action bias added on the terse base |
| opus-4-8 → fable-5 | 22 | 16 | 47 → 53 | Sibling terse variants, not a lineage |
| sonnet-4-5 → 4-6 | 19 | 2 | 84 → 101 | Gains `# Advisor Tool` — mirrors opus-4-5 → 4-6 |
| sonnet-4-6 → 4-8 | 2 | 20 | 101 → 83 | **Loses** `# Advisor Tool` |
| sonnet-4-8 → 5 | 21 | 3 | 83 → 101 | Gains it back |
| **opus-5 → sonnet-5** | **65** | **26** | **62 → 101** | **Same generation, different architecture** |

### Four things these numbers say

**1. The Opus rewrite is a single event at 4-7 → 4-8, and it is a deletion.** 64 lines removed against 10 added,
101 → 47. Everything before it (4-5 → 4-6 → 4-7) is additive and small; 4-6 → 4-7 differs by **two lines** and is
effectively the same prompt. So the "arc" across Opus 4.x is one discontinuity, not gradual drift.

**2. Opus 5 is 4-8 plus a defined block.** 20 added, 5 removed. The additions are `# Delivering work`,
`# Corrections`, three `# Environment` lines (model name, knowledge cutoff, the model-ID roster), a
confirm-before-irreversible line, a mid-conversation-system-turns line, and two negative tool constraints:

> `Do not call the AgentTool unless the user requested it`
> `Do not use workflows or deep-research unless the user requested it`

Those two are worth noting because they are **the only prohibitions of their kind in any captured prompt**, and
they exist only for opus-5.

**3. The Sonnet line is not a progression at all — `# Advisor Tool` comes and goes.** 4-5 lacks it, 4-6 gains it,
4-8 loses it, 5 gains it back. Same oscillation across Opus 4-5 → 4-6. **Treat this section as
capture-conditional, not model-conditional:** it documents a tool, and tool availability is a property of the
session, not of the model. It is the one heading in this report I would not build an argument on.

**4. Generation does not predict architecture.** opus-5 → sonnet-5 is the largest delta in the table — 65 added,
26 removed, 62 → 101 lines — between two models of the same generation. sonnet-5 is a *verbose* prompt, closer to
sonnet-4-6 than to opus-5. So "the 5 generation behaves like this" has no support at the prompt layer; the unit
that carries a prompt is the **model id**, not the family or the generation.

## What this does not establish

- **`sdk-cli` only.** Every capture is `claude -p`. The interactive prompt an actual working session uses is not
  in this corpus, and `harness-prompt-evolution.md`'s interactive table shows different byte counts for the
  models it covers. Nothing here transfers to `cli` without new captures.
- **Requested ≠ served.** Nothing reads the response, so an id that silently falls back to a default variant is
  indistinguishable from one genuinely tuned that way. The mildest evidence against fallback is that
  `sonnet-4-5` and `sonnet-4-5-20250929` differ (26 bytes, same architecture) rather than being identical — but
  a CLI predating a model's launch is the only decisive test.
- **n=1 per model.** One capture each. Heading presence is robust; a two-line diff (opus-4-6 → 4-7) is at the
  resolution where a single capture cannot distinguish a real difference from noise.
- **Prompt ≠ behaviour.** This locates text differences. Whether any of them changes what a model does is a
  separate question, and `GOALS.md`'s own runs found the prompt layer has weak behavioural leverage.
