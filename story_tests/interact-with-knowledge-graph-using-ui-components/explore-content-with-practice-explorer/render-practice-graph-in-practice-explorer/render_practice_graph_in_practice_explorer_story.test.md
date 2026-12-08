---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

- ++graph view++ — the Files app's file bar showing the practice trees of the session's graph, holding only the nodes of the files the file list would show.
- ++practice tree++ — one practice's nodes in the graph view, nested as the Graph app nests them, each practice collapsed until opened.
- ++relationship group++ — the nodes a node relates to by one kind of edge, such as the operations an operation invokes, shown as a child of the node.
- ++overlay++ — a pattern such as LERN laid over the session's practices, adding its own nodes and rules; the session holds the overlays chosen (`ticket.choose_overlays`).
- ++load step++ — the step the session's graph is on while it loads, as the Graph app shows it (`graph/query-progress.ts`).
- ++member++ — a class, operation or property the session's graph holds, with its text, from which the source view opens a call in place, in its own file or another.

> In steps: ++example++ names a row of a table below.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here is Intended (requested 2026-11-15), except Expand Practice Tree In Files App, Show Graph Load Steps In Files App's load step scenario and Open Calls Across Files In Files App, Built on the file-manager branch on 2026-11-15, not walked, and held by `harness/files_app/app/files/files-graph.spec.ts` (the page) and `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers). Each brings in a Graph app story that is Observed in the Graph app (`.context/story-map.md`, Explore Graph In Graph App and Filter Graph In Graph App); the Files app has no graph view yet.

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

### Domain terms

