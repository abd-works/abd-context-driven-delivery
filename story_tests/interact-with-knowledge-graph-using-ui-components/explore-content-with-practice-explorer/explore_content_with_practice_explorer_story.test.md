---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Explore Content With Practice Explorer

Grouped on 2026-11-24 from [Switch Files App Between Files And Graph](render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md): the stories of what a node selected in the Knowledge Graph app opens in the file view. Their steps are in `switch-files-app-between-files-and-graph.story.shared.py`, replayed by that folder's domain and server specs.

### Domain terms

- ++Files app++ — the guidance page's File Explorer and Content Viewer panes beside the chat, which list the session's files the guidance panel chooses and show the open ones in the source view (`space/guidance_panel/app/file-explorer/`, `space/guidance_panel/app/content-viewer/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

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

## Story: Display Node In Practice Explorer From Explorer Selection

A node selected in one explorer is displayed in the practice explorer of its practice, opened with its children, so opening a node of another practice is a practice explorer following the selection rather than a box drawn in the explorer the person is in. Replaces See Node Edges And Facts, which had no text and no scenarios.

### Domain terms

- [pane](../../../harness/panes/.context/panes-model.md#pane): one UI under the guidance panel; the parent puts the node a person selects on the session, and a synced pane follows it.
- selection path: the node selected and the path to it, which the session keeps (`Session.select`, `SelectionPath`).
- Story Explorer: the Stories pane showing the story hierarchy; Class Explorer: the Clean Engineering pane showing classes as boxes with their operations and properties.

### Evidence

| Source | Note |
|--------|------|
| `.sessions/graph-fixes/story-map-redundancy-analysis.md` | opening a class or any node is a practice explorer opened from an edge in another explorer; there are no class boxes; See Node Edges And Facts goes into this story |
| `.context/main-sketch.md`, Follow The Parent In The Story Explorer | the Knowledge Graph as parent, the Story Explorer synced: selecting the scenario Add One Book selects it in the Story Explorer, open with its steps |
| `.context/main-sketch.md`, Select A Story In The Story Editor | a card selected in the Story Editor moves the other panes, not the chat: the Story Explorer selects the story and opens its scenarios, the Content Viewer opens the story map at its line, and no open_file is sent to the chat |
| `.context/main-sketch.md`, StoryExplorerView | draws no class boxes: a step's term selects its class, and the Class Explorer, synced, opens it |
| `harness/panes/.context/panes-model.md`, Pane.follow | a synced pane selects and opens, with all its children, the deepest node of its practice on the session's selection path |

#### Scenario: A scenario selected in the Knowledge Graph Explorer is displayed in the Story Explorer

*Given* the Knowledge Graph Explorer is the parent and the Story Explorer is synced
*When* the Person selects the scenario *Add One Book* of *Add Book To Cart* in the Knowledge Graph Explorer

```realization
pane.select(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
  -> Session.select(path)
storyExplorer.follow()
```

*Then* the Story Explorer shows *Add One Book* selected, open with its steps

#### Scenario: A story card selected in the Story Editor is displayed in the Story Explorer and the Content Viewer

*Given* the Story Editor is the parent, and the Story Explorer and the Content Viewer are synced
*When* the Person selects the story card *Add Book To Cart*

```realization
pane.select(SelectionPath(stories, Sell Books, Add Book To Cart))
  -> Session.select(path)
storyExplorer.follow()
contentViewer.follow()
```

*Then* the Story Explorer shows *Add Book To Cart* selected, open with its scenarios
*And* the Content Viewer shows the story map at the line of *Add Book To Cart*
*But* no open file request is sent to the chat

#### Scenario: A class a step names is displayed in the Class Explorer, not drawn as a box in the Story Explorer

*Given* the Story Explorer is the parent and the Class Explorer is synced
*And* the step *the cart holds one book* names the class *Cart*
*When* the Person selects *Cart* in that step in the Story Explorer

```realization
pane.select(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart holds one book, names, Cart))
  -> Session.select(path)
classExplorer.follow()
```

*Then* the Class Explorer shows the class *Cart* selected, open with its operations and properties
*But* the Story Explorer draws no class box for *Cart*

## Story: Open Several Files From Graph Nodes

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "except for you're now selecting file(s), eg more than one file opens" |

#### Scenario: Selecting a node shows its lines

Changed by the person on 2026-12-15 ("this IS the content viewer; just scope to node(s) not files"): a node shows as its own lines, and its file a press away.

*Given* the Knowledge Graph app shows checkout-flow's graph  
  *But* no file is open  
*When* the Person selects Ticket.activate  
*Then* the Content Viewer shows lines 460 to 465 of ticket.py, the lines of Ticket.activate, and no other line of it

#### Scenario: Selecting a node whose file has moved says so

Found on 2026-11-19 (exploratory testing, pixel-08): a node whose file was moved or deleted after the graph was read answered no lines, as a node read from no lines does, so the selection did nothing and the file of the node selected before stayed on show with no word that this node's source was gone. Acceptance test: `space/session/session_graph_spec.py`.

*Given* the Knowledge Graph app shows the class Ticket, read from *ticket.py*, and *ticket.py* was moved on disk since the graph was read
*When* the Person selects Ticket
*Then* the Content Viewer says in Ticket's place that nothing is at *ticket.py*, naming the file
*And* the node selected before stays selected, with its own file on show

#### Scenario: Selecting a node whose file changed since the graph read it shows the node's lines as the file is now

Round 3 of exploratory testing (r3-lens-07): a file a chat changed after the graph was read kept its nodes' old line numbers, so the lines of another member were marked in the new text and the selected one stayed folded. Acceptance test: `space/session/session_graph_spec.py`.

*Given* the Knowledge Graph app shows Ticket.close, read from lines 5 to 6 of *ticket.py*, and two lines were added at the top of *ticket.py* since the graph was read
*When* the Person selects Ticket.close
*Then* the Content Viewer shows lines 7 to 8 of *ticket.py*, where Ticket.close is now

#### Scenario: Selecting nodes in two files shows the lines of both

*Given* the Knowledge Graph app shows checkout-flow's graph, with Ticket.activate selected  
*When* the Person also selects Board.reread  
*Then* the Content Viewer shows the lines of Ticket.activate in ticket.py, then those of Board.reread in board.py

#### Scenario: Collapse one open file, then every open file

Requested by the person on 2026-11-16: each of several open files collapses and expands on its own, with Collapse all and Expand all. Only the page shows it: `space/guidance_panel/app/shared/files/open-files.spec.ts`.

*Given* the Content Viewer shows nodes of ticket.py, board.py and story-map.md, one below another  
*When* the Person collapses board.py  
*Then* board.py's node shows only its name, and those of ticket.py and story-map.md keep their lines  
*When* the Person presses Collapse all  
*Then* every node shows only its name  
*When* the Person presses Expand all  
*Then* every node shows its lines again

#### Scenario: Selecting a folder's node shows the lines it covers in every listed file below it

*Given* the Knowledge Graph app shows checkout-flow's graph  
*When* the Person selects the Clean Engineering root, which no file's lines hold  
*Then* the Content Viewer shows the lines of ticket.py its classes cover  
  *And* below them lines 104 to 397 of board.py, the lines Board covers

#### Scenario: Selecting a package's node shows the lines it covers in every listed file below it

Round 3 of exploratory testing (r3-lens-01): a package, a module or an aggregate is read from a folder, and the refusal for a file moved since the graph was read took the folder for a file that is gone, so every folder node failed to open. Acceptance test: `space/session/session_graph_spec.py`.

*Given* the Knowledge Graph app shows checkout-flow's graph, whose package kanban is the folder holding ticket.py and board.py  
*When* the Person selects the package kanban  
*Then* the Content Viewer shows the lines of the class ticket.py holds and those of the class board.py holds  
  *But* a package whose folder was moved since the graph was read is refused, naming the folder

#### Scenario: Selecting a node of another project shows that project's file

*Given* the Knowledge Graph app is opened on ++another project++ and shows checkout-flow's graph, whose class Ticket defines delete
*When* the Person selects Ticket.delete
*Then* the Content Viewer shows Ticket.delete's lines in that project's ticket.py, not the CDD checkout's

#### Scenario: Selecting a story whose scenarios are not read yet reads them on the press

*Given* the session lists checkout-flow's story map, eleven other story files and Delete Ticket's scenarios after them, none of the story files read yet  
*When* the Person selects Delete Ticket in the Knowledge Graph app  
*Then* the Content Viewer shows Delete Ticket's lines in its scenarios file, read on the press  
  *And* none of the other story files listed is read

## Story: Keep Open Nodes On The Pane

Increment 3 sketch, 2026-12-09: what a person opens or folds in a pane is kept on the pane, not in the page.

#### Scenario: A pane remembers the nodes open in it

*Given* the epic *Sell Books* is closed in the Knowledge Graph Explorer
*When* the Person opens it
*And* the Person reloads the pane

```realization
pane.open_node(SelectionPath(stories, Sell Books))
```

*Then* *Sell Books* is still open in the Knowledge Graph Explorer
*And* it stays as it was in the File Explorer

#### Scenario: A lane folded in the Story Editor stays folded

*Given* the epic *Sell Books* is open in the Story Editor
*When* the Person folds it

```realization
pane.close_node(SelectionPath(stories, Sell Books))
```

*Then* the lane shows folded
*And* a reloaded Story Editor shows it folded
*But* nothing is kept in the page's localStorage

## Story: Walk The Increment Tree

#### Scenario: The increments are their own view down the increment tree

Increment 3 sketch, 2026-12-09: "Increment is another view that goes down the increment tree".

*Given* the thin slice holds *Increment 3* with the story *Add Book To Cart*
*And* the guidance panel has the Specification stage selected
*When* the Person opens the increment view

```realization
trees = pane.trees()
```

*Then* it shows *Increment 3*, its stories, and under them their scenarios

#### Scenario: Scenarios leave the increment tree with the Specification stage

*Given* the increment view shows *Increment 3* with its stories and their scenarios
*When* the Person turns the Specification stage off in the guidance panel

```realization
guidanceSelection.toggle("specification")
trees = pane.trees()
```

*Then* the increment view shows *Increment 3* and its stories
*But* no scenario
