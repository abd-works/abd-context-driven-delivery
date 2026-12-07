---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Show Callouts Beside Content

### Domain terms

- ++Files app++ — the page beside the chat that lists the files a link names and shows the open ones in the source view (`harness/files_app/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders, or the session's graph in the graph view.
- ++graph view++ — the file bar showing the practice trees of the session's graph, holding only the nodes of the files the file list would show.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../review-generated-work-in-file-viewer/review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `harness/files_app/app/files/files-graph.spec.ts` (the page), `story_tests/review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch-files-app-between-files-and-graph.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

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

## Story: Filter Step Callouts By Node Filter <!-- id:st-gkfpsy -->

#### Scenario: A connector left out of the node filter leaves out what a step reaches by it <!-- id:sc-piua0m -->

*Given* the Files app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose When invokes Ticket.delete and whose Then observes CHECKOUT_TICKET <!-- id:st-9jyy0y -->
*When* the Person views the shared story test with observes left out of the graph view's connectors <!-- id:st-s7lc4x -->
*Then* the When's line carries delete, and the Then's line carries nothing <!-- id:st-0ztsrh -->
*When* the Person leaves invokes out instead <!-- id:st-vb96f7 -->
*Then* the Then's line carries CHECKOUT_TICKET, and the When's line carries nothing <!-- id:st-dryogg -->

#### Scenario: A node type left out of the node filter leaves out the nodes of that type a step reaches <!-- id:sc-j9dlba -->

*Given* the Files app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose When invokes Ticket.delete, an operation, and whose Then observes CHECKOUT_TICKET, an example <!-- id:st-wo2zre -->
*When* the Person views the shared story test with the node filter narrowed to operations <!-- id:st-dny3a5 -->
*Then* the When's line carries delete, and the Then's line carries nothing <!-- id:st-xfmqjx -->

#### Scenario: A step keeps what it reaches in the files listed with it <!-- id:sc-eg5xwr -->

*Given* the Files app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET in ticket_story_examples.py, the examples file Stories declares <!-- id:st-zqb7d6 -->
*When* the Person views the shared story test with the story test and its examples file listed <!-- id:st-5r4fw8 -->
*Then* the Then's line carries CHECKOUT_TICKET <!-- id:st-9bl5w6 -->
  *But* the When's line carries nothing, since ticket.py is Clean Engineering's and is not listed <!-- id:st-lkn85z -->
