#!/usr/bin/env python3
"""Assemble the reusable master outro: brand/outro/outro_master.mp4

Sequence (identical for every episode):
 darkness -> Joker card fades in and pivots edge-on -> metallic flash ->
 light reveals the chrome Jester -> it stares -> THE JESTER ARCHIVE -> hard cut to black.
Sources: brand/outro/src/shotA_card.mp4, shotB_reveal.mp4 (Kling 4.5, 24 fps),
         brand/sound/jester_signature.wav (synced to OUTRO timings in sfx.py).
"""
from common import BRAND, FONTS, FPS, GRADE, GRAIN, H, W, ass_color, run, x264_args
from sfx import OUTRO

SRC = BRAND / "outro" / "src"
OUT = BRAND / "outro"

A_SPEED = 2.3      # 5.0 s card pivot -> 2.17 s (edge-on right at the reveal)
B_IN, B_SPEED = 1.0, 1.9   # reveal shot: from 1.0 s, sped up
XF = 0.24          # crossfade length at the reveal


def title_ass(path):
    T = OUTRO
    t0 = T["title"]
    t1 = T["cut"]
    ivory, gold = ass_color("E8E2D6"), ass_color("A88A55")

    def ts(s):
        return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"

    y = 1440
    rule = "m 0 0 l 160 0 l 160 2 l 0 2"
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Title,Cinzel,60,{ivory},{ivory},&H80000000,&H00000000,0,0,0,0,100,100,9,0,1,0,0,5,0,0,0,1",
        f"Style: Rule,Cinzel,10,{gold},{gold},&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        # name: fades in while its tracking slowly opens (12 -> 15), soft glow
        f"Dialogue: 1,{ts(t0)},{ts(t1)},Title,,0,0,0,,{{\\pos({W // 2},{y})\\fad(420,0)\\blur1.2"
        f"\\fsp11\\t(0,1150,\\fsp14)}}THE JESTER ARCHIVE",
        # thin aged-gold rules above and below, drawn
        f"Dialogue: 0,{ts(t0 + 0.12)},{ts(t1)},Rule,,0,0,0,,{{\\pos({W // 2 - 80},{y - 54})\\fad(500,0)\\p1}}{rule}{{\\p0}}",
        f"Dialogue: 0,{ts(t0 + 0.12)},{ts(t1)},Rule,,0,0,0,,{{\\pos({W // 2 - 80},{y + 50})\\fad(500,0)\\p1}}{rule}{{\\p0}}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    T = OUTRO
    ass = OUT / "outro_title.ass"
    title_ass(ass)
    a_len = 5.0 / A_SPEED
    off = T["reveal"] - XF / 2
    cover = f"scale={W}:-2:flags=lanczos,crop={W}:{H}"
    flash = f"eq=eval=frame:brightness='0.20*exp(-pow((t-{T['reveal']})/0.07,2))'"
    fc = (
        f"[0:v]trim=0:5.0,setpts=(PTS-STARTPTS)/{A_SPEED},fps={FPS},{cover},"
        f"fade=t=in:st=0:d=0.35,setsar=1[a];"
        f"[1:v]trim={B_IN}:5.04,setpts=(PTS-STARTPTS)/{B_SPEED},fps={FPS},{cover},setsar=1[b];"
        f"[a][b]xfade=transition=fade:duration={XF}:offset={off:.3f},trim=0:{T['cut']},"
        f"{flash},{GRADE},vignette=angle=PI/5,{GRAIN},"
        f"subtitles={ass}:fontsdir={FONTS},"
        f"tpad=stop_mode=add:stop_duration={T['total'] - T['cut']:.2f}:color=black,format=yuv420p[v]"
    )
    assert a_len >= T["reveal"] + XF / 2
    run(["ffmpeg", "-y", "-loglevel", "error",
         "-i", str(SRC / "shotA_card.mp4"), "-i", str(SRC / "shotB_reveal.mp4"),
         "-i", str(BRAND / "sound" / "jester_signature.wav"),
         "-filter_complex", fc, "-map", "[v]", "-map", "2:a",
         *x264_args(crf=15), "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
         "-t", f"{T['total']}", "-movflags", "+faststart", str(OUT / "outro_master.mp4")])
    print("written", OUT / "outro_master.mp4")


if __name__ == "__main__":
    main()
