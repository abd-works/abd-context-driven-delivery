---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Show Callouts Beside Content

### Domain terms

- ++Files app++ — the guidance page's File Explorer and Content Viewer panes beside the chat, which list the session's files the guidance panel chooses and show the open ones in the source view (`space/guidance_panel/app/file-explorer/`, `space/guidance_panel/app/content-viewer/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.
- [Content Viewer](../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview) — the pane that shows the files of the nodes open in it, the selected node's file first, at the node's lines.
- [node callout](../../../space/session/files/.context/files-model.md#nodecallout) — one edge of the knowledge graph from a node written on a file's lines, labelled by the edge's kind and the node it reaches, which opens that node's lines in place under the line.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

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

## Story: See Edge Callouts Beside Node Content

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, See Edge Callouts Beside Node Content (partly built, checked 2026-12-06) | Built: callouts drawn beside a file's content from the session (`space/guidance_panel/app/shared/files/file-callouts.spec.ts`); missing: edge callouts as their own kind |
| `space/session/files/.context/files-model.md`, FileGeneratedFromGraph and NodeCallout | One NodeCallout for each edge from a node written on the file's lines, any kind and any practice; its label is the edge's kind; `missing` says what the edge names that is not there |
| `harness/content_viewer/.context/content-viewer-model.md`, NodeCalloutView | Every callout drawn the same way: the edge's kind and the node's name as its label, what is missing said in place |
| `space/guidance_panel/app/shared/source/source-callouts.ts` (Built) | While a line's callouts are closed, a mark beside the line and a label after it name what they open |

#### Scenario: Label each edge of a node beside its line

*Given* the story *Add Book To Cart* is written on its line of *.context/story-map.md*
*And* the story has scenarios in *add_book_to_cart_story.test.md*, is realized by the operation *Cart.add*, and is shown on the *Cart* screen
*When* the Person opens *.context/story-map.md* in the [Content Viewer](../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the story's line carries a mark beside it, its [node callouts](../../../space/session/files/.context/files-model.md#nodecallout) closed
*And* the labels after the line name each edge by its kind and the node it reaches: scenarios *Add Book To Cart*, realized by *Cart.add*, shown on *Cart*

#### Scenario: Say beside the line what an edge names that is not there

*Given* the story *Add Book To Cart* is written on its line of *.context/story-map.md*
*And* the story is realized by the operation *Cart.remove*, which no file holds
*When* the Person opens *.context/story-map.md* in the [Content Viewer](../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the story's line carries a [node callout](../../../space/session/files/.context/files-model.md#nodecallout) labelled realized by *Cart.remove*
*And* it says *Cart.remove* is not there, in place of the operation's lines

#### Scenario: A node with no edges carries no callout

*Given* the story *Browse Books* is written on its line of *.context/story-map.md*
*But* it has no scenarios, realizes nothing and is shown on no screen
*When* the Person opens *.context/story-map.md* in the [Content Viewer](../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the line of *Browse Books* carries no mark and no label

## Story: See Stories And Classes Beside Content

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, See Stories And Classes Beside Content (partly built, checked 2026-12-06) | Built: the same callouts beside content; missing: stories and classes shown in them is not confirmed |
| `space/session/files/.context/files-model.md`, NodeCallout; `.context/main-sketch.md`, session/files | A callout reaches a node of any practice: a story test step's invokes, a markdown link to a class heading, a story's realizes, a screen's shows |
| `cdd_guidance/practices/ux/.context/ux-model.md`, UxMockupView | The UX graph's shown on, shows and shows steps edges join screens to stories, scenarios and steps |

#### Scenario Outline: The callouts beside a line name the stories and classes its node reaches

*Given* {node} is written on its line of {file}
*And* {node} reaches {reached} by its {edge} edge
*When* the Person opens {file} in the [Content Viewer](../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file({file})
callouts = file.callouts
```

*Then* the line of {node} carries a [node callout](../../../space/session/files/.context/files-model.md#nodecallout) labelled {edge} {reached}
*And* the callout holds the lines of {reached} as {reached file} holds them now

##### Examples

| example | file | node | edge | reached | reached file |
| --- | --- | --- | --- | --- | --- |
| ++a class beside a story++ | *.context/story-map.md* | the story *Add Book To Cart* | realized by | the operation *Cart.add* of the class *Cart* | *cart.py* |
| ++a class beside a step++ | *add_book_to_cart_story.test.md* | the step *the Person adds a book to the cart*, which links the term *Cart* | links | the class *Cart* | the heading *Cart* of *class-model.md* |
| ++an operation beside a code step++ | Delete Ticket's Python shared story test | the When that deletes the ticket | invokes | the operation *Ticket.delete* of the class *Ticket* | *space/kanban/ticket.py* |
| ++a story beside a screen++ | the UX map | the screen *Cart* | shows | the story *Add Book To Cart* | *.context/story-map.md* |

## Story: Filter Step Callouts By Node Filter

#### Scenario: A connector left out of the node filter leaves out what a step reaches by it

*Given* the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose When invokes Ticket.delete and whose Then observes CHECKOUT_TICKET
*When* the Person views the shared story test with observes left out of the Knowledge Graph app's connectors
*Then* the When's line carries delete, and the Then's line carries nothing
*When* the Person leaves invokes out instead
*Then* the Then's line carries CHECKOUT_TICKET, and the When's line carries nothing

#### Scenario: A node type left out of the node filter leaves out the nodes of that type a step reaches

*Given* the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose When invokes Ticket.delete, an operation, and whose Then observes CHECKOUT_TICKET, an example
*When* the Person views the shared story test with the node filter narrowed to operations
*Then* the When's line carries delete, and the Then's line carries nothing

#### Scenario: A step keeps what it reaches in the files listed with it

*Given* the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET in ticket_story_examples.py, the examples file Stories declares
*When* the Person views the shared story test with the story test and its examples file listed
*Then* the Then's line carries CHECKOUT_TICKET
  *But* the When's line carries nothing, since ticket.py is Clean Engineering's and is not listed
