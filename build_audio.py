#!/usr/bin/env python3
"""Download switch sound tests via ~/mm/notes/yt2mp3/yt2mp3.py, trim verified
keyboard-only typing segments, loudness-match them, and extract isolated
single-keystroke WAV sprites for interactive typing in the browser.
"""

import json
import math
import os
import re
import struct
import subprocess
import wave

ROOT = os.path.dirname(os.path.abspath(__file__))
RAW_DIR = os.environ.get("YT2MP3_RAW_DIR", "/tmp/yt2mp3_raw")
YT2MP3 = os.path.expanduser("~/mm/notes/yt2mp3/yt2mp3.py")
TYPING_DIR = os.path.join(ROOT, "audio", "typing")
KEYS_DIR = os.path.join(ROOT, "audio", "keys")
VERIFY_DIR = "/tmp/switch_verify"

# All 11 verified full-keyboard recordings & pure-typing windows (no intro music, no speech).
SWITCHES = [
    {
        "pos": "1-9",
        "slug": "1-9-keychron-k-pro-blue",
        "name": "Keychron K Pro Blue",
        "brand": "Keychron",
        "mechanism": "click jacket",
        "force": "60±10 gf",
        "force_gf": 60,
        "pre_travel": "2.0 mm",
        "total_travel": "4.0 mm",
        "pins": "3-pin",
        "recording": "Keychron V1 · OSA PBT",
        "source_url": "https://www.youtube.com/watch?v=liZp0GJk7jk&t=186s",
        "raw_url": "https://www.youtube.com/watch?v=liZp0GJk7jk",
        "raw_file": "Keychron V1 Typing Sound Test.mp3",
        "typing_window": (186.0, 198.0),
        "single_window": (181.0, 284.0),
        "accent": "#3b82f6",
    },
    {
        "pos": "3-1",
        "slug": "3-1-gateron-phantom-blue",
        "name": "Gateron Phantom Blue",
        "brand": "Gateron",
        "mechanism": "click jacket",
        "force": "60±15 gf",
        "force_gf": 60,
        "pre_travel": "2.3 mm",
        "total_travel": "4.0 mm",
        "pins": "3-pin",
        "recording": "Keychron Q3 (modded)",
        "source_url": "https://www.youtube.com/watch?v=GEu-316ZFYM&t=60s",
        "raw_url": "https://www.youtube.com/watch?v=GEu-316ZFYM",
        "raw_file": "Keychron Q3 + Gateron Phantom Blue Sound Test.mp3",
        "typing_window": (60.0, 72.0),
        "single_window": (28.0, 102.0),
        "accent": "#2563eb",
    },
    {
        "pos": "5-8",
        "slug": "5-8-gateron-g-pro-3-blue",
        "name": "Gateron G Pro 3.0 Blue",
        "brand": "Gateron",
        "mechanism": "click jacket",
        "force": "60±15 gf",
        "force_gf": 60,
        "pre_travel": "2.3 mm",
        "total_travel": "4.0 mm",
        "pins": "3-pin",
        "recording": "Keychron K8 TKL · PBT",
        "source_url": "https://youtu.be/f8yBByudQKk?t=98",
        "raw_url": "https://youtu.be/f8yBByudQKk",
        "raw_file": "Keychron K8 TKL Sound Test with Gateron G Pro Blue 3.0 Clicky Switches.mp3",
        "typing_window": (98.0, 110.0),
        "single_window": (139.0, 150.5),
        "accent": "#0284c7",
    },
    {
        "pos": "7-2",
        "slug": "7-2-kailh-box-white",
        "name": "Kailh Box White",
        "brand": "Kailh",
        "mechanism": "click bar",
        "force": "45±15 gf",
        "force_gf": 45,
        "pre_travel": "1.8 mm",
        "total_travel": "3.6 mm",
        "pins": "3-pin",
        "recording": "Tofu60 · Brass · GMK",
        "source_url": "https://youtu.be/hlCjITJI02Q?t=72",
        "raw_url": "https://youtu.be/hlCjITJI02Q",
        "raw_file": "The Ultimate KAILH BOX WHITE Sound Test ｜ Light and Crisp!.mp3",
        "typing_window": (72.0, 84.0),
        "single_window": (70.0, 110.0),
        "accent": "#d4d4d8",
    },
    {
        "pos": "7-8",
        "slug": "7-8-kailh-white-owl",
        "name": "Kailh White Owl",
        "brand": "Kailh",
        "mechanism": "click bar",
        "force": "46±20 gf",
        "force_gf": 46,
        "pre_travel": "1.8 mm",
        "total_travel": "3.6 mm",
        "pins": "5-pin",
        "recording": "Tofu60 · FR4 · GMK",
        "source_url": "https://youtu.be/AFeuUqVhHvc?t=95",
        "raw_url": "https://youtu.be/AFeuUqVhHvc",
        "raw_file": "Kailh White Owl Sound Test with GMK, MT3 and SA Keycaps.mp3",
        "typing_window": (95.0, 107.0),
        "single_window": (121.5, 129.5),
        "accent": "#e4e4e7",
    },
    {
        "pos": "8-8",
        "slug": "8-8-kailh-box-v2-white",
        "name": "Kailh Box V2 White",
        "brand": "Kailh",
        "mechanism": "click bar",
        "force": "45±15 gf",
        "force_gf": 45,
        "pre_travel": "1.8 mm",
        "total_travel": "3.6 mm",
        "pins": "5-pin",
        "recording": "Tofu60 · FR4 · GMK",
        "source_url": "https://youtu.be/2a5kL-XRa4s?t=95",
        "raw_url": "https://youtu.be/2a5kL-XRa4s",
        "raw_file": "Kailh BOX White V2 Sound Test with GMK, MT3 and SA Keycaps ｜ Perfect!.mp3",
        "typing_window": (95.0, 107.0),
        "single_window": (121.5, 129.5),
        "accent": "#f4f4f5",
    },
    {
        "pos": "8-9",
        "slug": "8-9-kailh-box-pale-blue",
        "name": "Kailh Box Pale Blue",
        "brand": "Kailh",
        "mechanism": "click bar",
        "force": "60±15 gf",
        "force_gf": 60,
        "pre_travel": "1.8 mm",
        "total_travel": "3.6 mm",
        "pins": "3-pin",
        "recording": "Tofu60 · Brass · GMK",
        "source_url": "https://youtu.be/MXLYrjawyq8?t=76",
        "raw_url": "https://youtu.be/MXLYrjawyq8",
        "raw_file": "The Ultimate KAILH BOX PALE BLUE Sound Test ｜ The Perfect Balance!.mp3",
        "typing_window": (76.0, 88.0),
        "single_window": (70.0, 109.0),
        "accent": "#7dd3fc",
    },
    {
        "pos": "9-3",
        "slug": "9-3-kailh-box-summer",
        "name": "Kailh Box Summer",
        "brand": "Kailh",
        "mechanism": "click bar",
        "force": "50±15 gf",
        "force_gf": 50,
        "pre_travel": "1.8 mm",
        "total_travel": "3.6 mm",
        "pins": "5-pin",
        "recording": "Tofu60 · FR4 · GMK",
        "source_url": "https://youtu.be/-LsyOjXZAos?t=96",
        "raw_url": "https://youtu.be/-LsyOjXZAos",
        "raw_file": "Kailh BOX Summer Sound Test with GMK, MT3 and SA Keycaps.mp3",
        "typing_window": (96.0, 108.0),
        "single_window": (123.5, 133.8),
        "accent": "#34d399",
    },
    {
        "pos": "9-6",
        "slug": "9-6-kailh-speed-gold",
        "name": "Kailh Speed Gold",
        "brand": "Kailh",
        "mechanism": "click jacket",
        "force": "50±10 gf",
        "force_gf": 50,
        "pre_travel": "1.4 mm",
        "total_travel": "3.5 mm",
        "pins": "3-pin",
        "recording": "Tofu60 · Brass · GMK",
        "source_url": "https://youtu.be/4_l_TmzBPZE?t=82",
        "raw_url": "https://youtu.be/4_l_TmzBPZE",
        "raw_file": "The Ultimate KAILH SPEED GOLD Sound Test ｜ The Speed Bronze Opposite!.mp3",
        "typing_window": (82.0, 94.0),
        "single_window": (68.0, 106.0),
        "accent": "#f59e0b",
    },
    {
        "pos": "10-3",
        "slug": "10-3-kailh-pro-light-green",
        "name": "Kailh Pro Light Green",
        "brand": "Kailh",
        "mechanism": "click jacket",
        "force": "50±10 gf",
        "force_gf": 50,
        "pre_travel": "1.7 mm",
        "total_travel": "3.6 mm",
        "pins": "3-pin",
        "recording": "Tofu60 · Brass · GMK",
        "source_url": "https://youtu.be/xy_YzGbIwfU?t=83",
        "raw_url": "https://youtu.be/xy_YzGbIwfU",
        "raw_file": "The Ultimate KAILH PRO LIGHT GREEN Sound Test ｜ Classic Click Jacket!.mp3",
        "typing_window": (83.0, 95.0),
        "single_window": (70.0, 109.0),
        "accent": "#4ade80",
    },
    {
        "pos": "10-4",
        "slug": "10-4-kailh-speed-pro-sage",
        "name": "Kailh Speed Pro Sage",
        "brand": "Kailh",
        "mechanism": "click jacket",
        "force": "70±15 gf",
        "force_gf": 70,
        "pre_travel": "1.7 mm",
        "total_travel": "3.6 mm",
        "pins": "3-pin",
        "recording": "Tofu60 · FR4 · GMK",
        "source_url": "https://www.youtube.com/watch?v=nAC3PXQu2sQ&t=95s",
        "raw_url": "https://www.youtube.com/watch?v=nAC3PXQu2sQ",
        "raw_file": "Kailh Pro Heavy Sage Sound Test with GMK, MT3 and SA Keycaps.mp3",
        "typing_window": (95.0, 107.0),
        "single_window": (121.5, 129.5),
        "accent": "#84cc16",
    },
]

