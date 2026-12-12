# whisper-qnx: Native QNX 8.0 Port of `whisper.cpp` / `ggml`

Off-cloud, real-time speech-to-text inference running natively on **QNX 8.0 RTOS** (`x86_64` and `aarch64le`), built with **QNX SDP 8.0 (`qcc` / `q++` GCC 12.2)**.

- **Upstream project:** https://github.com/ggml-org/whisper.cpp (tested at commit `c331e9ca30b539cb5104150cabd654b6d6cd011c`, `whisper.cpp 1.9.6-dev` / `ggml 1.2.0`)
- **What this repository contains:** The QNX 8.0 CMake toolchain file (`x86_64` and `aarch64le`), upstream C/C++ porting patches for `ggml`, reproducible build and benchmark scripts, and live QNX 8.0 verification tests (not a fork of upstream history).

## What Was Missing Upstream on QNX 8.0 (and What Our Patch Fixes)

When cross-compiling upstream `whisper.cpp` / `ggml` for QNX 8.0, two real OS-layer gaps surface immediately:

1. **Missing QNX executable-path resolution (`ggml/src/ggml-backend-reg.cpp`):**
   `get_executable_path()` only handled Apple, Linux (`/proc/self/exe`), FreeBSD, and Windows. On `__QNX__` it returned an empty path, causing `ggml_backend_load_best` to emit 17 `failed to enumerate : No such file or directory` errors on every startup and preventing dynamic backend discovery next to the binary.
   **Fix:** Added `#elif defined(__QNX__)` reading QNX Neutrino's `/proc/self/exefile` cleanly into `PATH_MAX` and stripping the binary filename.

2. **No-op CPU affinity & real-time thread scheduling (`ggml/src/ggml-cpu/ggml-cpu.c`):**
   `ggml_thread_apply_affinity()` and `ggml_thread_apply_priority()` fell through to `#else // unsupported platforms` stubs on QNX, ignoring thread pinning and priority settings.
   **Fix:** Added `#elif defined(__QNX__)` using native QNX Neutrino APIs:
   - `ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT, ...)` with `RMSK_SIZE(_syspage_ptr->num_cpu)` / `RMSK_SET()` for arbitrary-CPU runmask pinning.
   - `pthread_setschedparam(pthread_self(), policy, &p)` mapping `GGML_SCHED_PRIO_{LOW,MEDIUM,HIGH,REALTIME}` to QNX `SCHED_RR` / `SCHED_FIFO` priorities (`8 / 20 / 35 / 50`).

See [`patches/0001-ggml-qnx8-support.patch`](patches/0001-ggml-qnx8-support.patch) for the exact diff.

## Build & Run Instructions

### Requirements
- **QNX SDP 8.0** (free non-commercial QNX Everywhere license) on Linux x86_64 host (tested on Ubuntu 24.04 / WSL2)
- **Toolchain:** `qcc -Vgcc_ntox86_64` / `q++ -Vgcc_ntox86_64_gpp` (and `gcc_ntoaarch64le` / `gcc_ntoaarch64le_gpp` for ARM64 / Raspberry Pi 4)
- **CMake 3.16+** and **Ninja** (or `make`)
- **Target:** QNX 8.0 x86_64 QEMU/KVM image built with `mkqnximage` (4 vCPUs, 1 GB RAM, ssh enabled), or an `aarch64le` board

### 1. Fetch upstream and apply QNX 8.0 patches
```bash
git clone https://github.com/sherifdd12/whisper-qnx && cd whisper-qnx
./scripts/fetch-and-patch.sh
```

### 2. Cross-compile for QNX 8.0 (`x86_64` and `aarch64le`)
```bash
source ~/qnx800/qnxsdp-env.sh

# x86_64 (QEMU / x86_64 embedded targets, AVX2 + FMA + F16C enabled)
./scripts/build.sh x86_64 upstream/whisper.cpp

# aarch64le (Raspberry Pi 4 / ARM64 automotive & robotics targets)
./scripts/build.sh aarch64le upstream/whisper.cpp
```

Verified output ELFs:
- `x86_64`: `ELF 64-bit LSB pie executable, x86-64, interpreter /usr/lib/ldqnx-64.so.2` (`whisper-cli` 3.2 MB, `whisper-bench` 2.5 MB)
- `aarch64le`: `ELF 64-bit LSB pie executable, ARM aarch64, interpreter /usr/lib/ldqnx-64.so.2` (`whisper-cli` 2.6 MB, `whisper-bench` 2.0 MB)

### 3. Deploy & run on QNX 8.0 QEMU target
> **QNX tip:** Default `mkqnximage` QEMU disks only allocate ~63 MB to `/data`. Store the quantized 31 MB model in QNX shared memory (`/dev/shmem/ggml-tiny.en-q5_1.bin`) so it lives in RAM with zero disk footprint and fast loading.

```bash
curl -L -o ggml-tiny.en-q5_1.bin \
  https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-tiny.en-q5_1.bin

scp -P 2222 upstream/whisper.cpp/build-qnx-x86_64/bin/whisper-cli \
            upstream/whisper.cpp/build-qnx-x86_64/bin/whisper-bench \
            upstream/whisper.cpp/samples/jfk.wav root@localhost:/tmp/
scp -P 2222 ggml-tiny.en-q5_1.bin root@localhost:/dev/shmem/ggml-tiny.en-q5_1.bin

ssh -p 2222 root@localhost '/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 4'
```

Expected output:
```text
[00:00:00.000 --> 00:00:10.480]   and so my fellow Americans ask not what your country can do for you ask what you can do for your country
```

## Measured Benchmarks on QNX 8.0 (QEMU/KVM, 4 vCPUs, 1 GB RAM)

Model: `ggml-tiny.en-q5_1.bin` (`31.57 MB`), Audio: `samples/jfk.wav` (`11.0 s`, 16 kHz PCM), CPU flags: `SSE3 | SSSE3 | AVX | AVX2 | F16C | FMA | REPACK`.

| Threads | Model Load | Encode | Batch Decode (135) | Total Time | Speed vs Real-Time |
|---:|---:|---:|---:|---:|---:|
| 1 | 129.7 ms | 914.4 ms | 336.5 ms | **1,705 ms** | **6.45x RT** |
| 2 | 129.2 ms | 508.2 ms | 205.4 ms | **1,148 ms** | **9.58x RT** |
| 4 | 138.2 ms | 425.7 ms | 207.3 ms | **1,073 ms** | **10.25x RT** |

`whisper-bench -m /dev/shmem/ggml-tiny.en-q5_1.bin -t 4`:
- Encoder: `427.96 ms`
- Decoder (256 runs): `4.65 ms/token`
- Batch decode (320 runs): `1.66 ms/run`
- Prompt eval (4096 runs): `0.78 ms/run`

## Verification

```bash
./tests/verify_patch.sh /tmp/qnx-whisper-build/whisper.cpp root@localhost 2222
```

## License

MIT, see [`LICENSE`](LICENSE). Upstream `whisper.cpp` is also MIT licensed.
