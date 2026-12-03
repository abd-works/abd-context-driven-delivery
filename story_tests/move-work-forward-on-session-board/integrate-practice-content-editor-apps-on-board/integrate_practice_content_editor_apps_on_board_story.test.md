---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Integrate Practice Content Editor Apps On Board <!-- id:ep-pwdzfs -->

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++ticket++ — a card on the CDD Kanban with its own session; the active ticket is the one every view shows.
- ++session++ — the ticket's folder of work, with the practices enabled for it and the stories it names: the ticket's scope.
- ++practice++ — a lens enabled on a session: Stories, DDD, UX, Clean Engineering or BDD.
- ++practice row++ — one fidelity's row in a ticket's practice grid ([FidelityProgress](../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelityprogress-extended)).
- ++editor widget++ — the small control on the Stories story-map row that opens the Story UI editor ([BoardFidelity.editor](../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended)).
- ++graph widget++ — the control on a ticket, beside its folder and file icons, that opens the Graph app on the ticket ([Graph.load_practice_roots](../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended)).
- ++story map++ — the session's epics, sub-epics and stories, shown by the Story UI editor ([StoryMap](../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++knowledge graph++ — the practice trees the Graph app loads from a session's practice roots.
- ++practice root++ — the folder a session names for one of its enabled practices ([PracticeGuidance.session_root](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended)).
- ++generated adapter++ — the `{Object}Adapter` and `{Object}ClientGenerated` the cdd_web_domain_access pattern generates for a Python domain object.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### tickets ([Ticket](../../../harness/.context/editor-apps/.context/editor-apps-model.md#ticket-extended), [PracticeGuidance.session_root](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended))

| ticket | stage | practices | practice roots | stories its session names |
| --- | --- | --- | --- | --- |
| ++checkout-flow++ | Implementation | Stories, UX, Clean Engineering | harness/.context/stories, harness/.context/ux, harness/.context | Open Story UI Side Panel From Chat Bar, Open Kanban Side Panel From Chat Bar |
| ++billing-report++ | Discovery | Stories, DDD | billing/.context/stories, billing/.context | Report Billing By Month |
| ++search-orders++ | Backlog | none: no session yet | none | none |

### practice rows ([BoardFidelity.editor](../../../harness/.context/editor-apps/.context/editor-apps-model.md#boardfidelity-extended))

| practice row | editor widget |
| --- | --- |
| ++Stories story map++ | Story UI editor |
| ++Stories scenarios++ | none |
| ++UX mockup++ | none |
| ++Clean Engineering model++ | none |

### graph openings ([Graph.load_practice_roots](../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended))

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

## Story: Open Story UI On Ticket Scope <!-- id:st-cszqbp -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:575-577` | Requested (2026-11-06): the board opens the Story UI editor on the part of the story map the ticket covers; Requested (2026-11-12): a small editor widget on the ticket's Stories story-map row opens it |
| `space/kanban/app/src/kanban/ticket/practice-grid-view.tsx` | Observed: the ticket's practice grid, one row per fidelity |
| `cdd_guidance/practices/stories/model/story_map.py:1110` | Observed: *Descendants.stories_named* (`StoryMap.descendants`), which the ticket's scope reads |

#### Scenario: The story-map row's editor widget opens the Story UI editor on the ticket's stories <!-- id:sc-aovtnc -->

*Given* ++checkout-flow++'s session names Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar <!-- id:st-sontxl -->  
  *And* its ++Stories story map++ row shows .context/story-map.md <!-- id:st-am7w9t -->  
*When* the Person opens the Story UI editor from the ++Stories story map++ row's editor widget <!-- id:st-i2ck4v -->  
*Then* the Story UI editor opens on .context/story-map.md <!-- id:st-bg96ei -->  
  *And* it shows Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar under Integrate Practice Content Editor Apps In Chat Bar <!-- id:st-zw1llp -->  
  *And* it shows no other story of the map <!-- id:st-rkjli5 -->

#### Scenario: The person turns the ticket's scope off to see the whole map <!-- id:sc-3qokqv -->

*Given* the Story UI editor is open on ++checkout-flow++'s story map, showing the ticket's stories <!-- id:st-nzyr36 -->  
*When* the Person turns Ticket scope off <!-- id:st-pf908c -->  
*Then* the Story UI editor shows every story of the map <!-- id:st-3joddd -->  
  *And* a session that names no story shows the whole map with no Ticket scope toggle <!-- id:st-eos0lo -->

#### Scenario Outline: Only the Stories story-map row carries the editor widget <!-- id:sc-ys9qxt -->

*Given* ++checkout-flow++'s card is open on the board <!-- id:st-69z8f2 -->  
*When* the Person looks at the ++${practice row}++ row <!-- id:st-5bnjmz -->  
*Then* the row shows ${editor widget} <!-- id:st-cz428c -->

