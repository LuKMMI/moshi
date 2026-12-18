#!/usr/bin/env python3
"""Procedural floating-dust overlay (seamless loop), screen-blended over every episode.

python3 tools/jester/fx.py  ->  brand/fx/dust_loop.mp4
"""
import subprocess

import cv2
import numpy as np

from common import BRAND, FPS, H, W, x264_args

T = 8.0  # loop length (s)
N = int(T * FPS)
rng = np.random.default_rng(7)


def layer(count, size, blur, bright, speed_wraps):
    return dict(
        x0=rng.uniform(0, W, count), y0=rng.uniform(0, H, count),
        amp=rng.uniform(10, 60, count), m=rng.integers(1, 3, count),
        ph=rng.uniform(0, 2 * np.pi, count), tw=rng.integers(1, 4, count),
        tph=rng.uniform(0, 2 * np.pi, count), b=rng.uniform(0.35, 1, count) * bright,
        wraps=rng.integers(speed_wraps[0], speed_wraps[1] + 1, count) * 0 + speed_wraps[0],
        size=size, blur=blur,
    )


LAYERS = [
    layer(140, 1, 0, 0.55, (0, 0)),   # fine dust, almost static drift
    layer(45, 2, 3, 0.45, (0, 0)),    # medium motes
    layer(10, 6, 21, 0.25, (0, 0)),   # large out-of-focus bokeh
]


def frame(i):
    t = i / N  # 0..1, periodic
    out = np.zeros((H, W), np.float32)
    for L in LAYERS:
        canvas = np.zeros((H, W), np.float32)
        # slow upward drift: one full screen height per loop for medium, fraction for others
        y = (L["y0"] - t * H * 0.25 * (1 + L["size"] / 6)) % H
        x = L["x0"] + L["amp"] * np.sin(2 * np.pi * L["m"] * t + L["ph"])
        b = L["b"] * (0.55 + 0.45 * np.sin(2 * np.pi * L["tw"] * t + L["tph"]))
        for xi, yi, bi in zip(x, y, b):
            cv2.circle(canvas, (int(xi), int(yi)), L["size"], float(bi), -1, cv2.LINE_AA)
        if L["blur"]:
            k = L["blur"] | 1
            canvas = cv2.GaussianBlur(canvas, (k, k), 0)
        out += canvas
    # the upward drift above is not periodic for y; make the loop seamless by cross-fading ends
    return out


def main():
    dst = BRAND / "fx"
    dst.mkdir(parents=True, exist_ok=True)
    frames = [frame(i) for i in range(N + int(FPS))]
    # seamless: blend the extra second at the end into the beginning
    X = int(FPS)
    for k in range(X):
        a = k / X
        frames[k] = frames[k] * a + frames[N + k] * (1 - a)
    frames = frames[:N]
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *x264_args(crf=14, preset="medium"),
                          str(dst / "dust_loop.mp4")], stdin=subprocess.PIPE)
    for f in frames:
        g = np.clip(f * 255, 0, 255).astype(np.uint8)
        p.stdin.write(g.tobytes())
    p.stdin.close()
    p.wait()
    print("written", dst / "dust_loop.mp4")


if __name__ == "__main__":
    main()
