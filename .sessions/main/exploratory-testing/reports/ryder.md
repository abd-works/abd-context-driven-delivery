# Ryder: charter 6, performance of the board, Files app, file viewer, Graph app, story explorer and graph loads

## Setup

- **Build under test:** a clone of `16e09201d` at `C:\dev\_et\release-2\ryder\work\self`, with `.sessions` copied as it was. That copy holds about 20 sessions, saved graphs of 125 to 143 MB for `main` and `ui-fixes-as-i-use-it`, and none for `graph-fixes`.
- **My own processes:**
  - `CDD_HOME=C:\dev\_et\release-2\ryder\cdd_home`
  - the cdd server on 9061, the board on 9062, the Files app on 9063, and the Graph app on 9064 (web 9065)
  - an isolated home folder for the user profile and Claude config
- **How timings were taken:**
  - Server calls were timed with my MCP client (`scripts/call.py`). It follows `still_running` answers to the end of the call.
  - Page opens were timed with Playwright (`pw/time-open.mjs`, `pw/probe-net.mjs`). Each run records domcontentloaded, the first ready element, every `/api` call, and a screenshot at 3 s.
  - Profiles were taken with `py-spy`.
- **Caveat on the machine:** it was shared with about ten other testers' cdd servers and fifteen graph workers, so absolute times are high. The ratios and the call chains are the findings.
- **Caveat on `main`:** main's session record keeps its workpath as the real checkout (ryder-02), so loads of `main` read the real repository's files. They were read only; the real repository was checked unchanged.

## Timings

"Cold" means a fresh cdd server. For the board, it also means the progress caches were removed. "Warm" means the same server, called again.

### Board (`board.show`, and the page to its first column)

| | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Cold, measured at the server | 26.1 s | 26.8 s | 31.9 s |
| Cold, Playwright to the first column | 33.1 s | 32.6 s | 27.9 s |
| Server restarted, progress caches kept | 2.1 s | | |
| Warm, each 2 s poll | 1.5 to 2.7 s | 1.9 to 2.6 s | 1.9 to 2.6 s |

- The first `board.show` after copying the sessions took 28 s.
- The page shows "Reading the board…" while it waits, so it is never blank.
- Each answer is 1.28 MB, and the page polls every 2 s.
- py-spy: 64% of the cold read is in `ReportFile._scanned_rules` → `Session.graph`, and 23% in `Path.resolve`. **ryder-01**

### Opening the apps (`app.open`)

| App | Time |
|---|---|
| Kanban | 5.3 s |
| Files | 5.0 s |
| Graph | 2.9 s |

### Files app (Playwright, to the first folder or file entry)

Cold runs come right after a server restart, each in a fresh browser context. Warm runs reuse the server and one browser context.

| Page | Cold 1 | Cold 2 | Cold 3 | Warm 1 | Warm 2 | Warm 3 |
|---|---|---|---|---|---|---|
| `?session-folder=main` | 16.3 s | 3.1 s | 3.6 s | 4.1 s | 4.1 s | 3.0 s |
| `?workpath-folder=graph-fixes` | 4.6 s | 3.1 s | 2.0 s | 2.6 s | 2.6 s | 2.5 s |
| `?files=graph-fixes&fidelity=clean-engineering-code` | 2.6 s | 3.6 s | 3.6 s | 3.1 s | 3.1 s | 3.6 s |

- The page's calls: `folder-files` 0.3 to 1.0 s, `show` 0.05 to 1.1 s, `board/show` 2.3 to 5.6 s, and `all-files` 4.4 to 6.6 s.
- The Files app calls `board/show` on every open. That 1.28 MB board answer is part of every Files app open.
- `?session-folder=main` shows the real checkout's folder, `C:/dev/abd-context-driven-delivery` (ryder-02).

### File viewer (`?session-folder=graph-fixes&file=harness/graph/graph.py`, to `.file-source`)

| | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Cold, after a server restart, no saved graph | timeout (> 120 s) | 0.67 s | 0.63 s |
| Warm | 0.63 s | 0.55 s | 0.53 s |

The same call made directly at the server (`session.file`, `folds:true`):

| | Time |
|---|---|
| No saved session graph, fresh server | **582 s** (a whole read, saving a 121 MB `graph.json`) |
| Same server, again | 7.3 s |
| Server restarted, saved graph kept | 17.7 s |
| Same server, again | 6.5 s |
| Without folds | 0.06 s |

