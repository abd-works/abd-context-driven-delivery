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

## Done: a refresh links only what a changed declaration can reach (5bde807d9)

Measured on the clone (`C:/g2f5`, own CDD_HOME, graph restored from graph.json, after one warm refresh).
Improved by more than half: **much better**. Improved by less: **better**.

| Refresh | Before | After | Change |
|---|---|---|---|
| A class added that declares `__init__` and other common names (json_parts.py) | 64.2 s, 904 files linked again | 14.5 s, 28 files | **much better** |
| — Clean Engineering's call links in it | 24.8 s | 2.3 s | **much better** |
| — Stories reading in it | 9.6 s | 0.9 s | **much better** |
| — BDD reading in it | 11.6 s | 1.5 s | **much better** |
| A comment added to the DDD reading module | 10.2 s (old rule) | 7.7 s | **better** |

Still over budget (300 ms for one file): the rest of Clean Engineering's read (7.7 s of the new-class refresh, 3.7 s of the
comment), the call links of the files read again (2.2 s), and the checks (1.3-1.7 s). Next: items 2-7 of the order.

One difference from a whole read remains after a new class: `_DomainDocument.classes` (ddd/reading/graph_reading.py) is typed
as a list of OoadClass by a whole read and as nothing by the refresh, so its aggregation and dependency on OoadClass are
dropped. MemberAnswers keeps an answer worked out while one it needed was still being worked out (a recursion), so the
answer depends on which member a read asks first. Not keeping such answers made the refresh recompute without end; the
fix needs the recursion's members typed in an order of their own.

## Done: refreshes that keep what a comment does not change (ba4f6e673, 1f16d6f27, fd14cf4bf, eaa31ac7a)

Measured on the clone, best of three after a warm refresh, timings vary with machine load by about 10 %. Colours:
<span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>,
<span style="color:red">red worse</span>.

| What was timed | Before this pass | After | Change |
|---|---|---|---|
| A comment added to the DDD reading module, whole refresh | 5.1 s | 4.9 s | <span style="color:goldenrod">about the same</span> |
| — Clean Engineering's read in it | 1.5–2.0 s | 1.33 s | <span style="color:green">better</span> |
| — TDD overlay in it (what each test reaches no longer worked out again) | 0.59 s | 0.28 s | <span style="color:green">better</span> |
| — the project's ways of reaching code (CodeReach.operations) | 0.21 s | 0.13 s | <span style="color:green">better</span> |
| — Stories, DDD and UX read again after a comment at the end of a code file | about 0.7 s | 0 s, not read | <span style="color:green">better</span> |
| check_one_file_heavy_spec, the timed check of one file in a worker (budget 10 s) | 11.5 s | 6.1 s | <span style="color:green">better</span> |
| check_one_file_heavy_spec, the whole file | 205.8 s | 58 s | <span style="color:green">better</span> |

Each change was held to a round trip on the clone: seven edits and put-backs leave every node's facts, every edge and
every violation as the code before this card's work leaves them (the 1,247 violation differences between a whole read
and a refresh were there before too).

Still over the budgets (300 ms for one file): the rules a refresh runs (1.3–1.8 s), RuleReach.__init__ (0.36 s, a JSON
record of every node, which cannot be narrowed while parsed attributes can be written directly), SavedGraph.from_graph
(0.3 s), Clean Engineering's call links of the file read again (0.6 s) and code read (0.35 s). Stories, DDD and UX are
left as they are only when no node of the practice they read after moved lines or changed a fact: DDD copies every fact
of a class and keeps its lines, so a wider skip needs each practice to declare which of Clean Engineering's facts it
reads. SettledHeap.settle is not touched yet.

## Done: later practices declare what they read of the practices they read after (52b00e977)

Measured on the clone, one run each after a warm refresh, the DDD reading module edited and put back; timings vary with
machine load by about 10 %. Colours: <span style="color:green">green is better</span>,
<span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before this pass | After | Change |
|---|---|---|---|
| A comment added in the middle of the file, whole refresh | 8.1 s | 5.7 s | <span style="color:green">better</span> |
| A statement added to a method body, whole refresh | 9.9 s | 7.2 s (best of three: 5.2 s) | <span style="color:green">better</span> |
| A method added to a class, whole refresh | 8.5 s | 7.0 s | <span style="color:green">better</span> |
| A comment added at the end of the file, whole refresh | 5.6 s | 5.0 s | <span style="color:green">better</span> |
| — Stories read again after a body statement or a mid-file comment | 0.5–0.96 s | 0 s, not read | <span style="color:green">better</span> |
| — BDD read again after any production code edit | 0.22–0.29 s | 0 s, not read | <span style="color:green">better</span> |
| — DDD read again after a body statement or a mid-file comment | 0.33 s | 0.25 s, still read | <span style="color:goldenrod">about the same</span> |

How: each practice names what it reads of the practices it reads after when a refresh reads it again only because they
were (`PracticeReading.reads_of_earlier`, `EarlierReads`); Stories and UX read only which nodes they hold, BDD the calls
between Clean Engineering's nodes. BDD is no longer named by a production file. `earlier_reads_heavy_spec` records what
each practice reads (`EarlierReadsRecorder`) and fails on anything its declaration leaves out. A round trip of eight
edits and put-backs gives the same four fact differences from a whole read as the code before.

Where a statement added to a body now goes (best of three, 5.2 s): Clean Engineering's read 1.8 s (compared facts
0.6 s, call links 0.54 s, code read 0.33 s, code measures 0.16 s), the rules 1.3 s, the rule reach's records of
every node 0.34 s before the read and about 0.2 s after it, writing the checked graph 0.32 s, the TDD overlay 0.26 s,
the saved graph 0.26 s, DDD 0.25 s.

Next, by what they save:

1. **The code-use rules** (delete-unused-classes, delete-unused-operations, check-use-the-graph-cannot-see,
   make-module-only-operations-private, connect-disconnected-classes, merge-one-class-packages) declare no facts, so
   they run over the whole practice on every refresh, and every node carrying them is checked again: 31,690 nodes for a
   body statement, against 909 the change reached. About 1 s of the rules with the profiler on. Plan: each declares the
   facts and edge kinds it reads, proved by the same recorder over its check; a node read again with the same facts at
   other lines keeps what the kept checks found there, its lines moved with it, so a line move alone runs none of them.
2. **The rule reach's records** of every node, before and after (0.34 s and about 0.2 s): record only the practices a
   refresh reads or sets facts in.
3. **DDD's building blocks** take the classes read again (its blocks hold their classes' objects, and a kept block a
   copy of their facts), then DDD declares what it reads: stereotypes, described_by_model_document, owns, returns and
   returnType edges.
4. Clean Engineering's compared facts, call links and code read; SettledHeap.settle.

Found, not in this pass: a refresh measures a module's longest file and least maintainable file over the files it read
again alone (the module `harness/graph`: longest_file_lines 56 from graph_temp_folders.py after a refresh, 1,599 from
graph.py after a whole read), so limit-module-file-lines and keep-module-files-maintainable can differ between the two;
likely part of the 1,247 violation differences between a whole read and a refresh.

## Done: the code-use rules declare what they read; a module's measures over all its files (7c4fb5fd9, 8ad84d67d)

Clone, server code imported from the main checkout, a statement added to a body of the DDD reading module, no profiler:

| What was timed | Before (60efcba00) | After (7c4fb5fd9) | Change |
|---|---|---|---|
| The whole refresh | 7.86 s | 6.88 s | better |
| The rules (`_check`) | 1.49 s | 0.98 s | better |
| The six code-use rules | 0.42 s | none run | better |
| Clean Engineering's node pass | 0.25 s (31,690 nodes) | 0.10 s | better |
| Stories' check, mostly the rule reach's records of every node | 0.43 s | 0.40 s | about the same |

- The six code-use rules declare their facts and edge kinds (`_CodeUseRule.reads`), and run again only when the
  refresh's change reaches those, or the project's ways may reach something else (`CodeReach.reaches_as_before`).
  What they found stays on the nodes read again, at the lines they moved to. `code_use_reads_heavy_spec` records what
  each reads and fails on anything its declaration leaves out. Nine edits and put-backs give the same 513,808
  violation lines, lines included, as the code before.
- A refresh takes a module's measures over all its files, keeping each file's answers on the module
  (`files_measured`). The two violations only a whole read held (limit-module-file-lines and
  keep-module-files-maintainable on `harness/graph`) are gone: 1,247 differences to 1,245. The 1,245 left are
  conforms-to-schema violations that only the refreshed graph holds (Stories 1,033, BDD 206, Clean Engineering 3, DDD
  2, UX 1), against a saved clone graph; they were there before both changes. Whether the saved graph or the refresh is
  wrong is still to find.
- #213 (card cf99ee2c1753, 45a704f2d): a saved graph restored in the background gives older calls running Python nine
  tenths of the interpreter and pauses every 2 ms. board.overview beside a 60 MB restore: 1.11 s before, 0.33 s after.

Next, by what they save: the whole-practice checks that still run on a line move (eliminate-duplication 0.10 s,
increase-reuse-per-story 0.06 s, conforms-to-schema 0.04 s in each of five practices, and four DDD-shaped checks),
each declaring what it reads as the code-use rules do; the rule reach's records (0.40 s); DDD's declaration; then
JsonParts.methods_set_off (4 after a refresh, 5 after a whole read), Clean Engineering's compared facts, call links and
code read, and SettledHeap.settle.

## Done: every whole-practice check declares what it reads; the reach records only nodes whose facts are set (3aa5256bc, 1ef8c49dc, 40ab60594)

Clone, server code imported from the main checkout, the DDD reading module edited, no profiler, one run each (timings
vary with machine load by about 10 %). Colours: <span style="color:green">green is better</span>,
<span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (640ba3984) | After (40ab60594) | Change |
|---|---|---|---|
| A statement added to a body, whole refresh | 6.88 s | 5.83 s | <span style="color:green">better</span> |
| — the rules (`_check`) | 0.98 s | 0.45 s | <span style="color:green">better (more than half)</span> |
| — checks over a whole practice run again | 13 (eliminate-duplication 0.10 s, increase-reuse-per-story 0.06 s, conforms-to-schema in five practices, six more) | 1 (increase-reuse-per-story, its counted lines changed: 0.016 s) | <span style="color:green">better</span> |
| — the reach's record of every node, before and after | about 0.6 s (100,622 nodes JSON-encoded twice) | places only; records of the nodes whose facts are set | <span style="color:green">better</span> |
| A comment added mid-file, whole refresh | 4.60 s (this pass's first run) | 3.84 s | <span style="color:green">better</span> |
| — checks over a whole practice run again | 13 | none | <span style="color:green">better</span> |
| Differences from a whole read after nine edits and put-backs | 1,245 | 1,245 | <span style="color:goldenrod">about the same</span> |

- One declaration for every check over a whole practice: `reads_facts` is gone, each of its eleven checks declares
  its facts as an *EarlierReads* (`PracticeGraphRule.reads`), and a refresh keeps what a check that does not run
  found, at the lines its nodes moved to. conforms-to-schema declares the phase and exempt relationships and the ends
  of every edge its nodes keep, and runs again when its fidelity's stage, the whole working copy or the practices held
  changed; increase-reuse-per-story declares `line_count` and runs again when the stories counted change.
  `whole_check_reads_heavy_spec` records what each reads and fails on anything left out.
- *RuleReach* keeps every node's place and takes a node's record only when a reading first sets one of its facts
  (every fact write goes through `Node.set_fact`, `keep_fact` or `forget_fact`). `rule_reach_heavy_spec` records every
  node as before through four edits and fails on a kept node whose facts changed without a note.
- #214 (card 89da382189d7, fa8e9f2c0), between: a session's graph is made under a turn of its own, not the session's
  practices' lock, so board.overview no longer waits out a saved graph's restore (3.09 s to under 0.1 s beside a
  66 MB restore).

Still over budget (300 ms for one file), a body statement at 5.8 s: Clean Engineering's read (compared facts, call
links, code read, code measures), DDD read again (its declaration), the TDD overlay, writing the checked graph and the
saved graph, Clean Engineering's node pass (0.09 s) and the code-use checks' `reaches_as_before` (about 0.15 s). Next in
order: DDD's declaration; JsonParts.methods_set_off (4 after a refresh, 5 after a whole read); the 1,245
conforms-to-schema differences; Clean Engineering's compared facts, call links and code read; SettledHeap.settle; the
heavy specs holding each budget.

## Done: DDD declares what it reads, measures of kept classes taken again, compared facts and checked files narrowed (54e552d3a, aa7cb0675, feaa97000, b19237223, f45f3ac57, b34e0db95)

