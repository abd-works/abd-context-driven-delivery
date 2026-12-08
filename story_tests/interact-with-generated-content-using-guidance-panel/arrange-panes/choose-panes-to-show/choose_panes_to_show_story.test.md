---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Choose Panes To Show <!-- id:ep-1ulp6v -->

Map: [story-map.md](../../../../.context/story-map.md#e-choose-panes-to-show). Model: [panes-model.md](../../../../harness/panes/.context/panes-model.md), [guidance-panel-model.md](../../../../space/guidance_panel/.context/guidance-panel-model.md).

The panel turns each pane on or off, by hand or with the practices it shows, and every pane on is told when what it shows changed.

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


## Story: Toggle Pane On Or Off <!-- id:st-xhr8fh -->

### Examples

#### [session](../../../../space/session/.context/session-model.md#session)

| session | example | repo | stage | practices enabled | practices disabled |
| --- | --- | --- | --- | --- | --- |
| session | filtered to Discovery | abd-cdd | Discovery | Stories, Clean Engineering | UX, DDD, BDD | <!-- id:ex-nk4eyp -->
| session | Stories disabled | abd-cdd | Specification | Clean Engineering | Stories, UX, DDD, BDD | <!-- id:ex-sd7k2w -->

#### [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | three panes on | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-ox8aq1 -->
| pane layout | every pane off | none | board, Story UI, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-fdnx2p -->
| pane layout | board and graph | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-4n8l3y -->
| pane layout | Story UI on by hand | Story UI 1.0, turned on with its switch | board, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-dk4vc3 -->
| pane layout | graph leads the board | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | Knowledge Graph app | board | <!-- id:ex-x7nbz0 -->

### Behaviors


#### Scenario: Turn a pane on from the panel <!-- id:sc-ajzemt -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/three-panes-on) has the File Explorer off <!-- id:st-65dken -->
*When* the Person turns the File Explorer's switch on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-ihjyoz -->
*Then* the File Explorer shows at the end of the row, the other [panes](../../../../harness/panes/.context/panes-model.md#pane) giving it an equal share <!-- id:st-b5mwoi -->
*And* it is on when the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens next time <!-- id:st-e1653w -->


#### Scenario: Turn a pane off from its title <!-- id:sc-61hs7o -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/three-panes-on) has the Story UI on, between the board and the Knowledge Graph app <!-- id:st-8o1r3z -->
*When* the Person turns the Story UI off from its own title <!-- id:st-rvxdc3 -->
*Then* the Story UI leaves the row and its switch in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is off <!-- id:st-m5l281 -->
*And* the board and the Knowledge Graph app share the row <!-- id:st-hxfqi4 -->


## Story: Turn On Practice With Its Pane <!-- id:st-28bel5 -->


#### Scenario Outline: Turn on Stories with a pane that shows it <!-- id:sc-vun5ms -->

*Given* the [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) saved Stories disabled, and the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/every-pane-off) has every pane off <!-- id:st-77sbb8 -->
*When* the Person turns the ${pane} on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-go1i1m -->
*Then* the ${pane} shows <!-- id:st-lpsq44 -->
*And* ${practice} is enabled and on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-sfanz6 -->

##### Examples

| pane | [practice](../../../../space/session/practices/.context/practices-model.md#practicesessionoutput) |
| --- | --- |
| Story UI | Stories | <!-- id:ex-4bqy8k -->
| Story Explorer | Stories | <!-- id:ex-v2qti4 -->

#### Scenario: Turn on no practice with a pane that shows every practice <!-- id:sc-nfgyvs -->

*Given* the [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) saved Stories disabled, and the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/every-pane-off) has every pane off <!-- id:st-b5kgm2 -->
*When* the Person turns the File Explorer on <!-- id:st-sgwfgr -->
*Then* the File Explorer shows <!-- id:st-ckjoog -->
*But* Stories stays disabled <!-- id:st-xoald7 -->


## Story: Notify Panes Of Change <!-- id:st-93pub5 -->

Three changes reach the panes: a filter, a selection, and an edit to the graph.


#### Scenario: Tell every pane when a filter changes <!-- id:sc-ss6307 -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [board and graph](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/board-and-graph) has the board and the Knowledge Graph app on, and the [session](../../../../space/session/.context/session-model.md#session) [filtered to Discovery](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/filtered-to-discovery) shows only Discovery work <!-- id:st-arr9hj -->
*When* the Person turns the Specification stage on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-etumn2 -->
*Then* the board and the Knowledge Graph app are each told once that the filter changed <!-- id:st-x9ojvv -->
*And* each shows Discovery and Specification work, the two stages now on <!-- id:st-58kuo4 -->
*But* nothing else passes between the panes <!-- id:st-bcaxtt -->


#### Scenario: Tell the following panes when the parent selects <!-- id:sc-kn2haq -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the board](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-leads-the-board) has the Knowledge Graph app as the parent and the board following it <!-- id:st-s637m3 -->
*When* the Person selects the story Toggle Formats in the Knowledge Graph app <!-- id:st-d4e81j -->
*Then* the board is told once that the selection changed <!-- id:st-n0y79p -->
*And* it marks the ticket graph-fixes, whose scope holds Toggle Formats <!-- id:st-avuoz1 -->


#### Scenario: Tell every pane when the graph is edited <!-- id:sc-rqi2bm -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/three-panes-on) has the board, the Story UI and the Knowledge Graph app on, and the Story UI and the Knowledge Graph app show the story Toggle Formats <!-- id:st-afln14 -->
*When* the story Toggle Formats is renamed Choose Formats To Show in the story map <!-- id:st-8lfkin -->
*Then* the board, the Story UI and the Knowledge Graph app are each told once that the graph changed <!-- id:st-j76vyg -->
*And* the Story UI and the Knowledge Graph app show Choose Formats To Show <!-- id:st-5if4t3 -->
