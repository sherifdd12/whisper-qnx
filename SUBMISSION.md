# Devpost submission: whisper-qnx

**Project name:** whisper-qnx

**Tagline (short):** Native QNX 8.0 port of whisper.cpp/ggml: offline speech-to-text at 10x real-time with QNX ThreadCtl CPU pinning, SCHED_FIFO priorities, and /proc/self/exefile support.

**Category:** Open-Source Contribution & Ports

**Upstream project URL:** https://github.com/ggml-org/whisper.cpp

**Repository:** https://github.com/sherifdd12/whisper-qnx

**Built with:** qnx, qnx-sdp-8.0, c, cpp, cmake, ninja, whisper-cpp, ggml, qemu, speech-to-text

---

## Inspiration

Voice interfaces in cars, surgical rooms, and industrial robots cannot depend on cloud connectivity or unbounded Linux scheduling jitter. `whisper.cpp` (and its tensor engine `ggml`) is the standard open-source engine for offline speech recognition, yet upstream `ggml` had zero QNX 8.0 platform support: its dynamic backend loader errored out on startup and its CPU thread affinity and real-time priority hooks were empty stubs.

We ported `whisper.cpp` / `ggml` natively to **QNX 8.0** for both `x86_64` and `aarch64le` targets, fixed the upstream QNX OS-layer gaps with clean minimal patches, and benchmarked offline speech-to-text live on QNX 8.0.

## What it does

- Provides a reusable **QNX SDP 8.0 CMake toolchain** (`cmake/qnx8-toolchain.cmake`) supporting both `x86_64` (`gcc_ntox86_64` / `gcc_ntox86_64_gpp`) and `aarch64le` (`gcc_ntoaarch64le` / `gcc_ntoaarch64le_gpp` for Raspberry Pi 4 and ARM64 SoCs).
- Fixes **QNX executable path resolution** in `ggml/src/ggml-backend-reg.cpp` using QNX Neutrino's `/proc/self/exefile`, eliminating 17 startup enumeration errors and enabling backend library discovery next to the executable.
- Implements **native QNX thread affinity and real-time priority scheduling** in `ggml/src/ggml-cpu/ggml-cpu.c` using `ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT, ...)` (`RMSK_SIZE`/`RMSK_SET` via `_syspage_ptr->num_cpu`) and `pthread_setschedparam` (`SCHED_FIFO` / `SCHED_RR`).
- Runs `whisper-cli` and `whisper-bench` natively on QNX 8.0 (QEMU/KVM) with full AVX2/FMA/F16C SIMD acceleration, transcribing 11.0 seconds of audio (`jfk.wav`) in **1.07 seconds (10.25x real-time)** using a 31.6 MB quantized model loaded directly from QNX `/dev/shmem`.

## Evidence of QNX 8.0 use

| Artifact | QNX 8.0 Evidence |
|---|---|
| `cmake/qnx8-toolchain.cmake` | Targets `CMAKE_SYSTEM_NAME QNX 8.0.0`, `qcc`/`q++` (`gcc_ntox86_64_gpp` & `gcc_ntoaarch64le_gpp`), `ntox86_64-ar` / `ntoaarch64-ar`. |
| `patches/0001-ggml-qnx8-support.patch` | `#elif defined(__QNX__)` using `/proc/self/exefile`, `<sys/neutrino.h>`, `<sys/syspage.h>`, `ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT, ...)`, `RMSK_SET`, `SCHED_FIFO`. |
| `scripts/build.sh`, `scripts/bench.sh`, `tests/verify_patch.sh` | Cross-compiles `ldqnx-64.so.2` ELF binaries for `x86_64` & `aarch64le`, deploys to QNX 8.0 QEMU, and verifies live transcription with zero backend errors. |

## Measured on QNX 8.0 (QEMU/KVM, 4 vCPUs, 1 GB RAM)

`ggml-tiny.en-q5_1.bin` (31.57 MB in `/dev/shmem`), `samples/jfk.wav` (11.0 s):

| Threads | Encode | Total Time | Speed |
|---:|---:|---:|---:|
| 1 | 914.4 ms | 1,705 ms | 6.45x real-time |
| 2 | 508.2 ms | 1,148 ms | 9.58x real-time |
| 4 | 425.7 ms | 1,073 ms | 10.25x real-time |

## Challenges we ran into

- **Empty executable path spam:** Upstream `ggml` assumed Linux `/proc/self/exe` symlinks and fell through to an empty string on QNX, producing 17 `failed to enumerate` errors at launch. QNX exposes `/proc/self/exefile` as a readable file instead of a symlink.
- **No-op scheduling stubs:** Upstream `ggml-cpu.c` silently ignored thread affinity and real-time priorities on QNX because `__QNX__` hit the `#else` stub. Implementing `ThreadCtl` runmasks with dynamic `RMSK_SIZE(_syspage_ptr->num_cpu)` keeps it safe for any core count.
- **Tight QEMU disk image:** Default `mkqnximage` `/data` partitions are ~63 MB; placing the 31.6 MB quantized model in QNX `/dev/shmem` avoids disk exhaustion and loads in ~130 ms.

## What's next

- Submit `0001-ggml-qnx8-support.patch` and `qnx8-toolchain.cmake` upstream to `ggml-org/whisper.cpp` / `ggml-org/ggml`.
- Benchmark `aarch64le` with NEON/DOTPROD flags on a physical Raspberry Pi 4 running QNX 8.0.
- Wrap `libwhisper.a` in a QNX resource manager (`/dev/whisper`) for real-time voice command pipelines.

## Build and run

- QNX SDP 8.0 (`source ~/qnx800/qnxsdp-env.sh`), CMake 3.16+, Ninja, x86_64 QEMU image from `mkqnximage` (or `aarch64le` board).
- `./scripts/fetch-and-patch.sh && ./scripts/build.sh x86_64 upstream/whisper.cpp && ./scripts/bench.sh`

## AI tools disclosure

Built with Antigravity (Gemini) assisting with the QNX 8.0 CMake toolchain, upstream `ggml` QNX patches, cross-compilation verification, live QEMU benchmarking, and demo video tooling (`edge-tts`), under the author's direction.
