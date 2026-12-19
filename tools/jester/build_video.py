#!/usr/bin/env python3
"""THE JESTER ARCHIVE — episode assembler.

    python3 tools/jester/build_video.py productions/<slug>

Reads productions/<slug>/production.json and writes productions/<slug>/out/:
  final.mp4 (1080x1920, 30 fps, H.264 + AAC, outro appended), subtitles.srt / .ass,
  voice.wav, mix.wav, contact_sheet.jpg, timeline.json

production.json (paths relative to the production folder; "brand:sfx_impact" = brand/sound/sfx_impact.wav):
{
  "dossier": "DOSSIER N°001", "kicker": "L'expérience de Milgram",
  "lead_in": 0.35, "tail": 1.4,
  "music": {"file": "assets/music.mp3", "gain_db": -19},
  "lines":  [{"id": "L01", "text": "…", "audio": "assets/vo/L01.mp3", "pause": 0.35, "emphasis": ["mot"]}],
  "scenes": [{"id": "S01", "lines": ["L01"], "src": "assets/img/S01.png", "motion": "push_in",
              "focus": [0.5, 0.45], "label": "RECONSTITUTION", "transition": "fade", "xf": 0.5,
              "sfx": [{"file": "brand:sfx_whoosh", "at": 0.0, "gain_db": -8}],
              "card": {"text": "65 %", "sub": "sont allés jusqu'au bout", "at": 0.3, "dur": 2.8}}]
}
motion: push_in | pull_out | pan_up | pan_down | pan_left | pan_right | drift | static
transition (into the next scene): fade | fadeblack | cut
"""
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf

from common import (BRAND, FONTS, FPS, GRADE, GRAIN, H, SR, VIGNETTE, W, ass_color, duration,
                    load_json, run, x264_args)

PRE_ROLL = 0.12        # a scene starts slightly before its first word
DEFAULT_XF = {"fade": 0.45, "fadeblack": 0.7, "cut": 1 / FPS}


# ============================================================== voice
def prep_line(src, dst):
    """mp3 -> 48 kHz mono wav with leading/trailing silence trimmed."""
    trim = ("silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.03,areverse,"
            "silenceremove=start_periods=1:start_threshold=-48dB:start_silence=0.06,areverse")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", trim, "-ac", "1", "-ar", str(SR), str(dst)])
    return dst


def internal_silences(wav):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af",
                        "silencedetect=noise=-36dB:d=0.12", "-f", "null", "-"], capture_output=True, text=True)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    return list(zip(starts, ends))


def build_voice(prod, base, out):
    t = prod.get("lead_in", 0.35)
    timeline, chunks = [], []
    (out / "vo").mkdir(exist_ok=True)
    for ln in prod["lines"]:
        wav = prep_line(base / ln["audio"], out / "vo" / f"{ln['id']}.wav")
        x, _ = sf.read(wav)
        d = len(x) / SR
        timeline.append({"id": ln["id"], "start": t, "end": t + d, "wav": str(wav)})
        chunks.append(x)
        t += d + ln.get("pause", 0.3)
    total = t + prod.get("tail", 1.4)
    voice = np.zeros(int(total * SR) + SR)
    for seg, x in zip(timeline, chunks):
        i = int(seg["start"] * SR)
        voice[i:i + len(x)] += x
    sf.write(out / "voice_raw.wav", voice, SR)
    # loudness-normalise the narration to -16 LUFS (two-pass, linear)
    loudnorm_2pass(out / "voice_raw.wav", out / "voice.wav", -16, -2.0)
    return timeline, total


