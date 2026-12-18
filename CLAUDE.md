# THE JESTER ARCHIVE

Faceless TikTok / Reels / Shorts channel: dark, true stories (history, science, unsolved cases), 9:16, 60–90 s, narrated
in French. The owner sends a subject and Claude produces the whole finished video.

- Owner's rules (the source of truth): `brand/MASTER_PROMPT.md`
- Fixed brand (Jester, palette, fonts, voice, sound, outro, prompts, costs): `brand/BRAND_BIBLE.md`
- Episode workflow: the `jester-archive` skill (`.claude/skills/jester-archive/SKILL.md`)
- Engine: `tools/jester/` (Python 3 + ffmpeg)
  - `build_video.py`: assembles an episode from `productions/<slug>/production.json`
  - `build_outro.py`: rebuilds the official outro (normally never: it is frozen)
  - `sfx.py`: synthesised sound identity (`brand/sound/`)
  - `fx.py`: dust overlay
- Python deps: numpy, pillow, scipy, soundfile, opencv-python-headless, fonttools, praat-parselmouth
  (`pip install …` if missing). ffmpeg needs libass. Fonts: copy `brand/fonts/*` to `~/.fonts` and run `fc-cache`.

Never:
- reinvent the Jester or regenerate the outro;
- invent a fact, quote or date;
- present an AI image as an archive;
- use music or sounds without clear rights;
- say a video exists when only its script does.
