#!/usr/bin/env bash
# Deploy patched whisper-cli / whisper-bench to a QNX 8.0 target and run live benchmarks.
set -euo pipefail

HOST="${1:-root@localhost}"
PORT="${2:-2222}"
SRC="${3:-/tmp/qnx-whisper-build/whisper.cpp}"
MODEL="${4:-/tmp/qnx-whisper-build/ggml-tiny.en-q5_1.bin}"

SSH="ssh -n -p $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR $HOST"
SCP="scp -q -P $PORT -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR"

$SCP "$SRC/build-qnx-x86_64/bin/whisper-cli" "$SRC/build-qnx-x86_64/bin/whisper-bench" "$SRC/samples/jfk.wav" "$HOST:/tmp/"
$SSH 'test -f /dev/shmem/ggml-tiny.en-q5_1.bin' || $SCP "$MODEL" "$HOST:/dev/shmem/ggml-tiny.en-q5_1.bin"
$SSH 'chmod +x /tmp/whisper-cli /tmp/whisper-bench'

echo "=== QNX TARGET ==="
$SSH 'uname -a'

echo "=== TRANSCRIPTION (t=4, full output — verifying zero enumerate errors) ==="
$SSH '/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 4 2>&1'

for t in 1 2 4; do
  echo "=== TIMING (t=$t) ==="
  $SSH "/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t $t 2>&1" | grep -E '\[00:|load time|encode time|decode time|batchd time|total time'
done

echo "=== WHISPER-BENCH (t=4) ==="
$SSH '/tmp/whisper-bench -m /dev/shmem/ggml-tiny.en-q5_1.bin -t 4 2>&1' | grep -E 'system_info|encode time|decode time|batchd time|prompt time|memcpy|ggml_mul_mat' || true
