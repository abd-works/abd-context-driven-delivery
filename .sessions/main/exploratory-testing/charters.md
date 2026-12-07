# Charters — release after v1.2.1, second round (2026-12-05)

Themes are numbered as in `coverage-themes.md`. Each robot holds one theme.

**Build under test:** `main` at `16e09201d`, checked out at `C:\dev\abd-context-driven-delivery-hardening\build-under-test`. Testers read and run that checkout and never change it.

**Sandbox:** each robot works in `C:\dev\_et\release-2\<robot>\work`, with `CDD_HOME=C:\dev\_et\release-2\<robot>\cdd_home`. It starts its own cdd server and apps on its own ports. Folders from earlier rounds under `C:\dev\_et\` are not used.

**Defects:** each defect is one file in `.sessions/main/exploratory-testing/defects/`, named `<robot>-<nn>-<short-name>.md`, holding:
- the steps;
- what was expected;
- what was seen;
- the tier that should have caught it.

A `[defect]` card goes on the prompt queue as soon as each defect is found. Each robot ends with `reports/<robot>.md`: what it tested, what it found, and what is still at risk.

**Out of scope for every charter:**
- the real `~/.cdd` and `~/.cdd/dev` lanes, the real board and its tickets;
- pml-web and its chats;
- any commit or push to the real repository.

A tester never fixes anything: it reports each defect and keeps testing.

## Testers

| Robot | Theme | Charter | Test data | Ports |
|---|---|---|---|---|
| Ember | 1 | Explore commenting from the board on violations, tickets and story explorer rows (`space/kanban/` comment flow, `render.answer_board_comment`, the Fix button's prompt) as a person reviewing a ticket while an agent edits its files, to discover comments that name the wrong file or line, reach no agent or the wrong chat, survive a file the comment names being renamed or deleted, or are sent twice. Drive the board through Playwright and the tools through the sandbox's cdd server. | A repository `work/repo` with a ticket in Specification holding 12 violations, a story map of 20 stories, and the scenario files those stories name. Edit and rename those files while comments are open. | 9011–9013 |
| Quill | 2 | Explore every view that reads the knowledge graph (the board's fidelity files and violations, the story explorer, the Files app, the Graph app, whiteboard and draw.io renders) as a person editing the story map in one format while another view is open. The aim is to discover views that disagree with the graph or with each other, edits that come back without their identities, and any of the first round's 37 defects in `.sessions/every-view-reads-the-knowledge-graph/exploratory-testing/defects/` that have returned. | A copy of this repository's story map in `work/self`, edited in markdown, draw.io and whiteboard in turn while the Files app and story explorer are open. Use the first round's defect files as a checklist. | 9021–9024 |
| Juno | 3 | Explore class cards whose members are grouped by concept (`// Lines` sections, `gather-members-by-concept`, the Clean Engineering readers and renderers) as a person modelling a class in markdown and rendering it to draw.io, whiteboard and Python and back, to discover concept groups lost, merged, reordered or doubled on a round trip, members moved to the wrong concept, and the rule passing or failing a card it should not. | A model of 8 classes in `work/model`: one with a single concept, one with five, one with two concepts of the same name in different case, two with no concepts at all (one in markdown, one in Python code written before grouping existed), and three with members that fit no concept (one member outside every group, one before the first concept line, one between two groups). Render each to every declared format and back twice, and validate each. Report for every one of these where each member ends up. | none |
| Pike | 4 | Explore the story explorer's class boxes (docked below the stories, one box opened beside the next, the Language, Examples and Model sections) as a person following associations from one class to the next, to discover boxes that open among the stories, grow past a card's width, go past the right-hand edge, cannot be resized, show examples of the wrong story or scenario-outline example, or open a class different from the one clicked. Drive it in a browser through Playwright. | The Paradise story explorer fixture, plus a story whose classes chain through 8 associations and a scenario outline with 6 examples. | 9041–9043 |
| Vale | 5 | Explore installing and releasing CDD (`scripts/install.py`, `harness/installation/`, `harness/release/`) as a person who installs into this checkout, a chat in another project, a temporary folder, and with `--pin-runtime`, then runs `/release` up to the point where it would publish. The aim is to discover installs that write into another project, a saved install path that moves without being asked, commands or skills left stale after an install, a release that does not refuse on failing tests or on a version already tagged, and release steps that do not match the tool. Never call release with publish true. | Three projects in `work/` (cdd checkout clone, other-project, and one in the temporary folder), each with its own `.claude`. A bare `origin.git` with a v1.2.1 tag, and a test-runs record set to red, then green. | 9051–9052 |
| Ryder | 6 | Explore how long it takes to open the board, the Files app and its file viewer, the Graph app, and the story explorer, and to load the graph of every part of a large repository (`space/kanban/`, the Files app, `harness/graph/` loads and refreshes) as a person with this repository's full size. The aim is to discover opens that take more than a few seconds, a graph load or refresh that rebuilds when it could filter, screens that show nothing while they wait, and a slow call that blocks other calls. Time each open cold and warm, three times each, and record the numbers in the report. | A full clone of this repository at `16e09201d` in `work/self`, with its `.sessions` folders, as it is. | 9061–9064 |
| Sable | 7 | Explore the design canvas the UX practice renders from the story tests (`cdd_guidance/practices/ux/model/claude_design/`: the fixtures bundle, fixture screens, mounted production views and their `canvasRoutes`, screen sources, the screen walk, canvas versions and the UX map links) as a person who changes the product and renders the canvas again. Change a story test's step, an example table's values, a fixture, and a production view in turn, re-render after each change, and open the canvas through Playwright. The aim is to discover: a canvas that does not show the change or shows old values; a fixtures bundle that fails without stopping the render; a mounted view drawing data the scenario never bound, or its CSS leaking outside its frame; a file a screen loads that `screen-sources.json` cannot trace to production; a walk that misses a value, or a publish that goes through over a miss nobody accepted; a UX map link to a reworded or moved step dropped silently; and a published version that a later render changes. | A copy of `test-area/pml-web` (its `src`, `tests` and `ux`) in `work/pml-copy`, never the real pml-web. Also the LERN pattern's claude_design fixtures. Make the four kinds of change one at a time, each with a render. | 9071–9074 |
| Wren | 8 | Explore the UX map kept in the graph's JSON format (`ux.json` as the map's slice of the graph; the `theme`, `prototype_screen`, `production_views` and `view` facts; *CanvasConfiguration*; `ux.render_story_canvas` through the sandbox's cdd server) as a person whose project has no canvas script of its own. The aim is to discover a canvas that cannot render without a project script, a map missing one of those facts failing without naming it, a map edited in one format losing those facts in another, a render that writes the map back changed, and a board comment on a canvas answered from a stale graph. | Three projects in `work/`: one with a full UX map and no `mockup.py`; one whose map lacks `production_views`; and one with the old `mockup.py` script and no facts. Render each through `ux.render_story_canvas`, edit the map in json and draw.io, then render again. | 9081–9083 |

