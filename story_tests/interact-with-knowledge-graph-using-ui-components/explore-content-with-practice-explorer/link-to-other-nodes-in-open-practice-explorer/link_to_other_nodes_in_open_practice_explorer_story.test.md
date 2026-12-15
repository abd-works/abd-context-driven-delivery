---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

Grouped on 2026-11-24 from [Switch Files App Between Files And Graph](../render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md): the stories of what a node selected in the Knowledge Graph app opens in the file view. Their steps are in `switch-files-app-between-files-and-graph.story.shared.py`, replayed by that folder's domain and server specs.

### Domain terms

- ++Files app++ — the guidance page's File Explorer and Content Viewer panes beside the chat, which list the session's files the guidance panel chooses and show the open ones in the source view (`space/guidance_panel/app/file-explorer/`, `space/guidance_panel/app/content-viewer/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `space/guidance_panel/app/shared/files/files-graph.spec.ts` (the page), `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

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

## Story: Link To Other Nodes In Open Practice Explorer

#### Scenario: Selecting a step opens its scenarios file at the step's line

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person selects the Given step a ticket on the board  
*Then* the scenarios file opens at the Given's own line

#### Scenario: Selecting a scenario in a Python story test spans its whole function

Requested by the person on 2026-11-16: a scenario or step selected in code opened on its decorator's line alone.

*Given* the Files app shows the Stories tree of Remove Tickets' shared story test  
*When* the Person selects the scenario a ticket is deleted  
*Then* the shared story test opens at lines 7 to 15, its decorator through the last line of its function

#### Scenario: Selecting a step in a Python story test spans its whole function

*Given* the Files app shows the Stories tree of Remove Tickets' shared story test  
*When* the Person selects the Given step a ticket on the board  
*Then* the shared story test opens at lines 9 to 11, the Given's decorator through its function

#### Scenario: Selecting a scenario opens only its own lines, not the examples module its example comes from

Seen by the person on 2026-11-17: selecting a scenario marked lines far outside it.

*Given* the Files app shows the Stories tree of Delete Ticket's story test, whose Then observes CHECKOUT_TICKET from the examples module  
*When* the Person selects the scenario a ticket on the board is deleted  
*Then* only the story test opens, at lines 7 to 19, its decorator through its Then

#### Scenario: Selecting a step whose words its scenario's name holds opens only the step's function

Seen in the Files app's browser run on 2026-12-06: the Given a ticket on the board, in the scenario a ticket on the board is deleted, opened the whole scenario, and its own function stayed folded.

*Given* the Files app shows the Stories tree of Delete Ticket's story test, whose scenario a ticket on the board is deleted holds the words of its Given a ticket on the board  
*When* the Person selects the Given step a ticket on the board  
*Then* only the story test opens, at lines 9 to 11, the Given's decorator through its function

#### Scenario: Selecting a story in a Python story test spans its scenarios

Requested by the person on 2026-11-16: a story or sub-epic selected in code opened on one line, so it looked like the wrong file.

*Given* the Files app shows the Stories tree of Remove Tickets' shared story test  
*When* the Person selects the story Delete Ticket  
*Then* the shared story test opens at lines 7 to 22, its first scenario through its last

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-16 | "when the Person opens ..." shows observes and invokes "but they do not reach the Python code; this has been tested for TypeScript but not Python before" |
| user request, 2026-11-16 | "it's not clear what class callouts are for in the tests. Are they story to code relationships? They should be placed next to steps if they are step relationships." |
| probe of the file-manager worktree, 2026-11-16 | a Python step invoked the operations it called on an object (`session_of(world).graph_branch(...)` reached Session.graph_branch) but none of the functions it called by name (`session_of`, `node_id_of`), which the graph holds as operations of their module |
| main session's validation report, 2026-11-16 (`stories-acceptance-tests-20261116T173912.md`) | 11 When steps of the serve-cdd-code-in-lanes story tests, written as `with when("..."):` blocks calling `self.lanes.for_project(...)`, were reported with no invokes relationship to Operation or Property; the main session has Clean Engineering off, so its graph holds no operation for any step to invoke |

#### Scenario: A step in a Python story test invokes only the code it tests, never the test's own functions

Requested 2026-11-16: "internal functions in the test don't count for invokes; you have to cross to the methods that exist in the CE part of the graph". A step listed names_in and opened_names, helpers of its own story test, as code it invokes.

*Given* the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Given calls its seed ticket_on_board, whose When calls Ticket.delete, and whose Then calls the file's own helper ticket_left  
*When* the Person opens the Given, the When and the Then  
*Then* the When shows an invokes group holding delete, Ticket's operation in Clean Engineering  
  *But* the Given and the Then show no invokes group, since the seed and the helper are the story test's own code

#### Scenario: Selecting an operation a step invokes opens just that operation

Requested 2026-11-16: selecting `data_of` in a step's invokes group, with every session file listed, answered "maximum recursion depth exceeded", because the lines were gathered through every step that invokes it and every operation those steps invoke.

*Given* the Files app shows the Stories tree of Delete Ticket's Python shared story test, its When opened to the invokes group holding delete  
*When* the Person selects delete  
*Then* ticket.py opens at lines 8 to 9, delete's own lines  
  *But* the shared story test, whose When invokes delete, does not open

#### Scenario: Selecting an example a step observes opens its definition

Requested 2026-11-16: selecting STORY_MAP in a step's observes group opened the shared story test at the first scenario that uses it, not the examples module that defines it.

*Given* the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET, imported from ticket_story_examples.py  
*When* the Person selects CHECKOUT_TICKET in the Then's observes group  
*Then* ticket_story_examples.py opens at line 5, where CHECKOUT_TICKET is defined  
  *But* the shared story test, whose Then observes it, does not open

#### Scenario: A story test's callouts sit on the step that invokes them

*Given* the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose docstring names the class Ticket  
*When* the Person views the shared story test  
*Then* the line of the When that calls Ticket.delete carries a callout titled Ticket.delete, the operation it invokes  
  *But* the Given's line, calling only its seed, and the docstring's line carry none

#### Scenario: A step in a with-block Python story test invokes the operation its block calls

*Given* the Files app shows the Stories tree of Archive Ticket's Python story test, whose `with when` block calls Ticket.delete on an object it holds  
*When* the Person opens the When  
*Then* the When shows an invokes group holding delete

#### Scenario: A step's invokes are not judged while the session reads no Clean Engineering

*Given* checkout-flow works with Clean Engineering off, and Archive Ticket's Python story test's `with when` block calls Ticket.delete  
*When* the Person views the story test with the rules the whole working copy breaks  
*Then* the When carries no conforms-to-schema finding, since no operation is read for it to invoke
