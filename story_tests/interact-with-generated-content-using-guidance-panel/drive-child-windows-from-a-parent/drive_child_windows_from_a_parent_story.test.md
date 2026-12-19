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
- [pane](../../../harness/panes/.context/panes-model.md#pane): one UI under the panel, drawn from its own folder of the one master app: the board, the Story UI, the File Explorer, the Content Viewer, the Knowledge Graph app or the Story Explorer.
- [pane layout](../../../harness/panes/.context/panes-model.md#panelayout): the project's panes, which are on, their order and shares of the row, which are stacked, which is the parent and which follow it.
- [session](../../../space/session/.context/session-model.md#session): the work the page shows; its version moves at every change to what the panes show, the one notice every pane follows.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-07 | "the panel is its own pane across the top of the UI, not part of KG"; "the other UIs are not separate browser windows, they are panes, housed in different apps; we don't need windows or tabs; messaging across should be a simple notify on change"; "all panes show up below top panel one after the other left to right" |
| The person, 2026-12-07 | "the panel needs the ability to toggle any other window on or off; think how to align with selected practices where it makes sense"; "panel needs active pane, parent type button to control sync, as well as sync all panes"; "panes can be sized, changed in order and be on top of each other by dragging or a button, whatever is easier" |
| The person, 2026-12-14 | One application: the same master app for every UI, with the UIs as different panels in it and a folder for each UI; this replaces "housed in different apps" |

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
*And* the File Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Content Viewer is on
*And* the Knowledge Graph app is on
*And* the File Explorer is the parent
*And* the Content Viewer is synchronized with it
*And* the Knowledge Graph app is synchronized with it
*When* the Person chooses Parent on the Parent, Child and Off toggle in the Knowledge Graph app pane's header
*Then* the Knowledge Graph app pane's toggle shows Parent, and every other pane's toggle shows Child
*And* the File Explorer and the Content Viewer follow the Knowledge Graph app
*But* the File Explorer's pane is no longer marked the parent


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
| the Knowledge Graph app | the Node Editor | the scenario Turn a pane on from the panel | the scenario Turn a pane on from the panel, to edit as the Stories practice edits it |
| the File Explorer | the Node Editor | the story Toggle Formats | the story Toggle Formats, to edit as the Stories practice edits it |
| the Knowledge Graph app | the Content Viewer | the step "the session's selection holds the story Toggle Formats" | `space/session/.context/session-model.md` at the heading Session, the class the step names |
| the Knowledge Graph app | the Story UI | the story Toggle Formats | the epic Filter All UIs By Format at Toggle Formats, beside Keep Chosen Formats Across Actions |
| the Knowledge Graph app | the File Explorer | the story Toggle Formats | `.context/story-map.md` marked at line 1785, the file that holds Toggle Formats |
| the File Explorer | the Knowledge Graph app | the story Toggle Stages | Toggle Stages, marked, under the epic Filter All UIs By Stage And Fidelity |
| the File Explorer | the Knowledge Graph app | the file `.context/story-map.md` | the epics `.context/story-map.md` holds, marked, under the Story Map opened to them |
| the Story UI | the Content Viewer | the story Toggle Formats, by a press on its card | `.context/story-map.md` at the story Toggle Formats |


#### Scenario: A synced pane moves the parent and every other synced pane

Intended: today a selection made in a child is followed by no other window; only the parent's selections are followed (`harness/windows` *Windows.since*), as the person set on 2026-12-16 ("Parent drives the others, Child follows the parent").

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

#### Scenario: The pane made the parent stays the parent after the cdd server starts again

*Given* the Person made the Knowledge Graph app pane the parent, and the Content Viewer follows it  
*When* the cdd server starts again, and the Content Viewer's window joins the windows before the Knowledge Graph app's  
*Then* the Knowledge Graph app's toggle shows Parent and the Content Viewer's Child, and the pane layout still marks the Knowledge Graph app the parent  
  *And* a node the Person presses in the Knowledge Graph app shows in the Content Viewer


## Story: Enable Or Disable Synchronization Across UIs


#### Scenario: Stop a pane following the parent

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Stages
*And* the Story Explorer is on, showing the story Toggle Stages
*And* the Knowledge Graph app is the parent
*And* the Story Explorer is synchronized with it, as the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the explorer](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-leads-the-explorer) holds
*When* the Person turns the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane)'s sync toggle to Off
*Then* the Story Explorer's toggle shows Off, keeping what it shows, no longer following the Knowledge Graph app
*When* the Person selects the story Toggle Formats in the Knowledge Graph app, the parent [pane](../../../harness/panes/.context/panes-model.md#pane)
*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Formats, and the Knowledge Graph app shows it
*But* the Story Explorer still shows Toggle Stages, since it no longer follows the parent


#### Scenario: Start a pane following the parent

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Formats
*And* the Story Explorer is on, showing the story Toggle Stages
*And* the Knowledge Graph app is the parent
*And* the Story Explorer is not synchronized, as the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [explorer not following](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/explorer-not-following) holds
*When* the Person turns the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane)'s sync toggle to Child
*Then* the Story Explorer's toggle shows Child, following the Knowledge Graph app
*And* the Story Explorer shows Toggle Formats, the story the parent has selected

#### Scenario Outline: Choose how a window is synchronized with its one toggle

*Given* the Knowledge Graph app and the File Explorer are open as windows of the repo abd-cdd, the Knowledge Graph app the parent and the File Explorer its child  
*When* the Person presses ${choice} on the File Explorer's sync toggle, which offers Parent, Child and Off alone  
*Then* the File Explorer's toggle shows ${choice} and the Knowledge Graph app's shows ${graph}  
*Then* a node the Person selects in the Knowledge Graph app ${followed}

##### Examples

| example | choice | graph | followed |
| --- | --- | --- | --- |
| the file explorer drives | Parent | Child | is not followed by the File Explorer, which now drives it |
| the file explorer follows | Child | Parent | is selected in the File Explorer too |
| the file explorer works alone | Off | Parent | is not followed by the File Explorer, which keeps what it shows |

#### Scenario: The child open longest takes over when the parent leaves

*Given* the File Explorer, the Content Viewer and the Knowledge Graph app are open as windows of the repo abd-cdd, joined in that order, the File Explorer the parent and the other two its children  
*When* the File Explorer closes, goes quiet for two minutes, or the Person sets it to Child or Off  
*Then* the Content Viewer, the child open longest, is the parent, and the Knowledge Graph app follows it

#### Scenario: A parent reloaded is the parent again

*Given* the File Explorer is the parent of the Content Viewer and the Knowledge Graph app  
*When* the Person reloads the File Explorer, which leaves the windows and joins them again  
*Then* the File Explorer is the parent again and the Content Viewer, which held the parent while it was gone, is a child, unless the Person made another window the parent meanwhile

#### Scenario: A selection made before a window drove is never followed

*Given* the Person selected the story Toggle Stages in the Knowledge Graph app while it was a child or off  
*When* the Person makes the Knowledge Graph app the parent  
*Then* its children keep what they show, following only what it selects from then on

#### Scenario: A window opens with an id the hub gives it, of a kind the hub knows

*Given* the Person opens the Knowledge Graph app as a window of the repo abd-cdd, in a tab that has not opened it before  
*When* the Knowledge Graph app joins the windows  
*Then* the hub gives it an id no open window has, named by its kind, such as knowledge-graph-3f9a1c, which the tab keeps while it is open, so a reload joins as the same window  
  *And* its sync toggle offers next the sync the hub names for it, Child after Parent, Off after Child and Parent after Off  
  *But* a window of a kind no UI is, such as board-view, is refused, naming the kinds of window there are

#### Scenario: A window joins again only when the windows change

*Given* the File Explorer, the Content Viewer and the Knowledge Graph app joined the windows of the repo abd-cdd, and the hub answered them at version 9  
*When* each window asks every second what to follow, while no window joins, leaves or changes its sync  
*Then* each asks from version 9, or the version of what it followed last, and joins no more, so no pane is drawn again  
  *But* once a window joins, leaves or is synchronized anew, or the cdd server started again and holds none of them, the hub tells each window that asks, and it joins again once to read the windows  
  *And* a window that joined again asks on from the version that join answered, so it follows nothing said before it joined again, though a cdd server started again numbered past the version it followed

#### Scenario: Show the sync toggle disabled while the other windows cannot be reached

*Given* the Knowledge Graph app is open as a window of the repo abd-cdd, and its sync toggle shows Parent  
*When* the cdd server stops answering the Knowledge Graph app  
*Then* its sync toggle still shows Parent, how it was synchronized last, and takes no press, saying the other windows cannot be reached  
  *And* once the cdd server answers again, the toggle takes a press again

#### Scenario: A node opened or closed in a synced pane opens or closes in the others

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd, with the Story UI and the Knowledge Graph app on  
  *And* the Knowledge Graph app is the parent, and the Story UI is synchronized with it  
  *And* both show the epic Filter All UIs By Format open, with the story Toggle Formats closed  
*When* the Person opens the card of the story Toggle Formats and folds the lane of the epic Keep Chosen Formats Across Actions in the Story UI, then pauses  
*Then* the Knowledge Graph app shows the story Toggle Formats open and the epic Keep Chosen Formats Across Actions closed  
  *And* the Story UI tells the session and the hub once each, after the pause, and the tree is not read again

#### Scenario: A pane turned off keeps the nodes it opens and closes to itself

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd, with the Story UI and the Knowledge Graph app on  
  *And* the Knowledge Graph app is the parent, and the Story UI's toggle shows Off  
*When* the Person presses Collapse All in the Story UI  
*Then* the Knowledge Graph app shows its nodes open and closed as before


## Story: Sync All Panes With Parent


#### Scenario: Make every pane follow the parent at once

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the File Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on
*And* the Knowledge Graph app is on, showing the story Toggle Formats
*And* the Knowledge Graph app is the parent
*And* the File Explorer is not synchronized
*And* the Story UI is not synchronized
*When* the Person makes every [pane](../../../harness/panes/.context/panes-model.md#pane) follow the parent with Sync all in the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) marks the Story UI and the File Explorer as following the Knowledge Graph app
*And* the Story UI shows Toggle Formats, the story the parent has selected
*And* the sync row still marks the Knowledge Graph app as the parent


#### Scenario: Offer no Sync all while no pane is the parent

*Given* the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd
*And* that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on
*And* the File Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is on
*And* the Story UI is on
*And* the Knowledge Graph app is on
*And* no pane is the parent
*When* the Person opens the [guidance page](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)
*Then* the sync row of the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) offers to make the Story UI, the Knowledge Graph app or the File Explorer the parent
*But* the sync row holds no Sync all


#### Scenario: The parent puts the selected node and the path to it on the session

Increment 3 sketch, 2026-12-09.

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent
*And* the Class Explorer and the Knowledge Graph app are on
*When* the Person selects the story *Add Book To Cart* under the epic *Sell Books* in the Story Explorer

```realization
pane = PaneLayout.pane("story_explorer")
pane.select(SelectionPath(stories, Sell Books, Add Book To Cart))
  -> session.select(path)
```

*Then* the [session](../../../space/session/.context/session-model.md#session)'s selection is *Add Book To Cart*, with its path *stories*, *Sell Books*, *Add Book To Cart*

#### Scenario: A pane with sync off keeps what it shows

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent
*And* the Class Explorer shows the class *Till* selected
*But* the Class Explorer does not follow the parent
*When* the Person selects the story *Add Book To Cart* in the Story Explorer

```realization
pane = PaneLayout.pane("story_explorer")
pane.select(SelectionPath(stories, Sell Books, Add Book To Cart))
```

*Then* the Class Explorer still shows *Till* selected

## Story: Filter Node Children To Edges From Selected Node In Explorer UI

A pane that follows the parent can be narrowed to the node it follows: it then shows only that node, opened with its children, the nodes its edges reach (`harness/panes/.context/panes-model.md`, Pane.filters_to_parent, Pane.filter_to_parent and Pane.trees; Increment 3 sketch, 2026-12-08).

#### Scenario: Narrow a following pane to the parent's node and its edges

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent, with the story *Add Book To Cart* selected
*And* the story *Add Book To Cart* holds the scenario *Add One Book* and is realized by the class *Cart*
*And* the Knowledge Graph app follows the parent, showing every practice's tree with *Add Book To Cart* selected
*When* the Person narrows the Knowledge Graph app to the parent's node

```realization
pane = PaneLayout.pane("knowledge-graph")
pane.filter_to_parent(true)
trees = pane.trees()
```

*Then* the Knowledge Graph app shows only *Add Book To Cart*, opened with its scenario *Add One Book* and the class *Cart* it is realized by
*But* no other story, and no class the story does not reach

#### Scenario: Widen a narrowed pane back to every node

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent, with the story *Add Book To Cart* selected
*And* the Knowledge Graph app follows the parent, narrowed to *Add Book To Cart* and its children
*When* the Person stops narrowing the Knowledge Graph app to the parent's node

```realization
pane = PaneLayout.pane("knowledge-graph")
pane.filter_to_parent(false)
trees = pane.trees()
```

*Then* the Knowledge Graph app shows every practice's tree again
*And* *Add Book To Cart* is still selected and open in it

## Story: Filter Other Practice Node Children To Items Linked To Parent UI Selected Node

Increment 3 sketch, 2026-12-09: a synced pane follows the deepest node of its own practice on the parent's selection path; a pane of every practice takes the selected node itself.

#### Scenario Outline: A synced pane selects and opens the node of its practice on the parent's path

*Given* the {pane} [pane](../../../harness/panes/.context/panes-model.md#pane) follows the parent
*And* the parent's selection path is {path}
*When* the Person selects the path's last node in the parent

```realization
parent.select(path)
  -> session.select(path)
pane.follow()
  -> path.nodes_of_practice(pane.practice)
```

*Then* the {pane} shows {node} selected and opened with all its children

##### Examples

| example | pane | path | node |
| --- | --- | --- | --- |
| ++the class the story is realized by++ | Class Explorer | *stories*, *Add Book To Cart*, realized by, *Cart* | the class *Cart* |
| ++the deepest class on the path++ | Class Explorer | *stories*, *Add Book To Cart*, realized by, *Cart*, calls, *Till* | the class *Till*, not *Cart* |
| ++a pane of every practice++ | Knowledge Graph app | *stories*, *Add Book To Cart*, realized by, *Cart* | the class *Cart*, with the path to it open |

#### Scenario: A pane that filters to the parent shows only the followed node

*Given* the Class Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) follows the parent and filters to it
*And* the parent's selection path is *stories*, *Add Book To Cart*, realized by, *Cart*
*When* the Person selects *Cart* in the parent

```realization
parent.select(path)
pane.follow()
trees = pane.trees()
```

*Then* the Class Explorer shows only the class *Cart*, opened with all its children
*But* no other class

#### Scenario: A pane with no node of its practice on the path selects nothing and closes

*Given* the Class Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) follows the parent
*And* the Class Explorer shows the class *Till* selected and opened
*When* the Person selects the story *Add Book To Cart* under *Sell Books*, which reaches no class

```realization
parent.select(SelectionPath(stories, Sell Books, Add Book To Cart))
pane.follow()
  -> path.nodes_of_practice("clean_engineering")
```

*Then* the Class Explorer shows no class selected
*And* every node it had open is closed

## Story: Sync And Filter Across Stories UX And Clean Engineering Practice Views

The Stories, UX and Clean Engineering practice views each follow one selection made in the parent: the Story Explorer, the UX Mockup pane that shows the design canvas, and the Class Explorer (Increment 3 sketch, 2026-12-08 and 2026-12-09; `harness/panes/.context/panes-model.md`, Pane.follow; `cdd_guidance/practices/ux/.context/ux-model.md`, UxMockupView; `space/guidance_panel/.context/guidance-panel-model.md`, harness/panes Constraint).

#### Scenario: One step selected in the Story Explorer moves the canvas and the Class Explorer

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent
*And* the UX Mockup pane follows it
*And* the Class Explorer follows it
*And* the When of the scenario *Add One Book* names the class *Cart*, and the *Cart* screen shows that step
*When* the Person selects the When of *Add One Book* in the Story Explorer

```realization
parent.select(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, When, names, Cart))
  -> session.select(path)
uxMockup.follow()
classExplorer.follow()
  -> path.nodes_of_practice("clean_engineering")
```

*Then* the design canvas in the UX Mockup pane shows the *Cart* screen, playing *Add One Book* to its When
*And* the Class Explorer shows the class *Cart* selected and opened with all its children

#### Scenario: A practice turned off in the panel takes its view out while the others still follow

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent, showing the scenario *Add One Book* selected
*And* the UX Mockup pane follows it, showing the *Cart* screen
*And* the Class Explorer follows it, turned on with Clean Engineering rather than by hand
*When* the Person turns Clean Engineering off in the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)

