# Harness system-prompt evolution across model versions

**What this is:** a byte-sourced comparison of the Claude Code **harness** system prompt (Anthropic-authored —
not the operator's `CLAUDE.md`/rules), establishing which behavioural sections are model-conditional. It answers
the recurring *"is 4.8 carrying Opus 5's action-bias prompt?"* with mechanical captures instead of an agent's
self-report.

Two bodies of evidence, kept separate because they are different entrypoints: a three-model **interactive**
comparison (4-7 / 4-8 / 5), and a nine-model **`sdk-cli`** corpus added later (4-2 … 4-8, opus-5, sonnet-5).

Recorded 2026-08-05.

## Provenance

- **Method:** a logging proxy — `ANTHROPIC_BASE_URL` → local proxy → `api.anthropic.com` — captures the
  `system` field of each `/v1/messages` request. Not a self-report; byte-exact for what the CLI sent. The tool
  now lives at `quill-works/tools/prompt-capture/`, with captures under `quill-works/.local/captures/`
  (machine-local, gitignored — the raw captures are **not** committed; the load-bearing content is quoted here).
  An earlier version of this section pointed at `715-109-spb-local-auth/.local/prompt-capture/`, which no longer
  exists.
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

**Scoped to the interactive (`cli`) entrypoint.** The nine-model `sdk-cli` corpus below does not show this arc —
it shows two architectures whose order is not chronological. Do not carry this narrative across entrypoints.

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

**Narrowed by the nine-model corpus:** those clauses are specific to **`claude-opus-5`**, not to the 5
generation. `claude-sonnet-5` carries neither section. So `GOALS.md`'s premise — that the harness prompt is tuned
against how this practice wants to work — is a claim about **one model**, and does not hold for sonnet-5 or for
any 4.x captured.

## Final record: the twelve-model, two-mode `sdk-cli` corpus (2026-08-05)

**This supersedes the first extension**, which was written against `.local/captures/` — nine ids, no
dynamic-section flag, and three ids (`claude-opus-4-2/-4-3/-4-4`) that do not appear in the recapture. Its
figures are not comparable to these and should not be quoted. Kept out of this section rather than deleted; the
reason it was superseded is the point.

### Provenance

| | |
|---|---|
| Location | `tools/prompt-capture/captures/` — **not** `.local/captures/` |
| Two capture modes | **regular** = `captures/<model>/` (9 ids) · **clean** = `captures/clean/<model>/` (12 ids) |
| What "clean" means | `capture.sh` passes `--exclude-dynamic-system-prompt-sections`, which strips cwd, env, memory paths and git status |
| CLI version | `2.1.220`, one `claude-version.txt` at the capture root |
| Entrypoint | `cc_entrypoint=sdk-cli` — **all 36 captures, both modes.** `capture.sh` runs `claude -p` |
| **Selection rule** | **the largest non-empty `system-*.txt` in each model directory.** Stated because it is not obvious and getting it wrong changes rows — three tabulation errors in this project came from a different rule |
| Zero-byte captures | expected, not failures: their `record-*.json` reads `"endpoint": "no-system-field"` |

### The table

| Model id | Regular | Clean | Architecture | `# Delivering work` | `# Corrections` |
|---|---|---|---|---|---|
| `claude-fable-5` | 11,451 | 8,012 | terse | absent | absent |
| `claude-haiku-4-5` | — | 16,361 | verbose | absent | absent |
| `claude-opus-4-5` | 28,515 | 14,335 | verbose | absent | absent |
| `claude-opus-4-6` | 30,534 | 16,354 | verbose | absent | absent |
| `claude-opus-4-7` | 30,538 | 16,358 | verbose | absent | absent |
| `claude-opus-4-8` | 9,000 | 5,561 | terse | absent | absent |
| **`claude-opus-5`** | **12,336** | **8,897** | **terse** | **present** | **present** |
| `claude-sonnet-4-5` | 28,523 | 14,343 | verbose | absent | absent |
| `claude-sonnet-4-5-20250929` | — | 14,369 | verbose | absent | absent |
| `claude-sonnet-4-6` | 30,541 | 16,361 | verbose | absent | absent |
| `claude-sonnet-4-8` | — | 14,196 | verbose | absent | absent |
| `claude-sonnet-5` | 30,538 | 16,358 | verbose | absent | absent |

- **terse** = `# Harness` · `# Session-specific guidance` · `# Memory` · `# Environment` · `# Context management`
- **verbose** = `# System` · `# Doing tasks` · `# Executing actions with care` · `# Using your tools` ·
  `# Tone and style` · `# Text output` · `# Session-specific guidance` · `# auto memory` · `# Environment` ·
  `# Context management` · `# Advisor Tool`
- `—` = no capture in that mode. Three ids are clean-only: `haiku-4-5`, `sonnet-4-5-20250929`, `sonnet-4-8`.

### Findings

**1. `claude-opus-5` is the only model that carries the action-bias sections.** One model of twelve, and **one
file of all 36 captures** in the corpus. It now survives comparison against three further "5"s — `fable-5`,
`sonnet-5`, `haiku-4-5` — four Sonnet 4.x variants, and a fully-dated id. Both capture modes agree.

So `GOALS.md`'s premise, that the harness prompt is tuned against how this practice wants to work, is a claim
about **one model id**. It does not hold for any other model captured, including the rest of the 5 family.

**2. Two architectures, and membership does not follow version or family.** terse = `{fable-5, opus-4-8,
opus-5}`; verbose = the other nine. `opus-4-8` and `opus-5` are terse while `opus-4-5/-4-6/-4-7` are verbose;
`fable-5` is terse while `sonnet-5` is verbose. No monotonic rule in version, and no family rule either. This is
why the doc's earlier interactive "rewrite at 4-7 → 4-8" narrative is scoped to that entrypoint and not carried
here.

**3. The dynamic sections are a fixed-size block, and verbose carries 4.1× more of it.** `regular − clean` is
**exactly 3,439 bytes for every terse model** and **exactly 14,180 for every verbose model** — identical to the
byte across nine models with both modes captured. Two consequences: the machine-local content was constant
across runs, and the verbose architecture carries far more of it (27–38% of a terse prompt, 46–49% of a verbose
one).

**4. The two modes never disagree on anything structural.** Architecture and section presence are identical
between regular and clean for all nine models captured both ways. **The flag changes size, not structure** — so
clean captures are safe to use for structural questions, and are the only ones whose byte counts are comparable
across models.

### Still open, and the corpus cannot close it

- **`sdk-cli` only, 36 of 36.** Nothing here speaks to the interactive `cli` prompt, which is what the headline
  table above describes and what an actual working session uses. Closing this needs interactive runs, which
  `capture.sh` as written does not produce.
- **Requested ≠ served.** No capture reads the response, so an id that silently falls back to a default variant
  is indistinguishable from a model genuinely tuned that way — which gates finding 2 entirely. The one piece of
  evidence against silent fallback is mild: `claude-sonnet-4-5` and `claude-sonnet-4-5-20250929` differ by only
  26 bytes and share an architecture, which is what you would expect if both resolve.
  **The decisive test is a CLI version predating a model's launch:** an id the binary cannot know is by
  definition the fallback.
- **`clean/` has no `claude-version.txt`.** Its version is inferred from the root file. One command to fix on
  the next capture; until then, the clean set's version is an assumption, not a receipt.

### Corrections kept visible

- The first extension of this doc claimed the prompt was **"one template across nine models"**. Wrong — it
  generalised from two diffs that both compared files of *identical size*, i.e. both within one architecture.
  Neither crossed the cluster boundary a `# Harness` count would have exposed at once.
- A table published from this corpus reported `claude-opus-4-5` at **1,346 bytes / neither architecture**. That
  came from taking the *last* non-empty capture per directory instead of the largest; it is 14,335 / verbose.
  This is why the selection rule is now stated in Provenance.
- The corpus was once reported as "still being captured" on the strength of `pgrep -af 'capture-proxy|capture.sh'`
  — which matched **the searching command's own line**. Corroborate a live-process claim with file activity, or
  the instrument reports itself.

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
- **The nine-model corpus is `sdk-cli` only.** Nothing in it speaks to the *interactive* prompt for 4-2…4-6 or
  sonnet-5; those have no `cli` capture. Extending the headline table requires new interactive runs per model.
- **Requested model ≠ served model.** No capture reads the response, so an id that silently falls back to a
  default variant is indistinguishable from a model with that variant. This gates the non-chronological finding.

## Correction kept visible

This finding was first asserted from an agent's **rendering** of its own context (*"I don't see those sections
in 4-8"*) — exactly the unreliable-self-report class `experiments/ATTRIBUTION.md` distrusts (002's agent
described its own prompt wrongly). It was then confirmed mechanically by the capture above. The rendering
happened to agree with the capture — luck, not vindication; the capture is the citable source, the rendering is
not.

## Reproduce

```bash
cd ~/work/quill-works/tools/prompt-capture
./capture.sh claude-opus-4-8
./capture.sh claude-opus-5

cd ~/work/quill-works/.local/captures
# which models carry the action-bias sections — expect exactly one (opus-5)
for f in */system-*.txt; do [ -s "$f" ] && printf '%s DW=%s CO=%s\n' "$f" \
  "$(grep -c '^# Delivering work' "$f")" "$(grep -c '^# Corrections' "$f")"; done
# architecture cluster per model
for f in */system-*.txt; do [ -s "$f" ] && printf '%s harness=%s\n' "$f" "$(grep -c '^# Harness' "$f")"; done
# entrypoint of every capture — currently sdk-cli throughout
grep -ho 'cc_entrypoint=[a-z-]*' */system-*.txt | sort | uniq -c
```

Raw captures are machine-local (gitignored). Re-run to regenerate; confirm `cc_version` matches across models
before comparing.
