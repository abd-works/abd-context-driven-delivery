# View inventory: what reads the knowledge graph, and what parses on its own

Ticket every-view-reads-the-knowledge-graph, 2026-11-30. Read from the code on branch every-view-reads-the-knowledge-graph (cut from knowledge-graph-improvements); nothing was run. Line numbers are from that tree.

**GRAPH** means the view reads a graph node, edge, fact or the graph's `Filter` (`harness/graph`, the session graph tools, a saved `graph.json`). **OWN** means the view, its server, or a helper reads files, regexes markdown or code, globs folders, or matches names itself. Each OWN item is marked **(ii)** when it links nodes or reads a content attribute the graph has or should have, and **(i)** when it is a render legitimately parsing its own source format to convert it, or plumbing with no node in it.

## Headline

Every **(ii)** entry below is marked done with the card and commit that moved it onto the graph (card 2e38a22a22a1, Bolt).

| View | Associations from the graph | Own parsing that should be the graph |
|---|---|---|
| Graph app | Tree, relationships, rules, source, filters: all graph | Calls in source (`CallCatalog` regexes); heading folds |
| Files app | Graph view, step callouts, broken rules, node ranges, callout filter (`FileViewFilter` is the graph's `Filter`) | Markdown link callouts; call/class callouts; folds (graph folds sent but unused); 3 heading-anchor copies; heading-above span; call-site line; `violations_of` from report files |
| Kanban board | Saved-graph violations, overlay registry | File → fidelity by glob; judged findings by regex on report markdown; violation source lines read from the file |
| Story editor (Story UI) | None | Whole tree re-parsed by the format adapter; story → tests by name; ticket → stories from the idea file's headings; increment → stories by name |
| Chat bar | Graph validate on a changed file; overlays | Everything via `board.overview` (as the board); changed file → fidelity by declared globs |
| Story explorer and design canvas | None in practice: `ProjectStoryCanvas` builds no graph, so even its one graph lookup (`shownOn`) never runs | Hierarchy, steps, screens, step → class (class cards), class members and links, example tables, example rows, realization, `path:line` |
| Whiteboard and drawio renders | `Story.screens` via `shownOn`, but empty on a map read from file text | Story → its file (`StoryMapLinks`); class → its heading (`ClassModelLinks`, by name) |
| Render action and adapters | BDD's graph adapter; canvas comment anchor → node | Canvas comment node → markdown file/line by walking files; everything else is (i) format conversion |

Every node filter goes through the graph's `Filter` (card 7c138d1bbdb9): the Files and Graph apps through `SessionGraph.viewed` and `FileViewFilter`, the Story UI's ticket scope through `Filter` `identities` on the session's graph as the map was shown (`OpenedStoryMap.in_scope`), and the canvas's UX map file through the filter's file test (`CanvasGraph._kept`). The board and the chat bar hold no node filter: their chips, switches and dots choose the session's guidance selection, which Python sends.

## 1. Graph app (`harness/graph/app`, `explorer.py`, `file_lines.py`)

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| Practice trees, children, relationship groups, `children_left_out` | GRAPH `explorer_trees` / `explorer_branch` | `explorer/explorer-filter.ts:375-389`; `graph.py:811-829` | |
| Node → rules → violations | GRAPH `GraphRulesCollection` | `graph/explorer-trees.ts:35-54` | |
| Node source (file, text, lines) | GRAPH `graph.source` → `NodeSource`, `FileLines` | `explorer/source-pane.ts:276-291`; `explorer.py:245-291` | |
| Filters: practice, node type, connector, rule, violations | GRAPH `filter_choices` + `Filter` | `filter/filter-selection.ts:204-220` | |
| Overlays | GRAPH `set_overlays` | `explorer/overlays.ts:180-227` | |
| **(ii)** Calls / class mentions in source text — **done**, card 4d7f40a13e27 (Nova), d59853642: `invokes` / `dependsOn` edges with their call-site line; CallCatalog deleted | OWN `CallCatalog` regexes (`MEMBER_CALL`, `BARE_CALL`, `variableTypes`), hard-coded `CLASS_KINDS` | `source/call-expansion.ts:41-283`; `SourceView.tsx:143-153` | `invokes` member → member (`clean_engineering/reading/call_links.py:164`) with a call-site line fact; `dependsOn`; `reading.class_types` |
| **(ii)** Markdown heading folds — **done**, card 59bc0c70dc70 (Pike), 9485774a0: heading folds from the File node's sections | OWN regex `^(#{1,6})\s` | `source/source-folding.ts:14-59` | `Source` ranges of nodes read from headings |
| (ii, minor) Decorator-aware unfold — **done**, card 59bc0c70dc70 (Pike), 137390ff0: folds the session's graph gives the file | OWN regex `^\s*@` | `source-folding.ts:62-74` | node range without decorators |
| (ii, minor) Kind labels and icons — **done**, card 7f8b9ec61c8f (Bolt), a92664630: display-label fact of each practice | OWN `KIND_LABELS` map | `labels/kind-mark.tsx:4-60` | a display-label fact per practice node type |

## 2. Files app (`harness/files_app`, `space/session/files/*`)

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| Graph view tree, node rules, node → file ranges, rule → violation lines | GRAPH | `session_explorer.py:419-478`; `files/files-graph.ts` | |
| Story-test step → invokes / observes callouts | GRAPH `edges.from_parent("invokes"/"observes")` | `session_file.py:304-329` | |
| Callouts narrowed by the filter | GRAPH `Filter` (`FileViewFilter`) | `file_view_filter.py:165-216` | |
| File → broken rules (chips, marks, Fix) | GRAPH saved graph / session graph | `session_file.py:375-461` | |
| **(ii)** Markdown line → linked heading section (story → scenario, term → class), missing link / heading — **done**, card 59bc0c70dc70 (Pike), fcecea459 and 924e5445c: link callouts from `names` and `links` edges | OWN `_FILE_LINK`, `_HEADER_LINK` regexes + `MarkdownText.anchored_lines` | `session_file.py:36-40,335-373` | `names` / `namedBy` (built by `stories/model/term_links.py:106` from the same links), target node `Source`; story `places`; a new `links` edge for doc → doc links |
| **(ii)** Code line → called operation / class — **done**, card 4d7f40a13e27 (Nova), d59853642: as the Graph app | OWN `CallCatalog` (as Graph app) | `call-expansion.ts`; `files/file-view.tsx:119` | `invokes` + call-site line |
| **(ii)** The line inside a step that names the target — **done**, 3b1603aab: the line a step names its target on is the edge's `named_on` fact, read by the Stories reading (StepLines) | OWN `StoryTestCode.line_naming`, `\bname\b` | `file_steps.py:25-87` | call-site line fact on `invokes` / `observes` |
| **(ii)** Selected story's span stretched to its heading — **done**, card 7f48ea901256 (Rivet), f61fd940f: the story's `headed_in` fact; `_heading_above` deleted | OWN `NodeSpans._heading_above` re-reads headings, matches name | `node_spans.py:260-267` | the story node's `Source.start_line` is its heading |
| **(ii)** Code folds — **done**, card 59bc0c70dc70 (Pike), 137390ff0: `SessionFile.folds` read; code-outline regexes deleted | OWN `code-outline.ts` class/def regexes; graph `SessionFile.folds` is sent and never read | `files/code-outline.ts:8-50`; `file-source-view.tsx:45-53`; `session_file.py:285-302` | `SessionFile.folds` |
| **(ii)** Markdown heading folds — **done**, card 59bc0c70dc70 (Pike), 9485774a0: as the Files app | OWN (as Graph app) | `source-folding.ts:14-59` | heading node ranges |
| **(ii)** Heading anchors, three TS copies + Python — **done**, card ed66bf6eeaa0 (Pixel), ad977489a, and card 59bc0c70dc70 (Pike), 924e5445c: the session finds the heading an anchor names | OWN | `drawio-link.ts:274-296`; `markdown-page.ts:185-199`; `rendered-callouts.ts:427-435` | node lookup by `Source` |
| **(ii)** "Display violations" for a file/folder — **done**, card 280246a17d86 (Sparky), c0de76efe: `ticket.violations_of` from the graph's nodes | OWN saved report files, `Report.within` | `space/kanban/ticket.py:749-751,961-966` | `return_nodes({paths, violations: true})` |
| (ii, lower) File list → fidelity — **done**, card e74e14da7739 (Sparky), 0ce320769: FidelityFiles from the graph's nodes | OWN declared-output globs | `space/kanban/ticket_choices.py:44-62` | nodes' source files per practice and fidelity |
| (i) Folder tree, canvas version name, rendered markdown, file language | OWN, presentation | `files/file-bar.ts`; `markdown-page.ts` | — |
| Own filters: stage / practice / format chips, This session / All files, Rules / Cross-file toggles | OWN session guidance selection | `files/guidance-selector.ts`; `files-page.ts:180-294` | the node filter's practices / paths |

Observed from the code, not run: step callouts are only computed when Rules or Cross-file is on, or a node is selected (`session_file.py:310`, `files-page.ts:407`).

## 3. Kanban board (`space/kanban`, `space/kanban/app/src`)

The TypeScript apps are thin clients over the Python tools (`cdd-routes.ts:10-13`).

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| Columns, stages, practices, tickets, parent → children, backlog | OWN `board.json`, guidance catalogue, `session.json`, idea file, backlog globs | `board.py`; `ticket.py:491-528`; `backlog_folder.py:41-44` | — (workflow, not graph content) |
| Fidelity progress state, next action | OWN session-log text | `ticket.py:1125-1141,1245-1260` | — (workflow) |
| Violations per rule (graph hits) | GRAPH saved `SavedGraph.violations` | `report.py:462-485` | |
| Overlay choices, graph widget | GRAPH overlay registry; opens the Graph app | `ticket_choices.py:91-104`; `file-views-view.tsx:27-40` | |
| **(ii)** Judged findings (rule, file, line) — **done**, card 280246a17d86 (Sparky), db0295fd7: judged findings saved as violations on the nodes they judge | OWN regexes on report markdown (`Judgment.from_report`) | `space/session/validation/validation_judgment.py:12-77`; `report.py:487-500` | judged findings saved as node violations in the saved graph |
| **(ii)** Source lines around a violation — **done**, card c1328fab93b4 (Rivet), a7386ffba: `Source.numbered_lines` | OWN `file.read_text()` | `harness/graph/violation.py:225-231` | `graph.source(node_id)` |
| **(ii)** Fidelity → files; root files' fidelities; has output; format "made" — **done**, card e74e14da7739 (Sparky), 0ce320769; UX files by content, card c277e8abcfa6 (Dash), 2326745d7 | OWN declared-path globs, `holds`, `practice.claims` | `practice_session_output.py:526-685`; `ticket_choices.py:44-67`; `format_choice.py:30-68` | nodes' source files by practice and fidelity (`Node.source`, `fidelity_read_at`) |
| (ii) Violations in a file or folder — **done**, card 280246a17d86 (Sparky), c0de76efe | OWN `Report.within` | `ticket.py:961-966` | `return_nodes({paths, violations: true})` |
| Filters: hide practices, practice switch, format chips, accepted violations | OWN guidance selection and report | `practice-grid-view.tsx:11-21`; `report.py:393-405` | — (selection, not node filters; checked on card 7c138d1bbdb9) |

## 4. Story editor (Story UI, `cdd_guidance/practices/stories/app`, `stories/model/story_map.py`)

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| **(ii)** Whole tree epic → sub-epic → story → scenario → step → examples, names, text, keyword, story type — **done**, card 3205d50d09df (Bolt), 2d8baac58: `StoryMap.load` answers the graph's map; the save's map as read from the Stories reading, card 4db0ea1b4caa (Bolt), 4e49b967e | OWN: `StoryMap.load` re-parses the file with the format adapter | `story_map.py:1425-1438`; `project_story_files.py:188-195` | Stories practice nodes and their child lists (`decomposedInto`, `scenarios`, `steps`, `examples`, `ands`) and facts. Edits still go through the model object |
| **(ii)** Story → acceptance-test files — **done**, card 75a7d12b6518 (Widget), ad977489a: story tests from the graph (`StoryTree.story_tests`) | OWN: re-reads tests, matches by story name | `stories.py:139-143`; `opened_story_map.py:110-118`; `story_map.py:1088-1092` | the story node's `places` (the reading already merges tests onto stories, `graph_reading.py:218-245`) |
| **(ii)** Ticket → stories in scope — **done**, card 34df4f0329df (Quill), 25be3415f: ticket stories linked by identity | OWN regex `^#+\s*Story:` on the idea file, name match | `space/session/idea_file.py:9,41-60`; `story_map.py:1496-1501` | no edge today; a ticket → story link resolved on the graph |
| **(ii)** Increment → stories — **done**, card d221d526716e (Bolt), 509007b2f: increments and their stories from the graph's increment edges | OWN thin-slice markdown, name match | `markdown/nodes.py:366`; `story_map.py:504-561` | increment nodes and their story edges (check whether the reading has them) |
| (ii, minor) Which file opens by default — **done**, card 34df4f0329df (Quill), 25be3415f: the first story map file the graph read the map from | OWN declared-path glob | `story_map.py:1440-1451` | the file the graph read the map from |
| Not shown: `names`, `shownOn`, `invokes`, `runBy`, violations | — | — | — |
| Filters: ticket scope | GRAPH `Filter` `identities` (`OpenedStoryMap.in_scope`; `StoryMap.scope` sends each linked story and every epic above it; `EpicOnPage.within` keeps only what it names) | `opened_story_map.py`; `story-map-nodes.ts` | done, card 7c138d1bbdb9 |
| Filters: increments, show scenarios, format toggles | OWN layout and guidance selection | `story-map-views.tsx:1003-1666` | — (where a story card is drawn, not which nodes) |

## 5. Chat bar (`harness/chat-ui/pane`)

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| Stage strip, session card, fidelity rows, violation counts, practice dots | `board.overview` (sources as the board); dot roll-up computed in TS | `chat-bar/fidelity-progress-client.ts:28-160` | as the board |
| Changed-file check | GRAPH validate on the file, after OWN file → fidelity by declared globs | `chat-bar/changed-artifact-client.ts:10-28`; `changed_artifact.py:43-59` | the nodes read from that file |
| Overlays | GRAPH registry | `chat-bar/overlay-choices-client.ts` | |
| Sessions, chat name, turns, health | OWN, not graph content | `board-chat/*`; `health/*` | — |
| Filters: shown stages, practice dots, format chips | OWN guidance selection | `chat-bar-client.ts:84-172`; `chat-bar-view.tsx:201-215` | — (selection sent by Python, not node filters; checked on card 7c138d1bbdb9) |

## 6. Story explorer and design canvas (`cdd_guidance/practices/ux/model/claude_design`, `harness/design_canvas`)

Root cause: `ProjectStoryCanvas` reads the story map with `MarkdownStoryMap().read_folder` (`project_story_canvas.py:229-230`), `ux.json` with `JsonUxMap().parse` (`:205`, `:277`), and builds `ClaudeDesignStoryMap(setup=…)` with no graph (`:208`). Its nodes have no practice, so the one graph lookup in the canvas (`shown_on`, `story_canvas.py:504-510`) always falls back to the UX map's own links.

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| **(ii)** Epic → sub-epic → story, scenario → steps, G/W/T text — **done**, card d474cb9d8580 (Gizmo), d150f9a24 and 3b1603aab: StoryCanvasGraph draws the canvas from the Stories nodes | OWN parsed story map | `project_story_canvas.py:225-233`; `story_canvas.py:375-427` | Stories child lists and step facts (populated) |
| **(ii)** Story / scenario `path:line` — **done**, card d474cb9d8580 (Gizmo), 0d0d1c093: `StoryCanvasGraph.place_of`, from each node's Source | OWN `scenario.source`, `story_line()` regex | `project_story_canvas.py:52-58,235-251` | node `Source` |
| **(ii)** Step / scenario / story → screen; screens a scenario derives; context panel — **done**, card d474cb9d8580 (Gizmo), 3b1603aab: `StoryCanvasGraph.shown_on` through `shownOn` edges | OWN `screen.lists(node)` over `ux.json` links (graph `shownOn` only when attached, never here) | `story_canvas.py:73-104,255-260,402-444,504-510` | `shownOn` / `shows*` (populated by `ux/model/graph_reading.py:301-302`) |
| **(ii)** Step → domain term → class card (known case) — **done**, 3b1603aab and card da62fd0aa788 (Dash), a19997795: ClassCards takes terms from `names` and `invokes` edges | OWN `DomainTermLinks(line).targets()` + own path/anchor resolution | `class_cards.py:144-165` | `step.names` (populated by `term_links.py:106`), plus classes reached through `step.invokes` so a class the code calls without a linked term shows |
| **(ii)** Class card title, stereotypes — **done**, card da62fd0aa788 (Dash), a19997795: class name and `stereotypes` fact | OWN heading parse | `class_cards.py:45-55,167-186` | class node name and `stereotypes` fact (exist) |
| **(ii)** Class card language (definition text) — **done**, card da62fd0aa788 (Dash), a19997795: class `description` fact | OWN text above the first rule | `class_cards.py:45-55` | **new** class `description` fact (not in CE `graph_facts`, `base_class_model.py:100-109`) |
| **(ii)** Class members grouped by `// concept` — **done**, 9106499d0 and card da62fd0aa788 (Dash), a19997795: members grouped by the class's concept edges | OWN member-line parsing | `class_cards.py:72-87` | `class.participants` (in schema); **new** `concept` fact on members |
| **(ii)** Class → other classes it names — **done**, card da62fd0aa788 (Dash), a19997795: the classes it works with from its association edges | OWN whole-word name match in the model section | `class_cards.py:62-70` | `dependsOn` / `relationships` / `associates`; confirm markdown models populate them |
| **(ii)** Example tables → class — **done**, card da62fd0aa788 (Dash), a19997795: ExampleTables from the cards the graph gives | OWN markdown-table regexes, first model link | `example_tables.py:37-118` | `example.demonstrates` / `demonstratedThrough` (populated); confirm example rows carry their values as facts |
| **(ii)** Step group → example rows it names — **done**, card da62fd0aa788 (Dash), a19997795: as example tables | OWN case-folded name match | `example_tables.py:44-52` | `then.observes` (populated, Then steps only) |
| **(ii)** Outline rows — **done**, card d474cb9d8580 (Gizmo), d150f9a24: outline rows from the scenario's `examples` edges (GraphStoryParts) | OWN `scenario.examples` | `story_canvas.py:568-589` | `scenario.examples` child list |
| **(ii)** Realization block text — **done**, card d474cb9d8580 (Gizmo), 3b1603aab: steps and their realizations made by GraphStoryParts from the graph | OWN from the markdown parser | `story_canvas.py:528-529,549-550` | `step.invokes` (populated); block text is not a fact |
| (ii, minor) Screen image — **done**, card 4a0382dbede3 (Dash), 1a4b82826: the screen's drawing named by the UX map the graph keeps | OWN `ux.json` | `story_canvas.py:341-356` | **new** screen `image` fact (`prototype` already is one) |
| (i) Head assets, `canvas_explorer.py`, screen files and sources, canvas and versions | OWN, plumbing / reading its own output | `story_canvas.py:461-490`; `canvas_explorer.py:113-134`; `screen_files.py`; `harness/design_canvas/*` | — |
| Not shown: story → bounded context (`epic.uses`), class → stories that exercise it (`namedBy`, `invokedBy`, `demonstratedThrough`) | — | — | those edges exist |

## 7. Whiteboard and drawio renders

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| (i) Story map bars, cards, actors; UX screens and controls; CE class cards; DDD context → aggregates | parsed source model | `diagram_story_map.py`; `ux/model/*/nodes.py`; `drawio_class_model.py`; `whiteboard_bounded_context_map.py` | — (format conversion) |
| **(ii)** Story → its scenario / test file, epic / story → `story-map.md#anchor` — **done**, card 28fe572a99b5 (Rivet), 0d0d1c093: StoryMapLinks writes the places each part carries from its node (NodeLinks) | OWN `StoryMapLinks` globs files, matches slug or `story_line` regex | `stories/model/markdown/links.py:87-178,220-233`; `whiteboard/nodes.py:88-159`; `drawio/nodes.py:366-420` | node `Source` |
| Story → screens | GRAPH `shownOn` via `Story.screens`, empty on a map read from file text; prototype path OWN | `story_map.py:1055-1062`; `links.py:143-164` | render from the graph-held map; screen `prototype` fact |
| **(ii)** Class → its model heading or code line — **done**, card 28fe572a99b5 (Rivet), 0d0d1c093: ClassModelLinks writes each class's `node_place` | OWN `ClassModelLinks` globs `*-model.md`, matches the heading's first word to the class name | `clean_engineering/model/diagram/class_links.py:42-77` | class node `Source` |

## 8. Render action and adapters (`cdd_guidance/actions/render`)

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| (i) Source → model → target | adapter `parse` / `render` | `practice_formats.py:300-307,425-506`; `render.py:124-142` | — |
| Saved graph as source | GRAPH (BDD only) | `source_files.py:61-65`; `bdd/bdd.py:47-55` | |
| Canvas comment anchor → node, screens, scenario, story | GRAPH `StoryTree.of_graph`, `ShownPlaces(graph)` | `canvas_comment.py:78-145` | |
| **(ii)** Canvas comment node → markdown file and line — **done**, card 7f48ea901256 (Rivet), f61fd940f: the canvas comment reads each node's Source; the walk over story map files deleted | OWN walks `StoryMapFiles`, matches stem and heading words | `canvas_comment.py:147-168,189-214` | node `Source` (the code-file branch already uses it, `:170-175`) |

## 9. E2e walk report and its story map page (`harness/e2e_review/report`, `harness/e2e_review/e2e_story_tree.py`)

Added 2026-12-03 from the main chat (card b724fbb875ae, Quill). Test runs are nodes on the knowledge graph, loaded only when asked for: the Stories reading's `on_demand_types` (`TestRun`, `TestResult`) are left out of every load and every save, and `graph.practices.load_on_demand("TestRun")` reads `.sessions/<release>/e2e-test-results/<epic>/<sub-epic>/<run>/results.json` (`stories/model/test_runs.py`). A Test Run holds its Test Results (`results` edge) and names its report (`report` fact) and whether it is accepted; a result links to the step it tested (`tested`) and keeps the identities of that step, its scenario, story, sub-epic and epic, its screen, and its result data. No screenshot is on a story or step node.

| Shown | Source | file:line | Replace with |
|---|---|---|---|
| ~~**(ii)** Epic → sub-epic → story → scenario → step hierarchy~~ | was OWN: split of each step key `story › scenario › step` (`keyParts`, `groupScenarios`) and run folder names (`subEpicOf`) | `report.ts` (deleted) | done: the Stories nodes under each sub-epic, written by `E2eStoryTree` to `story-tree.json`; an untested story or step shows as not run |
| ~~**(ii)** A step's baseline across runs~~ | was OWN: paired by key, so a renamed step lost its baseline | `run.ts` `pairsAgainst` | done: paired by the identity of the step each result tested (`Run.identityOf`), kept on the row once linked (`placeSteps`) |
| Step → scenario file and line, screens it is shown on, operations it invokes | GRAPH: step `Source`, `shownOn`, `invokes` | `e2e_story_tree.py` `_step`, `_links` | — |
| A captured step's place | the step capture hook records the spec file and line of its `step(...)` call; a walk names its scenarios file and line (`record_walked_step(place=)`) | `space/kanban/app/tests/step-capture.ts` `placeOf` | — |
| (i) Pixel check, verdicts, baseline | OWN, the run's own data | `run.ts` | — |

## Gaps in the graph the refactors need

| Missing | Where it goes | Needed by |
|---|---|---|
| Class `description` (language) fact | Clean Engineering / DDD model readings, `graph_facts` | class cards |
| Member `concept` fact | Clean Engineering readings | class cards |
| Call-site line on `invokes` / `observes` edges | `call_links.py`, `realization_links.py` | Files app callouts, `CallCatalog` replacement |
| Doc → doc `links` edge for markdown links that name no node | a markdown reading | Files app link callouts |
| Screen `image` fact | UX reading | canvas thumbnails |
| Ticket → story link | session / Stories reading | Story UI scope |
| Increment nodes and their stories (check) | Stories reading | Story UI increments |
| Judged findings as node violations | validate → saved graph | board, Files app |

## Proposed refactor order (a failing spec first for each)

1. **Story explorer class cards read `names` (and `invokes`) edges.** Build the story canvas from the session graph's Stories nodes instead of a detached markdown read, so `shownOn`, `names`, `demonstrates` and `observes` all come from edges. Add the class `description` and member `concept` facts the card needs. Fixes the known case and the backlog's Read Links From The Graph story.
2. **Node `Source` instead of file walks:** `StoryMapLinks`, `ClassModelLinks`, `canvas_comment` file/line, `NodeSpans._heading_above`, `violation.py` source lines. Small, independent, no new edges.
3. **Files app link callouts from `names` / `places`**, with a `links` edge for plain doc → doc links; code folds from `SessionFile.folds`; heading folds and anchors from node ranges.
4. **`CallCatalog` replaced by `invokes` edges with a call-site line** (both apps).
5. **Story UI tree from the graph**, story → tests from `places`; increments and ticket scope as edges.
6. **Board / chat bar file → fidelity from nodes' sources**, `violations_of` and judged findings through the graph.
7. **One filter:** every view's node filtering sent as the graph's `Filter` (built on the cached graph from cached-knowledge-graph-that-filters-never-rebuild, not rebuilt). Done on card 7c138d1bbdb9.
