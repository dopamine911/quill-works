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

## Extension: the nine-model `sdk-cli` corpus (added 2026-08-05)

`.local/captures/` now holds nine model ids captured at the **same** CLI version, `2.1.220`. **Every non-empty
capture in it is `cc_entrypoint=sdk-cli`** — 12 of 12 — so it extends the secondary table above, not the
headline `cli` one. Two of its figures match that secondary table exactly (4-8 = 9,023 · opus-5 = 12,359),
which is what identifies them as the same entrypoint.

| Model id | Bytes | Architecture | `# Delivering work` | `# Corrections` |
|---|---|---|---|---|
| `claude-opus-4-2` | 6,950 | terse | absent | absent |
| `claude-opus-4-3` | 6,950 | terse | absent | absent |
| `claude-opus-4-4` | 6,950 | terse | absent | absent |
| `claude-opus-4-5` | 28,511 | **verbose** | absent | absent |
| `claude-opus-4-6` | 30,530 | **verbose** | absent | absent |
| `claude-opus-4-7` | 30,534 | **verbose** | absent | absent |
| `claude-opus-4-8` | 9,023 | terse | absent | absent |
| `claude-opus-5` | 12,359 | terse | **present** | **present** |
| `claude-sonnet-5` | 30,534 | **verbose** | absent | absent |

- **terse** = `# Harness` · `# Session-specific guidance` · `# Memory` · `# Environment` · `# Context management`
- **verbose** = `# System` · `# Doing tasks` · `# Executing actions with care` · `# Using your tools` ·
  `# Tone and style` · `# Text output` · `# Session-specific guidance` · `# auto memory` · `# Environment` ·
  `# Context management` · `# Advisor Tool`

The verbose set **matches this doc's 4-7 architecture exactly**, independently confirming that characterisation
from a second capture.

### Three findings

**1. The action-bias sections are `opus-5`-specific, not 5-generation-specific.** One capture of twelve carries
them. **`claude-sonnet-5` does not.** This doc never compared a non-Opus 5, so its "4-8 → 5 re-adds action bias"
conclusion narrows: *opus-5* re-adds it. The `GOALS.md` relation section above is narrowed accordingly.

**2. The architecture split is NOT chronological, which breaks the "rewrite at 4-7 → 4-8" reading.** Terse at
4-2/4-3/4-4, verbose at 4-5/4-6/4-7, terse again at 4-8. A single rewrite cannot produce that order. Either the
variant is selected per model rather than per release, or — see the caveat below — some of these ids are not
resolving to distinct served models at all.

**3. Within an architecture, the prompt is the same text with the model id substituted.** Diffed after replacing
the id: `opus-4-2` vs `opus-4-3` differ by **0 lines**; `opus-4-7` vs `sonnet-5` differ by **4 lines**, and those
are only *"You are powered by the model named …"* and the model-IDs line. So the per-model variation inside a
cluster is the self-description and nothing else.

### The caveat that gates all three

**The captures record the model that was *requested*, not the model that was *served*.** The proxy logs the
outgoing request; nothing here reads the response. If an unrecognised id falls back to a default prompt variant,
that would produce exactly this non-monotonic clustering — and finding 2 would be an artifact of which ids are
real rather than a fact about model tuning.

**Check this before treating cluster membership as a property of a model.** The response body carries the served
model; capturing it is a change to `capture-proxy.mjs`, not an analysis step.

### Correction kept visible

This extension was first written up claiming the sdk-cli prompt is **"one template across nine models, varying
only in the self-description line and opus-5's two extra sections."** That was wrong. It generalised from two
diffs — `4-2` vs `4-3` and `4-7` vs `sonnet-5` — both of which compare files of *identical size*, i.e. both
**within** a cluster. Neither crossed the 6,950 ↔ 30,534 boundary, and a `# Harness` heading count would have
exposed it immediately. The claim was wider than the check that produced it; finding 3 is what the diffs actually
support.

### Two things about the corpus a reader will otherwise misread

- **12 zero-byte `system-*.txt` files, at least one per model directory, are not a defect.** Their
  `record-*.json` reads `"endpoint": "no-system-field"` with `systemByteLength: 0` — requests that carried no
  system prompt at all. Do not read an empty file as a missing model.
- **`record-*.json` provenance is complete**, contrary to a first reading of it in this session: `capturedAt`,
  `model`, `endpoint`, `systemBlockCount`, `systemByteLength`, `toolNames`. The keys are camelCase; probing for
  snake_case names and concluding the fields were absent was a bad query, not thin provenance.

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
