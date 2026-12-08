---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Lay Out Panes Under Guidance Panel <!-- id:ep-gw6eng -->

Map: [story-map.md](../../../../.context/story-map.md#e-lay-out-panes-under-guidance-panel). Model: [panes-model.md](../../../../harness/panes/.context/panes-model.md), [guidance-panel-model.md](../../../../space/guidance_panel/.context/guidance-panel-model.md).

Every UI is a pane of the guidance page: the panel is its own pane across the top, and the panes that are on show below it from left to right, each resized, reordered and stacked by dragging or with a button.

### Domain terms

- [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage): the one page the CDD UIs open in, the guidance panel's pane across the top and every other UI a pane below it.
- [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel): the pane across the top that holds the session, the guidance selection, the panes' switches, the chat, the apps and the version.
- [pane](../../../../harness/panes/.context/panes-model.md#pane): one UI under the panel, housed in its own app: the board, the Story UI, the File Explorer, the Content Viewer, the Knowledge Graph app or the Story Explorer.
- [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout): the project's panes, which are on, their order and shares of the row, which are stacked, which is the parent and which follow it.
- [session](../../../../space/session/.context/session-model.md#session): the work the page shows; its version moves at every change to what the panes show, the one notice every pane follows.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-07 | "the panel is its own pane across the top of the UI, not part of KG"; "the other UIs are not separate browser windows, they are panes, housed in different apps; we don't need windows or tabs; messaging across should be a simple notify on change"; "all panes show up below top panel one after the other left to right" |
| The person, 2026-12-07 | "the panel needs the ability to toggle any other window on or off; think how to align with selected practices where it makes sense"; "panel needs active pane, parent type button to control sync, as well as sync all panes"; "panes can be sized, changed in order and be on top of each other by dragging or a button, whatever is easier" |

---


## Story: Show Guidance Panel Across The Top <!-- id:st-m9bu9v -->

### Examples

#### [session](../../../../space/session/.context/session-model.md#session)

| session | example | repo | stage | practices enabled | practices disabled | version |
| --- | --- | --- | --- | --- | --- | --- |
| session | graph-fixes | abd-cdd | Specification | Stories, Clean Engineering | UX, DDD, BDD | 41 | <!-- id:ex-yqmuic -->

#### [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | three panes on | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-dqp38p -->
| pane layout | every pane off | none | board, Story UI, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-thq9en -->
| pane layout | Story UI off | board 0.4, Knowledge Graph app 0.3 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-0r0d0l -->
| pane layout | board and graph halves | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-sdyygx -->
| pane layout | explorer and viewer side by side | board 0.6, File Explorer 0.2, Content Viewer 0.2 | Story UI, Knowledge Graph app, Story Explorer | none | none | none | <!-- id:ex-v4o600 -->
| pane layout | viewer stacked on explorer | board 0.6, File Explorer with Content Viewer 0.4 | Story UI, Knowledge Graph app, Story Explorer | Content Viewer below File Explorer | none | none | <!-- id:ex-r4mf76 -->

### Behaviors


#### Scenario: Open the page with the panel above every pane <!-- id:sc-v14a6r -->

*Given* the repo abd-cdd is selected, and its [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open at the Specification stage, and the session saved Stories and Clean Engineering enabled and UX, DDD and BDD disabled <!-- id:st-q3um0z -->
*And* its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/three-panes-on) has the board, the Story UI and the Knowledge Graph app on, and the File Explorer, the Content Viewer and the Story Explorer off <!-- id:st-jv88qe -->
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) <!-- id:st-ojwrqi -->
*Then* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) spans the full width of the page, above every [pane](../../../../harness/panes/.context/panes-model.md#pane) <!-- id:st-7flovh -->
*And* the panel shows the selected repo abd-cdd, its open session graph-fixes and its stage Specification <!-- id:st-xkcfze -->
*And* it shows Stories and Clean Engineering enabled and on, and UX, DDD and BDD disabled and dimmed, as the session saved them <!-- id:st-jglgp9 -->
*And* it shows the switches of the board, the Story UI and the Knowledge Graph app on, and of the File Explorer, the Content Viewer and the Story Explorer off <!-- id:st-aaialg -->
*And* the board, the Story UI and the Knowledge Graph app show below the panel <!-- id:st-e75pg4 -->
*But* none of them draws its own top bar, with the session picker and filters each app shows when it is opened on its own <!-- id:st-u8o0kk -->


#### Scenario: Keep the panel when every pane is off <!-- id:sc-0qe3fl -->

*Given* the repo abd-cdd is selected, and its [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open at the Specification stage, and the session saved Stories and Clean Engineering enabled and UX, DDD and BDD disabled <!-- id:st-of0kr9 -->
*And* its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/every-pane-off) has every pane turned off by the Person <!-- id:st-9abi5o -->
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) <!-- id:st-n17him -->
*Then* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) spans the top of the page with the selected repo abd-cdd, its open session graph-fixes, its stage Specification, Stories and Clean Engineering enabled, and UX, DDD and BDD disabled <!-- id:st-pb8fr5 -->
*And* it shows the switches of all six panes off <!-- id:st-9xalaz -->
*And* the row below it says no pane is on <!-- id:st-uv3a3m -->


