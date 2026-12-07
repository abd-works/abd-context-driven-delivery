---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Integrate Practice Content Editor Apps On Board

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

## Story: Refactor Knowledge Graph App To Web Domain Access <!-- id:st-736j5q -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward On Session Board > Integrate Practice Content Editor Apps On Board > Agent --> Refactor Knowledge Graph App To Web Domain Access |
| `cdd_guidance/patterns/cdd_architecture` | the TypeScript language adapter the pattern generates |

#### Scenario: The Graph app reaches the CDD domain only through the generated adapter <!-- id:sc-wgr8ee -->

*Given* the cdd_architecture pattern has generated the TypeScript language adapter <!-- id:st-xyo3k3 -->  
*When* the Agent refactors the Graph app <!-- id:st-hity4u -->  
*Then* every call the Graph app makes to the CDD domain goes through the generated adapter <!-- id:st-6dyr1x -->  
  *And* the Graph app keeps no calls of its own to the domain's tools <!-- id:st-ogp45a -->