## Defect-fixing robots

There is one robot for each area of the code base. Each owns only its files, so no two fixers change the same file. For each defect, a fixer:
1. reproduces it from its report alone;
2. triages it as confirmed, not reproduced, or works as intended, with a severity;
3. writes a test, seen failing first, at the tier that owns the behaviour;
4. fixes it, and commits that defect's test and fix alone, naming the defect's file, before taking its next card.

Each fixer works on its own branch, `hardening/<area>`, in a worktree at `C:\dev\abd-context-driven-delivery-hardening\<area>`, off `main`. A defect that shows in files no fixer owns goes to the person, who decides who takes it.

| Robot | Owns | Area and worktree | Takes defects from themes |
|---|---|---|---|
| Forge | `harness/graph/`, `harness/guidance*/`, the models and readers of `cdd_guidance/practices/` except UX | `graph-and-formats` | 2, 3, 6 (graph loads) |
| Lathe | `cdd_guidance/practices/ux/`, `harness/design_canvas/`, the LERN pattern's claude_design fixtures, except the class boxes | `design-canvas` | 7, 8 |
| Rivet | the story explorer's class boxes (dock, ClassCards, box width, Language/Examples/Model and their example filtering) and their story tests; added 2026-12-05 so Pike's seven defects run beside Lathe's | `story-explorer` | 4 |
| Tenon | the Stories practice's story map readers, writers and identities; `render.answer_board_comment`; added 2026-12-05 to take ember-05, quill-01, quill-02 and wren-06 off Forge | `story-map-and-comments` | 1, 2 |
| Gimlet | the UX map's format readers and writers (ux.json, draw.io, whiteboard, markdown) and the canvas facts they carry; `cdd_guidance/actions/render/canvas_comment.py` for wren-06b alone; added 2026-12-05 to take wren-05 off Lathe | `ux-map-formats` | 8 |
| Anvil | `space/kanban/` (board, Files app, story explorer and their apps), `space/session/`; `harness/chat/` for ember-01 alone (2026-12-05) | `board-and-apps` | 1, 4, 6 (board and Files app) |
| Chisel | `harness/installation/`, `harness/release/`, `scripts/` | `install-and-release` | 5 |
| Bevel | the DDD and Clean Engineering graph readings (`cdd_guidance/practices/ddd/`, `cdd_guidance/practices/clean_engineering/reading/` and `model/diagram/`), except `node_evidence.py`; added 2026-12-06 to take places A10–A20, B1 and B4 of `word-matched-links.md` off Forge | `ddd-and-code-readings` | 8b |
