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
- [pane](../../../../harness/panes/.context/panes-model.md#pane): one UI under the panel, drawn from its own folder of the one master app: the board, the Story UI, the File Explorer, the Content Viewer, the Knowledge Graph app or the Story Explorer.
- [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout): the project's panes, which are on, their order and shares of the row, which are stacked, which is the parent and which follow it.
- [session](../../../../space/session/.context/session-model.md#session): the work the page shows; its version moves at every change to what the panes show, the one notice every pane follows.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-07 | "the panel is its own pane across the top of the UI, not part of KG"; "the other UIs are not separate browser windows, they are panes, housed in different apps; we don't need windows or tabs; messaging across should be a simple notify on change"; "all panes show up below top panel one after the other left to right" |
| The person, 2026-12-07 | "the panel needs the ability to toggle any other window on or off; think how to align with selected practices where it makes sense"; "panel needs active pane, parent type button to control sync, as well as sync all panes"; "panes can be sized, changed in order and be on top of each other by dragging or a button, whatever is easier" |
| The person, 2026-12-14 | One application: the same master app for every UI, with the UIs as different panels in it and a folder for each UI; this replaces "housed in different apps" |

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

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/toggle-pane-on-or-off.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on
*And* the Knowledge Graph app is on
*And* the File Explorer is off
*When* the Person turns the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the File Explorer shows at the end of the row, after the Knowledge Graph app, the four panes each taking an equal share of the row
*And* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) keeps the File Explorer on, so it is on when the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens next time


#### Scenario: Turn a pane off from its title

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/toggle-pane-on-or-off.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, first
*And* the Story UI is on, second
*And* the Knowledge Graph app is on, third
*When* the Person turns the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) off from its own title
*Then* the Story UI leaves the row, and its switch in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows it off
*And* the board takes 4/7 of the row and the Knowledge Graph app 3/7, keeping their proportion

#### Scenario: Show a pane's app starting, then running

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/toggle-pane-on-or-off.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd, with that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) open
*And* the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is off, and its app is not running
*When* the Person turns the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Knowledge Graph app's entry in the pane bar shows a yellow dot, saying its app is starting
*When* the Knowledge Graph app finishes starting
*Then* the Knowledge Graph app's entry shows a green dot, saying its app is running, and its pane shows the graph

#### Scenario: Show a pane's app that fails to start

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/toggle-pane-on-or-off.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd, with that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) open
*And* the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is off, and its app is not running
*And* the Knowledge Graph app's start script names a port another app holds
*When* the Person turns the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Knowledge Graph app's entry in the pane bar shows a yellow dot, saying its app is starting
*When* the Knowledge Graph app fails to start
*Then* the Knowledge Graph app's entry shows a red dot, saying its app did not start
*And* the status row shows the failure icon in red, holding the failure "The Knowledge Graph app did not start"

#### Scenario: Keep a pane whose UI the page does not have yet off

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/toggle-pane-on-or-off.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd, with that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) open  
  *And* the CDD Kanban's UI is not in the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)'s app yet  
*When* the Person tries to turn the CDD Kanban [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)  
*Then* the CDD Kanban's switch is dimmed, saying its UI is not in this application yet  
  *But* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) is not asked to turn the CDD Kanban on, and the CDD Kanban does not show

#### Scenario: Keep the panes another page of the repo turned off

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd in its main checkout, with every [pane](../../../../harness/panes/.context/panes-model.md#pane) whose UI the page has on  
  *And* a second [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) is open on the worktree of that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes), showing the same [panes](../../../../harness/panes/.context/panes-model.md#pane) on  
  *And* the File Explorer was turned off in the main checkout's page after the second page read the panes  
*When* the Person turns the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) off in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) of the graph-fixes page  
*Then* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) holds both the File Explorer and the Knowledge Graph app off  
  *And* the guidance page of the main checkout and that of graph-fixes each open with only the Content Viewer and the Node Editor on

#### Scenario: Leave a pane as it was when CDD does not turn it on

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/toggle-pane-on-or-off.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd, with that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) open  
  *And* the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is off  
  *But* CDD does not answer when a pane is turned on  
*When* the Person turns the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)  
*Then* the File Explorer's switch stays off, and the File Explorer does not show  
  *And* the error icon of the guidance panel holds the failure "Turning the file-explorer pane on failed"


## Story: Turn On Practice With Its Pane


#### Scenario: Turn on Stories with the Story UI

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) is open, with Stories disabled
*And* every pane is off
*When* the Person turns the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Story UI shows, alone in the row
*And* the [session](../../../../space/session/.context/session-model.md#session) enables Stories and turns it on, as the Stories button in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows


#### Scenario: Turn on Stories with the Story Explorer

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) is open, with Stories disabled
*And* every pane is off
*When* the Person turns the Story Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the Story Explorer shows, alone in the row
*And* the [session](../../../../space/session/.context/session-model.md#session) enables Stories and turns it on, as the Stories button in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows


#### Scenario: Turn on no practice with a pane that shows every practice

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [Stories disabled](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/stories-disabled) is open, with Stories disabled
*And* every pane is off
*When* the Person turns the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the File Explorer shows, alone in the row
*But* the [session](../../../../space/session/.context/session-model.md#session) keeps Stories disabled, as the Stories button in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows, because the File Explorer shows every practice


## Story: Notify Panes Of Change

Three changes reach the panes: a filter, a selection, and an edit to the graph.


#### Scenario: Tell every pane when a filter changes

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [filtered to Discovery](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/filtered-to-discovery) is open, showing only Discovery work, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Knowledge Graph app is on
*When* the Person turns the Specification stage on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel), changing the [session](../../../../space/session/.context/session-model.md#session)'s filter
*Then* the [session](../../../../space/session/.context/session-model.md#session) tells the board and the Knowledge Graph app once each that its filter changed
*And* the board and the Knowledge Graph app each show Discovery and Specification work, the two stages now on
*But* the board and the Knowledge Graph app send each other nothing


#### Scenario: Tell the following panes when the parent selects

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Knowledge Graph app is on
*And* the Knowledge Graph app is the parent
*And* the board is synchronized with it
*When* the Person selects the story Toggle Formats in the Knowledge Graph app, the parent [pane](../../../../harness/panes/.context/panes-model.md#pane)
*Then* the [session](../../../../space/session/.context/session-model.md#session)'s selection holds Toggle Formats, and the session tells the board once that its selection changed
*And* the board marks the ticket graph-fixes, whose scope holds Toggle Formats


#### Scenario: Tell every pane when the graph is edited

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on, showing the story Toggle Formats
*And* the Knowledge Graph app is on, showing the story Toggle Formats
*When* the Person renames the story Toggle Formats to Choose Formats To Show in the story map
*Then* the [session](../../../../space/session/.context/session-model.md#session) tells the board, the Story UI and the Knowledge Graph app once each that the graph changed
*And* the Story UI and the Knowledge Graph app show the story as Choose Formats To Show
