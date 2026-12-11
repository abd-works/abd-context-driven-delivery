# Performance plan for the graph, node, pattern and overlay tools — 2026-12-11

Card 2f5349326f11, robot Graph. The person: every graph, builder, node, pattern and overlay tool must be "fast as F".
It takes in the remaining steps of card b9cd2b3b9702, whose audit is in `performance-audit-20261211.md`.

## How the numbers were taken

py-spy at 50 Hz and timing patches around the worker's build steps. The runs were on a copy of this repository with a
throwaway CDD_HOME and one kept graph worker, nothing else running. The main session's saved graph is 216 MB and holds
about 97,000 nodes.

From here on every profile runs on a separate clone (`git clone --shared`) with its own `.sessions` and CDD_HOME. A git
worktree's sessions resolve to the main checkout's `.sessions/main`: today's scratch audit wrote the live session's
graph.json and change log that way. Those files are repaired; see the audit.

"Measured" marks a path profiled today. "To measure" marks one still to profile on the clone before its fix.

## Plan table

| Path | Top functions by cumulative time | Now | Budget | Planned fix |
|---|---|---|---|---|
| One-file after-edit check, warm (`session.check_changed_artifact`) — measured | Worker's GraphBuild.carry_out 14.8 s: Clean Engineering read_working_copy 3.4–4.0 s (ComparedFacts.record 1.37 s, keep_code_measures and CopiedBlocks 0.6 s, CallLinks 0.5 s, _exempt_test_code 0.34 s, CodeRead 0.32 s); Stories 0.9 s (ExampleObservations.link 0.64 s); DDD 0.34 s; _check 3.5–3.9 s (RuleReach diff of every node and edge 1.8 s, CodeUse.unused_classes 0.8 s); TddOverlay.read 0.9–1.1 s; CddArchitectureOverlay.read 0.8–1.15 s; SavedGraph.after_refresh 1.2 s; from_graph 0.64 s. Then GraphChanges.between 1.0 s. On the server: placing files 1.3 s (fixed), checked graph written twice 1.9 s (second write fixed), ViolationHistory.record reading 28 MB 0.35 s | 15.2–18 s | 300 ms | (1) per-file caches in every reading and overlay, so a refresh re-parses only the changed file; (2) rule reach from the changed files' nodes, not a diff of every record; unused classes from a kept use index changed per file; (3) after_refresh and between over the changed practices' nodes only; (4) violation history appended, never read whole per call |
| First check or first node edit after a start — measured | Session.graph open 7 s (SavedGraphFile read 3 s, parse 2 s, GraphPractices.hold 3 s); worker built anew from the whole graph, every cache cold, about 55 s; server taking the whole answer 7.5 s (fixed, 63044e212: changes taken in place); SettledHeap.settle 1.5 s | 54–74 s | 2 s | (1) the worker starts from graph.json itself, warmed as the session opens, before any call needs it; (2) per-file caches saved beside the graph, so a cold worker reuses them; (3) a faster graph load (next row) |
| Graph load at start (`open_saved`) — measured | SavedGraphFile.read 3 s, SavedGraph.from_document 2 s, GraphPractices.hold and PracticeRestore.links 3 s | about 7 s | 3 s | Load lazily by practice: graph.json split into one file per practice plus its edges, each loaded when a call first reads that practice; restore builds nodes without per-node edge-index churn. A faster JSON library is not installed today; whether to add one is a question for the person |
| `validate.validate`, one fidelity (Bolt's clean-engineering-model on tools-model.md) — measured | The refresh above, every rule of the fidelity over the practice, a report of 275,000 characters | 71.4 s | 2 s | Falls with the check's fixes; then profile what is left: report writing and the whole-practice rules |
| Node edit, warm (`story.edit_description`) — time measured, profile to measure | — | 0.40 s | 100 ms | Profile, then fix: likely the after-edit hooks, format writes and answer building of a 910,000-character answer |
| `graph.batch` on ux.json, per edit — partly measured | RenderedOver difflib over the whole file (fixed, 06b6e6c2f: 1.22 s to under 0.05 s); the rest to measure | 0.4–1 s before the fix | 100 ms an edit | Profile after the fix; one file write per batch is already so |
| `graph.refresh` of one file (ux.json) — measured as whole | Whole graph sent to the worker, worker built anew | about 3 min | 300 ms | As the first check: worker warm from graph.json, changes answered (done), per-file caches |
| CDD architecture overlay refresh — measured | Reads and parses every .py, .ts and .tsx file of the working copy on each refresh | 0.8–1.15 s | 100 ms | Keep each file's AccessFile, ModelParseFile and PracticeFile facts by path, time and size; re-parse only changed files |
| TDD overlay refresh — measured | Walks every test file's calls | 0.9–1.1 s | 100 ms | Keep each test file's calls by path, time and size; re-walk only changed files |
| LERN pattern overlay — to measure | — | — | 100 ms | Same per-file cache once profiled |
| `board.overview` alone — time measured, profile to measure | Every ticket's fidelity progress from its latest report (582 reports, 695 MB in the main session), cached by stamps | 0.10–0.99 s | 100 ms | Profile, then keep each ticket's progress until its session's reports folder changes |
| `ux.render_story_canvas` and graph.js — to measure | graph.js is 75 MB (Mockup's card 3c1f8a1a79d6) | — | — | Profile; writing only the nodes the canvas uses is Mockup's card |
| Kept worker's collection after an order — measured | gc.collect over everything held | 2.5 s, now 0.9 s (edef08e5c) | — | Falls further as the per-file caches stop making garbage |
| Node tools of DDD, Clean Engineering, UX map, thin slice — to measure | — | — | 100 ms | Profile each on the clone once the shared path is fast |

## Order of work

1. **Per-file caches** in the CDD architecture overlay, then the TDD overlay, then Clean Engineering's CopiedBlocks, SourceText and CodeRead, and Stories' ExampleObservations. Each is keyed by path, modification time and size, and kept in the kept worker. These are the biggest share of every refresh.
2. **Rules over reach:** RuleReach from the changed files' nodes; the unused-classes rule from a kept use index.
3. **Changed practices only:** after_refresh, GraphChanges.between and from_graph.
4. **Warm start:** the worker reads graph.json itself as the session opens, and the per-file caches are saved beside the graph.
5. **Lazy graph load** by practice.
6. **Violation history appended**, never read whole; then the node edit, board.overview and render, by profile.
7. **Heavy specs** holding each budget. Then the table again, before and after, marked better or worse.

Each fix is test-first, committed with `--only` and pushed on its own.
