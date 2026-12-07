# Coverage themes — release after v1.2.1, second round (2026-12-05)

**Status:** proposed 2026-12-05. The person added theme 6 (performance); themes 1–5 are as proposed in the release analysis.

The first round for this release is in `round-2026-11-27/`. It found 46 defects, and its final report is `round-2026-11-27/reports/final-report.md`.

## Scope

The six tickets in the board's Hardening column, and what their changes reach. There are 911 commits since v1.2.1.

- **In scope:** all six tickets: every-view-reads-the-knowledge-graph, comment-on-violations-and-tickets-from-the-board, group-members-by-concept-in-the-knowledge-graph, story-explorer-class-boxes-docked-below-with-examples, sync-design-canvas-with-production, and ux-map-in-the-graph-s-json-format-rendered-whole-in-canvas-mode.
- Each ticket's scope is read from the commits that changed code, not from its description file. The two design canvas tickets carry about 100 commits since v1.2.1, mostly in `cdd_guidance/practices/ux/model/claude_design/` (39 files), `harness/graph/`, the Stories and Clean Engineering models, the render action, and the class-box story tests.

## 1. Board comments reach the right file and chat

**Ticket:** comment-on-violations-and-tickets-from-the-board.
**Practice:** Stories hardening.
**Evidence:** the ticket is merged, and its session folder holds only a log, with no exploratory testing. Comments travel across three boundaries (board, chat bar, agent), and the files they name change under them.

## 2. Every view agrees with the graph after the first round's fixes

**Ticket:** every-view-reads-the-knowledge-graph.
**Practice:** Stories hardening.
**Evidence:** its own round found 37 defects across 6 themes, and `round-2/` lists more. Many fixes landed together on one branch, which merged hardening/story-map-and-install. Nobody has retested the whole set together on main.

## 3. Concept groups survive every format

**Ticket:** group-members-by-concept-in-the-knowledge-graph.
**Practice:** BDD hardening.
**Evidence:** the ticket's own file says that code formats did not yet write `// concept` groups when it began. One commit on its branch is still not merged into main.
**The person asked (2026-12-05) to test two cases in particular:**
- a model or code with no concepts at all: classes written before grouping existed, every member and no `// concept` line;
- members that fit no concept: a member left outside every group, or placed before the first concept line.

The question for both is what happens to them on every read, render and validate: whether they are kept and where, whether they are moved or lost, and whether the rule reports them.

## 4. Class boxes dock, open side by side, and filter examples

**Ticket:** story-explorer-class-boxes-docked-below-with-examples.
**Practice:** Stories hardening.
**Evidence:** this is a UX change in the story explorer with many rules about placement, width, chaining and filtering. Its session folder holds no exploratory testing.

## 5. Install and release

**Area:** cross-cutting (harness/installation, harness/release).
**Practice:** BDD hardening.
**Evidence:** two defects were found on 2026-12-05 outside any test tier:
- A plain install wrote into pml-web's `.claude` because the installer had saved that folder as its last install (fixed in 5451e1e9e).
- The `/release` command stayed stale after a repin.

The release steps also changed today (989ff0ba5).

## 6. Performance: opening the board, the Files app and every part of the repository

**Area:** cross-cutting (space/kanban board, Files app and file viewer, harness/graph loads).
**Practice:** BDD hardening.
**Evidence:**
- The person reports slowness opening the board, the file viewer, and parts of the repository.
- On 2026-12-05 a fresh load of this repository's graph took 329 seconds.
- The graph holds about 41,700 Clean Engineering nodes and 17,400 BDD nodes.
- No tier holds a time budget for opening the board or a file. `slow-call.spec.ts` checks only that a slow call shows progress.

## 7. The design canvas is built from the story tests, fixtures and production code, and follows their changes

