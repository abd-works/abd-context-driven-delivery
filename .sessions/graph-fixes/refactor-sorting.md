# Sorting the apps' node code — card 1fdf43015170, step one

Written 2026-12-18 by a read-only helper of the robot Refactor; no code was changed. Sorted by the person's rule: *"if it's
common logic stick it in the base; if it's generatable great; if not, sub-type"*. Every piece of node code in the apps goes
to exactly one of four groups, and nothing of it is left in an app:

| Group | What it is | Where it goes |
|---|---|---|
| **1** | Common logic every node needs, which no base or generated part does today | The base, generated from the template (`harness/installation/templates/typescript/harness/graph/`, `cdd-connection.ts`); **1P** marks the few that are a Python declaration of the Stories practice, generated into its client and views |
| **2** | Logic the generator cannot produce | The one hand-written sub-type of the generated base in the practice's `web/` folder (`cdd_guidance/practices/stories/web/stories-node-view.tsx` beside `stories-node-view-parts.tsx`), with why it cannot be generated |
| **3** | How one app draws a node: drawing and layout only | `cdd_guidance/practices/<practice>/web/<app>/` |
| **4** | Code the generated views, the base, or the Knowledge Graph's shared node code already do | Deleted from the app; the replacement is named |
| page | The app's page and pane layout, window sync, failures to the panel: not node code | `panel/apps/<app>/` (layer 7) |

The Knowledge Graph's shared node code is moved, not changed (the person, 2026-12-18), so it is not sorted here; a group 4
row may name it as the replacement, marked *(KG shared)*: `node-graph-view.tsx`, `node-graph-views.tsx`, `node-edits.ts`,
`node-name-view.tsx`, `node-add-view.tsx`, `practice-node-views.ts` (all `space/guidance_panel/app/knowledge-graph/graph/`),
`shared/node-remove-view.tsx`, `shared/graph/explorer-trees.ts`.

---

## Group 1 — what the base is missing (common logic, added once, deleted from every app)

