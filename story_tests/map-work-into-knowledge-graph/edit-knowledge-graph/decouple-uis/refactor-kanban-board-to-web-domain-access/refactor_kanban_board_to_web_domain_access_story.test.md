---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++ticket++ — a card on the CDD Kanban with its own session; the active ticket is the one every view shows.
- ++session++ — the ticket's folder of work, with the practices enabled for it and the stories it names: the ticket's scope.
- ++practice++ — a lens enabled on a session: Stories, DDD, UX, Clean Engineering or BDD.
- ++practice row++ — one fidelity's row in a ticket's practice grid ([FidelityProgress](../../../../../space/kanban/.context/kanban-model.md#fidelityprogress)).
- ++editor widget++ — the small control on the Stories story-map row that opens the Story UI editor ([BoardFidelity.editor](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended)).
- ++graph widget++ — the control on a ticket, beside its folder and file icons, that opens the Graph app on the ticket ([Graph.load_practice_roots](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended)).
- ++story map++ — the session's epics, sub-epics and stories, shown by the Story UI editor ([StoryMap](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++knowledge graph++ — the practice trees the Graph app shows of a session's checkout, narrowed to the session's areas.
- ++practice folder++ — the folder one of a session's enabled practices writes in, as the repository's `.context/config.json` names it or by the practice's default ([PracticeGuidance.session_folders](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended)).
- ++generated adapter++ — the `{Object}Adapter` and `{Object}ClientGenerated` the cdd_architecture pattern generates for a Python domain object.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### tickets ([Ticket](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#ticket-extended), [PracticeGuidance.session_folders](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended))

| ticket | stage | practices | practice folders | stories its session names |
| --- | --- | --- | --- | --- |
| ++checkout-flow++ | Implementation | Stories, UX, Clean Engineering | harness/.context/stories, harness/.context/ux, harness/.context | Open Story UI Side Panel From Chat Bar, Open Kanban Side Panel From Chat Bar |
| ++billing-report++ | Discovery | Stories, DDD | billing/.context/stories, billing/.context | Report Billing By Month |
| ++search-orders++ | Backlog | none: no session yet | none | none |

### practice rows ([BoardFidelity.editor](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended))

| practice row | editor widget |
| --- | --- |
| ++Stories story map++ | Story UI editor |
| ++Stories scenarios++ | none |
| ++UX mockup++ | none |
| ++Clean Engineering model++ | none |

### graph openings ([Graph.load_practice_roots](../../../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended))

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

## Story: Refactor Kanban Board To Web Domain Access

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:591-593` | Requested (2026-11-12, non-functional, "like above but for kanban board"): the CDD Kanban follows cdd_architecture and lern_domain_driven; its backend is the MCP-generated domain objects through the TypeScript adapter, not calls of its own |
| `space/kanban/app/src/kanban/board/board-api.ts` | Observed: *BoardApi* is the board's own call layer, posting to `/api/...` paths it names itself |
| `space/kanban/app/packages/session-board/app.ts:41-60` | Observed: hand-written routes `/api/update`, `/api/claude/open`, `/api/build` beside the generated ones |
| `harness/.context/grill-answers.md` (Board server's own routes) | Decided (2026-11-12): `claude/open` becomes `chat.open` on *Chat* in harness/chat, and Update reuses `app.install` of the Kanban app; the board's server keeps no route of its own |
| `space/guidance_panel/app/knowledge-graph/graph/GraphClient.ts:1-6` | Observed: the Graph app's finished shape (`GraphApi implements CddApi`, the server mounting the generated routes) |

#### Scenario: Every board call reaches the domain through its generated adapter

*Given* the cdd_architecture pattern has generated the adapters for ++Board++, ++Ticket++, ++FidelityProgress++ and ++BacklogItem++  
*When* the Agent refactors the CDD Kanban  
*Then* every call the CDD Kanban makes to the CDD domain goes through that object's generated client  
  *And* the board's server mounts only the generated routes for the domain  
  *And* the CDD Kanban keeps no route or call of its own to the domain's tools

#### Scenario: A move the agent makes shows on the board without a copy kept in the page

*Given* the CDD Kanban shows ++checkout-flow++ in Implementation In progress  
*When* the Agent moves ++checkout-flow++ to Implementation Done through the ticket's tools  
*Then* the CDD Kanban shows ++checkout-flow++ in Implementation Done on its next read of the board

#### Scenario: A board whose cdd server is down says so instead of drawing old state

*Given* the CDD Kanban is open  
  *But* the cdd server is not answering  
*When* the CDD Kanban reads the board  
*Then* the CDD Kanban says the cdd server is not answering and how to start it  
  *And* it shows no column as current
