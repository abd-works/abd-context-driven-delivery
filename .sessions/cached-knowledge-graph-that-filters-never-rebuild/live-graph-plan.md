# Live graph in the work: plan

Card ff8fa897faf2, Rivet. Phase 1 (this plan, the story map) is done; phase 2 builds the six stories in the order below, and starts only when the lead says the cache cards each story waits on are done.

**Sources read:** the ticket's section "Live graph in the work" (`git show main:.sessions/cached-knowledge-graph-that-filters-never-rebuild/cached-knowledge-graph-that-filters-never-rebuild.md`); CDR 0005 (`harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md`); the root `.context/story-map.md` (Connect Sessions Across Channels And Apps, Review Graph Violations In Files App, Validate Fidelity Outputs On Board, Load And Save Graph); the scenarios in `story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md`, `.../connect-chat-bar-board-and-story-ui/connect_chat_bar_board_and_story_ui_story.test.md` and `story_tests/review-generated-work-in-file-viewer/review-graph-violations-in-files-app/review_graph_violations_in_files_app_story.test.md`; `cdd_guidance/actions/generate/generate.py` and `generate.md`; `cdd_guidance/actions/validate/validate.py`; `space/session/validation/validation_judgment.py`; `harness/guidance/action_catalogue.py`; `space/kanban/board.py` (`Stage.actions`) and `space/kanban/ticket.py` (`FidelityProgress.next_action`, `violation_count`); `space/session/session_graph.py`; `space/session/sessions.py` (`CallSessions`); `space/kanban/app/src/kanban/ticket/action-bar-view.tsx`; the chat bar under `harness/chat-ui/pane/hooks/` (`chat-bar/fidelity-progress-client.ts`, `chat-bar/action-picker-client.ts`, `health/app-client.ts` `openAppBesideChat`, `register.ts`); the TDD rule `flow-chosen-before-code` (`.claude/rules/practices/tdd.md`).

## Where each story sits on the map

All six sit under the epic **Connect Sessions Across Channels And Apps** in `.context/story-map.md`.

| # | Story | Sub-epic | On the map before |
|---|---|---|---|
| 1 | (S:system) Session --> Load Graph And Show Violations When A Session Opens | Check Work In Generate | **Added** by this card, first in the sub-epic, plain text until its scenarios are written |
| 2 | (S) Generate --> Refresh Graph After Generate | Check Work In Generate | Already there; "rebuilds" changed to "refreshes", the CDR's word |
| 3 | (S) Generate --> Judge Rules During Generate | Check Work In Generate | Already there |
| 4 | (S) Agent --> Fix Graph Violations | Check Work In Generate | Already there |
| 5 | (S) Agent --> Validate Fidelity On Demand | Check Work In Generate | Already there |
| 6 | (S) Person --> Open Board Side Panel From Chat Bar | Connect Chat Bar Board And Story UI | Already there |

Why story 1 goes under Check Work In Generate: the sub-epic already holds the other live-graph stories (Attach Violations To Latest Graph, Check Graph Rules When An Artifact Changes), its epic's description says violations are read straight from the graph, and the ticket names this sub-epic as the stories' home. Load And Save Graph under Map Work Into Knowledge Graph was the other candidate; it already holds nine stories, the most a sub-epic holds, and it describes the graph app's loads, not a session's. Check Work In Generate now holds seven.

Story 1 is the load; the counts it shows are two stories already on the map under Review Generated Work In File Viewer → Review Graph Violations In Files App: **Count Session Violations From Live Graph** (chat bar dots) and **Count Fidelity Violations From Live Graph** (board tiles). Story 1 is not done until both are, so phase 2 builds them with it (decision D1 below).

## The flows, as the TDD rule chooses them

**Flow A**: a boundary crossed for the first time, or a feature built for the first time: run it for real end to end, with its error cases, have the person verify it, capture it in a heavy or e2e test that holds those cases, then write the stubbed unit tests. **Flow B**: a heavy or e2e test already runs every boundary the change touches: write the unit test, see it fail for the right reason, then write the code.

What runs each boundary today:

