#!/usr/bin/env python3
"""Free placeholder narration for an animatic (no credits): Piper TTS, French male voice.

    python3 tools/jester/temp_voice.py productions/<slug>

Writes one wav per line to the path each line's "audio" names in production.json
(use assets/vo_temp/Lxx.wav so it never mixes with the real Gideon takes).
Needs `pip install piper-tts`; the voice (~60 MB) is downloaded once to ~/.cache/piper.
"""
import json
import subprocess
import sys
import urllib.request
from pathlib import Path

VOICE = "fr_FR-tom-medium"  # clearest French male voice of the Piper set (WhisperX check, 19/12/2026)
URL = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/tom/medium/{VOICE}"
CACHE = Path.home() / ".cache" / "piper"


def main(prod_dir, length_scale="1.0"):
    base = Path(prod_dir)
    CACHE.mkdir(parents=True, exist_ok=True)
    model = CACHE / f"{VOICE}.onnx"
    for ext in (".onnx", ".onnx.json"):
        if not (CACHE / f"{VOICE}{ext}").exists():
            urllib.request.urlretrieve(URL + ext, CACHE / f"{VOICE}{ext}")
    for ln in json.loads((base / "production.json").read_text(encoding="utf-8"))["lines"]:
        dst = base / ln["audio"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-m", "piper", "-m", str(model), "-f", str(dst),
                        "--length-scale", length_scale, "--sentence-silence", "0.25"],
                       input=ln["text"].replace("…", "...").encode(), check=True, capture_output=True)
        print(ln["id"], dst)


if __name__ == "__main__":
    main(*sys.argv[1:])
