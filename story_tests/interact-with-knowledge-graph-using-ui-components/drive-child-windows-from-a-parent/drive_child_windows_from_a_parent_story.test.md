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

---


## Story: Select Parent UI To Drive Synchronization <!-- id:st-01apm0 -->

### Examples

#### [pane layout](../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | board leads | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | board | Story UI, Knowledge Graph app | <!-- id:ex-tm7trr -->
| pane layout | graph leads the explorer | Knowledge Graph app 0.5, Story Explorer 0.5 | board, Story UI, File Explorer, Content Viewer | none | Knowledge Graph app | Story Explorer | <!-- id:ex-oepwxk -->
| pane layout | explorer not following | Knowledge Graph app 0.5, Story Explorer 0.5 | board, Story UI, File Explorer, Content Viewer | none | Knowledge Graph app | none | <!-- id:ex-qw9bl7 -->
| pane layout | graph leads alone | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | Knowledge Graph app | none | <!-- id:ex-obhtt0 -->
| pane layout | no parent | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none | <!-- id:ex-83gtwd -->
| pane layout | graph leads every pane | Knowledge Graph app 0.4, Story UI 0.3, File Explorer 0.15, Content Viewer 0.15 | board, Story Explorer | none | Knowledge Graph app | Story UI, File Explorer, Content Viewer | <!-- id:ex-2q4ve3 -->

#### [session](../../../space/session/.context/session-model.md#session)

| session | example | selection |
| --- | --- | --- |
| session | Toggle Stages selected | st-d34dn6, the story Toggle Stages | <!-- id:ex-sj9ljy -->
| session | Toggle Formats selected | st-5f55wl, the story Toggle Formats | <!-- id:ex-7c6rsd -->

### Behaviors


#### Scenario: Make a pane the parent <!-- id:sc-d3eom7 -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [board leads](#ex-tm7trr) has the board as the parent pane <!-- id:st-oonavm -->
*When* the Person makes the Knowledge Graph app the parent <!-- id:st-dez8nq -->
*Then* the Knowledge Graph app is the parent, marked on its title <!-- id:st-60a2jz -->
*And* the board is a child <!-- id:st-h9pxz7 -->
*But* no other pane is marked <!-- id:st-z1t9xn -->


#### Scenario: Follow the parent's selection <!-- id:sc-07e623 -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the explorer](#ex-oepwxk) has the Knowledge Graph app as the parent and the Story Explorer following it <!-- id:st-oteugy -->
*When* the Person selects the story Toggle Stages in the Knowledge Graph app <!-- id:st-n07xnt -->
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Stages <!-- id:st-xe8ccf -->
*And* the Story Explorer moves to Toggle Stages <!-- id:st-mnti1r -->


#### Scenario: Children show what the parent selected <!-- id:sc-37o11y -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads every pane](#ex-2q4ve3) has the Knowledge Graph app as the parent and the Story UI, the File Explorer and the Content Viewer following it <!-- id:st-l9hgaq -->
*And* the [session](../../../space/session/.context/session-model.md#session) [Toggle Stages selected](#ex-sj9ljy) has the story Toggle Stages selected, so the Story UI shows the epic Filter All UIs By Stage And Fidelity and the Content Viewer shows line 1759 of `.context/story-map.md` <!-- id:st-l7kzvo -->
*When* the Person selects the story Toggle Formats in the Knowledge Graph app <!-- id:st-m85ctr -->
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds [Toggle Formats selected](#ex-7c6rsd) <!-- id:st-kp8z63 -->
*And* the Knowledge Graph app shows Toggle Formats with its edges: in the epic Filter All UIs By Format, replacing Choose Format <!-- id:st-xrat50 -->
*And* the Story UI opens the epic Filter All UIs By Format at Toggle Formats, beside Keep Chosen Formats Across Actions and Show Only Chosen Formats In Every Open UI <!-- id:st-xia3lz -->
*And* the File Explorer marks `.context/story-map.md`, the file that holds Toggle Formats, at line 1785 <!-- id:st-xfafae -->
*And* the Content Viewer shows that file at the heading Toggle Formats <!-- id:st-ovv18v -->
*But* no pane still shows Toggle Stages <!-- id:st-vkbw5d -->


## Story: Enable Or Disable Synchronization Across UIs <!-- id:st-lvsxbi -->


#### Scenario: Stop a pane following the parent <!-- id:sc-vmyg5t -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the explorer](#ex-oepwxk) has the Knowledge Graph app as the parent and the Story Explorer following it, showing Toggle Stages <!-- id:st-fhnqwp -->
*When* the Person turns the Story Explorer's sync switch off <!-- id:st-4p5brv -->
*And* selects the story Toggle Formats in the Knowledge Graph app <!-- id:st-z4nnbk -->
*Then* the Story Explorer still shows Toggle Stages <!-- id:st-5sbit7 -->


#### Scenario: Start a pane following the parent <!-- id:sc-3kzrfq -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [explorer not following](#ex-qw9bl7) has the Knowledge Graph app as the parent with Toggle Formats selected, and the Story Explorer not following it <!-- id:st-kvsr0u -->
*When* the Person turns the Story Explorer's sync switch on <!-- id:st-sk76j6 -->
*Then* the Story Explorer moves to Toggle Formats <!-- id:st-drnxgq -->


## Story: Sync All Panes With Parent <!-- id:st-e6oil2 -->


#### Scenario: Make every pane follow the parent at once <!-- id:sc-dbww2x -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads alone](#ex-obhtt0) has the Knowledge Graph app as the parent, and the board and the Story UI not following it <!-- id:st-kjvyok -->
*When* the Person syncs every pane with the parent from the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-k9qv49 -->
*Then* the board and the Story UI follow the Knowledge Graph app <!-- id:st-0kudey -->
*And* the Knowledge Graph app stays the parent <!-- id:st-ro5tf5 -->


#### Scenario: Offer no Sync all while no pane is the parent <!-- id:sc-fc3hk0 -->

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [no parent](#ex-83gtwd) has no pane as the parent <!-- id:st-y1ldhu -->
*When* the Person looks at the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) <!-- id:st-hwmcs0 -->
*Then* each pane offers its ◆ Parent button <!-- id:st-uefg3e -->
*But* Sync all is not offered <!-- id:st-junahb -->