Clone, server code imported from the main checkout, the DDD reading module edited, no profiler, best of the warm runs
(timings vary with machine load by about 10 %). Colours: <span style="color:green">green is better</span>,
<span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (d9d37db2e) | After (b34e0db95) | Change |
|---|---|---|---|
| A statement added to a body, whole refresh | 4.53 s | 3.04–3.2 s | <span style="color:green">better (a third less)</span> |
| — DDD read again | 0.33 s | 0 s, not read | <span style="color:green">better</span> |
| — Clean Engineering's compared facts | 0.85 s | 0.50 s | <span style="color:green">better</span> |
| — the reach noting which nodes answer a class's facts | 0.24 s (after 54e552d3a, which added it) | almost nothing | <span style="color:green">better</span> |
| — the part comparing each module's card with its code | 0.09 s, run on every body edit | not run unless a module's imports changed | <span style="color:green">better</span> |
| — writing the checked files | 0.32 s | 0.25 s | <span style="color:green">better</span> |
| A comment added mid-file, whole refresh | 3.84 s | 3.50 s | <span style="color:green">better</span> |
| check_one_file_heavy_spec, the timed check of one file in a worker | 6.1 s (budget 10 s) | 2.9 s (budget now 4.5 s) | <span style="color:green">better (half)</span> |
| Differences from a whole read after nine edits and put-backs | 1,251 | 0 | <span style="color:green">better</span> |

- The 1,245 conforms-to-schema differences were a stale saved graph, not a wrong refresh: the clone's saved graph
  held none of them, and a whole read of the clone with today's code finds the same 1,245 (Stories 1,033, BDD 206,
  Clean Engineering 3, DDD 2, UX 1). The clone's saved graph was built again; a refresh now gives exactly what a whole
  read gives.
- A class's facts set while a refresh reads (graph_incremental_heavy_spec's TypeScript rename) reach the DDD building
  block that is the class: each practice names the nodes that answer another practice's node's facts
  (`PracticeReading.nodes_answering_facts_of`), and DDD renews only those blocks.
- DDD declares what it reads of Clean Engineering (`stereotypes`, whether a model document describes a class, `owns`
  and `returns` edges), and Stories and BDD declare `owner`, which `earlier_reads_heavy_spec` found they read.
- A refresh takes again what a class of another file depends on and the methods one call into it can set off, when its
  edges were linked again (JsonParts read 5 after a refresh, 4 after a whole read).
- A compared-facts part runs again for an edge kind it follows only when such an edge came or went; a part that reads
  an edge's facts says so (`edge_facts`), as the one finding dependencies to owned classes does. A part runs again for a
  fact a part before it wrote only when the fact changed.

Still over budget (300 ms for one file), a body statement at about 3.1 s: Clean Engineering's call links (0.53 s, every
operation of the file linked again), compared facts (0.50 s: copied bodies, handed-down parameters and same bodies
compare every operation of the repository), the rules (0.45 s), Clean Engineering's code read (about 0.3 s), the TDD
overlay (0.27 s: it lists every test file from disk on each refresh, 0.09 s, and the project's ways of reaching code,
0.08 s), writing the checked files (0.25 s: every node of the graph is asked whether the save keeps it), the measures
(0.17 s) and SettledHeap.settle. Next in order: a per-file node index for the checked files' save; the test files the
TDD overlay lists kept between refreshes that name only files the graph holds; copied bodies and same bodies worked out
for the changed operations only; call links carried for the operations whose bodies did not change.

## Done: checked files from a per-file index, kept scans, the change so far kept, the first body edit's cold reads (dba35f9d8, 411076401, 00e2accce, 26609c692); two more budgets held (2ccacda7c)

Clone, server code imported from the main checkout, the DDD reading module edited, no profiler, one run each after a
warm-up (timings vary with machine load by about 10 %). Colours: <span style="color:green">green is better</span>,
<span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (670e8cbef) | After (2ccacda7c) | Change |
|---|---|---|---|
| A statement added to a body, whole refresh, warm | about 3.1 s | 2.78 s | <span style="color:green">better</span> |
| The first statement added to a body after the graph is opened | 7.4 s | 4.1 s | <span style="color:green">better (nearly half)</span> |
| A comment added mid-file, whole refresh | 3.50 s | 2.2 s | <span style="color:green">better (a third less)</span> |
| — writing the checked files (`SavedGraph.from_graph` of one file) | 0.25 s | about 0.15 s | <span style="color:green">better</span> |
| — the TDD overlay | 0.30 s | about 0.22 s | <span style="color:green">better</span> |
| — what the refresh changed so far, worked out over every node of a practice | 24 times, 0.25 s | 8 times, 0.12 s | <span style="color:green">better</span> |
| — compared facts of the first body edit (under the profiler) | 5.0 s | 3.7 s | <span style="color:green">better</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`, all facts and violations) | 0 | 0 | <span style="color:goldenrod">the same</span> |
| This repository's saved graph opened, as a start opens it (`graph_load_heavy_spec`) | not held | 4.0 s, budget 6 s | new budget held |
| The first check after a start, in a worker (`check_one_file_heavy_spec`) | not held | 42 s, budget 60 s | new budget held |

- A save of checked files indexes each practice's nodes by file in one look (`SavedFiles.survey`) and asks a node's
  failing rules' scope rather than copying its violations; eight sets of files give the same text as before.
- *KeptScans* keeps the files a scan of the working copy found while each refresh names only files it holds as they are,
  so the TDD overlay and the project's ways of reaching code no longer walk the folders on every refresh;
  `kept_scans_spec` holds when it scans again.
- *RuleReach* works a practice's change so far out again only after the graph counted a change or a fact was about to be
  set on a parsed object's field.
- A body's calls of a name are found among the calls of every name it makes, once a body (8,000 patterns made on the
  first body edit before); near copies make each body's set of runs once a check, not once a pair.

The plan's budgets against where they stand: the first edit after a start is 42 s against 2 s, and most of it is the
first refresh in a process working out what each of 1,207 test files' code calls (`TestFileCalls.called`, about 15 s
without the profiler), which no saved graph keeps: keeping those calls with the saved graph, keyed by each test file's
text, is the next pass with the most to gain. Then, in order: Clean Engineering's call links carried for operations
whose bodies did not change (about 0.5 s of a body edit), its compared facts for the changed operations only (copied
bodies, same bodies, handed-on parameters, about 0.5 s), the code read (about 0.4 s), the rules (about 0.3 s) and
SettledHeap.settle. Still to hold with a heavy spec: node edit 100 ms (describe_edit_heavy_spec holds 1 s), validate of
one fidelity 2 s, an overlay's refresh 100 ms; board.overview's 100 ms is held by board_overview_heavy_spec.

## Done: each test file's calls kept with the saved graph, trees placed when read, near-copy sets only when needed (9f0b8f52f, 10211e3a7, b477c67c6, d4eaf3d01)

Clone, server code imported from the main checkout, the DDD reading module edited, no profiler, one run each (timings
vary with machine load by about 10 %). "First refresh after opening" is the first refresh of all after the saved graph
is opened, a body statement added, as the first edit after a start makes it. Colours:
<span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>,
<span style="color:red">red worse</span>.

| What was timed | Before (7ec375832) | After (d4eaf3d01) | Change |
|---|---|---|---|
| The first refresh after opening the saved graph, in this process | 24.4 s | 8.4 s | <span style="color:green">better (a third)</span> |
| — what each test file's code calls (`TestFileCalls.called`), worked out again | 12.8 s, 1,207 files walked | 0.03 s, none walked | <span style="color:green">better</span> |
| — every practice's explorer tree placed before the refresh reads | 2.0 s, five trees | none placed | <span style="color:green">better</span> |
| The first check after a start, in a worker (`check_one_file_heavy_spec`) | 42 s, budget 60 s | 18.9 s, budget 30 s | <span style="color:green">better (less than half)</span> |
| A statement added to a body, whole refresh, warm | 2.78 s | about 2.65 s | <span style="color:goldenrod">about the same</span> |
| — body copies of compared facts | 0.18 s | 0.12 s | <span style="color:green">better</span> |
| A comment added mid-file, whole refresh, warm | 2.2 s | 2.15 to 2.25 s | <span style="color:goldenrod">about the same</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`, all facts and violations) | 0 | 0, and the calls kept at the end equal those at open, and every node's place equals a fresh open's | <span style="color:goldenrod">the same</span> |

- Clean Engineering's root keeps `test_file_calls`: for each test file its text's digest, the node ids of the members it
  calls and the lookups that reached none (about 2 MB for 1,207 files). *TestFileCalls* takes them back on a graph it has
  not seen unless Clean Engineering read it whole since, finds each member by its node id, and walks a file again only
  when its text changed, a member is gone, or the refresh changed what it reaches by, as before. It sets the fact again
  only when one file's walk changed, so a refresh that walked none changes no fact. The live server's saved graph keeps
  them once the server runs 9f0b8f52f and saves; until then `check_one_file_heavy_spec` saves the main graph again with
  them before it times.
- `GraphBuild._carry_out` no longer places every tree still to place first; a reader that reads a node's place places
  that practice's tree (`Node.parent`), as views already did.

Where the first edit after a start goes now (8.4 s in this process against the plan's 2 s): Clean Engineering's read
3.4 s (2 s warm), the TDD overlay 2.8 s, of which what the project's ways reach worked out cold
(`CodeReach.reached_in`) 1.7 s and the test files' imports and stubs read cold 0.6 s, the rules 0.8 s. In a worker the
first check is 18.9 s: the whole graph written for it, read by it, then that cold refresh. Next, in order of gain: keep
what the project's ways reach with the saved graph as the test files' calls are kept (1.7 s); send a worker the graph's
file rather than the whole graph written again; the cold Clean Engineering read. Clean Engineering's call links carried
for unchanged bodies needs a design first: what a body reaches depends on what the changed bodies of its file assign
to fields and return (`MemberAnswers`, whose answers hold nodes, forgotten each refresh), so a carried reach is right only
when those answers are found the same, which nothing records today.

## Done: searches of every file cut from the first refresh after a start (bc0838cd0, b70b3b44d, 6551ea570, b0284fc47, 143a2f5cc)

Clone, server code imported from the main checkout, the DDD reading module edited, no profiler (timings vary with
machine load by about 10 %). Each change searches or parses only the files or bodies that can answer, or keeps an
answer by its text; each was compared with the old answer over the repository's own files before it was kept. Colours:
<span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>,
<span style="color:red">red worse</span>.

| What was timed | Before (d4eaf3d01) | After (143a2f5cc) | Change |
|---|---|---|---|
| The first refresh after opening the saved graph, in this process | 8.4 s | 6.5 s | <span style="color:green">better (a quarter less)</span> |
| — the registries' calls searched for in every code file (`CodeReach.operations`), under the profiler | 1.0 s | only files that write a registry's name | <span style="color:green">better</span> |
| — whether each body only configures its class (`BodyCopies`), 12,182 parses | 0.5 s | only bodies whose fingerprint another shares | <span style="color:green">better</span> |
| — each test file's stand-ins (`stubs_in`) | 0.24 s | only files that write a stand-in's word | <span style="color:green">better</span> |
| — each file's `local.Class` references (`QualifiedNames.references`) | 0.40 s | only locals the text writes before a dot | <span style="color:green">better</span> |
| — each line's tokens for copied blocks (`KeptLines.of`) | 0.30 s | only lines of a repeated run | <span style="color:green">better</span> |
| — capitalised words of each test file (`CodeUnderTest._names_in_tests`) | 0.16 s | kept by each file's text | <span style="color:green">better</span> |
| — the collections each file assigns (`BracketStructure.closing_bracket`) | 0.21 s | 0.16 s | <span style="color:green">better</span> |
| A statement added to a body, whole refresh, warm | about 2.65 s | 2.6 s | <span style="color:goldenrod">about the same</span> |
| Graph load at start (`open_saved`) | 3.5–4.0 s | 3.5–4.0 s | <span style="color:goldenrod">about the same</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`, all facts and violations) | 0 | 0 | <span style="color:goldenrod">the same</span> |

Where a warm one-file refresh goes now (2.6 s against 300 ms; under the profiler, which triples it): Clean
Engineering's read 5.0 s profiled, of which ComparedFacts 1.5 s, CallLinks.link 1.3 s (`CodeFile.reach_of` for the 167
members of the relinked files 1.0 s), CodeRead 1.2 s (parsing the changed file 0.47 s), measures 0.56 s; the rules
0.98 s; writing the changes 0.59 s; the TDD overlay 0.53 s; `SavedGraph.from_graph` 0.45 s; `_forget` 0.39 s. The
biggest share left is the call links of every member of the relinked files, which is the work the lead put last:
carrying them over for unchanged bodies, done only after the code index keeps its inferred answers (`MemberAnswers`) by
node id and compares them. Next by gain on the first edit after a start: send a worker the graph's file rather than the
whole graph written again (the worker's first check 18.9 s), then the cold Clean Engineering read.

## Done: the worker sent the graph's saved file, saved graphs decoded faster, a worker's first refresh answered from its order (608ae17ea, d5aebefab, 177aeb239)

Clone, server code imported from the main checkout, no profiler (timings vary with machine load by about 10 %). The
first check is timed in a real kept worker, on a saved graph of the clone that keeps the test files' calls (the clone's
`clone-graph.json` keeps none, so a first check there walks every test file's calls, as a server's saved graph before
9f0b8f52f did). Colours: <span style="color:green">green is better</span>, <span style="color:goldenrod">amber about
the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (f7f30b338) | After (177aeb239) | Change |
|---|---|---|---|
| The first check after a start, in a real kept worker (saved_graph.py) | 16.6 s | 12.85 s | <span style="color:green">better (a fifth less)</span> |
| — the server making and writing the worker's order (the whole graph written in) | 2.8 s | 0 (the order names the saved file) | <span style="color:green">better</span> |
| — the worker decoding the graph it starts from | about 1.6 s, twice | about 0.65 s, once | <span style="color:green">better</span> |
| — the worker working out what the refresh changed | 1.6 s | 0.55 s | <span style="color:green">better</span> |
| Decoding the clone's saved graph a part at a time (224 MB) | 1.5 s | 1.0 s | <span style="color:green">better</span> |
| Graph load at start (`open_saved`, budget 3 s) | 3.2–3.4 s | 2.8–2.9 s | <span style="color:green">better, under budget</span> |
| The first refresh after opening the saved graph, in this process (a body statement) | 6.5 s | 6.5 s | <span style="color:goldenrod">the same</span> |
| A statement added to a body, whole refresh, warm | 2.7 s | 2.7 s | <span style="color:goldenrod">the same</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`, all facts and violations) | 0 | 0 | <span style="color:goldenrod">the same</span> |

