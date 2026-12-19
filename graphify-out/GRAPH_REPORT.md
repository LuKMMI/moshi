# Graph Report - moshi  (2026-12-19)

## Corpus Check
- 30 files · ~26,025 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 13 file(s) not represented in the graph (top: .ttf 5, .otf 4, .ass 2)

## Summary
- 331 nodes · 664 edges · 25 communities (21 shown, 4 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3decd5c9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- build_video.py
- sfx.py
- MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)
- THE JESTER ARCHIVE — Bible de marque & de production
- THE JESTER ARCHIVE — production d'un épisode
- build_jester.py
- numpy
- THE JESTER ARCHIVE
- .claude/CLAUDE.md
- fetch.sh
- hf_put.sh
- build_mask
- DOSSIER N°001 : publication (ébauche)
- DOSSIER N°001 : L'expérience de Milgram, recherche et vérification
- DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son
- build_cap
- mesh_obj
- build_head
- build_bell
- make_anim_version.py
- build_body
- 3D chrome Jester: candidate v2 (three extensions)
- build_bonnet
- build_filigree
- animatic_cards.py

## God Nodes (most connected - your core abstractions)
1. `build_mask()` - 20 edges
2. `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` - 19 edges
3. `main()` - 16 edges
4. `build_head()` - 15 edges
5. `mesh_obj()` - 14 edges
6. `run()` - 14 edges
7. `jester_signature()` - 14 edges
8. `bake()` - 12 edges
9. `main()` - 12 edges
10. `THE JESTER ARCHIVE — Bible de marque & de production` - 12 edges

## Surprising Connections (you probably didn't know these)
- `build_rig()` --calls--> `link()`  [EXTRACTED]
  brand/jester3d/make_anim_version.py → brand/jester3d/build_jester.py
- `skin()` --calls--> `smoothstep()`  [EXTRACTED]
  brand/jester3d/make_anim_version.py → brand/jester3d/build_jester.py
- `render_image()` --calls--> `x264_args()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `main()` --calls--> `load_json()`  [EXTRACTED]
  tools/jester/animatic_cards.py → tools/jester/common.py
- `main()` --calls--> `x264_args()`  [EXTRACTED]
  tools/jester/fx.py → tools/jester/common.py

## Import Cycles
- None detected.

## Communities (25 total, 4 thin omitted)

### Community 0 - "build_video.py"
Cohesion: 0.10
Nodes (24): main(), main(), title_ass(), ass_time(), build_mix(), build_subtitles(), build_voice(), chunk_words() (+16 more)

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
Cohesion: 0.16
Nodes (13): cameras(), fetch_base(), import_bust(), in_mask(), link(), look_at(), main(), mask_bottom() (+5 more)

### Community 6 - "numpy"
Cohesion: 0.10
Nodes (14): spiral(), bed(), buzz(), drone(), lp(), main(), synth(), tone() (+6 more)

### Community 11 - "build_mask"
Cohesion: 0.17
Nodes (6): almond(), almond_g(), build_mask(), level_cut(), polar_contour(), vertex_normals()

### Community 12 - "DOSSIER N°001 : publication (ébauche)"
Cohesion: 0.25
Nodes (7): Accroche visible (texte à l'écran / première ligne de la description), Avant de publier : checklist, Commentaire épinglé (liens), Description (TikTok / Reels / Shorts), DOSSIER N°001 : publication (ébauche), Hashtags par plateforme, Titre (≤ 70 caractères)

### Community 13 - "DOSSIER N°001 : L'expérience de Milgram, recherche et vérification"
Cohesion: 0.22
Nodes (8): 1. Source primaire, 2. Tableau des faits, 3. Pièges à éviter (nuances à respecter), 4. Images d'archives (droits), 5. Accroches envisagées, 6. Autres sources consultées, DOSSIER N°001 : L'expérience de Milgram, recherche et vérification, Films et textures libres (Internet Archive, Poly Haven)

### Community 14 - "DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son"
Cohesion: 0.22
Nodes (8): 1. Voix off (FR) : une ligne = une génération TTS, 2. Storyboard, 3. Prompts image (Nano Banana Pro, 2k, 9:16), 4. Prompts Kling 4.5 (image → vidéo, 5 s, `start_image`), 5. Plan sonore, 6. Estimation du coût de la version finale (non dépensé), 7. Durées mesurées (animatique du 19/12/2026, voix Piper temporaire, images libres), DOSSIER N°001 : L'expérience de Milgram, script, storyboard, prompts et son

### Community 15 - "build_cap"
Cohesion: 0.29
Nodes (4): azimuth(), build_cap(), edges_np(), push_clear()

### Community 16 - "mesh_obj"
Cohesion: 0.12
Nodes (15): build_ruff(), emitter(), engraved(), join_meshes(), materials(), math_node(), mesh_obj(), node() (+7 more)

### Community 17 - "build_head"
Cohesion: 0.15
Nodes (11): bisect_keep_above(), build_head(), find_eyes(), fuse(), relax(), set_verts(), sink_sockets(), smoothstep() (+3 more)

### Community 18 - "build_bell"
Cohesion: 0.17
Nodes (7): bead_row(), boolean(), brim_z(), build_bell(), build_brim(), ring(), tube()

### Community 19 - "make_anim_version.py"
Cohesion: 0.18
Nodes (9): bake(), verts_np(), build_rig(), idle(), lighten(), main(), skin(), spine() (+1 more)

### Community 20 - "build_body"
Cohesion: 0.22
Nodes (5): build_body(), loft(), neck_frame(), project_front(), superellipse()

### Community 21 - "3D chrome Jester: candidate v2 (three extensions)"
Cohesion: 0.40
Nodes (4): 3D chrome Jester: candidate v3 (built from the owner's reference sheet), How it is made (and its honest limits), Rebuild (free, no credits), Sources (all CC0)

### Community 22 - "build_bonnet"
Cohesion: 0.33
Nodes (5): build_bonnet(), on(), build_lobe(), dome_point(), keyed()

### Community 23 - "build_filigree"
Cohesion: 0.33
Nodes (4): build_filigree(), curve_xz(), scroll(), sweep_path()

### Community 24 - "animatic_cards.py"
Cohesion: 0.48
Nodes (4): archive_card(), font(), main(), placeholder()

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `build_mask()` connect `build_mask` to `build_jester.py`, `build_cap`, `mesh_obj`, `build_head`, `build_bell`, `make_anim_version.py`, `build_body`?**
  _High betweenness centrality (0.012) - this node is a cross-community bridge._
- **Should `build_video.py` be split into smaller, more focused modules?**
  _Cohesion score 0.10303030303030303 - nodes in this community are weakly interconnected._
- **Why does `bake()` connect `make_anim_version.py` to `build_jester.py`, `build_mask`, `mesh_obj`, `build_head`, `build_bell`, `build_body`, `build_bonnet`?**
  _High betweenness centrality (0.009) - this node is a cross-community bridge._
- **Should `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Should `numpy` be split into smaller, more focused modules?**
  _Cohesion score 0.1021021021021021 - nodes in this community are weakly interconnected._
- **Should `mesh_obj` be split into smaller, more focused modules?**
  _Cohesion score 0.11688311688311688 - nodes in this community are weakly interconnected._