---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar <!-- id:ep-9gilgf -->

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++app status row++ — the strip of the server health panel under the chat bar's health mark: MCP host, Tools, then each [app](../../../harness/.context/editor-apps/.context/editor-apps-model.md#app) the server health reports ([ServerHealth.apps](../../../harness/.context/editor-apps/.context/editor-apps-model.md#serverhealth-extended)), then the latest test runs.
- ++app++ — one CDD web app a person opens beside the chat: the Story UI editor, the Graph app or the CDD Kanban ([App](../../../harness/.context/editor-apps/.context/editor-apps-model.md#app)).
- ++app status++ — not installed, not running or running ([AppStatus](../../../harness/.context/editor-apps/.context/editor-apps-model.md#appstatus)).
- ++side panel++ — the pane beside the chat an app opens in, at the app's url.
- ++file viewer++ — the chat bar's files pane: one tab per file a fidelity declares.
- ++story map++ — a Stories file read as epics, sub-epics, stories and scenarios ([StoryMap](../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++chosen formats++ — the formats kept for a fidelity in the session, which the chat bar's chips and the Story UI's toggles both change ([FidelitySessionOutput.chosen_formats](../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelitysessionoutput-extended)).
- ++design view++ — the Claude Design link recorded for the latest version of the session's design canvas ([PracticeSessionOutput.design_view](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practicesessionoutput-extended)).
- ++practice root++ — the folder a session names for one of its enabled practices ([PracticeGuidance.session_root](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended)).
- ++violation++ — a rule a node in the latest graph breaks, with its file and the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### apps ([App](../../../harness/.context/editor-apps/.context/editor-apps-model.md#app))

| app | status row label | ports | page |
| --- | --- | --- | --- |
| ++Story UI editor++ | Story UI | 8778 (the board's server) | /story-map |
| ++Graph app++ | Graph | 5173, 5174, 5175, 5176 | / |
| ++CDD Kanban++ | Kanban | 8778 | / |

### app statuses ([AppStatus](../../../harness/.context/editor-apps/.context/editor-apps-model.md#appstatus))

| app status | the status row reads | a press on the app |
| --- | --- | --- |
| ++not installed++ | not installed | installs it, launches it, opens it in the side panel |
| ++not running++ | not running | launches it, opens it in the side panel |
| ++running++ | running :{port} | opens it in the side panel |

### sessions ([Session](../../../harness/.context/editor-apps/.context/editor-apps-model.md#session-extended), [PracticeGuidance.session_root](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended))

| session | practices enabled | practice roots | stories it names |
| --- | --- | --- | --- |
| ++checkout-flow++ | Stories, UX, Clean Engineering | harness/.context/stories, harness/.context/ux, harness/.context | Open Story UI Side Panel From Chat Bar, Open Kanban Side Panel From Chat Bar |
| ++billing-report++ | Stories, DDD | billing/.context/stories, billing/.context | Report Billing By Month |

### files ([PracticeGuidance.editor](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended), [StoryMap](../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended))

| file | practice | fidelity | editor tile |
| --- | --- | --- | --- |
| ++story-map.md++ | Stories | story map | Story UI editor |
| ++story-map.drawio++ | Stories | story map | Story UI editor |
| ++chat bar scenarios++ (`move-work-forward-from-chat-bar/.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`) | Stories | scenarios | Story UI editor |
| ++canvas.json++ (`harness/.context/ux/canvas.json`) | UX | mockup | none |
| ++this repository's story map++ (`.context/story-map.md`, laid out by hand) | Stories | story map | Story UI editor |
| ++this repository's thin slice++ (`.context/thin-slice.md`) | Stories | story map | none: its increments are edited on the story map |

### chosen formats ([FidelitySessionOutput.chosen_formats](../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelitysessionoutput-extended))

| fidelity | chosen formats | files a save writes |
| --- | --- | --- |
| ++story map, markdown and drawio++ | markdown, drawio | story-map.md, story-map.drawio |
| ++story map, markdown only++ | markdown | story-map.md |

### design views ([PracticeSessionOutput.design_view](../../../harness/.context/editor-apps/.context/editor-apps-model.md#practicesessionoutput-extended))

| session | design canvas version | design view |
| --- | --- | --- |
| ++checkout-flow design++ | version-2 under harness/.context/ux/design-canvas | https://claude.ai/design/checkout-flow-v2 |
| ++billing-report design++ | none: UX is not enabled | none |

### violations

| violation | rule | file | lines | story |
| --- | --- | --- | --- | --- |
| ++Ticket Archive name++ | verb-noun-format | .context/story-map.md | 86 to 88 | Ticket Archive |

## Story: Open Story UI Side Panel From Chat Bar <!-- id:st-d7qn8x -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:803-805` | Requested (2026-11-12): the app status row lists the Story UI editor with its status; a press installs, launches and opens it in the side panel; the file viewer shows a story-map editor tile for every Stories file |
| `harness/chat-ui/pane/hooks/health/server-health-wording.ts:19-28` | Observed: the row lists MCP host, Tools, Kanban app, Graph app, then the latest test runs |
| `harness/chat-ui/pane/hooks/board-chat/board-server.ts:40-120` | Observed: the chat bar starts the board only, in TypeScript; this moves to *App.open* |
| `harness/chat-ui/pane/hooks/chat-bar/fidelity-files-view.tsx:55-75` | Observed: the file viewer's tabs, and the "Open in draw.io" button a diagram tab already has, which the editor tile sits beside |

#### Scenario Outline: A press on the Story UI editor readies it by its status and opens it beside the chat <!-- id:sc-boba7n -->

*Given* ++checkout-flow++ is the session the chat works in <!-- id:st-1tc2aa -->  
  *And* the app status row reads Story UI ${status row reads} <!-- id:st-1gseom -->  
*When* the Person opens the ++Story UI editor++ from the app status row <!-- id:st-41rb8l -->  
*Then* the Story UI editor ${a press does} <!-- id:st-a0f86f -->  
  *And* the side panel shows ++checkout-flow++'s story map at http://127.0.0.1:8778/story-map <!-- id:st-bzd8jq -->  
  *And* the app status row reads Story UI running :8778 <!-- id:st-zz1o5f -->

##### Examples

| app status | status row reads | a press does |
| --- | --- | --- |
| not installed | not installed | is installed, launched and opened in the side panel |
| not running | not running | is launched and opened in the side panel |
| running | running :8778 | is opened in the side panel |

#### Scenario: An install that fails says what failed and how to fix it <!-- id:sc-urdicw -->

*Given* the app status row reads Story UI not installed <!-- id:st-nr9mzm -->  
  *But* npm install fails in the Story UI editor's folder with `npm ERR! code ENOENT` <!-- id:st-hvj66b -->  
*When* the Person opens the ++Story UI editor++ from the app status row <!-- id:st-xol7ln -->  
*Then* the side panel stays closed <!-- id:st-i5wy35 -->  
  *And* the server health panel says the Story UI install failed, with `npm ERR! code ENOENT` <!-- id:st-evvkv4 -->  
  *And* it says to run npm install in the Story UI editor's folder <!-- id:st-yl5uz3 -->  
  *And* the app status row still reads Story UI not installed <!-- id:st-s7t9ol -->

#### Scenario Outline: A Stories file's editor tile opens that file in the Story UI editor <!-- id:sc-nz26qn -->

*Given* ++checkout-flow++'s file viewer shows ++${file}++ <!-- id:st-4yag8o -->  
  *And* the Story UI editor is running <!-- id:st-tjvhdo -->  
*When* the Person opens ++${file}++ from its story-map editor tile <!-- id:st-7yhkan -->  
*Then* the side panel shows the Story UI editor on ++${file}++ <!-- id:st-amb206 -->  
  *And* it shows ${what it shows} <!-- id:st-8cnxdu -->

##### Examples

| file | what it shows |
| --- | --- |
| story-map.md | the epics, sub-epics and stories story-map.md holds |
| story-map.drawio | the epics, sub-epics and stories story-map.drawio holds |
| chat bar scenarios | the stories of Integrate Practice Content Editor Apps In Chat Bar with their scenarios |

#### Scenario: A file of another practice has no story-map editor tile <!-- id:sc-s3gx1m -->

*Given* ++checkout-flow++'s file viewer shows ++canvas.json++, a UX file <!-- id:st-mpvh1e -->  
*When* the Person looks at ++canvas.json++ in the file viewer <!-- id:st-gwg7cj -->  
*Then* the file viewer shows no story-map editor tile for ++canvas.json++ <!-- id:st-9zgd4h -->

## Story: Open Knowledge Graph Side Panel From Chat Bar <!-- id:st-6ulbdp -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:807-809` | Requested (2026-11-12, "same but for KG"): the status row lists the Graph app; a press installs, launches and opens it; the graph loads the folders the session's practice roots name and follows the session open in the project |
| `harness/graph/app/ports.json` | the Graph app's ports, 5173 to 5176 |
| `space/session/sessions.py:268-313` | Observed: a call that names no chat, as the Graph app's do, works in the session open in its project: the ticket of the worktree it names, else the project's own open session, the one the board shows as active. Decided (2026-11-12): no field records the session activated last ([Graph](../../../harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended)) |

#### Scenario Outline: A press on the Graph app readies it by its status and opens it beside the chat <!-- id:sc-fj7aqo -->

*Given* ++checkout-flow++ is the session open in the project <!-- id:st-7g63nv -->  
  *And* the app status row reads Graph ${status row reads} <!-- id:st-wk69f5 -->  
*When* the Person opens the ++Graph app++ from the app status row <!-- id:st-o5hw4f -->  
*Then* the Graph app ${a press does} <!-- id:st-iteqt5 -->  
  *And* the side panel shows the knowledge graph at http://127.0.0.1:5173/ <!-- id:st-hhnj5c -->  
  *And* the app status row reads Graph running :5173 <!-- id:st-z7wy7c -->

##### Examples

| app status | status row reads | a press does |
| --- | --- | --- |
| not installed | not installed | is installed, launched and opened in the side panel |
| not running | not running | is launched and opened in the side panel |
| running | running :5173 | is opened in the side panel |

#### Scenario: The graph loads the folders the session's practice roots name <!-- id:sc-w01nhn -->

*Given* ++checkout-flow++ is the session open in the project <!-- id:st-h9ji3p -->  
  *And* its practice roots are harness/.context/stories, harness/.context/ux and harness/.context <!-- id:st-js44vu -->  
*When* the Person opens the ++Graph app++ from the app status row <!-- id:st-awxwua -->  
*Then* the knowledge graph shows the Stories tree read from harness/.context/stories <!-- id:st-xa7s2w -->  
  *And* it shows the UX tree read from harness/.context/ux <!-- id:st-6mduog -->  
  *And* it shows the Clean Engineering tree read from harness/.context <!-- id:st-rjdt30 -->  
  *And* it shows no folder of ++billing-report++ <!-- id:st-noc21m -->

#### Scenario: The open graph follows the session open in the project <!-- id:sc-uolfke -->

*Given* the knowledge graph is open in the side panel on ++checkout-flow++'s practice roots <!-- id:st-9fuayh -->  
*When* ++billing-report++'s session is opened in the project <!-- id:st-6l9qe3 -->  
*Then* the knowledge graph shows the Stories tree read from billing/.context/stories <!-- id:st-mfxns2 -->  
  *And* it shows the DDD tree read from billing/.context <!-- id:st-99h44z -->  
  *And* it shows no folder of ++checkout-flow++ <!-- id:st-96q0g9 -->

## Story: Open Kanban Side Panel From Chat Bar <!-- id:st-nbna2k -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:811-813` | Requested (2026-11-12): the status row lists the CDD Kanban with its status; a press installs, launches and opens it in the side panel |
| `space/kanban/app/packages/session-board/ports.json` | the board's port, 8778 |

#### Scenario Outline: A press on the CDD Kanban readies it by its status and opens it beside the chat <!-- id:sc-wvs8e0 -->

*Given* ++checkout-flow++ is the session the chat works in <!-- id:st-uxaqtp -->  
  *And* the app status row reads Kanban ${status row reads} <!-- id:st-50d2q4 -->  
*When* the Person opens the ++CDD Kanban++ from the app status row <!-- id:st-vfl1mn -->  
*Then* the CDD Kanban ${a press does} <!-- id:st-y8qkpm -->  
  *And* the side panel shows the board at http://127.0.0.1:8778/ with ++checkout-flow++'s ticket outlined <!-- id:st-9atce9 -->  
  *And* the app status row reads Kanban running :8778 <!-- id:st-ot2hoa -->

##### Examples

| app status | status row reads | a press does |
| --- | --- | --- |
| not installed | not installed | is installed, launched and opened in the side panel |
| not running | not running | is launched and opened in the side panel |
| running | running :8778 | is opened in the side panel |

#### Scenario: A board that does not come up says so instead of opening an empty panel <!-- id:sc-rv9qtw -->

*Given* the app status row reads Kanban not running <!-- id:st-on2k3o -->  
  *But* nothing answers on port 8778 within the wait after the launch <!-- id:st-qm4ch4 -->  
*When* the Person opens the ++CDD Kanban++ from the app status row <!-- id:st-jxipay -->  
*Then* the side panel stays closed <!-- id:st-s0vn1z -->  
  *And* the server health panel says the Kanban did not start: nothing answered on port 8778 <!-- id:st-et5b3d -->  
  *And* the app status row still reads Kanban not running <!-- id:st-51t1t8 -->

## Story: Invoke Claude Design Story Explorer From Chat Bar <!-- id:st-ysi68n -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:815-817` | Requested (2026-11-12, for now): the file viewer has a link that opens the design view attached to the session; the explorer integration on the story map is deferred |
| `harness/design_canvas/versions.py` | Observed: *CanvasVersions* records the claude.ai link of each published version (`record_link`, `link`) |

Deferred (still Intended on the map, 2026-11-06): the story explorer opening below the story map on a story's design canvas screen. Its two scenarios are dropped from this increment until that integration is planned.

#### Scenario: The file viewer opens the session's design view <!-- id:sc-ntcdo1 -->

*Given* ++checkout-flow++'s UX practice has design canvas version-2 with the design view https://claude.ai/design/checkout-flow-v2 <!-- id:st-g7d3ra -->  
  *And* the file viewer is open on ++checkout-flow++ <!-- id:st-y63oq2 -->  
*When* the Person opens the design view from the file viewer <!-- id:st-ddvt3t -->  
*Then* https://claude.ai/design/checkout-flow-v2 opens in Claude Design <!-- id:st-s3wy86 -->

#### Scenario: A session with no design view offers no link <!-- id:sc-iy9y0l -->

*Given* ++billing-report++ has Stories and DDD enabled <!-- id:st-e1ddfr -->  
  *But* no design view is recorded for ++billing-report++ <!-- id:st-xxl7ve -->  
*When* the Person opens ++billing-report++'s file viewer <!-- id:st-r2uuri -->  
*Then* the file viewer shows no design view link <!-- id:st-t13juo -->

## Story: Deploy Story UI App With Board State <!-- id:st-68d4p5 -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:819-821` | Requested (2026-11-06, non-functional): the Story UI app runs on the same app server and instance as the board's state; Requested (2026-11-12): built with the cdd_web_domain_access and lern_domain_driven patterns |
| `../story-ui/packages/story-map-workspace/serve.ts` | Observed: today it runs its own API on port 3001 and Vite on 3000 |

#### Scenario: The board's server serves the Story UI editor <!-- id:sc-a9jk6z -->

*Given* the CDD Kanban runs on port 8778 <!-- id:st-9otj2f -->  
*When* the Agent deploys the Story UI editor with the board's state <!-- id:st-pdj50g -->  
*Then* the Story UI editor answers at http://127.0.0.1:8778/story-map <!-- id:st-q0wjh8 -->  
  *And* the app status row reads Story UI running :8778 <!-- id:st-0hj0u6 -->  
  *And* nothing answers for the Story UI on ports 3000 or 3001 <!-- id:st-t9ryy5 -->

#### Scenario: A ticket activated on the board is the one the Story UI editor shows <!-- id:sc-3pi9km -->

*Given* the Story UI editor is open on ++checkout-flow++'s story-map.md <!-- id:st-4zpk6t -->  
*When* the Person activates ++billing-report++'s ticket on the board <!-- id:st-ljwh4j -->  
*Then* the Story UI editor shows ++billing-report++'s story map, without a reload <!-- id:st-51l4iz -->

## Story: Open UX Design In Claude Design <!-- id:st-wuslct -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward From Chat Bar > Integrate Practice Content Editor Apps In Chat Bar > Person --> Open UX Design In Claude Design |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: The ticket's UX design opens as a design canvas <!-- id:sc-3plep7 -->

*Given* checkout-flow has UX enabled <!-- id:st-bh9lxs -->  
  *And* checkout-flow has a UX design canvas <!-- id:st-4jz43l -->  
*When* the Person opens checkout-flow's UX design from its ticket <!-- id:st-fwded1 -->  
*Then* the UX design opens as a design canvas in Claude Design <!-- id:st-w25spx -->

#### Scenario: A ticket without UX has no design to open <!-- id:sc-7gbisn -->

*Given* billing-report has Stories and DDD enabled <!-- id:st-6lsr5a -->  
  *But* UX is not enabled for billing-report <!-- id:st-fy1bdq -->  
*When* the Person looks at billing-report's ticket <!-- id:st-nhg50v -->  
*Then* the ticket offers no UX design <!-- id:st-ni13ki -->

## Story: Trace Story Through Artifacts <!-- id:st-jfr48f -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Move Work Forward From Chat Bar > Integrate Practice Content Editor Apps In Chat Bar > Person --> Trace Story Through Artifacts |
| `.sessions/_backlog/integrate-practice-content-editor-apps.md` | "Trace pane": a story's scenarios, tests, code and diagrams, read from the knowledge graph |

#### Scenario Outline: The Inspector traces a violation's story through its artifacts <!-- id:sc-owopyk -->

*Given* checkout-flow is the active ticket <!-- id:st-hpjxee -->  
  *And* generate has reloaded checkout-flow's graph <!-- id:st-86qtr8 -->  
*When* the Person opens the ++${violation}++ violation in the Inspector <!-- id:st-31ikbe -->  
*Then* ${file} opens at lines ${lines} <!-- id:st-fchta4 -->  
  *And* the trace under the file names ${story}, its scenarios, tests and code from the graph <!-- id:st-a8rjep -->

##### Examples

| violation | file | lines | story |
| --- | --- | --- | --- |
| Ticket Archive name | .context/story-map.md | 86 to 88 | Ticket Archive |
| Activate Ticket name | space/kanban/ticket.py | 212 to 213 | Activate Ticket |
