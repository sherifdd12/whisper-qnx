#!/usr/bin/env bash
# Cross-compile whisper.cpp (whisper-cli + whisper-bench) for QNX 8.0.
# Usage:
#   source ~/qnx800/qnxsdp-env.sh
#   ./scripts/build.sh [x86_64|aarch64le] [path-to-whisper.cpp]
set -euo pipefail

ARCH="${1:-x86_64}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="${2:-/tmp/qnx-whisper-build/whisper.cpp}"
BUILD="${SRC}/build-qnx-${ARCH}"

export PATH="$HOME/vid/bin:$PATH"

if [ -z "${QNX_HOST:-}" ] || [ -z "${QNX_TARGET:-}" ]; then
  if [ -f "$HOME/qnx800/qnxsdp-env.sh" ]; then
    # shellcheck disable=SC1091
    source "$HOME/qnx800/qnxsdp-env.sh"
  else
    echo "ERROR: source qnxsdp-env.sh before running this script." >&2
    exit 1
  fi
fi

SIMD_FLAGS=()
if [ "$ARCH" = "x86_64" ]; then
  SIMD_FLAGS=(
    -DGGML_SSE42=ON
    -DGGML_AVX=ON
    -DGGML_AVX2=ON
    -DGGML_FMA=ON
    -DGGML_F16C=ON
  )
fi

rm -rf "$BUILD"
cmake -S "$SRC" -B "$BUILD" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$ROOT/cmake/qnx8-toolchain.cmake" \
  -DQNX_ARCH="$ARCH" \
  -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_SHARED_LIBS=OFF \
  -DGGML_NATIVE=OFF \
  -DGGML_OPENMP=OFF \
  -DWHISPER_BUILD_TESTS=OFF \
  -DWHISPER_BUILD_SERVER=OFF \
  "${SIMD_FLAGS[@]}"

cmake --build "$BUILD" --target whisper-cli whisper-bench -j"$(nproc)"
ls -lh "$BUILD/bin/whisper-cli" "$BUILD/bin/whisper-bench"
file "$BUILD/bin/whisper-cli"