def loudnorm_2pass(src, dst, I, TP, extra_in=""):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af",
                        f"{extra_in}loudnorm=I={I}:TP={TP}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rfind("{"):])
    af = (f"{extra_in}loudnorm=I={I}:TP={TP}:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
          f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-af", af, "-ar", str(SR), str(dst)])


# ============================================================== subtitles
VOWELS = re.compile(r"[aeiouyàâäéèêëîïôöùûüœæ]+", re.I)
FUNCTION_WORDS = {"de", "la", "le", "les", "un", "une", "et", "à", "en", "du", "des", "que", "qui", "a",
                  "au", "aux", "ce", "se", "sa", "son", "ses", "ne", "pas", "par", "pour", "sur", "dans",
                  "il", "elle", "on", "nous", "vous", "ils", "elles", "est", "plus", "très", "mais", "ou",
                  "leur", "leurs", "cet", "cette", "ces", "mon", "ma", "mes", "y"}


def syllables(word):
    w = word.lower()
    digits = re.sub(r"\D", "", w)
    if digits:
        return max(2, int(len(digits) * 1.8))
    n = len(VOWELS.findall(w))
    if w.endswith("e") and n > 1:
        n -= 0.6  # mute final e
    return max(0.6, n)


def split_phrases(text):
    """Split on punctuation that the narrator usually breathes on."""
    parts = re.split(r"(?<=[,;:.!?…])\s+|\s+(?=—)|(?<=—)\s+", text.strip())
    return [p for p in parts if p.strip()]


def word_times(text, wav, start):
    """Estimate (word, t0, t1) for a line using its internal silences as phrase anchors."""
    x, _ = sf.read(wav)
    d = len(x) / SR
    phrases = split_phrases(text)
    sil = [s for s in internal_silences(wav) if 0.05 < s[0] < d - 0.05]
    if len(sil) == len(phrases) - 1:
        bounds = [0.0] + [v for s in sil for v in s] + [d]
        segs = [(bounds[2 * i], bounds[2 * i + 1]) for i in range(len(phrases))]
    else:  # fall back: split the whole line proportionally to syllables per phrase
        wts = [sum(syllables(w) for w in p.split()) for p in phrases]
        tot = sum(wts)
        segs, acc = [], 0.0
        for wv in wts:
            segs.append((acc / tot * d, (acc + wv) / tot * d))
            acc += wv
    out = []
    for phrase, (a, b) in zip(phrases, segs):
        words = phrase.split()
        wts = [syllables(w) for w in words]
        tot = sum(wts)
        acc = 0.0
        for w, wv in zip(words, wts):
            t0 = a + (b - a) * acc / tot
            acc += wv
            t1 = a + (b - a) * acc / tot
            out.append((w, start + t0, start + t1))
    return out


def chunk_words(words, max_words=4, max_chars=24):
    chunks, cur = [], []
    for i, wt in enumerate(words):
        cur.append(wt)
        text = " ".join(w for w, _, _ in cur)
        bare = re.sub(r"[^\wÀ-ÿ'’]", "", wt[0].lower())
        nxt = words[i + 1][0] if i + 1 < len(words) else None
        hard_break = bool(re.search(r"[.!?…:;]$", wt[0]))
        soft_break = wt[0].endswith(",")
        too_long = nxt and (len(text) + 1 + len(nxt) > max_chars or len(cur) >= max_words)
        if nxt is None or hard_break or soft_break or (too_long and bare not in FUNCTION_WORDS):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def ass_time(s):
    s = max(0, s)
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"


def build_subtitles(prod, timeline, scenes, total, out):
    ivory, gold, silver = ass_color("E8E2D6"), ass_color("A88A55"), ass_color("BFC2C5")
    halo = ass_color("050505", 0x38)
    by_id = {ln["id"]: ln for ln in prod["lines"]}
    events, srt = [], []
    for seg in timeline:
        ln = by_id[seg["id"]]
        emph = {e.lower() for e in ln.get("emphasis", [])}
        words = word_times(ln["text"], seg["wav"], seg["start"])
        chunks = chunk_words(words)
        for k, ch in enumerate(chunks):
            t0 = ch[0][1] - 0.06
            if k + 1 < len(chunks):
                nxt = chunks[k + 1][0][1] - 0.06
                t1 = nxt if nxt - ch[-1][2] < 0.6 else ch[-1][2] + 0.2
            else:
                t1 = seg["end"] + 0.18
            parts = []
            for w, _, _ in ch:
                key = re.sub(r"[^\wÀ-ÿ'’%-]", "", w.lower())
                parts.append(f"{{\\c{gold}}}{w}{{\\c{ivory}}}" if key in emph else w)
            text = " ".join(parts)
            events.append(f"Dialogue: 2,{ass_time(t0)},{ass_time(t1)},Sub,,0,0,0,,{{\\blur7\\fad(70,50)}}{text}")
            srt.append((t0, t1, " ".join(w for w, _, _ in ch)))

    # opening dossier header
    if prod.get("dossier"):
        rule = "m 0 0 l 90 0 l 90 2 l 0 2"
        events += [
            f"Dialogue: 1,{ass_time(0.25)},{ass_time(3.1)},Dossier,,0,0,0,,{{\\pos({W // 2},300)\\fad(400,450)}}{prod['dossier']}",
            f"Dialogue: 1,{ass_time(0.35)},{ass_time(3.1)},Rule,,0,0,0,,{{\\pos({W // 2 - 45},338)\\fad(400,450)\\p1}}{rule}{{\\p0}}",
        ]
        if prod.get("kicker"):
            events.append(f"Dialogue: 1,{ass_time(0.45)},{ass_time(3.1)},Kicker,,0,0,0,,"
                          f"{{\\pos({W // 2},400)\\fad(450,450)}}{prod['kicker']}")
    # scene labels (reconstitution / archive) + typographic cards
    for sc in scenes:
        if sc.get("label"):
            a = max(sc["t0"] + 0.15, 3.3 if prod.get("dossier") else 0)
            b = sc["t1"] - 0.1
            if b - a > 0.6:
                events.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Label,,0,0,0,,"
                              f"{{\\pos(84,236)\\fad(300,250)}}{{\\c{gold}}}▍{{\\c{silver}}} {sc['label']}")
        if sc.get("card"):
            c = sc["card"]
            a = sc["t0"] + c.get("at", 0.3)
            b = a + c.get("dur", 2.6)
            events.append(f"Dialogue: 3,{ass_time(a)},{ass_time(b)},Card,,0,0,0,,"
                          f"{{\\pos({W // 2},{c.get('y', 820)})\\fad(350,350)\\blur0.8\\fscx92\\fscy92\\t(0,{int((b - a) * 1000)},\\fscx100\\fscy100)}}{c['text']}")
            if c.get("sub"):
                events.append(f"Dialogue: 3,{ass_time(a + 0.25)},{ass_time(b)},CardSub,,0,0,0,,"
                              f"{{\\pos({W // 2},{c.get('y', 820) + 120})\\fad(350,350)}}{c['sub']}")

    head = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 0",
        "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
        "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        # subtitles: lower-middle, inside TikTok/Reels/Shorts safe zone
        f"Style: Sub,Inter SemiBold,72,{ivory},{ivory},{halo},&H00000000,0,0,0,0,100,100,0.5,0,1,8,0,2,130,130,590,1",
        f"Style: Dossier,Cinzel,40,{gold},{gold},&H00000000,&H00000000,1,0,0,0,100,100,10,0,1,0,0,5,0,0,0,1",
        f"Style: Kicker,Cormorant Garamond Medium,66,{ivory},{ivory},{halo},&H00000000,0,1,0,0,100,100,1,0,1,3,0,5,0,0,0,1",
        f"Style: Rule,Cinzel,10,{gold},{gold},&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
        f"Style: Label,Inter SemiBold,31,{silver},{silver},{halo},&H00000000,0,0,0,0,100,100,5,0,1,3,0,7,0,0,0,1",
        f"Style: Card,Cormorant Garamond,170,{ivory},{ivory},{halo},&H00000000,1,0,0,0,100,100,2,0,1,6,0,5,0,0,0,1",
        f"Style: CardSub,Inter SemiBold,44,{silver},{silver},{halo},&H00000000,0,0,0,0,100,100,6,0,1,4,0,5,0,0,0,1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    (out / "subtitles.ass").write_text("\n".join(head + events) + "\n", encoding="utf-8")
    with open(out / "subtitles.srt", "w", encoding="utf-8") as f:
        for i, (a, b, t) in enumerate(srt, 1):
            f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{t}\n\n")


# ============================================================== pictures
def ease(p):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(p, 0), 1))