##### Examples

| practice row | editor widget |
| --- | --- |
| Stories story map | the editor widget for the Story UI editor |
| Stories scenarios | no editor widget |
| UX mockup | no editor widget |
| Clean Engineering model | no editor widget |

#### Scenario: A backlog item without a session has no editor widget <!-- id:sc-v0v7mt -->

*Given* ++search-orders++ is in the Backlog <!-- id:st-4lx6vr -->  
  *But* ++search-orders++ has no session yet <!-- id:st-wompb8 -->  
*When* the Person looks at ++search-orders++ on the board <!-- id:st-so0tsd -->  
*Then* ++search-orders++ shows no practice rows and no editor widget <!-- id:st-j6h63p -->

## Story: Filter Knowledge Graph To Ticket Scope <!-- id:st-p3g7l7 -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:579-581` | Requested (2026-11-06): the Graph app loads only the ticket's session folders; Requested (2026-11-12): a graph widget on the ticket, beside its folder and file icons, opens the graph on the ticket's scope |
| `space/session/session.py:222-243` | Observed: a session's graph holds only the practices it enabled |

#### Scenario: The ticket's graph widget opens the graph on the ticket's practice roots <!-- id:sc-59j6an -->

*Given* ++checkout-flow++'s practice roots are harness/.context/stories, harness/.context/ux and harness/.context <!-- id:st-q5kytr -->  
*When* the Person opens the knowledge graph from ++checkout-flow++'s graph widget <!-- id:st-x2twhp -->  
*Then* the Graph app opens on ++checkout-flow++'s practice roots: harness/.context/stories, harness/.context/ux and harness/.context <!-- id:st-fa08yj -->  
  *And* no folder of ++billing-report++ is loaded <!-- id:st-4sh1sk -->

#### Scenario: Another ticket's graph widget rescopes the open graph <!-- id:sc-nd0a9w -->

*Given* the knowledge graph is open on ++checkout-flow++'s practice roots <!-- id:st-fwp1e4 -->  
*When* the Person opens the knowledge graph from ++billing-report++'s graph widget <!-- id:st-1ydtgy -->  
*Then* the Graph app shows ++billing-report++'s practice roots: billing/.context/stories and billing/.context <!-- id:st-x78wgb -->  
  *And* no folder of ++checkout-flow++ is loaded <!-- id:st-orhzx9 -->

## Story: Filter Knowledge Graph To Ticket Practices <!-- id:st-1s3fbx -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:583-585` | Requested (2026-11-06): the Graph app opens with its practice filter set to the practices the ticket has turned on, or every practice on the board when opened from the board header |
| `.context/thin-slice.md` | increment 2 |

#### Scenario Outline: The graph shows only the practices of what it was opened from <!-- id:sc-xc7625 -->

*Given* ++billing-report++ has Stories and DDD enabled <!-- id:st-9lo87l -->  
  *And* ++checkout-flow++ has Stories, UX and Clean Engineering enabled <!-- id:st-0puv3y -->  
*When* the Person opens the knowledge graph from ++${opened from}++ <!-- id:st-dx63t4 -->  
*Then* the graph shows the ${practice trees} trees <!-- id:st-cz1sca -->  
  *And* it shows no tree of a practice not listed <!-- id:st-2da7o5 -->

##### Examples

| opened from | practice trees |
| --- | --- |
| billing-report's graph widget | Stories, DDD |
| checkout-flow's graph widget | Stories, UX, Clean Engineering |
| the board header | Stories, DDD, UX, Clean Engineering, BDD |

## Story: Invoke Story Explorer In Session Context <!-- id:st-mprdks -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward On Session Board > Integrate Practice Content Editor Apps On Board > Person --> Invoke Story Explorer In Session Context |
| `.context/thin-slice.md` | increment 4 |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The explorer plays the active ticket's stories on their design canvas screens <!-- id:sc-pu9a2j -->

*Given* ++checkout-flow++ is the active ticket <!-- id:st-l5fwo7 -->  
  *And* its story map shows Screen frames, with Activate Ticket on the CDD Kanban design canvas screen <!-- id:st-3cchu4 -->  
*When* the Person explores ++checkout-flow++'s stories from its story map <!-- id:st-u3mrzi -->  
*Then* the story explorer opens below the story map on Activate Ticket <!-- id:st-qpi0ti -->  
  *And* its frame shows the CDD Kanban design canvas screen <!-- id:st-xm9gbz -->

#### Scenario: Another ticket's explorer plays that ticket's stories <!-- id:sc-hu830v -->

*Given* the story explorer is open on ++checkout-flow++'s Activate Ticket <!-- id:st-c3qlye -->  
*When* the Person makes ++billing-report++ the active ticket <!-- id:st-jxf7f7 -->  
*Then* the story explorer closes <!-- id:st-j31n7s -->  
  *And* ++billing-report++'s story map shows in its place <!-- id:st-y48lzu -->