- *HeldAnswer* notes the graph's own saved file as standing for the graph when a start opens the graph from it and when
  a save writes it (`saved_as`), never removes it, and keeps a worker's answer that still stands in its place, since
  the kept worker holds that in memory. The order carries the file's time and size; the worker reads the file under
  its lock only while it still has them, else answers *AnswerGone* and the server sends the graph written in, and takes
  only the practices the graph holds. A graph opened from its saved file was compared with that file: 0 changes
  between them.
- *JsonPartsRead* reads the items of an array that are each decoded whole in one loop while the compact text holds
  them whole; it holds exactly what `json.loads` holds of the clone's saved graph.
- A worker's first refresh answers from the graph as its order sent it (`SavedGraph.after_refresh`), as a refresh on a
  graph it held already did. After the server takes the changes it holds the same nodes, violations and edges as the
  worker's whole answer; 95 Clean Engineering edges stand in another order, as they did before this change.

Where the first check after a start goes now (12.85 s in a real worker): the worker's cold refresh about 5 to 8 s (the
compared facts read every body cold, 2.6 s more than warm under the profiler; the TDD overlay's `CodeReach.reached_in`
1.3 s profiled cold; the rules 1.2 s more than warm), holding the graph 1.25 s, writing its whole answer 1.3 s, the
server taking it 1.7 s. A worker warmed right after a start, by an order that holds the saved file and refreshes
nothing the graph does not already hold, would take the cold refresh off the first check; that changes what a start
does, so it is a decision for the lead. Next by gain on a warm one-file refresh (2.7 s against 300 ms): Clean
Engineering's call links (needs `MemberAnswers` kept by node id first, the lead's decision), the compared facts, the
code read, the rules, writing the checked files, `_forget`.

## Done: a start warms the kept worker, taking a worker's answer places no tree, rules made lazily (9d349ea47, cbce3969d, d262f5a6d)

Clone, server code imported from the main checkout, no profiler (timings vary with machine load by about 10 %), on a
saved graph of the clone that keeps the test files' calls. Colours: <span style="color:green">green is better</span>,
<span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (55c9d614c) | After (d262f5a6d) | Change |
|---|---|---|---|
| The first check after a start, in a real kept worker | 14.5 s (12.85 s in the last run) | 3.8 s, once the start has warmed the worker | <span style="color:green">better (a quarter of it)</span> |
| — the server's turn taking the first answer after a start (placing the changed practices' trees) | 2.0–2.2 s | 0.1 s | <span style="color:green">better</span> |
| The warm itself, in the worker, in the background after the saved graph is restored | none | 24–27 s | new work, off every call's path |
| A check after the first (warm) | 2.7–3.0 s | 2.7 s | <span style="color:goldenrod">about the same</span> |
| Graph load at start (`open_saved`, budget 3 s), on a saved graph that keeps the test files' calls | 2.8–3.2 s | 2.7–3.1 s | <span style="color:goldenrod">about the same</span> |
| — restoring the saved edges and violations | 0.84 s | 0.74 s | <span style="color:green">better</span> |
| A statement added to a body, whole refresh, warm, in this process | 2.7 s | 2.7 s | <span style="color:goldenrod">the same</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`) | 0 | 0 | <span style="color:goldenrod">the same</span> |

- `GraphReads.warm_worker`, which a session's warm read calls once the open sessions' saved graphs have taken their
  turns being restored, has the kept worker hold the graph while it still stands on its saved file: for each open
  practice, the file it may read that the manifest says was written last, each read again with the rules in a refresh
  of its own, letting the graph's reads go as a check does. One refresh of all five files at once took 75 s in the
  worker against about 18 s for the five one by one, so each has its own; a zero-file refresh warms nothing that
  matters (the first check after it still took 9.3 s).
- `GraphPractices.take` no longer places the changed practices' explorer trees; a tree is placed when a node's place
  in it is first read, as after a build.
- `GraphRule.runs` is worked out the first time it is asked; a restore asks none of the 245,000 rules it makes.
- The 95 Clean Engineering edges the last run found in another order after the server took a worker's changes did not
  come back on a freshly saved graph at cbce3969d: every edge in the same order, every change between the server's
  graph and the worker's whole answer empty.

Where a warm one-file refresh goes now (2.7 s against 300 ms, unprofiled): Clean Engineering's read 1.7 s (call links
0.55 s, compared facts 0.50 s, of which handed-down parameters 0.14 s and body copies 0.12 s; the code read 0.31 s;
measures 0.15 s; class links 0.09 s), the rules 0.31–0.39 s, writing the checked files 0.19–0.25 s (it surveys every
node and every edge of the graph for one file's nodes), the TDD overlay 0.17 s, dropping the file's nodes 0.10 s,
document links 0.06 s. Graph load at start: decoding and making the saved graph 1.5–1.7 s, restoring edges and
violations 0.74 s, nodes 0.4 s.

## Done: the start's worker warm limited to live chats' sessions, the node log, edges forgotten by node (3ec31ea4a, 75946927e, 8244ea82e)

Clone, server code imported from the main checkout, no profiler (timings vary with machine load by about 10 %), on the
clone's saved graph. Colours: <span style="color:green">green is better</span>, <span style="color:goldenrod">amber
about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (32f9a1648) | After (8244ea82e) | Change |
|---|---|---|---|
| Kept workers a start warms | one for every open session, all at once | one for each session a live chat working in the checkout has open, one at a time | <span style="color:green">better (memory and page file)</span> |
| Clean Engineering's warm file | the file it may read written last, a module card or model document included | its newest code file | <span style="color:green">better</span> |
| First check after a start on the main checkout (`check_one_file` heavy, budget 6 s) | 12.4 s, failing | 3.8 s on two files the saved graph holds as they are | <span style="color:green">better, passing</span> |
| — what the 12.4 s was | | catching up saved_graph.py and json_parts.py, changed since the main session's graph was saved (saved_graph.py alone 8.4 s) | not a cold worker |
| What a refresh changed so far (`RuleReach.so_far`), a one-file check | about 0.13 s | 0.055 s | <span style="color:green">better</span> |
| Dropping the file's nodes and their edges (`GraphBuild._forget`) | about 0.10 s | 0.073–0.09 s | <span style="color:green">better</span> |
| A statement added to a body, whole refresh, warm, in this process | 2.7 s | 2.55–2.7 s | <span style="color:goldenrod">about the same</span> |
| Graph load at start (`open_saved`, budget 3 s) | 2.7–3.1 s | 2.85–2.93 s | <span style="color:goldenrod">about the same</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`) | 0 | 0 | <span style="color:goldenrod">the same</span> |

- `SessionGraph._warmed` warms the kept worker only while `_open_in_a_live_chat`: a chat that checked in lately
  (`Chats.list`), working in the session's checkout or a folder inside it, has the session open (`OpenSessions.name_for`).
  It asks once the turn of `_WORKER_WARMS` comes, so the kept workers warm one session at a time. A session no live chat
  has open warms its worker when a chat opens it, which warms the graph again (`OpenSessions._warmed`).
- `PracticeReading.warms_caches_with` says which files warm a practice's caches; Clean Engineering answers only for its
  code files.
- `check_one_file_heavy_spec` times the first check on two graph code files the saved graph holds as they are
  (`_held_as_saved`), then catches up the checked file untimed, then times its check: the main session's saved graph
  predates many robot commits, and catching them up timed how stale it was.
- `PracticeNodes.keep_node_log` logs each node held and let go of while a refresh's rule reach runs; `RuleReach` reads
  the nodes that came and went from it (`_came_and_went`), and keeps the moved nodes by practice (`_moved_of`).
- `EdgeIndex.drop_touching_where` finds the edges of the dropped nodes by node, asked and dropped in the order recorded.

Where a warm one-file refresh goes now (2.6 s against 300 ms; profiled 6.5 s): Clean Engineering's read 4.1 s profiled
(compared facts 1.18 s, of which handed-down parameters `PassedState` 0.31 s, `OperationFacts` 0.23 s, owned
dependencies 0.14 s, same bodies 0.13 s; call links 1.1 s; code read 0.98 s; measures 0.5 s), the rules 0.78 s
(each reached node 0.36 s, 984 nodes; `RuleReach._moved` still walks every node, 0.157 s, since a node's place is set in
many places no log can follow), the TDD overlay 0.47 s (`HeavyExamples` walks every observation, 0.10 s, though a body
edit changes nothing in BDD), `SavedGraph.from_graph` 0.35 s (the survey of every node 0.19 s, every edge in
`kept_edges` 0.06 s). Each is a whole-practice walk asked again on every refresh: the next big step is keeping each
compared fact's answer per node and working out only the operations the change reaches, in Clean Engineering's
compared facts first.

## Done: compared facts kept by operation, the warm fills them, equal facts left as they are, a lighter restore (de9011ba8, 0c0cca8a4, 000e5d799, 50db212f4, eb375bf2f, 21488b91e, c1bb776e7, 87d9421fd)

Clone, server code imported from the main checkout, no profiler, on the clone's saved graph; the machine was loaded
(timings varied by 10-15 % from run to run), so load times are alternating runs of the code before and after. Colours:
<span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>,
<span style="color:red">red worse</span>.

| What was timed | Before (d30405ea2) | After (87d9421fd) | Change |
|---|---|---|---|
| The first body edit after a start's warm, whole refresh | about 4.2 s (compared facts 1.8 s, every part's kept answers empty) | 2.33 s (compared facts 0.38 s) | <span style="color:green">better</span> |
| A warm one-file check, whole refresh (a statement added to a body) | 2.55-2.7 s | 2.33-2.51 s | <span style="color:green">better</span> |
| Compared facts in that refresh | 0.50 s | 0.38-0.42 s | <span style="color:green">better</span> |
| Handed-down parameters in it | 0.14 s | 0.077 s | <span style="color:green">better</span> |
| The rules in it (`GraphBuild._check`) | 0.31 s | 0.22-0.25 s | <span style="color:green">better</span> |
| Graph load at start (`open_saved`) | 2.64-2.9 s | 2.3-2.55 s | <span style="color:green">better</span> |
| `check_one_file` heavy, run alone | 6 of 6 (the lead's 6.64 s run at d30405ea2 was the machine's load) | 6 of 6 | <span style="color:goldenrod">the same</span> |
| `graph_load` heavy, `graph_worker` heavy (41), `graph_incremental` heavy (18) | pass | pass | <span style="color:goldenrod">the same</span> |
| Differences from a whole read after nine edits and put-backs (`roundtrip3`, all facts and violations) | 0 | 0 | <span style="color:goldenrod">the same</span> |

- `KeptByNode` (kept_reads.py) keeps what a part read of each operation by the operation object, with the objects it was
  read from; the Clean Engineering reading holds one for each part (`kept_by_node`). `HandedDownParameters` keeps each
  operation's hand-ons, checked against the same body text and callee objects, and its parameter names, so a refresh
  works out again only the operations it read again and those whose calls lead to one of them.
