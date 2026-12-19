---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++ticket++ — a card on the CDD Kanban with its own session; the active ticket is the one every view shows.
- ++session++ — the ticket's folder of work, with the practices enabled for it and the stories it names: the ticket's scope.
- ++practice++ — a lens enabled on a session: Stories, DDD, UX, Clean Engineering or BDD.
- ++practice row++ — one fidelity's row in a ticket's practice grid ([FidelityProgress](../../../../space/kanban/.context/kanban-model.md#fidelityprogress)).
- ++editor widget++ — the small control on the Stories story-map row that opens the Story UI editor ([BoardFidelity.editor](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended)).
- ++graph widget++ — the control on a ticket, beside its folder and file icons, that opens the Graph app on the ticket ([Graph.load_practice_roots](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended)).
- ++story map++ — the session's epics, sub-epics and stories, shown by the Story UI editor ([StoryMap](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++knowledge graph++ — the practice trees the Graph app shows of a session's checkout, narrowed to the session's areas.
- ++practice folder++ — the folder one of a session's enabled practices writes in, as the repository's `.context/config.json` names it or by the practice's default ([PracticeGuidance.session_folders](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended)).
- ++generated adapter++ — the `{Object}Adapter` and `{Object}ClientGenerated` the cdd_architecture pattern generates for a Python domain object.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### tickets ([Ticket](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#ticket-extended), [PracticeGuidance.session_folders](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended))

| ticket | stage | practices | practice folders | stories its session names |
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
| ++billing-report's graph widget++ | billing-report's areas | Stories, DDD |
| ++checkout-flow's graph widget++ | checkout-flow's areas | Stories, UX, Clean Engineering |
| ++the board header++ | the board's repository | every practice on the board |

### generated adapters

| domain object | generated client |
| --- | --- |
| ++Board++ | BoardClientGenerated |
| ++Ticket++ | TicketClientGenerated |
| ++FidelityProgress++ | FidelityProgressClientGenerated |
| ++BacklogItem++ | BacklogItemClientGenerated |

## Story: Show Only Chosen Practices And Patterns In Every Open UI

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:583-585` | Requested (2026-11-06): the Graph app opens with its practice filter set to the practices the ticket has turned on, or every practice on the board when opened from the board header |
| `.context/thin-slice.md` | increment 2 |

#### Scenario Outline: The graph shows only the practices of what it was opened from

*Given* ++billing-report++ has Stories and DDD enabled  
  *And* ++checkout-flow++ has Stories, UX and Clean Engineering enabled  
*When* the Person opens the knowledge graph from ++${opened from}++  
*Then* the graph shows the ${practice trees} trees  
  *And* it shows no tree of a practice not listed

##### Examples

| opened from | practice trees |
| --- | --- |
| billing-report's graph widget | Stories, DDD |
| checkout-flow's graph widget | Stories, UX, Clean Engineering |
| the board header | Stories, DDD, UX, Clean Engineering, BDD |

#### Scenario: A practice turned off leaves every open pane

*Given* the guidance page is open on ++checkout-flow++ with DDD turned on beside its practices and every file shown  
  *And* the Knowledge Graph app and the File Explorer's graph both show the DDD tree  
*When* the Person turns DDD off in the guidance panel  
*Then* the Knowledge Graph app shows no DDD tree  
  *And* the File Explorer's graph shows no DDD tree

#### Scenario: Every practice turned off lists no file of a practice

*Given* the File Explorer lists ++checkout-flow++'s Session files, *story-map.md* among them  
*When* the Person turns every practice off in the guidance panel  
*Then* the File Explorer lists no file of a practice, *story-map.md* gone  
  *And* it lists *notes.md*, which no practice declares
