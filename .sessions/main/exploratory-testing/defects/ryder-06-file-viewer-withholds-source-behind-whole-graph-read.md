# ryder-06: The file viewer shows no source for a file until its folds are ready, and with no saved session graph that is a whole working-copy read of nearly 10 minutes; warm, folds of one file still take 6 to 7 seconds

- **Charter:** 6 (performance)
- **Tester:** Ryder
- **Story:** no scenario sets a time for opening a file in the Files app's viewer. Nearest promises: the `SessionFile` docstring in `space/session/files/session_file.py` ("with folds, the folds of its classes and members and no broken rule"), and `GraphReads.current` (read again only the files changed).
- **Module and class:** the Files app's file viewer asks for the source and the folds in one call, `POST /api/session/<session>/file {"path":…, "rules":false, "cross_file":false, "folds":true, …}`. Server side, that is `SessionFile.folds` → `_nodes` → `_in_session_graph` → `SessionGraph.current` → `GraphReads.current` → `_rebuild` → `_read_whole` (`harness/graph/graph_reads.py:189`) → `GraphBuild._run_apart`. The source cannot show until that call answers.
- **Severity:** blocks work (cold); wrong result for speed (warm)

## Steps

1. Use the sandbox clone at `16e09201d` with `.sessions` as it is, its own cdd server on 9061, and the Files app on 9063. The session `graph-fixes` has no `graph.json` in the clone's `.sessions/graph-fixes/`.
2. Restart the cdd server.
3. Open `http://127.0.0.1:9063/?session-folder=graph-fixes&file=harness/graph/graph.py&project=<clone>` (Playwright), or make the same call directly: `session.file {"session":".sessions/graph-fixes/session.json","path":"harness/graph/graph.py","rules":false,"cross_file":false,"folds":true,"paths":null,"node_filter":{}}`.
4. Restart the server and repeat, then call it again warm.

## Expected

The file's source shows in under a second, as it does without folds (`session.file` without folds: 0.06 s). The folds come after it, and the page says the graph is being read. With a saved graph, the folds of one file take about a second.

## Actual

| Call | Time |
|---|---|
| `session.file` with folds, no saved graph, fresh server | **582 s** (22:18:23 to 22:28:05). The session log says "graph rebuilt the whole graph: no graph is saved yet"; a 121 MB `graph.json` was saved at 22:27. |
| The same call again on the same server | 7.3 s |
| After a server restart, with `graph.json` saved | 17.7 s |
| The same call again | 6.5 s |
| The same call without folds | 0.06 s |

- In Playwright the viewer's `.file-source` never appeared within 120 s on the first open after a restart (`fileviewer-graphpy cold 1: timeout`). Later opens took 0.5 to 0.7 s, once the graph was held.
- After 149 s the probe showed the folder tree and "Choose a file." The only pending request was the `/file` call with `folds:true`. No progress was named.
- During the read, `py-spy dump` shows `SessionFile.folds → SessionGraph.current → GraphReads.current → _rebuild → _read_whole → GraphBuild._run_apart`.
- Each warm folds call takes 6 to 7 s for one file, even with the whole graph held. Every click on a file in the viewer pays that.

## Tier that should catch it

- **e2e:** open a file in the Files app on a project with no saved session graph, and require the source within a budget, before the folds.
- **Heavy:** time `session.file` with folds on a held graph.
- Neither runs now. The heavy specs for `session_file` use small fixtures, where a whole read is quick.
