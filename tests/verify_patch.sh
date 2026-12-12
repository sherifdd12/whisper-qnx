#!/usr/bin/env bash
# Verify QNX 8.0 port: patch cleanliness, x86_64 + aarch64le binaries, and live QNX transcription.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${1:-/tmp/qnx-whisper-build/whisper.cpp}"
HOST="${2:-root@localhost}"
PORT="${3:-2222}"

echo "[1/3] Checking patch file and toolchain..."
test -s "$ROOT/cmake/qnx8-toolchain.cmake"
test -s "$ROOT/patches/0001-ggml-qnx8-support.patch"
grep -q '__QNX__' "$ROOT/patches/0001-ggml-qnx8-support.patch"
grep -q '/proc/self/exefile' "$ROOT/patches/0001-ggml-qnx8-support.patch"
grep -q '_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT' "$ROOT/patches/0001-ggml-qnx8-support.patch"

echo "[2/3] Checking built QNX 8.0 ELF binaries..."
file "$SRC/build-qnx-x86_64/bin/whisper-cli" | grep -q 'ELF 64-bit.*x86-64.*ldqnx-64.so.2'
file "$SRC/build-qnx-aarch64le/bin/whisper-cli" | grep -q 'ELF 64-bit.*ARM aarch64.*ldqnx-64.so.2'

echo "[3/3] Checking live QNX 8.0 transcription (zero backend-enumerate errors)..."
OUT="$(ssh -n -p "$PORT" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR \
  "$HOST" '/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 4 2>&1')"
if echo "$OUT" | grep -q 'failed to enumerate'; then
  echo "FAIL: backend enumeration error still present" >&2
  exit 1
fi
echo "$OUT" | grep -qi 'ask not what your country can do for you'
echo "ALL 3/3 VERIFICATION CHECKS PASSED"
