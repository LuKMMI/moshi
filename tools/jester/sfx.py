#!/usr/bin/env python3
"""THE JESTER ARCHIVE — procedural sound identity.

Every sound here is synthesised from scratch (numpy/scipy), so the channel owns
100 % of the rights. Run:  python3 tools/jester/sfx.py brand/sound
It writes the Jester signature (synced to the master outro) and a small SFX kit.
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
RNG = np.random.default_rng(1713)  # fixed seed: the signature never changes

# Timeline of the master outro (seconds) — build_outro.py uses the same values.
OUTRO = {"total": 4.3, "reveal": 2.0, "title": 2.85, "cut": 4.0}


# ---------------------------------------------------------------- helpers
def t_axis(dur):
    return np.arange(int(dur * SR)) / SR


def bp(x, lo, hi, order=4):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=4):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=4):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def place(buf, sig, at):
    """Mix a mono or stereo signal into a stereo buffer at time `at`."""
    if sig.ndim == 1:
        sig = np.stack([sig, sig], 1)
    i = int(at * SR)
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n]


def pink(n):
    w = RNG.standard_normal(n)
    f = np.fft.rfftfreq(n, 1 / SR)
    f[0] = 1
    return np.fft.irfft(np.fft.rfft(w) / np.sqrt(f), n)


def norm(x, peak=1.0):
    m = np.max(np.abs(x)) or 1
    return x * (peak / m)


def reverb_ir(dur=2.8, damp=5000.0):
    """Stereo, decorrelated, darkening exponential tail (a stone hall)."""
    t = t_axis(dur)
    ir = []
    for _ in range(2):
        n = RNG.standard_normal(len(t)) * np.exp(-t / (dur / 6.5))
        # progressive darkening: blend a low-passed copy in over time
        dark = lp(n, 1800)
        mix = np.clip(t / (dur * 0.5), 0, 1)
        ir.append(lp((1 - mix) * n + mix * dark, damp))
    ir = np.stack(ir, 1)
    ir[:int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]  # pre-delay softness
    return ir / np.sqrt(np.sum(ir ** 2))


IR = None


def verb(x, wet=0.35, ir=None):
    global IR
    if ir is None:
        IR = reverb_ir() if IR is None else IR
        ir = IR
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    out = np.zeros((len(x) + len(ir) - 1, 2))
    for c in range(2):
        out[:, c] = fftconvolve(x[:, c], ir[:, c])
    out = out[:len(x)]
    return (1 - wet) * x + wet * norm(out, np.max(np.abs(x)) or 1)


# ---------------------------------------------------------------- sound atoms
def metal_strike(f0, dur=3.2, bright=1.0, detune=0.6):
    """Inharmonic struck-metal tone (bell-like partial ratios), stereo."""
    ratios = [0.5, 1.0, 1.183, 1.506, 2.0, 2.514, 2.662, 3.011, 4.166, 5.433, 6.79]
    amps = [0.55, 1.0, 0.55, 0.42, 0.5, 0.28, 0.22, 0.2, 0.12 * bright, 0.08 * bright, 0.05 * bright]
    decays = [2.6, 2.2, 1.6, 1.3, 1.1, 0.9, 0.8, 0.7, 0.45, 0.35, 0.25]
    t = t_axis(dur)
    out = np.zeros((len(t), 2))
    for r, a, d in zip(ratios, amps, decays):
        for c, s in enumerate((-1, 1)):
            f = f0 * r * (1 + s * detune * 1e-3)
            ph = RNG.uniform(0, 2 * np.pi)
            out[:, c] += a * np.sin(2 * np.pi * f * t + ph) * np.exp(-t / d)
    atk = int(0.002 * SR)
    out[:atk] *= np.linspace(0, 1, atk)[:, None]
    # strike transient
    click = hp(RNG.standard_normal(int(0.02 * SR)), 2500) * np.exp(-t_axis(0.02) / 0.003)
    out[:len(click)] += 0.25 * click[:, None]
    return out


def sub_boom(dur=2.0, f_start=72, f_end=36):
    t = t_axis(dur)
    f = f_end + (f_start - f_end) * np.exp(-t / 0.12)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t / 0.75)
    x[:int(0.004 * SR)] *= np.linspace(0, 1, int(0.004 * SR))
    thump = lp(RNG.standard_normal(len(t)), 180) * np.exp(-t / 0.05)
    return x + 0.6 * norm(thump, 0.8)


def whoosh(dur=1.4, f_lo=250, f_hi=3200, shape="swell"):
    t = t_axis(dur)
    n = pink(len(t))
    # sweep a band-pass by processing short overlapping blocks
    out = np.zeros(len(t))
    blk = 2048
    hop = blk // 2
    win = np.hanning(blk)
    for i in range(0, len(t) - blk, hop):
        p = i / len(t)
        fc = f_lo * (f_hi / f_lo) ** p
        seg = bp(n[i:i + blk], max(60, fc * 0.6), min(SR / 2 - 100, fc * 1.6), order=2)
        out[i:i + blk] += seg * win
    if shape == "swell":
        env = (t / dur) ** 2.2
        env[-int(0.06 * SR):] *= np.linspace(1, 0, int(0.06 * SR))
    else:  # pass-by
        env = np.sin(np.pi * t / dur) ** 2
    x = norm(out * env)
    pan = np.linspace(-0.6, 0.6, len(t))
    return np.stack([x * np.sqrt(0.5 - pan / 2), x * np.sqrt(0.5 + pan / 2)], 1)


def shimmer(dur=1.4, base=2200):
    t = t_axis(dur)
    out = np.zeros((len(t), 2))
    for k, r in enumerate([1, 1.414, 1.732, 2.236, 2.645]):
        for c in range(2):
            f = base * r * (1 + 0.04 * t / dur) * (1 + (c - 0.5) * 0.002)
            trem = 0.6 + 0.4 * np.sin(2 * np.pi * (3 + k) * t + k)
            out[:, c] += np.sin(2 * np.pi * f * t + RNG.uniform(0, 6)) * trem / (k + 1)
    env = (t / dur) ** 1.6
    return norm(out * env[:, None])


def card_flick():
    t = t_axis(0.35)
    snap = hp(RNG.standard_normal(len(t)), 1800) * np.exp(-t / 0.006)
    body = bp(RNG.standard_normal(len(t)), 500, 1600) * np.exp(-t / 0.035)
    flap = bp(RNG.standard_normal(len(t)), 900, 4000) * np.exp(-((t - 0.07) / 0.02) ** 2)
    return norm(snap + 0.6 * body + 0.35 * flap)


def paper_rustle(dur=0.9):
    t = t_axis(dur)
    grains = np.zeros(len(t))
    for _ in range(70):
        c = RNG.uniform(0.02, dur - 0.05)
        w = RNG.uniform(0.004, 0.02)
        grains += RNG.uniform(0.2, 1) * np.exp(-((t - c) / w) ** 2)
    n = bp(RNG.standard_normal(len(t)), 1200, 7000) * grains
    return norm(n * np.sin(np.pi * t / dur))


def riser(dur=3.0):
    t = t_axis(dur)
    out = whoosh(dur, 120, 5000, "swell") * 0.7
    tone = np.zeros(len(t))
    for r in (1, 1.5, 2.01):
        f = 55 * r * (1 + 1.5 * (t / dur) ** 2)
        tone += np.sin(2 * np.pi * np.cumsum(f) / SR)
    tone *= (t / dur) ** 2
    out += 0.4 * norm(tone)[:, None]
    return norm(out)


def reverse_swell(f0=146.83, dur=1.0):
    s = metal_strike(f0, dur=dur + 0.4)[::-1][-int(dur * SR):]
    t = t_axis(dur)
    return norm(s * ((t / dur) ** 2.5)[:, None])


# ---------------------------------------------------------------- compositions
F1, F2 = 146.83, 207.65  # D3 + G#3: the Jester's tritone


def jester_signature():
    """Synced to the master outro: card flick → pivot shimmer → reveal hit → silent stare → cut."""
    T = OUTRO
    buf = np.zeros((int(T["total"] * SR), 2))
    place(buf, card_flick() * 0.35, 0.06)
    place(buf, whoosh(T["reveal"] - 0.05, 200, 2600) * 0.22, 0.0)
    place(buf, shimmer(T["reveal"] - 0.25) * 0.05, 0.2)
    place(buf, reverse_swell(F1, 0.9) * 0.4, T["reveal"] - 0.9)
    # the reveal: sub boom + tritone metal chord + gold sparkle
    place(buf, sub_boom() * 0.9, T["reveal"])
    chord = metal_strike(F1, 3.0) + 0.6 * metal_strike(F2, 3.0, bright=0.7)
    place(buf, norm(chord) * 0.6, T["reveal"])
    sparkle = metal_strike(F1 * 8, 1.6, bright=1.5) * 0.12
    place(buf, sparkle, T["reveal"] + 0.01)
    # the stare: a faint low breath under the title
    tb = T["cut"] - T["title"]
    breath = lp(pink(int(tb * SR)), 400) * np.sin(np.pi * t_axis(tb) / tb) ** 2
    place(buf, norm(breath) * 0.08, T["title"])
    out = verb(buf, wet=0.32)
    # hard cut to black: everything stops with the picture (short 140 ms tail)
    ci = int(T["cut"] * SR)
    tail = int(0.14 * SR)
    out[ci:ci + tail] *= np.linspace(1, 0, tail)[:, None] ** 2
    out[ci + tail:] = 0
    return norm(out, 0.89)


def kit():
    return {
        "sfx_card_flick": norm(np.stack([card_flick()] * 2, 1), 0.7),
        "sfx_paper": norm(verb(paper_rustle(), 0.2), 0.6),
        "sfx_whoosh": norm(verb(whoosh(1.2, 300, 3000, "pass"), 0.3), 0.7),
        "sfx_impact": norm(verb(sub_boom(2.5)[:, None] * np.ones((1, 2)), 0.25), 0.89),
        "sfx_metal_hit": norm(verb(metal_strike(F1, 3.5), 0.35), 0.8),
        "sfx_riser": norm(verb(riser(3.0), 0.3), 0.8),
        "sfx_reverse_swell": norm(verb(reverse_swell(F1, 1.0), 0.3), 0.75),
    }


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "brand/sound")
    out.mkdir(parents=True, exist_ok=True)
    sf.write(out / "jester_signature.wav", jester_signature(), SR, subtype="PCM_24")
    for name, x in kit().items():
        sf.write(out / f"{name}.wav", x.astype(np.float32), SR, subtype="PCM_24")
    print("written to", out)