**Ticket:** sync-design-canvas-with-production.
**Practice:** Stories hardening (the canvas plays the stories' scenarios) and BDD hardening (the render pipeline's specs).
**Evidence:** these commits added each stage of the pipeline, in `cdd_guidance/practices/ux/model/claude_design/`:
- **Fixtures from the story code.** The render builds the active pattern's fixtures bundle from the story tests into `project/fixtures/canvas-fixtures.js`, and stops with *FixturesNotBuilt* when it cannot be built (`project_story_canvas.py`).
- **Screens on those fixtures.** Each screen loads the scenario's fixture and hands its markup every object the scenario bound (`fixture_screen.py`, `story_screen.py`).
- **Production views on the canvas.** A screen can mount the product's own production view, bundled with esbuild, with a React shim, `fetch` answered by the project's `canvasRoutes` running the domain operation on the fixture's objects, and the product's CSS scoped to the screen's frame (`mounted_view.py`, `mounted_view/`).
- **Files traced to production.** Every file a version's screens load is copied into the version and traced back to the product's code (`screen_sources.py`, `screen_files.py`, the rule `screen-files-from-production`).
- **Values checked before publishing.** The screen walk renders each screen at every step group and looks for every value the steps name; publishing a version is refused over a miss the person has not accepted (`screen_walk.py`).
- **Changes followed.** A UX map link to a step that was reworded or moved is re-linked by identity, kept as stale, or dropped, and reported (commit 6f29ac682, *SliceLinks*). Each change renders into the working version, or a new version copied from the last published one.

Most of this is covered by its own specs, including heavy ones (`mounted_view_heavy_spec.py`, `screen_walk_heavy_spec.py`, `project_story_canvas_heavy_spec.py`). Nobody has tested the whole chain as a person uses it: change a story test, an example table, a fixture or a production view, render again, and check that the canvas shows the change, keeps what it should, and refuses to publish what it cannot show. Five of these commits are from 2026-12-05.

## 8. The UX map lives in the graph's JSON format and renders a whole canvas with no project script

**Ticket:** ux-map-in-the-graph-s-json-format-rendered-whole-in-canvas-mode.
**Practice:** BDD hardening.
**Evidence:**
- `ux.json` can be the UX map's slice of the knowledge graph, and the canvas carries the graph in its own folder (0848c2b54).
- The map names what its screens are drawn with as facts on the graph: `theme`, `prototype_screen` and `production_views` on the map, and `view` on a screen (*CanvasConfiguration*, 1a4b82826).
- `ux.render_story_canvas` renders any project's canvas through MCP on the session's graph, and the project script `mockup.py` became the UX map `mockup.json` (1a4b82826, e10975918).
- Board comments on a design canvas are answered through the graph (4acea8442, b8e14cd2b).

The ticket's handoff says it was left in Implementation, so its scenarios and story tests may be thin. A project that never had a script, one whose map lacks one of these facts, and a map edited while the canvas is open have not been tried.

## 8b. No link between nodes by word matching

**Release:** 1.3.0, a requirement the person set on 2026-12-06 (card 9c994c2b9f3c).
**Practice:** Stories and BDD hardening, across every practice's graph reading and every view.

A node of the knowledge graph links to another node only through a link its source wrote: a markdown link to a heading or anchor, an identity the node carries, or an edge the graph already holds. Nothing in the code base links two nodes, or decides which node a click, a comment, a step, a screen or an example refers to, by comparing their names, words, titles or labels, in any case, as a substring, through a regular expression over prose, by fuzzy matching, or by picking the node a word names most often. Word matching links nodes that only share a name, such as two classes called `Line` or a book's title in another story's step, and it breaks silently when someone rewords a step or renames a class, so every view then shows links that were never written.

When a source has no explicit link, the two nodes stay unlinked and the gap is reported, so the person adds the link or the identity. A code identifier (a call, a type hint, an import) counts as a link the code wrote only when it is resolved inside the identity the code gives it, its file, its imports and its class, never by its name alone and never by a guess.

**Evidence:** `word-matched-links.md` lists 44 places that link nodes by matching words and 8 that resolve code identifiers by name or by a guess, each with its owner robot.
