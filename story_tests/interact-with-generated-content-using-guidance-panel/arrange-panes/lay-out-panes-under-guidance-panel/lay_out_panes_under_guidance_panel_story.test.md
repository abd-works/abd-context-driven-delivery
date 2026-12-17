---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Lay Out Panes Under Guidance Panel

Map: [story-map.md](../../../../.context/story-map.md#e-lay-out-panes-under-guidance-panel). Model: [panes-model.md](../../../../harness/panes/.context/panes-model.md), [guidance-panel-model.md](../../../../space/guidance_panel/.context/guidance-panel-model.md).

Every UI is a pane of the guidance page: the panel is its own pane across the top, and the panes that are on show below it from left to right, each resized, reordered and stacked by dragging or with a button.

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


## Story: Show Guidance Panel Across The Top

### Examples

#### [session](../../../../space/session/.context/session-model.md#session)

| session | example | repo | stage | practices enabled | practices disabled | version |
| --- | --- | --- | --- | --- | --- | --- |
| session | graph-fixes | abd-cdd | Specification | Stories, Clean Engineering | UX, DDD, BDD | 41 |

#### [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout)

| pane layout | example | panes on, left to right, with their share of the row | panes off | stacked | parent | following the parent |
| --- | --- | --- | --- | --- | --- | --- |
| pane layout | three panes on | board 0.4, Story UI 0.3, Knowledge Graph app 0.3 | File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | every pane off | none | board, Story UI, Knowledge Graph app, File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | Story UI off | board 0.4, Knowledge Graph app 0.3 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | board and graph halves | board 0.5, Knowledge Graph app 0.5 | Story UI, File Explorer, Content Viewer, Story Explorer | none | none | none |
| pane layout | explorer and viewer side by side | board 0.6, File Explorer 0.2, Content Viewer 0.2 | Story UI, Knowledge Graph app, Story Explorer | none | none | none |
| pane layout | viewer stacked on explorer | board 0.6, File Explorer with Content Viewer 0.4 | Story UI, Knowledge Graph app, Story Explorer | Content Viewer below File Explorer | none | none |

### Behaviors


#### Scenario: Open the page with the panel above every pane

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, at the Specification stage, with Stories and Clean Engineering enabled and UX, DDD and BDD disabled
*And* the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Knowledge Graph app is on
*And* the File Explorer is on
*And* the Content Viewer is off
*And* the Node Editor is off
*And* the Story Explorer is off
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) spans the full width of the page, above every [pane](../../../../harness/panes/.context/panes-model.md#pane)
*And* the panel shows the selected repo abd-cdd, its open session graph-fixes and its stage Specification
*And* it shows Stories and Clean Engineering enabled and on, and UX, DDD and BDD disabled and dimmed, as the session saved them
*And* it shows the switches of the Story UI, the Knowledge Graph app and the File Explorer on, and of the Content Viewer, the Node Editor and the Story Explorer off
*And* the Story UI, the Knowledge Graph app and the File Explorer show below the panel
*But* none of them draws its own top bar, with the session picker and filters each app shows when it is opened on its own


#### Scenario: Keep the panel when every pane is off

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, at the Specification stage, with Stories and Clean Engineering enabled and UX, DDD and BDD disabled
*And* every pane is off
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) spans the top of the page with the selected repo abd-cdd, its open session graph-fixes, its stage Specification, Stories and Clean Engineering enabled, and UX, DDD and BDD disabled
*And* it shows the switches of all seven panes off
*And* the space below the panel says no pane is on


## Story: Show Panes Left To Right


#### Scenario: Lay out the panes that are on in their order

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-panes-left-to-right/show-panes-left-to-right.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, first
*And* the Knowledge Graph app is on, second
*And* the File Explorer is on, third
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the Story UI, the Knowledge Graph app and the File Explorer show below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) from left to right
*And* the Story UI takes 0.4 of the row, the Knowledge Graph app 0.3 and the File Explorer 0.3


