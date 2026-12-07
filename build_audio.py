#!/usr/bin/env python3
"""Build the sound assets for "My Top 4 Tactile Switches".

Downloads four verified YouTube typing tests (if the source audio is missing),
cuts a continuous typing clip out of each, loudness-matches them to -25 LUFS,
and extracts five isolated single-keystroke WAV sprites for the interactive
typing playground.

Everything is deliberately kept reproducible: the exact source video, typing
window and single-key window are part of the SWITCHES table below.

Usage:
    pip install yt-dlp
    python3 build_audio.py

Optional environment variables:
    YT_DLP       path to yt-dlp (default: yt-dlp on PATH)
    FFMPEG       path to ffmpeg (default: ffmpeg on PATH)
    RAW_DIR      where the source audio is cached (default: ./raw_audio)
"""

import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import wave

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.environ.get("RAW_DIR", os.path.join(ROOT, "raw_audio"))
YT_DLP = os.environ.get("YT_DLP", "yt-dlp")
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
TYPING_DIR = os.path.join(ROOT, "audio", "typing")
KEYS_DIR = os.path.join(ROOT, "audio", "keys")
VERIFY_DIR = os.environ.get("VERIFY_DIR", "/tmp/tactile_verify")

# Ranked top 4. pos == rank. Every audio source is a real typing test of that
# exact switch, recorded on the board listed in "recording".
SWITCHES = [
    {
        "pos": "1",
        "slug": "1-gazzew-boba-u4t",
        "name": "Gazzew Boba U4T",
        "short": "Boba U4T",
        "brand": "Gazzew",
        "mechanism": "tactile",
        "specs": ["68 g bottom-out", "3.2 mm travel", "5-pin", "long pole"],
        "force": "68 g bottom-out",
        "force_gf": 68,
        "recording": "TOFU65 · aluminum · Chalk-A PBT",
        "profile": "The deep-thock benchmark: a big, round bump, a soft long-pole bottom-out and almost no ping.",
        "note": "stock sound",
        "source_url": "https://youtu.be/SDb3tQitMTE?t=6",
        "raw_url": "https://www.youtube.com/watch?v=SDb3tQitMTE",
        "raw_file": "SDb3tQitMTE.m4a",
        "typing_window": (6.0, 18.0),
        "single_window": (2.0, 31.0),
        "accent": "#e8c39e",
    },
    {
        "pos": "2",
        "slug": "2-zealio-v2-redux",
        "name": "Zealio V2 Redux",
        "short": "Zealio V2 Redux",
        "brand": "Zeal",
        "mechanism": "tactile",
        "specs": ["65 g bottom-out", "4.0 mm travel", "5-pin", "bump at top"],
        "force": "65 g bottom-out",
        "force_gf": 65,
        "recording": "KBDfans 60% Anode · DZ60 · stock 65 g",
        "profile": "A long, drawn-out bump that starts at the very top. Crisp, clean and almost surgically precise.",
        "note": "stock 65 g",
        "source_url": "https://youtu.be/QGFylZt0ICk?t=43",
        "raw_url": "https://www.youtube.com/watch?v=QGFylZt0ICk",
        "raw_file": "QGFylZt0ICk.m4a",
        "typing_window": (43.0, 55.0),
        "single_window": (2.0, 60.0),
        "highpass": 90,
        "accent": "#b49cff",
    },
    {
        "pos": "3",
        "slug": "3-gateron-oil-king-heavy-tactile",
        "name": "Gateron Oil King Heavy Tactile",
        "short": "Oil King Heavy Tactile",
        "brand": "Gateron",
        "mechanism": "tactile",
        "specs": ["60 g operating", "3.4 mm travel", "20 mm spring", "5-pin"],
        "force": "60 g operating",
        "force_gf": 60,
        "recording": "TOFU60 · FR4 · GMK",
        "profile": "Twenty millimetres of spring under a snappy, factory-lubed bump. Heavy on paper, effortless in a sentence.",
        "note": "factory lube",
        "source_url": "https://youtu.be/9D6FxTVj8LY?t=102",
        "raw_url": "https://www.youtube.com/watch?v=9D6FxTVj8LY",
        "raw_file": "9D6FxTVj8LY.m4a",
        "typing_window": (102.0, 114.0),
        "single_window": (101.0, 127.0),
        "accent": "#eab308",
    },
    {
        "pos": "4",
        "slug": "4-durock-t1-tactile",
        "name": "DUROCK T1 Tactile",
        "short": "DUROCK T1",
        "brand": "DUROCK",
        "mechanism": "tactile",
        "specs": ["67 g actuation", "4.0 mm travel", "5-pin", "smoky PC top"],
        "force": "67 g actuation",
        "force_gf": 67,
        "recording": "D65 · PC plate · HK 9009 PBT",
        "profile": "The honest value pick. A sharp, rounded 67 g bump, a loud poppy bottom-out and zero drama.",
        "note": "stock switches",
        "source_url": "https://youtu.be/7oaiSxm-pSc?t=54",
        "raw_url": "https://www.youtube.com/watch?v=7oaiSxm-pSc",
        "raw_file": "7oaiSxm-pSc.m4a",
        "typing_window": (54.0, 66.0),
        "single_window": (33.0, 92.0),
        "accent": "#9aa7b8",
    },
]

