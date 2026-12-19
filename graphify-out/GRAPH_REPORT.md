# Graph Report - moshi  (2026-12-19)

## Corpus Check
- 28 files · ~22,282 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: .ttf 5, .otf 4, .ass 2)

## Summary
- 264 nodes · 515 edges · 23 communities (17 shown, 6 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b609e53c`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- build_video.py
- sfx.py
- MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)
- THE JESTER ARCHIVE — Bible de marque & de production
- THE JESTER ARCHIVE — production d'un épisode
- build_jester.py
- animatic_cards.py
- THE JESTER ARCHIVE
- .claude/CLAUDE.md
- fetch.sh
- hf_put.sh
- numpy
- DOSSIER N°001 : publication (ébauche)
- DOSSIER N°001 : L'expérience de Milgram, recherche et vérification
- DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son
- build_cowl
- emitter
- build_face
- link
- mesh_obj
- face_opening
- 3D chrome Jester: candidate v2 (three extensions)

## God Nodes (most connected - your core abstractions)
1. `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` - 19 edges
2. `main()` - 16 edges
3. `build_face()` - 14 edges
4. `run()` - 14 edges
5. `jester_signature()` - 14 edges
6. `build_cowl()` - 13 edges
7. `main()` - 12 edges
8. `THE JESTER ARCHIVE — Bible de marque & de production` - 12 edges
9. `build_torso()` - 11 edges
10. `x264_args()` - 11 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `load_json()`  [EXTRACTED]
  tools/jester/animatic_cards.py → tools/jester/common.py
- `prep_line()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `loudnorm_2pass()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `build_subtitles()` --calls--> `ass_color()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `render_image()` --calls--> `x264_args()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py

## Import Cycles
- None detected.

## Communities (23 total, 6 thin omitted)

### Community 0 - "build_video.py"
Cohesion: 0.09
Nodes (30): main(), main(), title_ass(), ass_time(), build_mix(), build_subtitles(), build_voice(), chunk_words() (+22 more)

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

### Community 5 - "build_jester.py"
Cohesion: 0.15
Nodes (9): camera(), engraved(), fetch_base(), import_bust(), look_at(), main(), principled(), render_settings() (+1 more)

### Community 6 - "animatic_cards.py"
Cohesion: 0.16
Nodes (5): spiral(), archive_card(), font(), main(), placeholder()

### Community 11 - "numpy"
Cohesion: 0.36
Nodes (7): bed(), buzz(), drone(), lp(), main(), synth(), tone()

### Community 12 - "DOSSIER N°001 : publication (ébauche)"
Cohesion: 0.25
Nodes (7): Accroche visible (texte à l'écran / première ligne de la description), Avant de publier : checklist, Commentaire épinglé (liens), Description (TikTok / Reels / Shorts), DOSSIER N°001 : publication (ébauche), Hashtags par plateforme, Titre (≤ 70 caractères)

### Community 13 - "DOSSIER N°001 : L'expérience de Milgram, recherche et vérification"
Cohesion: 0.22
Nodes (8): 1. Source primaire, 2. Tableau des faits, 3. Pièges à éviter (nuances à respecter), 4. Images d'archives (droits), 5. Accroches envisagées, 6. Autres sources consultées, DOSSIER N°001 : L'expérience de Milgram, recherche et vérification, Films et textures libres (Internet Archive, Poly Haven)

### Community 14 - "DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son"
Cohesion: 0.22
Nodes (8): 1. Voix off (FR) : une ligne = une génération TTS, 2. Storyboard, 3. Prompts image (Nano Banana Pro, 2k, 9:16), 4. Prompts Kling 4.5 (image → vidéo, 5 s, `start_image`), 5. Plan sonore, 6. Estimation du coût de la version finale (non dépensé), 7. Durées mesurées (animatique du 19/12/2026, voix Piper temporaire, images libres), DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son

### Community 15 - "build_cowl"
Cohesion: 0.20
Nodes (9): build_cowl(), build_torso(), collar(), edges_np(), outside_by(), push_clear(), set_verts(), smoothstep() (+1 more)

### Community 16 - "emitter"
Cohesion: 0.27
Nodes (7): emitter(), face_material(), math_node(), node(), rough_variation(), studio(), studio_world()

### Community 17 - "build_face"
Cohesion: 0.29
Nodes (6): bisect_keep_above(), build_face(), find_eyes(), relax(), taubin(), xzy()

### Community 18 - "link"
Cohesion: 0.38
Nodes (5): bezier_path(), build_extensions(), curve_to_mesh(), link(), rim_piping()

### Community 19 - "mesh_obj"
Cohesion: 0.40
Nodes (4): bake(), bell(), mesh_obj(), torus()

### Community 21 - "3D chrome Jester: candidate v2 (three extensions)"
Cohesion: 0.50
Nodes (3): 3D chrome Jester: candidate v2 (three extensions), Rebuild (free, no credits), Sources (all CC0)

## Knowledge Gaps
- **6 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `build_cowl()` connect `build_cowl` to `build_jester.py`, `build_face`, `link`, `mesh_obj`, `face_opening`?**
  _High betweenness centrality (0.006) - this node is a cross-community bridge._
- **Should `build_video.py` be split into smaller, more focused modules?**
  _Cohesion score 0.09433962264150944 - nodes in this community are weakly interconnected._
- **Should `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._