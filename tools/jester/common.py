"""Shared constants and helpers for THE JESTER ARCHIVE pipeline."""
import json
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "brand"
FONTS = BRAND / "fonts"
W, H, FPS = 1080, 1920, 30
SR = 48000

# Brand palette (hex RGB)
PALETTE = {
    "black": "050505",
    "charcoal": "111111",
    "ivory": "E8E2D6",
    "silver": "BFC2C5",
    "gold": "A88A55",
}

# Look applied to every episode and to the outro: deep blacks, ivory highlights,
# slightly muted colour. Curves map 0 -> #050505 and 1 -> ivory.
GRADE = (
    "eq=contrast=1.05:saturation=0.85:gamma=0.98,"
    "curves=r='0/0.02 0.5/0.50 1/0.93':g='0/0.02 0.5/0.49 1/0.90':b='0/0.02 0.5/0.47 1/0.85'"
)
VIGNETTE = "vignette=angle=PI/4.2"
GRAIN = "noise=c0s=7:c0f=t+u"


def ass_color(hex_rgb, alpha=0):
    """'E8E2D6' -> ASS '&HAABBGGRR'."""
    r, g, b = hex_rgb[0:2], hex_rgb[2:4], hex_rgb[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def run(cmd, quiet=True):
    if isinstance(cmd, str):
        cmd = shlex.split(cmd)
    if not quiet:
        print("+", " ".join(cmd[:12]), "..." if len(cmd) > 12 else "")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(r.stderr[-4000:])
        raise SystemExit(f"command failed: {cmd[0]}")
    return r


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)])
    return float(r.stdout.strip())


def load_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def x264_args(crf=17, preset="slow"):
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-profile:v", "high",
            "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-r", str(FPS)]
