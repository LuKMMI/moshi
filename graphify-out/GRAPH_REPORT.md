# Graph Report - moshi  (2026-11-29)

## Corpus Check
- 12 files · ~225,834 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 5 file(s) not represented in the graph (top: (none) 3, .example 1, .bat 1)

## Summary
- 94 nodes · 155 edges · 11 communities (9 shown, 2 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `b3e09b8e`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- package.json
- server.mjs
- collect.test.mjs
- Ponytail
- handle
- collect.mjs
- publish.mjs
- collect.test.mjs
- CLAUDE.md
- .claude/CLAUDE.md
- Prospects Haute-Marne

## God Nodes (most connected - your core abstractions)
1. `handle()` - 18 edges
2. `Prospects Haute-Marne` - 8 edges
3. `main()` - 7 edges
4. `templateSite()` - 6 edges
5. `generateSite()` - 6 edges
6. `getJson()` - 5 edges
7. `fromRegistry()` - 5 edges
8. `norm()` - 4 edges
9. `osmWebsites()` - 4 edges
10. `google()` - 4 edges

## Surprising Connections (you probably didn't know these)
- `handle()` --calls--> `publish()`  [EXTRACTED]
  server.mjs → publish.mjs
- `handle()` --calls--> `isDomain()`  [EXTRACTED]
  server.mjs → publish.mjs
- `handle()` --calls--> `linkDomain()`  [EXTRACTED]
  server.mjs → publish.mjs
- `handle()` --calls--> `generateMessages()`  [EXTRACTED]
  server.mjs → sitegen.mjs
- `handle()` --calls--> `generateSite()`  [EXTRACTED]
  server.mjs → sitegen.mjs

## Import Cycles
- None detected.

## Communities (11 total, 2 thin omitted)

### Community 0 - "package.json"
Cohesion: 0.16
Nodes (14): dependencies, @anthropic-ai/sdk@^1.12.0, leaflet@^1.9.4, qrcode@^1.5.4, name, private, scripts, collect (+6 more)

### Community 1 - "server.mjs"
Cohesion: 0.15
Nodes (7): backup(), DATA, file(), SEED, STATUTS, SUIVI, TYPES

### Community 2 - "collect.test.mjs"
Cohesion: 0.35
Nodes (10): esc(), generateMessages(), generateSite(), googleExtras(), mentions(), PITCH, placeIdOf(), templateMessages() (+2 more)

### Community 3 - "Ponytail"
Cohesion: 0.40
Nodes (4): Before you write, Levels, Ponytail, The smallest complete change

### Community 4 - "handle"
Cohesion: 0.25
Nodes (8): audit(), body(), domainFree(), handle(), load(), loadSuivi(), save(), send()

### Community 5 - "collect.mjs"
Cohesion: 0.27
Nodes (14): BRANCHES, branchOf(), EXCLUDED, fromRegistry(), getJson(), google(), GOOGLE_LIMIT, isSocial() (+6 more)

### Community 6 - "publish.mjs"
Cohesion: 0.60
Nodes (3): call(), linkDomain(), publish()

### Community 7 - "collect.test.mjs"
Cohesion: 0.29
Nodes (4): isDomain(), cleanSuivi(), slug(), toCsv()

### Community 10 - "Prospects Haute-Marne"
Cohesion: 0.22
Nodes (8): Après la signature, Autres fonctions, Démarrage, Génération de site, Outils d'agent installés, Prospects Haute-Marne, Sources de données, Suivi et démarchage

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `qrcode` connect `package.json` to `server.mjs`?**
  _High betweenness centrality (0.129) - this node is a cross-community bridge._
- **Why does `@anthropic-ai/sdk` connect `package.json` to `collect.test.mjs`?**
  _High betweenness centrality (0.056) - this node is a cross-community bridge._