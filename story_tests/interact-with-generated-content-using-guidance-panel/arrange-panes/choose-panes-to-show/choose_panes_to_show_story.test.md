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

In every scenario, the project is *abd-cdd*, its open [session](../../../../space/session/.context/session-model.md#session) is *graph-fixes*, and its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) holds, left to right:

| pane | is on | share of the row | shows practices |
| --- | --- | --- | --- |
| board | yes | 0.4 | every practice |
| Story UI | yes | 0.3 | Stories |
| Knowledge Graph app | yes | 0.3 | Clean Engineering, DDD |
| File Explorer | no | - | every practice |
| Content Viewer | no | - | every practice |
| Story Explorer | no | - | Stories, UX |

---


## Story: Toggle Pane On Or Off <!-- id:st-xhr8fh -->


#### Scenario: Turn a pane on from the panel <!-- id:sc-ajzemt -->

*Given* the File Explorer is off <!-- id:st-65dken -->
*When* the Person turns the File Explorer's switch on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-ihjyoz -->
*Then* the File Explorer shows at the end of the row, the other [panes](../../../../harness/panes/.context/panes-model.md#pane) giving it an equal share <!-- id:st-b5mwoi -->
*And* it is on when the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens next time <!-- id:st-e1653w -->


#### Scenario: Turn a pane off from its title <!-- id:sc-61hs7o -->

*Given* the Story UI is on <!-- id:st-8o1r3z -->
*When* the Person turns the Story UI off from its own title <!-- id:st-rvxdc3 -->
*Then* the Story UI leaves the row and its switch in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is off <!-- id:st-m5l281 -->
*And* the board and the Knowledge Graph app share the row <!-- id:st-hxfqi4 -->


## Story: Show Panes Of Selected Practices <!-- id:st-28bel5 -->


#### Scenario Outline: Turn on the panes that show a practice <!-- id:sc-vun5ms -->

*Given* the session saved ${practice} disabled, and every pane is off <!-- id:st-77sbb8 -->
*When* the Person enables ${practice} in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-go1i1m -->
*Then* ${panes on} turn on <!-- id:st-lpsq44 -->
*And* their switches show ${practice}'s colour <!-- id:st-sfanz6 -->

##### Examples

| practice | panes on |
| --- | --- |
| Stories | the Story UI and the Story Explorer | <!-- id:ex-4bqy8k -->
| UX | the Story Explorer | <!-- id:ex-v2qti4 -->
| Clean Engineering | the Knowledge Graph app | <!-- id:ex-r14erz -->
| DDD | the Knowledge Graph app | <!-- id:ex-tjgeje -->

#### Scenario: Keep a pane another practice still shows <!-- id:sc-ximv5n -->

*Given* the session saved Clean Engineering and DDD both enabled, and the Knowledge Graph app is on <!-- id:st-ziq4oy -->
*When* the Person disables DDD <!-- id:st-xoald7 -->
*Then* the Knowledge Graph app stays on, as Clean Engineering still shows in it <!-- id:st-sx72zx -->


#### Scenario: Keep a pane the person turned on by hand <!-- id:sc-dczqot -->

*Given* the session saved Stories disabled, and the Person turned the Story UI on with its switch <!-- id:st-srh9ta -->
*When* the Person enables Stories and then disables it again <!-- id:st-x5bltm -->
*Then* the Story UI stays on <!-- id:st-93trls -->


#### Scenario: Leave the panes that show every practice alone <!-- id:sc-nfgyvs -->

*Given* the board is on and the File Explorer is off <!-- id:st-b5kgm2 -->
*When* the Person disables Stories <!-- id:st-sgwfgr -->
*Then* the board stays on and the File Explorer stays off <!-- id:st-ckjoog -->


## Story: Notify Panes Of Change <!-- id:st-93pub5 -->


#### Scenario: Tell every pane when the guidance changes <!-- id:sc-ss6307 -->

*Given* the board and the Knowledge Graph app are on, and the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) drew the [session](../../../../space/session/.context/session-model.md#session)'s version 41 <!-- id:st-arr9hj -->
*When* the Person chooses the Specification stage in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-etumn2 -->
*Then* the [session](../../../../space/session/.context/session-model.md#session)'s version moves to 42 <!-- id:st-58kuo4 -->
*And* the board and the Knowledge Graph app are each told once that it changed, and read again what they show <!-- id:st-x9ojvv -->
*And* nothing else passes between the panes <!-- id:st-bcaxtt -->


#### Scenario: Never draw an answer older than the one drawn <!-- id:sc-45nn6k -->

*Given* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) drew the [session](../../../../space/session/.context/session-model.md#session)'s version 42 <!-- id:st-vms8y1 -->
*When* an answer for version 41 arrives late <!-- id:st-fzuoz3 -->
*Then* the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) keeps what version 42 showed <!-- id:st-bkyvyg -->