## Story: Deploy Knowledge Graph App With Board State <!-- id:st-u5b9rt -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:587-589` | Requested (2026-11-06, non-functional): the Graph app runs on the same app server and instance as the board's state |
| `.context/thin-slice.md` | increment 2; non-functional, so it has no screen |

#### Scenario: The Graph app shares the board's state <!-- id:sc-pbet1f -->

*Given* ++checkout-flow++ is the board's active ticket <!-- id:st-21gvvm -->  
*When* the Agent deploys the Graph app with the board's state <!-- id:st-6nfsw0 -->  
*Then* the Graph app works on the same session and graph as the board's active ticket <!-- id:st-lw9mzf -->  
*When* the session open in the project becomes ++billing-report++'s, which the board then shows as active <!-- id:st-h27fnf -->  
*Then* the board's active ticket is ++billing-report++ <!-- id:st-2hmgb4 -->  
  *And* the graph shows ++billing-report++'s practice roots on its next read, without a reload <!-- id:st-bbfj8w -->

## Story: Refactor Kanban Board To Web Domain Access <!-- id:st-5hvvkh -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:591-593` | Requested (2026-11-12, non-functional, "like above but for kanban board"): the CDD Kanban follows cdd_web_domain_access and lern_domain_driven; its backend is the MCP-generated domain objects through the TypeScript adapter, not calls of its own |
| `space/kanban/app/src/kanban/board/board-api.ts` | Observed: *BoardApi* is the board's own call layer, posting to `/api/...` paths it names itself |
| `space/kanban/app/packages/session-board/app.ts:41-60` | Observed: hand-written routes `/api/update`, `/api/claude/open`, `/api/build` beside the generated ones |
| `harness/.context/grill-answers.md` (Board server's own routes) | Decided (2026-11-12): `claude/open` becomes `chat.open` on *Chat* in harness/chat, and Update reuses `app.install` of the Kanban app; the board's server keeps no route of its own |
| `harness/graph/app/graph/GraphClient.ts:1-6` | Observed: the Graph app's finished shape (`GraphApi implements CddApi`, the server mounting the generated routes) |

#### Scenario: Every board call reaches the domain through its generated adapter <!-- id:sc-7fic7e -->

*Given* the cdd_web_domain_access pattern has generated the adapters for ++Board++, ++Ticket++, ++FidelityProgress++ and ++BacklogItem++ <!-- id:st-g1a6dl -->  
*When* the Agent refactors the CDD Kanban <!-- id:st-px70om -->  
*Then* every call the CDD Kanban makes to the CDD domain goes through that object's generated client <!-- id:st-hvflrz -->  
  *And* the board's server mounts only the generated routes for the domain <!-- id:st-lfo7x0 -->  
  *And* the CDD Kanban keeps no route or call of its own to the domain's tools <!-- id:st-ms2xf3 -->

#### Scenario: A move the agent makes shows on the board without a copy kept in the page <!-- id:sc-n7ogir -->

*Given* the CDD Kanban shows ++checkout-flow++ in Implementation In progress <!-- id:st-opb11u -->  
*When* the Agent moves ++checkout-flow++ to Implementation Done through the ticket's tools <!-- id:st-zv2436 -->  
*Then* the CDD Kanban shows ++checkout-flow++ in Implementation Done on its next read of the board <!-- id:st-xp6qsn -->

#### Scenario: A board whose cdd server is down says so instead of drawing old state <!-- id:sc-j6sm8t -->

*Given* the CDD Kanban is open <!-- id:st-f46uo2 -->  
  *But* the cdd server is not answering <!-- id:st-atoiwi -->  
*When* the CDD Kanban reads the board <!-- id:st-ms91n7 -->  
*Then* the CDD Kanban says the cdd server is not answering and how to start it <!-- id:st-w89yx9 -->  
  *And* it shows no column as current <!-- id:st-qvfgxg -->

## Story: Refactor Knowledge Graph App To Web Domain Access <!-- id:st-736j5q -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward On Session Board > Integrate Practice Content Editor Apps On Board > Agent --> Refactor Knowledge Graph App To Web Domain Access |
| `cdd_guidance/patterns/cdd_web_domain_access` | the TypeScript language adapter the pattern generates |

#### Scenario: The Graph app reaches the CDD domain only through the generated adapter <!-- id:sc-wgr8ee -->

*Given* the cdd_web_domain_access pattern has generated the TypeScript language adapter <!-- id:st-xyo3k3 -->  
*When* the Agent refactors the Graph app <!-- id:st-hity4u -->  
*Then* every call the Graph app makes to the CDD domain goes through the generated adapter <!-- id:st-6dyr1x -->  
  *And* the Graph app keeps no calls of its own to the domain's tools <!-- id:st-ogp45a -->
