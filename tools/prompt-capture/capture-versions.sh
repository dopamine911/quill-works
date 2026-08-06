#!/usr/bin/env bash
# capture-versions.sh — step through published Claude Code CLI versions and capture the composed system
# prompt for every model at each version. Isolated installs: your GLOBAL `claude` is never touched.
#
#   ./capture-versions.sh                 # strided sweep: every STRIDE-th published version (~24 of 475)
#   ./capture-versions.sh 2.1.220         # capture exactly these version(s)
#   STRIDE=10 ./capture-versions.sh       # denser sweep
#   MODELS="claude-opus-5 claude-fable-5" ./capture-versions.sh 2.1.220   # subset of models
#
# WHY ISOLATED INSTALLS (not `npm install -g` per version)
# Stepping versions by reinstalling the global would leave your active `claude` on the wrong version for
# the whole run and require a restore on exit/interrupt. Instead each version is installed under
# `.versions/<v>/` and invoked from there, so the global binary is inert throughout. Auth still works —
# every version reads the shared `~/.claude` credentials.
#
# WHY "NORMAL" MODE (no capture flags)
# `--exclude-dynamic-system-prompt-sections` and friends are NEWER flags; passing them to an old CLI errors
# and silently voids that version's run. So we pass only `-p --model`, which every version understands. The
# proxy strips the billing-header line itself, so output is still "just the prompt".
set -euo pipefail

readonly PACKAGE='@anthropic-ai/claude-code'
readonly STRIDE="${STRIDE:-20}"
readonly PROMPT='reply with the single word: ok'
readonly CAPTURE_PORT="${CAPTURE_PORT:-8788}"
readonly SETTLE_SECONDS='1'

# The model ids to capture at every version. Edit freely — a model that did not exist at an old CLI simply
# gets whatever prompt that CLI composes for the string (capture happens before the request is forwarded,
# so a would-be 404 still yields its composed prompt, which is itself a data point).
readonly DEFAULT_MODELS=(
  claude-opus-4-5 claude-opus-4-6 claude-opus-4-7 claude-opus-4-8 claude-opus-5
  claude-sonnet-4-5 claude-sonnet-4-6 claude-sonnet-5
  claude-haiku-4-5 claude-fable-5
)
read -r -a MODELS <<<"${MODELS:-${DEFAULT_MODELS[*]}}"

readonly SCRIPT_DIRECTORY="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
readonly CAPTURE_ROOT="${CAPTURE_OUT:-$SCRIPT_DIRECTORY/captures}"
readonly INSTALL_ROOT="$SCRIPT_DIRECTORY/.versions"   # isolated installs (gitignore this)
readonly KEEP_INSTALLS="${KEEP_INSTALLS:-0}"          # 1 = keep node_modules for resume; 0 = rm after each

# ── choose the version list ────────────────────────────────────────────────────────────────────────────
select_versions() {
  if [[ $# -gt 0 ]]; then
    printf '%s\n' "$@"
    return
  fi
  # All published versions, semver-sorted, then every STRIDE-th — plus the newest, always.
  local all selected newest
  mapfile -t all < <(npm view "$PACKAGE" versions --json 2>/dev/null \
    | grep -oE '[0-9]+\.[0-9]+\.[0-9]+[^"]*' | sort -V | uniq)
  if [[ ${#all[@]} -eq 0 ]]; then
    printf 'capture-versions: could not list versions (npm view failed)\n' >&2
    return 1
  fi
  selected=()
  local index
  for ((index = 0; index < ${#all[@]}; index += STRIDE)); do
    selected+=("${all[index]}")
  done
  newest="${all[-1]}"
  [[ " ${selected[*]} " == *" $newest "* ]] || selected+=("$newest")
  printf '%s\n' "${selected[@]}"
}

# ── capture one version ────────────────────────────────────────────────────────────────────────────────
capture_version() {
  local version="$1"
  local version_capture_dir="$CAPTURE_ROOT/$version"
  local install_dir="$INSTALL_ROOT/$version"
  local claude_bin="$install_dir/node_modules/.bin/claude"

  if [[ -f "$version_capture_dir/DONE" ]]; then
    printf 'capture-versions: %s already captured — skipping\n' "$version" >&2
    return 0
  fi

  # Isolated install (idempotent — reuse if already present from a prior interrupted run).
  if [[ ! -x "$claude_bin" ]]; then
    mkdir -p "$install_dir"
    printf 'capture-versions: installing %s@%s (isolated)…\n' "$PACKAGE" "$version" >&2
    if ! npm install --prefix "$install_dir" "$PACKAGE@$version" >"$install_dir/install.log" 2>&1; then
      printf 'capture-versions: install FAILED for %s (see %s) — skipping\n' "$version" "$install_dir/install.log" >&2
      return 0
    fi
  fi

  mkdir -p "$version_capture_dir"
  "$claude_bin" --version >"$version_capture_dir/claude-version.txt" 2>&1 || true

  # One proxy per version, writing into this version's directory. `env` sets the child's variables without
  # assigning to the (readonly) shell CAPTURE_PORT — a bare `CAPTURE_PORT=… node` would error on the readonly.
  env CAPTURE_OUT="$version_capture_dir" CAPTURE_PORT="$CAPTURE_PORT" node "$SCRIPT_DIRECTORY/capture-proxy.mjs" &
  local proxy_pid=$!
  trap 'kill "$proxy_pid" 2>/dev/null || true' RETURN
  sleep "$SETTLE_SECONDS"

  local model
  for model in "${MODELS[@]}"; do
    printf 'capture-versions:   [%s] %s\n' "$version" "$model" >&2
    ANTHROPIC_BASE_URL="http://localhost:$CAPTURE_PORT" "$claude_bin" -p "$PROMPT" --model "$model" \
      >/dev/null 2>&1 || true
    sleep 0.3
  done

  kill "$proxy_pid" 2>/dev/null || true
  trap - RETURN

  # Only mark DONE (and free the install) if captures actually landed. A proxy/routing failure must leave the
  # version resumable rather than masquerade as a completed run — the exact "silent void" failure mode this
  # whole project distrusts.
  local captured_count
  captured_count=$(find "$version_capture_dir" -name 'system-*.txt' 2>/dev/null | grep -c . || true)
  if [[ "$captured_count" -gt 0 ]]; then
    touch "$version_capture_dir/DONE"
    [[ "$KEEP_INSTALLS" == '1' ]] || rm -rf "$install_dir"
    printf 'capture-versions: %s captured %s prompt file(s)\n' "$version" "$captured_count" >&2
  else
    printf 'capture-versions: %s produced NO captures — left resumable (check ANTHROPIC_BASE_URL routing / port)\n' "$version" >&2
  fi
}

# ── main ─────────────────────────────────────────────────────────────────────────────────────────────
mkdir -p "$CAPTURE_ROOT" "$INSTALL_ROOT"

mapfile -t VERSIONS < <(select_versions "$@")
printf 'capture-versions: %s version(s) × %s model(s). Global claude (%s) will NOT be touched.\n' \
  "${#VERSIONS[@]}" "${#MODELS[@]}" "$(command -v claude >/dev/null && claude --version 2>/dev/null || echo unknown)" >&2
printf 'capture-versions: versions -> %s\n' "${VERSIONS[*]}" >&2

for version in "${VERSIONS[@]}"; do
  capture_version "$version"
done

printf 'capture-versions: done. Captures under %s/<version>/<model>/\n' "$CAPTURE_ROOT" >&2
