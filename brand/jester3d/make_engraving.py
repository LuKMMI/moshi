#!/usr/bin/env python3
"""Tileable engraving height map for the 3D Jester (white = surface, dark = engraved groove).
Baroque scrolls around the four card suits (brand bible: spade, heart, diamond, club).
    python3 brand/jester3d/make_engraving.py   -> brand/jester3d/engraving.png"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S, CELL, LW = 2048, 512, 5
img = Image.new("L", (S, S), 255)
d = ImageDraw.Draw(img)


def spiral(cx, cy, r0, turns, sign, rot):
    pts = []
    for i in range(160):
        t = i / 159 * turns * 2 * math.pi
        r = r0 * math.exp(-0.32 * t)
        a = rot + sign * t
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.line(pts, fill=0, width=LW, joint="curve")


def suit(kind, cx, cy, s):
    if kind in ("heart", "spade"):
        k = 1 if kind == "heart" else -1
        d.ellipse((cx - s, cy - k * 0.55 * s - 0.5 * s, cx, cy - k * 0.55 * s + 0.5 * s), outline=0, width=LW)
        d.ellipse((cx, cy - k * 0.55 * s - 0.5 * s, cx + s, cy - k * 0.55 * s + 0.5 * s), outline=0, width=LW)
        d.line([(cx - s, cy - k * 0.5 * s), (cx, cy + k * s), (cx + s, cy - k * 0.5 * s)], fill=0, width=LW)
        if kind == "spade":
            d.line([(cx, cy + 0.4 * s), (cx, cy + 1.3 * s)], fill=0, width=LW)
    elif kind == "diamond":
        d.polygon([(cx, cy - 1.2 * s), (cx + 0.8 * s, cy), (cx, cy + 1.2 * s), (cx - 0.8 * s, cy)], outline=0, width=LW)
    else:  # club
        for ox, oy in ((0, -0.6), (-0.6, 0.15), (0.6, 0.15)):
            d.ellipse((cx + (ox - 0.45) * s, cy + (oy - 0.45) * s, cx + (ox + 0.45) * s, cy + (oy + 0.45) * s),
                      outline=0, width=LW)
        d.line([(cx, cy), (cx, cy + 1.3 * s)], fill=0, width=LW)


kinds = ["spade", "heart", "diamond", "club"]
ROW, PER, AMP = 256, 512, 34  # rinceau: a wavy stem with a curl at every crest (tileable: S is a multiple of both)
for j in range(S // ROW):
    y0, ph = j * ROW + ROW / 2, (j % 2) * PER / 2
    stem = [(x, y0 + AMP * math.sin(2 * math.pi * (x + ph) / PER)) for x in range(-8, S + 9, 4)]
    d.line(stem, fill=0, width=LW, joint="curve")
    for k in range(S // PER * 2):
        x = k * PER / 2 + PER / 4 - ph
        up = k % 2 == 0  # crest above or below the stem
        for xx in (x % S, x % S - S, x % S + S):  # wrap so the tile repeats cleanly
            cx = xx + 0.12 * PER
            cy = y0 + AMP * math.sin(2 * math.pi * (cx + ph) / PER) + (-58 if up else 58)  # curl starts on the stem
            spiral(cx, cy, 58, 1.15, 1 if up else -1, math.pi / 2 if up else -math.pi / 2)
            if k % 4 == 1:
                suit(kinds[(k // 4 + j) % 4], xx - 0.2 * PER, y0 + (AMP + 55 if up else -AMP - 55), 22)

img = img.filter(ImageFilter.GaussianBlur(1.6))  # rounded groove profile
out = Path(__file__).with_name("engraving.png")
img.save(out)
print(out)
