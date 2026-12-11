# Performance audit of the graph and node edits — 2026-12-11

Card b9cd2b3b9702, robot Graph. It takes in card 0691998bc64e (checking one changed file takes 16.7 s) and issue #205.

## How it was measured

These are calls on a scratch copy of this repository (worktree `C:/w197a` at about 06b6e6c2f, with the main session's
`graph.json` copied in). They ran through `ProjectToolsets.of_repo`, the same answer path the cdd server uses, on a
throwaway CDD_HOME with one kept graph worker, and nothing else used the interpreter at the time. py-spy sampled the
process at 50 Hz, and a timing patch around the worker's build steps gave the breakdowns. On the shared server every
other chat's calls queue on top of these figures, because the server has one interpreter.

Budgets:

- A node edit: 1 s.
- A one-file check and board.overview: well under 1 s.
- Any CDD tool call: past 30 s is an overrun (the person, 2026-12-11).

## Audit table

| Path | What it reads | Time now | Budget | Verdict |
|---|---|---|---|---|
| `session.check_changed_artifact`, first in a session (cold) | Opens the session graph (7 s), sends the whole graph to the worker, the worker reads every practice and runs every rule, the server takes the answer back (from_file 3.3 s + hold 4 s), places the practices' files, writes the checked graph | 73.8 s | under 1 s | **overrun past 30 s** |
| `session.check_changed_artifact`, the same file touched again (warm) | Worker re-reads every practice for one file (PracticeReading.read 5.5 s: Clean Engineering 3.4–4.0 s), runs the rules over the whole graph (RuleReach diff 1.8 s, unused classes 0.8 s), overlays 2 s, saves after the refresh 1.2 s; on the server, GraphChanges.between 1 s, placing files 1.3 s (fixed since, 6682be76f), the checked graph written twice 1.9 s, the violation history read whole (28 MB) 0.35 s | 18.3 s (16–18 s in check_one_file_heavy_spec) | under 1 s | overrun |
| `story.edit_description` on `.context/story-map.md`, first edit after the server starts | Opens the session graph from graph.json (128 MB: read 3 s, hold 3 s), then reads the files changed since it was saved: the worker is sent the whole graph (2.4 s), answers the whole graph rather than its changes, and the server reads that answer (3.8 s) and holds it (3.7 s), then settles the heap (1.5 s); answers 910,000 characters | 53.8 s alone; 266 s right after a cold check | 1 s | **overrun past 30 s** |
| `story.edit_description`, the same node again | One node's lines (RenderedOver) | 0.40 s | 1 s | within |
| `session.check_changed_artifact` on `.context/story-map.md` after the edit | As the warm check, with the Stories practice's rules on the edited map; the worker spends most of `_check` in CodeUse.unused_classes | 36.5 s | under 1 s | **overrun past 30 s** |
| `validate.validate` clean-engineering-model, `tools/.context/tools-model.md`, edited_only (Bolt's call) | Refreshes the graph through the worker, checks every rule of the fidelity, writes a report of 275,000 characters | 71.4 s alone | under 30 s | **overrun past 30 s**. Bolt's call was not only cut off by the 21:07Z restart: on its own it takes over a minute, and on the loaded server it answered still_running for 15 minutes |
| `board.overview` | Every ticket's fidelity progress from its latest validation report (582 reports, 695 MB in the main session), cached by each file's time and size | 0.54 s first, then 0.10–0.99 s | well under 1 s | within when alone; slow on the server only when other calls hold the interpreter |
| `queue.show`, `sessions.current` | The queue file; the session file | 0.00–0.01 s | — | within |
| `graph.batch`, 80–150 edits on `ux.json` (Mockup) | One RenderedOver diff of the whole file for each edit (difflib, about O(n²) in its lines) | 60–150 s, each edit slower than the last | 1 s an edit | overrun, fixed by 06b6e6c2f (a 4,900-line file: 1.22 s an edit, now under 0.05 s) |
| `graph.refresh` of `ux.json` (Mockup) | Sends the worker the whole graph for a refresh | about 3 min | under 30 s | **overrun past 30 s** |
| `validate` ux-mockup (Mockup) | As validate above, for the UX practice | past 40 s | under 30 s | **overrun past 30 s** |
| Kept worker's garbage collection after an order | A whole collection of everything held (1.15M objects after a warm order) | 2.4–2.5 s for each order | — | fixed by edef08e5c: what survives is frozen, a one-file refresh collects 0.92 s |
| Checked graph written again for each fidelity's validate of the file just checked | SavedGraph.from_graph of the file's nodes, about 1 s each | 0.8–1.1 s for each validate | — | fixed by 0e34175e0: written once while the graph is unchanged |
| CDD architecture overlay on every refresh | Reads and parses every .py, .ts and .tsx file of the working copy | 0.8–1.15 s for each refresh | — | open, next fix (the person: in scope) |
| TDD overlay on every refresh | Walks every test file's calls | 0.86–1.1 s for each refresh | — | open |
| Server's heap settled after each worker answer | A whole collection of every unfrozen object of every thread | about 1.7 s for each answer | — | fixed by 9938138d1: only the youngest generation is collected |

## Failures found on the way

| Failure | Where | Status |
|---|---|---|
| A joined check read its checked graph before the refresh that took it wrote it; 13 put-off checks failed with FileNotFoundError | `GraphReads._carry_out_joined` | fixed, ae2951751 |
| `RuntimeError: dictionary changed size during iteration` in board.overview | `ReportReadings.forget_gone` | already fixed by another robot, which added the `_changing` lock |
| board.overview answering ProjectNotNamed in bursts, from a chat with no folder | chat bar's refresh | open, step 3 |
| board.overview called after every CDD tool call, every turn start and end, every prompt and every after-edit check; the kanban app polls it every 2 s | `harness/chat-ui` register.ts and chat-bar-client.ts `readBoard`, the kanban board-reader | open, step 3: these calls do not hold a thread for long themselves, but they queue behind every slow call, so each slow call shows up as a slow board.overview too |
| Two `graph.batch` calls on one file ran at once and corrupted `ux.json` (`RuntimeError: dictionary changed size during iteration` in FileTexts.held, then OwnLinesNotWritten) (Mockup) | batches already take the change log's turn; graph.synch, the load-time replay, and a check's refresh on another thread did not, and wrote into the batch's held writes | fixed: 3e436a8d8 (synch and replay take the turn), a92a2ebe9 (a refresh on another thread leaves a batch's held writes alone) |
| `screen.move_shown_to` answered ok but lost 32 links, right after a failed edit (change log 1469–1470) (Mockup) | node tools | likely the same cause (a write beside the batch); still open: a check's refresh on another thread can still replace the graph's nodes in the middle of a batch, and making it wait for the turn needs care so it cannot deadlock with an edit waiting on the reads |
| `screen.remove_interaction` answered OwnLinesNotWritten once, then worked (Mockup) | JSON adapter of `ux.json` | open, likely the same cause as the concurrent batches |
| `ux.render_story_canvas` answered StoryMapNotOnGraph while the graph refreshed (Mockup) | graph reads during a refresh | open |

## Commits so far

- ae2951751: a joined check waits for the refresh that took it to write its file.
- edef08e5c: the kept worker freezes what survives each collection.
- 06b6e6c2f: a node edit compares only the changed middle of the file (#205).
- 6682be76f: placing a practice's files reads each realization's heading links once (#205).
- 9938138d1: the server's heap settle after a worker answer collects only the youngest generation (#205).
- 4be96d07e: a chat's call is reported slow once it has held its thread past 30 s, not 60.
- 3e436a8d8: graph.synch and the load-time replay take the change log's turn.
- a92a2ebe9: a batch's held writes are written early only from its own thread.
- 0e34175e0: a check's checked graph is saved once while the graph is unchanged.

#205 is closed with these commits named on it.