MOTIONS = {  # (zoom0, zoom1, centre0, centre1) — centres are relative image coords
    "push_in": (1.0, 1.14, None, None),
    "pull_out": (1.14, 1.0, None, None),
    "pan_up": (1.16, 1.16, (0.5, 0.60), (0.5, 0.40)),
    "pan_down": (1.16, 1.16, (0.5, 0.40), (0.5, 0.60)),
    "pan_left": (1.2, 1.2, (0.58, 0.5), (0.42, 0.5)),
    "pan_right": (1.2, 1.2, (0.42, 0.5), (0.58, 0.5)),
    "drift": (1.05, 1.13, (0.47, 0.52), (0.53, 0.48)),
    "static": (1.03, 1.05, None, None),
}


def render_image(src, dst, dur, motion="push_in", focus=(0.5, 0.5)):
    img = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if img is None:
        raise SystemExit(f"cannot read {src}")
    z0, z1, c0, c1 = MOTIONS[motion]
    zmax = max(z0, z1)
    h, w = img.shape[:2]
    cover = max(W / w, H / h)
    pre = cover * zmax  # pre-scale once (area filter) so per-frame warps are ~1:1
    img = cv2.resize(img, (int(w * pre + 0.5), int(h * pre + 0.5)), interpolation=cv2.INTER_AREA)
    h, w = img.shape[:2]
    c0 = c0 or focus
    c1 = c1 or focus
    n = clip_frames(dur)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", *x264_args(crf=12, preset="veryfast"),
                          str(dst)], stdin=subprocess.PIPE)
    for i in range(n):
        e = ease(i / max(1, n - 1))
        s = (z0 + (z1 - z0) * e) / zmax
        cx = (c0[0] + (c1[0] - c0[0]) * e) * w
        cy = (c0[1] + (c1[1] - c0[1]) * e) * h
        hw, hh = W / (2 * s), H / (2 * s)
        cx = min(max(cx, hw), w - hw)
        cy = min(max(cy, hh), h - hh)
        M = np.float32([[s, 0, W / 2 - s * cx], [0, s, H / 2 - s * cy]])
        frame = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        p.stdin.write(frame.tobytes())
    p.stdin.close()
    p.wait()


