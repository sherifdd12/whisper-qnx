#!/usr/bin/env bash
# Fetch upstream whisper.cpp at the tested commit and apply QNX 8.0 patches.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DEST="${1:-$ROOT/upstream/whisper.cpp}"
UPSTREAM_URL="https://github.com/ggml-org/whisper.cpp.git"
UPSTREAM_COMMIT="c331e9ca30b539cb5104150cabd654b6d6cd011c"

if [ ! -d "$DEST/.git" ]; then
  mkdir -p "$(dirname "$DEST")"
  git clone --depth 1 "$UPSTREAM_URL" "$DEST"
  git -C "$DEST" fetch --depth 1 origin "$UPSTREAM_COMMIT" || true
  git -C "$DEST" checkout "$UPSTREAM_COMMIT" 2>/dev/null || true
fi

git -C "$DEST" apply --check "$ROOT/patches/0001-ggml-qnx8-support.patch"
git -C "$DEST" apply "$ROOT/patches/0001-ggml-qnx8-support.patch"
echo "Applied 0001-ggml-qnx8-support.patch cleanly to $DEST"
