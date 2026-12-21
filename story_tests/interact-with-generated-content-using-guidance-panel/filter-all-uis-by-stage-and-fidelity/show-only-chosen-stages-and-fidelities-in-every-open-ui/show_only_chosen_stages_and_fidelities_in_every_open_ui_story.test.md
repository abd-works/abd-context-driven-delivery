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

Map: [story-map.md](../../../../.context/story-map.md#e-filter-all-uis-by-stage-and-fidelity). Acceptance tests: `space/session/practices/practice_session_output_spec.py` and `space/kanban/kanban_tools_spec.py` for what the session answers; `panel/apps/guidance_panel/shared/files/file-bar.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md).

### Domain terms

- design canvas: a Claude Design canvas the UX mockup writes as files, one numbered version after another, under the UX root's `design-canvas/` folder (`design-canvas/version-N/project/canvas.json`); `design-canvas/versions.json` keeps the link each version was published at (`harness/design_canvas/versions.py` *CanvasVersions*).
- format group: the formats a filter chip stands for (`harness/markdown/format.py` `Format.GROUPS`): the diagram chip, drawn ◇, stands for `drawio`, `miro` and `claude_artifact`, and the UX mockup's design canvas is its `claude_artifact` (CDR 0006).

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

Map: [story-map.md](../../../../.context/story-map.md#e-filter-all-uis-by-stage-and-fidelity). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.py` for what the session answers, and the `*.story.ui_e2e_spec.py` files beside it in a real browser; `panel/apps/guidance_panel/shared/files/*.spec.ts` for what only the page shows.

Consolidated on 2026-11-14 from the board's Review Files In Viewer scenarios (this file, moved from `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-files-in-viewer/`), the chat bar's View Fidelity Files scenarios (`story_tests/move-work-forward-from-chat-bar/guide-work-through-practices/guide_work_through_practices_story.test.md`), the Story UI's acceptance-test link (`.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`), and the graph's source view stories (`harness/graph/.context/story-map.md`, Open Node Source, Unfold Calls And Classes In Source, Open Violation In Source). Scenario names kept from those sources are unchanged, so the shared steps still find them.

### Domain terms

- [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card): one session on the board.
- [session](../../../../space/kanban/.context/kanban-model.md#session): the work behind a ticket. It works in its workpath, and its files are named from there. The Files app reaches no file outside the session's roots.
- [chat](../../../../space/kanban/.context/kanban-model.md#chat): a Claude Code chat whose cdd-board mod checks in. Its queue holds the messages sent to it. A message is done once the chat's turn that worked on it has ended.
- [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`panel/apps/guidance_panel/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.
- [practice](../../../../space/guidance_panel/.context/files-app-model.md#practicesessionoutput-spacesessionpracticespractice_session_outputpy): a lens the session works through (Stories, DDD, UX, Clean Engineering, BDD), on or off for the session, with its own colour (`practice_session_output.py`).
- file manager: the session's reader and writer of the files under its roots (`space/session/files/file_manager.py`).
- [file comment](../../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts): a comment a person writes on lines of a file, kept in the session's folder. It is not sent, then sent, then processed.

### Evidence

| Source | Note |
|--------|------|
| `.sessions/review-work-in-board-files/review-work-in-board-files.md`, request of 2026-11-12 | A shared Monaco viewer typed on the file manager's file shape. Edit and Save. Comments go to the chat with the selected text and the file's name. |
| `.sessions/review-work-in-board-files/file-viewer-research.md`, "Recommendation" | Comments go through the chat queue, `chat.send`. A comment is anchored as `path:Lstart-Lend`. Send all sends every open comment at once. |
| The person, 2026-11-12 | "chat process comment and changes files then viewer is updated to reflect changes and comment is at processed stage; comment --> not sent, sent, processed; a send all open comment button top left of viewer and a clear processed comments button" |
| `.context/story-map.md`, Browse Ticket Files By Practice, 2026-11-12 | "put the filter toggles on the top"; filters preset when opening the files from the chat bar; the person can toggle them; coloured by practice. |
| The person, 2026-11-14 | "the patterns should be toggles at the top; be the practice color; and allow us to toggle the practice filter here (also toggles the command bar so they stay in sync)"; the toggles are practices. |
| The person, 2026-11-14 | "clicking on drawio --> open in new tab works but orig tab also getting moved to drawio; leave it on file explorer" |
| Walk of the Files app in the browser pane, 2026-11-14 | Observed: a file opens in the source view; Add comment, its marker, edit, delete and Send all work; a sent comment lands in the chat's prompt box; a `.drawio` file opens in the draw.io viewer. |
| `harness/chat/chat.py` `send`, `check_in` | `send(kind, text)` queues a command; a chat that has not checked in raises `ChatNotConnectedError`; a shown message moves to done when the chat's turn that worked on it ends. |
| The person, 2026-11-17, fixed in 331cdab19 | The Files app opened on *pml-web* showed *src/.context/domain-model.drawio* as a blank *Page-1*: the one draw.io viewer on 8791 had been started from `~/.cdd/runtime`, and was sent the file's path from *pml-web*'s root, which it looked for under its own. |

In every scenario, the [session](../../../../space/kanban/.context/kanban-model.md#session) of [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow works in *src/checkout*, in its Discovery stage, with Stories on and DDD off. Its *order.py* reads, at lines 12 to 14:

```
12 |     def place(self, cart: Cart) -> Order:
13 |         if not cart.items:
14 |             raise EmptyCartError(cart.id)
```

### Example: another project

A chat working in a repository other than the CDD checkout opens the Files app on that repository, while the Files app's server was started for the CDD checkout, and the one draw.io viewer every project shares runs from whichever project started it. A scenario's example named ++another project++ runs it that way, and everything the page shows must come from the project its link names.

| example | the Files app's server started for | the draw.io viewer started from | the page opened on |
| --- | --- | --- | --- |
| ++another project++ | the CDD checkout | a folder of its own, holding no diagram | a project other than the CDD checkout, whose checkout-flow session holds *space/kanban/ticket.py* (the class Ticket, its close and delete) and whose design-review session, working in *design*, holds *design/.context/story-map.drawio*, one page named *Checkout Story Map* with one cell, *Place Order* |

### Domain terms

- ++Files app++ — the guidance page's File Explorer and Content Viewer panes beside the chat, which list the session's files the guidance panel chooses and show the open ones in the source view (`panel/apps/file_explorer/`, `panel/apps/content_viewer/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `panel/apps/guidance_panel/shared/files/files-graph.spec.ts` (the page), `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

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

## Story: Show Only Chosen Stages And Fidelities In Every Open UI

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "graph filtered like file filter is" |
| Graph app, Filter By Node Type, Filter By Connector, Select All Or No Filter Choices (Observed) | `Graph.filter_choices`, `Filter._on_relationship`, `FilterView.tsx` |
| person's decision, 2026-11-16 | The file list stays the one file filter. A node filter is a different filter, on the graph's nodes, and it extends the file filter rather than replacing it: both apply, the node filter only narrows the nodes of the files listed and never brings back a file the list leaves out. |
| user request, 2026-11-16 | "Collapse the graph filters by default — let users expand if they want them." |

#### Scenario: Choosing a node type keeps only those nodes

*Given* the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on  
*When* the Person filters the graph to operations  
*Then* the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread

#### Scenario: Offer the design canvas under the diagram format while UX is on

*Given* the session of ticket checkout-flow has UX on and its Specification stage selected
*When* the Files app shows its format chips
*Then* the diagram chip ◇ is among them, standing for drawio and claude_artifact, because the UX mockup draws its design canvas as a Claude artifact

#### Scenario Outline: Show a design canvas in its design-canvas folder

*Given* the UX root of the {session} session of {project} holds `{canvas}`, published at its link in `{versions}`
*And* the diagram chip ◇ is selected
*When* the file bar shows its files in their folders
*Then* the design canvas is listed by the title it is published under, {title}, in the `design-canvas` folder, beside `versions.json`, not three folders down in its version's `project` folder
*And* pressing it opens the design canvas at {link} in a tab of its own, not the text of `canvas.json`

##### Examples

| example | project | session | canvas | versions | title | link |
| --- | --- | --- | --- | --- | --- | --- |
| this checkout | the CDD checkout | checkout-flow | design-canvas/version-2/project/canvas.json | design-canvas/versions.json | ux-mockup.version-2 | its link |
| another project | ++another project++ | design-review | design/ux/design-canvas/version-1/project/canvas.json | design/ux/design-canvas/versions.json | ux-mockup.version-1 | the link that project keeps |

#### Scenario: List the canvas a session folder or the root holds

*Given* the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder
*When* the Files app lists every file under the session's root
*Then* the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too

#### Scenario: A format press made while the list is read again is still made

Found by the hardening regression run, 2026-11-26 (`bolt-2-format-press-dropped-while-list-read-again.md`).

*Given* the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection
*When* the Person presses the markdown chip
*Then* the session's selection has markdown chosen, and the markdown chip shows selected
*And* a second press while the Person's own press is still filtering starts no second change

#### Scenario: Show each practice as a toggle in its colour

*Given* checkout-flow works on Stories and has DDD turned off
*When* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) opens
*Then* the top of the page shows a Stories toggle filled in Stories' colour, *#6BCB77*
*And* a DDD toggle drawn as an outline in DDD's colour, *#6C5CE7*

#### Scenario: List only the files of the practices turned on

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets)'s link names stories-story-map and ddd-bounded-context
*But* checkout-flow has DDD turned off
*When* the Files app opens
*Then* it lists *story-map.md*
*But* not *bounded-context-map.md*

#### Scenario: Turn a practice on to show its files

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows the DDD toggle as an outline
*When* the Person turns DDD on
*Then* checkout-flow's session works on DDD, saved in its session.json
*And* the DDD toggle fills in DDD's colour
*And* the Files app lists *bounded-context-map.md* beside *story-map.md*
*And* the Files app can Keep Chat Bar Practices In Sync

#### Scenario: Turn a practice off to hide its files

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows the Stories toggle filled
*When* the Person turns Stories off
*Then* checkout-flow's session no longer works on Stories
*And* the Stories toggle shows as an outline
*And* the Files app no longer lists *story-map.md*

#### Scenario: Turn a practice off before any stage is selected

Round 3 of exploratory testing (r3-lens-05): with no stage selected yet the page listed every fidelity its link names, whatever practices were on, so a practice turned off kept its files in the list and its tree in the Knowledge Graph app. The page: `panel/apps/guidance_panel/shared/files/files-page.spec.ts`.

*Given* the Files app's link names stories-story-map and ddd-bounded-context, and no stage was selected for checkout-flow yet
*When* the Person turns DDD off
*Then* the Files app lists *story-map.md*
  *But* no longer *bounded-context-map.md*

#### Scenario: Show a practice turned on in the Files app on the chat bar

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) was opened from *checkout-chat*, which has checked in
*When* the Person turns DDD on in the Files app
*Then* *checkout-chat*'s chat bar, waiting on [session.guidance_selection_after](../../../../space/session/session.py), shows ddd-bounded-context's dot
*And* no refresh message is sent to *checkout-chat*

#### Scenario: Show a practice turned off on the chat bar in the Files app

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows the DDD toggle filled
*When* the Person turns DDD off on the chat bar
*Then* within a second, with no press in the Files app, the DDD toggle shows as an outline
*And* the Files app no longer lists *bounded-context-map.md*

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "graph filtered like file filter is" |
| `files-page.ts` `filesShown`, `file-bar.ts` `entries` | the filters the file list applies today |

#### Scenario: A practice turned off leaves the Knowledge Graph app

*Given* the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on  
*When* the Person turns Clean Engineering off  
*Then* the Knowledge Graph app holds only the Stories tree  
  *And* the file list, switched back, lists only story-map.md

#### Scenario: Every practice turned off leaves the Knowledge Graph app with no tree

Round 3 of exploratory testing (r3-lens-06): with no practice on, the graph was still built, by a worker that took no practice for every practice, and the Knowledge Graph app showed its traceback. Acceptance tests: `space/session/session_graph_spec.py`, and with a real worker `space/session/session_graph_heavy_spec.py`.

*Given* the Knowledge Graph app shows checkout-flow's graph
*When* the Person turns every practice off
*Then* the Knowledge Graph app holds no tree, since no practice reads the files listed
  *But* shows no failure

#### Scenario: The Changed button keeps only the nodes of changed files

*Given* the Knowledge Graph app shows checkout-flow's graph with Clean Engineering on  
*When* the Person narrows the files to those the branch changed  
*Then* the Clean Engineering tree holds Ticket and its operations  
  *But* not Board, since board.py is unchanged on the branch

#### Scenario: The chat bar's selected dots narrow the graph

*Given* the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on  
*When* the Person selects only the Stories dot on the chat bar  
*Then* the Knowledge Graph app holds only the Stories tree

#### Scenario: Show only what the chosen stage writes in both panes

*Given* checkout-flow's story Add Book is on the story map, with one scenario in its scenarios file  
*When* the Person opens the guidance page with only Discovery chosen  
*Then* the Knowledge Graph app shows the story Add Book  
  *But* no scenario and no step  
  *And* the File Explorer lists the story map and no file of the story tests

#### Scenario: Turn Specification off while Implementation shows its story tests

*Given* Discovery, Specification and Implementation are chosen, so the Knowledge Graph app shows the scenario Add one book of Add Book's scenarios file and Remove the only book of Remove Book's story test  
*When* the Person turns Specification off in the guidance panel  
*Then* the Knowledge Graph app no longer shows Add one book, and still shows Remove the only book under Remove Book

#### Scenario: Turn Implementation off while Specification shows its scenarios

*Given* Discovery, Specification and Implementation are chosen  
*When* the Person turns Implementation off in the guidance panel  
*Then* the Knowledge Graph app no longer shows Remove the only book, and still shows Add one book under Add Book

#### Scenario: Show only what a stage writes, under the stories it is of

*Given* only Discovery is chosen, so the Knowledge Graph app shows the stories alone  
*When* the Person turns Implementation on and Discovery off in the guidance panel  
*Then* the Knowledge Graph app shows Remove the only book under its story Remove Book and its epics

#### Scenario: Show no node of a code file while markdown alone is chosen

*Given* Discovery, Specification and Implementation are chosen, with the markdown and code formats on, which the File Explorer as the parent allows  
*When* the Person turns the code format off in the guidance panel, leaving markdown alone  
*Then* the Knowledge Graph app shows Add one book and not Remove the only book

#### Scenario: A stage turned off hides its nodes and leaves the tree open as it was

*Given* every file shows, Discovery and Specification are chosen, and the Person has opened the story Add Book and its epics in the Knowledge Graph app, which shows the scenario Add one book under it  
*When* the Person turns Specification off in the guidance panel  
*Then* the Knowledge Graph app no longer shows Add one book, and Add Book and its epics stay open where they were  
  *And* the Knowledge Graph app reads none of its practice trees again, since the tree it holds already has every node left to show

#### Scenario: A stage turned on again shows the nodes the tree already holds

*Given* every file shows, and the Person turned Specification off after opening the story Add Book with it on  
*When* the Person turns Specification on again in the guidance panel  
*Then* the Knowledge Graph app shows Add one book under Add Book again, without reading its practice trees

#### Scenario: Show the scenarios of a stage chosen beside it

*Given* the Knowledge Graph app shows Add Book without its scenario, with only Discovery chosen  
*When* the Person turns Specification on in the guidance panel  
*Then* the Knowledge Graph app shows the scenario Add one book under Add Book  
  *And* the File Explorer lists its scenarios file

#### Scenario: Show everything the stages cover though a fidelity was selected earlier

*Given* checkout-flow's session.json holds the fidelity story map selected, as the guidance panel once saved it  
*When* the Person opens the guidance page with Discovery and Specification chosen  
*Then* the Knowledge Graph app shows the story Add Book and its scenario  
  *And* the File Explorer lists the story map and the scenarios file

#### Scenario: Turn a practice off to take it out of both panes

*Given* checkout-flow works on Stories and DDD, with only Discovery chosen  
*When* the Person turns Stories off in the guidance panel  
*Then* the Knowledge Graph app shows no story  
  *And* the File Explorer no longer lists the story map
