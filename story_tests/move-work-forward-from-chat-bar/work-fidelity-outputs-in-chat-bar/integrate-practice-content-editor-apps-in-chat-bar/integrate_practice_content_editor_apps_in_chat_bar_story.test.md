---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Integrate Practice Content Editor Apps In Chat Bar

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++app status row++ — the strip of the server health panel under the chat bar's health mark: MCP host, Tools, then each [app](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#app) the server health reports ([ServerHealth.apps](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#serverhealth-extended)), then the latest test runs.
- ++app++ — one CDD web app a person opens beside the chat: the Story UI editor, the Graph app or the CDD Kanban ([App](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#app)).
- ++app status++ — not installed, not running or running ([AppStatus](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#appstatus)).
- ++side panel++ — the pane beside the chat an app opens in, at the app's url.
- ++file viewer++ — the chat bar's files pane: one tab per file a fidelity declares.
- ++story map++ — a Stories file read as epics, sub-epics, stories and scenarios ([StoryMap](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++chosen formats++ — the formats kept for a fidelity in the session, which the chat bar's chips and the Story UI's toggles both change ([FidelitySessionOutput.chosen_formats](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelitysessionoutput-extended)).
- ++design view++ — the Claude Design link recorded for the latest version of the session's design canvas ([PracticeSessionOutput.design_view](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practicesessionoutput-extended)).
- ++practice root++ — the folder a session names for one of its enabled practices ([PracticeGuidance.session_root](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended)).
- ++violation++ — a rule a node in the latest graph breaks, with its file and the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

### apps ([App](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#app))

| app | status row label | ports | page |
| --- | --- | --- | --- |
| ++Story UI editor++ | Story UI | 8778 (the board's server) | /story-map |
| ++Graph app++ | Graph | 5173, 5174, 5175, 5176 | / |
| ++CDD Kanban++ | Kanban | 8778 | / |

### app statuses ([AppStatus](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#appstatus))

| app status | the status row reads | a press on the app |
| --- | --- | --- |
| ++not installed++ | not installed | installs it, launches it, opens it in the side panel |
| ++not running++ | not running | launches it, opens it in the side panel |
| ++running++ | running :{port} | opens it in the side panel |

### sessions ([Session](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#session-extended), [PracticeGuidance.session_root](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended))

| session | practices enabled | practice roots | stories it names |
| --- | --- | --- | --- |
| ++checkout-flow++ | Stories, UX, Clean Engineering | harness/.context/stories, harness/.context/ux, harness/.context | Open Story UI Side Panel From Chat Bar, Open Kanban Side Panel From Chat Bar |
| ++billing-report++ | Stories, DDD | billing/.context/stories, billing/.context | Report Billing By Month |

### files ([PracticeGuidance.editor](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practiceguidance-extended), [StoryMap](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended))

| file | practice | fidelity | editor tile |
| --- | --- | --- | --- |
| ++story-map.md++ | Stories | story map | Story UI editor |
| ++story-map.drawio++ | Stories | story map | Story UI editor |
| ++chat bar scenarios++ (`move-work-forward-from-chat-bar/.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`) | Stories | scenarios | Story UI editor |
| ++canvas.json++ (`harness/.context/ux/canvas.json`) | UX | mockup | none |
| ++this repository's story map++ (`.context/story-map.md`, laid out by hand) | Stories | story map | Story UI editor |
| ++this repository's thin slice++ (`.context/thin-slice.md`) | Stories | story map | none: its increments are edited on the story map |

### chosen formats ([FidelitySessionOutput.chosen_formats](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelitysessionoutput-extended))

| fidelity | chosen formats | files a save writes |
| --- | --- | --- |
| ++story map, markdown and drawio++ | markdown, drawio | story-map.md, story-map.drawio |
| ++story map, markdown only++ | markdown | story-map.md |

### design views ([PracticeSessionOutput.design_view](../../../../harness/.context/editor-apps/.context/editor-apps-model.md#practicesessionoutput-extended))

| session | design canvas version | design view |
| --- | --- | --- |
| ++checkout-flow design++ | version-2 under harness/.context/ux/design-canvas | https://claude.ai/design/checkout-flow-v2 |
| ++billing-report design++ | none: UX is not enabled | none |

### violations

| violation | rule | file | lines | story |
| --- | --- | --- | --- | --- |
| ++Ticket Archive name++ | verb-noun-format | .context/story-map.md | 86 to 88 | Ticket Archive |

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
