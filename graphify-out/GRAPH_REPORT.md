# Graph Report - moshi  (2026-12-19)

## Corpus Check
- 25 files · ~17,671 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: .ttf 5, .otf 4, .ass 2)

## Summary
- 187 nodes · 350 edges · 14 communities (10 shown, 4 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `6c2cc992`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- build_video.py
- sfx.py
- MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)
- THE JESTER ARCHIVE — Bible de marque & de production
- THE JESTER ARCHIVE — production d'un épisode
- animatic_cards.py
- THE JESTER ARCHIVE
- .claude/CLAUDE.md
- fetch.sh
- hf_put.sh
- numpy
- DOSSIER N°001 : publication (ébauche)
- DOSSIER N°001 : L'expérience de Milgram, recherche et vérification
- DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son

## God Nodes (most connected - your core abstractions)
1. `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` - 19 edges
2. `run()` - 14 edges
3. `jester_signature()` - 14 edges
4. `THE JESTER ARCHIVE — Bible de marque & de production` - 12 edges
5. `main()` - 12 edges
6. `THE JESTER ARCHIVE — production d'un épisode` - 11 edges
7. `x264_args()` - 11 edges
8. `norm()` - 11 edges
9. `t_axis()` - 11 edges
10. `kit()` - 10 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `load_json()`  [EXTRACTED]
  tools/jester/animatic_cards.py → tools/jester/common.py
- `main()` --calls--> `x264_args()`  [EXTRACTED]
  tools/jester/fx.py → tools/jester/common.py
- `main()` --calls--> `run()`  [EXTRACTED]
  tools/jester/archive_clip.py → tools/jester/common.py
- `main()` --calls--> `x264_args()`  [EXTRACTED]
  tools/jester/archive_clip.py → tools/jester/common.py
- `main()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_outro.py → tools/jester/common.py

## Import Cycles
- None detected.

## Communities (14 total, 4 thin omitted)

### Community 0 - "build_video.py"
Cohesion: 0.11
Nodes (27): main(), main(), title_ass(), ass_time(), build_mix(), build_subtitles(), build_voice(), chunk_words() (+19 more)

### Community 1 - "sfx.py"
Cohesion: 0.24
Nodes (19): bp(), card_flick(), hp(), jester_signature(), kit(), lp(), metal_strike(), norm() (+11 more)

### Community 2 - "MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)"
Cohesion: 0.10
Nodes (19): 10. Animation, 11. Montage, 12. Sous-titres, 13. Son, 14. Outro officielle (2–4 s, identique à chaque vidéo, animation maîtresse réutilisée), 15. Export, 16. Livrables (chaque vidéo), 17. Règles absolues (+11 more)

### Community 3 - "THE JESTER ARCHIVE — Bible de marque & de production"
Cohesion: 0.15
Nodes (12): 10. Budget indicatif par épisode (≈ 75 s), 11. Montage, 1. Le Jester (référence définitive, figée le 18/12/2026), 2. Outro officielle — NE PAS RÉGÉNÉRER, 3. Palette & étalonnage, 4. Typographie (toutes OFL, dans `brand/fonts/`), 5. Règle archives / reconstitutions (obligatoire), 6. Voix off (+4 more)

### Community 4 - "THE JESTER ARCHIVE — production d'un épisode"
Cohesion: 0.15
Nodes (12): 1. Research (no generation before this is done), 2. Script (`script.md`), 3. Voiceover (ElevenLabs directly, never Higgsfield), 4. Visuals, 5. Music, 6. production.json, 7. Build & check, 8. Publish pack (`publish.md`) (+4 more)

### Community 6 - "animatic_cards.py"
Cohesion: 0.16
Nodes (4): archive_card(), font(), main(), placeholder()

### Community 11 - "numpy"
Cohesion: 0.24
Nodes (9): bed(), buzz(), drone(), lp(), main(), synth(), tone(), frame() (+1 more)

### Community 12 - "DOSSIER N°001 : publication (ébauche)"
Cohesion: 0.25
Nodes (7): Accroche visible (texte à l'écran / première ligne de la description), Avant de publier : checklist, Commentaire épinglé (liens), Description (TikTok / Reels / Shorts), DOSSIER N°001 : publication (ébauche), Hashtags par plateforme, Titre (≤ 70 caractères)

### Community 13 - "DOSSIER N°001 : L'expérience de Milgram, recherche et vérification"
Cohesion: 0.22
Nodes (8): 1. Source primaire, 2. Tableau des faits, 3. Pièges à éviter (nuances à respecter), 4. Images d'archives (droits), 5. Accroches envisagées, 6. Autres sources consultées, DOSSIER N°001 : L'expérience de Milgram, recherche et vérification, Films et textures libres (Internet Archive, Poly Haven)

### Community 14 - "DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son"
Cohesion: 0.22
Nodes (8): 1. Voix off (FR) : une ligne = une génération TTS, 2. Storyboard, 3. Prompts image (Nano Banana Pro, 2k, 9:16), 4. Prompts Kling 4.5 (image → vidéo, 5 s, `start_image`), 5. Plan sonore, 6. Estimation du coût de la version finale (non dépensé), 7. Durées mesurées (animatique du 19/12/2026, voix Piper temporaire), DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Should `build_video.py` be split into smaller, more focused modules?**
  _Cohesion score 0.1072463768115942 - nodes in this community are weakly interconnected._
- **Should `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._