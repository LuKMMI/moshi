# Graph Report - moshi  (2026-12-19)

## Corpus Check
- 15 files · ~9,115 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .ttf 5, .otf 4, (none) 1)

## Summary
- 134 nodes · 257 edges · 11 communities (6 shown, 5 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `60649aca`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- build_video.py
- sfx.py
- MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)
- THE JESTER ARCHIVE — Bible de marque & de production
- THE JESTER ARCHIVE — production d'un épisode
- build_subtitles
- THE JESTER ARCHIVE
- .claude/CLAUDE.md
- fetch.sh
- hf_put.sh

## God Nodes (most connected - your core abstractions)
1. `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` - 19 edges
2. `jester_signature()` - 14 edges
3. `main()` - 12 edges
4. `run()` - 12 edges
5. `THE JESTER ARCHIVE — Bible de marque & de production` - 12 edges
6. `norm()` - 11 edges
7. `t_axis()` - 11 edges
8. `THE JESTER ARCHIVE — production d'un épisode` - 11 edges
9. `kit()` - 10 edges
10. `x264_args()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `prep_line()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `title_ass()` --calls--> `ass_color()`  [EXTRACTED]
  tools/jester/build_outro.py → tools/jester/common.py
- `build_mix()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `loudnorm_2pass()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `main()` --calls--> `duration()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py

## Import Cycles
- None detected.

## Communities (11 total, 5 thin omitted)

### Community 0 - "build_video.py"
Cohesion: 0.15
Nodes (15): main(), title_ass(), build_mix(), contact_sheet(), loudnorm_2pass(), main(), render_image(), render_video() (+7 more)

### Community 1 - "sfx.py"
Cohesion: 0.23
Nodes (19): bp(), card_flick(), hp(), jester_signature(), kit(), lp(), metal_strike(), norm() (+11 more)

### Community 2 - "MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)"
Cohesion: 0.10
Nodes (19): 10. Animation, 11. Montage, 12. Sous-titres, 13. Son, 14. Outro officielle (2–4 s, identique à chaque vidéo, animation maîtresse réutilisée), 15. Export, 16. Livrables (chaque vidéo), 17. Règles absolues (+11 more)

### Community 3 - "THE JESTER ARCHIVE — Bible de marque & de production"
Cohesion: 0.15
Nodes (12): 10. Budget indicatif par épisode (≈ 75 s), 11. Montage, 1. Le Jester (référence définitive, figée le 18/12/2026), 2. Outro officielle — NE PAS RÉGÉNÉRER, 3. Palette & étalonnage, 4. Typographie (toutes OFL, dans `brand/fonts/`), 5. Règle archives / reconstitutions (obligatoire), 6. Voix off (+4 more)

### Community 4 - "THE JESTER ARCHIVE — production d'un épisode"
Cohesion: 0.17
Nodes (11): 1. Research (no generation before this is done), 2. Script (`script.md`), 3. Voiceover (Higgsfield `generate_audio_batch`), 4. Visuals, 5. Music, 6. production.json, 7. Build & check, 8. Publish pack (`publish.md`) (+3 more)

### Community 5 - "build_subtitles"
Cohesion: 0.18
Nodes (12): ass_time(), build_subtitles(), build_voice(), chunk_words(), ease(), internal_silences(), prep_line(), split_phrases() (+4 more)

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ass_color()` connect `build_subtitles` to `build_video.py`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Why does `run()` connect `build_video.py` to `build_subtitles`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._