- `Node.set_fact` leaves a node holding an equal fact, as another object of the same type, as it is: a refresh set most
  facts it walks to what they held (the TDD overlay's tiers and resources of every spec and story, the compared facts
  of every operation), and each was noted for the reach and counted as a change.
- A start's warm says it warms (`BuildTask.warms`, sent with the order, `GraphBuild.warming`), and the compared facts
  then run every part, so the first body edit after a start finds every part's answers kept.
- `keep-operations-small-focused` counts a body's statements once for its text; the read of the imports outside the
  scope asks once per folder whether the graph holds it.
- A restore counts its nodes as one change to the graph, a node made holds its name as given, a saved edge record's
  type is shared by every record of its kind, and `EdgeIndex._added` looks each index up once.

Where a warm one-file refresh goes now (2.33 s against 300 ms, unprofiled): Clean Engineering's call links 0.53 s, the
compared facts 0.38-0.42 s (body copies 0.13 s, handed-down parameters 0.08 s, same bodies 0.05 s, dependencies to own
0.05 s), the code read 0.28-0.30 s (most of it `PythonOperation.measure` walking each function's syntax tree several
times), the rules 0.22-0.25 s (`RuleReach._moved` still walks every node), writing the checked files 0.19-0.20 s
(`SavedFiles.survey` asks every node whether it holds a violation over all), the measures 0.16-0.2 s (lizard and radon
on the file itself), the TDD overlay 0.13-0.17 s (`CodeReach.carries`, `HeavyExamples` over every observation),
dropping the file's nodes 0.08 s. Graph load: decoding the saved file and making the saved graph about 1.3 s, the
edges about 0.6 s (400,000 made twice, once as the saved record and once on the graph), the nodes 0.35 s.

## Robot 10: validate, a node edit's drawings, budget specs (2026-12-12, card 2f5349326f11)

Measured on a copy of this repository (C:/g2f5, the code imported from the main checkout), the server's graph opened
from its saved file, each run its own CDD home. The plan's budgets are in brackets.

| What was timed | Before | After | Change |
|---|---|---|---|
| Validate of the story map fidelity, graph true (2 s) | 4.95 s | 0.66 s | <span style="color:green">better</span> |
| Validate of the scenarios fidelity, graph true (2 s) | 5.54 s | 0.52 s | <span style="color:green">better</span> |
| Validate of the Clean Engineering code fidelity, graph true (2 s) | 6.59 s | 1.29 s | <span style="color:green">better</span> |
| Each validate report's length | 2.4-3.5 million characters | the same, character for character | <span style="color:goldenrod">the same</span> |
| A story's rename on the story map, every format written, after the first (100 ms) | 2.55-3.6 s | 1.47-1.7 s | <span style="color:green">better</span> |
| A step's rename in a scenarios file, every format written (100 ms) | 270-650 ms | 257-343 ms | <span style="color:goldenrod">about the same</span> |
| The story map, thin slice and their four drawings after four renames | | the same as before the change, file by file | <span style="color:goldenrod">the same</span> |
| The CDD architecture overlay's read, in a one-file refresh (100 ms) | 0.12-0.13 s | not changed | <span style="color:goldenrod">the same</span> |
| The TDD overlay's read, in a one-file refresh (100 ms) | 0.17-0.19 s | not changed | <span style="color:goldenrod">the same</span> |

- 91bc7666f: a validate of the session's graph reads the checked practices of the graph the server holds
  (`GraphReads.read_held`, `SavedGraph.from_graph(practices=...)`) instead of writing the saved file and parsing its
  222 MB back; a report resolves each file its hits name once, not once for each hit (`ReportText._linked`).
- 55a1a8305: a drawing's render before a node edit, made only for its cell ids, takes the ids of the last render of that
  drawing while the graph has counted no change since (`RendersKept`, keyed by `build.revision` and the Change Log's
  `last_position`). A story's rename rendered each of its four drawings twice, before and after.
- 8f278d8a8: an edit's writes in its other formats hold the graph still, counting its changes
  (`HeldStill.held(changes)`), so the four drawings are drawn from one story map made from the graph, not one each.
- c034b8d79: `harness/graph/story_map_budgets_heavy_spec.py` holds validate of one fidelity to the plan's 2 s, and a
  story's and a step's rename to their measured times with a margin (2.8 s, 0.3 s), on a throwaway project holding
  this repository's story map, thin slice and scenarios files. The plan's 100 ms is not held yet, so those two budgets
  say where the edit stands, and should come down as the edit does. No overlay-refresh budget spec is written yet.

Where a story's rename goes now (1.5 s, profiled): the four renders after the edit 0.4 s each in the Stories practice's
own code (`diagram_story_map`, the drawio and whiteboard `nodes.render`/`save_thin_slice`: the Reading and Board
robots' code); `OpenedStoryMap._shown_as_held` makes the story map from the graph again twice an edit (0.45 s each,
from `OpenedModel._save_on_own_lines`); `LinksFollowed.saved_with` 0.3 s. A step's rename: `NodeLines._moved` walks
every node of every practice on the file's root to move their lines (0.15 s), `LinksFollowed._nodes_linking` 0.3 s,
`Graph._by_path` gathered again after each edit.

## Robot 11: node edits, a story's and a step's rename (2026-12-12, card 2f5349326f11)

Measured on the copy of this repository (C:/g2f5, the code imported from the main checkout), session `perf`, each run
its own CDD home; every edit's story map, thin slice and four drawings compared file by file with a run before the
change, the same over four renames. The machine was loaded: one edit in three took 0.7-0.8 s longer than the others, a
full collection of the interpreter's heap. The plan's budgets are in brackets. Colours: <span style="color:green">green
is better</span>, <span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (b55d2ba6f) | After (f1d2a007e) | Change |
|---|---|---|---|
| A story's rename on the story map, every format written, after the first (100 ms) | 1.65-1.86 s | 1.07-1.2 s | <span style="color:green">better</span> |
| The same on the budget spec's throwaway project | 1.86 s | 0.82-0.86 s | <span style="color:green">better</span> |
| A step's rename in a scenarios file, every format written, after the first (100 ms) | 260-400 ms | 181-206 ms | <span style="color:green">better</span> |
| The same on the budget spec's throwaway project | 0.12 s | 0.11-0.14 s | <span style="color:goldenrod">about the same</span> |
| The story map made from the graph in a story's rename | 3 times, 140-150 ms each | 2 times | <span style="color:green">better</span> |
| Moving the lines of the nodes an edit's file holds (`NodeLines._moved`), each | 42-60 ms | 31 ms | <span style="color:green">better</span> |
| Finding the files that link a moved node (`LinksFollowed._nodes_linking`) in a step's rename | 46-138 ms | 0 ms (the rename moves no path) | <span style="color:green">better</span> |
| Budget spec: story rename, step rename | 2.8 s, 0.3 s | 1.3 s, 0.25 s | <span style="color:green">tighter</span> |
| Validate of the story map, the scenarios, the Clean Engineering code (2 s) | 0.66, 0.52, 1.29 s | 0.53, 0.47, 2.02 s | <span style="color:goldenrod">about the same; code at the budget on a loaded machine</span> |

- 67b1f8006: the renders after a story's rename searched every story for each card: the thin slice's columns by story
  name (`ThinSliceLayout._column_of_name`), the whiteboard thin slice's lane stories by name, a drawio lane's free place
  against every card drawn (`_TakenPlaces`, a grid of squares), an actor's story against every story
  (`_StoriesInColumns`), a cell's keyed parent against every key (`_longest_keyed_above`); and the map shown after the
  edit is kept for the drawings while the graph counts no change (`keep_models_held_still` in
  `_written_in_other_formats`, `OpenedStoryMap._held_as_shown`).
- f3a9216f7: `NodeLines._moved` asks each node only what can move it, and the practice's own lines only of a practice
  that keeps some (`PracticeReading.moves_lines_of_its_own`); `LinksFollowed._nodes_linking` walks no link when the
  edit moves no path and works each linked node's path out once; `GraphStoryMap._holds` asks by set and prefix.
- f1d2a007e: the budget heavy spec tightened to the new times with a margin.

Validate's answer to a chat: 48-61 thousand characters for the story map and the scenarios, but 2.43 million characters
(about 7,300 violations named) for the Clean Engineering code. Serialising it takes 6 ms; the cost is the chat receiving
2.4 MB, more than a chat's context holds. Proposed, not made (it changes what validate answers, so it waits for the lead):
answer the counts per rule and per file, with the whole report written to its file, which the answer names.

Where a story's rename goes now (1.07 s): the story map made from the graph twice, about 150 ms each (on the call's load
and after the edit); the four drawings rendered whole after the edit, about 70 ms each, and written onto the drawings,
75 ms; `NodeLines._moved` twice, 30 ms each; `LinksFollowed` 70 ms. A step's rename (185 ms): `NodeLines._moved` twice
(30 ms each, a walk of every node of every practice), the scenarios file's map made three times (27 ms each, a walk of
every Stories node), the story test in code written, 55 ms. Reaching 100 ms needs the story map kept and changed in place
by each edit rather than made again, a drawing's cells of the edited nodes written alone rather than the drawing rendered
whole, and an index of each file's nodes kept as nodes are held, let go of and placed, so a line move and a map of one
file walk only that file's nodes. The TDD overlay's read on the whole graph, warm, is 250-263 ms (its scan of the working
copy 92 ms of it, profiled); the CDD architecture overlay's read is a scan of the working copy and a stat of each of its
2,185 code files, 100-160 ms.

Overlays after one file changes (a comment added to a code file and taken out again, on the copy of this repository,
warm, in process), after 71b22d767 and 84dc696c7:

| What was timed (plan: 100 ms) | Before | After | Change |
|---|---|---|---|
| CDD architecture overlay's read | 97-115 ms | 9-13 ms | <span style="color:green">better, under the budget</span> |
| TDD overlay's read | 127-179 ms | 95-105 ms | <span style="color:green">better, at the budget</span> |

- 71b22d767: the CDD architecture overlay lists the working copy from the scan kept from the last read (*KeptScans*)
  and asks only the files a refresh names whether they changed (`ParsedFiles.of`, `asked`).
- 84dc696c7: the TDD overlay keeps each code file's registry names and reads again only the files a refresh names
  (`_RegisteredNames`), walks each describe once for the subjects of its observations, and keeps each file's tier.
- What is left of the TDD overlay's read: which spec examples a heavy spec also runs, over every observation (about a
  quarter), whether the answers about what code the ways reach move to the nodes read again (about a fifth), and the
  tier and stand-ins of each story and spec (about a fifth).
- No overlay budget heavy spec yet: a refresh of a file whose text has not changed reads no overlay, so the spec needs
  a file it may change, and this repository's checkout is shared. A scratch worktree holding a whole graph is the
  honest place for it, at the cost of a whole read (minutes) on each run; the lead decides.

## Robot 12: validate's answer, an overlay budget spec, a story's and a step's rename (2026-12-12, card 2f5349326f11)

Measured as robot 11 measured: the copy of this repository (C:/g2f5), session `perf`, each run its own CDD home; every
edit's story map, thin slice and four drawings, and for step renames each scenarios file and story test, compared file
by file with a run before the change, the same each time. The machine was loaded all afternoon, so each range is the
edits after the first of one run. The plan's budgets are in brackets. Colours: <span style="color:green">green is
better</span>, <span style="color:goldenrod">amber about the same</span>, <span style="color:red">red worse</span>.

| What was timed | Before (31b44217b) | After (06520539e) | Change |
|---|---|---|---|
| A story's rename on the story map, every format written, after the first (100 ms) | 1.23-1.4 s | 0.83-0.99 s | <span style="color:green">better</span> |
| The same on the budget spec's throwaway project | 0.82-0.86 s | 0.66-0.68 s | <span style="color:green">better</span> |
| A step's rename in a scenarios file, every format written, after the first (100 ms) | 181-206 ms | 119-210 ms, most 120-160 ms | <span style="color:green">better</span> |
| The same on the budget spec's throwaway project | 0.11-0.14 s | 0.083-0.097 s | <span style="color:green">better, under the budget</span> |
| The story map made from the graph in a story's rename | 2 times, 100-220 ms each | once, 86-146 ms | <span style="color:green">better</span> |
| The links of a story map (`GraphStoryLinks`), each map | 84 ms | 11-13 ms | <span style="color:green">better</span> |
| Moving the lines of the nodes a rename's file holds (`NodeLines._moved`), each | 40-50 ms | 1-2 ms | <span style="color:green">better</span> |
| The whiteboard thin slice drawn after a story's rename | 134 ms | 75-106 ms | <span style="color:green">better</span> |
| Validate's answer to the chat for the Clean Engineering code (6,657 hits) | 2.43 million characters | 105 thousand characters | <span style="color:green">better</span> |
| Validate of the story map, the scenarios, the Clean Engineering code (2 s) | 0.53, 0.47, 2.02 s | 0.48-0.64, 0.44, 1.23-1.25 s | <span style="color:goldenrod">about the same</span> |
| An overlay's read after one code file changes, on the overlay spec's project (100 ms) | no spec | 1 ms and 5 ms, budget 50 ms | <span style="color:green">held by a spec</span> |
| Budget spec: story rename, step rename | 1.3 s, 0.25 s | 1.0 s, 0.2 s | <span style="color:green">tighter</span> |

