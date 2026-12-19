#!/usr/bin/env python3
"""Music bed cut to the edit (no credits) and the generator buzz (made here).
The bed is "Drone ambience, A" by Moulaythami (Freesound 546360, CC BY 4.0: credit it in the description);
without that file it falls back to a dark drone in D synthesised here.

    python3 productions/001-milgram/temp_music.py   (after a first build, reads out/timeline.json)
"""
import json
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
BASE = Path(__file__).resolve().parent
rng = np.random.default_rng(1961)


def lp(x, hz, order=2):
    return sosfilt(butter(order, hz, "low", fs=SR, output="sos"), x, axis=0)


def tone(f, t, detune=0.0):
    return np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * (f * 1.003 + detune) * t + 1.3)


BED = BASE / "assets" / "music" / "free" / "moulaythami_drone_ambience_a.mp3"
BED_IN = 8.0  # its fade-in is over by then


def bed(total):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(BED_IN), "-i", str(BED), "-ac", "1",
                          "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.resize(np.frombuffer(raw, np.float32), int(total * SR)).astype(np.float64)  # loops if too short
    return x * 0.18 / np.sqrt(np.mean(x ** 2))  # keeps the clock ticks below in proportion


def drone(total, silences, tick_from, tick_to):
    t = np.arange(int(total * SR)) / SR
    if BED.exists():
        x = bed(total)
    else:
        x = synth(t, total)
    # sparse low ticks (a clock in another room) during the climb to 450 V
    for s in np.arange(tick_from, tick_to, 1.0):
        i = int(s * SR)
        n = int(0.05 * SR)
        x[i:i + n] += 0.5 * np.exp(-np.arange(n) / (0.008 * SR)) * lp(rng.standard_normal(n), 2500)
    env = np.ones(len(t))
    for a, b in silences:  # hard cuts to silence, 60 ms ramps
        r = int(0.06 * SR)
        ia, ib = int(a * SR), int(b * SR)
        env[ia:ib] = 0
        env[max(0, ia - r):ia] = np.linspace(1, 0, min(r, ia))
        env[ib:ib + r] = np.linspace(0, 1, len(env[ib:ib + r]))
    x = x * env
    x = np.stack([x, np.roll(x, int(0.012 * SR))], 1)
    return 0.5 * x / np.abs(x).max()


def synth(t, total):
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * t / 11.0 - np.pi / 2)
    d = 0.5 * tone(73.42, t) + 0.25 * tone(146.83, t, 0.2) + 0.12 * tone(110.0, t, 0.1)
    # the brand's tritone (G#) creeps in over the second half
    d += 0.14 * np.clip((t - total * 0.45) / (total * 0.3), 0, 1) * tone(103.83, t, 0.15)
    air = lp(rng.standard_normal(len(t)), 380) * 0.35
    return lp(d * swell + air, 900)


def buzz(dur=1.3):
    t = np.arange(int(dur * SR)) / SR
    saw = sum(np.sin(2 * np.pi * 120 * k * t) / k for k in range(1, 30))  # 60 Hz mains -> 120 Hz buzz
    x = sosfilt(butter(2, [150, 3200], "band", fs=SR, output="sos"), saw)
    x *= np.minimum(1, t / 0.02) * np.exp(-np.maximum(0, t - 0.8) / 0.15)
    return 0.6 * x / np.abs(x).max()


def main():
    tl = json.loads((BASE / "out" / "timeline.json").read_text())
    L = {s["id"]: s for s in tl["lines"]}
    S = {s["id"]: s for s in tl["scenes"]}
    total = tl["total_without_outro"] + 1
    silences = [(L["L03"]["start"] - 0.15, L["L03"]["end"] + 0.35),          # "Ils se trompaient."
                (S["S11"]["t0"] + 4.0 + 1.2, L["L12"]["start"] - 0.1)]        # after the last pounds
    music = drone(total, silences, S["S12"]["t0"], S["S14"]["t0"] + 2.0)
    (BASE / "assets" / "music").mkdir(parents=True, exist_ok=True)
    wav = BASE / "assets" / "music" / "score.wav"
    sf.write(wav, music, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "192k",
                    str(wav.with_suffix(".mp3"))], check=True)
    wav.unlink()
    sf.write(BASE / "assets" / "sfx" / "buzz.wav", buzz(), SR)
    print("music", round(total, 1), "s; silences", [(round(a, 2), round(b, 2)) for a, b in silences])


if __name__ == "__main__":
    main()
