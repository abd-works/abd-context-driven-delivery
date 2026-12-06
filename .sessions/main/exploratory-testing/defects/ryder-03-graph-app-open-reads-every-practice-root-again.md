# ryder-03: Opening the Graph app on this repository reads every practice root again from scratch, and still shows no tree after 10 minutes, with no step named

- **Charter:** 6 (performance)
- **Tester:** Ryder
- **Story:** no scenario sets a time for opening the Graph app. Nearest promises: `harness/graph/.context/module-context.md` (the explorer "loads with `graph.load_practice_roots`") and the CDR 0005 manifest reads in `GraphReads.current` (read again only the files changed, never the whole working copy when a saved graph and manifest hold it).
- **Module and class:** `harness/graph/graph_reads.py`, `GraphReads.practice_roots` → `_read_named` (sets `graph.manifest = None` and runs a full `BuildStep.READ`, every time; "nothing is saved"); `harness/graph/graph_worker.py`, `KeptGraph.carry_out` (writes the whole built graph as JSON text for the server to read back); `harness/graph/app/explorer/graph-load.ts`, `GraphLoad.read` (calls `loadPracticeRoots` on every open of a page with `?project=`).
- **Severity:** blocks work

## Steps

1. Sandbox clone of the repository at `16e09201d` with `.sessions` as it is; own `CDD_HOME`, cdd server on 9061, Graph app on 9064 (`app.open {"app":"Graph"}`).
2. Restart the cdd server (cold).
3. Open `http://127.0.0.1:9064/?project=C%3A%5Cdev%5C_et%5Crelease-2%5Cryder%5Cwork%5Cself` in Playwright and wait for the first `.tree-row`.
4. While it loads, call `session.file {"session":".sessions/main/session.json","path":"harness/graph/graph.py","folds":true}` (what the file viewer asks when it opens a file with folds).

## Expected

The explorer shows the practices' trees within seconds when a saved, current graph exists (as `graph.load_working_copy` and `GraphReads.current` already allow), or reads only the files changed since; while it reads, the page names the step it is on.

## Actual

- `graph.practice_names` (the page's first call) took 10.2 s on the fresh server.
- At 600 s the page still showed only "Loading the graph… · 9:59" with an empty tree; Playwright gave up. The same `graph.load_practice_roots` call, waited on from the server, was still running at 21 minutes (the final time is in `reports/ryder.md`). The machine was shared with about ten other testers' servers, so part of that is load; the person's own fresh load took 329 s (`coverage-themes.md` theme 6).
- `/api/cdd/progress` answered `[]` on all 1457 polls of the page, so the page never named a step ("Reading the practice roots" is reported in Python but does not reach the page).
- `session.file` with `folds:true` waited more than 3 minutes behind the load (the same call without folds: 0.06 s), so the file viewer stalls while the Graph app loads.
- Every reopen of the Graph app runs the same full read: `practice_roots` never uses the saved graph or its manifest.

## Where the time goes (py-spy of the graph worker, 30 s during the load)

- 31% `SavedGraph.text` / `SavedGraph.document` / `Edge.record`: the worker writes the whole graph out as JSON for the server to read back.
- 27% `GraphPractices.rebuild_trees` → `NodeTree.populate` / `_placements`.
- 14% self time in `PatternOverlays.supplement_overlays_of`, called for every node by `Node.schema` → `GraphRulesCollection.from_node` during the rule checks.

## Tier that should catch it

Heavy: open the Graph app's load (`graph.load_practice_roots`) twice on a large fixture and require the second to use what the first read; and a budget on the first. `graph_incremental_heavy_spec.py` covers `current()` but not `practice_roots`, and no tier times the Graph app's open.
