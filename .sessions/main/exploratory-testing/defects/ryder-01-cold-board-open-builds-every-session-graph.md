# ryder-01: A cold board open takes 28-33 seconds, because counting a report's violations opens each session's whole graph

- **Charter:** 6 (performance of opening the board, Files app, file viewer, Graph app, story explorer, graph loads)
- **Tester:** Ryder
- **Story:** no scenario covers how long opening the board may take. Nearest: the board's constraint "one board read reads each ticket, backlog item, and worktree from `.sessions/` and git once" and the *ProgressCache* paragraph of `space/kanban/.context/module-context.md` ("the graph saved beside it keeps only its violations and the nodes they were found on, which is all the board reads").
- **Module and class:** `space/kanban/report.py`, `ReportFile._scanned_rules` (calls `self._session.graph`), reached from `FidelityProgress._violation_count` / `_with_accepted_left_out` in `space/kanban/ticket.py` and `ReportFile.named_files`; `Path.resolve` in `ReportFile._source_root_of` for every hit.
- **Severity:** blocks work (the board shows no column for half a minute)

## Steps

1. Clone this repository at `16e09201d` with its `.sessions` folders as they are (67 tickets, 2.4 GB) into a sandbox, with its own `CDD_HOME` and cdd server.
2. Delete every `.sessions/**/progress-cache.json` (what a validate on each fidelity, a fresh clone, or a pull of new reports does to the answers they keep) and restart the cdd server.
3. Open the board (`http://127.0.0.1:<board port>/`) in a browser, or call `board.show {}` on the server.
4. Open it again.

## Expected

The board shows its columns within a few seconds. The module context says a report's saved graph keeps only its violations, "which is all the board reads", so counting violations should read those small files, not build any session's graph.

## Actual

| Run | Cold (no progress caches, fresh server), Playwright to `.board-column` | `board.show` on the server, cold | `board.show` warm (caches kept) |
|---|---|---|---|
| 1 | 33.1 s | 26.1 s | 1.7 s |
| 2 | 32.6 s | 26.8 s | 1.6 s |
| 3 | 27.9 s | 31.9 s | 2.7 s |

For the whole wait the page shows the header, "0 tickets · active: none" and "Reading the board…", with no column. After the copy itself, before any cache was cleared, 11 of 76 caches were stale and the first open still took 28 s.

## Where the time goes (py-spy, one cold `board.show`)

- 98% under `FidelityProgress._violation_count` → `FidelityAnswers.answer` → `_with_accepted_left_out` → `ReportFile._graph_hits`.
- 64% in `ReportFile._scanned_rules` → `Session.graph` → `SessionGraph._graph_made` → `GraphReads.open_saved` → `GraphPractices.reopen` / `rebuild_trees` / `NodeTree.populate`: the session's whole saved graph is read and its trees rebuilt, only to learn which rule names the scanners check now.
- 23% in `Path.resolve` / `realpath` from `ReportFile._source_root_of`, once for every hit.
- 81% of the time is also reached through `ReportFile.named_files` (`_gone_named_files`), which reads the hits again.

## Tier that should catch it

Heavy: a board read over a repository of this size with no progress caches, with a time budget. No tier holds a budget for opening the board (`coverage-themes.md` theme 6); the unit specs seed small sessions whose graphs open in milliseconds.
