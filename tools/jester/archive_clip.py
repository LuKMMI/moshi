#!/usr/bin/env python3
"""Cut a passage of an archive film (local file or URL) into a vertical clip for build_video.py.

    python3 tools/jester/archive_clip.py SRC START DURATION DST [--color]

The whole frame is kept (never cropped: an archive is shown as it is), scaled to 1080 px wide over a dark
blurred copy of itself, square pixels, 30 fps, no sound. Black and white unless --color.
SRC may be an https URL (Internet Archive): ffmpeg seeks with range requests, so a 600 MB film is not downloaded.
"""
import sys

from common import FPS, H, W, run, x264_args


def main(src, start, dur, dst, *flags):
    mono = "" if "--color" in flags else ",hue=s=0"
    fc = (f"[0:v]scale=iw*sar:ih,setsar=1,fps={FPS}{mono},split[a][b];"
          f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.32[bg];"
          f"[b]scale={W}:-2:flags=lanczos[fg];[bg][fg]overlay=0:(H-h)/2-30,setsar=1[v]")
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(start), "-i", src, "-t", str(dur),
         "-filter_complex", fc, "-map", "[v]", "-an", *x264_args(crf=16, preset="medium"), dst])


if __name__ == "__main__":
    main(*sys.argv[1:])