TARGET_LUFS = -25.0
SR = 44100
SLOT_MS = 160
SLOT_SAMPLES = SR * SLOT_MS // 1000  # exact 160 ms stride
N_HITS = 5


def ensure_raw_files():
    os.makedirs(RAW_DIR, exist_ok=True)
    missing = []
    for sw in SWITCHES:
        path = os.path.join(RAW_DIR, sw["raw_file"])
        if not os.path.isfile(path):
            missing.append((sw, path))
    if not missing:
        return
    if not shutil.which(YT_DLP):
        raise SystemExit(
            "Missing source audio and no yt-dlp found.\n"
            f"Install it (`pip install yt-dlp`) or drop the files into {RAW_DIR}: "
            + ", ".join(sw["raw_file"] for sw, _ in missing)
        )
    os.makedirs(RAW_DIR, exist_ok=True)
    for sw, path in missing:
        print(f"downloading {sw['raw_url']} -> {path}")
        subprocess.run(
            [YT_DLP, "-f", "bestaudio[ext=m4a]/bestaudio", "-o", path, sw["raw_url"]],
            check=True,
        )


def file_hash(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:10]


def run_ffmpeg(args, **kwargs):
    return subprocess.run([FFMPEG, "-v", "error", *args], check=True, **kwargs)


