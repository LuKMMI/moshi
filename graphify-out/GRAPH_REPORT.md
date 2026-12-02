# Graph Report - moshi  (2026-12-02)

## Corpus Check
- 16 files · ~232,159 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 6 file(s) not represented in the graph (top: (none) 3, .example 1, .bat 1)

## Summary
- 174 nodes · 359 edges · 14 communities (12 shown, 2 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d6ab4257`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- package.json
- server.mjs
- collect.test.mjs
- Ponytail
- app.js
- collect.mjs
- publish.mjs
- seo.mjs
- CLAUDE.md
- .claude/CLAUDE.md
- Prospects Haute-Marne
- charts.js
- collect.test.mjs
- analytics.mjs

## God Nodes (most connected - your core abstractions)
1. `handle()` - 26 edges
2. `renderDash()` - 15 edges
3. `loadClients()` - 11 edges
4. `Prospects Haute-Marne` - 10 edges
5. `st()` - 9 edges
6. `main()` - 8 edges
7. `enhance()` - 8 edges
8. `publishSite()` - 8 edges
9. `el()` - 8 edges
10. `line()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `renderDash()` --calls--> `funnel()`  [EXTRACTED]
  public/app.js → public/charts.js
- `renderDash()` --calls--> `hbars()`  [EXTRACTED]
  public/app.js → public/charts.js
- `renderDash()` --calls--> `stack()`  [EXTRACTED]
  public/app.js → public/charts.js
- `renderDash()` --calls--> `vbars()`  [EXTRACTED]
  public/app.js → public/charts.js
- `loadClients()` --calls--> `spark()`  [EXTRACTED]
  public/app.js → public/charts.js

## Import Cycles
- None detected.

## Communities (14 total, 2 thin omitted)

### Community 0 - "package.json"
Cohesion: 0.16
Nodes (14): dependencies, @anthropic-ai/sdk@^1.12.0, leaflet@^1.9.4, qrcode@^1.5.4, name, private, scripts, collect (+6 more)

### Community 1 - "server.mjs"
Cohesion: 0.13
Nodes (18): audit(), backup(), body(), DATA, domainFree(), FACTURES, file(), handle() (+10 more)

### Community 2 - "collect.test.mjs"
Cohesion: 0.27
Nodes (12): esc(), generateMessages(), generateSite(), googleExtras(), mentions(), OPT_OUT_EMAIL, OPT_OUT_SMS, PITCH (+4 more)

### Community 3 - "Ponytail"
Cohesion: 0.40
Nodes (4): Before you write, Levels, Ponytail, The smallest complete change

### Community 4 - "app.js"
Cohesion: 0.15
Nodes (33): actifs(), all, api(), aRelancer(), auditText(), clients, COULEURS, createSite() (+25 more)

### Community 5 - "collect.mjs"
Cohesion: 0.19
Nodes (16): BRANCHES, branchOf(), EXCLUDED, expireGoogle(), fromRegistry(), getJson(), google(), GOOGLE_LIMIT (+8 more)

### Community 6 - "publish.mjs"
Cohesion: 0.39
Nodes (6): call(), isDomain(), json, linkDomain(), need(), publish()

### Community 7 - "seo.mjs"
Cohesion: 0.38
Nodes (9): contactForm(), enhance(), esc(), jsonLd(), robots(), seoCheck(), sitemap(), title() (+1 more)

### Community 10 - "Prospects Haute-Marne"
Cohesion: 0.18
Nodes (10): Après la signature, Autres fonctions, Conformité, Démarrage, Génération de site, Interface, Outils d'agent installés, Prospects Haute-Marne (+2 more)

### Community 11 - "charts.js"
Cohesion: 0.37
Nodes (14): bar(), el(), funnel(), hbars(), hideTip(), hover(), line(), nf() (+6 more)

### Community 12 - "collect.test.mjs"
Cohesion: 0.22
Nodes (6): preflight(), allowed(), cleanFacture(), cleanSuivi(), nextNumero(), toCsv()

### Community 13 - "analytics.mjs"
Cohesion: 0.38
Nodes (5): cache, cf(), enabled, registerSite(), traffic()

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `qrcode` connect `package.json` to `server.mjs`?**
  _High betweenness centrality (0.058) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `renderDash()` (e.g. with `aRelancer()` and `st()`) actually correct?**
  _`renderDash()` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `server.mjs` be split into smaller, more focused modules?**
  _Cohesion score 0.13043478260869565 - nodes in this community are weakly interconnected._
- **Why does `@anthropic-ai/sdk` connect `package.json` to `collect.test.mjs`?**
  _High betweenness centrality (0.020) - this node is a cross-community bridge._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.14616755793226383 - nodes in this community are weakly interconnected._