- ++Files app++ — the page beside the chat that lists the files a link names and shows the open ones in the source view (`harness/files_app/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders, or the session's graph in the graph view.
- ++graph view++ — the file bar showing the practice trees of the session's graph, holding only the nodes of the files the file list would show.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `harness/files_app/app/files/files-graph.spec.ts` (the page), `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

## Examples

### checkout-flow files

| file | practice | format | changed on the branch |
| --- | --- | --- | --- |
| ++story map++ .context/story-map.md | Stories | markdown | yes |
| ++ticket code++ space/kanban/ticket.py | Clean Engineering | code | yes |
| ++board code++ space/kanban/board.py | Clean Engineering | code | no |
| ++information architecture++ harness/.context/information-architecture.drawio | UX | diagram | no |

### checkout-flow nodes

| node | type | file | lines |
| --- | --- | --- | --- |
| ++Ticket++ | class | ticket.py | 106 to 670 |
| ++Ticket.activate++ | operation | ticket.py | 460 to 465 |
| ++Ticket.close++ | operation | ticket.py | 538 to 555 |
| ++Board++ | class | board.py | 104 to 397 |
| ++Board.reread++ | operation | board.py | 286 to 289 |
| ++Delete Ticket++ | story | story-map.md | 315 to 319 |
| ++Clean Engineering++ | practice root | none | none |

## Story: Render Practice Graph In Practice Explorer

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Expand Practice Tree (Observed) | `GraphView.tsx` `TreeNode` |

#### Scenario: Each practice tree starts collapsed

*Given* the Files app lists checkout-flow's Stories and Clean Engineering files  
*When* the Person switches the file bar to the graph view  
*Then* the Stories and Clean Engineering practice trees show collapsed

#### Scenario: Opening a node shows one level of its children

Changed on 2026-11-22: the graph now records each class another class's operations create, call, or read (a `dependsOn` edge between classes), so Ticket, whose Ticket.delete is handed Board and calls Board.reread, shows a dependsOn group beside its operations, as every node shows its relationship groups (Follow Relationships Under Node In Files App). The group is one level of Ticket's children like its operations, and what it holds stays hidden until it is opened.

*Given* the Files app shows checkout-flow's graph with the Clean Engineering tree collapsed  
*When* the Person opens Ticket  
*Then* Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on  
  *But* their own children stay hidden until they are opened

#### Scenario: Each node shows the mark of its kind

*Given* the Files app shows checkout-flow's graph with Ticket opened  
*When* the Files app draws the Clean Engineering tree  
*Then* Ticket shows the Graph app's class mark  
  *And* Ticket.activate and Ticket.close show its operation mark

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do except for you're now selecting file(s)" |
| Graph app, Follow Relationships Under Node (Observed) | `graph.py` `Node.serialize` |

#### Scenario: An operation lists the operations it invokes

*Given* the Files app shows checkout-flow's graph with Ticket opened  
*When* the Person opens Ticket.delete  
*Then* Ticket.delete shows an invokes group holding Board.reread

#### Scenario: An operation lists its metrics, each with its value and its limit

Decided by the person on 2026-11-22: under a function, a class or a module the tree shows one group named metrics, beside the relationship groups, holding each fact a limit rule of Clean Engineering reads there, with its plain-English name, its value and its limit. The group shows in a project whose `.context/config.json` has a `code_measures` section. Browser test: `explore-graph-in-files-app.story.ui_e2e_spec.py`; what the group holds for each node type: `cdd_guidance/practices/clean_engineering/measures/metrics_group_spec.py`.

*Given* the Files app shows checkout-flow's graph with Ticket opened, in a project whose config has a `code_measures` section  
*When* the Person opens Ticket.delete and its metrics group  
*Then* the metrics group holds the lines of Ticket.delete, 5, with the limit 50  
  *And* the parameters Ticket.delete takes, 1, with the limit 3

#### Scenario: Selecting a related node opens the related node alone, in its own file

Decided by the person on 2026-11-20 (round 3 of exploratory testing, r3-lens-08): selecting a parent shows the parent in its file, where its children can be opened in place; selecting a child, including a member under a relationship group such as invokes, shows only the child, in the child's own file. The page had opened the node that holds the group instead, so a relationship could not be followed. Browser test: `explore-graph-in-files-app.story.ui_e2e_spec.py`; the page: `harness/files_app/app/files/files-graph.spec.ts`.

*Given* Ticket.delete is selected and ticket.py is open  
*When* the Person selects Board.reread under Ticket.delete's invokes  
*Then* board.py opens at Board.reread  
  *But* ticket.py, which holds Ticket.delete, is no longer open

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "the actual file viewer is going to have a toggle that can switch from folder files and graph" |

#### Scenario: The graph view shows the practice trees of the listed files

*Given* the Files app lists checkout-flow's Stories and Clean Engineering files  
*When* the Person switches the file bar to the graph view  
*Then* the file bar shows the Stories and Clean Engineering practice trees, each collapsed  
  *And* the open file stays open in the source view

##### Example: another project

*Given* the Files app is opened on ++another project++ and lists checkout-flow's Stories and Clean Engineering files  
*When* the Person switches the file bar to the graph view  
*Then* the file bar shows the Stories and Clean Engineering practice trees  
  *And* they are that project's graph, whose class Ticket holds close and delete alone, not the CDD checkout's Ticket

#### Scenario: Switching back shows the files again

*Given* the Files app shows checkout-flow's graph  
*When* the Person switches the file bar back to the files  
*Then* the file bar lists checkout-flow's files as a list or in folders, as it showed them before

#### Scenario: The Stories tree holds the project's story map

*Given* the project's .context holds checkout-flow's story map  
  *And* an old story map is left in harness/.context/stories, from before maps moved to the project's .context  
*When* the Person switches the file bar to the graph view  
*Then* the Stories tree holds Delete Ticket, read from .context/story-map.md  
  *And* holds none of the old story map's epics

#### Scenario: The Stories tree holds a story listed only by its story test in code

*Given* the Files app lists only the code formats, so of checkout-flow's Stories files only Delete Ticket's and Restore Ticket's story tests  
*When* the Person switches the file bar to the graph view  
*Then* the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders the story test sits in under story_tests  
  *And* Delete Ticket holds the scenario its story test holds  
  *And* Restore Ticket, which has a story test but is not on the markdown map yet

#### Scenario: A story map listed with a code story test keeps every epic of the map

Requested 2026-11-16: the Files app listed the project's story map with a code story test, and its graph view showed one epic of eleven, read from the story test alone, its stories sourced to the story test and the markdown scenarios' stories gone.

*Given* checkout-flow's story map holds Manage Tickets and Plan Releases, with Plan Releases' story Cut Release  
  *And* the Files app lists the story map with Delete Ticket's and Restore Ticket's story tests  
*When* the Person switches the file bar to the graph view  
*Then* the Stories tree holds Manage Tickets and Plan Releases, with Cut Release, read from the story map  
  *And* Delete Ticket is the story map's story, holding the scenario its story test holds  
  *And* Restore Ticket, which only its story test holds, sits under Manage Tickets and Remove Tickets, the folders its story test sits in

#### Scenario: A story map listed in markdown and drawio is read once, from its markdown

*Given* the Files app lists checkout-flow's story map in markdown and in drawio  
*When* the Person switches the file bar to the graph view  
*Then* the Stories tree holds each story once, read from the markdown: when one thing is written in several formats, code is read before markdown and markdown before a diagram

#### Scenario: The Stories tree holds a story's scenarios listed in markdown

*Given* the Files app lists only the markdown formats: checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person switches the file bar to the graph view  
*Then* Delete Ticket holds its scenario and its steps from the scenarios file

#### Scenario: A story listed only by its story map holds its scenarios

Requested 2026-11-16: "scenarios not rendering in graph". The Files app listed file-manager's story map but not its unchanged scenarios files, so every story arrived with no scenarios.

*Given* the Files app lists only checkout-flow's story map, .context/story-map.md  
  *But* not Delete Ticket's scenarios file under story_tests  
*When* the Person switches the file bar to the graph view  
*Then* Delete Ticket holds its scenario and its steps, read from its scenarios file

#### Scenario: A story map listed with only markdown chosen holds no scenario only code holds

Requested 2026-12-01: "you only see things in the formats that are chosen": markdown shows the story map and its scenarios, never a scenario only a story test in code holds.

*Given* the Files app chooses only the markdown formats and lists checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person switches the file bar to the graph view  
*Then* Delete Ticket holds the scenario its markdown holds  
  *And* none of the scenarios only its story tests in code hold

#### Scenario: A story map listed with only the diagram chosen holds the map alone

*Given* checkout-flow's story map is drawn in drawio beside its markdown  
  *And* the Files app chooses only the diagram formats and lists the story map's drawio  
*When* the Person switches the file bar to the graph view  
*Then* the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket  
  *And* holds no scenario

#### Scenario: A story map listed with code chosen holds its scenarios and its story tests

*Given* the Files app chooses the markdown and code formats and lists checkout-flow's story map, Delete Ticket's scenarios and its story tests in code  
*When* the Person switches the file bar to the graph view  
*Then* Delete Ticket holds the scenario its markdown holds and the scenarios only its story tests in code hold
