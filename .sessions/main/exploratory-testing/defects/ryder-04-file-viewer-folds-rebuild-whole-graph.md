# ryder-04: Opening a file with folds in the file viewer, after the Graph app loaded, rebuilds the whole working copy's graph, and the Graph app's next open waits behind it

- **Charter:** 6 (performance)
- **Tester:** Ryder
- **Story:** no scenario covers the file viewer and the Graph app working on one session's graph. Nearest promises: `session.file` docstring ("With folds alone, the folds and no broken rule … All off, browsing never reads a graph"), and `GraphReads.current` (read again only the files changed; read the whole working copy only when the graph is stale or the saved graph cannot be used).
- **Module and class:** `space/session/files/session_file.py`, `SessionFile.folds` → `_nodes` → `_in_session_graph` → `SessionGraph.current`; `harness/graph/graph_reads.py`, `GraphReads.current` → `_hold_manifest` → `_rebuild` → `_read_whole`. `GraphReads.practice_roots` (ryder-03) leaves the graph narrowed to the practice roots with `manifest = None`, so the next `current()` cannot use what it holds and reads the whole working copy again.
- **Severity:** blocks work

## Steps

1. Sandbox clone at `16e09201d` with `.sessions` as it is, own cdd server (9061) and Graph app (9064).
2. Open the Graph app on the project (`graph.load_practice_roots`; 2457 files, 22.7 minutes on this shared machine).
3. While or after it loads, call what the file viewer calls when it opens a file with folds: `session.file {"session":".sessions/main/session.json","path":"harness/graph/graph.py","folds":true}`.
4. Reopen the Graph app (or call `graph.load_practice_roots {}` again).

## Expected

Folds of one file come from that file (or from the graph already held, which holds `harness/graph/graph.py`) in about a second; reopening the Graph app is not held up by it.

## Actual

- The same `session.file` call without folds: 0.06 s. With folds: still not answered after 15 minutes (started 21:44, the first load ended 21:52, still running at 21:59).
- `py-spy dump` of the server shows the folds call's thread in `SessionFile.folds → SessionGraph.current → GraphReads.current → _rebuild → _read_whole → GraphBuild._run_apart`: a whole working-copy build, for the folds of one file.
- The Graph app's second `graph.load_practice_roots` waits on the graph's lock (`WaitedLock.__enter__` in `GraphReads.practice_roots`) behind that build, then reads every practice root again (ryder-03). The two views take turns throwing away what the other read: the Graph app narrows the graph to its roots, the file viewer reads it whole again.

## Tier that should catch it

Heavy: on a fixture repository, load practice roots, then ask `session.file` with folds, and require no whole read (the build count, or the progress "Reading the whole working copy" never reported). No spec exercises `practice_roots` followed by `current()`.
