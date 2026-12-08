---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Choose Panes To Show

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


## Story: Toggle Pane On Or Off

### Examples

#### [session](../../../../space/session/.context/session-model.md#session)

| session | example | repo | stage | practices enabled | practices disabled |
| --- | --- | --- | --- | --- | --- |
| session | graph-fixes | abd-cdd | Specification | Stories, Clean Engineering | UX, DDD, BDD |
| session | filtered to Discovery | abd-cdd | Discovery | Stories, Clean Engineering | UX, DDD, BDD |
| session | Stories disabled | abd-cdd | Specification | Clean Engineering | Stories, UX, DDD, BDD |

#### [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | three panes on | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | every pane off | none | board, Story UI, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | board and graph | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | Story UI on by hand | Story UI 1.0, turned on with its switch | board, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | graph leads the board | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | Knowledge Graph app | board |

### Behaviors


#### Scenario: Turn a pane on from the panel

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* that session has the board, the Story UI and the Knowledge Graph app on, and the File Explorer off, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/three-panes-on) keeps them
*When* the Person turns the File Explorer on from the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the File Explorer shows at the end of the row, after the Knowledge Graph app, with an equal share of the row beside the other [panes](../../../../harness/panes/.context/panes-model.md#pane)
*And* the File Explorer is on when the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens next time


#### Scenario: Turn a pane off from its title

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* that session has the board, the Story UI and the Knowledge Graph app on, in that order, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/three-panes-on) keeps them
*When* the Person turns the Story UI off from its own title
*Then* the Story UI leaves the row, and its toggle in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is off
*And* the board and the Knowledge Graph app share the row, keeping their proportion


## Story: Turn On Practice With Its Pane


#### Scenario: Turn on Stories with the Story UI

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) is open, with Stories disabled
*And* that session has every pane off, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/every-pane-off) keeps them
*When* the Person turns the Story UI on from the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Story UI shows
*And* Stories is enabled and on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)


#### Scenario: Turn on Stories with the Story Explorer

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) is open, with Stories disabled
*And* that session has every pane off, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/every-pane-off) keeps them
*When* the Person turns the Story Explorer on from the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Story Explorer shows
*And* Stories is enabled and on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)


#### Scenario: Turn on no practice with a pane that shows every practice

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) is open, with Stories disabled
*And* that session has every pane off, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [every pane off](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/every-pane-off) keeps them
*When* the Person turns the File Explorer on from the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the File Explorer shows
*But* Stories stays disabled in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)


## Story: Notify Panes Of Change

Three changes reach the panes: a filter, a selection, and an edit to the graph.


#### Scenario: Tell every pane when a filter changes

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [filtered to Discovery](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/filtered-to-discovery) is open, showing only Discovery work, with Stories and Clean Engineering on
*And* that session has the board and the Knowledge Graph app on, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [board and graph](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/board-and-graph) keeps them
*When* the Person turns the Specification stage on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the board and the Knowledge Graph app are each told once that the filter changed
*And* each shows Discovery and Specification work, the two stages now on
*But* nothing else passes between the panes


#### Scenario: Tell the following panes when the parent selects

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* that session has the board and the Knowledge Graph app on, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the board](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-leads-the-board) keeps them
*And* the Knowledge Graph app is the parent, and the board follows it
*When* the Person selects the story Toggle Formats in the Knowledge Graph app
*Then* the board is told once that the selection changed
*And* it marks the ticket graph-fixes, whose scope holds Toggle Formats


#### Scenario: Tell every pane when the graph is edited

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* that session has the board, the Story UI and the Knowledge Graph app on, the Story UI and the Knowledge Graph app showing the story Toggle Formats, as its [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) [three panes on](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/three-panes-on) keeps them
*When* the Person renames the story Toggle Formats to Choose Formats To Show in the story map
*Then* the board, the Story UI and the Knowledge Graph app are each told once that the graph changed
*And* the Story UI and the Knowledge Graph app show Choose Formats To Show
