---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Drive Child Windows From A Parent <!-- id:ep-pb3td3 -->

Map: [story-map.md](../../../.context/story-map.md#e-drive-child-windows-from-a-parent). Model: [panes-model.md](../../../harness/panes/.context/panes-model.md), [guidance-panel-model.md](../../../space/guidance_panel/.context/guidance-panel-model.md).

The person names one pane as the parent; the panes that follow it show what is selected there. The controls are on each pane's title, ◆ Parent and the sync switch, and in the panel, Sync all.

### Domain terms

- [guidance page](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage): the one page the CDD UIs open in, the guidance panel's pane across the top and every other UI a pane below it.
- [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel): the pane across the top that holds the session, the guidance selection, the panes' switches, the chat, the apps and the version.
- [pane](../../../harness/panes/.context/panes-model.md#pane): one UI under the panel, housed in its own app: the board, the Story UI, the File Explorer, the Content Viewer, the Knowledge Graph app or the Story Explorer.
- [pane layout](../../../harness/panes/.context/panes-model.md#panelayout): the project's panes, which are on, their order and shares of the row, which are stacked, which is the parent and which follow it.
- [session](../../../space/session/.context/session-model.md#session): the work the page shows; its version moves at every change to what the panes show, the one notice every pane follows.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-07 | "the panel is its own pane across the top of the UI, not part of KG"; "the other UIs are not separate browser windows, they are panes, housed in different apps; we don't need windows or tabs; messaging across should be a simple notify on change"; "all panes show up below top panel one after the other left to right" |
| The person, 2026-12-07 | "the panel needs the ability to toggle any other window on or off; think how to align with selected practices where it makes sense"; "panel needs active pane, parent type button to control sync, as well as sync all panes"; "panes can be sized, changed in order and be on top of each other by dragging or a button, whatever is easier" |

In every scenario, the project is *abd-cdd*, its open [session](../../../space/session/.context/session-model.md#session) is *graph-fixes*, and its [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) holds, left to right:

| pane | is on | share of the row | shows practices |
| --- | --- | --- | --- |
| board | yes | 0.4 | every practice |
| Story UI | yes | 0.3 | Stories |
| Knowledge Graph app | yes | 0.3 | Clean Engineering, DDD |
| File Explorer | no | - | every practice |
| Content Viewer | no | - | every practice |
| Story Explorer | no | - | Stories, UX |

---


## Story: Select Parent UI To Drive Synchronization <!-- id:st-01apm0 -->


#### Scenario: Make a pane the parent <!-- id:sc-d3eom7 -->

*Given* the board is the parent [pane](../../../harness/panes/.context/panes-model.md#pane) <!-- id:st-oonavm -->
*When* the Person makes the Knowledge Graph app the parent <!-- id:st-dez8nq -->
*Then* the Knowledge Graph app is the parent, marked on its title <!-- id:st-60a2jz -->
*And* the board is a child, and no other pane is marked <!-- id:st-h9pxz7 -->


#### Scenario: Follow the parent's selection <!-- id:sc-07e623 -->

*Given* the Knowledge Graph app is the parent and the Story Explorer follows it <!-- id:st-oteugy -->
*When* the Person selects the story Toggle Stages in the Knowledge Graph app <!-- id:st-n07xnt -->
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Stages <!-- id:st-xe8ccf -->
*And* the Story Explorer moves to Toggle Stages <!-- id:st-mnti1r -->


## Story: Enable Or Disable Synchronization Across UIs <!-- id:st-lvsxbi -->


#### Scenario: Stop a pane following the parent <!-- id:sc-vmyg5t -->

*Given* the Knowledge Graph app is the parent and the Story Explorer follows it, showing Toggle Stages <!-- id:st-fhnqwp -->
*When* the Person turns the Story Explorer's sync switch off <!-- id:st-4p5brv -->
*And* selects the story Toggle Formats in the Knowledge Graph app <!-- id:st-z4nnbk -->
*Then* the Story Explorer still shows Toggle Stages <!-- id:st-5sbit7 -->


#### Scenario: Start a pane following the parent <!-- id:sc-3kzrfq -->

*Given* the Knowledge Graph app is the parent with Toggle Formats selected, and the Story Explorer does not follow it <!-- id:st-kvsr0u -->
*When* the Person turns the Story Explorer's sync switch on <!-- id:st-sk76j6 -->
*Then* the Story Explorer moves to Toggle Formats <!-- id:st-drnxgq -->


## Story: Sync All Panes With Parent <!-- id:st-e6oil2 -->


#### Scenario: Make every pane follow the parent at once <!-- id:sc-dbww2x -->

*Given* the Knowledge Graph app is the parent, and the board and the Story UI do not follow it <!-- id:st-kjvyok -->
*When* the Person syncs every pane with the parent from the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-k9qv49 -->
*Then* the board and the Story UI follow the Knowledge Graph app <!-- id:st-0kudey -->
*And* the Knowledge Graph app stays the parent <!-- id:st-ro5tf5 -->


#### Scenario: Offer no Sync all while no pane is the parent <!-- id:sc-fc3hk0 -->

*Given* no [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent <!-- id:st-y1ldhu -->
*When* the Person looks at the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-hwmcs0 -->
*Then* Sync all is not offered, and each pane's ◆ Parent is <!-- id:st-uefg3e -->