- **Graph worker** (server to the worker process that builds the graph, CDR 0001): `harness/graph/graph_incremental_heavy_spec.py` and the never-stale and fallback heavy specs on card e1155ef8f1aa (`space/session/session_graph_heavy_spec.py`).
- **Board app** (browser to the cdd server): the Playwright story specs under `story_tests/move-work-forward-on-session-board/`, among them `see-work-on-session-board.story.ui.spec.ts`, `generate-fidelity-outputs.story.ui.spec.ts` and `validate-fidelity-outputs.story.ui.spec.ts`.
- **Chat bar** (the `chat-ui` mod to the cdd server): only `claude plugin test` specs (`*.test.ts`), which stub the server. No heavy or e2e test runs the real mod against the real server (the one surface spec is retired: `.retired/harness/kanban/kanban_surface_heavy_spec.py`). So every chat bar change is Flow A.
- **Agent to an action's MCP tool** (generate, validate): `cdd_guidance/actions/validate/validate_heavy_spec.py` and `validate_practices_heavy_spec.py` call validate for real; nothing calls generate for real, and no live agent spec runs (every `*_agent_spec.py` is retired).
- **Installer** (an action's `@skill` and `@mcp` published as `/actions-...` and an MCP tool): `cdd_guidance/actions/named_arguments_heavy_spec.py` and the installer's heavy specs.

## 1. Load Graph And Show Violations When A Session Opens

**Waits on:** 95d007820cda (`SessionGraph.current()`), a47a3fba1e59 (the whole session graph, filters only) and 7a38529bb0cb (loud fallback, so a rebuild says why). Without the whole graph the counts are only of the files some viewer listed; without `current()` the load cannot tell what changed since the graph was saved.

| Boundary | Flow | Why |
|---|---|---|
| A session opening (a chat's check-in, `sessions.switch`, a board command naming the session) starts `SessionGraph.current()` in the graph worker, without holding the opening up | **A** | No path opens the session's graph at session open today: `SessionGraph.graph` opens it on the first tool that asks. New feature, new trigger of the worker |
| The live graph's violations become `FidelityProgress.violation_count` (`space/kanban/ticket.py`), in place of the latest report's | **A** | Same run as above: the count's source moves from the report to the graph, a first-time path from the session graph into the board's progress |
| Board tiles show the counts (`board.show` to the board app) | **B** | The Playwright story specs already run the board against a real server; add the count example to `see-work-on-session-board.story.ui.spec.ts` (or the Count Fidelity Violations From Live Graph story spec), see it fail, then change the code |
| Chat bar dots show the counts | **A** | No real-surface test of the chat bar |

**Error cases to run for real in Flow A** (from `edge-and-error-cases-have-scenarios`; each becomes a scenario of story 1 in `check_work_in_generate_story.test.md`):

- no `graph.json` in the session's work folder: the whole graph is built, the bar and the board say it is reading, and the counts appear when it ends;
- a `graph.json` that cannot be read or is in an older shape: rebuilt whole, with the reason shown (7a38529bb0cb's `rebuilt_because`);
- a build that fails: the board and the chat bar say the graph could not be read and show no counts, never the old ones (`fail-loud-on-mcp`);
- a session with no practice switched on: nothing is loaded and no count shows;
- a second session opened while the first is loading: each session keeps its own graph, and the first load's answer never lands on the second session;
- a file changed after the load: only that file is refreshed and the counts follow (the ticket's second sentence; it overlaps Check Graph Rules When An Artifact Changes, which already refreshes on each Edit or Write).

**Specs and tiers:**

- Scenarios: a new `## Story: Load Graph And Show Violations When A Session Opens` section in `story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md`; the map's story then links to it.
- Heavy, written after the person verifies the real run: `story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/load-graph-when-a-session-opens.story.server_heavy_spec.py` (named as the editor-apps sub-epic names its server tier), opening a session on a throwaway project through the cdd server and reading `board.show`, holding each error case above.
- Board e2e: the count example in the board's Playwright story spec (Flow B).
- Chat bar: a `claude plugin test` example in `harness/chat-ui/pane/hooks/chat-bar/` that the dots draw the counts `board.show` answers, and the reading state while the graph loads. The real-surface capture is decision D2.
- Unit, last: `space/session/session_graph_spec.py` (opening asks `current()` once, in the background; a counting fake build), `space/kanban/kanban_spec.py`, which tests `violation_count` and `next_action` today (the count is the graph's violations of the fidelity's files, without accepted ones, plus the judged findings of story 3).

## 2. Refresh Graph After Generate

**Waits on:** 95d007820cda (`current()` finds what generate wrote by hash, so no list of paths has to be trusted) and 7a38529bb0cb.

| Boundary | Flow | Why |
|---|---|---|
| The agent, following generate's instructions, ends by calling generate's own closing tool, in place of validate | **A** | A feature built for the first time; nothing calls generate for real today |
| Generate's closing tool refreshes the session graph (`SessionGraph.current()`) | **B** | The refresh path is held by the differential spec and, once e1155ef8f1aa lands, the never-stale spec; generate only calls it |
| The installer publishes the new closing operation (`@mcp`, and whether it is also a `@skill`) | **B** | `named_arguments_heavy_spec.py` and the installer heavy specs run every published operation; add the operation's example there first |

**Error cases:** generate wrote nothing (nothing refreshed, the answer says so); generate wrote a file no practice reads (refreshed nothing, said so); a file outside the session's root (refused with the path, as validate refuses it today); the refresh fails (the loud fallback rebuilds whole and the answer says why); a second generate in another chat while one refresh runs (waits on `reads.changing`, never reads half a graph).

**Specs and tiers:** scenarios already in `check_work_in_generate_story.test.md` (two), plus the error cases; heavy `cdd_guidance/actions/generate/generate_heavy_spec.py` calling generate and its closing tool through the cdd server on a throwaway project; unit `cdd_guidance/actions/generate/generate_spec.py` with a fake session graph.

## 3. Judge Rules During Generate

**Waits on:** story 2 (its closing tool is where the judgment lands) and 95d007820cda.

| Boundary | Flow | Why |
|---|---|---|
| Generate's closing tool answers with the graph's hits and the judging instructions (what `Validate.validate` answers today), and the agent writes its judgment into the report as `validate.md` asks | **A** | One action in place of two is new: one call, one `generate` line in the session log, one report saved with the graph's hits. Built in the same real run as story 2 |
| The action catalogue's steps become generate alone (`ACTION_CATALOGUE.steps`, `checking_step`, `needing_output`), and a fidelity is done when its latest generate's judgment and graph hits leave no violation (`FidelityProgress.next_action`, `Ticket.is_done`) | **B** | Known area: `harness/guidance/action_catalogue_spec.py` and `space/kanban/kanban_spec.py`, with `space/kanban/ticket_work_heavy_spec.py` running a ticket's work through real sessions; write the failing unit examples first |
| Board tile shows the fidelity done after a judged generate | **B** | `generate-fidelity-outputs.story.ui.spec.ts` |
| Chat bar's action button names the next action | **A** | No real-surface test of the chat bar |

**Error cases:** a judgment never written (the generate counts as generated, not validated, and the next action says so); a judgment that fails a rule (the fidelity stays not done, the count includes the judged findings); a judgment that calls a graph hit noise (left out of the count, as today's report does).

**Specs and tiers:** the scenario already written, plus the error cases; heavy in `generate_heavy_spec.py` (the closing call saves a report with the graph's hits and logs one `generate` line); unit in `generate_spec.py`, `harness/guidance/action_catalogue_spec.py`, and `space/kanban/kanban_spec.py`.

## 4. Fix Graph Violations

**Waits on:** 95d007820cda (read the latest graph, refreshed first) and a47a3fba1e59 (a fix by rule or by default needs every file's violations, not a viewer's listing).

| Boundary | Flow | Why |
|---|---|---|
| A new Fix action (`cdd_guidance/actions/fix/`, a `GuidanceAction` with `@skill`, `@mcp`, `@agent_instructions`), published as `/actions-fix` and `fix.fix` | **A** | A new action toolset is a new module seam and a new published skill |
| Fix reads the violations of a rule, a file, or every one from the session graph (the checked hits and the judged findings, leaving out the hits a judge marked false positives; decision D5), and asks the agent to fix them (reusing `Graph.fix_prompt` and `ViolationCorrections`, which the Files app's Fix buttons already use) | **B** | The fix prompt is built and unit-tested today (`session.graph_fix_prompt`); only the caller is new |

**Error cases** (two scenarios already written, plus): no violations (no fix is sent, the answer says the graph holds none there); a rule no listed practice checks (refused, naming the rules it checks, as validate refuses an unknown rule); a file outside the session's root, or one the graph does not read (refused with the path); a stale graph (refreshed by `current()` first).

**Specs and tiers:** scenarios in `check_work_in_generate_story.test.md`; heavy `cdd_guidance/actions/fix/fix_heavy_spec.py` calling `fix.fix` through the cdd server on a throwaway project; unit `cdd_guidance/actions/fix/fix_spec.py`; the installer example in `named_arguments_heavy_spec.py`. Phase 2 needs the lead to reinstall (or allow `scripts/install.py`) before `/actions-fix` can be run for real in a chat.

## 5. Validate Fidelity On Demand

**The person's decision (2026-11-30), replacing the card's "take Validate off":** Validate disappears from nothing. It stays on the board tiles, the chat bar's stage actions, the Files app's file menu and `/actions-validate`. Since the graph already holds the checked hits, Validate's job changes. It does three things:

1. It sends judges over the graph's violations to find the false positives among them.
2. It runs the judged-only rules, the ones the graph only lists candidates for.
3. It puts the result of both into one report.

**Waits on:** story 1, so the graph's violations are there without a validate run, and story 3, so the judgment it shares with generate exists.

| Boundary | Flow | Why |
|---|---|---|
| Validate reads the checked hits from the session graph (`current()`), has a judge confirm each one or mark it a false positive, runs the judged rules, and saves one report holding the confirmed hits, the false positives with the judge's reason, and the judged findings | **A** | Validate has never read hits from a cached graph or judged checked hits; run it for real on this repository first |
| The board tile, the chat bar's picker and the Files app's file menu keep Validate; each opens the one report | **B** | The board's `validate-fidelity-outputs.story.ui.spec.ts` and the Files app specs already run these controls; change their examples to the new report first |

**Map changes this story brings in phase 2:** rename the story to say what Validate now does (for example "Judge Graph Violations And Report"), and rewrite its scenarios. Every Validate story on the board, the chat bar and the Files app stays.

**Specs and tiers:** the scenario rewritten first; `validate_heavy_spec.py` changed to the new report; unit specs for the false-positive marking and the consolidated report.

## 6. Open Board Side Panel From Chat Bar

**Waits on:** no cache card. It is last because the card's order puts it last; it could be built at any time.

| Boundary | Flow | Why |
|---|---|---|
| A board control on the chat bar opens the board app beside the chat through `app.open` and Claude's Browser pane (`openAppBesideChat`, which the health panel's app buttons already use) | **A** | A new control, and no real-surface test of the chat bar or of the Browser pane |
| The board page opens on the active ticket, its tile outlined (the scenario's "thick orange outline") | **B** | `see-work-on-session-board.story.ui.spec.ts` already asserts it ("Outline the active ticket": the checkout-flow card has a thick orange outline); add the side-panel opening's example there |

**Error cases:** the board app does not start (the failure shows on the chat bar's failure line, as the health panel shows it); the Browser pane refuses the page (its reason shown, the link kept); no active ticket (the board opens with no tile outlined).

**Specs and tiers:** the scenario already in `connect_chat_bar_board_and_story_ui_story.test.md`, plus the error cases; `claude plugin test` in `harness/chat-ui/pane/hooks/chat-bar/`; the board's Playwright spec for the outline (Flow B); the real-surface capture is decision D2.

## Build order and tiers

1. Story 1 with Count Session Violations From Live Graph and Count Fidelity Violations From Live Graph.
2. Stories 2 and 3 in one Flow A run, since one closing call refreshes and judges; then their unit specs.
3. Story 4.
4. Story 5.
5. Story 6.

After each story: the unit tier (`scripts/test.ps1 -Suite unit`). The heavy specs each story adds run once that story's Flow A run is verified; the whole heavy tier and the board's Playwright e2e run once at the end, as `.claude/rules/test-timing.md` says, and only when the lead asks, since heavy and e2e specs are not run unasked.

## Decisions for the lead or the person

- **D1. Answered by the person:** yes. Count Session Violations From Live Graph and Count Fidelity Violations From Live Graph are built with story 1, on this card.
- **D2. Answered by the person:** the chat bar has no real-surface test, as before. Each chat bar change is still run for real and checked by the person (Flow A). Its capture is the person's check plus `claude plugin test` and the server-tier story specs. No chat bar surface heavy spec is written.
- **D3. Answered by the person:** Validate disappears from nothing. It has judges review the graph's violations to find false positives, runs the judged-only checks, and puts everything into one report. Story 5 is rewritten to match.
- **D4. Answered by the person:** generate ends with a new closing operation on the Generate toolset: one action, one log line, one report, and it works with no chat bar open.
- **D5. Answered by the person:** Fix works on both the checked hits and the judged findings. Story 3 saves generate's judgment with the graph's hits, so both are in the graph, and Fix reads both from the latest graph. It leaves out a hit a judge marked a false positive.

## Phase 1 record

- Story map: one story added (Load Graph And Show Violations When A Session Opens), one word changed in Refresh Graph After Generate. No production code or tests written.
- Map validation: `validate` and `render` refuse `.context/story-map.md`, because this session's root is `harness/graph` and both refuse a path outside it. The Stories graph rules were run instead with `graph.load_files` on the project with `.context/story-map.md`, then `graph.return_nodes` with violations only: the new story, Check Work In Generate and Connect Sessions Across Channels And Apps break no rule. The map's other hits were there before this edit and lie outside these stories' sub-epics (for example `child-count-fits-layer` on Review Generated Work In File Viewer, `story-scenarios-at-most-seven` on six stories). Under the epic, the scenario files hold four older hits: `outline-requires-many-permutations` on Fix runs on the scope the Person picks and on Creating a ticket from an increment, `but-marks-missing-state` on a Given of the increment scenario, and `step-says-more-than-an-example-name` on a Given of Check Graph Rules When An Artifact Changes. Phase 2 fixes the first one, in story 4's scenarios, when it adds the error cases.
- `story-map.drawio` is not redrawn yet: `render` refuses the map for the same root reason. Redraw it from a session whose root holds `.context/`, or widen this session's roots, before the branch merges.
