---
name: jester-archive
description: Produce a complete THE JESTER ARCHIVE episode (TikTok/Reels/Shorts, 9:16, 60–90 s, French) from a single subject the owner gives, e.g. "L'expérience de Milgram". Use whenever the owner sends a subject, asks for a new episode/vidéo/dossier, or asks to redo or fix one. Covers sourced research, script, per-line voiceover, storyboard, archive search, image/video generation, music, assembly with build_video.py, the official outro, and the 14 deliverables.
---

# THE JESTER ARCHIVE — production d'un épisode

Rules: `brand/MASTER_PROMPT.md` (the owner's rules). Fixed look, sound and assets: `brand/BRAND_BIBLE.md`.
Read both before starting. Everything runs in this container with the Higgsfield MCP. Never ask the owner to do a step
that can be automated. Go all the way to `final.mp4`; if something blocks, say exactly what is missing.

Work folder: `productions/<NNN>-<slug>/`. Number = next free dossier number (`ls productions`).

```
productions/001-milgram/
  research.md       # facts + sources (deliverables 1–2)
  script.md         # script, VO text, storyboard, prompts, animation, edit plan, sound design (3–8, 10)
  production.json   # what build_video.py assembles
  assets/vo/  assets/img/  assets/vid/  assets/archive/  assets/music/
  out/final.mp4  out/subtitles.srt  out/contact_sheet.jpg   (9, 11)
  publish.md        # title, description, hashtags (12–14)
```

## 1. Research (no generation before this is done)
- `WebSearch` (standard first; extended for niche facts), then the `web-fetch` agent on the primary sources:
  original papers, university or museum pages, official archives, Britannica, recognised media.
- In `research.md`, write a facts table: claim | status (confirmed / debated / legend) | source URL.
  Every number, date, name and quotation in the script must point to a row. Note controversies and caveats
  (e.g. for Milgram: Gina Perry's archival critique, and obedience rates that differ widely between variations, so
  say which experiment a figure comes from).
- Pick the angle: the most surprising true fact goes into the hook.
- Archive images: search Wikimedia Commons through its API (the host is allowed):
  `curl -s "https://commons.wikimedia.org/w/api.php?action=query&list=search&srnamespace=6&srsearch=<q>&format=json"`
  then `prop=imageinfo&iiprop=url|extmetadata` to check the license (PD / CC). Download with `tools/fetch.sh`.
  Keep only usable licences, and write title, author, licence and URL in `research.md`. A relevant real photo always
  beats a reconstruction. Other hosts are blocked: ask the owner before proposing to allow one.

## 2. Script (`script.md`)
- French, 60–90 s ≈ 150–210 words. The first sentence is the hook: never "Aujourd'hui…", no engagement bait.
- Arc: hook → context → people → escalation → strong moment (a big number or quote on a card) → consequence → closing
  line that lingers (question or reversal). The outro follows straight after: no "abonnez-vous".
- Split into **lines** of 1–2 sentences (≈ 3–7 s each): one TTS call per line. Write for the ear: numbers in words when
  the voice could stumble ("soixante-cinq pour cent"), "..." for a breath, no abbreviations.
- Storyboard table per scene: n° | lines | duration | visual (ARCHIVE or RECONSTITUTION) | shot | camera movement |
  light | mood | effects/SFX | transition. Target 12–18 scenes, 3–6 s each, never two similar images.

### Free animatic first (0 credits) when the owner wants drafts before spending
- `python3 tools/jester/temp_voice.py productions/<slug>`: Piper voice, one wav per line, written to each line's
  "audio" (point them at `assets/vo_temp/Lxx.wav`). Piper at 1.0 runs about as fast as a calm narrator: real timing.
- `python3 tools/jester/animatic_cards.py productions/<slug>`: a "PLAN À GÉNÉRER" card from each scene's `brief` where
  no picture exists yet, and each scene's `archive` document laid out whole on a 9:16 card.
- SFX from earshot `make` (free), music: a drone written in numpy (see `productions/001-milgram/temp_music.py`).
- Then build as in § 7. Never call the animatic a finished video; it stays private.

## 3. Voiceover (ElevenLabs directly, never Higgsfield)
- **Owner's rule: ask for confirmation before every use of credits, on any service** (voice, images, video, music),
  with the item and its cost. Never generate the voice before the owner says so.
- ElevenLabs API (`api.elevenlabs.io`, header `xi-api-key`, saved as a network secret of the environment):
  `POST /v1/text-to-speech/<voice_id>`, model `eleven_multilingual_v2` (French), stability 0.5, one call per line.
  The Higgsfield voice ids in the bible are Higgsfield presets, not ElevenLabs ids: find the ElevenLabs voice first.
- Save each mp3 to `assets/vo/L01.mp3`… Check by measuring: a duration absurd for the text means a misread,
  so redo that line only (after asking, if it costs).

## 4. Visuals
- **Free first** (owner's rule): for each scene, search Wikimedia Commons, Internet Archive (Prelinger), NARA and
  Openverse before any generation; keep only licences that allow commercial use and modification (PD, CC0, CC BY,
  CC BY-SA). Real footage that does not show the event itself is labelled `ILLUSTRATION · <source>`, never `ARCHIVE`.
- Reconstructions: `generate_image_batch`, model `nano_banana_pro`, aspect 9:16, resolution 2k, prompt =
  scene description + the style suffix from the bible §8. Batches of ≤ 6. Real people: silhouettes, hands, objects,
  places, backs or out-of-focus faces, never a face passed off as authentic.
- The Jester appears in at most one shot per episode (optional): `<<<29fc9dff-92b7-4f85-abda-27de97ed1d17>>>` in the prompt.
- Check every image (open it) for anachronisms, garbled text and extra fingers. Regenerate rejects.
- Animated shots (5–8 per episode: hook, strong moment, transitions): `generate_video_batch`, model
  `kling_4_5_preview`, `start_image` = the image job/media, 1080p, 9:16, 5 s, a slow camera move prompt
  (e.g. "slow dolly-in, dust drifting in the light beam, subtle flicker, no cuts, no morphing"). Save to `assets/vid/`.
  Every other shot gets a Ken Burns `motion` in production.json (free).
- Archives: put the photo in `assets/archive/`. The engine cover-crops to 9:16. Use `focus` to keep the subject in frame,
  and slow `motion` (push_in / pan_*).

## 5. Music
`generate_audio` with model `elevenlabs_music_v2_5`, instrumental, length = narration + 3 s. Prompt template:
"dark ambient cinematic underscore, slow low drones, distant metallic resonances, sparse felt piano, subtle pulse building
tension toward <moment> then releasing, no vocals, no drums kit, mysterious, documentary". Save to `assets/music/music.mp3`.
Rights: generated for the channel. Never use found music.

## 6. production.json
Schema in the docstring of `tools/jester/build_video.py`. Essentials:
- `dossier` "DOSSIER N°001", `kicker` = the subject in italics (shown for the first 3 s).
- `lines` in narration order, with `pause` (0.25 normal, 0.5–0.9 before a revelation) and `emphasis` words (in gold, ≤ 2 per line).
- `scenes`: `lines` they cover, `src`, `motion`/`focus` (images) or `src_in`/`push` (videos), `label` = `RECONSTITUTION` or
  `ARCHIVE · 1961 · Yale University` (mandatory), `transition` (fade / fadeblack between chapters / cut on a shock),
  `sfx` (`brand:sfx_impact`, `brand:sfx_metal_hit`, `brand:sfx_whoosh`, `brand:sfx_riser`, `brand:sfx_reverse_swell`,
  `brand:sfx_card_flick`, `brand:sfx_paper`; `at` relative to the scene start, `gain_db` −6…−14), `card` for the
  big figure or date.
- `music` {file, gain_db −19}.

## 7. Build & check
```
python3 tools/jester/build_video.py productions/<NNN>-<slug>    # ~2 min per 20 s of content: run in background
```
Then verify, don't assume:
- Open `out/contact_sheet.jpg` and a few frames (`ffmpeg -ss T -i out/final.mp4 -frames:v 1 x.jpg`). Check subtitles
  are readable and clear of the essentials, labels are right, no black gaps, and the outro is at the end.
- `ffprobe`: 1080×1920, 30 fps, h264 + aac. Loudness: `ffmpeg -i out/final.mp4 -af ebur128 -f null - 2>&1 | grep -A3 Summary`
  ≈ −14 LUFS.
- Duration 60–90 s without the outro (`out/timeline.json` → total_without_outro).
- Fix in production.json (timings, motion, gain), rebuild. Subtitle text comes from the line text: keep it identical
  to what is spoken.

## 8. Publish pack (`publish.md`)
- Title: ≤ 70 characters, curiosity without lying.
- Description: 2–3 sentences + "Sources :" (short list with links) + "Images : archives (crédits) / reconstitutions IA".
- 5–8 hashtags: mix broad (#histoire #psychologie #faitsréels) and niche, plus #TheJesterArchive.

## 9. Report to the owner (French)
- Path of `final.mp4` (send it with `SendUserFile`).
- Duration, credits spent (`balance` before/after).
- What is real archive vs reconstruction, and any fact flagged as uncertain.
- The 14 deliverables (point to files instead of pasting long tables).

Commit the production folder (minus `out/scenes`, `out/picture.mp4` and the wavs, see `.gitignore`) and push.

## Costs (Higgsfield, Plus plan)
Image 2 · Kling 5 s 12.5 / 10 s 25 · VO ≈ 2 per 400 characters · music ≈ 13 per 90 s → ≈ 130–150 per episode.
Check `balance` first, and warn the owner if it is under 200.