- 197be55f3: validate answers the judge how many hits each rule and each file holds (the fifty files with most), and
  the first fifty hits in full under their rules, violations first, each rule counting the rest; the saved report keeps
  every hit and the answer names it at its end (`ReportText.for_judge`). The validate and satisfy guidance say where the
  rest are; their installed copies change at the next install.
- cb7ab2db4: `harness/graph/overlay_refresh_budgets_heavy_spec.py` builds a throwaway project of a few code files with
  their specs, module cards and config, reads it with the CDD architecture and TDD overlays, changes one code file and
  refreshes it alone, and holds each overlay's read to 50 ms. It runs in about a second.
- 53b7dfc57: a story map an edit saved is kept for the next call that opens its file while the graph changes in nothing
  (`MapsKeptAfterEdits`, taken out by that call and kept again only by a save), and a map's links look up each screen's
  prototype once. Also fixed: story files moved in the graph dropped their nodes by id (`AttributeError: 'int' object has
  no attribute 'node_id'`, since c5ba287b4).
- f298717fa: lines written over by as many lines, as a rename writes a heading or a step, move no node, so
  `NodeLines._moved` reads again only each practice's node of the file instead of walking every node of every practice.
- 998a7e776: the keys a render gathers keep every key given so far in a set, so `DrawnPaths.drawn` no longer makes a set
  of every key for each of the thin slice's 2,100 lane cards.
- 06520539e: the budget heavy spec tightened to the new times with a margin.

The garbage collector, measured and left as it is: with the graph frozen after its load, two or three full collections
still run in each story rename, 130-225 ms, walking the 100,000-130,000 objects made since the load. Settling the
young objects after each edit (a collection, then `gc.freeze`) brings the answer 100-200 ms sooner, but the settle takes
85-130 ms itself, so every format is written in the same time, and each settle freezes another 44,000-60,000 objects
that stay held until the next whole settle. Raising the collector's first threshold to 10,000 stops the full collections
inside an edit and gave 630-750 ms, but it applies to the whole server, so it waits for a decision. Without either, the
objects held stay at 100,000-130,000 across edits, so nothing leaks. The cost is the objects an edit makes; making fewer
of them is the fix.

Where a story's rename goes now (0.83-0.99 s on the loaded machine): saving the rename on the story map and the thin
slice in markdown (`LinksFollowed.saved_with`) 240-310 ms, of which the thin slice's drawings 190-290 ms; the story map
made from the graph once, 86-146 ms; the four drawings rendered whole after the edit and written onto the drawings,
330-380 ms, each render copying the whole map (`StoryMap.copy_of`, about 20 ms each) and gathering every cell's key;
writing the lines on the markdown 90-110 ms. Next, by gain:

1. Draw only the edited nodes' cells in each drawing rather than rendering it whole (330-380 ms), and render the thin
   slice's drawings once per edit rather than in the save and again after it.
2. An index of each file's nodes kept as nodes are held, let go of and placed, so an edit that adds or takes out lines,
   such as a new step, walks only that file's nodes (40-50 ms twice an edit now; a rename no longer walks any). It covers
   the nodes read from the file, the nodes whose places name it, and the headings a story keeps in it.
3. Fewer objects made per edit (the copy of the map for each render, the keys gathered for each cell), which also cuts
   the full collections above.
4. Then warm one-file refresh by gain, as the plan lists it.

## Robot 13: a node edit touches only what it changed (2026-12-12, card 2f5349326f11)

Measured on a copy of this repository (C:/g2f5, the code imported from the main checkout), the server's graph opened
from its saved file, the server's collection threshold of 10,000, every format written. The plan's budget is in brackets.

| What was timed | Before | After | Change |
|---|---|---|---|
| A story renamed (100 ms) | 658-767 ms | 131-228 ms, most 170-190 ms | <span style="color:green">better</span>, over the budget |
| A step renamed (100 ms) | 119-210 ms | 41-75 ms | <span style="color:green">better</span>, within the budget |
| A step added or removed (100 ms) | 180-280 ms | 40-60 ms | <span style="color:green">better</span>, within the budget |
| A story added or removed (100 ms) | 586-863 ms | 488-775 ms, one of 944 ms | <span style="color:green">slightly better</span>, over the budget |
| An epic or sub-epic renamed (100 ms) | 807-1,066 ms | 327-521 ms | <span style="color:green">better</span>, over the budget |
| The first edit after a load (2 s) | 1.0-1.2 s | 0.2-1.3 s | <span style="color:goldenrod">about the same</span>, within the budget |
| A warm refresh of one file, in process (300 ms) | 2.3-2.5 s | 2.3-2.5 s | <span style="color:goldenrod">the same</span>, over the budget: not worked on |
| Graph load from its saved file, in a script (3 s) | 3.8-4.2 s | 3.8-4.0 s | <span style="color:goldenrod">the same</span>, over the budget: not worked on |
| Process memory over 24 edits | 869-880 MB | 871-900 MB | <span style="color:goldenrod">about the same</span> |

One edit soon after a load can still take about 1.2 s: one full garbage collection falls in it, and what sets it off is
not worked out. It fell in a story's and an epic's first rename, and once in the second step added.

- e7cebec89: the server collects its young objects at 10,000, as decided.
- f67cdcdb4: a rename draws only the part of each drawing that holds the renamed node.
- b70cadf47: a rename answers the map it was made on, its paths and links taken from the graph.
- 927f20b56: nodes by path (*NodesByPath*) look again only at the nodes an edit changed.
- 3a81b0cc5: nodes by file (*NodesByFile*), so an edit that moves lines no longer walks all 98,000 nodes.
- f82f6db92: a map made from the graph asks only the nodes that name its files; the schema answers a field's type once.
- 031d97806: the budget heavy spec holds a story's rename to 0.45 s (was 1.0 s), a step's to 0.1 s (was 0.2 s), and a
  step added to 0.1 s (new).

Tried and left out: an encoder of our own for a whiteboard's indented JSON. It wrote the same text but is not needed:
outside the profiler Python's own takes 3-5 ms a board, and ours took 9-15 ms.

Next, by gain:

1. A story added or removed: every drawing is still rendered whole, and the map is made from the graph again. In a
   profile, which inflates the times, the renders are about 590 ms of it and the map about 255 ms.
2. A story's and an epic's rename: what is left is drawing the thin slice and writing over the kept drawings.
3. The warm refresh of one file, 2.3 s unprofiled. The timings listed under an earlier robot above still describe it.
   Walking every node to forget the file's nodes (`forget_files`, 42-45 ms) and to survey the save (`SavedFiles.survey`,
   59-61 ms) could ask *NodesByFile* instead, about 0.1 s together. The rest is the call links, the compared facts, the
   code read, the rules and the measures, so 300 ms needs each of those kept between refreshes.
4. Graph load: decoding the saved file, and the edges made twice.

## Robot 14: a warm refresh and a check work out only what the change touched, a story's edits (2026-12-12, card 2f5349326f11)

Measured on a new copy of this repository: the copy at C:/g2f5 the robots before used was deleted in a disk clean-up, and
this one was made at d266b85be, with a fresh "before" timing at 7dce28cc7, the commit this robot started from. The edits
of a story were timed before at 2fd3993fe. The plan's budget is in brackets.

| What was timed | Before | After | Change |
|---|---|---|---|
| A warm refresh of a small file, in process (300 ms) | 1.70-1.85 s | 0.40-0.54 s | <span style="color:green">better</span>, over the budget |
| A check of one file through the graph's worker (300 ms) | 2.0-2.9 s | 0.58-0.66 s | <span style="color:green">better</span>, over the budget |
| The first check after a start | 6.7 s | 3.8-4.2 s | <span style="color:green">better</span> |
| A check of two files again | 4.0 s at worst | 0.98-1.3 s | <span style="color:green">better</span> |
| A refresh after the four map drawings changed | 68-98 s | 0.66-0.77 s | <span style="color:green">better</span> |
| The story map edited by hand, then read | 75-91 s | 20-23 s | <span style="color:green">better</span>, still long |
| A story taken off the map (100 ms) | 0.77-0.83 s | 0.12-0.18 s | <span style="color:green">better</span>, over the budget |
| A story added (100 ms) | 0.76-0.86 s | 0.39-0.58 s | <span style="color:green">better</span>, over the budget |
| A story given another actor or kind (100 ms) | 23-25 s | 0.35-0.57 s | <span style="color:green">better</span>, over the budget |
| A story renamed (100 ms) | 139-232 ms | 135-198 ms, one of 417 ms | <span style="color:goldenrod">about the same</span>, over the budget |
| A step renamed, added or removed (100 ms) | 51-61 ms | 47-62 ms | <span style="color:goldenrod">about the same</span>, within the budget |
| Graph load from its saved file (3 s) | 2.45-2.66 s | 2.45-2.66 s | <span style="color:goldenrod">the same</span>, within the budget |

The first edit of each kind after a load took 1.1 to 1.5 s, within its budget of 2 s.

The graph load did not slow down. The 3.8 to 4.0 s listed under Robot 13 is the whole first call of a session, which also
lists and checks about 3,245 files; the load of the saved file inside it takes 2.45 to 2.66 s, at 87d9421fd and at
7dce28cc7.

- 10448fabe, d266b85be, 6d34825d9, 92c1eab8e: compared bodies, names and members kept by node (*NodesTouched*,
  *KeptOperations*, *NamedNodes*, *MemberNames*). *KeptByNode*, described under an earlier robot above, is gone.
- d7a843240: a folder's other files are read for their documentation alone on its first check; a start warms Clean
  Engineering's caches with production code only.
- 422761397: the worker answers from what the refresh touched (*AnsweredGraph*), not by comparing two whole graphs.
- a1f60d517: edges by kind, places, checked texts, model documents and violations kept between refreshes.
- 2fd3993fe: a refresh that adds a comment runs no comparison of the code; a body changed in one class records the
  dependencies of that class alone.
- 140ae4006: a drawing that stands as its last render wrote it is not drawn again; the cells of a node to be removed are
  found from the part of the map that holds it; the map edited is the one answered after an addition or a removal; a
  story's actor or kind is given to its node.
- 6f9de07c3: a drawing read back in 24-28 ms, from 36-48 ms.
- Budget specs: a timed check 3.5 to 1.2 s, the first check 5.5 to 5.0 s; new, a story added or given another actor 0.8 s
  and a story taken off 0.35 s.

Next, by gain:

1. The story map edited by hand, 20 to 23 s: every story and scenario of it is read again.
2. A story added, moved or given another actor draws both drawings of the story map whole: about 300 ms. What is needed is
   a render that writes only the top epic the edit is in, at the places the whole map gives it, and reads back that epic
   alone. A story or an epic moved takes about 1 s and also makes the map from the graph again.
3. The check of one file: the practices' reads are about 400 ms of it. The largest parts left are the compared facts, the
   code measures (a look on disk at 909 files for copied blocks), and the TDD overlay (a look on disk at 1,279 test
   files); each could take the names of the files a refresh read in place of looking at every file.

## Robot 16: the story map edited by hand, the map alone (2026-12-13, card 2f5349326f11), handed off unfinished

Measured on C:/g2f5 at main (a41e8d7df), its graph built again from main's code (167 s). Nothing committed yet.

| What was timed | Now | Prototype | Change |
|---|---|---|---|
| A description added to a story by hand on the story map, then read | 22.9 s | 8.2-8.6 s | <span style="color:green">better</span>, not yet right |
| The same edit put back | 19.9 s | 5.3-5.7 s | <span style="color:green">better</span>, not yet right |
| Working set over that edit | 1,038 to 1,338 MB, peak 1,352 MB | 1,038 to 1,270 MB, peak 1,298 MB | <span style="color:green">better</span> |

Why it is slow: the refresh names only the map and its thin slice, but the Stories read takes every story file the graph
holds with them (`_with_the_maps_story_files`), 158 story tests and every scenarios file, and every scenario loses its
edge from the dropped story, so all 8,016 steps are linked again.

The prototype (a refresh of the map alone: the map read by itself, the map nodes' edges carried to the nodes read again,
the facts their parts give copied over) is described step by step on the card's first step. It still loses 1,252
conforms-to-schema findings of the whole build, which must be settled before it ships.

