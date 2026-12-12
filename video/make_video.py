"""
Builds the whisper-qnx demo video (< 2 minutes) from live QNX 8.0 runs.
"""
import asyncio, html, os, subprocess, time

OUT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(OUT)
TMP = os.path.join(OUT, "build")
os.makedirs(TMP, exist_ok=True)
VOICE = "en-US-AndrewNeural"
SSH = ["ssh", "-n", "-p", "2222", "-o", "StrictHostKeyChecking=no",
       "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "root@localhost"]
SRC = "/tmp/qnx-whisper-build/whisper.cpp"

SEGMENTS = [
    ("title", "Offline voice recognition on a real time operating system, with zero cloud dependency. "
              "This is whisper Q N X, a native port of whisper dot c p p and g g m l to Q N X eight."),
    ("patch", "Upstream g g m l had two gaps on Q N X eight. Its dynamic backend loader failed to resolve the executable path, "
              "printing seventeen errors on every run, and its thread affinity and real time priority hooks were empty stubs. "
              "Our patch adds slash proc slash self slash exefile support, native ThreadCtl CPU runmask pinning, and SCHED FIFO priorities."),
    ("build", "With a single Q N X eight CMake toolchain using q c c twelve point two, the same build produces native binaries "
              "for both x eighty six sixty four with AVX two and ARM sixty four for Raspberry Pi and automotive targets."),
    ("live", "Here is the patched whisper c l i running live on Q N X eight in QEMU, loading a thirty one megabyte quantized model "
             "from Q N X shared memory. Zero startup errors, and eleven seconds of speech transcribed cleanly in just over one second, "
             "more than ten times faster than real time."),
    ("end", "whisper Q N X. Native Q N X eight toolchain, upstream g g m l patches, ten x real time offline speech recognition, "
            "and MIT licensed."),
]


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return (r.stdout + r.stderr).rstrip()


def probe_dur(path):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                     "-of", "default=nw=1:nk=1", path]).strip())


def tts():
    d = {}
    for k, text in SEGMENTS:
        mp3 = os.path.join(TMP, f"{k}.mp3")
        if os.path.exists(mp3):
            os.remove(mp3)
        subprocess.run([os.path.expanduser("~/vid/bin/edge-tts"), "--voice", VOICE, "--rate", "+5%",
                        "--text", text, "--write-media", mp3], check=True, stdin=subprocess.DEVNULL)
        d[k] = probe_dur(mp3)
    return d


CARD_CSS = """
body{margin:0;background:#0d1117;color:#e6edf3;font-family:'DejaVu Sans',sans-serif;height:100vh;
display:flex;flex-direction:column;justify-content:center;align-items:center;text-align:center}
h1{font-size:66px;margin:0 0 12px} h2{font-size:27px;font-weight:400;color:#8b98a5;margin:0 0 32px}
.tag{display:inline-block;margin:6px;padding:8px 16px;border:1px solid #283039;border-radius:8px;font-size:19px;color:#cfe3f5}
.acc{color:#3fb950} .b{color:#58a6ff}
table{border-collapse:collapse;font-size:22px;margin-top:8px}td,th{padding:9px 20px;border-bottom:1px solid #222a33}
th{color:#8b98a5;font-weight:500;font-size:17px}
td:first-child{text-align:left;color:#cfe3f5} td:last-child{text-align:right;color:#3fb950;font-weight:bold}
"""


def term_html(text, bar):
    return f"""<html><head><style>
body{{margin:0;background:#0d1117;height:100vh;display:flex;align-items:center;justify-content:center}}
.win{{width:1210px;background:#11161d;border:1px solid #283039;border-radius:10px;overflow:hidden}}
.bar{{background:#1a222c;padding:9px 16px;color:#8b98a5;font:15px 'DejaVu Sans Mono',monospace}}
pre{{margin:0;padding:16px 20px;color:#d6e2ee;font:15px/1.44 'DejaVu Sans Mono',monospace;white-space:pre-wrap}}
.p{{color:#58a6ff}}.g{{color:#3fb950}}.c{{color:#6b7c8f}}.y{{color:#d29922}}
</style></head><body><div class=win><div class=bar>{bar}</div><pre>{text}</pre></div></body></html>"""