#### Scenario: Share the row among the panes still on

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-panes-left-to-right/show-panes-left-to-right.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, at 0.4 of the row
*And* the Knowledge Graph app is on, at 0.3 of the row
*And* the File Explorer, the Content Viewer and the Node Editor are off
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the Story UI takes 4/7 of the row and the Knowledge Graph app 3/7, keeping their proportion of 0.4 to 0.3

#### Scenario: Show every pane the page has when nobody chose which are on

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd  
  *And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on  
  *But* nobody has turned a [pane](../../../../harness/panes/.context/panes-model.md#pane) on or off on that repo's [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)  
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)  
*Then* the Knowledge Graph app, the File Explorer, the Content Viewer and the Node Editor show below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) from left to right  
  *And* the CDD Kanban, the Story UI and the Story Explorer, whose UIs the page does not have yet, are off

#### Scenario: Keep each pane in its own place in the row whenever it was turned on

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd  
  *And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on  
  *And* the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is on  
  *And* the Content Viewer is on  
  *And* the File Explorer is off  
  *And* the Node Editor is off  
*When* the Person turns the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)  
*Then* the row shows, from left to right, the Knowledge Graph app, the File Explorer and the Content Viewer

#### Scenario: Show no pane while the panes cannot be read

Test: `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-panes-left-to-right/show-panes-left-to-right.story.ui.test.tsx`.

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd, with that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) open  
  *But* CDD does not answer the read of the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout)  
*When* the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)  
*Then* no [pane](../../../../harness/panes/.context/panes-model.md#pane) shows below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)  
  *And* the space below the panel does not say that every pane is off  
  *And* the error icon of the guidance panel holds the failure "Reading the panes failed"


## Story: Resize Pane


#### Scenario: Widen one pane against its neighbour

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, at half the row
*And* the Knowledge Graph app is on, at half the row
*And* every other pane is off
*When* the Person resizes the board [pane](../../../../harness/panes/.context/panes-model.md#pane) to 0.6 of the row
*Then* the board takes 0.6 of the row, and the Knowledge Graph app, the pane after it, gives up the difference and takes 0.4
*And* the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) keeps those shares, so the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) opens with them next time


#### Scenario: Keep every pane at least a tenth wide

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, at half the row
*And* the Knowledge Graph app is on, at half the row
*And* every other pane is off
*When* the Person resizes the board [pane](../../../../harness/panes/.context/panes-model.md#pane) to 0.95 of the row
*Then* the board stops at 0.9 of the row, and the Knowledge Graph app keeps 0.1, the narrowest a pane can be


## Story: Reorder Panes


#### Scenario: Move a pane before another

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, first
*And* the Story UI is on, second
*And* the Knowledge Graph app is on, third
*When* the Person moves the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) before the board
*Then* the row shows, from left to right, the Knowledge Graph app, the board and the Story UI


#### Scenario: Move a pane one place along

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, first
*And* the Story UI is on, second
*And* the Knowledge Graph app is on, third
*When* the Person moves the board [pane](../../../../harness/panes/.context/panes-model.md#pane) one place to the right, after the Story UI
*Then* the row shows, from left to right, the Story UI, the board and the Knowledge Graph app


## Story: Stack Panes


#### Scenario: Stack one pane on another

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the File Explorer is on, at 0.2 of the row
*And* the Content Viewer is on, beside the File Explorer, at 0.2 of the row
*When* the Person stacks the Content Viewer [pane](../../../../harness/panes/.context/panes-model.md#pane) on the File Explorer
*Then* the Content Viewer shows below the File Explorer, the two [panes](../../../../harness/panes/.context/panes-model.md#pane) sharing one place 0.4 of the row wide
*And* the File Explorer and the Content Viewer each keep their own title, with its own sync and off buttons


#### Scenario: Put a stacked pane back beside the others

*Given* the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on
*And* the board [pane](../../../../harness/panes/.context/panes-model.md#pane) is on
*And* the File Explorer is on
*And* the Content Viewer is on, stacked below the File Explorer, the two sharing a place 0.4 of the row wide
*When* the Person puts the Content Viewer [pane](../../../../harness/panes/.context/panes-model.md#pane) back beside the other panes, stacked on none
*Then* the row shows the board at 0.6, then the File Explorer and the Content Viewer at 0.2 each