| # | What the base lacks | Apps that hold it today (file : lines) | What the template would produce |
|---|---|---|---|
| **B1** | **Reading a tree of nodes.** The base reads one node (`NodeView`'s `read`, `useReadFirst`); nothing reads roots and then a node's children when it opens. | KG `explorer/graph-load.ts` 10-65, `GraphView.tsx` 133-147; FE `shared/files/files-graph.ts` 60-137, 151-165, 224-240; Story UI `story-map-scenarios-files.ts` 9-30, `story-map-views.tsx` 1922-1955 (a story's scenarios read when it opens) | `node-tree.ts`: `NodeTree` that reads the roots with `session.graph_trees(paths, filter)`, a node's branch with `session.graph_branch` the first time it opens, each read numbered through `DrawnEdits.reading()`/`read()`/`readInto()`/`abandoned()` so an edit sent during a read is kept; its loading words through `NodeView`'s `readView` and its progress through `ProgressViewGenerated` |
| **B2** | **Following the graph's changes.** Nothing in the base reads again when the graph changes (an edit in another pane, a chat's change). | KG `explorer/graph-changes.ts` 20-155; Story UI `story-map-views.tsx` 63, 115-161 (poll every 2 s); FE `files-graph.ts` 105-116; CV `shared/files/chosen-nodes.ts` 320-327, 423-427 (every 2 s while a comment is with the chat) | `graph-changes-followed.ts`: one follower of `session.graph_changes_after` per page, calling again after 5 s on a failure and waiting 1 s of quiet, that tells each `NodeTree` and `NodeView` the paths that changed so each reads again only those |
| **B3** | **Open and closed nodes.** No open state anywhere in the base; `view-state-lives-in-the-domain` wants it a field of a Python object. | KG `GraphView.tsx` 36-66 (`OpenEntries`), `explorer/places-followed.ts` 29-40; Story UI `story-map-views.tsx` 253-264, 858-916, 922-934, 2483-2527 (expand/collapse all); FE `files-graph.ts` 214-216, 242-253, `files-state.ts` 37-47, `files-graph-view.tsx` 124-149, 186-226 (own useState); CV `chosen-nodes.ts` 299-303 | `open-nodes.ts`: `useOpenNodes(client)` over a Python view-state object's open node ids and its `open`/`close`/`open_all`/`close_all` operations; keeps a node open across a rename (the first id, as *KG shared* `ExplorerTrees.firstIds` does for trees) and opens the parents of a node an edit lands under or a file names. Needs the Python view-state object first |
| **B4** | **A node's place after an edit.** `NodeView.edited.sent` hands back the answer but keeps no new path, so the next edit names a path that is gone. | Story UI `story-map-client.ts` 318-363, 409-416; CV `chosen-nodes.ts` 161-182 (*KG shared* `besidePlace`, `placeOf` do it for trees only) | In `node-view.tsx`/`drawn-edits.ts`: the node's place taken from the `graph.batch` answer (`made`, `changed`) after each edit, handed to the view as the node now; nodes under a removed node let go by path |
| **B5** | **A refused entry kept.** `SavingView` says why an edit was not saved, but the field goes back to the old value and the person's words are lost. | Story UI only: `story-map-client.ts` 51-70, 144-208 (`typedRefused`, `forgetRefused`), `story-map-fields.tsx` 9, `story-map-views.tsx` 176-212 | In `cdd-views.tsx` `EditableField` and `node-view.tsx`: a refused entry kept in its field with the refusal beside it until the person changes it or sends again |
| **B6** | **Calling again across a cdd server restart.** `CddConnection` calls again for a call still running and starts the server, but does not wait out a restart (`ServerStopping`, `ToolCallStopped`). | Story UI only: `story-map-api.ts` 1-137 (`CallingAgain`, two minutes) | In `cdd-connection.ts`: a call refused as restarting is sent again for up to 2 minutes, then told as not connected; the Story UI's own `CddApi` is deleted |
| **B7** | **Adding a child at a place.** `ChildKind.edit(place, name)` adds at the end; the Story UI adds and then moves the new node into place, two edits. | Story UI `story-map-client.ts` 424-503 | Python base node: add under a parent before a sibling (`before`), declared on every `new_<child>`; generated `ChildKind.edit(place, name, before)` and `{Object}Edits.new<Child>(name, before)` |
| **B8** | **Moving a node after the last of its siblings.** Only `moveBefore` and `moveUnder` exist, so a drop after the last is two moves. | Story UI `story-map-client.ts` 556-563 (*KG shared* `nodeDragging` does the same two moves) | Python `ModelNode.move_after`, generated `NodeEdits.moveAfter` and offered by `NodeKind` |
| **B9** | **Saying what goes with a removal.** `NodeRemoveView` asks "Remove <name>?" and nothing more. | Story UI `story-map-node-reading.ts` 154-163 (`epicRemoval` … `incrementRemoval`) | Python `ModelNode` says what is removed with the node (its children counted by kind); generated into `NodeKind` as `removalSaid(node)` and asked by the remove control |
| **B10** | **One sending per page.** Each pane has its own `DrawnEdits`; an edit made in one pane is not drawn at once in the others showing the node. | CV `chosen-nodes.ts` 122-159 (Node Editor's edits routed through the tree's sending when it shows); Story UI `story-map-entered-edits.ts` 12-54 | In `node-edits-views.tsx`: one `DrawnEdits` held by the page and lent to every pane through `EditsSentThrough`, each pane handing its own `Drawing` |
| **B11** | **The chosen nodes.** Which nodes each pane has chosen is kept in the page store; no Python object holds it. | CV `chosen-nodes.ts` 184-238, 240-262; FE `files-graph.ts` 218-270 | `chosen-nodes.ts` in the base over a Python object of the chosen nodes per pane (the windows hub already carries the selection between windows) |
| **B12** | **The rules a node shows.** Which rules show (those the guidance panel has on) is decided in the page. | FE `files-graph.ts` 200-212; CV `chosen-nodes.ts` 264-278; KG tree | Python answers each node's rules already cut to the guidance selection; the base row draws what it answers |
| **B13** | **A node's source lines.** The base reads a node's fields; nothing reads its lines, a folder's ranges, the comments of its file, or names the file from the project. | CV `chosen-nodes.ts` 305-317, 366-421; FE `files-graph.ts` 184-193 | `node-source.ts`: `useNodeSource(api, node)` reading `graph.source`, `session.graph_node_ranges` for a node of no lines, and `session.file`; Python names each file from the project, so `pathOf` goes |
| **B14** | **The types and practices shown.** The page cuts the trees to the chosen types after reading them. | KG `explorer/explorer-filter.ts` 14-399; Story UI `story-map-framing.ts` 76-78 (`useScenariosShown`) | `NodeTree` passes the guidance selection's filter to `session.graph_trees` (it takes one today, and the File Explorer sends none), so Python answers only the nodes shown |

### Group 1P — Stories rules generated from Python declarations

| # | What is missing | Held today in | What Python declares, generated into the Stories client and views |
|---|---|---|---|
| **P1** | Which keywords a step may take | Story UI `story-map-node-reading.ts` 25-28, 126-140 | `Step` declares its allowed keywords; `StepViewGenerated` offers them |
| **P2** | Which example cells can be edited | `story-map-node-reading.ts` 149-153 | `Example` declares its editable cells; `NodeKind.editableFields` names them |
| **P3** | Which increment holds a story | `story-map-node-reading.ts` 110-120 | The Story Map's answer gives each story its increment |
| **P4** | Each format's standing | `story-map-views.tsx` 2375-2402 (`formatStanding`, `formatSaid`) | `StoryMap` answers each format with its standing and what to say of it |
| **P5** | The map's view state: scoped to the session's areas, scenarios shown, increment focused | `story-map-views.tsx` 267-297, 1094-1107; `story-map-node-reading.ts` 71-84 | Fields and operations of the Story Map's view state, generated into `StoryMapClientGenerated` |

## Group 2 — the hand-written Stories sub-type (`cdd_guidance/practices/stories/web/`)

| # | What it is | Held today in | Why the generator cannot produce it |
|---|---|---|---|
| **S1** | Drawing each edit at once on the Story Map's own answer (`StoryMapData`): renamed, removed, moved before/after/under, repathed, added, delivered, a field or a cell entered, and the order drawn after a move | Story UI `story-map-shown-edits.ts` 16-196; `story-map-client.ts` 589-596 (`reorder`); `story-map-views.tsx` 305-339 (`reorderIds`) | `StoryMapData` is the practice's own nested answer (epics, stories, scenarios, steps, examples, with increments holding stories by reference); the generator knows each node's client, not which list of that answer each kind sits in. It becomes generatable once Python declares that list for each kind |
| **S2** | Where a new node goes beside a lane: the epic that holds the lane, the node it is added after | `story-map-node-reading.ts` 85-104 (`holderOf`, `headedBy`, `addedAfter`) | It follows the Story Map's lanes, where one epic holds both sub-epics and stories; with B7 it shrinks to choosing the `before` |
| **S3** | The Stories parts of the base node view (`savingView`, `readView`, `entered`) the Story UI sets | `stories-node-view-parts.tsx` (empty today, being moved by the other robot) | Parts are hand-written by design: the generated `StoriesNodeViewGenerated` reads them from this file |

---

## Group 3 and group 4, file by file

### Story UI — `cdd_guidance/practices/stories/client/story_editor/story-map/` → `web/story_ui/`

**story-map-views.tsx (2629 lines)**

| Lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| 63 | Reading every 2 s | 1 | B2 |
| 66-99 | `Change`/`Edit` types, `OnMapContext`/`useOnMap`, `savedOn`, `Naming` context | 4 | `EditsSentThrough` and `NodeView`'s `edited.sent` |
| 103-109 | `StoryMapPageCalls` | 4 | `StoryMapClientGenerated` |
| 115-161 | `useStoryMapReading`: the read of the map | 4 | `useStoryMap(client)` and `StoryMapClientGenerated.show` |
| 115-161 | `useStoryMapReading`: the poll, `takeOn` | 1 | B2 |
| 165-171 | `savedOnTheMapShownAgain` | 4 | `NodeView` reads back after a save |
| 176-212 | `useStoryMapEdit`: sending, Saving, taken back | 4 | `DrawnEdits` |
| 176-212 | `useStoryMapEdit`: refused text kept, sent again once the server is back | 1 | B5, B6 |
| 216-250 | `useStoryMapPage` | page | `panel/apps/story_ui/`; Show in chat is already `FixSendingClientGenerated` |
| 253-264 | `useExpandedNodes` | 1 | B3 |
| 267-297 | `scoped`, `showScenarios` | 1P | P5 |
| 267-297 | `hugTitles`, `storyWidth` | 3 | `web/story_ui` |
| 305-339 | `makeDragHandlers` | 3 | `web/story_ui` |
| 305-339 | `reorderIds` | 2 | S1 |
| 351-504 | Drag types, `useDragVisuals`, `computeBeforeId`, `insertBeforeId`, `computeDisplayIds`, `movedInList` | 3 | `web/story_ui` |
| 505-538 | Focus and select helpers | 3 | `web/story_ui` |
| 540-712 | `makeStory/SubEpic/EpicDragHandlers`, `makeDropLastZone`, `dropIndicatorClass` | 3 | `web/story_ui` (the move each sends is group 4) |
| 723-831 | `ColumnLayout`, `ColumnLayoutBuilder`, `colTemplate` | 3 | `web/story_ui` |
| 835-854 | `useStickySubEpicRow` | 3 | `web/story_ui` |
| 858-916 | Folds kept in localStorage | 1 | B3 |
| 858-916 | Column widths | 3 | `web/story_ui` |
| 922-934 | `useUnfoldWhereNodesLand` | 1 | B3 |
| 940-1017 | `ResizeHandle`, `FocusButton`, `FoldButton`, `RowButtons` | 3 | `web/story_ui` |
| 1023-1582 | `StoryHierarchyView` grid and lanes | 3 | `web/story_ui`, sub-type of `StoryMapViewGenerated` |
| 1094-1107 | `toggleIncrement`, `focusIncrement` | 1P | P5 |
| 1184-1200 | `moveInto`, `onMove*`, `onMoveUnder` | 4 | `{Object}Edits.moveBefore`, `NodeKind.moveUnder` |
| 1212-1226 | `commitDropFromEdge`, `savedMove` | 4 | Same |
| 1316-1326, 1458-1461, 1525 | Deliver and stop delivering a story | 4 | `IncrementEdits` add story / remove story through `edited.sent` |
| 1577 | Add increment | 4 | `StoryMapEdits.newIncrement` |
| 1586-1599 | `LANE_KINDS` labels | 4 | `NodeKind.childKinds[].label` (`stories-node-kinds.tsx`) |
| 1622-1683 | `EpicLane` | 3 | Sub-type of `EpicViewGenerated` in `web/story_ui`; its remove is `EpicEdits.remove` |
| 1688-1692 | `sendTypedName` | 4 | `{Object}Edits.rename` through `edited.sent` |
| 1698-1717 | `LaneNameEditor` | 3 | `operations.rename` of `EpicViewGenerated` |
| 1724-1764 | `IncrementLabel` | 3 | Sub-type of `IncrementViewGenerated` |
| 1788-1857 | `StoryCard`, `NewStoryCard`, `StoryCardHeader` | 3 | Sub-type of `StoryViewGenerated` |
| 1862-1918 | `StoryActor`, `StoryNameEditor` | 3 | `operations.changeActor`, `operations.rename` of `StoryViewGenerated` |
| 1922-1955 | `useStoryInScenariosFiles` | 1 | B1 (a story's scenarios read when it opens) |
| 1961-1985 | `StoryExpansionPanel` | 3 | `web/story_ui`; its add scenario is `StoryEdits.newScenario` |
| 1989-2050 | `AddNodeButton`, `NewNodeNameField` | 4 | `NodeAddView`, `NameInput`, `added` *(KG shared)* over `NodeKind.childKinds` |
| 2054-2076 | `RemoveNodeButton` | 4 | `NodeRemoveView` *(KG shared)* and `{Object}Edits.remove` |
| 2078-2158 | `ScenarioPanel`, `ScenarioHeaderControls` | 3 | Sub-type of `ScenarioViewGenerated` |
| 2165-2197 | `StepEditor` | 3 | `operations.editKeyword`, `operations.rename` of `StepViewGenerated` (the keywords: P1) |
| 2201-2247 | `ExampleTableView`, `ExampleCellView` | 3 | Sub-type of `ExampleViewGenerated` (the editable cells: P2) |
| 2251-2277 | `DescriptionEditor` | 3 | `operations.editDescription` |
| 2281-2295 | `AcceptanceTestsView` | 3 | `web/story_ui` |
| 2312-2364 | `FailureBandView`, `StoryMapFailureView` | 4 | The panel's error icon, which already lists the Story UI's failures through `StoryUiPane.failed` |
| 2366-2368 | `ColorMode`, `NEW_NAMES` | 3 | `web/story_ui` |
| 2375-2402 | `FormatBadgesView` | 3 | `web/story_ui` |
| 2375-2402 | `formatStanding`, `formatSaid` | 1P | P4 |
| 2404-2443 | Theme, panning | 3 | `web/story_ui` |
| 2445-2467 | `StoryMapWorkspaceView` | page | `panel/apps/story_ui/` |
| 2483-2527 | `StoryMapToolbar` buttons | 3 | `web/story_ui` |
| 2483-2527 | Expand all, collapse all | 1 | B3 |
| 2531-2553 | `CatchingUpView`, `MapSavingView` | 4 | `SavingView`, `ProgressViewGenerated` |
| 2556-2560 | `useStoryMapShown` | 4 | `useStoryMap(client)` |
| 2565-2589 | `useNodeBeingNamed`, `newNameOf` | 4 | `NameInput` and `added` *(KG shared)* |
| 2591-2629 | `StoryMapCanvasView` | page | `panel/apps/story_ui/` |

**story-map-client.ts (610 lines)**

| Lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| 18-45 | `Answer`, `NotSaved`, `MoveRefused`, `AddedButNotPlaced` | 4 | `batchSent`, `NodeEditRefused` *(KG shared node-edits.ts)* |
| 46-50 | `MOVED_AS`, `PLACED_AS` | 4 | `NodeKind.moveUnder`, `{Object}Edits.moveBefore` |
| 51-70 | `typedIn`, `keptAt` | 1 | B5 |
| 71-92 | `madeBy`, `changedBy`, `movedBy` | 4 | `changedOf`, `batchSent` *(KG shared)* |
| 144-208 | `isSaving`, `saving`, `edited`, `entered` | 4 | `DrawnEdits.saving`, `NodeView`, `EntriesCaughtBy` |
| 144-208 | `typedRefused`, `forgetRefused` | 1 | B5 |
| 214-220 | `saved` | 4 | `DrawnEdits` `'in order'` and `batchSent` |
| 236-258 | `show`, `taken` | 4 | `DrawnEdits.reading()`, `read()`, `abandoned()` |
| 273-309 | `sentAfterTheOthers`, `settledOn`, `whyRefused`, `batched` | 4 | `DrawnEdits` and `batchSent` |
| 318-363 | `moved`, `movesSent`, `namedNow`, `movedTo`, `refusedMoved` | 1 | B4 |
| 369-405 | `drawnEdits`, `tookOn`, `readStarting`, `readAt` | 4 | `DrawnEdits` |
| 409-416 | `pathNow`, `placedBy` | 1 | B4 |
| 424-503 | `added`, `addSent`, `madeFor`, `placed`, `placingSent`, `placing` | 1 | B7 |
| 456-463 | `addEdit` | 4 | `NodeKind.childKinds[].edit` |
| 507-535 | `inOpenSession`, `takeOn`, `isShownAlready`, `shown` | 4 | `useStoryMap(client)` and `DrawnEdits.read` |
| 538-555 | `addEpic`, `addIncrement` | 4 | `StoryMapEdits` |
| 556-563 | `moveInto` as two moves | 1 | B8 |
| 564-588 | `moveBefore`, `moveUnder`, `deliver`, `stopDelivering`, `movedBefore` | 4 | `{Object}Edits`, `NodeKind.moveUnder`, `IncrementEdits` |
| 589-596 | `reorder` | 2 | S1 |
| 600-609 | `chooseFormat`, `writeFormat` | 4 | `StoryMapClientGenerated.activateFormat` |

**The other Story UI files**

| File : lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| story-map-api.ts : 1-27 | Board header, 503, `SERVER_DOWN` | 4 | `CddConnection` errors |
| story-map-api.ts : 28-137 | `CallingAgain`, `StoryMapApi` | 1 | B6 |
| story-map-node-reading.ts : 17-37 | `NodeReference`, `NewNode`, `counted`, `BEING_NAMED`, `isBeingNamed`, `referenceOf` | 3 | `web/story_ui` |
| story-map-node-reading.ts : 25-28, 126-140 | Step keywords | 1P | P1 |
| story-map-node-reading.ts : 40-70 | `epicsWithin`, `storiesShown`, `idsWithin`, `holds`, `lanes`, `everyEpicByPath` | 3 | `web/story_ui` (arranging lanes) |
| story-map-node-reading.ts : 71-84 | `within`, `epicsShown` | 1P | P5 |
| story-map-node-reading.ts : 85-104 | `holderOf`, `headedBy`, `addedAfter` | 2 | S2 |
| story-map-node-reading.ts : 105-109 | `canMoveUnder` | 4 | `NodeKind.movableUnder` |
| story-map-node-reading.ts : 110-120 | `delivers`, `incrementOf` | 1P | P3 |
| story-map-node-reading.ts : 121-125, 143-148 | `storyAt`, `exampleColumns` | 3 | `web/story_ui` |
| story-map-node-reading.ts : 149-153 | `isEditable` | 1P | P2 |
| story-map-node-reading.ts : 154-163 | Removal questions | 1 | B9 |
| story-map-shown-edits.ts : 16-196 | `ShownEdit` drawings, `shownAdding`, `shownAdded` | 2 | S1 |
| story-map-entered-edits.ts : 12-54 | `EnteredEdits implements EditSending`, `onMap` | 1 | B10 |
| story-map-fields.tsx : 9 | `isNewEntry` | 1 | B5 |
| story-map-fields.tsx : 12-53 | `useShownIn`, `ShownInput`, `ShownTextArea` | 3 | `web/story_ui` |
| story-map-framing.ts : 8-74 | `FramingPage` | page | `panel/apps/story_ui/` |
| story-map-framing.ts : 76-78 | `useScenariosShown` | 1 | B14 |
| story-map-failures.ts : 11-98 | `StoryMapFailures extends ChatToldFailures` | page | Already a sub-type of the generated `ChatToldFailures` |
| story-map-progress.tsx : 13-63 | `WaitShownView` polling `/cdd/progress` | 4 | `ProgressViewGenerated` |
| story-map-scenarios-files.ts : 9-30 | `ScenariosFilesOpened` | 1 | B1 |
| main.tsx, story-map-page.ts, story-map-routes.ts | Page entry, routes | page | `panel/apps/story_ui/` |

### Knowledge Graph app — `space/guidance_panel/app/knowledge-graph/` (its own files) → `web/knowledge_graph/`

| File : lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| graph/GraphView.tsx : 36-66 | `OpenEntries` | 1 | B3 |
| graph/GraphView.tsx : 68-125 | `GraphView`, `aroundOf`, `DROP_LOOKS`, `ViolationTotal` | 3 | `web/knowledge_graph` |
| graph/GraphView.tsx : 127-193 | `TreeNode` drawing | 3 | `web/knowledge_graph`, on each practice's base view |
| graph/GraphView.tsx : 133-147 | Branch read on open | 1 | B1 |
| graph/GraphView.tsx : 196-205 | `OpeningNode` | 4 | `NodeView` `readView` state `reading` |
| graph/GraphView.tsx : 209-370 | `NotKnownNode`, `RelationNode`, `MetricsNode`, `WarningsNode`, `RulesNode`, `RuleNode`, `TreeTwist` | 3 | `web/knowledge_graph` |
| KnowledgeGraphPane.tsx : 34-80, 103-159 | Pane composition, `usePanelWait`, `waitOf`, `ExplorerSplit` | page | `panel/apps/knowledge_graph/` |
| KnowledgeGraphPane.tsx : 84-92 | `sentAndShown` | 4 | `NodeView` reads back after a save |
| explorer/graph-load.ts : 10-65 | `GraphLoad`, `useGraphLoad` | 1 | B1 |
| explorer/graph-changes.ts : 20-155 | `GraphChangesFollowed` and helpers | 1 | B2 |
| explorer/explorer-filter.ts : 14-399 | `ExplorerFilter` and helpers | 1 | B14, B1 |
| explorer/load-status.ts : 26-86 | `LoadStatus` log lines | 3 | `web/knowledge_graph` |
| explorer/load-status.ts : 102-140 | `ProgressReads`, `useServerProgress` | 4 | `ProgressViewGenerated` |
| explorer/window-following.ts : 1-63 | Following the other windows | page | `panel/apps/knowledge_graph/` |
| explorer/places-followed.ts : 29-40 | `idsAt`, `keysAbove` | 1 | B3 |
| graph/graph-page.ts, graph/graph-failures.ts | Page, failures | page | `panel/apps/knowledge_graph/` |
| shared/graph/LoadProgressView.tsx | Loading words and log | 3 | `web/knowledge_graph` |
| shared/labels/kind-mark.tsx | `KindMark` | 3 | `web/knowledge_graph` (the File Explorer uses it too) |

### File Explorer — `file-explorer/` and `shared/files/` → `web/file_explorer/`

| File : lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| shared/files/files-graph.ts : 29-58 | `treesAnswered`, `isFailing`, `ruleTitleOf` | 3 | `web/file_explorer` |
| shared/files/files-graph.ts : 60-137, 151-165 | `FilesGraph` reads: `paths`, `readKey`, `areasChanged`, `read`, `patternsChanged`, `landed` | 1 | B1 |
| shared/files/files-graph.ts : 105-116 | `follow` | 1 | B2 |
| shared/files/files-graph.ts : 139-149 | `followProgress` | 4 | `ProgressViewGenerated` |
| shared/files/files-graph.ts : 167-172, 195-198 | `childrenOf`, `rulesOf` | 3 | `web/file_explorer` |
| shared/files/files-graph.ts : 174-182 | `removed` | 4 | `batchSent` *(KG shared)* through `edited.sent` |
| shared/files/files-graph.ts : 184-193 | `goToFile` | 1 | B13 |
| shared/files/files-graph.ts : 200-212 | `rulesHeld`, `rulesShownOf`, `breaksARule` | 1 | B12 |
| shared/files/files-graph.ts : 214-216, 224-253 | `isOpen`, `readOpenBranches`, `readBranch`, `toggle` | 1 | B3, B1 |
| shared/files/files-graph.ts : 218-270 | `isSelected`, `select`, `edit`, `selectRule` | 1 | B11 |
| shared/files/files-graph.ts : 273-288 | `fix` | page | Already `session.graphFixPrompt` and `FixSendingClientGenerated` |
| shared/files/files-state.ts : 37-47 | `openNodes`, `selected` | 1 | B3, B11 |
| file-explorer/files-graph-view.tsx : 34-48 | `GraphRowView` on the base view | 3 | `web/file_explorer` |
| file-explorer/files-graph-view.tsx : 56-64 | `remover` | 4 | Already `{Object}Edits.remove` and `NodeView` |
| file-explorer/files-graph-view.tsx : 66-122 | `GraphRowLineView`, `GraphEntryView` | 3 | The tree row of `web/knowledge_graph`; this is a second copy of `TreeNode` (D1) |
| file-explorer/files-graph-view.tsx : 124-226 | `RelationView`, `MetricsView`, `RulesView` (their open state: B3) | 3 | `web/file_explorer` |
| file-explorer/files-graph-view.tsx : 227-264 | `GraphFixAllView`, `FilesGraphView`, `GraphTreesView` | 3 | `web/file_explorer` |

### Content Viewer — `content-viewer/` and `shared/files/chosen-nodes.ts` → `web/content_viewer/`

| File : lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| chosen-nodes.ts : 16-49 | `started`, `placeOf`, `sourceOfRange`, `entryOfChosen` | 3 | `web/content_viewer` |
| chosen-nodes.ts : 51-57, 84-98 | `ANSWER_DRAWN_ALREADY`, `shown` | 4 | `DrawnEdits` with the `ExplorerTrees` drawing *(KG shared)* |
| chosen-nodes.ts : 122-159 | `edit`, `sending`, `saving`, `sendEditsThrough` | 1 | B10 |
| chosen-nodes.ts : 161-182 | `nodeChanged`, `nodeRemoved` | 1 | B4 |
| chosen-nodes.ts : 184-238 | `choose`, `editHere`, `chooseHere`, `chooseIn`, `markedIn`, `markedHere`, `markIn` | 1 | B11 |
| chosen-nodes.ts : 240-262 | `filesOf`, `filesHolding`, `follow` | 1 | B13, B11 |
| chosen-nodes.ts : 264-278 | `chooseRule`, `acceptRules` | 1 | B12 |
| chosen-nodes.ts : 280-297 | `openWholeFile`, `openOther` | page | Opening a file |
| chosen-nodes.ts : 299-303 | `togglePart` | 1 | B3 |
| chosen-nodes.ts : 305-317 | `othersOf`, `pathOf` | 1 | B13 |
| chosen-nodes.ts : 320-327, 423-427 | `readAgain`, `stopRefreshing`, `followSent` | 1 | B2 |
| chosen-nodes.ts : 331-348 | `fixOne` | page | Already `graph.correctionPrompt` and `FixSending` |
| chosen-nodes.ts : 350-364 | `chooseToEdit`, `readToEdit` | 4 | `NodeView` reads the node first |
| chosen-nodes.ts : 366-421 | `read`, `readBelow`, `rangesOf`, `readFile`, `ofFile` | 1 | B13 |
| chosen-nodes.ts : 429-445 | `tell`, `change`, `useChosenNodes` | page | Failures, store |
| content-viewer/chosen-nodes-view.tsx : 30-131 | `ChosenNodesView`, `NodePartView`, `NodePartLinesView`, `formOf`, `NodeBodyView`, `rulesShown`, `useNodeActions`, `NodePageView` | 3 | `web/content_viewer` |
| content-viewer/chosen-nodes-view.tsx : 133-138 | `pressedOf` | page | Hands the node to the Node Editor |
| content-viewer/chosen-nodes-view.tsx : 140-217 | `NodeHeadView`, `NodeSourceView` | 3 | `web/content_viewer` |

### Node Editor — `node-editor/` → `web/node_editor/`

| File : lines | What it is | Group | Where it goes / what replaces it |
|---|---|---|---|
| node-editor-view.tsx : 16-35 | `NodeEditorView` | 3 | `web/node_editor` |
| node-editor-view.tsx : 39-60 | `Renaming` | 3 | `web/node_editor`; it sends through `renamed` *(KG shared)*, because `NodeKind.whole` hides the generated Rename (`offeredBeside`) |
| node-editor-view.tsx : 63-87 | `ChildAdding` | 4 | `NodeAddView`, `NameInput`, `added`, `childAddings` *(KG shared)*, which it already calls |
| node-editor-pane.tsx : 13-40 | `NodeEditorPane` | page | `panel/apps/node_editor/` |
| story-ui/story-ui-pane.tsx : 1-35 | `StoryUiPane` | page | `panel/apps/story_ui/` |

---

## Counts (rows of the file-by-file tables)

| Group | Rows | Distinct gaps or places |
|---|---|---|
| 1 base | 42 | 14 gaps, B1-B14 |
| 1P Stories Python, generated | 7 | 5, P1-P5 |
| 2 Stories hand-written sub-type | 4 | 3, S1-S3 |
| 3 app presentation (`web/<app>/`) | 46 | Story UI 29, KG 6, FE 6, CV 3, Node Editor 2 |
| 4 deleted, already done by generated/base/*KG shared* | 42 | |
| page (layer 7, not node code) | 16 | |

## Logic written more than once across apps

| # | Logic | Copies | Held once in |
|---|---|---|---|
| D1 | Tree row drawing | KG `TreeNode`; FE `GraphRowLineView`, `GraphEntryView` | Group 3: one row in `web/knowledge_graph`, used by the File Explorer |
| D2 | Tree reading | KG `GraphLoad`/`ExplorerFilter`; FE `FilesGraph`; Story UI scenarios files | B1 |
| D3 | Following changes | KG `GraphChangesFollowed`; Story UI 2 s poll; FE `follow`; CV `followSent` | B2 |
| D4 | Open state | KG `OpenEntries`; Story UI expanded and folds; FE `openNodes`, own useState; CV `togglePart` | B3 |
| D5 | Path after an edit | Story UI client; CV `nodeChanged` | B4 |
| D6 | Progress polling | Story UI 1 s; KG 400 ms; FE 400 ms | Group 4: `ProgressViewGenerated` |
| D7 | Reading the `graph.batch` answer | Story UI client; FE `removed` | Group 4: `batchSent`, `changedOf` *(KG shared)* |
| D8 | Rename, add, remove controls | Story UI; Node Editor | Group 4: `NodeNameView`, `NameInput`, `NodeAddView`, `NodeRemoveView` *(KG shared)*; the drawing over them is group 3 |
| D9 | Rules shown | FE; CV; KG | B12 |
| D10 | Chosen nodes | CV; FE | B11 |

## Move order — the apps keep opening after each move

1. **Folders.** The other robot moves the generated code, the base and the *KG shared* files; the apps' imports follow in
   the same change. Create `cdd_guidance/practices/stories/web/` with `story_ui/`, `knowledge_graph/`, `file_explorer/`,
   `content_viewer/`, `node_editor/`. Open every app.
2. **Group 4 deletions that stand alone**, app by app: progress → `ProgressViewGenerated` (Story UI, KG, FE); failure band
   → the panel's error icon; `CatchingUpView`/`MapSavingView` → `SavingView`; `LANE_KINDS`, `addEdit`, `MOVED_AS`,
   `canMoveUnder` → `NodeKind`; add, rename and remove controls → *KG shared* views; `OpeningNode`, `sentAndShown`,
   `readToEdit` → `NodeView`. Open each app after its own.
3. **Group 3 to `web/<app>/`**: Story UI views as sub-types of the generated Stories views (`operations` overrides); KG tree
   drawing, used by the File Explorer's graph list (D1); Content Viewer and Node Editor drawing. Pages to `panel/apps/<app>/`.
4. **Group 2** into `stories/web/stories-node-view.tsx` and `stories-node-view-parts.tsx`: S1 drawings, S2, S3.
5. **Group 1 base, one gap at a time, the riskiest first**: B1 tree reader with B14, then B2 follower, B3 open nodes (needs
   the Python view-state object), B10 one sending per page with B4 place after an edit, B11 chosen nodes, B12 rules shown,
   B13 node source, then B5, B6, B7, B8, B9 (B7-B9 need the Python base node first). Each lands in the template, is
   installed, and the copies in every app that held it are deleted in the same change; open every app it touched.
6. **Group 1P** in the Stories Python, installed, and the Story UI's copies deleted.
7. **Last, the Story UI client** (`story-map-client.ts`), which shrinks to nothing once B4-B8 and group 4 are in.

## The five biggest pieces of logic in an app today

1. `StoryMapClient` — `story-map-client.ts`, about 600 lines: batch answers, read numbering, place after an edit, add then
   place, two-move drop, refused text (B4-B8, group 4).
2. The Knowledge Graph's tree reading and following — `explorer-filter.ts` (399), `graph-changes.ts` (155), `graph-load.ts`
   (65), `OpenEntries`: about 620 lines (B1-B3, B14).
3. `ChosenNodes` — `shared/files/chosen-nodes.ts` (445): chosen nodes per pane, source reads, place after an edit, 2 s
   re-read (B2, B4, B10-B13).
4. The Story UI's reading, edit and view-state hooks — `story-map-views.tsx` 115-297, 858-934, 1094-1326, with
   `story-map-shown-edits.ts` (196) and `story-map-node-reading.ts` (163) (B2, B3, B5, P1-P5, S1-S2).
5. `FilesGraph` — `shared/files/files-graph.ts` (288) with `files-state.ts`: a third tree reader, open state, rules shown
   (B1-B3, B11-B13).
