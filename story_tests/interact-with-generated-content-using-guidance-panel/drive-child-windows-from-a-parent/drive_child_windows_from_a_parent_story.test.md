---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Drive Child Windows From A Parent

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


## Story: Select Parent UI To Drive Synchronization

### Examples

#### [pane layout](../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | board leads | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | board | Story UI, Knowledge Graph app |
| pane layout | graph leads the explorer | Knowledge Graph app 0.5, Story Explorer 0.5 | board, Story UI, File Explorer, Content Viewer | none | Knowledge Graph app | Story Explorer |
| pane layout | explorer not following | Knowledge Graph app 0.5, Story Explorer 0.5 | board, Story UI, File Explorer, Content Viewer | none | Knowledge Graph app | none |
| pane layout | graph leads alone | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | Knowledge Graph app | none |
| pane layout | no parent | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none |

### Behaviors


#### Scenario: Make a pane the parent

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [board leads](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/board-leads) has the board as the parent pane
*When* the Person makes the Knowledge Graph app the parent
*Then* the Knowledge Graph app is the parent, marked on its title
*And* the board is a child
*But* no other pane is marked


#### Scenario Outline: A following pane shows what the parent selected

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) has ${parent} as the parent and ${child} following it, both showing the story Toggle Formats
*When* the Person selects ${selected} in ${parent}
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds ${selected}
*And* ${child} shows ${shown}

##### Examples

| parent | child | selected | shown |
| --- | --- | --- | --- |
| the Knowledge Graph app | the Content Viewer | the class GuidancePanel | `space/guidance_panel/.context/guidance-panel-model.md` at the heading GuidancePanel |
| the File Explorer | the Content Viewer | the file `.context/story-map.md` | `.context/story-map.md` from its title, Story Map — Context-Driven Delivery Framework |
| the Story Explorer | the mockup | the scenario Turn a pane on from the panel | the guidance page as that scenario starts: the board, the Story UI and the Knowledge Graph app on, the File Explorer off |
| the Story UI | the mockup | the story Toggle Formats | the guidance panel with its format filter, the screen that shows Toggle Formats |
| the Story Explorer | the Content Viewer | the step "the session's selection holds the story Toggle Formats" | `space/session/.context/session-model.md` at the heading Session, the class the step names |
| the Knowledge Graph app | the Story UI | the story Toggle Formats | the epic Filter All UIs By Format at Toggle Formats, beside Keep Chosen Formats Across Actions |
| the Knowledge Graph app | the File Explorer | the story Toggle Formats | `.context/story-map.md` marked at line 1785, the file that holds Toggle Formats |
| the Knowledge Graph app | the Story Explorer | the story Toggle Stages | Toggle Stages under the epic Filter All UIs By Stage And Fidelity |


## Story: Enable Or Disable Synchronization Across UIs


#### Scenario: Stop a pane following the parent

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the explorer](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-leads-the-explorer) has the Knowledge Graph app as the parent and the Story Explorer following it, showing Toggle Stages
*When* the Person turns the Story Explorer's sync switch off
*And* selects the story Toggle Formats in the Knowledge Graph app
*Then* the Story Explorer still shows Toggle Stages


#### Scenario: Start a pane following the parent

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [explorer not following](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/explorer-not-following) has the Knowledge Graph app as the parent with Toggle Formats selected, and the Story Explorer not following it
*When* the Person turns the Story Explorer's sync switch on
*Then* the Story Explorer moves to Toggle Formats


## Story: Sync All Panes With Parent


#### Scenario: Make every pane follow the parent at once

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads alone](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-leads-alone) has the Knowledge Graph app as the parent, and the board and the Story UI not following it
*When* the Person syncs every pane with the parent from the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the board and the Story UI follow the Knowledge Graph app
*And* the Knowledge Graph app stays the parent


#### Scenario: Offer no Sync all while no pane is the parent

*Given* the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [no parent](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/no-parent) has no pane as the parent
*When* the Person looks at the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* each pane offers its ◆ Parent button
*But* Sync all is not offered