## Robot 18: the story map edited by hand, the rest of it; a story test edited by hand (2026-12-13, card 2f5349326f11)

Measured on C:/g2f5 at main 6d1e7c1e7, its graph built again from that code (208 s), with each fix applied to the clone.
Times are of one run each, the machine shared with other robots, so they move by about half a second.

| What was timed | Before | After | Change |
|---|---|---|---|
| A description added to a story by hand on the story map, then read (first refresh after the graph is opened) | 8.9-9.2 s | 4.6-4.9 s | <span style="color:green">better</span> |
| The same edit put back | 4.8-5.0 s | 2.0-2.3 s | <span style="color:green">better</span> |
| Working set over that edit | 904 to 1,008 MB | 899 to about 1,000 MB | <span style="color:gray">about the same</span> |
| A step of a story test reworded by hand (`view_story_map_story.test.md`), then read | 86 s (69-84 s in the worker, lead) | not fixed yet | <span style="color:red">far over</span> |
| The same edit put back | 78 s | not fixed yet | <span style="color:red">far over</span> |
| Working set over the story test edit | 898 to 1,584 MB, put back to 1,794 MB, peak 1,822 MB | not measured again | <span style="color:red">worse with each edit</span>, retention to measure without gc.freeze |

What each fix took away from the story map edit, each committed with its spec and pushed:

| Commit | What it stops | Time it took (profiled) |
|---|---|---|
| c5f565801 | The person-stories rule worked out the people the product serves once for each scenario of a person's story; now once for a run of the rules | 2.4 s |
| 49aef4a91 | A dropped document's links to kept nodes marked their files as having lost an edge, so the map's 175 links linked again every step of 108 story files; the refreshed file draws its links again | about 3 s |
| c9af72dc2 | The TDD overlay worked out every test's reach again when Clean Engineering read nothing again, and always on the first refresh after a start | 1.1 s |
| ef073033c | The CDD architecture overlay parsed all 2,250 code files on the first refresh after a start; a refresh now reads only the files it names and each practice's module | 1.3 s |
| 04573a3f4 | Every refresh linked every step to the examples it observes, 15,926 lookups; now only the steps read again, those whose file lost an edge, and the Thens of those Givens | about 1 s |

Compared with the graph before the edit, the edit and its putting back leave 78 records different, the same 78 with
these changes and without them: Clean Engineering violation texts and the sections of `stories.md`. They come from the
saved graph, not from these changes; to look at separately.

Why a story test edited by hand takes 86 s: `StoriesReadAgain.files_with` reads every story file again when a story the
file writes is not on the story map, and the four stories of `view_story_map_story.test.md` are held only by that file,
under an epic the condensed map holds. Every Stories node is then read anew, so the refresh counts as whole: every step
is linked to the code again (18.6 s profiled), every step is checked (`scenarios.py` `_class_keys`, 20 s), BDD links
every spec again (50 s), Clean Engineering reads again (31 s), and `story_map_of` puts the whole map together (26.8 s).
Next: let the refresh read such a file alone, its stories put back under the epic the map holds, then profile what is
left.

Added to the plan table's paths: the story test edited by hand (above); and, from the Fixes robot (f72dd7615), a fresh
read of a 3-file project makes about 110 `Path.resolve` calls (`graph.py` `_root` 26 calls, about 5 ms; `ContextConfig`
14 calls, about 3 ms): a shared resolve cache would take most of them, which keeps a node edit near its 100 ms budget.

## Robot 19: a story test edited by hand; the first check after a start (2026-12-13, card 2f5349326f11)

Measured on C:/g2f5 at main d951e382f with each change copied in, its graph built again from that code (194 s; 152 s
with a manifest for the check). Times are of one run each on a machine shared with other robots.

| What was timed | Before | After | Change |
|---|---|---|---|
| A scenario of `view_story_map_story.test.md` reworded by hand, then read (first refresh after the graph is opened) | 86 s | 2.8-3.1 s | <span style="color:green">far better</span>, over the 300 ms budget |
| The same edit put back | 78 s | 0.6-0.8 s | <span style="color:green">far better</span>, over the budget |
| The same edit again, warm | not measured | 0.75-0.9 s | over the budget |
| Working set over the edit | 898 to 1,584 MB, peak 1,822 MB | 1,039 to 1,204 MB, peak 1,218 MB | <span style="color:green">better</span> |
| The first check after a start, as `check_one_file_heavy_spec` does it (5 s) | 6.05 s in the lead's run | 2.7-2.8 s, three runs | <span style="color:green">within the budget</span> |
| The same, with the explorer trees placed in the background beside the warm | not measured | 3.1 s | within the budget |
| The worker's warm after a start (60 s) | 27-29 s, about 34 s in the server | 21-22 s alone, 25 s with the trees placed beside it | within the budget |
| A check of one file after the first (1.2 s) | not measured | 0.5-0.55 s | within the budget |

Why the story test took 86 s: the file's four stories are on no story map. They are held under no epic, by the file
alone, so `StoriesReadAgain.files_with` refused to read the file by itself and every story file was read again, which
counts as a whole read. What each change took away, each pushed with its spec:

| Commit | What it stops | Time it took (profiled) |
|---|---|---|
| 836b1e340 | A refresh of a scenarios file whose stories no map holds read every story file again; now it reads that file, and keeps its stories under no epic as a whole read keeps them (`_unplaced_from`, `write_stories_read_again`) | about 80 s |
| 836b1e340 | Reading the map for a refresh of some stories gave every story the scenarios of all 160 scenarios files; now only those of the files read (`MarkdownStoryMap.with_scenarios_of`) | 3 s |
| 836b1e340 | A step's graph id asked the graph for its scenario through `parent`, which placed every practice's explorer tree; now it reads the parents the map read gave it (`Step._held_in`) | 4 s |
| 1e59f0866 | The files Stories' nodes name were each resolved on every refresh of a story file, 667 resolves | about 50 ms |

Compared with the graph before the edit, the edit leaves only the renamed scenario's 17 records different in Stories,
and putting it back leaves only Clean Engineering violation texts different, the kind robot 18 found before these changes.

What is left of the first refresh's 3 s is cold work any first refresh after opening the graph does: the code-use checks
(1.0-1.2 s) and the TDD overlay (0.6 s) work out what the ways of reaching code reach, kept after that. Of a warm 0.8 s
the parts are spread thin: `_parts_by_story` walks every Stories node to find which files a story's parts were read from
(about 0.08 s), the term links, the schema check, the UX reading and the recording each about 0.05 s.

The first check after a start is under its budget on a clean copy, with or without the trees placed beside the warm:
f817cdf19 is not on the spec's path, which holds no session graph and takes the worker's answer without placing a tree.
What f817cdf19 did change is the server's warm: `SessionGraph._warmed` places every tree (6.2-6.4 s) before it warms the
worker, on the same thread, which is the 34 s against 27-29 s. The worker warm mostly waits on the worker process, so
the two could overlap, once the trees' lock is held against the main graph taking each answer.

`Path.resolve` in `graph.py` `_root`: 23 calls, about 5 ms profiled in a warm refresh of a story file; not worth a cache.

Next, by gain:

1. A story added, moved or given another actor draws both drawings of the story map whole (Robot 14's item 2).
2. The server's warm: overlap the explorer trees' placement with the worker's warm (space/session).
3. The first refresh after opening the graph: the code-use checks and the TDD overlay worked out cold, about 1.6 s;
   the start's warm could fill them.

## Done: the server's warm places the explorer trees beside the worker's warm (a0a61c059, card b14fc4051d25)

Measured on a local clone of main at a0a61c059, its own saved graph (232 MB), its own CDD_HOME, a chat checked in with
the session open, two runs each. "Before" is f817cdf19's order (trees placed, then the worker warmed, on one thread).
Colours: <span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>.

| What was timed | Before (f817cdf19) | After (a0a61c059) | Change |
|---|---|---|---|
| The whole warm, from the start of the restore to its end | 37.3-37.9 s | 32.5-32.8 s | <span style="color:green">better</span> |
| The warm after the graph is current (restore 8.3-8.5 s) | 29.0-29.6 s | 24.1-24.3 s | <span style="color:green">better, under 27-29 s</span> |
| Placing every explorer tree | 5.6-5.8 s, before the worker warm | 6.2-6.5 s, beside it | <span style="color:goldenrod">about the same</span>, now off the warm's path |
| The worker's warm | 23.4-23.8 s | 24.1-24.3 s with the trees placed beside it | <span style="color:goldenrod">about the same</span> |

- `SessionGraph._warmed` starts the worker's warm (`_worker_warmed`) on a thread of its own once the graph is current,
  places the trees within the background's turn meanwhile, and joins the worker's warm before the warm read ends.
- `GraphPractices.take` and `hold` hold the trees' lock throughout, so no tree is placed from nodes half changed while
  the graph takes a worker's answer; a call reading a node's place meanwhile waits, counted as waiting.

## Robot 20: node edits draw only the top epic they are in; a change keeps only the cells it draws again (2026-12-13, card 2f5349326f11)

Measured on a throwaway copy of this repository's story map, thin slice and every scenarios file, every format chosen,
as `story_map_budgets_heavy_spec` builds it, through the node tools as a chat calls them; each time is the whole call,
three or four runs after a warm-up, on a machine shared with other robots. Memory is the process's private bytes after
cycles of ten edits that leave the map as it was (a story renamed and back, added, given another actor and kind, moved
and back, taken off, the top epic renamed and back), run once with `gc.collect()` after each cycle and no freeze, and
once frozen as the server is. Colours: <span style="color:green">green is better</span>,
<span style="color:goldenrod">amber about the same</span>.

| What was timed | Before | After | Change |
|---|---|---|---|
| A story given another actor | 330-400 ms | 190-230 ms | <span style="color:green">better</span>, over the 100 ms budget |
| A story given another kind | 380 ms | 200-230 ms | <span style="color:green">better</span>, over the budget |
| A story added (after a removal) | 420-440 ms | 200-245 ms | <span style="color:green">better</span>, over the budget |
| A story moved among the stories beside it | 790 ms | 235-300 ms | <span style="color:green">better</span>, over the budget |
| A story renamed | 142 ms (the edit alone) | 125-140 ms (the whole call) | <span style="color:green">better</span>, over the budget |
| A story taken off | 140-170 ms | 115-140 ms | <span style="color:green">better</span>, over the budget |
| A top epic renamed | 200-210 ms | 155-180 ms | <span style="color:green">better</span>, over the budget |
| Memory kept by ten edits, no freeze | 3.5 MB more each cycle, and each cycle slower (3.1 to 3.9 s) | 0.5 MB more each cycle, no slower (2.9-3.2 s) | <span style="color:green">better</span> |
| The largest change in the Change Log | 0.4-1 MB (a rename or removal, every drawing cell) | 9 KB a story's rename, 45 KB a top epic's | <span style="color:green">far better</span> |
| Working set, frozen as the server is | not measured | 265 to 300 MB over six cycles, peak 310 MB, rising and falling | <span style="color:goldenrod">collected late, not kept</span> |

What each change does, each pushed with its specs:

| Commit | What it stops | Time or memory it took |
|---|---|---|
| 7e2cbac10 | An edit inside one top epic drew the whole story map in each drawing; now that epic is drawn alone and its cells put in where the last render drew them, while they stand clear of the epics beside them, else the whole map as before (`DrawnAgain._part_drawn_alone`, `PracticeFormats.part_drawn_alone`, `EpicDrawnAlone`) | 110 ms drawio and 85 ms whiteboard per edit |
| 7e2cbac10 | The epic drawn alone was copied with every scenario of the map; now from a copy holding only what a drawing shows (`DrawnMap.shown`) | 50-90 ms per edit |
| 7e2cbac10 | A removal wrote the drawings without keeping their last renders, so the next edit drew the whole map; now it keeps them (`RendersKept.taken_out`) | the whole render after each removal |
| 7e2cbac10 | A move among the stories beside it made the map from the graph again; now the map takes the move in place (`EditKind.MOVE`) | 85-90 ms per move |
| 15e05a173 | A rename's change kept every cell of the story map's and thin slice's drawings, and a removal every cell of the thin slice; now a story map node keeps the cells drawn for it or under it and those drawn for no node (`PersistentNode.drawn_before_kept`, `DrawnBefore.of_its_edit`); an increment, and every other practice, keep every cell, since their ids may name a node their keys do not | 0.4-1 MB in memory and in the log per rename or removal, until the graph is saved |
| 83151ffb4 | `story_map_budgets_heavy_spec` holds each change in the Change Log under 150 KB, and its budgets tightened: a story's rename 0.35 s, added or given another actor or kind 0.5 s, moved 0.6 s, a top epic's rename 0.45 s | |

Left, by gain:

1. A move's tool loads the story map twice in one call, for the story and for the story it moves before; the second
   load makes the map from the graph again (85-90 ms), since the map kept after the last edit is taken by the first.
2. Each edit still saves its own format in 50-150 ms (an add 120-150 ms, a move 50-60 ms) and writes the other formats
   in 110-170 ms; the plan's 100 ms per edit is still two to three times away.
3. A frozen server collects an edit's garbage late (threshold 10,000): the working set rises 30-40 MB over a few dozen
   edits before falling. Not kept, but worth a budget if it grows.

## Robot 21: the hand edits' memory held by a heavy spec; a move loads its map once (2026-12-13, card 2f5349326f11)

Measured on a copy of this repository's files at HEAD (git archive without `.sessions` and the design canvas versions,
68 MB, 6 s), opened from a copy of the main session's saved graph (99,480 nodes) with each practice's root and the
manifest's project named as the copy, each edit read again in the process. Memory is private bytes after
`gc.collect()`, and the highest working set sampled every 5 ms while the refresh ran. Colours:
<span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>.

