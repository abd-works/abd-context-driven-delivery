# cdd_guidance/practices/stories

*Stories* is the practice; *StoriesReading* is its part in the knowledge graph, and *StoryTree* is the story map as the graph holds it. A *StoryMap* holds *Epic* and *Story* objects (and their scenarios and steps), and the diagram format extends them as *DiagramStoryMap*, *DiagramEpic*, and *DiagramStory*. The whole model of this module, internals included, is `cdd_guidance/practices/stories/model/.context/story-model.md`; that document is canonical, and this section shows only the classes other modules use.

- **Purpose:** Keep one Epic, Story, Scenario hierarchy that discovery, specification, and tests all read, so scope and behaviour stay traceable from the map to the code.
- **Seam (terms):** Stories, StoriesReading, StoryTree, TestRuns, StoryMap, Epic, Story, DiagramStoryMap, DiagramEpic, DiagramStory
- **Dependencies (one-way):** harness/annotations, harness/agent_tools, harness/markdown, harness/guidance, harness/graph, cdd_guidance/practices/sketch_document, cdd_guidance/practices/clean_engineering, cdd_guidance/practices/ddd (StoriesReading reads DDD's reading beside its own; DDD imports nothing of Stories)

## Stories : PracticeGuidance

The Stories practice: story map, scenarios, and acceptance tests.

+ Stories(fidelity: str = 'story_map', format: str | None = None, story_test_folder: str | None = None)
------
+ story_test_folder: str | None
+ formats_type: type
	// StoriesFormats
+ reading_type: type
	// StoriesReading
----
+ story_files(project: Path, on_file = None): ProjectStoryFiles
	// the Stories files of a project, read in their formats' classes: what the practice's reading reads the graph's story map with, a story test's scenarios going on the map's Story of the same name, a test with no map listed reading the map in its own folder or the nearest one above it. No view reads them: each takes its map from the graph (StoriesReading)
+ reads_file_at(fidelity: str | None): StoryExampleFiles
	// the story map examples alone at the story map; no whole-map example at the story map or at no fidelity
---<<creates>>--> StoryMap
---<<reads the graph with>>--> StoriesReading
---<<registers with>>--> StoryNode

## StoriesReading : PracticeReading

How Stories takes part in the graph: it reads the story tests under its root, or the story maps there when there are none, writes the story map onto its graph, and links each step to the Clean Engineering operations it calls; it reads after Clean Engineering.

------
+ reads_after: tuple[type[PracticeGuidance], ...]
+ root: Path
+ << composition >> story_tree: StoryTree
+ << composition >> maps_as_read: MapsAsRead
	// the map an edit to each Stories file writes back, the file read by itself in its format's classes, keeping the lines the graph keeps no node for; the Story UI's save asks for it (OpenedStoryMap)
+ object_model: PracticeReading | None
	// Clean Engineering's reading, from the same graph
+ domain_model: PracticeReading | None
	// DDD's reading, from the same graph
+ on_demand_types: frozenset[str]
	// TestRun and TestResult: read only when a view asks, never by a load or a save
----
+ read_working_copy(): None
+ read_on_demand(node_type: str): None
	// reads the stories' test runs and their results (TestRuns)
---<<loads>>--> StoryMap
---<<finds a reading with>>--> CleanEngineering
---<<finds a reading with>>--> Ddd
---<<creates>>--> StoryTree
---<<reads on demand with>>--> TestRuns

## TestRuns

The end-to-end test runs of the stories (`stories/model/test_runs.py`), read into the graph only when a view asks, such as the e2e walk report: each run a *TestRun* node holding a *TestResult* node for each step it recorded, each result linked `tested` to the step it ran and carrying its screen. The whole class is in `model/.context/story-model.md`.

+ TestRuns(reading: StoriesReading)
----
+ read(): list[Node]

## StoryTree

The story map as the graph holds it (`stories/model/story_tree.py`): each epic's sub-epics and stories, each story's scenarios, each scenario's steps, and the one definition of the step and epic node types (`STEP_TYPES`, `EPIC_TYPES`, `LINKED_TYPES`, `STORY_MAP_TYPES`) and of a node's key (`KEY_SEPARATOR`), and the type of a story's example (`EXAMPLE_TYPE`). UX asks it rather than keeping copies; the Validate action asks each checked practice's node types (`PracticeNodeTypes.scope_types`, Stories' *StoryNodeTypes*) which types a session's stories scope.

+ StoryTree(stories: PracticeReading)
------
+ stories: PracticeReading
----
+ StoryTree.of_graph(graph): StoryTree | None
+ epic_of(node): Node | None
+ sub_epics(epic): list
+ stories_under(epic): list
+ scenarios(story): list
+ steps(scenario): list
+ every_step(): list
+ examples(): list
+ examples_by_file(): dict[str, list]
+ scenario_of(step): Node | None
+ story_of(node): Node | None
+ background_steps(story): list
+ area_of(node): Node
+ step_text(step), step_phase(step), step_body(step): str
+ StoryTree.key_of(node): str
+ nodes_keyed(kind, key): list
+ written_nodes(): WrittenStoryNodes
	// the nodes by the file each was read from, for a run of links that each name a file and a heading

## WrittenStoryNodes

+ WrittenStoryNodes(tree: StoryTree)
----
+ node_written_at(kind, target, key, written_in): Node | None

## StoryMap : StoryNode

One story map: its epics and increments, and the files it was read from (*StorySources*, one *StorySource* each).

+ StoryMap(source: StoryMap | Graph | None = None, graph: Graph | None = None)
------
+ << composition >> epics: list[Epic]
	// numbered in the order they stand: an epic appended takes the next number
+ increments: list[Increment]
+ unplaced_stories: list[Story]
	// the stories a scenarios file specifies that this map does not hold; each is recorded with its scenarios under no epic, so the rule scenarios-name-a-story-on-the-map reports it
+ sources: StorySources
	// each file the map was read from: its path and text, and the imports, exports, examples and evidence it declares
+ links: StoryMapLinks | None
+ << composition >> descendants: Descendants
	// every epic and story under the map, the stories a thin slice names, and the node a path names
+ << composition >> test_scenarios: StoryTestScenarios
	// take(stories, file), add(stories, file), drop(): the scenarios its stories take from the story tests that specify them
+ opened: OpenedStoryMap | UnopenedStoryMap
	// where it was opened in a session; save() writes it back after every edit
----
+ copy_of(source: StoryMap): StoryMap
+ record(practice, on_node: Callable[[str], None] | None = None): None
	// an example's facts are looked up only in sources, the files the story map was read from
+ clone(): StoryMap
---<<keeps>>--> Epic
---<<reads its files from>>--> StorySources
---<<records through>>--> StoryRecording

## Epic : StoryNode

An epic; a nested epic is an epic whose parent is an epic.

+ Epic(name: str | Epic, sequential_order: int = 0, story_class: type | None = None)
------
+ epics: list[Epic]
+ << composition >> stories: list[Story]
+ has_epics: bool
+ is_sub_epic: bool
+ top_epic: Epic
+ depth: int
+ << composition >> descendants: Descendants
	// every epic and story under it, and place_in(file)
----
+ leaf_epics(): list[Epic]
+ record(recording: StoryRecording, parent): None
+ clone(): Epic
+ load_map_facts(): None
---<<keeps>>--> Story

## Story : StoryNode

One story under an epic, with its scenarios.

+ Story(name: str | Story, sequential_order: int = 0, story_type: StoryType = StoryType.USER)
------
+ story_type: StoryType
+ actors: list[str]
+ domain_terms: list[str]
+ backgrounds: list[Background]
+ << composition >> scenarios: list[Scenario]
+ code_key: tuple
+ top_epic: Epic | None
----
+ load_map_facts(): None
+ record(recording: StoryRecording, parent): None
+ clone(): Story

## DiagramStoryMap : StoryMap

Story map whose epics and stories are the diagram types.

------
+ max_sub_epic_depth: int
+ actor_y: int
+ sub_epic_top: int
+ story_floor: int
+ story_y: int
----
+ sub_epic_y(depth: int): int
+ bar_y(top: int, depth: int): int
+ line_y(floor: int, top: int, max_sub_epic_depth: int): int
---<<makes its epics as>>--> DiagramEpic
---<<makes its stories as>>--> DiagramStory

## DiagramEpic : Epic, DiagramStoryNode

An epic as the story map diagram draws it.

------
----

## DiagramStory : Story, DiagramStoryNode

A story as the story map diagram draws it.

------
----

---

## Stories Client (Increment 3)

The Stories practice's web package, `web/`, a peer of `model/`. The installer writes each Stories node's generated client and views into `web/generated/` on every install, and nobody edits them. Beside them, written by hand and kept, are the one sub-type of the base every Stories node is managed with (`web/*.ts`) and each app's presentation of Stories nodes (`web/<app>/`). The apps are folders of `panel/apps/`, each holding only its page and where its panes sit; no app keeps a model or state of the map of its own. Rules: `cdd_guidance/patterns/cdd_architecture` (`logic-is-sub-typed-once`, `app-holds-page-and-layout-only`, `app-imports-the-presentation`).

### **StoryEditorApp** <<application>>

The *StoryEditorApp* is the Story Editor's composition root, moved from `stories/app` to `client/story_editor/`, and from there to the panel's apps, `panel/apps/story_ui/` (2026-12-18). The StoryEditorApp makes the *CddConnection*, builds the generated clients of the StoryMap, its Pane, the Session and the Graph, and mounts the *StoryEditorView* in its pane. *StoryMapApi* goes: calls, retries and a server that is down are the CddConnection's and the failure band's, as in every pane.

+ StoryEditorApp(connection: CddConnection)
------
+ << composition >> view: StoryEditorView

### **StoryEditorView**

The *StoryEditorView* draws the story map down the epic tree, from the StoryMap's generated client as the last call answered (`useStoryMap`). The StoryEditorView keeps no model of the map beside the data Python sends: the views read the map as last answered, with each edit still saving drawn on it (*StoryMapClient.shown*, a *StoryMapData*), through plain functions: the epics a ticket's scope shows, the increment delivering a story and the keywords a step may take in `stories-on-the-map.ts` (`epicsShown`, `incrementOf`, `isOtherKeyword`), and the lanes a top epic's stories are drawn in and a scenario's example columns in the presentation's `story_ui/lanes.ts` (`lanes`, `exampleColumns`), so no node class of the page's own stands beside the generated data. A node being named in place is the page's own until its name is typed: the canvas draws it under the path `being-named` and sends its add once the name is typed, or the kind's new name when none is. Scope to a ticket is the GuidanceSelection and the Graph's filter. A card a person selects goes to the Pane's select, so as the parent it moves the other panes, and nothing is sent to the chat to open a file.

How the map is laid out on the page is the page's own state, kept in the page and never a field of the StoryMap (the person, 2026-12-16: "that belongs there"): the map or increments view, whether scenarios show, Hug Titles, the story width and each column's width, and the Executive or Engineering theme. None of it changes the story map's files, and no other view or the agent reads it. The theme is kept in the browser's storage under one key, so it survives a reload; the rest lasts as long as the page.

Which lanes and increments are folded and which cards are open are kept by the session (the person, 2026-12-18: "folds have to go to server so that can be saved across browser sessions"), as the open nodes of two pages: story-ui for the cards open and story-ui-lanes for the lanes and increments folded, its closed nodes, since an epic is both a card and a lane. The map's own read names both pages (`StoryMap.open_in_session(pages=...)`, answered as `pages_open_nodes`), so opening the page makes no call more, and the page sends what the person opened and folded once they pause (`session.graph_nodes_shown`), through the base's `PageOpenNodes`. The folds survive a reload, another browser and a server restart, and follow a node through renames and moves. A map read by its file names no page, so its folds last as long as the page; so does the Unassigned band's, which is no node. The folds an earlier Story UI kept in the browser are sent to the session once, on the first read that holds none, then removed from the browser.

Each card's controls are built on the Stories practice's generated base node view (*StoriesNodeViewGenerated* over the base *NodeView*): the story's actor, name, description and Delete, an epic's or a sub-epic's lane name, description and Delete, an increment's name and Delete, a scenario's name and Delete, a step's keyword, text and Delete, and an example's cells and Delete. What the person enters there reaches the page's one catch (*EntriesCaughtBy*) as from every node view, and is sent through the sending the canvas lends every node view (*EditsSentThrough*), the map's *EnteredEdits*, which draws the entry at once on the map the node is on (each node view is given its node on its map, *onMap*, since a story's scenarios file has a map of its own) and saves it, saying Saving, Saved or why not as every view does. Every rename, description, actor, keyword, example cell and removal entered there is sent through `graph.batch` with the kind's generated edits (*StoryMapClient.saved*, such as `StoryEdits.rename`), as the Knowledge Graph sends one, and stays drawn once the graph answers, since `graph.batch` answers no map; a rename's answer names the node's new path (`changed`), so the next edit follows it there. A read of the map that answers the map shown already is not drawn again but is over, so it holds no edit answered since it started; a read that does not hold an edit answered before it started is drawn, so the page shows what the file holds. An entry the story map's tools refuse has its drawing taken back, but the field it was typed in keeps showing what the person typed, kept by the base node view it was entered in (*NodeEdited.refused*, read by each field's view) until it saves, Retry saves it or the person dismisses the failure, which lets every node view's kept words go together (*RefusedEntries*, lent to the canvas through *RefusedEntriesKeptBy*), so a refusal never throws their words away; the fields stay uncontrolled, keyed by what they show. An add, whether of an epic, a sub-epic, a story, a scenario, a step, an And step or an increment, is sent through `graph.batch` with the parent's generated edits (such as `EpicEdits.newStory`), as the Knowledge Graph sends one: the node is drawn where it was added at once, and once the graph answers it is drawn at the path the answer's `made` names; an edit made on it meanwhile is sent after the add and goes out under that path. An epic, a sub-epic, a story, a scenario or an increment added ahead of another node names that node in its add (`before`), which the base gives every add of a child (*ChildMade*, ``DeclaredTools.placed_add``), so it is one edit and one write; a step or an And step is added last, since the step before a new step's place decides whether it is chained onto it as an And, and its add takes no place. A story added in an increment's lane is given to that increment in one more batch, an edit of its own drawn with the add from the start. When that giving is refused, the add stays: the story is shown in no increment, where the file holds it, the map is read again, and the page says it was added and why the giving failed (*AddedButNotPlaced*), whose Retry sends only the giving again, never the add. A node added under a parent, or placed by a node, whose own add was refused names that refusal, and no giving names a node that was never added. A move or a drag, whether a node dropped before another (*moveBefore*, *moveInto*, *StoryMapClient.reorder*), an epic or a sub-epic dropped inside another (*moveUnder*), or a story given to an increment or taken out of one (*deliver*, *stopDelivering*), is sent through `graph.batch` too, with the node's own generated edits (such as `StoryEdits.moveBefore`, `EpicEdits.moveUnder`, `IncrementEdits.addStory`), as the Knowledge Graph moves a node (*StoryMapClient.moved*): drawn where it was dropped at once and kept drawn once the graph answers, since `graph.batch` answers no map. A move to another parent gives the node another path, which the answer's `changed` names: the node and every node under it are drawn there, and every edit made on it from then on, those still waiting to be sent among them, names it there (*madeAs*). A drop last in a list is the node's move before the last node, then that node's move back before it, sent once the first has answered and naming the node where the first put it. A move the graph refuses is said on the page with Retry, which moves it again (*MoveRefused*), and a move whose file waits in the change log, as one changed by hand does, reads the map again so its format's chip in the guidance panel says so. Which nodes still save, read through *isSaving* to outline a card or lane, is kept by the shared sending (*PageSending.savingOn*, `harness/graph/drawn-edits.ts`) while their edits save, each by where the graph names the node now, so a node renamed or moved while its edit saves still shows it saving; the page keeps no list of its own. The board's server mounts only the graph's batch route for the Story UI.

- **Drawing the Map.** The StoryEditorView draws each epic lane and story card from the generated clients, opened by its Pane.
- **Editing the Map.** The StoryEditorView edits a node only through its generated controls, each calling the node's tool, and offers Add Child To, rename and remove on each entry of the hierarchy.

+ StoryEditorView(storyMap: StoryMapClientGenerated, pane: PaneClientGenerated)
------

// Drawing the Map
+ << association >> storyMap: StoryMapClientGenerated
+ << association >> pane: PaneClientGenerated
+ << composition >> stories: list[StoryEditorStoryView]
+ select(path: SelectionPath): void
	-> [Pane](../../../../harness/panes/.context/panes-model.md#pane).select

// Editing the Map
+ addChild(node: ModelNodeClientGenerated, nodeType: string, name: string): void
	-> [ModelNode](../../../../harness/graph/.context/graph-model.md#modelnode--node).add_child

### **IncrementTreeView**

The *IncrementTreeView* is the Story Editor's second view, down the increment tree: the thin slice, its increments, their stories, and their scenarios while the Specification stage is selected. It takes the increments half of today's story map views, and the page's map or increments toggle goes. It draws its Pane's trees and selects through its Pane, as every pane does.

+ IncrementTreeView(storyMap: StoryMapClientGenerated, pane: PaneClientGenerated)
------
+ << association >> pane: PaneClientGenerated
+ trees(): NodeTree[]
	-> [Pane](../../../../harness/panes/.context/panes-model.md#pane).trees

### **StoryEditorStoryView**

The *StoryEditorStoryView* is a story card on the map, kept source built from *StoryViewGenerated*'s field and control parts, and composing *NodeCommentsView*, so a card takes comments. Epic lanes, increment labels, scenarios, steps and examples are drawn by views of the same shape.

+ StoryEditorStoryView(story: StoryClientGenerated)
------
+ << association >> story: StoryClientGenerated

### **StoryExplorerApp** <<application>>

The *StoryExplorerApp* is the Story Explorer's composition root, in `client/story_explorer/`: its own pane, taken out of the design canvas's built-in explorer. It builds the generated clients of the StoryMap, its Pane, the Session and the Graph, and mounts the *StoryExplorerView*. It links to the UX Mockup pane as any pane does, by parent and child sync.

+ StoryExplorerApp(connection: CddConnection)
------
+ << composition >> view: StoryExplorerView

### **StoryExplorerView**

The *StoryExplorerView* draws the story hierarchy as its Pane's trees, and selects and follows through its Pane; the canvas's hash and localStorage sync go. It draws no class boxes: a step's term selects its class, and the Class Explorer, synced, opens it.

+ StoryExplorerView(storyMap: StoryMapClientGenerated, pane: PaneClientGenerated)
------
+ << association >> pane: PaneClientGenerated
+ select(path: SelectionPath): void
	-> [Pane](../../../../harness/panes/.context/panes-model.md#pane).select
+ follow(): void
	-> [Pane](../../../../harness/panes/.context/panes-model.md#pane).follow
