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
  - `temp_voice.py` / `animatic_cards.py`: free animatic (Piper temp voice, placeholder and archive cards)
  - `archive_clip.py`: cuts a passage of an archive film (local or Internet Archive URL) into a vertical B&W clip
  - `fx.py`: dust overlay
- `brand/jester3d/`: candidate 3D chrome Jester v3, built from the owner's reference sheet (Blender scripts, free, not official until the owner approves)
- Python deps: numpy, pillow, scipy, soundfile, opencv-python-headless, fonttools, praat-parselmouth
  (`pip install …` if missing). ffmpeg needs libass. Fonts: copy `brand/fonts/*` to `~/.fonts` and run `fc-cache`.

Toolbox (reinstalled by the cloud environment's setup script; plugins declared in `.claude/settings.json`):
- Plugins: ponytail, graphify (skill), example-skills (Anthropic), earshot (SFX from words, MCP), mcp-for-blender,
  blender-skills, cinetic, explainer-video, prompt-improver. Global skills: dream-loop, reanimate, motionmaxxing,
  prompt-master, remotion-*.
- Blender MCP needs a running Blender:
  `xvfb-run -a blender --factory-startup --python tools/blender_mcp_start.py -- ~/blendermcp_addon.py &` (port 9876).
- WhisperX (word timestamps, CPU): `HF_HUB_DISABLE_XET=1`, `load_model("small", "cpu", compute_type="int8", language="fr")`,
  align with `model_name="jonatasgrosman/wav2vec2-large-xlsr-53-french"`.
- librosa (audio analysis), OmniRoute CLI (LLM router: useless without provider keys).
- Poly Haven API (CC0 HDRIs, textures, models): api.polyhaven.com. Openverse API: anonymous calls are throttled. A client was
  registered on 19/12/2026 with the owner's e-mail. Its keys live only in the container
  (`~/.config/openverse/credentials.json`, never committed). Get a token (client_credentials) at
  `/v1/auth_tokens/token/`; it lasts 12 h. If the file is gone, re-register only with the owner's OK.
- Hunyuan 3D: run it through Higgsfield (`hunyuan3d_v3_image_to_3d`, `hunyuan3d_v3_1_text_to_3d`). There is no GPU here, so
  UniRig cannot run: use Higgsfield `3d_rigging` instead.

Never:
- reinvent the Jester or regenerate the outro;
- invent a fact, quote or date;
- present an AI image as an archive;
- use music or sounds without clear rights;
- say a video exists when only its script does.

## graphify

This project has a knowledge graph at graphify-out/ with god nodes, community structure, and cross-file relationships.

Rules:
- When graphify-out/graph.json exists, use the graph before your first grep, search or source-file read for a codebase question, and put this rule in every subagent prompt that explores code. For a precise structural lookup, run a terse `file:line` command — `graphify def NAME`, `graphify callers NAME` / `graphify callees NAME` (add `--depth 3` for callers of callers), `graphify chain FROM TO`, `graphify importers FILE`, `graphify tests NAME`, or `graphify outline FILE`; `callers` already cross-checks with rg, so do not grep again to confirm. Use `graphify query "<question>"` for a broad question about how a feature spans files. Read raw files only for the lines these commands point to. Use `graphify path "<A>" "<B>"` for relationships and `graphify explain "<concept>"` for focused concepts. When the answer is under a Markdown heading, `graphify section "<heading>"` prints that section's text, so the .md need not be opened. These return a scoped subgraph, usually much smaller than GRAPH_REPORT.md or raw grep output.
- If graphify-out/wiki/index.md exists, use it for broad navigation instead of raw source browsing.
- Read graphify-out/GRAPH_REPORT.md only for broad architecture review or when query/path/explain do not surface enough context.
- After modifying code, run `graphify update .` to keep the graph current (AST-only, no API cost).
- A committed graphify-out/graph.json is rewritten whole on every build, so a large diff to it in a pull request is expected. Do not flag it as churn or suggest skipping the graph rebuild or its hooks.
