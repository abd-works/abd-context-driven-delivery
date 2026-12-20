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

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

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

## Story: Show Load Steps While Loading

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Show Load Steps While Loading, Copy Load Failure For Agent (Observed) | `graph/query-progress.ts`, `server.ts` `diagnosis` |

#### Scenario: The Knowledge Graph app shows the step the load is on

*Given* checkout-flow's graph is not loaded yet  
*When* the Person opens the Knowledge Graph app  
*Then* the Knowledge Graph app shows the load step the cdd server reports and how long it has run  
  *And* shows the practice trees once the load ends

#### Scenario: The load steps show under the tree while the graph is read again

*Given* the Knowledge Graph app shows checkout-flow's practice trees  
*When* the Person presses Force reload, and the cdd server reports the step Refreshing 1 files  
*Then* the Knowledge Graph app shows the practice trees at the top of the pane, where they were, and the log of load steps under them

#### Scenario: Force reload is offered again only once the load ends

*Given* the Knowledge Graph app reads checkout-flow's graph, the cdd server on the step Reading classes  
*When* the Person wants to force a reload while that load runs  
*Then* Force reload in the pane's header cannot be pressed while the load runs  
  *And* Force reload can be pressed again once the practice trees show

#### Scenario: A meter fills as the cdd server counts the steps of the load

*Given* checkout-flow's graph is not loaded yet  
*When* the Person opens the Knowledge Graph app, and the cdd server reports the step Reading files 3/12  
*Then* the Knowledge Graph app shows a meter at step 3 of 12 under the step Reading files 3/12

#### Scenario: A load that runs past a minute shows its time in minutes and seconds

*Given* the Knowledge Graph app reads checkout-flow's graph, the cdd server on the step Reading classes  
*When* the load has run for 65 seconds  
*Then* the Knowledge Graph app shows Reading classes · 1:05

#### Scenario: One failed read of the load steps is written in the log

*Given* the Knowledge Graph app reads checkout-flow's graph  
*When* one read of the cdd server's progress fails with the reason Connection refused  
*Then* the log of load steps holds error: Progress check failed: Connection refused  
  *And* the guidance panel's error icon tells no failure

#### Scenario: Reads of the load steps that fail for 10 seconds are told on the error icon

*Given* the Knowledge Graph app is loading checkout-flow's graph, and shows its load steps  
*When* every read of the cdd server's progress fails with the reason Connection refused for 10 seconds  
*Then* the guidance panel's error icon tells The Graph app did not read the cdd server's progress: Connection refused
