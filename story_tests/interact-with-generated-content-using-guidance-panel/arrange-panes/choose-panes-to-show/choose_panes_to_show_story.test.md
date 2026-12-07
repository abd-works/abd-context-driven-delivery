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

| session | example | repo | stage | practices enabled | practices disabled | version |
| --- | --- | --- | --- | --- | --- | --- |
| session | at version 41 | abd-cdd | Specification | Stories, Clean Engineering | UX, DDD, BDD | 41 | <!-- id:ex-nk4eyp -->
| session | at version 42 | abd-cdd | Specification | Stories, Clean Engineering | UX, DDD, BDD | 42 | <!-- id:ex-7rnpa5 -->

#### [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | three panes on | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-ox8aq1 -->
| pane layout | every pane off | none | board, Story UI, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-fdnx2p -->
| pane layout | board and graph | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-4n8l3y -->
| pane layout | Story UI on by hand | Story UI 1.0, turned on with its switch | board, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-dk4vc3 -->

### Behaviors


#### Scenario: Turn a pane on from the panel <!-- id:sc-ajzemt -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#ex-ox8aq1) has the File Explorer off <!-- id:st-65dken -->
*When* the Person turns the File Explorer's switch on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-ihjyoz -->
*Then* the File Explorer shows at the end of the row, the other [panes](../../../../harness/panes/.context/panes-model.md#pane) giving it an equal share <!-- id:st-b5mwoi -->
*And* it is on when the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens next time <!-- id:st-e1653w -->


#### Scenario: Turn a pane off from its title <!-- id:sc-61hs7o -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#ex-ox8aq1) has the Story UI on, between the board and the Knowledge Graph app <!-- id:st-8o1r3z -->
*When* the Person turns the Story UI off from its own title <!-- id:st-rvxdc3 -->
*Then* the Story UI leaves the row and its switch in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is off <!-- id:st-m5l281 -->
*And* the board and the Knowledge Graph app share the row <!-- id:st-hxfqi4 -->


## Story: Show Panes Of Selected Practices <!-- id:st-28bel5 -->


#### Scenario Outline: Turn on the panes that show a practice <!-- id:sc-vun5ms -->

*Given* the session saved ${practice} disabled, and the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#ex-fdnx2p) has every pane off <!-- id:st-77sbb8 -->
*When* the Person enables ${practice} in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-go1i1m -->
*Then* ${panes on} turn on <!-- id:st-lpsq44 -->
*And* their switches show ${practice}'s colour <!-- id:st-sfanz6 -->

##### Examples

| [practice](../../../../space/session/practices/.context/practices-model.md#practicesessionoutput) | panes on |
| --- | --- |
| Stories | the Story UI and the Story Explorer | <!-- id:ex-4bqy8k -->
| UX | the Story Explorer | <!-- id:ex-v2qti4 -->
| Clean Engineering | the Knowledge Graph app | <!-- id:ex-r14erz -->
| DDD | the Knowledge Graph app | <!-- id:ex-tjgeje -->

#### Scenario: Keep a pane another practice still shows <!-- id:sc-ximv5n -->

*Given* the session saved Clean Engineering and DDD both enabled, and the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [board and graph](#ex-4n8l3y) has the Knowledge Graph app on <!-- id:st-ziq4oy -->
*When* the Person disables DDD <!-- id:st-xoald7 -->
*Then* the Knowledge Graph app stays on, as Clean Engineering still shows in it <!-- id:st-sx72zx -->


#### Scenario: Keep a pane the person turned on by hand <!-- id:sc-dczqot -->

*Given* the session saved Stories disabled, and the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [Story UI on by hand](#ex-dk4vc3) has the Story UI the Person turned on with its switch <!-- id:st-srh9ta -->
*When* the Person enables Stories and then disables it again <!-- id:st-x5bltm -->
*Then* the Story UI stays on <!-- id:st-93trls -->


#### Scenario: Leave the panes that show every practice alone <!-- id:sc-nfgyvs -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#ex-ox8aq1) has the board on and the File Explorer off <!-- id:st-b5kgm2 -->
*When* the Person disables Stories <!-- id:st-sgwfgr -->
*Then* the board stays on and the File Explorer stays off <!-- id:st-ckjoog -->


## Story: Notify Panes Of Change <!-- id:st-93pub5 -->


#### Scenario: Tell every pane when the guidance changes <!-- id:sc-ss6307 -->

*Given* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [board and graph](#ex-4n8l3y) has the board and the Knowledge Graph app on, and the guidance page drew the [session](../../../../space/session/.context/session-model.md#session) [at version 41](#ex-nk4eyp) <!-- id:st-arr9hj -->
*When* the Person chooses the Specification stage in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-etumn2 -->
*Then* the [session](../../../../space/session/.context/session-model.md#session)'s version moves to 42 <!-- id:st-58kuo4 -->
*And* the board and the Knowledge Graph app are each told once that it changed, and read again what they show <!-- id:st-x9ojvv -->
*And* nothing else passes between the panes <!-- id:st-bcaxtt -->


#### Scenario: Never draw an answer older than the one drawn <!-- id:sc-45nn6k -->

*Given* the guidance page drew the [session](../../../../space/session/.context/session-model.md#session) [at version 42](#ex-7rnpa5) <!-- id:st-vms8y1 -->
*When* an answer for version 41 arrives late <!-- id:st-fzuoz3 -->
*Then* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) keeps what version 42 showed <!-- id:st-bkyvyg -->