def gather_live():
    esc = html.escape
    uname = sh(SSH + ["uname -a"])
    f_x86 = sh(["file", f"{SRC}/build-qnx-x86_64/bin/whisper-cli"]).replace(f"{SRC}/build-qnx-x86_64/bin/", "")
    f_arm = sh(["file", f"{SRC}/build-qnx-aarch64le/bin/whisper-cli"]).replace(f"{SRC}/build-qnx-aarch64le/bin/", "")

    out4 = sh(SSH + ["/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 4 2>&1"])
    out2 = sh(SSH + ["/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 2 2>&1"])
    out1 = sh(SSH + ["/tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 1 2>&1"])

    def grab_total(o):
        for line in o.splitlines():
            if "total time" in line:
                return line.split("=")[-1].strip()
        return "—"

    def grab_encode(o):
        for line in o.splitlines():
            if "encode time" in line:
                return line.split("=")[-1].split("/")[0].strip()
        return "—"

    keep_live = []
    for line in out4.splitlines():
        if any(k in line for k in ("loading model from", "model size", "system_info:", "processing '",
                                   "[00:", "load time", "encode time", "batchd time", "total time")):
            keep_live.append(line)

    patch_txt = (
        "<span class=c># patches/0001-ggml-qnx8-support.patch (against ggml-org/whisper.cpp)</span>\n\n"
        "<span class=p>1. ggml/src/ggml-backend-reg.cpp</span>  <span class=c>— fixes 17 startup 'failed to enumerate' errors</span>\n"
        "<span class=g>+ #elif defined(__QNX__)</span>\n"
        "<span class=g>+     FILE * f = fopen(\"/proc/self/exefile\", \"r\");</span>\n"
        "<span class=g>+     /* resolve binary directory from QNX procfs */</span>\n\n"
        "<span class=p>2. ggml/src/ggml-cpu/ggml-cpu.c</span>   <span class=c>— replaces empty stubs with native QNX RTOS calls</span>\n"
        "<span class=g>+ #elif defined(__QNX__)</span>\n"
        "<span class=g>+     RMSK_SET(i, runmask);</span>\n"
        "<span class=g>+     ThreadCtl(_NTO_TCTL_RUNMASK_GET_AND_SET_INHERIT, rdata);</span>\n"
        "<span class=g>+     pthread_setschedparam(pthread_self(), SCHED_FIFO, &amp;p);</span>"
    )

    build_txt = (
        "<span class=p>$</span> source ~/qnx800/qnxsdp-env.sh\n"
        "<span class=p>$</span> ./scripts/build.sh x86_64     <span class=c># qcc 12.2.0 · gcc_ntox86_64_gpp · AVX2+FMA+F16C</span>\n"
        "<span class=g>[42/42] Linking CXX executable bin/whisper-cli</span>\n"
        f"{esc(f_x86[:115])}\n\n"
        "<span class=p>$</span> ./scripts/build.sh aarch64le  <span class=c># qcc 12.2.0 · gcc_ntoaarch64le_gpp · ARM64 / RPi 4</span>\n"
        "<span class=g>[42/42] Linking CXX executable bin/whisper-cli</span>\n"
        f"{esc(f_arm[:115])}"
    )

    live_txt = (
        f"<span class=p>#</span> uname -a\n{esc(uname)}\n\n"
        "<span class=p>#</span> /tmp/whisper-cli -m /dev/shmem/ggml-tiny.en-q5_1.bin -f /tmp/jfk.wav -t 4\n"
        + "\n".join(
            f"<b class=g>{esc(l)}</b>" if l.startswith("[00:") or "total time" in l else esc(l)
            for l in keep_live
        )
    )

    stats = [
        ("1 thread (QNX 8.0 x86_64)", grab_encode(out1), grab_total(out1)),
        ("2 threads (QNX 8.0 x86_64)", grab_encode(out2), grab_total(out2)),
        ("4 threads (QNX 8.0 x86_64)", grab_encode(out4), grab_total(out4)),
    ]
    return patch_txt, build_txt, live_txt, stats