def clip_frames(dur):
    # one spare frame: xfade drops a clip's surplus, but a clip one frame short stops the whole chain there
    return math.ceil(dur * FPS) + 1


def render_video(src, dst, dur, src_in=0.0, push=0.05):
    avail = duration(src) - src_in
    speed = 1.0
    if avail < dur:
        speed = max(avail / dur, 1 / 1.6)  # slow down at most 1.6x, then hold the last frame
    z = f"(1+{push}*t/{dur:.3f})"
    # cover-crop to 9:16, then a slow push-in (per-frame scale, crop back to the centre)
    vf = (f"setpts=(PTS-STARTPTS)/{speed:.4f},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={W}:{H},tpad=stop_mode=clone:stop_duration={dur:.3f},"
          f"scale=w='trunc({W}*{z}/2)*2':h=-2:eval=frame:flags=bicubic,crop={W}:{H}:(iw-ow)/2:(ih-oh)/2,setsar=1")
    run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{src_in}", "-i", str(src), "-vf", vf, "-frames:v", str(clip_frames(dur)),
         "-an", *x264_args(crf=12, preset="veryfast"), str(dst)])


# ============================================================== main
def main(prod_dir):
    base = Path(prod_dir).resolve()
    prod = load_json(base / "production.json")
    out = base / "out"
    (out / "scenes").mkdir(parents=True, exist_ok=True)

    print("1/6 voice")
    timeline, total = build_voice(prod, base, out)
    line_t = {s["id"]: s for s in timeline}

    # scene windows
    scenes = prod["scenes"]
    for i, sc in enumerate(scenes):
        first = line_t[sc["lines"][0]]["start"] if sc.get("lines") else None
        sc["t0"] = 0.0 if i == 0 else max(scenes[i - 1]["t0"] + 0.8, first - PRE_ROLL)
    for i, sc in enumerate(scenes):
        sc["t1"] = scenes[i + 1]["t0"] if i + 1 < len(scenes) else total
        tr = sc.get("transition", "fade") if i + 1 < len(scenes) else "cut"
        sc["xf"] = sc.get("xf", DEFAULT_XF[tr]) if tr != "cut" else DEFAULT_XF["cut"]
        sc["tr"] = "fade" if tr == "cut" else tr

    print("2/6 subtitles")
    build_subtitles(prod, timeline, scenes, total, out)

    print("3/6 scenes")
    for i, sc in enumerate(scenes):
        pre = scenes[i - 1]["xf"] / 2 if i > 0 else 0
        post = sc["xf"] / 2 if i + 1 < len(scenes) else 0
        sc["len"] = (sc["t1"] - sc["t0"]) + pre + post
        dst = out / "scenes" / f"{sc['id']}.mp4"
        src = base / sc["src"]
        if src.suffix.lower() in (".mp4", ".mov", ".webm"):
            render_video(src, dst, sc["len"], sc.get("src_in", 0.0), sc.get("push", 0.05))
        else:
            render_image(src, dst, sc["len"], sc.get("motion", "push_in"), tuple(sc.get("focus", (0.5, 0.5))))
        sc["clip"] = str(dst)
        print(f"   {sc['id']}: {sc['t0']:6.2f} -> {sc['t1']:6.2f}  ({sc['len']:.2f}s)")

    print("4/6 picture")
    inputs, fc = [], []
    for i, sc in enumerate(scenes):
        inputs += ["-i", sc["clip"]]
        fc.append(f"[{i}:v]settb=AVTB,fps={FPS},format=yuv420p,setsar=1[c{i}]")
    last = "c0"
    for i in range(1, len(scenes)):
        prev = scenes[i - 1]
        off = scenes[i]["t0"] - prev["xf"] / 2
        fc.append(f"[{last}][c{i}]xfade=transition={prev['tr']}:duration={prev['xf']:.3f}:offset={off:.3f}[x{i}]")
        last = f"x{i}"
    n = len(scenes)
    inputs += ["-stream_loop", "-1", "-i", str(BRAND / "fx" / "dust_loop.mp4")]
    dust_op = prod.get("dust", 0.55)
    fc.append(f"color=c=0xE8E2D6:s={W}x{H}:r={FPS}[ivc]")
    fc.append(f"[{n}:v]format=gray,setsar=1[dg];[ivc][dg]alphamerge,format=rgba,colorchannelmixer=aa={dust_op}[dust]")
    fc.append(f"[{last}]trim=0:{total:.3f},{GRADE},{VIGNETTE}[g];[g][dust]overlay=shortest=1:format=auto,{GRAIN},"
              f"subtitles={out / 'subtitles.ass'}:fontsdir={FONTS},format=yuv420p[v]")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[v]",
         "-t", f"{total:.3f}", *x264_args(crf=14, preset="medium"), str(out / "picture.mp4")])
    got = duration(out / "picture.mp4")
    assert got > total - 0.1, f"picture is {got:.2f}s, timeline {total:.2f}s: a scene clip ran short and stopped the xfade chain"

    print("5/6 audio")
    build_mix(prod, base, out, scenes, total)

    print("6/6 final + outro")
    outro = BRAND / "outro" / "outro_master.mp4"
    fc = ("[0:v]setsar=1,fps=30[v0];[1:a]aformat=sample_rates=48000:channel_layouts=stereo[a0];"
          "[2:v]setsar=1,fps=30[v1];[2:a]aformat=sample_rates=48000:channel_layouts=stereo[a1];"
          "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "picture.mp4"), "-i", str(out / "mix.wav"),
         "-i", str(outro), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         *x264_args(crf=17, preset="slow"), "-maxrate", "16M", "-bufsize", "24M",
         "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out / "final.mp4")])

    contact_sheet(out / "final.mp4", out / "contact_sheet.jpg")
    (out / "timeline.json").write_text(json.dumps(
        {"total_without_outro": total, "lines": timeline,
         "scenes": [{k: sc[k] for k in ("id", "t0", "t1", "len")} for sc in scenes]}, indent=2), encoding="utf-8")
    print("done:", out / "final.mp4", f"({duration(out / 'final.mp4'):.1f}s)")


def resolve(base, f):
    return BRAND / "sound" / f"{f[6:]}.wav" if f.startswith("brand:") else base / f


def build_mix(prod, base, out, scenes, total):
    inputs = ["-i", str(out / "voice.wav")]
    fc = ["[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo][key]"]
    mixes = ["[vo]"]
    k = 1
    mus = prod.get("music")
    if mus:
        inputs += ["-stream_loop", "-1", "-i", str(base / mus["file"])]
        g = mus.get("gain_db", -19)
        fade_out = max(0, total - 2.5)
        fc.append(f"[{k}:a]atrim={mus.get('start', 0)}:{mus.get('start', 0) + total:.3f},asetpts=PTS-STARTPTS,"
                  f"aformat=sample_rates=48000:channel_layouts=stereo,volume={g}dB,"
                  f"afade=t=in:d=1.2,afade=t=out:st={fade_out:.2f}:d=2.4[m0]")
        fc.append("[m0][key]sidechaincompress=threshold=0.025:ratio=5:attack=25:release=420:makeup=1[mus]")
        mixes.append("[mus]")
        k += 1
    else:
        fc.append("[key]anullsink")
    for sc in scenes:
        for fx in sc.get("sfx", []):
            t = sc["t0"] + fx.get("at", 0)
            ms = int(t * 1000)
            inputs += ["-i", str(resolve(base, fx["file"]))]
            fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={fx.get('gain_db', -6)}dB,"
                      f"adelay={ms}|{ms}[s{k}]")
            mixes.append(f"[s{k}]")
            k += 1
    fc.append(f"{''.join(mixes)}amix=inputs={len(mixes)}:normalize=0:duration=first,atrim=0:{total:.3f},"
              f"alimiter=limit=0.9:attack=5:release=60[mix]")
    run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(fc), "-map", "[mix]",
         "-ar", str(SR), str(out / "mix_raw.wav")])
    loudnorm_2pass(out / "mix_raw.wav", out / "mix.wav", -14, -1.5)


def contact_sheet(video, dst, n=12):
    cap = cv2.VideoCapture(str(video))
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    tiles = []
    for i in np.linspace(5, tot - 5, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i))
        ok, f = cap.read()
        if ok:
            f = cv2.resize(f, (270, 480))
            cv2.putText(f, f"{i / FPS:.1f}s", (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (85, 138, 168), 2)
            tiles.append(f)
    rows = [np.hstack(tiles[r:r + 6]) for r in range(0, len(tiles), 6) if len(tiles[r:r + 6]) == 6]
    cv2.imwrite(str(dst), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