| What was timed | Robots 18 and 19 | Now | Change |
|---|---|---|---|
| The first edit after the graph is opened, a scenario of `view_story_map_story.test.md` reworded, read with its rules | 2.8-3.1 s, working set +165 MB, peak 1,218 MB | 5.0 s, +99-100 MB kept, +115 MB at most while it ran | <span style="color:green">memory better</span>, time worse here (see below) |
| The same edit read as the Story editor reads it (`read_changed_by_hand`, no rules) | not measured | 1.1 s, +21 MB | |
| Each edit after it, put back or edited again | put back +3 MB | 0 to 6 MB kept, 5 to 11 MB at most while it ran | <span style="color:goldenrod">about the same</span> |
| A description added to a story on the story map by hand, read as the Story editor reads it | 4.6-4.9 s with rules | 1.6-2.2 s, no rules; 2.3-2.4 s with rules | <span style="color:green">better</span> |
| Sixteen story map edits in a row | not measured | 13 MB kept between them, flat after the third | <span style="color:green">nothing piles up</span> |
| A story moved among the stories beside it | 256-325 ms | 183-262 ms | <span style="color:green">better</span> |

- 26037b461: `hand_edit_memory_heavy_spec` holds these: the first edit with its rules under 160 MB kept and 200 MB at
  most while it runs, each later edit under 20 MB kept and 60 MB at most, four rounds under 40 MB between them, a story
  map edit under 3.5 s and a story test's under 2 s. Nothing was over a budget at HEAD, so it could not be written red:
  the hand edits' memory was fixed by robots 18 and 19 before it.
- dbd1dffc9: a tool call loads the objects it names inside `ToolCall.loading_objects`, and `StoryMap.load` makes its map
  there once (`made_once_while_loading`), so a move's story and the story it goes before share one map; the second
  load made the map from the graph again, 85-90 ms. `story_map_budgets_heavy_spec`'s move budget is 0.5 s.

The first edit read with its rules took 5.0 s here against robot 19's 2.8-3.1 s on a clone with its own graph: most of
it is the TDD overlay (`graph_overlay.read`, about half the profiled time) and the code-use checks working out each
test's reach cold, robot 19's item 3. The start's warm could fill them.

## Reading 1-3: a hand edit reads again only what it changed (2026-12-13, card 3f1a7a65122c)

Measured on `C:\rd1`, a clone of this repository with its own graph and its own CDD home, each validate run in the
process with the cdd server's settings for the collector (`gc.set_threshold(10_000, ...)`), warm: the same edit made
three times, the first after a cold validate. Colours: <span style="color:green">green is better</span>.

| What was timed | Before the card | Now | Change |
|---|---|---|---|
| Validate of `switch_format_on_and_synch_it_story.test.md` after one step was reworded | 11.5-12 s | 1.6-1.9 s | <span style="color:green">better</span> |
| Files a refresh of that scenarios file reads again | 9 | 2 | <span style="color:green">better</span> |
| Validate of `tools/.context/tools-model.md` after one card was reworded by hand | 5.4-5.7 s | 1.3-1.5 s | <span style="color:green">better</span> |
| An add to a model document reworded by hand, with the graph.synch it asks for, on the slice of `read_again_budgets_heavy_spec` | 2.0 s | 0.6-0.7 s | <span style="color:green">better</span> |