def measure_lufs(src, t0, t1):
    p = subprocess.run(
        [
            FFMPEG, "-v", "info", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src,
            "-af", f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=15:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
    )
    txt = p.stderr.decode("utf-8", errors="ignore")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", txt, re.S)
    if not m:
        raise RuntimeError(f"loudnorm did not report stats for {src}")
    stats = json.loads(m.group(0))
    return float(stats["input_i"]), float(stats["input_tp"])


def compute_waveform_bars(mp3_path, n_bars=72):
    raw = subprocess.check_output(
        [FFMPEG, "-v", "error", "-i", mp3_path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
    )
    n = len(raw) // 2
    samples = struct.unpack(f"<{n}h", raw)
    chunk = max(1, n // n_bars)
    bars = []
    for i in range(n_bars):
        seg = samples[i * chunk : (i + 1) * chunk]
        if not seg:
            bars.append(0.0)
            continue
        rms = math.sqrt(sum(x * x for x in seg) / len(seg)) / 32768.0
        peak = max(abs(x) for x in seg) / 32768.0
        val = 0.65 * (rms ** 0.55) + 0.35 * (peak ** 0.7)
        bars.append(val)
    mx = max(bars) or 1.0
    return [round(min(1.0, b / mx), 3) for b in bars]


def extract_key_sprite(src, t0, t1, out_wav):
    """Extract N_HITS crisp, isolated keystrokes into an exact-stride WAV sprite."""
    raw = subprocess.check_output(
        [FFMPEG, "-v", "error", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src,
         "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    )
    n = len(raw) // 2
    s = struct.unpack(f"<{n}h", raw)

    # 2 ms envelope for onset detection
    step = SR // 500  # 88 samples
    env = [max(abs(x) for x in s[i : i + step]) / 32768.0 for i in range(0, n - step, step)]
    max_e = max(env) or 1e-9

    # Isolated hits: quiet pre-roll, sharp peak, clean tail and no second click
    cands = []
    i = 25
    while i < len(env) - 95:
        if env[i] > 0.30 * max_e and env[i] >= max(env[i - 8 : i + 25]):
            pre = max(env[i - 18 : i - 4])
            tail = max(env[i + 50 : i + 78])
            if pre < 0.12 * env[i] and tail < 0.20 * env[i]:
                onset = i
                thresh = 0.08 * env[i]
                while onset > i - 16 and onset > 2 and env[onset - 1] > thresh:
                    onset -= 1
                later = max(env[onset + 30 : onset + 80])
                if later > 0.45 * env[i]:
                    i += 25
                    continue
                score = (
                    (1.0 - pre / env[i]) * 2.5
                    + (1.0 - tail / env[i]) * 2.0
                    + (1.0 - later / env[i]) * 1.5
                )
                cands.append((score, onset * step, env[i]))
                i += 85
                continue
        i += 1

    # Relaxed fallback when the strict pass finds too few clean hits
    if len(cands) < N_HITS:
        i = 20
        while i < len(env) - 90:
            if env[i] > 0.25 * max_e and env[i] >= max(env[i - 6 : i + 18]):
                pre = max(env[i - 14 : i - 4])
                onset = i
                thresh = 0.08 * env[i]
                while onset > i - 14 and onset > 2 and env[onset - 1] > thresh:
                    onset -= 1
                if pre < 0.18 * env[i] and all(
                    abs(onset * step - c[1]) > SR * 0.22 for c in cands
                ):
                    tail = max(env[onset + 45 : onset + 78])
                    score = (1.0 - pre / env[i]) + (1.0 - tail / env[i])
                    cands.append((score, onset * step, env[i]))
                    i += 75
                    continue
            i += 1

    cands.sort(key=lambda x: x[0], reverse=True)
    picked = []
    for c in cands:
        if all(abs(c[1] - p[1]) > SR * 0.25 for p in picked):
            picked.append(c)
        if len(picked) == N_HITS:
            break
    picked.sort(key=lambda x: x[1])

    pre_pad = int(SR * 0.003)   # 3 ms lead-in so keydown feels instant
    fade_in = int(SR * 0.002)   # 2 ms anti-click
    fade_out = int(SR * 0.030)  # 30 ms tail fade

    sprite = []
    for _, onset_samp, _ in picked:
        start = max(0, onset_samp - pre_pad)
        seg = list(s[start : start + SLOT_SAMPLES])
        if len(seg) < SLOT_SAMPLES:
            seg += [0] * (SLOT_SAMPLES - len(seg))
        mean = sum(seg) / len(seg)
        seg = [x - mean for x in seg]
        peak = max(abs(x) for x in seg) or 1.0
        scale = (0.75 * 32767.0) / peak
        out_seg = []
        for idx, x in enumerate(seg):
            v = x * scale
            if idx < fade_in:
                v *= idx / fade_in
            elif idx >= SLOT_SAMPLES - fade_out:
                rem = SLOT_SAMPLES - 1 - idx
                v *= rem / fade_out
            out_seg.append(max(-32767, min(32767, int(round(v)))))
        sprite.extend(out_seg)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(struct.pack(f"<{len(sprite)}h", *sprite))

    return len(picked), [round(t0 + p[1] / SR, 2) for p in picked]


def main():
    for d in (TYPING_DIR, KEYS_DIR, VERIFY_DIR):
        os.makedirs(d, exist_ok=True)
    ensure_raw_files()

    manifest = []
    spec_imgs = []

    for sw in SWITCHES:
        src = os.path.join(RAW_DIR, sw["raw_file"])
        t0, t1 = sw["typing_window"]
        dur = t1 - t0
        in_i, _ = measure_lufs(src, t0, t1)
        gain = TARGET_LUFS - in_i

        # One consistent chain for every switch: DC/rumble high-pass, exact
        # loudness match, transparent limiter, tiny fades to avoid edge clicks.
        # The gain is iterated after rendering because the limiter can shave a
        # few dB off peaky clips; this guarantees every clip lands on the same
        # integrated loudness instead of merely "close enough".
        out_mp3 = os.path.join(TYPING_DIR, f"{sw['slug']}.mp3")
        hp = sw.get("highpass", 65)
        for _attempt in range(6):
            af = (
                f"highpass=f={hp},"
                f"volume={gain:.2f}dB,"
                "alimiter=level_in=1:level_out=1:limit=0.92:attack=0.5:release=15:level=disabled,"
                f"afade=t=in:st=0:d=0.04,afade=t=out:st={dur-0.08:.2f}:d=0.08"
            )
            run_ffmpeg(
                [
                    "-y", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src,
                    "-af", af, "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "160k", out_mp3,
                ]
            )
            out_i, out_tp = measure_lufs(out_mp3, 0.0, dur)
            error = TARGET_LUFS - out_i
            if abs(error) <= 0.05:
                break
            gain += error * 0.9
        else:
            print(f"WARNING: {sw['name']} landed at {out_i:.2f} LUFS after 6 passes")
        bars = compute_waveform_bars(out_mp3, n_bars=72)

        k0, k1 = sw["single_window"]
        out_wav = os.path.join(KEYS_DIR, f"{sw['slug']}.wav")
        n_hits, hit_times = extract_key_sprite(src, k0, k1, out_wav)

        sp_img = os.path.join(VERIFY_DIR, f"{sw['slug']}_spec.png")
        run_ffmpeg(
            [
                "-y", "-i", out_mp3,
                "-lavfi", "showspectrumpic=s=720x90:legend=0:scale=log:color=magma", sp_img,
            ]
        )
        spec_imgs.append(sp_img)

        print(
            f"{sw['pos']:>2} {sw['name']:34s} | "
            f"{in_i:5.1f} -> {out_i:5.1f} LUFS (gain {gain:+5.1f} dB, TP {out_tp:5.1f}) | "
            f"{n_hits} hits @ {hit_times}"
        )

        manifest.append({
            "pos": sw["pos"],
            "rank": int(sw["pos"]),
            "slug": sw["slug"],
            "name": sw["name"],
            "short": sw["short"],
            "brand": sw["brand"],
            "mechanism": sw["mechanism"],
            "specs": sw["specs"],
            "force": sw["force"],
            "force_gf": sw["force_gf"],
            "recording": sw["recording"],
            "profile": sw["profile"],
            "note": sw["note"],
            "source_url": sw["source_url"],
            "lufs": round(out_i, 1),
            "accent": sw["accent"],
            "typing_audio": f"audio/typing/{sw['slug']}.mp3?v={file_hash(out_mp3)}",
            "typing_duration": round(dur, 2),
            "key_sprite": f"audio/keys/{sw['slug']}.wav?v={file_hash(out_wav)}",
            "key_hits": n_hits,
            "key_slot_ms": SLOT_MS,
            "waveform": bars,
        })

    sp_in = sum((["-i", p] for p in spec_imgs), [])
    run_ffmpeg(
        [
            "-y", *sp_in, "-filter_complex", f"vstack=inputs={len(spec_imgs)}",
            os.path.join(VERIFY_DIR, "typing_spectrograms.png"),
        ]
    )

    with open(os.path.join(ROOT, "audio", "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"\nWrote audio/manifest.json ({len(manifest)} switches)")


if __name__ == "__main__":
    main()
