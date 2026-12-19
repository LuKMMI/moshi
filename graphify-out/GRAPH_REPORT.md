# Graph Report - moshi  (2026-12-19)

## Corpus Check
- 14 files · ~8,851 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 11 file(s) not represented in the graph (top: .ttf 5, .otf 4, (none) 1)

## Summary
- 131 nodes · 254 edges · 11 communities (7 shown, 4 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `1a2e0394`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- build_video.py
- sfx.py
- MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)
- THE JESTER ARCHIVE — Bible de marque & de production
- THE JESTER ARCHIVE — production d'un épisode
- build_subtitles
- build_outro.py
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
6. `t_axis()` - 11 edges
7. `norm()` - 11 edges
8. `THE JESTER ARCHIVE — production d'un épisode` - 11 edges
9. `kit()` - 10 edges
10. `x264_args()` - 9 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_outro.py → tools/jester/common.py
- `main()` --calls--> `x264_args()`  [EXTRACTED]
  tools/jester/build_outro.py → tools/jester/common.py
- `build_subtitles()` --calls--> `ass_color()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py
- `title_ass()` --calls--> `ass_color()`  [EXTRACTED]
  tools/jester/build_outro.py → tools/jester/common.py
- `prep_line()` --calls--> `run()`  [EXTRACTED]
  tools/jester/build_video.py → tools/jester/common.py

## Import Cycles
- None detected.

## Communities (11 total, 4 thin omitted)

### Community 0 - "build_video.py"
Cohesion: 0.17
Nodes (16): build_mix(), build_voice(), contact_sheet(), ease(), loudnorm_2pass(), main(), prep_line(), render_image() (+8 more)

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
Cohesion: 0.23
Nodes (8): ass_time(), build_subtitles(), chunk_words(), internal_silences(), split_phrases(), srt_time(), syllables(), word_times()

### Community 6 - "build_outro.py"
Cohesion: 0.38
Nodes (3): main(), title_ass(), ass_color()

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `ass_color()` connect `build_outro.py` to `build_video.py`, `build_subtitles`?**
  _High betweenness centrality (0.018) - this node is a cross-community bridge._
- **Should `MASTER PROMPT — THE JESTER ARCHIVE (règles du propriétaire de la chaîne)` be split into smaller, more focused modules?**
  _Cohesion score 0.1 - nodes in this community are weakly interconnected._
- **Why does `run()` connect `build_video.py` to `build_outro.py`?**
  _High betweenness centrality (0.014) - this node is a cross-community bridge._