- f3f83152a (Reading 1): a step read again from code just as it was takes the links it had (*StepLinksBefore*, the
  step's `link_read` digest; `RelinkedSteps.reaches_as_before`), and the compared facts are carried for a reworded
  scenarios step; 53c54c1f9 carries them for a model card reworded by hand too.
- aaf37832c (Reading 2): the `link_read` digest takes the story file's text as it is on disk now, from the kept code
  files, so a refresh equals a whole build again (`graph_incremental_heavy_spec` 18 of 18).
- 89f0af1d9 (Reading 2): a step reworded in one story's files reads again that story's files alone, not every story
  whose story test imports the same examples module.
- 0ef604394 (Reading 3): a model document reworded by hand reads again the code of only the classes whose card changed
  (*DocumentCards*, each joined class's `card_read` digest); the others keep their code's node, joined again at the
  card's place now. `PracticeNodes.holds_this` answers from the identities it holds, where catching up the nodes by file
  walked every node of a type for each node let go of, about a second. TermLinks finds a model document's nodes by the
  file, not by walking every node of the model, about 0.2 s. A refresh of the reworded model document equals a whole
  build, measures aside, for a card reworded, a line added moving every card below it, a member added and a card
  taken out (scratch comparison on the clone; `document_cards_spec` holds the same on a small project).
- `read_again_budgets_heavy_spec` holds the add after a hand edit under 1 s (red at 92b1ccf7c, 2.0 s) and the scenarios
  validate under 2 s on its slice.

What is left, by its share of the scenarios validate's 1.6-1.9 s: the Stories read of the two files (0.45-0.8 s), BDD's
read and links (0.22 s), Clean Engineering's (0.17-0.19 s), the links between documents (`DocumentLinks.link`, 0.16 s,
harness/graph), Stories' `read_with` (0.12 s), the TDD overlay (0.11 s, its `CodeUnderTest.record` no longer runs) and
the checks (0.09-0.13 s). Of the model document's 1.3-1.5 s, Clean Engineering's read is 0.32-0.35 s and writing the
checked files' saved texts after the build (`GraphBuild._finish`, `SavedGraph.from_read`, harness/graph) 0.23-0.28 s.
Without the server's collector settings the same validates vary by 0.3-0.5 s, a full collection of the graph landing
in a different read each time.

## Graph 0ac705f75cda: a check of one code file after a story's rename (2026-12-13)

Measured on a clone of this repository at its commit, with main's saved graph copied in, through a throwaway cdd server
(`drive_server.py`): a check of `harness/graph/node_lines.py` with one line added, a `story.rename` before each check.
The first rename on the clone and the check after it (88-99 s, 93-100 s) read 819 story files whose hash differs
between main's saved graph and the clone, a clone artifact, and are left out. Colours: <span style="color:green">green
is better</span>.

| What was timed | Before (7ad3eb299) | After (5e8e980f2) | Change |
|---|---|---|---|
| The check after a later story.rename | 19.8-19.9 s | 0.86-0.88 s, 1.98 s once | <span style="color:green">better</span> |
| The story.rename itself | 0.53-0.55 s | 0.45-0.55 s | <span style="color:grey">about the same</span> |
| The check with nothing changed | 0.27-0.28 s | 0.05-0.06 s | <span style="color:green">better</span> (c88c19d2c, 14489b43a) |
| Files the worker reads again for the check after a rename | node_lines.py, story-map.md, thin-slice.md | node_lines.py | <span style="color:green">better</span> |

- c88c19d2c: the check decides the edited file's fidelity from the nodes naming its lines, no *PracticeFiles* walk
  (0.46 s a check).
- 14489b43a: the check's checked graph holds the edited files' violations alone, not 4,045 nodes and 6,314 violations of
  other files (14.4 MB written and read back a check).
- 5e8e980f2: a refresh after node edits sends the kept worker the nodes the server's graph holds of the files those
  edits wrote, with every edge touching them (*EditedNodes*), not those files to read again; the worker takes the change
  between its own nodes of them and the sent ones, and leaves their rules to the catch-up. Reading the story map and
  thin slice again took the worker about 16 s (Stories' `read_working_copy` 11 s, Clean Engineering's 3.3 s, its
  compared facts 1.9 s, since a refresh naming a markdown file runs every compared fact).

What is left: once, with py-spy attached, the check after a rename took 18.6 s. A rename made while another build's
worker runs with the reads let go (here a put-off read of the clone's changed story files) is noted as changed meanwhile
(*ChangedMeanwhile*), and its files, story-map.md and thin-slice.md, are read again in a worker after that build
(`GraphBuild.read_again_after_build`), which still reads the Stories practice again. Of the worker's 1.1 s for a plain
check, Clean Engineering's compared facts (`ComparedFacts.record`) take about 0.36 s.

## Hand edits a9d45fb6a011: the story map and a story test edited by hand, read again (2026-12-13), handed off part way

Measured on a clone of this repository (`git clone --shared`, own `.sessions` and CDD_HOME) with main's saved graph,
in one process (`hand.py` in the robot's scratchpad): the Story editor's read (`GraphReads.read_changed_by_hand`, no
rules), and a check's read with its rules (`GraphReads.refreshed`), three or four rounds each, the machine shared with
other robots, so times move by 0.1-0.2 s. The edits are `hand_edit_memory_heavy_spec`'s: a description added under
Organise Context Into Guideline on the story map, and a scenario of `view_story_map_story.test.md` reworded. Colours:
<span style="color:green">green is better</span>, <span style="color:goldenrod">amber about the same</span>.

| What was timed | Before (2819fc683) | After (e3bc80ba2) | Change |
|---|---|---|---|
| A description added on the story map, read as the Story editor reads it | 1.1-1.6 s | 0.84-1.2 s | <span style="color:green">better</span>, over the 300 ms budget |
| The same, read with its rules (after the first) | 1.55-1.7 s | 1.42-1.5 s | <span style="color:green">better</span>, over the budget |
| The first story map edit with its rules after the graph is opened | 9.3 s | 9.7 s | <span style="color:goldenrod">about the same</span>, cold rules |
| A scenario of the story test reworded, read as the Story editor reads it | 0.48-0.55 s | 0.44-0.46 s (0.66 s first) | <span style="color:green">better</span>, over the budget |
| The same, read with its rules | 0.68-0.73 s | 0.65-0.68 s | <span style="color:goldenrod">about the same</span> |

What each cut stops, each pushed with its spec, red before the fix:

| Commit | What it stops | Time it took (cProfile, about half of it real) |
|---|---|---|
| 044b6f84f | A refresh of the map alone that places no story anew worked out every story's parts, walking every Stories node and edge (`StoriesReadAgain._files_with_maps`) | 0.18 s of the map edit |
| 2dd6cb5c5 | Whether the refresh read a model document again was worked out from its folders for every term link of every step (`RelinkedSteps._refreshed`) | 0.18 s of either edit |
| 0804516fe | The links between documents resolved the path of each link and each File node, 1,125 resolves, since 124 story files link to the map (`DocumentLinks._whole_path`) | 0.16 s of the map edit |
| 317dd7a21 | The old path folders' warning found each renamed node through the path of every Stories node (`_story_map_nodes_at`) | 0.06-0.23 s of either edit |
| 4348d2725 | The path index gathered every path once more than 256 nodes changed, of 16,000; now an eighth of those gathered | 0.2 s, with e3bc80ba2 |
| e3bc80ba2 | Putting the nodes read in source order forgot the path index, so the UX reading's next lookup worked out every node's path (`NodesByPath.put_in_order`) | 0.15 s of the story test edit |

What is left, by its share of the editor's read (cProfile, the map's 2.6 s, the story test's 1.2 s):

1. The story map: Stories records every node of the map again (`StoryMap.record`, 0.38 s), carries the edges of the
   nodes it dropped to those read again (`carry_edges`, 0.26 s) and drops them (`_forget`, 0.18 s): the whole map is read
   again for one description. Reading only the nodes whose lines changed, keeping the rest with their edges, is the cut
   that reaches the budget; it is the design question robot 16's prototype raised.
2. The story map is parsed three times a refresh (`_stories_written_in` for `reads_map_alone` and `files_with`, then the
   read; 0.17 s), and once more for a story test edit (`maps_alone` through `with_scenarios_of`, 0.14 s). The parsed map
   is changed as it is read, so a kept parse must be a copy or the names and chains alone.
3. The story test: `_parts_by_story` still walks every Stories node and edge (0.18 s) for the files of the stories the
   edited file writes; the by-file index (`naming_lines_of`) can find those stories and their parts alone.
4. The links between documents relink the 124 story files that name the map on each map edit (0.2 s): only a map
   whose headings changed, or a file holding a missing link to it, needs it.
5. Modelled areas (`ModelledAreas.link` and `record`, 0.17 s of either edit) and the term links of every step
   (`TermLinks.link`, 0.15 s) still look at every step.
6. The rules not yet run kept after a read with none (`keep_rules_not_run`, 0.16 s of the map edit).

Where the card ended (2026-12-13): the person dropped the 300 ms target, so none of the six items above was built. The
story map edit measured once more at e3bc80ba2, read as the Story editor reads it: 0.86-1.21 s over four reads (1.2-1.6 s
before the card's cuts). Its profile then (cProfile, about twice real time, 2.1 s of the editor's read): recording the
whole map again 0.40 s, carrying the edges of the 913 map nodes it dropped 0.26 s, dropping them 0.15 s, the links
between documents 0.29 s, term links 0.15 s, modelled areas 0.16 s, the map parsed three times 0.26 s, the rules not yet
run kept 0.11 s. Item 1, reading again only the map nodes whose own lines changed (a digest of each node's heading and
description kept as a fact, matched to the parsed map by path identity, the rest kept with their edges), was designed
but not finished and left no code. The 9.7 s first story map edit with rules after the graph opens was not looked into.

## Sweep 2: every practice's edits, by node tool and by hand (2026-12-14, card 108ae869df48)

Taken on a throwaway project with every practice and both overlays on (Stories, DDD, UX, Clean Engineering, BDD; the CDD
architecture and TDD overlays), its own CDD home, in one process with cProfile: this repository's story map and thin
slice, every story test, `harness/graph`, `harness/markdown` and `harness/process` with their cards and drawings, the
harness UX map (`harness/.context/ux/ux.json`: 1 screen, 12 regions, 15 controls, 428 interactions) and the DDD
example's trip domain model and context map; 821 files, 29,789 nodes (Stories 12,033, Clean Engineering 12,018,
BDD 5,198, UX 458, DDD 82), read whole in 98 s. Each node tool was called as a chat calls it, then the graph made
current; each hand edit was the same change written to the same files, then the graph made current. The times are the
refresh after a hand edit, warm, with the first one in brackets where it differed; rules are not run by these refreshes
(they are kept as not yet run) and are not in these times. Budgets are the plan's: a node edit 100 ms, a refresh of
one changed file 300 ms. Colours: <span style="color:red">over budget</span>, <span style="color:green">within</span>.

### Coverage: every practice, every edit kind

| Practice | Edit | Node tool | Tool time (budget 100 ms) | Refresh after the tool | By hand: refresh (budget 300 ms) | What the hand refresh walks in other practices | Measured before |
|---|---|---|---|---|---|---|---|
| Clean Engineering | class renamed, big module (3 files: graph.py, nodes_by_file.py, its spec) | `ooad-class.rename` | <span style="color:green">0.09 s</span> | 0.25 s, reads nothing | <span style="color:red">6.4 s (8.2 s)</span> | Stories every step (8,307) and every term link (18,164), UX every interaction (1,544), BDD | no |
| Clean Engineering | method body changed | none writes bodies | — | — | <span style="color:red">0.72 s; 6.2 s the first code change in a module after the graph opens</span> | none | yes, a body statement (earlier sections) |
| Clean Engineering | member added | `ooad-class.new_member` | <span style="color:red">0.35 s</span> | 0.25 s | <span style="color:red">1.7 s (4.4 s)</span> | as a class rename | no |
| Clean Engineering | code file added / deleted | MISSING | — | — | <span style="color:red">2.5 s / 1.9 s</span> | as a class rename | no |
| Clean Engineering | class moved to a new file | MISSING | — | — | <span style="color:red">2.0 to 2.1 s</span> | as a class rename | no |
| Clean Engineering | class renamed, small module (2 files) | `ooad-class.rename` FAILED (see below) | — | — | <span style="color:red">1.6 s</span> | as a class rename | no |
| Clean Engineering | module renamed (card heading) | `module.rename` FAILED (see below) | — | — | <span style="color:red">0.69 to 0.82 s</span> | none; compared facts over the whole practice | no |
| Clean Engineering | module's dependency changed (card) | `module.set_dependencies` FAILED (see below) | — | — | <span style="color:red">0.68 to 0.76 s</span> | none; compared facts over the whole practice | no |
| Stories | scenario step renamed | `step.rename` | <span style="color:red">0.34 s</span> | 0.25 s | <span style="color:red">1.45 s (2.1 s, first after the graph opens)</span> | UX every interaction, BDD, Clean Engineering read | yes, on the story map budget spec (tool only) |
| DDD | bounded context renamed | `bounded-context.rename` | <span style="color:green">0.07 s</span> | 0.25 s | <span style="color:red">0.98 s (1.7 s, first after the tool)</span> | Stories every step and term link, UX every interaction; Clean Engineering read and call links the first time | no |
| DDD | domain class's property renamed | `domain-class.rename_member` | <span style="color:green">0.07 s</span> | 0.25 s | <span style="color:red">0.96 s (1.7 s)</span> | as a context rename | no |
| DDD | aggregate added | `bounded-context.new_aggregate` | <span style="color:green">0.04 s</span> | 0.25 s | <span style="color:red">0.91 to 0.94 s</span> | as a context rename | no |
| DDD | aggregate moved (context map) | `aggregate.move_before` | <span style="color:green">0.03 s</span> | 0.25 s | <span style="color:red">0.79 to 0.82 s</span> | Stories every step and term link | no |
| UX | screen renamed | `screen.rename` | <span style="color:red">0.22 s</span> | 0.25 s | <span style="color:red">0.82 s (1.2 s)</span> | the whole UX map, every interaction, links between documents | partly (graph.batch on ux.json) |
| UX | control moved | `control.move_before` | <span style="color:red">0.15 s</span> | 0.25 s | <span style="color:red">0.81 s</span> | as a screen rename | no |
| UX | interaction added | `control.new_interaction` | <span style="color:red">0.16 s</span> | 0.25 s | <span style="color:red">0.79 to 0.80 s</span> | as a screen rename | no |
| BDD | describe renamed | `description.rename` | <span style="color:red">0.13 s</span> | 0.25 s | <span style="color:red">0.47 s (0.72 s)</span> | Clean Engineering read | no |
| BDD | it added | `description.new_observation` | <span style="color:green">0.03 s</span> | 0.25 s | <span style="color:red">0.46 s</span> | Clean Engineering read | no |
| every practice | nothing changed | — | — | — | <span style="color:green">0.25 s on every call</span> | the manifest check: every file named and looked at | yes, card 2f59d5e59009 |

What a node tool does is cheap: it changes the graph in place and the refresh after it reads nothing. What costs is a
hand edit, and every edit a person makes in their editor is one.

### Whole passes found, by time

1. **A code change re-reads the module's measures and its compared facts.** The first code change in a module after
   the graph opens measures every file of the module again with lizard and radon (126 and 91 files, 4.05 s), and every
   later change still answers 694 measures on a three-file rename (0.64 to 0.88 s) and reads every file of the module
   for its digest (91 files). `clean_engineering/measures/checked_measures.py:118` `_measure_module`,
   `clean_engineering/reading/code_read.py:251` `_digest_of`. Fix: keep each file's measures with the saved graph by its
   digest, and work the module's totals out of the kept numbers of its files.
2. **Call links on a rename.** 1.46 s on the three-file rename, 0.2 to 0.26 s on a file added, deleted or moved.
   `clean_engineering/reading/call_links.py:235` `link`. Already card f872a04f3ef5.
3. **Compared facts over the whole practice.** Fifteen facts (module imports, sibling fan-out, module exposure, copied
   models and the rest) worked out again on every Clean Engineering refresh, a module card's edit included: 0.16 to
   0.75 s. `clean_engineering/reading/compared_facts.py:57` `record`. Fix: work each fact out again only for the modules
   whose files the refresh read.
4. **Stories checks every step for code links.** On any refresh that reads Stories, a code change or a DDD change
   included, every step (8,307) is asked whether its code links changed: 0.04 to 0.33 s.
   `stories/model/graph_reading.py:783` `link`, `_links_step` at :794. Fix: index the steps by the class and member names
   their links hold, and ask only the steps that name a name the refresh changed.
5. **Stories checks every step's term links and modelled areas.** Every step's term links (18,164 checks, 0.12 s) and
   every step's modelled areas (8,307, 0.07 s) on every refresh that reads Stories, a code change included.
   `stories/model/term_links.py:144`, `stories/model/modelled_areas.py:46`. Already card 6a49c46a2354 (plan lines
   1094-1095); a code change reaching them is new.
6. **UX links every interaction again.** Every interaction's step pair (1,544 step links) is linked again on every
   refresh that reads UX or Stories, a code change included; on a UX change the whole map is read again with it (0.21 to
   0.46 s). `ux/model/graph_reading.py:801` `link`. Fix: link again only the interactions whose pair names a story the
   refresh read again, or all of them only when ux.json itself changed.
7. **Links between documents on a UX or DDD change**: 876 links followed, 0.16 to 0.26 s.
   `harness/graph/document_links.py:69` `link`. Card 6a49c46a2354 has the story map's part (plan lines 1092-1093); the UX
   and DDD part is new.
8. **The manifest check on every call**: 0.25 s with nothing changed, 817 files named. `harness/graph/graph_manifest.py:425`
   `check`, `harness/graph/graph_sources.py:40` `files`. Card 2f59d5e59009 has the walk.
9. **The first refresh after the graph opens reads 1,070 files' text** (`harness/graph/graph.py:345` `Source._read` 554
   files, `clean_engineering/reading/code_reach.py:749` `_text_still_there` 516): 2.1 s against 1.45 s warm. Fix: read a
   source's text only when a node's lines are asked for.
10. **The first hand refresh after a DDD node edit reads Clean Engineering and its call links again** (0.43 s and
    0.25 s) where the next refresh does not: the node edit leaves the domain class marked as changed for Clean
    Engineering. Fix: a DDD domain class's edit in place records it as read for Clean Engineering too.

### Node tools that failed

- `module.rename` and `module.set_dependencies` on `harness/process` (a module the graph read from its folder, its card
  at `harness/process/.context/module-context.md`): `ValueError: Unsupported format ''. Choose from: ['claude_artifact',
  'drawio', 'javascript', 'json', 'markdown', 'python', 'sketch', 'typescript']`, raised at
  `harness/guidance/practice_formats.py:554` `adapter_class`. Called with `file="harness/process",
  read_path="harness/process"`.
- `ooad-class.rename` of `CappedLogFile` (`harness/process/capped_log_file.py`): `OwnLinesNotWritten: python cannot write
  the rename of PythonClass CappedLogFile on its own lines in harness/process/capped_log_file.py`
  (`clean_engineering/model/code_class_model.py:194`). The same tool renamed `NodesByFile` in `harness/graph`.
- `bounded-context.rename` wrote only `domain-model.md`, leaving `bounded-context-map.md` naming the context by its old
  name; `aggregate.move_before` wrote only `bounded-context-map.md`, leaving the aggregates' order in `domain-model.md`.
- No node tool moves a class to another file, adds or deletes a code file, or changes a method body (card c3e6f).

### One heavy budget spec per practice, proposed

Each on a small throwaway project (one module of about ten code files with their specs, its card and drawing; a story
map of three stories with their scenarios and story tests linked to that code; a domain model and context map; a UX map
of one screen linked to those stories), every practice and overlay on. Each makes every edit kind of its practice once
by node tool and once by hand, and fails when a node tool takes over 100 ms or the refresh after a hand edit over
300 ms, and when the refresh examines a node of another practice that does not link to what changed (counted, not
timed):

- Clean Engineering: `cdd_guidance/practices/clean_engineering/model/code_edit_budgets_heavy_spec.py` — module renamed
  and its dependencies changed (tool and card), class renamed, member added, method body changed, code file added and
  deleted, class moved to a new file; no story step examined that does not link the changed class.
- DDD: `cdd_guidance/practices/ddd/model/ddd_edit_budgets_heavy_spec.py` — bounded context renamed, aggregate added and
  moved, a domain class's property renamed; every format written; no story step examined that does not name the term.
- UX: `cdd_guidance/practices/ux/model/ux_edit_budgets_heavy_spec.py` — screen renamed, control moved, interaction
  added; only the interactions of the changed control linked again.
- BDD: `cdd_guidance/practices/bdd/model/bdd_edit_budgets_heavy_spec.py` — describe renamed, it added; no Stories or UX
  pass.
- Stories: `harness/graph/story_map_budgets_heavy_spec.py`, extended with a step renamed by hand and a code file changed,
  examining only the steps that link the changed class.
