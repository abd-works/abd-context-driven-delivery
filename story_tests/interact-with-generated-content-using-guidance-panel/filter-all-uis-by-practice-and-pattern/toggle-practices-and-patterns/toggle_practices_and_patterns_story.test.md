---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++practice tree++ — one practice's nodes in the Knowledge Graph app, nested as the Graph app nests them, each practice collapsed until opened.
- ++relationship group++ — the nodes a node relates to by one kind of edge, such as the operations an operation invokes, shown as a child of the node.
- ++overlay++ — a pattern such as LERN laid over the session's practices, adding its own nodes and rules; the session holds the overlays chosen (`session.pattern_overlays`, `pattern-overlays.choose`).
- ++load step++ — the step the session's graph is on while it loads, as the Graph app shows it (`graph/query-progress.ts`).
- ++member++ — a class, operation or property the session's graph holds, with its text, from which the source view opens a call in place, in its own file or another.

> In steps: ++example++ names a row of a table below.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here is Intended (requested 2026-11-15), except Expand Practice Tree In Files App, Show Graph Load Steps In Files App's load step scenario and Open Calls Across Files In Files App, Built on the file-manager branch on 2026-11-15, not walked, and held by `panel/apps/guidance_panel/shared/files/files-graph.spec.ts` (the page) and `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers). Each brings in a Graph app story that is Observed in the Graph app (`.context/story-map.md`, Explore Graph In Graph App and Filter Graph In Graph App); the Files app has no Knowledge Graph app yet.

## Examples

### checkout-flow nodes

| node | type | practice | file |
| --- | --- | --- | --- |
| ++Ticket++ | class | Clean Engineering | space/kanban/ticket.py |
| ++Ticket.activate++ | operation | Clean Engineering | space/kanban/ticket.py |
| ++Ticket.close++ | operation | Clean Engineering | space/kanban/ticket.py |
| ++Ticket.delete++ | operation | Clean Engineering | space/kanban/ticket.py |
| ++Board.reread++ | operation | Clean Engineering | space/kanban/board.py |
| ++Delete Ticket++ | story | Stories | .context/story-map.md |

### checkout-flow relationships

| from | relationship | to |
| --- | --- | --- |
| ++Ticket.delete++ | invokes | ++Board.reread++ |

### checkout-flow overlays

| overlay | adds |
| --- | --- |
| ++LERN++ | its tier rules on each TypeScript node root, such as the Domain tier on Ticket in ticket.ts; LERN is constrained to TypeScript, so it adds nothing to a Python class such as Ticket in ticket.py (decided 2026-11-16 by the person) |

## Story: Toggle Practices And Patterns

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Apply Pattern Overlays; chat bar, Choose Graph Overlays | `pattern-overlays.choose`, `pattern-overlay.apply`, `overlay-choices-client.ts` |

#### Scenario: The Knowledge Graph app shows the overlays the session chose

*Given* checkout-flow's session has the LERN overlay chosen on the chat bar  
*When* the Person opens the Knowledge Graph app  
*Then* Ticket in ticket.ts carries LERN's Domain tier rules among its rules  
  *But* Ticket in ticket.py carries none, since LERN applies only to TypeScript

#### Scenario: An overlay taken off leaves the Knowledge Graph app

*Given* the Knowledge Graph app shows checkout-flow's graph with LERN applied  
*When* the Person takes LERN off the session  
*Then* the LERN rules on Ticket in ticket.ts leave the Knowledge Graph app  
  *And* the chat bar's LERN chip shows off

#### Scenario: A pattern turned on in the guidance panel shows in every pane

*Given* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) is open on checkout-flow's session with no pattern on  
*When* the Person presses LERN beside the panes' buttons of the guidance panel  
*Then* Ticket in ticket.ts carries LERN's Domain tier rules in the Knowledge Graph app and in the File Explorer's graph  
  *And* the chat bar's LERN chip shows on

#### Scenario: A pattern is turned on by its folder

*Given* the guidance page is open on checkout-flow's session with no pattern on  
*When* the Person presses Add folder and picks the folder of LERN  
*Then* LERN shows as on in the guidance panel

#### Scenario: A folder that is no pattern of the project is refused

*Given* the guidance page is open on checkout-flow's session with LERN on  
*When* the Person presses Add folder and picks a folder that is no pattern of the project  
*Then* the guidance panel says the folder is not a pattern, and names the patterns the session can use  
  *And* LERN stays on
