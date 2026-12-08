---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

Map: [story-map.md](../../../../.context/story-map.md#e-open-files-in-files-app). Acceptance tests: `harness/whiteboard/whiteboard_spec.py` and `space/session/practices/practice_session_output_spec.py` for what the session answers; `harness/files_app/app/files/file-bar.spec.ts`, `files-page.spec.ts` (Open Whiteboard In Files App) and `whiteboard-canvas.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md).

### Domain terms

- whiteboard file: a `.whiteboard` file a practice renders its diagram to, such as `.context/story-map.whiteboard` (`harness/whiteboard/whiteboard.py` *Whiteboard*), which the page reads as Python reads it (`harness/whiteboard/whiteboard_file.py` *WhiteboardFile*, `whiteboard-file.show`).
- board: the Claude Whiteboard artifact the whiteboard file was published to. Its address is kept in the whiteboard file itself, as the file's `board` field (`Whiteboard.board_of`), which the render's publish step writes once it creates the board.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++ticket++ — a card on the CDD Kanban with its own session; the active ticket is the one every view shows.
- ++session++ — the ticket's folder of work, with the practices enabled for it and the stories it names: the ticket's scope.
- ++practice++ — a lens enabled on a session: Stories, DDD, UX, Clean Engineering or BDD.
- ++practice row++ — one fidelity's row in a ticket's practice grid ([FidelityProgress](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelityprogress-extended)).
- ++editor widget++ — the small control on the Stories story-map row that opens the Story UI editor ([BoardFidelity.editor](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended)).
- ++graph widget++ — the control on a ticket, beside its folder and file icons, that opens the Graph app on the ticket ([Graph.load_practice_roots](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended)).
- ++story map++ — the session's epics, sub-epics and stories, shown by the Story UI editor ([StoryMap](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++knowledge graph++ — the practice trees the Graph app loads from a session's practice roots.
- ++practice root++ — the folder a session names for one of its enabled practices ([PracticeGuidance.session_root](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended)).
- ++generated adapter++ — the `{Object}Adapter` and `{Object}ClientGenerated` the cdd_architecture pattern generates for a Python domain object.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### tickets ([Ticket](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#ticket-extended), [PracticeGuidance.session_root](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended))

| ticket | stage | practices | practice roots | stories its session names |
| --- | --- | --- | --- | --- |
| ++checkout-flow++ | Implementation | Stories, UX, Clean Engineering | harness/.context/stories, harness/.context/ux, harness/.context | Open Story UI Side Panel From Chat Bar, Open Kanban Side Panel From Chat Bar |
| ++billing-report++ | Discovery | Stories, DDD | billing/.context/stories, billing/.context | Report Billing By Month |
| ++search-orders++ | Backlog | none: no session yet | none | none |

### practice rows ([BoardFidelity.editor](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended))

| practice row | editor widget |
| --- | --- |
| ++Stories story map++ | Story UI editor |
| ++Stories scenarios++ | none |
| ++UX mockup++ | none |
| ++Clean Engineering model++ | none |

### graph openings ([Graph.load_practice_roots](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended))

| opened from | graph scope | practice trees |
| --- | --- | --- |
| ++billing-report's graph widget++ | billing-report's practice roots | Stories, DDD |
| ++checkout-flow's graph widget++ | checkout-flow's practice roots | Stories, UX, Clean Engineering |
| ++the board header++ | the board's repository | every practice on the board |

### generated adapters

| domain object | generated client |
| --- | --- |
| ++Board++ | BoardClientGenerated |
| ++Ticket++ | TicketClientGenerated |
| ++FidelityProgress++ | FidelityProgressClientGenerated |
| ++BacklogItem++ | BacklogItemClientGenerated |

## Story: Open Any UI

Requested 2026-11-16, the person: "Same with whiteboard — if the diagram filter is on, we need a link to Claude whiteboard where we see a whiteboard file; whiteboard file entries don't open those files, they open the actual whiteboard."

Requested 2026-11-18 (Nov 18 demo fixes): "Whiteboard entry opens as an external link, not a canvas."

#### Scenario: Open a whiteboard's board in Claude

*Given* the session of ticket checkout-flow holds `.context/story-map.whiteboard`, and the file keeps its board's address
*And* the diagram chip ◇ is selected
*When* the file bar lists the Stories story map's files
*Then* the whiteboard is listed as story-map, marked as a whiteboard
*And* pressing it opens its board at its board's address, in Claude's artifact panel when a chat opened the page and in a browser tab when none did, never a drawing or the text of the file
*And* the board in Claude is a press away, at its board's address, opening in Claude's artifact panel

##### Example: another project

*Given* the Files app is opened on ++another project++, whose design-review session holds `design/.context/story-map.whiteboard`, and the file keeps its board's address
*And* the diagram chip ◇ is selected
*When* the file bar lists the Stories story map's files
*Then* the whiteboard is listed as story-map, marked as a whiteboard
*And* its board is at the address that project keeps, not one the CDD checkout keeps

#### Scenario: A whiteboard not on a board yet

*Given* `.context/story-map.whiteboard` was never published, so no address is kept for it
*When* the file bar lists it
*Then* it is listed as a whiteboard not on a board in Claude yet

#### Scenario: A board address that is no Claude address is never sent to the chat

*Given* `.context/story-map.whiteboard` keeps, as its board's address, text that is no address in Claude, such as another site, a script link, or an address followed by more lines, as a hand edit or a pulled branch can leave it
*When* the Person presses the whiteboard in the Files app opened from a chat
*Then* the chat is sent nothing, since the ask to open a board reaches it as the Person's own message
*And* the whiteboard is listed as not on a board in Claude yet

#### Scenario: Open the board from every session file

*Given* the board's address is kept for `.context/story-map.whiteboard`
*When* the Files app lists every file under the session's root
*Then* the whiteboard file is listed with its board's address, so it opens the board there too

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:575-577` | Requested (2026-11-06): the board opens the Story UI editor on the part of the story map the ticket covers; Requested (2026-11-12): a small editor widget on the ticket's Stories story-map row opens it |
| `space/kanban/app/src/kanban/ticket/practice-grid-view.tsx` | Observed: the ticket's practice grid, one row per fidelity |
| `cdd_guidance/practices/stories/model/story_map.py:1110` | Observed: *Descendants.stories_named* (`StoryMap.descendants`), which the ticket's scope reads |

#### Scenario: The story-map row's editor widget opens the Story UI editor on the ticket's stories

*Given* ++checkout-flow++'s session names Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar  
  *And* its ++Stories story map++ row shows .context/story-map.md  
*When* the Person opens the Story UI editor from the ++Stories story map++ row's editor widget  
*Then* the Story UI editor opens on .context/story-map.md  
  *And* it shows Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar under Integrate Practice Content Editor Apps In Chat Bar  
  *And* it shows no other story of the map

#### Scenario: The person turns the ticket's scope off to see the whole map

*Given* the Story UI editor is open on ++checkout-flow++'s story map, showing the ticket's stories  
*When* the Person turns Ticket scope off  
*Then* the Story UI editor shows every story of the map  
  *And* a session that names no story shows the whole map with no Ticket scope toggle

#### Scenario Outline: Only the Stories story-map row carries the editor widget

*Given* ++checkout-flow++'s card is open on the board  
*When* the Person looks at the ++${practice row}++ row  
*Then* the row shows ${editor widget}

##### Examples

| practice row | editor widget |
| --- | --- |
| Stories story map | the editor widget for the Story UI editor |
| Stories scenarios | no editor widget |
| UX mockup | no editor widget |
| Clean Engineering model | no editor widget |

#### Scenario: A backlog item without a session has no editor widget

*Given* ++search-orders++ is in the Backlog  
  *But* ++search-orders++ has no session yet  
*When* the Person looks at ++search-orders++ on the board  
*Then* ++search-orders++ shows no practice rows and no editor widget

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:579-581` | Requested (2026-11-06): the Graph app loads only the ticket's session folders; Requested (2026-11-12): a graph widget on the ticket, beside its folder and file icons, opens the graph on the ticket's scope |
| `space/session/session.py:222-243` | Observed: a session's graph holds only the practices it enabled |

#### Scenario: The ticket's graph widget opens the graph on the ticket's practice roots

*Given* ++checkout-flow++'s practice roots are harness/.context/stories, harness/.context/ux and harness/.context  
*When* the Person opens the knowledge graph from ++checkout-flow++'s graph widget  
*Then* the Graph app opens on ++checkout-flow++'s practice roots: harness/.context/stories, harness/.context/ux and harness/.context  
  *And* no folder of ++billing-report++ is loaded

#### Scenario: Another ticket's graph widget rescopes the open graph

*Given* the knowledge graph is open on ++checkout-flow++'s practice roots  
*When* the Person opens the knowledge graph from ++billing-report++'s graph widget  
*Then* the Graph app shows ++billing-report++'s practice roots: billing/.context/stories and billing/.context  
  *And* no folder of ++checkout-flow++ is loaded

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward On Session Board > Integrate Practice Content Editor Apps On Board > Person --> Invoke Story Explorer In Session Context |
| `.context/thin-slice.md` | increment 4 |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The explorer plays the active ticket's stories on their design canvas screens

*Given* ++checkout-flow++ is the active ticket  
  *And* its story map shows Screen frames, with Activate Ticket on the CDD Kanban design canvas screen  
*When* the Person explores ++checkout-flow++'s stories from its story map  
*Then* the story explorer opens below the story map on Activate Ticket  
  *And* its frame shows the CDD Kanban design canvas screen

#### Scenario: Another ticket's explorer plays that ticket's stories

*Given* the story explorer is open on ++checkout-flow++'s Activate Ticket  
*When* the Person makes ++billing-report++ the active ticket  
*Then* the story explorer closes  
  *And* ++billing-report++'s story map shows in its place