async def make_clips(dur, patch_txt, build_txt, live_txt, stats):
    from playwright.async_api import async_playwright
    title_h = f"""<html><head><style>{CARD_CSS}</style></head><body>
<h1>whisper-<span class=acc>qnx</span></h1>
<h2>Native QNX 8.0 port of <span class=b>whisper.cpp</span> &amp; <span class=b>ggml</span></h2>
<div><span class=tag>qcc 12.2 · x86_64 + aarch64le</span><span class=tag>/proc/self/exefile</span>
<span class=tag>ThreadCtl RUNMASK + SCHED_FIFO</span><span class=tag>10x real-time offline ASR</span></div>
</body></html>"""

    rows = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in stats)
    end_h = f"""<html><head><style>{CARD_CSS}</style></head><body>
<h1>whisper-<span class=acc>qnx</span></h1>
<h2>Live QNX 8.0 QEMU/KVM · ggml-tiny.en-q5_1 (31.6 MB in /dev/shmem) · 11.0 s audio</h2>
<table><tr><th>Configuration</th><th>Encode</th><th>Total</th></tr>{rows}</table>
<h2 style="margin-top:32px;font-size:23px">github.com/sherifdd12/whisper-qnx · MIT · upstream: ggml-org/whisper.cpp</h2>
</body></html>"""

    pages = [
        ("title", title_h, dur["title"] + 0.6),
        ("patch", term_html(patch_txt, "Upstream ggml QNX 8.0 patch · patches/0001-ggml-qnx8-support.patch"), dur["patch"] + 0.6),
        ("build", term_html(build_txt, "Host cross-compilation · QNX SDP 8.0 (x86_64 + aarch64le)"), dur["build"] + 0.6),
        ("live", term_html(live_txt, "root@infusafe (QNX 8.0.0, QEMU/KVM 4 vCPUs) · live transcription"), dur["live"] + 0.8),
        ("end", end_h, dur["end"] + 1.5),
    ]

    clips, marks, offset = [], [], 0.0
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for name, htm, sec in pages:
            cdir = os.path.join(TMP, f"c_{name}")
            os.makedirs(cdir, exist_ok=True)
            for f in os.listdir(cdir):
                os.remove(os.path.join(cdir, f))
            ctx = await b.new_context(viewport={"width": 1280, "height": 720},
                                      record_video_dir=cdir, record_video_size={"width": 1280, "height": 720})
            pg = await ctx.new_page()
            await pg.set_content(htm)
            await pg.wait_for_timeout(int((sec + 0.4) * 1000))
            raw = await pg.video.path()
            await ctx.close()
            out = os.path.join(TMP, f"seg_{name}.mp4")
            subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-ss", "0.25", "-i", raw,
                            "-t", f"{sec:.2f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                            "-pix_fmt", "yuv420p", "-r", "30", "-an", out], check=True)
            d_clip = probe_dur(out)
            clips.append(out)
            marks.append((name, offset))
            offset += d_clip
        await b.close()

    lst = os.path.join(TMP, "clips.txt")
    open(lst, "w", encoding="utf-8").write("".join(f"file '{c}'\n" for c in clips))
    vonly = os.path.join(TMP, "video_only.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", lst, "-c", "copy", vonly], check=True)

    inputs, filters = ["-i", vonly], []
    for i, (k, at) in enumerate(marks, start=1):
        inputs += ["-i", os.path.join(TMP, f"{k}.mp3")]
        ms = int(at * 1000) + 150
        filters.append(f"[{i}:a]adelay={ms}|{ms}[a{i}]")
    fc = ";".join(filters) + ";" + "".join(f"[a{i}]" for i in range(1, len(marks) + 1)) + f"amix=inputs={len(marks)}:normalize=0[aout]"
    final = os.path.join(OUT, "whisper-qnx-demo.mp4")
    subprocess.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", *inputs, "-filter_complex", fc,
                    "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", final],
                   check=True)
    print("stats:", stats)
    print("marks:", [(k, round(t, 1)) for k, t in marks])
    print("video:", final, round(probe_dur(final), 2), "s")


if __name__ == "__main__":
    d = tts()
    print("narration:", round(sum(d.values()), 1), {k: round(v, 1) for k, v in d.items()})
    p, b, l, s = gather_live()
    asyncio.run(make_clips(d, p, b, l, s))
