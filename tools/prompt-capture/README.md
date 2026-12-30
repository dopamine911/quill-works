# Mechanical system-prompt capture

Captures the **composed system prompt Claude Code actually sends to the API** — the ground-truth artifact that
a model's self-rendering cannot be trusted for (quill-works `ATTRIBUTION.md`: agents describe their own prompts
wrongly). No cooperation from the model, not declinable, byte-exact for the CLI version you run it against.

## How it works

`ANTHROPIC_BASE_URL` points the CLI at a local plain-HTTP proxy. The proxy records the request's `system`
field, then forwards the request verbatim to `https://api.anthropic.com` (auth headers passed through). The
client→proxy hop is localhost HTTP, so there is **no TLS interception and no certificate to install**.

## Run it

```bash
chmod +x capture.sh
./capture.sh claude-opus-4-8      # this session's model
./capture.sh claude-opus-5        # use the exact id you compare against
```

### What entrypoint you get

**As invoked above, `capture.sh` produces `cc_entrypoint=sdk-cli` captures** — all 12 non-empty captures in
`captures/` are sdk-cli. That entrypoint composes a *different* prompt from interactive `cli`: it opens
*"You are a Claude agent, built on Anthropic's Claude Agent SDK"* and the section set differs. The interactive
figures in `system-prompt/harness-prompt-evolution.md`'s headline table came from separate interactive runs and
cannot be reproduced by this script as written.

**Check before comparing anything:** `grep -ho 'cc_entrypoint=[a-z-]*' captures/*/system-*.txt | sort | uniq -c`.
Two captures at different entrypoints are not comparable, whatever their byte counts suggest.

### Zero-byte captures are expected, not failures

Every model directory contains one or more empty `system-*.txt`. Their `record-*.json` reads
`"endpoint": "no-system-field"` with `promptByteLength: 0` — a request that carried no system prompt at all. Do
not read an empty file as a missing model, and skip them when tabulating (`[ -s "$f" ]`).

Each run writes to `captures/`:

- `<model>/system-NNN-<model>.txt` — the raw system prompt as sent. **This is what you diff.**
- `<model>/record-NNN-<model>.json` — model, byte length, block count, tool names (provenance).
- `claude-version.txt` — the harness version, half of the attribution.

## Answer the open question — are `# Delivering work` and `# Corrections` in 4.8?

```bash
grep -n "requested scope is the deliverable\|Reserve blocking questions" captures/claude-opus-4-8/system-*.txt
grep -n "Avoid unnecessary or excessive self-correction"              captures/claude-opus-4-8/system-*.txt
```

A hit = present (settles it against my inferred "not seen"). No hit = confirmed absent from what the CLI sends.

## Diff two models — same CLI version only

```bash
diff <(sort captures/claude-opus-4-8/system-*.txt) <(sort captures/claude-opus-5/system-*.txt)   # unordered set diff
diff captures/claude-opus-4-8/system-*.txt captures/claude-opus-5/system-*.txt                   # ordered, shows moves
```

Run both captures at the **same** `claude --version`, or the diff is measuring a harness bump, not the model.

## NOTES / caveats — read if a capture is empty or looks wrong

- **`-p` (headless) may differ from an interactive session.** For confirming presence/absence of a section the
  base prompt is enough, but for byte-fidelity to *your* interactive runs: start the proxy, then run a NORMAL
  interactive session with the env var and send one message —
  `CAPTURE_OUT=./captures node capture-proxy.mjs &` then `ANTHROPIC_BASE_URL=http://localhost:8788 claude`.
  The proxy captures whatever the CLI sends, in any mode.
- **`ANTHROPIC_BASE_URL` support is assumed (confidence ~0.8).** If nothing is captured, the CLI may not have
  routed through the proxy. Confirm the proxy logged a connection; if not, check whether your CLI build honors
  `ANTHROPIC_BASE_URL`, or fall back to an intercepting proxy (mitmproxy) with its cert trusted.
- **`count_tokens` fires too.** `/v1/messages/count_tokens` carries the same `system` field and may be captured
  as its own `NNN`. Same prompt; just pick either. `record-*.json` byte lengths let you tell duplicates apart.
- **One real request per run.** It hits the API and uses a little quota. The reply ("ok") is discarded.
- **This proves what the CLI SENDS, which is the whole system prompt** — but it cannot prove the model received
  nothing else out of band. In practice the request body is the composition; this is the artifact your track's
  "residual gap" (ATTRIBUTION.md) was asking for.
