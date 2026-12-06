#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-${APPLY_ANYWHERE_TARGET:-all}}"
REPO_URL="https://github.com/rawenergon/apply-anywhere.git"
CLEANUP=0

if [[ -n "${BASH_SOURCE[0]:-}" && -f "$(dirname "${BASH_SOURCE[0]}")/plugin.json" ]]; then
  SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
else
  SRC="$(mktemp -d)"
  git clone --depth 1 "$REPO_URL" "$SRC"
  CLEANUP=1
fi

cleanup() {
  if [[ "$CLEANUP" -eq 1 && -d "$SRC" ]]; then
    rm -rf "$SRC"
  fi
}
trap cleanup EXIT

install_dir() {
  mkdir -p "$1"
  cp -R "$SRC"/. "$1"/
  rm -rf "$1/.git" "$1/.apply-anywhere" "$1/runs" "$1/__pycache__" "$1/.pytest_cache" "$1/build" "$1/dist" "$1/.venv" "$1/venv"
  find "$1" \( -name "__pycache__" -o -name "*.egg-info" -o -name ".pytest_cache" \) -exec rm -rf {} + 2>/dev/null || true
  echo "Installed Apply Anywhere -> $1"
}

if [[ "$TARGET" == "antigravity" || "$TARGET" == "all" ]]; then
  install_dir "$HOME/.gemini/config/plugins/apply-anywhere"
fi
if [[ "$TARGET" == "claude" || "$TARGET" == "all" ]]; then
  install_dir "$HOME/.claude/plugins/apply-anywhere"
fi
if [[ "$TARGET" == "codex" || "$TARGET" == "all" ]]; then
  mkdir -p "$HOME/.codex/skills"
  for d in "$SRC/skills"/*/; do
    name="$(basename "$d")"
    dest_name="apply-$name"
    [[ "$name" == "apply-run" ]] && dest_name="apply-run"
    mkdir -p "$HOME/.codex/skills/$dest_name"
    cp -R "$d". "$HOME/.codex/skills/$dest_name"/
  done
  install_dir "$HOME/.codex/plugins/apply-anywhere"
fi

if command -v python3 >/dev/null 2>&1; then
  python3 -m pip install --upgrade --quiet "$SRC" || true
  echo "Installed apply-anywhere CLI via pip."
fi