TARGET_LUFS = -25.0
SR = 44100
SLOT_MS = 160
SLOT_SAMPLES = SR * SLOT_MS // 1000  # 7056 samples = exact 160ms
N_HITS = 5


def ensure_raw_files():
    os.makedirs(RAW_DIR, exist_ok=True)
    missing_urls = []
    for sw in SWITCHES:
        if not os.path.isfile(os.path.join(RAW_DIR, sw["raw_file"])):
            missing_urls.append(sw["raw_url"])
    if missing_urls:
        env = dict(os.environ, YT2MP3_DIR=RAW_DIR)
        subprocess.run(["python3", YT2MP3, *missing_urls], env=env, stdin=subprocess.DEVNULL, check=True)


def measure_lufs(src, t0, t1):
    p = subprocess.run(
        [
            "ffmpeg", "-v", "info", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src,
            "-af", f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=15:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True,
    )
    txt = p.stderr.decode("utf-8", errors="ignore")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", txt, re.S)
    stats = json.loads(m.group(0))
    return float(stats["input_i"]), float(stats["input_tp"])


def compute_waveform_bars(mp3_path, n_bars=72):
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", mp3_path, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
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
        # Mix RMS and 95th-percentile peak so click transients look crisp
        rms = math.sqrt(sum(x * x for x in seg) / len(seg)) / 32768.0
        pk = max(abs(x) for x in seg) / 32768.0
        val = 0.65 * (rms ** 0.55) + 0.35 * (pk ** 0.7)
        bars.append(val)
    mx = max(bars) or 1.0
    return [round(min(1.0, b / mx), 3) for b in bars]


def extract_key_sprite(src, t0, t1, out_wav):
    """Extract N_HITS crisp, isolated keystrokes into an exact-stride WAV sprite."""
    raw = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src,
         "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"]
    )
    n = len(raw) // 2
    s = struct.unpack(f"<{n}h", raw)

    # 2ms envelope for accurate onset detection
    step = SR // 500  # 88 samples = 2ms
    env = [max(abs(x) for x in s[i : i + step]) / 32768.0 for i in range(0, n - step, step)]
    max_e = max(env) or 1e-9

    # Candidate isolated hits: clean quiet pre-window, strong sharp peak, clean quiet tail
    # (no second keystroke bleeding in, no low-frequency rumble)
    cands = []
    i = 25
    while i < len(env) - 95:
        if env[i] > 0.30 * max_e and env[i] >= max(env[i - 8 : i + 25]):
            pre = max(env[i - 18 : i - 4])
            # Check for clean quiet tail in 95..155ms (i+48..i+78)
            tail = max(env[i + 50 : i + 78])
            if pre < 0.12 * env[i] and tail < 0.20 * env[i]:
                # Walk backwards from peak to exact sharp onset (> 8% of hit peak)
                onset = i
                thresh = 0.08 * env[i]
                while onset > i - 16 and onset > 2 and env[onset - 1] > thresh:
                    onset -= 1
                # Reject hits with another loud peak > 45% of main peak after +60ms
                later = max(env[onset + 30 : onset + 80])
                if later > 0.45 * env[i]:
                    i += 25
                    continue
                score = (1.0 - pre / env[i]) * 2.5 + (1.0 - tail / env[i]) * 2.0 + (1.0 - later / env[i]) * 1.5
                cands.append((score, onset * step, env[i]))
                i += 85
                continue
        i += 1

    # Fallback: relax thresholds slightly if fewer than N_HITS found
    if len(cands) < N_HITS:
        i = 20
        while i < len(env) - 90:
            if env[i] > 0.25 * max_e and env[i] >= max(env[i - 6 : i + 18]):
                pre = max(env[i - 14 : i - 4])
                onset = i
                thresh = 0.08 * env[i]
                while onset > i - 14 and onset > 2 and env[onset - 1] > thresh:
                    onset -= 1
                if pre < 0.18 * env[i] and all(abs(onset * step - c[1]) > SR * 0.22 for c in cands):
                    tail = max(env[onset + 45 : onset + 78])
                    score = (1.0 - pre / env[i]) + (1.0 - tail / env[i])
                    cands.append((score, onset * step, env[i]))
                    i += 75
                    continue
            i += 1

    # Pick top N_HITS spaced nicely apart, sorted chronologically
    cands.sort(key=lambda x: x[0], reverse=True)
    picked = []
    for c in cands:
        if all(abs(c[1] - p[1]) > SR * 0.25 for p in picked):
            picked.append(c)
        if len(picked) == N_HITS:
            break
    picked.sort(key=lambda x: x[1])

    # Assemble exact-stride sprite: each hit occupies SLOT_SAMPLES (200ms),
    # with onset aligned at +3ms (132 samples) so keydown feels instantaneous!
    pre_pad = int(SR * 0.003)  # 3ms lead-in
    fade_in = int(SR * 0.002)  # 2ms anti-click fade-in
    fade_out = int(SR * 0.030)  # 30ms smooth tail fade-out

    sprite = []
    for _, onset_samp, _ in picked:
        start = max(0, onset_samp - pre_pad)
        seg = list(s[start : start + SLOT_SAMPLES])
        if len(seg) < SLOT_SAMPLES:
            seg += [0] * (SLOT_SAMPLES - len(seg))
        # Remove tiny DC offset
        mean = sum(seg) / len(seg)
        seg = [x - mean for x in seg]
        # Peak normalize hit to -2.5 dBFS (0.75 of full scale) for crisp consistent typing
        pk = max(abs(x) for x in seg) or 1.0
        scale = (0.75 * 32767.0) / pk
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
    os.makedirs(TYPING_DIR, exist_ok=True)
    os.makedirs(KEYS_DIR, exist_ok=True)
    os.makedirs(VERIFY_DIR, exist_ok=True)
    ensure_raw_files()

    manifest = []
    spec_imgs = []
    key_imgs = []

    for sw in SWITCHES:
        src = os.path.join(RAW_DIR, sw["raw_file"])
        t0, t1 = sw["typing_window"]
        dur = t1 - t0
        in_i, in_tp = measure_lufs(src, t0, t1)
        gain = TARGET_LUFS - in_i

        # Linear gain to exact TARGET_LUFS + transparent safety limiter only if a freak peak > -1.0 dBFS
        out_mp3 = os.path.join(TYPING_DIR, f"{sw['slug']}.mp3")
        af = (
            f"volume={gain:.2f}dB,"
            f"alimiter=level_in=1:level_out=1:limit=0.89:attack=0.5:release=15:level=disabled,"
            f"afade=t=in:st=0:d=0.04,afade=t=out:st={dur-0.08:.2f}:d=0.08"
        )
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src,
                "-af", af, "-map_metadata", "-1", "-c:a", "libmp3lame", "-b:a", "160k", out_mp3,
            ],
            check=True,
        )
        out_i, out_tp = measure_lufs(out_mp3, 0.0, dur)
        bars = compute_waveform_bars(out_mp3, n_bars=72)

        # Single-keystroke WAV sprite
        k0, k1 = sw["single_window"]
        out_wav = os.path.join(KEYS_DIR, f"{sw['slug']}.wav")
        n_hits, hit_times = extract_key_sprite(src, k0, k1, out_wav)

        # Verification images
        sp_img = os.path.join(VERIFY_DIR, f"{sw['slug']}_spec.png")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", out_mp3,
             "-lavfi", "showspectrumpic=s=720x90:legend=0:scale=log:color=magma", sp_img],
            check=True,
        )
        spec_imgs.append(sp_img)

        kw_img = os.path.join(VERIFY_DIR, f"{sw['slug']}_keys.png")
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", out_wav,
             "-lavfi", "showwavespic=s=720x80:colors=#7aa2ff", kw_img],
            check=True,
        )
        key_imgs.append(kw_img)

        print(
            f"{sw['pos']:4s} {sw['name']:24s} | "
            f"I: {in_i:5.1f}->{out_i:5.1f} LUFS (gain {gain:+5.1f}dB, TP {out_tp:5.1f}) | "
            f"{n_hits} hits @{hit_times}"
        )

        manifest.append({
            "pos": sw["pos"],
            "slug": sw["slug"],
            "name": sw["name"],
            "brand": sw["brand"],
            "mechanism": sw["mechanism"],
            "force": sw["force"],
            "force_gf": sw["force_gf"],
            "pre_travel": sw["pre_travel"],
            "total_travel": sw["total_travel"],
            "pins": sw["pins"],
            "recording": sw["recording"],
            "source_url": sw["source_url"],
            "accent": sw["accent"],
            "typing_audio": f"audio/typing/{sw['slug']}.mp3",
            "typing_duration": round(dur, 2),
            "key_sprite": f"audio/keys/{sw['slug']}.wav",
            "key_hits": n_hits,
            "key_slot_ms": SLOT_MS,
            "waveform": bars,
        })

    # Stack verification images
    sp_in = sum((["-i", p] for p in spec_imgs), [])
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *sp_in, "-filter_complex", f"vstack=inputs={len(spec_imgs)}",
         os.path.join(VERIFY_DIR, "typing_spectrograms.png")],
        check=True,
    )
    kw_in = sum((["-i", p] for p in key_imgs), [])
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", *kw_in, "-filter_complex", f"vstack=inputs={len(key_imgs)}",
         os.path.join(VERIFY_DIR, "key_sprites_waveforms.png")],
        check=True,
    )

    with open(os.path.join(ROOT, "audio", "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"\nWrote audio/manifest.json ({len(manifest)} switches)")


if __name__ == "__main__":
    main()