## Story: Show Panes Left To Right <!-- id:st-2wwfpe -->


#### Scenario: Lay out the panes that are on in their order <!-- id:sc-3w70lb -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/three-panes-on) has the board, the Story UI and the Knowledge Graph app on, in that order <!-- id:st-vmwkx2 -->
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) <!-- id:st-n9acnx -->
*Then* the board, the Story UI and the Knowledge Graph app show below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) from left to right <!-- id:st-98snxs -->
*And* they take 0.4, 0.3 and 0.3 of the row <!-- id:st-sq04g7 -->


#### Scenario: Share the row among the panes still on <!-- id:sc-exu8hg -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [Story UI off](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/story-ui-off) has the board at 0.4 of the row and the Knowledge Graph app at 0.3 on, and the Story UI off <!-- id:st-f1fok1 -->
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) <!-- id:st-1pofpu -->
*Then* the board and the Knowledge Graph app share the row, 4/7 and 3/7 of it, keeping their proportion <!-- id:st-wceut0 -->


## Story: Resize Pane <!-- id:st-t81gkn -->


#### Scenario: Widen one pane against its neighbour <!-- id:sc-eb7lfb -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [board and graph halves](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/board-and-graph-halves) has the board and the Knowledge Graph app as the only panes on, each taking half the row <!-- id:st-f1jxxi -->
*When* the Person widens the board to 0.6 of the row <!-- id:st-h3laky -->
*Then* the board takes 0.6 and the Knowledge Graph app 0.4 <!-- id:st-tr52s1 -->
*And* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens with those shares next time <!-- id:st-qmtm2y -->


#### Scenario: Keep every pane at least a tenth wide <!-- id:sc-14jldr -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [board and graph halves](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/board-and-graph-halves) has the board and the Knowledge Graph app each taking half the row <!-- id:st-i3mms3 -->
*When* the Person widens the board to 0.95 of the row <!-- id:st-a0fq2b -->
*Then* the board stops at 0.9 and the Knowledge Graph app keeps 0.1 <!-- id:st-7f7mdb -->


## Story: Reorder Panes <!-- id:st-67vhf4 -->


#### Scenario: Move a pane before another <!-- id:sc-uigvkp -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/three-panes-on) has the board, the Story UI and the Knowledge Graph app on, in that order <!-- id:st-2cnhy5 -->
*When* the Person moves the Knowledge Graph app before the board <!-- id:st-82x6im -->
*Then* the panes show the Knowledge Graph app, the board and the Story UI, from left to right <!-- id:st-8k5reu -->


#### Scenario: Move a pane one place along <!-- id:sc-6iy02i -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/three-panes-on) has the board, the Story UI and the Knowledge Graph app on, in that order <!-- id:st-b3j4oc -->
*When* the Person moves the board one place to the right <!-- id:st-uqop3f -->
*Then* the panes show the Story UI, the board and the Knowledge Graph app <!-- id:st-7phq73 -->


## Story: Stack Panes <!-- id:st-h944ps -->


#### Scenario: Stack one pane on another <!-- id:sc-nnh9pl -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [explorer and viewer side by side](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/explorer-and-viewer-side-by-side) has the File Explorer and the Content Viewer on, side by side, taking 0.2 of the row each <!-- id:st-ultzyl -->
*When* the Person stacks the Content Viewer on the File Explorer <!-- id:st-30ha8v -->
*Then* the Content Viewer shows below the File Explorer, the two [panes](../../../../harness/panes/.context/panes-model.md#pane) sharing one place 0.4 of the row wide <!-- id:st-277z23 -->
*And* each keeps its own title with its own buttons <!-- id:st-o7yekh -->


#### Scenario: Put a stacked pane back beside the others <!-- id:sc-ycmxt5 -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [viewer stacked on explorer](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/viewer-stacked-on-explorer) has the Content Viewer stacked below the File Explorer, in a place 0.4 of the row wide <!-- id:st-zvm3sf -->
*When* the Person puts the Content Viewer back beside the other panes <!-- id:st-bldr2y -->
*Then* the Content Viewer shows after the File Explorer, the two taking 0.2 of the row each <!-- id:st-qzve33 -->

