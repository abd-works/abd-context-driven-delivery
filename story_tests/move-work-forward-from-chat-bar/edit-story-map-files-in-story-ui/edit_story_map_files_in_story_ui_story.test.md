---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Edit Story Map Files In Story UI <!-- id:ep-v39w37 -->

### Domain terms

Each term links to its class in the model, [editor-apps-model.md](../../../harness/.context/editor-apps/.context/editor-apps-model.md).

- ++side panel++ — the pane beside the chat an app opens in, at the app's url.
- ++file viewer++ — the chat bar's files pane: one tab per file a fidelity declares.
- ++story map++ — a Stories file read as epics, sub-epics, stories and scenarios ([StoryMap](../../../harness/.context/editor-apps/.context/editor-apps-model.md#storymap-extended)).
- ++chosen formats++ — the formats kept for a fidelity in the session, which the chat bar's chips and the Story UI's toggles both change ([FidelitySessionOutput.chosen_formats](../../../harness/.context/editor-apps/.context/editor-apps-model.md#fidelitysessionoutput-extended)).

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

## Examples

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

## Story: Save Story Map Edit Through Domain <!-- id:st-ovpoco -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md:823-825` | Requested (2026-11-12): the story map's backend moves out of TypeScript into the MCP-generated domain objects, not a JSON story map; each edit is saved and rendered to the formats chosen in the chat bar, which the Story UI app can toggle |
| `../story-ui/packages/story-map-workspace/stories/stories.ts` | Observed: today the domain (`StoryMapModel`, `EpicModel`, `ScenarioModel`, `StoryMapRepository`) is TypeScript over a JSON story map |
| `cdd_guidance/patterns/cdd_web_domain_access` | `domain-lives-in-python`, `state-lives-behind-the-tool`, `fail-loud-on-mcp` |
| `harness/.context/grill-answers.md` (Decisions 2026-11-12, from the person) | Requested: descriptions on epics, sub-epics and stories, saved unchanged so hand-written maps are editable; scenario files editable; acceptance tests shown as links; examples as the model holds them; increments in the story model |
| `harness/.context/grill-answers.md` (Decided while closing the three Story UI gaps) | Decided (2026-11-12): an acceptance-test link opens the file in the chat bar's file viewer through `Chat.send` (`open_file`); example rows are edited through `Example`'s own tools and written back in their row; epic and sub-epic descriptions are edited on screen |

#### Scenario: An edit is saved in the story map file and rendered to the chosen formats <!-- id:sc-bgyb4k -->

*Given* ++checkout-flow++'s story-map fidelity has ++story map, markdown and drawio++ chosen <!-- id:st-bqigy2 -->  
  *And* the Story UI editor is open on ++story-map.md++ <!-- id:st-3ir5ke -->  
*When* the Person renames the story Open Kanban Side Panel From Chat Bar to Open Board Side Panel From Chat Bar <!-- id:st-r7wb37 -->  
*Then* ++story-map.md++ names the story Open Board Side Panel From Chat Bar <!-- id:st-365lfv -->  
  *And* ++story-map.drawio++ names the story Open Board Side Panel From Chat Bar <!-- id:st-e35lw7 -->  
  *And* no JSON story map is written <!-- id:st-0oulne -->

#### Scenario: A format turned off in the Story UI editor is off in the chat bar and left out of the next save <!-- id:sc-z411ac -->

*Given* ++checkout-flow++'s story-map fidelity has ++story map, markdown and drawio++ chosen <!-- id:st-h48jdx -->  
*When* the Person turns drawio off in the Story UI editor <!-- id:st-310i0c -->  
*Then* the chat bar's drawio chip shows off for the story-map fidelity <!-- id:st-rdno2h -->  
*When* the Person adds the story Open Graph Side Panel From Board under Integrate Practice Content Editor Apps In Chat Bar <!-- id:st-ripwbn -->  
*Then* ++story-map.md++ holds the new story <!-- id:st-3fdl7z -->  
  *And* ++story-map.drawio++ is left as it was <!-- id:st-fdqc3g -->

#### Scenario: The Story UI editor shows an edit the agent made through the tools <!-- id:sc-sbp9la -->

*Given* the Story UI editor is open on ++story-map.md++ <!-- id:st-h8obm7 -->  
  *And* the Agent renamed the story Trace Story Through Artifacts to Trace Story Across Artifacts through the story map's tools <!-- id:st-r1af2m -->  
*When* the Person reads the story map in the Story UI editor <!-- id:st-i03ntp -->  
*Then* the Story UI editor shows Trace Story Across Artifacts <!-- id:st-sszscr -->

#### Scenario: An edit with the cdd server down says so and is not shown as saved <!-- id:sc-0wurjb -->

*Given* the Story UI editor is open on ++story-map.md++ <!-- id:st-b2n41k -->  
  *But* the cdd server is not answering <!-- id:st-hx84kw -->  
*When* the Person renames the story Trace Story Through Artifacts <!-- id:st-vwcrr5 -->  
*Then* the Story UI editor says the cdd server is not answering and how to start it <!-- id:st-5aazba -->  
  *And* it still shows Trace Story Through Artifacts <!-- id:st-jfcw5v -->

#### Scenario: A story map laid out by hand is saved with every line an edit does not touch <!-- id:sc-knmz5i -->

*Given* the Story UI editor is open on ++this repository's story map++ <!-- id:st-9o80jz -->  
*When* the Person renames the story Open Story UI Side Panel From Chat Bar to Open Story UI Beside The Chat <!-- id:st-tbph1j -->  
*Then* ++this repository's story map++ changes only that story's heading <!-- id:st-f6fi33 -->  
  *And* the paragraphs under each heading, the lines above the first epic and every other heading stay as written <!-- id:st-pym8zf -->

## Story: Edit Descriptions And Increments On Story Map <!-- id:st-pxjfzf -->

#### Scenario: A story's description is the paragraph under its heading and is edited there <!-- id:sc-u9tw92 -->

*Given* the Story UI editor is open on ++this repository's story map++ <!-- id:st-lprmpo -->  
*When* the Person changes the description of Open Story UI Side Panel From Chat Bar <!-- id:st-543g92 -->  
*Then* the Story UI editor shows the new description on the story <!-- id:st-dnoc3j -->  
  *And* ++this repository's story map++ changes only the paragraph under that story's heading <!-- id:st-7buwqv -->

#### Scenario: An epic's and a sub-epic's description are edited on screen <!-- id:sc-b6izgu -->

*Given* the Story UI editor is open on ++this repository's story map++ <!-- id:st-hl59vo -->  
*When* the Person opens the epic Move Work Forward From Chat Bar and changes its description <!-- id:st-ziw9rz -->  
*Then* ++this repository's story map++ changes only the paragraph under that epic's heading <!-- id:st-519en6 -->  
*When* the Person opens the sub-epic Integrate Practice Content Editor Apps In Chat Bar and gives it a description <!-- id:st-0eir8a -->  
*Then* ++this repository's story map++ adds only that paragraph under that sub-epic's heading <!-- id:st-j19t8c -->

#### Scenario: Increments are edited through the story map and kept in its thin slice <!-- id:sc-adt6ra -->

*Given* the Story UI editor is open on ++this repository's story map++ <!-- id:st-3hybpb -->  
  *And* ++this repository's thin slice++ orders its increments <!-- id:st-qaifp3 -->  
*When* the Person adds the increment Edit Story Maps In Story UI and gives it Open Story UI Side Panel From Chat Bar <!-- id:st-pu3iui -->  
*Then* ++this repository's thin slice++ lists Edit Story Maps In Story UI after its last increment, with that story <!-- id:st-2fjmd8 -->  
  *And* the increment that delivered the story no longer lists it <!-- id:st-h52tpo -->  
  *And* every other line of ++this repository's thin slice++ stays as written <!-- id:st-uufsfg -->

## Story: Edit Scenario Files Through Story Model <!-- id:st-sjtiey -->

#### Scenario: A scenario file is edited in the Story UI editor through the story model <!-- id:sc-9z6184 -->

*Given* the Story UI editor is open on ++chat bar scenarios++ <!-- id:st-r782v5 -->  
*When* the Person adds the step "the story map file keeps its other lines" to a scenario <!-- id:st-gyyae3 -->  
*Then* ++chat bar scenarios++ holds the step under that scenario <!-- id:st-76k9pc -->  
  *And* every other line of ++chat bar scenarios++ stays as written <!-- id:st-xtvovy -->  
  *And* the Story UI editor shows each scenario's examples as the story model's one table, a row per example <!-- id:st-66rpp2 -->

#### Scenario: An example's cell is edited in the Story UI editor and written back in its row <!-- id:sc-5fia5e -->

*Given* the Story UI editor is open on ++chat bar scenarios++ <!-- id:st-iirpp6 -->  
*When* the Person changes the lines of the Ticket Archive name example of Trace Story Through Artifacts from 86 to 88 to 86 to 90 <!-- id:st-h08urv -->  
*Then* ++chat bar scenarios++ changes only that example's row <!-- id:st-djv9e8 -->  
  *And* the Story UI editor shows 86 to 90 in that row <!-- id:st-9nhjp1 -->

#### Scenario: An example named by its example column is renamed in that cell <!-- id:sc-3h7rm7 -->

*Given* the Story UI editor is open on a scenario file whose examples are named by their example column <!-- id:st-wpkf38 -->  
*When* the Person changes the example not running to stopped <!-- id:st-ky8nal -->  
*Then* the scenario file changes only that cell of its row <!-- id:st-18oea2 -->  
  *And* the Story UI editor names the example stopped <!-- id:st-77hu4s -->

#### Scenario: An example keeps the place its table gives it <!-- id:sc-w4en1r -->

*Given* the Story UI editor is open on ++chat bar scenarios++ <!-- id:st-rsnu6t -->  
*When* the Agent moves the second example of Trace Story Through Artifacts before the first <!-- id:st-v19ngu -->  
*Then* the story map refuses the move, saying an example keeps the place its table gives it <!-- id:st-rp637b -->  
  *And* ++chat bar scenarios++ stays as written <!-- id:st-0ngfcc -->

## Story: Link Story To Its Acceptance Tests <!-- id:st-dzmlsg -->

#### Scenario: A story's acceptance tests are links, not edited <!-- id:sc-4csaub -->

*Given* the Story UI editor is open on ++story-map.md++ beside ++checkout-flow++'s chat <!-- id:st-wsgj9y -->  
  *And* the session holds an acceptance-test file for Open Story UI Side Panel From Chat Bar <!-- id:st-9fv48v -->  
*When* the Person opens the story Open Story UI Side Panel From Chat Bar <!-- id:st-jecydc -->  
*Then* the Story UI editor links the story to its acceptance-test file <!-- id:st-vvxarc -->  
  *And* a press on the link shows the file in the chat bar's file viewer of ++checkout-flow++'s chat <!-- id:st-781oci -->  
  *But* the Story UI editor opens no file of its own <!-- id:st-of64ww -->  
  *And* no other story links to it <!-- id:st-dyw8pc -->

#### Scenario: A Story UI editor no chat opened says where to read a story's acceptance tests <!-- id:sc-kwbhul -->

*Given* the Story UI editor is open on ++story-map.md++ in a window no chat opened <!-- id:st-u6kr2x -->  
  *And* the session holds an acceptance-test file for Open Story UI Side Panel From Chat Bar <!-- id:st-10uqwl -->  
*When* the Person opens the story Open Story UI Side Panel From Chat Bar <!-- id:st-p3lro7 -->  
*Then* the Story UI editor names the acceptance-test file without a link <!-- id:st-z7byif -->  
  *And* it says to open the Story UI from the chat bar, or from a ticket with a chat, to read it in the chat's file viewer <!-- id:st-wtoyzs -->
