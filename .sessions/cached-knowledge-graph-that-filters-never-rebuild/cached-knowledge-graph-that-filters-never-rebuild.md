# Cached knowledge graph that filters never rebuild

A format or filter change works from the graph already built and never rebuilds it; a file change re-reads only that file and re-links its edges.

Plan: harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md (b4b14fe11, branch ui-fixes-as-i-use-it). Today a format toggle takes 18-47 s and a one-file change 25 s; target under 0.5 s and under 3 s.

Differential spec harness/graph/graph_incremental_heavy_spec.py (482bb82bc) shows today's Graph.refresh equals a full build for only 4 of 17 edits. Fix refresh first, faults hit on every refresh: stories only in scenario files dropped; BDD spec subject flips; model-document nodes keep stale written_in. Then cross-file relinking: module facts on add/delete/rename, renamed class heading, renamed Python operation (model_written on 54 steps), renamed bounded context (4 edges lost), renamed TS file, fact order.

Then the plan's manifest with content hashes, loud fallback to a full build, change check (a git checkout is caught), whole graph with filters only, rules cut to those a change reaches, timings. Not built yet: the 30-edit random sequence and the same-findings validate check.

The person said: it can't introduce bugs.

## Live graph in the work: generate refreshes and judges, Fix is its own action

Moved here on 2026-11-30 from the backlog item Judge And Fix Work From Chat Bar And Board, which is deleted. It belongs with this ticket because each story needs a cached graph that a refresh keeps exact: once refresh is cheap and correct, the graph can be live in every session, and nobody has to run validate to see violations.

**Outcome:** the graph loads when a session opens and shows every violation; generate refreshes the knowledge graph and judges the rules itself; Fix is an action of its own on a rule, a file or every violation; Validate runs on its own only as a slash command; the chat bar opens the active ticket's card and tiles in a side panel.

The person's notes: "better graph integration - eg load up from on session open show all violations as a result of graph no need for explicit run" (board-enhancements.md); "Validate on save: when an artifact in a session changes, run the graph rules and update the band" (mod-ideas.md). Built already: Attach Violations To Latest Graph (a graph refresh records each violation on its node).

Dropped earlier as duplicates of File Manager Complete's stories: Count Fidelity Violations From Live Graph, Count Session Violations From Live Graph, Fix Graph Violations From Files App and Fix Graph Violations From Chat Bar.

### Story: Load Graph And Show Violations When A Session Opens

*Session*. Opening a session loads its cached graph and shows every violation the graph's rules find on the board and the chat bar, with no validate run. A file changed in the session refreshes only that file and updates the counts.

### Story: Refresh Graph After Generate

*Generate*. Requested 2026-11-06 ("generate --> load refreshed graph based on changes immediately"): when generate writes a fidelity's files, the knowledge graph refreshes those files at once, without a separate load or Validate run. Built (checked 2026-11-10): generate tells the agent to call validate afterwards, and validate refreshes the graph (`generate.py:32-33`, `graph.py:1397`). Missing: generate refreshing the graph itself.

### Story: Judge Rules During Generate

*Generate*. Requested 2026-11-06 ("judge validation must be part of generate, merge the two actions"): generate ends with the agent's rule-by-rule judgment of what it wrote, saved with the graph's hits, so a generate counts as generated and validated. Built (checked 2026-11-10): generate ends by calling validate, which runs the AI judgment and saves it with the graph hits (`generate.py:32-36`, `validate.py:80`). Missing: one action; validate is still a separate call, log line, and board and chat bar action.

### Story: Fix Graph Violations

*Agent*. Requested 2026-11-06 ("/fix is a first class action; fix rule; file; default across all rules / files"): Fix is an action of its own: on one rule, on one file, or by default on every violation of every rule in every file, reading the violations from the latest graph.

### Story: Validate Fidelity On Demand

*Agent*. Requested 2026-11-06 ("validate still exists as independent action"; "validate is a slash command story only now"): Validate runs on its own on any files only as the `/actions-validate` slash command, and its report is saved as today; the board and the chat bar have no Validate, since generate judges the rules. Built (checked 2026-11-10): `/actions-validate` runs and saves its report. Missing: validate is still on the board tiles (`action-bar-view.tsx:64-70`) and in the chat bar's stage actions.

### Story: Open Board Side Panel From Chat Bar

*Person*. Requested 2026-11-06 ("chat band -> board side panel"): the chat bar opens the active ticket's board card and tiles in a side panel beside the chat.

Order: these come after the cache work above (refresh exact, manifest, filters only), since each relies on a refresh that equals a full build. The stories also sit on the story map, harness/.context/stories/story-map.md, under Connect Sessions Across Channels And Apps → Check Work In Generate, and Connect Chat Bar Board And Story UI.

## Story explorer and canvas comment stories: done

Moved here on 2026-11-30 from the backlog item Integrate Stories With The Canvas Explorer, marked done. Each was checked against its story test or commit on 2026-11-30; they are kept here as a record, not as work to do.

- **Done: Comment On A Story Card** and **Done: Change Story Code From A Canvas Comment.** A comment on a design canvas's story explorer row is answered through the knowledge graph: the anchor names the story, scenario, step or example, and the graph gives the file that holds it and the screens that show it; the file is changed and the canvas rendered again (commit 4acea8442, `cdd_guidance/actions/render/canvas_comment.py`).
- **Done another way: Give Each Map Card A Stable Node Id.** The comment's anchor finds the node by its row label and location on the graph, not by a `data-node` id on each card.
- **Done: Test Story Explorer On Session Story Map, Play The Next Story, Hide And Show The Story Panel, Return To Story UI Map** (feature Play Stories In The Explorer), each with a story test.
- **Done: Open The Explorer At A Story, Scenario And Step, Collapse And Reset The Story Tree, Keep The Selected Story In View, Copy A Request To Open A Story In Its File, Pick An Outline Scenario's Example** (feature Navigate The Story Tree), in the design canvas explorer (`explorer.dc.html`) with story tests.
- **Done: Show Design Canvas Screen As Explorer Frame, Choose The Screen For A Step, Join A Step Without A Screen To The Next Step, Show A Screenshot When No Screen Runs, Keep Each Screen's Own Stylesheets** (feature Frame Design Canvas Screens In Explorer), in the design canvas explorer.
- **Done: Invoke Story Explorer In Session Context**: the board opens the story explorer on the ticket's story map, framed by its design canvas screens.

The original stories planned these again in the Story UI app; that move is not part of this record.
