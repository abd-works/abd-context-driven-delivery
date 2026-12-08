---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Drive Child Windows From A Parent

Map: [story-map.md](../../../.context/story-map.md#e-drive-child-windows-from-a-parent). Model: [panes-model.md](../../../harness/panes/.context/panes-model.md), [guidance-panel-model.md](../../../space/guidance_panel/.context/guidance-panel-model.md).

The person names one pane as the parent; the panes that follow it show what is selected there. The guidance panel holds the controls: each pane's sync toggle and its parent toggle, and Sync all.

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

#### [session](../../../space/session/.context/session-model.md#session)

| session | example | repo | stage | practices enabled | practices disabled |
| --- | --- | --- | --- | --- | --- |
| session | graph-fixes | abd-cdd | Specification | Stories, Clean Engineering | UX, DDD, BDD |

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

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on
*And* the Knowledge Graph app is on
*And* the board is the parent
*And* the Story UI is synchronized with it
*And* the Knowledge Graph app is synchronized with it
*When* the Person toggles parent on for the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane), with a double click on the Knowledge Graph app's button in the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) marks the Knowledge Graph app as the parent
*And* it marks the board and the Story UI as following the Knowledge Graph app
*But* it no longer marks the board as the parent


#### Scenario Outline: A following pane shows what the parent selected

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* ${parent} is on, showing the story Toggle Formats
*And* ${child} is on, showing the story Toggle Formats
*And* ${parent} is the parent
*And* ${child} is synchronized with it
*When* the Person selects ${selected} in ${parent}, the parent [pane](../../../harness/panes/.context/panes-model.md#pane)
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds ${selected}
*And* ${child}, following ${parent}, shows ${shown}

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


#### Scenario: A synced pane moves the parent and every other synced pane

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Formats
*And* the Story Explorer is on, showing the story Toggle Formats
*And* the Story UI is on, showing the story Toggle Formats
*And* the Knowledge Graph app is the parent
*And* the Story Explorer is synchronized with it
*And* the Story UI is synchronized with it
*When* the Person selects the story Toggle Stages in the Story Explorer, a [pane](../../../harness/panes/.context/panes-model.md#pane) synchronized with the parent
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Stages
*And* the Knowledge Graph app, the parent, shows Toggle Stages
*And* the Story UI, synchronized with the parent, shows Toggle Stages
*And* the sync row still marks the Knowledge Graph app as the parent


## Story: Enable Or Disable Synchronization Across UIs


#### Scenario: Stop a pane following the parent

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Stages
*And* the Story Explorer is on, showing the story Toggle Stages
*And* the Knowledge Graph app is the parent
*And* the Story Explorer is synchronized with it
*When* the Person stops syncing the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) with the parent, with the Story Explorer's sync button in the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) marks the Story Explorer as keeping what it shows, no longer following the Knowledge Graph app
*When* the Person selects the story Toggle Formats in the Knowledge Graph app, the parent [pane](../../../harness/panes/.context/panes-model.md#pane)
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Formats, and the Knowledge Graph app shows it
*But* the Story Explorer still shows Toggle Stages, since it no longer follows the parent


#### Scenario: Start a pane following the parent

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Formats
*And* the Story Explorer is on, showing the story Toggle Stages
*And* the Knowledge Graph app is the parent
*And* the Story Explorer is not synchronized
*When* the Person syncs the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) with the parent, with the Story Explorer's sync button in the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) marks the Story Explorer as following the Knowledge Graph app
*And* the Story Explorer shows Toggle Formats, the story the parent has selected


## Story: Sync All Panes With Parent


#### Scenario: Make every pane follow the parent at once

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on
*And* the Knowledge Graph app is on, showing the story Toggle Formats
*And* the Knowledge Graph app is the parent
*And* the board is not synchronized
*And* the Story UI is not synchronized
*When* the Person makes every [pane](../../../harness/panes/.context/panes-model.md#pane) follow the parent with Sync all in the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) marks the board and the Story UI as following the Knowledge Graph app
*And* the Story UI shows Toggle Formats, the story the parent has selected
*And* the sync row still marks the Knowledge Graph app as the parent


#### Scenario: Offer no Sync all while no pane is the parent

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on
*And* the Knowledge Graph app is on
*And* no pane is the parent
*When* the Person opens the [guidance page](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) offers to make the board, the Story UI or the Knowledge Graph app the parent
*But* the sync row holds no Sync all

