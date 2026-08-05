#!/usr/bin/env bash
# capture.sh — capture the composed system prompt Claude Code sends for one model, at the current CLI version.
#
#   ./capture.sh claude-opus-4-8
#   ./capture.sh claude-opus-5
#
# Then diff the two system-*.txt files. Run BOTH at the same `claude --version`, or the diff conflates the
# model with a harness bump (the confound named in quill-works TEMPLATE.md).
set -euo pipefail

MODEL="${1:?usage: ./capture.sh <model-id> [extra claude flags...]}"
shift || true

SCRIPT_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CAPTURE_PORT="${CAPTURE_PORT:-8788}"
CAPTURE_OUT="${CAPTURE_OUT:-$SCRIPT_DIRECTORY/captures}"
mkdir -p "$CAPTURE_OUT"

# Record the harness version alongside the captures — it is half of the attribution.
claude --version >"$CAPTURE_OUT/claude-version.txt" 2>&1 || true
echo "capture: claude version -> $(cat "$CAPTURE_OUT/claude-version.txt")"

# Start the logging proxy in the background.
CAPTURE_OUT="$CAPTURE_OUT" CAPTURE_PORT="$CAPTURE_PORT" node "$SCRIPT_DIRECTORY/capture-proxy.mjs" &
PROXY_PID=$!
trap 'kill "$PROXY_PID" 2>/dev/null || true' EXIT
sleep 1

# Fire ONE non-interactive request. The proxy logs the system prompt as sent; the reply itself is irrelevant.
# `|| true` because a capture is a success even if the model's reply or the network hiccups.
ANTHROPIC_BASE_URL="http://localhost:$CAPTURE_PORT" claude -p "reply with the single word: ok" \
  --model "$MODEL" "$@" || true

# ANTHROPIC_BASE_URL="http://localhost:$CAPTURE_PORT" claude -p "reply with the single word: ok" \
#  --exclude-dynamic-system-prompt-sections \
#  --verbose \
#  --safe-mode \
#  --disable-slash-commands \
#  --include-hook-events \
#  --model "$MODEL" "$@" || true
#  --disallowedTools \
# --debug-file <path>

# --setting-source \
# --settings \
# --no-session-persistence\

sleep 1
kill "$PROXY_PID" 2>/dev/null || true
trap - EXIT

echo
echo "capture: files in $CAPTURE_OUT"
ls -1 "$CAPTURE_OUT"/system-*.txt 2>/dev/null || echo "  (no system-*.txt written — see NOTES in README.md)"