```realization
practiceOutput = PracticeSessionOutput("clean_engineering")
practiceOutput.enable(false)
  -> layout.show_practice("clean_engineering", false)
```

*Then* the Class Explorer leaves the row, and its switch in the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) shows it off
*And* the Story Explorer still shows *Add One Book* selected, and the UX Mockup pane the *Cart* screen

#### Scenario: A view turned on by hand stays when its practice is turned off

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent, showing the scenario *Add One Book* selected
*And* the Class Explorer follows it, turned on by hand, showing the class *Cart*
*When* the Person turns Clean Engineering off in the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)

```realization
practiceOutput = PracticeSessionOutput("clean_engineering")
practiceOutput.enable(false)
  -> layout.show_practice("clean_engineering", false)
```

*Then* the Class Explorer stays in the row, its switch in the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) still on

## Story: Drive The Design Canvas From Another Pane

#### Scenario: The canvas moves to the screen of the scenario the parent selected

Increment 3 sketch, 2026-12-09.

*Given* the Story Explorer [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent
*And* the UX Mockup pane follows it
*When* the Person selects the scenario *Add One Book* in the Story Explorer

```realization
parent.select(SelectionPath(stories, Add Book To Cart, Add One Book))
uxMockup.follow()
screen = scenario.shown_on
```

*Then* the design canvas in the UX Mockup pane shows the *Cart* screen, playing *Add One Book*

## Story: Select A Node From A Design Canvas Screen

#### Scenario: A screen opened on the canvas selects its stories for the other panes

Increment 3 sketch, 2026-12-09.

*Given* the UX Mockup [pane](../../../harness/panes/.context/panes-model.md#pane) is the parent
*And* the Story Explorer follows it
*When* the Person opens the *Checkout* screen on the design canvas

```realization
uxMockup.select(SelectionPath(ux, Checkout))
  -> session.select(path)
storyExplorer.follow()
```

*Then* the Story Explorer selects the stories the *Checkout* screen shows