The viewer asks for the source and the folds in one call, so the source waits for the graph. **ryder-06**

After the Graph app has loaded, the same folds call reads the whole working copy again: more than 15 minutes, and the Graph app's next open waits behind it. **ryder-04**

### Graph app and graph loads

| | Time |
|---|---|
| `graph.practice_names` (the page's first call), fresh server | 10.2 s |
| Graph app cold open (`graph.load_practice_roots`, 2457 files) | **about 22.7 min** (worker 21:29:35 to 21:52:18) |
| Page at 600 s | still "Loading the graph… 9:59", empty tree; `/api/cdd/progress` answered `[]` on all 1457 polls |
| Warm reopen | more than 7 min, waiting on the graph's lock behind the folds call's whole rebuild; stopped by a server restart |

- py-spy of the worker:
  - 31% `SavedGraph.text` (writing the graph as JSON for the server)
  - 27% `GraphPractices.rebuild_trees`
  - 14% `PatternOverlays.supplement_overlays_of`
- I ran one cold Graph app open, not three: one takes 23 minutes on this machine. Forge has since profiled the first load under ryder-03 and opened its own ryder-05 card.
- **ryder-03**

### Running calls at the same time

- During board polling, `chats.list` and `ping` answer in 0.01 s.
- During the first cold board read, `chats.list` took 1.0 to 1.4 s instead of 6 ms.
- A folds call and a Graph app load serialise on the graph's lock (ryder-04).
- A file viewer opened while the Graph app loads waits more than 3 minutes for its source (ryder-03).

## Defects

| File | Card | Owner | Severity |
|---|---|---|---|
| `ryder-01-cold-board-open-builds-every-session-graph.md` | 53f9724405a2 | Anvil | blocks work (28 to 33 s cold board) |
| `ryder-02-main-session-workpath-saved-absolute-reads-other-checkout.md` | 97553736154a | Anvil | question |
| `ryder-03-graph-app-open-reads-every-practice-root-again.md` | e9f4527ff5f0 | Forge | blocks work |
| `ryder-04-file-viewer-folds-rebuild-whole-graph.md` | b8576717bdd3 | Anvil (Forge passed it on) | blocks work |
| `ryder-06-file-viewer-withholds-source-behind-whole-graph-read.md` | 3f4840e1b723 | Anvil | blocks work (cold); slow (warm) |

There is no ryder-05 defect file from me. That number is Forge's profiling card (030e1c7a0f4b), opened under ryder-03, so I numbered my fifth defect ryder-06.

## Confusing

- **A wrong ready element.** The Files app's `?session-folder=main` lists folders (`.file-folder`), not entries. My first runs waited on `.file-entry-row` for 6 minutes and looked hung; the page was fine. With an empty change list, the page says "The branch changed none of these files." and shows a folder tree.
- **`/story-map` on the board's port** serves the board itself, through the single-page app's fallback route. The story explorer is the UX design canvas, built by `ux.render_story_canvas`.
- **Copied session records.** `graph-fixes`'s record names the person's real worktree, `C:\dev\abd-cdd-graph-fixes`. In the clone that worktree is not one of the clone's own, so the work folder fell back to the clone. I checked that the real worktree's `graph.json` was not written by my server.

## Not reached

- **Story explorer (design canvas) timing.** It needs a UX map in a session, and this clone's sessions have none. Wren, Sable and Pike timed nothing there either.
- **Three cold runs of the Graph app open.** I ran one, which took 22.7 minutes.
- **A warm Graph app reopen** that is not held up by a folds call. Forge reports reopen fixed in 40f7b6bc0, but this build does not have that commit.
- **Graph loads of the other sessions** (`ui-fixes-as-i-use-it`, `main`) through `graph.load_working_copy`, cold and warm.

## Where the risk still is

- **Any view that asks for folds, rules or cross-file** goes through `SessionGraph.current()`. On a session without a current saved graph, that is a whole read of the working copy. The Files app's viewer asks for folds by default, so the first file someone opens can cost minutes.
- **Saved graphs of 120 to 143 MB.** Loading one costs 17 s after a restart, and the board's cold read opens them for every session with reports (ryder-01).
- **The board answer of 1.28 MB, polled every 2 s,** and the Files app calls it on every open.
- **One graph lock per session,** shared by the Graph app, the file viewer and validate. A long read in one view blocks all the others, and no page names what it is waiting for.
- **Untested:** many sessions with reports on a cold board, and a full repository opened in two apps at once. No heavy or e2e spec times either.
