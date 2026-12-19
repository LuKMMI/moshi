#!/usr/bin/env python3
"""Free stand-in pictures for an animatic, so the timing can be judged before any credit is spent.

    python3 tools/jester/animatic_cards.py productions/<slug>

For every scene of production.json whose "src" picture does not exist yet:
  - "archive": "assets/archive/x.jpg" given and present -> the real document, whole, on a 9:16 card
    (sharp image over a dark blurred copy of itself);
  - otherwise -> a "PLAN À GÉNÉRER" card showing the scene's "brief" (what the AI shot will be).
An archive card is redone on every run; any other picture already at "src" (a Higgsfield image, or a
placeholder: delete it to redo it) is never overwritten.
"""
import sys
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from common import FONTS, H, W, load_json

INK, IVORY, SILVER, GOLD = (5, 5, 5), (232, 226, 214), (191, 194, 197), (168, 138, 85)


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def archive_card(src):
    img = Image.open(src).convert("RGB")
    k = max(W / img.width, H / img.height)
    bg = img.resize((round(img.width * k), round(img.height * k))).filter(ImageFilter.GaussianBlur(40))
    bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width + W) // 2, (bg.height + H) // 2))
    card = Image.blend(bg, Image.new("RGB", (W, H), INK), 0.72)
    k = min(960 / img.width, 1180 / img.height)
    fg = img.resize((round(img.width * k), round(img.height * k)), Image.LANCZOS)
    card.paste(fg, ((W - fg.width) // 2, 340 + (1180 - fg.height) // 2))
    return card


def placeholder(sc):
    card = Image.new("RGB", (W, H), INK)
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse((-200, 300, W + 200, 1500), fill=34)
    card.paste(Image.new("RGB", (W, H), (40, 38, 34)), mask=glow.filter(ImageFilter.GaussianBlur(160)))
    d = ImageDraw.Draw(card)  # text sits low (y > 1400): clear of cards (~735-960) and subtitles (~1180-1330)
    d.rectangle((60, 60, W - 61, H - 61), outline=(60, 52, 38), width=2)
    d.text((W // 2, 1430), sc["id"], font=font("Cinzel-Bold.ttf", 64), fill=GOLD, anchor="mm")
    d.text((W // 2, 1500), "PLAN À GÉNÉRER", font=font("Inter-SemiBold.otf", 34), fill=SILVER, anchor="mm")
    body = textwrap.fill(sc.get("brief", ""), 34)
    d.multiline_text((W // 2, 1560), body, font=font("CormorantGaramond-MediumItalic.ttf", 46), fill=IVORY,
                     anchor="ma", align="center", spacing=14)
    return card


def main(prod_dir):
    base = Path(prod_dir)
    for sc in load_json(base / "production.json")["scenes"]:
        dst = base / sc["src"]
        arch = base / sc["archive"] if sc.get("archive") else None
        if arch and arch.exists():
            card, kind = archive_card(arch), "archive"  # derived from the document: safe to redo
        elif dst.exists() or dst.suffix.lower() not in (".png", ".jpg"):
            continue
        else:
            card, kind = placeholder(sc), "placeholder"
        dst.parent.mkdir(parents=True, exist_ok=True)
        card.save(dst)
        print(sc["id"], kind, dst)


if __name__ == "__main__":
    main(sys.argv[1])
