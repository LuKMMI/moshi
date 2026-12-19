#!/usr/bin/env python3
"""S11: a bare painted-brick wall (Poly Haven "Painted Brick", CC0) lit from one side, shaking on each pound.
    python3 make_wall.py   (from this folder; downloads the texture once into assets/free/)"""
import subprocess
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

W, H, FPS, DUR, PAD = 1080, 1920, 30, 9.5, 40
# clip time of each pound: scene sfx "at" + hit onset in the wav + the 0.225 s pre-roll of S11 (S10 fades out)
HITS = [1.6 + t + 0.225 for t in (0.37, 0.88, 1.47)] + [4.0 + t + 0.225 for t in (0.37, 1.07)]
SRC = Path("assets/free/polyhaven_painted_brick_diff_2k.jpg")
URL = "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/painted_brick/painted_brick_diff_2k.jpg"

if not SRC.exists():
    SRC.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(URL, SRC)
img = Image.open(SRC).convert("L")
w2, h2 = W + 2 * PAD, H + 2 * PAD
img = img.crop((0, 0, int(img.height * w2 / h2), img.height)).resize((w2, h2), Image.LANCZOS)
a = np.asarray(img, np.float32) / 255
a = (a - a.mean()) * 1.6 + 0.5  # more relief in the mortar lines
yy, xx = np.mgrid[0:h2, 0:w2].astype(np.float32)
lamp = np.exp(-(((xx - 0.2 * w2) / (0.75 * w2)) ** 2 + ((yy - 0.18 * h2) / (0.55 * h2)) ** 2))  # one caged lamp, top left
a = np.clip(a * (0.08 + 0.62 * lamp), 0, 1)
base = (np.stack([a * 232, a * 226, a * 214], -1)).astype(np.uint8)  # warm bone tint (#E8E2D6)

ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
                       "assets/free/S11_wall.mp4"], stdin=subprocess.PIPE)
rng = np.random.default_rng(3)
for i in range(int(DUR * FPS)):
    t = i / FPS
    dx = dy = 0.0
    for h in HITS:
        if 0 <= t - h < 0.4:
            k = np.exp(-(t - h) * 12) * 14
            dx += k * np.sin((t - h) * 70)
            dy += k * 0.6 * np.cos((t - h) * 55)
    x, y = PAD + int(dx + rng.normal(0, 0.3)), PAD + int(dy)
    ff.stdin.write(base[y:y + H, x:x + W].tobytes())
ff.stdin.close()
assert ff.wait() == 0
