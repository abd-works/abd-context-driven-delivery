# Story model

*StoryMap* is one story map: epics, the sub-epics nested under them, the stories in each, and the increments that slice them, then each story's backgrounds and scenarios down to steps and examples. A nested epic is an epic whose parent is an epic. An increment is a thin slice: a name, an outcome, slicing notes, a decision, and the stories in that slice. Every node is a graph node (*ModelNode*), so a loaded model is also the stories practice's part of the knowledge graph.

Each format is a *StoryMap* subclass with its own node subclasses, listed by `Stories` under `formats`: sketch, markdown, json, drawio, miro, python, typescript, javascript. A format's `copy_of(source)` copies any model into the format's node classes, starting from the format's `blank()` map, so the copy keeps the format's own settings (it is asked of a map, not its class, because a code format copies with its own `tests_root`; a UX map's `copy_of` is asked the same way); each epic, story, scenario, and background copied makes its parts as its class's `story_class`, `scenario_class`, `background_class`, and `step_class`. A `clone()` keeps each part's own class instead. Both read the node's one field list, `_copy_fields`. Every format meets the one format contract (*FormatAdapter*, harness/guidance), which *StoryMap* extends: `parse(text, file)` reads text in that format, `read_file(path, project, on_file)` opens a file of it, each node naming the file (`placed_in`), `opened_from(path, project)` is the map an edit to the file writes back, `with_scenarios_of(path, project, files)` is the map a refresh reading some stories' files again places them on, a markdown map giving its stories the scenarios of those files alone, and `render(canonical, written)` writes a model out onto the file as it is now (*Written*). *StoryMapFiles* (`story_map_files.py`) is the one place that knows a story map's file name and a story's own file name, and finds the story map in or above a folder (`nearest`), the story map saved as JSON in it (`story_graph`, read by `JsonStoryMap.read_file`), the markdown maps below it (`markdown_below`), and the files scenarios are written in (`scenario_files_below`), entering each folder's `.context` and no folder a working-copy scan never enters (`skips_folder`). The Stories practice names itself on *StoryNode* (`StoryNode.practice_class = Stories`), so the model never imports its practice. Markdown, JSON, and the code formats carry scenarios, steps, and examples; the diagram formats (drawio, miro) stop at stories and still read increments. The Claude Design story canvas, which shows the stories on their screens, is a *DiagramStoryMap* the UX practice draws (`practices/ux/model/claude_design/story_canvas.py`).

```
story_map = Stories().story_files(folder).story_map_in(folder)     # story-map.md (or .json), increments, scenarios
drawio = DrawIOStoryMap().render(story_map)
```

# practices/stories/model

- **Purpose:** Keep stakeholder behaviour as one story model — epics, stories, and increments, then scenarios and steps — so a markdown file, a diagram, and a test file stay the same hierarchy every later fidelity reads.
- **Seam (terms):** StoryNode, StoryMap, Epic, Increment, Story, StoryType, Background, Scenario, Step, StepType, Example, Examples, and one StoryMap subclass per format; where a node sits is the graph's *Source*
- **Dependencies (one-way):** harness/graph (*ModelNode*, *Graph*), harness/annotations (*Name*), practices/clean_engineering/model (*CodeBody*, *CodeLanguage*, *WrittenBlock*, *CallGraphEntry*), practices/sketch_document (*SketchOutline*), harness/guidance (*SketchLens*)

These dependencies are owned by the modules named; this model only uses them. Each node writes itself onto the stories practice graph (`StoryMap.record`, through a *StoryRecording*); cross-practice links from steps and examples to Clean Engineering nodes are recorded there.

## StoryNode : ModelNode

Every epic, increment, story, background, scenario, step, and example. It keeps the facts story-map graph rules read (*NameFacts*) as its own facts, which the graph saves with it.

Each of its edits, `rename`, `edit_description`, `move_before`, `moved_to_end_of` and `remove`, is a tool (`@mcp`, `@agent_tool`) that names the node by its file and identity, built on ModelNode's edit of the same name. It answers the story map as the graph now holds it, with no file rendered or read back and no rule run. A story map is saved as plain text (`plain_name`), as every format reads it back.

+ StoryNode(name: str, sequential_order: int, graph: Graph | None = None)
------
+ name: str
+ sequential_order: int
+ estimate: str
	// shaping size, such as "approx 2-3 more stories"; meaningful on an epic
+ written: WrittenBlock | None
	// how this node was written in code: a sub-epic file, a story, a background, or a scenario. None outside code
+ setup: CodeBody
	// the code inside a story or scenario that is not a background, scenario, or step
----
+ load_map_facts(): None
	// keeps its NameFacts as its own facts: each kind of node sizes its children and judges its name, an epic against the band of its layer, a story by its scenarios, a scenario by its steps
- _name_facts(): NameFacts
	// what its name and file say
+ take_code_from(source: StoryNode): None
	// keeps written and setup when the node is copied into another format or cloned
+ copy_of(source: StoryNode): StoryNode
	// class operation: source made as this class, each of its parts made as the class this class holds that part as; how a map is copied into another format
+ clone(): StoryNode
	// a copy of this node as its own class, each of its parts a clone keeping its own class, so a markdown story under a plain epic stays a markdown story
- _copy_fields(original: StoryNode, copy_part: CopyPart): None
	// the one list of a node's fields that copy_of and clone share; copy_part makes each part
+ rename(name: str): StoryMap
	-> ModelNode.rename(plain_name(name))
+ edit_description(description: str): StoryMap
	-> ModelNode.change("description_text", description)
+ move_before(other: StoryNode): StoryMap
	// refused (StoryMapEditRefused) when other is of another type, or under this node
	-> ModelNode.move_before(other)
+ moved_to_end_of(parent: Epic): StoryMap
	// this epic or story the last of its kind under parent; refused when parent is no epic, or is under it
+ path_moved_to(edit: str, arguments: Mapping[str, Any]): str | None
	// as PersistentNode's, once a move under the top of the map (the Story Map) is refused saying where to drop it, before the base node reads the top's empty path as no parent
	-> PersistentNode.path_moved_to(edit, arguments)
+ remove(): StoryMap
	// refused when it is the story map itself
	-> ModelNode.remove()
---<<edits through>>--> ModelNode

## NameFacts

What a story node's name, file and children say about it, as the story map's rules read them. The node keeps its facts as its own, so the graph saves them with it.

+ NameFacts(name: str, file: str)
------
+ opening_token, opening_class: str
	// the first word of the name and its class: a verb, a generic verb, an actor noun, a gerund, a nominalisation, a single word, unlisted
+ artifact_name: str
+ camel_case_path: bool
+ child_count: int
+ child_label, child_target, child_band: str
	// child_band is "error" when the count is past the band of the node's layer; a node of no layer holds no band
+ generic_handler, near_duplicate: bool
+ shared_verb: str
+ opens_with_generic_handler: bool
+ facts: dict[str, str | int | bool]
	// the eleven facts by the names the rules read
----
+ count(children: int, band: ChildBand | None = None, label: str = "children"): None
	// counts the children against band, the band of the node's layer
+ judge(generic_handler: bool = False, near_duplicate: bool = False, shared_verb: str = ""): None
	// keeps what the node judges from its name and its place in the map

## StoryMap : StoryNode

+ StoryMap(graph: Graph | None = None)
------
+ epics: list[Epic]
	// composition — an epic has no model outside this story model; numbered in the order they stand (*NumberedChildren*), so one appended takes the next number
+ increments: list[Increment]
	// composition — an increment has no model outside this story model; numbered the same way
+ examples: Examples
	// examples shared by the whole map
+ epic_class: type
+ increment_class: type
+ story_class: type
	// its epic class's story_class
----
+ sources: StorySources
	// each file the map was read from (a StorySource: its path and text, and the imports, exports, examples and evidence it declares)
+ links: StoryMapLinks | None
	// where each node links in the folder a render placed the map in
+ descendants: Descendants
	// part: every epic and story under the map, the stories a thin slice names, the node a path names
+ test_scenarios: StoryTestScenarios
	// part: the scenarios its stories take from the story tests that specify them
+ opened: OpenedStoryMap | UnopenedStoryMap
	// where it was opened in a session, which saves it after every edit (`save`); nowhere for a map read any other way
+ record(practice, on_node: Callable | None = None): None
	// each epic, story, background, scenario, step, and example adds itself to the stories practice
+ blank(): StoryMap
	// a map of this format holding nothing, with this map's settings; a code map keeps its tests root, a Claude Design canvas its setup
+ copy_of(source: StoryMap): StoryMap
	// asked of a map: source copied into this format's node classes, each epic as epic_class and each increment as increment_class, delivering the copies of its stories
+ clone(): StoryMap
	// from blank(), each epic and increment a clone keeping its own class

## Descendants

The epics and stories under an epic or a story map, at any depth, in map order.

+ Descendants(holder: Epic | StoryMap)
------
----
+ epics(): list[Epic]
	// every epic nested under its holder, each before its own children
+ stories(): list[Story]
	// every story its holder and its nested epics hold
+ stories_named(names: list[str]): list[Story]
	// its stories names name, in that order: how an increment read from a thin slice finds its stories
+ stories_by_name(): dict[str, Story]
+ place_in(file: str): None
	// names file on every epic and story that names no file yet
+ node_at(path: str): StoryNode
	// the node a tool's path names below its holder; StoryNodeNotFound for one it does not hold

## StoryTestScenarios

The scenarios a story map's stories take from the story tests that specify them: every Story of a story test's story's name takes them.

+ StoryTestScenarios(story_map: StoryMap)
------
----
+ take(stories: list[Story], file: str): None
	// in place of the scenarios and backgrounds each Story holds
+ add(stories: list[Story], file: str): None
	// after the ones each Story holds
+ drop(): None

## OpenedStoryMap / UnopenedStoryMap

Where a story map was opened in a session: its file, the session's stories, and `shown()`, the map loaded on the session's knowledge graph for its file, a wrapper over the graph's nodes, which the tools edit (`StoryMap.load` answers it, reading no file). It decides nothing about how an edit is saved: each node writes its own lines (*ModelNode* edits). *UnopenedStoryMap* is a map read any other way: no file, no stories, shown as it was read, and every edit refused with StoryMapEditRefused.

Being replaced (card d18804959547, `.sessions/graph-fixes/story-ui-edit-strategy.md`): today `save()` and its `save_*` variants render the whole map over its files (*StoryMapAsRead*), read them back with every related file, run the rules, and refuse the edit when the graph does not read it back. Each edit kind moves onto its node in turn, and `save()` and *NodeChanges* go once the last has. *MovedLines* is gone: move, removal, addition, rename, description, move under an epic and every increment edit but rename, addition and removal write only their own lines and *MovedInGraph* takes them in place.

## StoryMapAsRead

The map a Stories file was read as, in its format's classes, made to say what the map the knowledge graph built of the file says once edited: each edited part is matched to the part read as it by identity, else name, else its place among the parts the edit renamed; a matched part takes what the edited one says and keeps its read lines (a scenarios document's lines, an outline's, a thin slice's increments), an unmatched one is copied in, and a read part the edited map no longer holds is dropped.

## MovedInGraph (moved_in_graph.py)

An edit to a Stories file made on what the knowledge graph holds of it, once the node's own lines were written: a move, a removal, an addition, a rename, a description, an example's row, and an increment's stories, description or place, each taken in place without reading the map's files again. What a read of the file would give a node it asks *FileAsItReads*; calling a node by a new name it asks *NodeNames*.

## FileAsItReads (moved_in_graph.py)

A Stories file as it reads now, by itself, once an edit wrote its lines: the story map its read makes (`story_map`), the part of it at the path the knowledge graph holds that part at once read (`part_at`, `path_of`, below a story of a scenarios file after the story's path), and the example at a node's place in its scenario's table (`example_at`). Split from *MovedInGraph*.

## NodeNames (moved_in_graph.py)

Calls a story map node of the knowledge graph by a new name, under the graph id that name gives it (`call`), and says whether another node already holds that id (`taken`). Split from *MovedInGraph*.

## StoryFolderMoved (story_folder_moved.py)

Every file of the folder under `story_tests` that the old path of an epic, a sub-epic or a story names, moved to the folder its path names now, so the folder still gives each file its path. Each relative link and import a moved file writes reaches what it reached. Refused (*StoryFileInTheWay*) before any file moves when one is at its new place with other text. `OpenedStoryMap` has the knowledge graph take the move in place (*StoryFilesMovedInGraph*).

+ StoryFolderMoved(story_tests: Path, old_path: str, new_path: str, texts: FileTexts)
------
+ links_rewritten: dict[Path, dict[str, str]]
----
+ moved(): list[tuple[Path, Path]]
	// each file's old and new place; none once the move was made
+ refuse_files_in_the_way(): None

## FilesMoved (links_led.py)

Story files an edit gave another place, for the links other files write to them. A rename or a move of an epic, a sub-epic or a story has each markdown file of the project that links what it moved link it where it is now (`links_led`), the story map, other scenarios files and documents no practice reads alike, and the knowledge graph take each rewrite in place (*StoryLinksMovedInGraph*). Only the files whose text names what moved are opened. A link a move made earlier left behind is led there by the next.

+ FilesMoved(old: Path, new: Path)
	// a file, or the folder of them
------
+ named: str
	// the text every document that links one of them holds
----
+ place_now(reached: Path, anchor: str): tuple[Path, str] | None
	// where a link to the file reached leads now; none when it did not move

## HeadingsMoved (links_led.py)

Headings of a file that a rename gave other words, or that a section moved to another file took along: what *FilesMoved* is for whole files, for the links that name a heading.

+ HeadingsMoved(file: Path, now: Path, anchors: dict[str, str])
------
+ named: str
----
+ place_now(reached: Path, anchor: str): tuple[Path, str] | None

## GraphStoryMap

Being replaced as the map a tool edits (card d18804959547): it makes a detached copy of each epic and story, which a tool's edit cannot reach the graph through. The map a tool edits is loaded on the graph instead, each node the graph's own, of the classes of the format its file is written in; GraphStoryMap stays for what only reads, such as a render.

The story map Stories files hold, made from the knowledge graph's Stories nodes rather than by reading the files again: what the Story UI is sent, and what every render of Stories files draws (*StoriesFormats.drawn_for*): a render into a format that draws links, of story tests in code, of scenarios files to code, and of a thin slice to a drawing. Each node sits at the path a read of one file by itself gives it, so an edit made on it names the node shown. Each epic and story carries its links (*GraphStoryLinks*), its actors and an epic its estimate.

+ GraphStoryMap(tree: StoryTree, paths: list[Path], project: Path)
	// the files, or the folders whose files, the map is made of
------
----
+ story_map(): StoryMap
	// The story map the files hold, made from the graph's nodes; it holds no epic when the graph holds no node of them. Each story names its scenarios files: those the graph read its nodes from, and, on a graph opened by names, the markdown scenarios files of its own folder and its sub-epic's folder the graph has not read yet, found by listing those folders and reading none of them (StoryFilesBehind.scenarios_files_not_read), so the Story UI reads them when the story is opened.
+ on_their_map(): StoryMap
	// the stories the files write, each under every epic above it up to the map's own epics, as a render from story tests in code or of scenarios files to code draws them, naming each story test's folders for its epic and sub-epic

## GraphStoryParts

The parts of a story map a view of the knowledge graph's Stories nodes shows, made in one format's classes, each saying what its own node's facts say, and the node each was made from. *GraphStoryMap* and the UX practice's *StoryCanvasGraph* both make their scenarios, backgrounds, steps and example rows here, so a part shown in the Story UI and drawn on the canvas is made one way.

+ GraphStoryParts(tree: StoryTree, story_class: type = Story)
	// story_class names the scenario and background classes, and theirs the step classes
------
----
+ made(part: StoryNode, node: Node): StoryNode
	// part, kept with node and given the description node keeps
+ node_of(part: StoryNode): Node | None
+ scenario(node: Node, order: int): Scenario
	// with its steps, each step's keyword, chained steps and realization, and its outline's own example rows from their saved `row`
+ background(node: Node): Background

## TestRuns

The end-to-end test runs of the stories, read into the knowledge graph only when a view asks (`GraphPractices.load_on_demand`), never by a load or a save: each run a *TestRun* node, from the folder `.sessions/<release>/e2e-test-results/<epic>/<sub-epic>/<run>/` that holds its `results.json`, holding a *TestResult* node for each step entry it recorded (`results` edges). A result is linked `tested` to the step it ran, the step whose identity the entry keeps or else the step written at the place it ran from, and names by identity that step and its scenario, story, sub-epic and epic; it carries the step's screen, so no screenshot is put on a story or step node. A run says its release, its sub-epic's folder, its report and whether it is the run its sub-epic accepted (`baseline.json`).

+ TestRuns(reading: StoriesReading)
------
----
+ read(): list[Node]
	// every run under the reading's source root, in place of those read before; TestRunUnreadable for a results.json that is not a list of step entries

## Epic : StoryNode

+ Epic(name: str, sequential_order: int = 0)
------
+ epics: list[Epic]
+ stories: list[Story]
+ examples: Examples
+ story_class: type
	// the story class this format's epics hold; an epic copied into this format makes its stories of it
+ depth: int
+ is_sub_epic: bool
	// its parent is an epic; it records as a SubEpic
+ top_epic: Epic
	// the epic of the map it sits under; itself when it is one
+ descendants: Descendants
	// part: every epic and story under it; place_in(file) names file on it and everything under it that names none
----
+ leaf_epics(): list[Epic]
	// the epics whose stories sit in columns: its innermost sub-epics, or itself when it has none
+ new_epic(name), new_story(name)
	// tools: a sub-epic or story made with that name, given its identity, and added (add_sub_epic, add_story)
+ add_sub_epic(sub_epic: Epic): None
	// last among its sub-epics; refused when this epic holds stories of its own beside sub-epics the map does not allow, or sub_epic holds this epic
	-> ModelNode.add(sub_epic, "decomposedInto")
+ add_story(story: Story): None
	// last among its stories; refused when another story on the map has its name
	-> ModelNode.add(story, "decomposedInto")
+ move_under(parent: Epic): StoryMap
	// tool: this epic, with everything under it, the last sub-epic of parent; refused when parent is under it
	-> StoryNode.moved_to_end_of(parent)

## CodeHeld : StoryNode, CodeReadWith

The code a node was read with in a language: the block it was written as (`written`) and the code its scenarios or steps share (`setup`), both *CodeReadWith*'s (`source_code`), which BDD's *BehaviorNode* shares, and the story file a story was read with (`file_written`). Epic, Story, Background, Scenario, and Step extend it; an Example and an Increment are written with no code of their own.
------
+ written: WrittenBlock | None
+ file_written: WrittenBlock | None
+ setup: CodeBody
----
+ take_code_from(source: CodeHeld): None

## EpicColumns (diagram_story_map.py)

How many story columns an epic spans on a drawn map, and how deep its sub-epics nest: a drawing's concern, so only a *DiagramEpic* holds one (`columns`).

+ EpicColumns(epic: DiagramEpic)
------
----
+ estimate_label(): str
	// "* {estimate}". Load strips the star and any HTML. The markdown line opens with approx (*EpicLines*)
+ has_estimate(): bool
+ span(): int
+ diagram_span(): int
+ tree_depth(): int

## Increment : StoryNode

+ Increment(name: str, sequential_order: int = 0, stories: list[Story] | None = None)
------
+ outcome: str
+ slicing_notes: str
+ decision_prompt: str
+ source: Source | None
+ stories: list[Story]
	// the stories in this thin slice. Each story still belongs to its epic, and records this increment
----
+ clone(): Increment

## Story : StoryNode

+ Story(name: str, sequential_order: int = 0, story_type: StoryType = StoryType.USER)
------
+ story_type: StoryType
+ increment: Increment | None
+ actors: list[str]
+ domain_terms: list[str]
+ evidence: list[str]
+ front_matter: str
+ notes: str
	// what a person wrote about the story in its scenarios file that no scenario holds: the front matter above its heading, and the lines under it before its examples, backgrounds and scenarios (its kind, a story map link, its domain terms, prose). A code format writes each line in the story's comment under `^` or `|` and reads it back; the scenarios file (`MarkdownStory.scenarios_text`) is written in the scenarios template's layout and links each underlined domain term a step names to the story's term target for it, so a file written after the template comes back through code byte for byte
+ term_targets: dict[str, str]
	// the target each domain term the notes link names, by the term (`++[Cart](domain-model.md#cart-entity)++` gives Cart its target), read with the notes by every format that reads them (`take_notes`) and kept on the story's node in the knowledge graph, so the scenarios file a render writes from the graph links its steps' terms without reading the notes again
+ take_notes(notes: str)
	// keep the notes read from a format, with their term targets
+ backgrounds: list[Background]
+ scenarios: list[Scenario]
+ scenario_class: type
+ background_class: type
	// the scenario and background classes a story copied into this format makes its parts of
+ top_epic: Epic | None
	// the epic of the map it sits under
+ code_key: tuple
	// name, actors, evidence, and backgrounds: while it is the key the story was read with, its code stands
----
+ load_map_facts(): None
	// also flags a near-duplicate of a later sibling
+ clone(): Story
+ new_scenario(name: str): StoryMap
	// tool: a scenario made with that name, given its identity, and added (add_scenario)
+ add_scenario(scenario: Scenario): None
	// last among its scenarios
	-> ModelNode.add(scenario, "decomposedInto")
+ move_under(parent: Epic): StoryMap
	// tool: this story, with its scenarios and its story tests, the last story of parent, which need hold none yet
	-> StoryNode.moved_to_end_of(parent)
+ refused_before_logging(edit: str, arguments: Mapping[str, Any]): None
	// a move of its scenarios into a file that heads it already, and a column edit its Examples table would not take, are refused before the change log keeps them
	-> PersistentNode.refused_before_logging(edit, arguments)

## StoryType

------
+ USER = "user"
+ SYSTEM = "system"
+ TECHNICAL = "technical"
+ outline_mark: str
	// (S), (S:system), or (S:technical)
----
+ from_mark(kind: str | None): StoryType

## Background : StoryNode

+ Background(name: str = "background", sequential_order: int = 1)
------
+ steps: list[Step]
+ step_class: type
+ examples: Examples
+ code_key: tuple
----
+ clone(): Background

## Scenario : StoryNode

+ Scenario(name: str = "", sequential_order: int = 0)
	// its story is its parent; a scenarios file links a scenario to its story only by the name its section is headed with
------
+ backgrounds: list[Background]
+ steps: list[Step]
+ examples: Examples
+ is_outline: bool
+ evidence: list[str]
+ source: Source | None
+ code_key: tuple
+ step_class: type
+ background_class: type
	// the step and background classes a scenario copied into this format makes its parts of
----
+ steps_in(step_type: StepType): list[Step]
+ when_then_runs(): list[tuple]
	// a When after a Then starts the next run
+ clone(): Scenario
+ new_step(step_type: str, text: str): StoryMap
	// tool: a step of that type and text added (add_step)
+ new_column(name: str, cells: dict[str, str], before: str, table: str): StoryMap
+ rename_column(column: str, name: str, table: str): StoryMap
+ move_column(column: str, before: str, table: str): StoryMap
+ remove_column(column: str, table: str): StoryMap
	// tools of Grounded, so of a story too: a column of its own Examples table, in the scenarios file and each story test
+ add_step(step: Step): None
	// after the last step of its type, so a Given never follows a When
	-> ModelNode.add(step, "decomposedInto", <the first step of a later type>)
+ leave_out_of_tier(tier: str, reason: str): str
	// tool: this scenario left out of the Python story test tier called tier for reason, written by path in that tier's spec file beside its shared story file, its steps kept there; answers that spec file
+ move_under(parent: Story): StoryMap
	// tool: this scenario the last of parent, which need hold none yet, in its scenarios file and in each story test that writes it; refused when parent has a scenario of its name
+ move_before(other: Scenario): StoryMap
	// tool: just before other, in its own story or another's

## Step : StoryNode

+ Step(text: str, step_type: StepType | None = None, sequential_order: int = 0)
	// what a format reads beyond that — its keyword, concepts, values, actor, and source — is set on the step afterwards
------
+ text: str
+ step_type: StepType | None
	// given, when, or then. An and keeps the step type of the step it continues
+ keyword: str
	// Given, When, Then, And, or But
+ ands: list[Step]
+ concepts: list[str]
+ values: list[str]
+ actor: str
+ source: Source | None
+ call_graph: list[CallGraphEntry]
+ body: CodeBody
	// the step's test code as read, in the language it was written in. Empty outside code
+ continuation: bool
	// an And or But line, which continues the clause before it
+ phase: str
+ callees: list[str]
	// the capitalised concepts the step names: the domain classes it reaches
+ code_key: tuple
	// keyword, text, and body
+ keywords_allowed: list[str]
----
+ continue_with(keyword: str, text: str): Step
	// an And or But line chained onto this step, of its type
+ clone(): Step

## StepType
------
+ GIVEN = "given"
+ WHEN = "when"
+ THEN = "then"

## Example : StoryNode

+ Example(name: str, example_value: ExampleValue = None)
	// its scope is set by the Examples that holds it
------
+ value: Any
	// a field map by default
+ scope: StoryNode | None
	// the node that shares this example: a background, a scenario, a sub-epic, an epic, or the story map
+ table_cells: dict
	// its cells as its table writes them: a row that names it in a column of its own, such as `scenario`, keeps its columns as written; any other is named under `example` first; the heading its table sits under stays under `group`. The markdown format writes tables from it and the story explorer's example tables read it
+ row: dict[str, str]  <<data_field key="fields">>
	// table_cells, each cell as text; the graph keeps it as the example's `row` fact
+ read_only_cells: list[str]
----
+ cells(): dict
+ edit_field(field: str, text: str): StoryMap
	// of a row of an outline's or a story's table alike; saying another name in the cell that names it is its rename
+ rename(name: str): StoryMap
	// each link to it, in a step or in a cell of another example, leads to its new path and says its new name, in the scenarios files and in the story tests
+ link(relation: str, target: str), relink(relation: str, old: str, new: str), unlink(relation: str, target: str): Example
	// demonstrates: the class its table holds the examples of, linked by the heading of the table's group, else its first column's header; refersTo: the example one of its cells names. retrievedUsing is read from the example's code, and no tool writes it
+ clone(): Example

## Examples : dict

Example name to value, for one scope.

+ Examples(scope: StoryNode | None = None)
------
+ scope: StoryNode | None
----
+ table(): list[dict]
+ clone(scope: StoryNode | None = None): Examples

Where a node sits is the graph's *Source* (`harness/graph/graph.py`): its `file`, `start_line`, and `end_line`, 0 while the line is not known. A reader names the lines it read a node on, and the graph keeps the same object type when it adds the node, so a node has one location type before and after it is on the graph. Every Stories reader makes it through `source_at(file, start, end)` (`story_map_files.py`).

---

## Formats

Each format class below is a *StoryMap* subclass. Its node subclasses (`MarkdownEpic`, `DrawIOStory`, …) set the node classes `copy_of(source)` copies into; a format overrides only what it reads or writes differently.

## SketchStoryMap : StoryMap

The `sketch` format: the stories section of an integrated sketch. Nodes: SketchEpic, SketchStory, SketchScenario, SketchBackground, and SketchStep, which write their own sketch lines (`sketch_lines`) and read the lines nested under their own (`read_lines`, from the *SketchLines* that `SketchLines.from_raw(raws)` reads: each entry `under()` gives is the line naming a node, `text`, then the lines `nested` under it).

------
+ epic_class: SketchEpic
----
+ parse(text: str): SketchStoryMap
	// fills this map and returns it
	-> SketchOutline.body_for
	-> read_lines
+ render(canonical: StoryMap | None = None, previous: str | None = None): str
	// copies canonical into a sketch map, which writes itself
	-> save
+ save(): str
	-> SketchEpic.sketch_lines

## MarkdownStoryMap : StoryMap

The `markdown` format: `story-map.md`, the scenario files beside it, and the increments file. Nodes: MarkdownEpic, MarkdownStory, MarkdownIncrement, MarkdownScenario, MarkdownStep. The text is read by a reading made for each read, which keeps where the read is so no node or format holds it: *HeadingMapReading* or *OutlineMapReading* (`map_reading.py`, chosen by `read_map`, sharing *MapReading*'s epic and sub-epic placement) for a story map, and *ScenarioFileReading* (`scenario_file.py`, holding the parts in `scenario_parts.py`: a *BackgroundReading*, an *ExamplesTable*, and a *RealizationFence*, taking each step line onto its scenario or background) for a scenarios file; a scenarios document becomes a map through *MarkdownStoryMap*'s parse, and writes itself back through its *ReadScenarioDocument* (`read_lines.py`): each line it was read with is a *ReadLine* that writes itself as the model now stands, a *KeptLine* as written, a *HeadingLine* (the node, what it said, the line) its node writes back as read or anew, the *StepLines* of one owner, an *ExampleLine*, and the *HeldLines* of a scenario or story held in place; a section's step lines are written by one *SectionSteps*, whose owner's last line writes every step still pending. `markup.py` holds MarkdownStep (whose `read_from(line)` keeps its line and the concepts, values and actor its markup names), `step_prose`, and how a name loses its links and emphasis.

------
+ epic_class: MarkdownEpic
----
+ read_file(path: Path, project: Path, on_file: OnFile = None): MarkdownStoryMap
+ read_folder(folder: Path, project: Path, on_file: OnFile = None): MarkdownStoryMap | None
	// the markdown story maps the folder holds, merged; each story takes the scenarios of the scenario-file sections headed with its name (*ScenarioFiles*, *StorySection*, each file read by its own *ScenarioFileReading*), and the increments of `StoryMapFiles.thin_slicing`
+ parse(text: str, file: str = ""): MarkdownStoryMap
	// read from file, each epic, sub-epic, story, and scenario names the line it is read on, as it is read
+ render(canonical: StoryMap, written: Written = Written()): str
	// written in a folder, each story that has its own markdown file links to it
+ save(): str

## MarkdownEpic, MarkdownStory, MarkdownScenario, MarkdownStep : their story node

How markdown writes one node's lines, which its *ModelNode* edits write through `lines`: never the whole file.
------
----
+ written_lines(): list[str]
	// MarkdownEpic, MarkdownStory, MarkdownScenario: its heading at the level its place gives it, its name, then the description under it
	// MarkdownStep: its one step line, keyword and text
	// a move writes the node's block with each heading raised or lowered to its new level; a removal takes the block out

## JsonStoryMap : StoryMap

The `json` format. Nodes: JsonEpic, JsonStory, JsonIncrement, JsonScenario, JsonBackground, JsonStep; each reads its own record (`from_record`) and writes it (`as_record`).
------
----
+ read_file(path: Path, project: Path, on_file: OnFile = None): JsonStoryMap
	// every epic and story names story-graph.json (`placed_in`); text that does not read names the file
+ parse(text: str, file: str = ""): JsonStoryMap
	// fills this map and returns it
+ render(canonical: StoryMap, written: Written = Written()): str
	// copies canonical into a JSON map, which writes itself
	-> save
+ save(): str
	// this map as story-graph.json text

## DiagramStoryMap : StoryMap

The layout shared by the diagram formats. Nodes: DiagramEpic, DiagramStory, DiagramIncrement, each also a *DiagramStoryNode*.

------
+ max_sub_epic_depth: int
+ actor_y: int
----
+ place_cells(cells: list[DiagramStoryCell]): list[DiagramStoryCell]
	// reads the epics and stories by where their cells sit: the one reading draw.io, the whiteboard, and Miro share

## ThinSliceLayout

A map's increments laid out as a thin slice, the one layout the drawn formats draw (draw.io's page and the whiteboard):
a column for each sub-epic, or epic with none, each as wide as the most stories any increment puts in it, and a lane
for each increment. Each format draws it on its own *ThinSliceSurface* (epic_header, sub_epic_header, lane).

+ ThinSliceLayout(story_map: DiagramStoryMap, pitch: float, gap: float, left: float)
------
+ columns: list[ThinSliceColumn]
	// epic, sub, x, width
+ lanes: list[ThinSliceLane]
	// increment, stories by column
+ width: float
----
+ epic_headers(): list[tuple[Epic, float, float]]
+ sub_epic_headers(): list[ThinSliceColumn]
+ draw_on(surface: ThinSliceSurface): None
	// each epic's header, then its sub-epics', column by column, then each lane

## DrawnCells

The cards, bars and lanes a render of a story map or thin slice drew over a drawing that held each in its box, each a *DrawnCell*. It says which bar's column and which lane each stands in, and whether the drawing it was drawn over stood as a layout alone draws it, so *DrawnPlaces* (harness/graph) can tell a card a person moved from one that moved with its bar.

## DiagramStoryNode
------
+ first_x, epic_spacing, story_pitch: int
	// how a format lays out its epics: where the first starts, the space between two, and how far each story an epic holds itself pushes its sub-epics; the base diagram gives 0 for each
+ x: int
	// the one walk every diagram format places its epics and stories by
+ y: int
+ width: int
+ height: int

## DrawIOStoryMap : DiagramStoryMap

The `drawio` format. Nodes: DrawIOEpic, DrawIOStory, DrawIOIncrement.
------
----
+ parse(text: str): DrawIOStoryMap
	// reads cells by where they sit, not their order in the file
+ render(canonical: StoryMap | None = None, previous: str | None = None, workspace: str | None = None): str
	// in a workspace folder, each cell links to its story-map.md entry
+ save(): str

## MiroStoryMap : DiagramStoryMap

The `miro` format: a canvas-composer SVG, with increments as a thin-slice table. Nodes: MiroEpic, MiroStory, MiroIncrement.
------
----
+ parse(text: str): MiroStoryMap
	// reads cards by where they sit (place_cells), as the other drawn formats do; the thin-slice table keeps its own headings
+ render(canonical: StoryMap | None = None, previous: str | None = None): str
	-> save
+ save(): str

## CodeStoryMap : StoryMap

A story map written as test code: a folder for each epic and sub-epic, and one file for each story in a folder of the story's own, as the acceptance tests fidelity declares them; the stories read together from one file go back to it together. Nodes: CodeEpic, CodeStory, CodeScenario, CodeIncrement, each also a *CodeStoryNode* (`slug`, `snake`, `pascal`, `camel`). The model keeps the layout of the story files and the code a render adopts; how its language writes a story file is the *StoryWriting* it holds (`writing`), beside the reader of its story files (`story_file`).

------
+ language: CodeLanguage | None
	// each language model sets its instance
+ writing_class: type[StoryWriting]
+ writing: StoryWriting
	// made once, with the model's language; TypeScript's also holds the import of its step library
+ tests_root: str
+ story_file_suffixes: tuple[str, ...]
	// how a story file in this language ends; the first is the one it writes
+ not_story_paths: re.Pattern
	// a path that ends like a story file but holds none: TypeScript's examples folders
----
+ is_story_file(path): bool
	// a file this language reads stories from, by its suffixes and the paths it leaves out
+ parse(external: dict[str, str], on_file=None): CodeStoryMap
	// external is the path-to-content map of the test tree
+ load(external: dict[str, str], on_file=None): CodeStoryMap
	// the one load for every language: each story file under the tests root is one sub-epic
	-> story_file(path, text).stories, .own_code
	// each file read once: a story made from each story block; a file the language cannot read in blocks (Python that does not parse) is read from its text (`StoryFile.read_text`, the named fallback over *StorySyntax*)
	-> EpicFolders(self).read(path, text)
+ render(canonical: StoryMap, previous: dict[str, str] | None = None): dict[str, str]
	Invariant: previous is the path-to-content map already on disk, never one text
	// each epic, story, scenario, and step without code in this language takes the previous tree's code for the same names
	-> parse(previous)
	-> AdoptedCode(language).adopted(model, kept)
+ save(): dict[str, str]
+ project: Path | None
	// the folder a story file's own reads, such as its examples module, are found in; set by each load
+ story_file(path: str, content: str, project: Path | None = None): StoryFile
	// always answers, the kind picked once: a block reader (Python, brace), a screen spec, a shared story file, or the text kind for a language that reads no blocks
+ read_from_code: bool
	// property: some sub-epic or story in this tree was read from a file in this language

## AdoptedCode (code_story_map.py)

The code a render into a language takes from the story tree already on disk: each epic, story, background, scenario and step of the rendered map with no code in that language takes the code the tree holds for the node of the same name, and each step the body of the step with the same text. Split from *CodeStoryMap*, whose rendering only asks it.

+ AdoptedCode(language: CodeLanguage | None)
------
----
+ adopted(model: CodeStoryMap, kept: CodeStoryMap): None

## EpicFolders (code_story_map.py)

Where each story file a code story map loads puts its stories: on the epic or sub-epic its folders under the tests root name, each made the first time it is named. A story's own file (one story, in a folder named as the file is) has the folders above it as its epic and sub-epics; any other story file, a shared one or a screen spec, is one sub-epic's. The folders give the path: a header that names that same epic says only how its name is written, and one that names another changes nothing. A story a file writes again beside its story test, of the same name, gives that story its scenarios. Split from *CodeStoryMap*, whose load makes one and reads each file through it.

+ EpicFolders(story_map: CodeStoryMap)
------
----
+ read(path: str, content: str): None

## StoryNamesInCode

How the story tests of one code format name the stories of a story map where they write no block of a story: a shared story file names a story in the decorator of each of its scenarios. A story's rename writes the new name in each, a new scenario of a story no story test writes a block of goes after the story's last one there, and graph.synch first writes the new name in each file a rename passed over, found by the path the change log's renames give it. An edit under a story a file still names as before is refused (*StoryNamedAsBefore*), so it waits rather than pass unwritten. The lists a tier's spec file gives `replay` beside a shared story file (*ReplayLists*: the scenarios it runs alone, and those it leaves out with why) name each scenario by its path under its sub-epic, its story's part and its own (`open-any-board/open-a-board`), never by its title: a scenario renamed or removed, and a story renamed, is written there by path, and a scenario is left out of a tier through `Scenario.leave_out_of_tier`, so no list is written by hand and two scenarios of one name under two stories stay two.

## SectionInCode

A story's or a scenario's Background on the lines of its block in a story test, in any language: given words, put in, or taken out, its givens found by *GivensInCode*. A Background is its givens and nothing else of its block. Where its scenarios stand in that block, as the scenario templates write them, taking it out leaves them, one level further out. A scenario's own Background is never taken for the story's: which one a given stands in is read from the code's structure (*StoryCall*). A story test that writes a Background as two blocks, its `all` and its `each`, where the scenarios file says one, has a given edited in the block that says it, and both blocks taken out together. Code a person wrote beside the givens keeps the Background in the file, and the chat is told its line (*StoryTestLeft*).

------
----
+ made(operation, arguments): list[str]
	// the block's lines as the edit leaves them
+ code_taken(operation, arguments): list[tuple[int, str]]
	// the code people wrote that the edit would take out, each line with its place

## EpicLines (markdown/section_lines.py)

The lines of a story map an epic's estimate is written among. An estimate is the line the sketch template writes, `* approx 4-5 more stories` (`estimate_line.py`): a `* ` bullet that says anything else is the person's own, read and edited as their words. The read (*OutlineMapReading*) and the edit look for it in the same lines: from the epic's heading to its first sub-epic, or to a heading or a rule of the person's own.

+ estimated(estimate: str): None
	// over the estimate's line, else on a line of its own after what is said under the epic's heading; taken out when empty

## DeliveredLines (markdown/thin_slice.py)

The text of a thin slice with the bullets of the stories an increment delivers and retires changed, every other bullet and line as written. A bullet is its line and the lines set in under it; it moves with them when its story moves to another place or increment, and one that names no story of the map stays where it stands.

------
+ taken: list[tuple[int, str]]
	// the lines of the bullets the edit took out, which its answer names (`text_taken`): all of them for a story removed from its map, else those that say more than the story's name
----
+ delivered(story, increment), undelivered(story, increment): str | None
+ ordered(increment, stories, known): str | None
+ retired(increment, taken, put): str | None
+ renamed(story, name): str | None
	// in the bullets of the stories delivered and of those retired
+ removed(stories): str | None
	// out of both, the label above the stories retired with its last

## BackgroundInCode

The Background of a story or a scenario in every block the story tests of a format write that one in: its own, and, for a Scenario Outline whose rows a story test writes as scenarios of their own (*OutlineRuns*), the scenario of each row, its givens saying the row's cells. An edit of an outline's Background is written in all of those or in none, and waits, told, for the one that cannot take it. A cell edited, or a column renamed, is said anew in each given that names the column.

+ BackgroundInCode(owner: Grounded)
------
----
+ written(format, operation, arguments): bool
	// refused when a story test writes a row's scenario under a name no row gives it (*RunOfNoExample*)
+ cell_written(format, run, row, column): bool
+ column_written(format, was, column): bool
+ files: list[str]
+ code_taken(operation, arguments): list[tuple[str, list[tuple[int, str]]]]

## CodeTaken

What an edit takes out of story tests, read before it is made: each story test with the lines of code it would lose. The answer is asked for it once every story test is written, so a story test the edit could not be written in is never named as having lost code.

+ CodeTaken(texts, root, losing)
------
----
+ told_by(saved: StoryMap): StoryMap
+ said: str

## GivensNotRun

The Backgrounds of the story tests an edit of a Background is written in whose givens nothing runs, told in the edit's answer (`givens_not_run`) with what makes them run: those the project's own copy of `story_test.py` passes over or stops on, those of a story test whose project holds no copy, and those an older CDD wrote in comments.

+ GivensNotRun(texts, root, files)
------
----
+ said: str

## StoryTestCopy

A project's own copy of `story_test.py`, the module its Python story tests run through. What it runs is found by trying it: the shape of the story test, its Backgrounds and scenarios alone, is run through the copy in a process of its own (*StoryTestTrial*), since the copy is the project's code. A copy that is the template as shipped is not tried.

+ StoryTestCopy(path)
------
----
+ run_by(story_test, text, root): StoryTestCopy
+ left_out(shape, root): list[int]
	// refused when the copy stops on the shape (*CopyStopped*) or cannot be loaded (*CopyNotTried*)

## GivensInCode

The givens of one Background on the lines of a story test, in any language: one said anew, put in or taken out, with the code people wrote for every other given kept. A given is found by the words it had before the edit (*SaidGiven*), which the change log keeps; its place decides only between two that say the same. One whose words are not there, or which the code names instead of writing, is refused, not guessed.

## StoryCall

One call a story test writes a story, a background, a scenario or a step with (`story_calls.py`): what it says, where it is written, and the calls inside it. Read from Python's syntax tree, and from the brackets of TypeScript and JavaScript, where a mark in a comment, a text or a pattern is none.

## StoryTestKept

The one check every edit of a story test passes before the file is written (`StoryTestBlock.rendered_keeping`): the file still reads as code, and every scenario and every line in it is still there but those the edit takes out or writes anew. An edit that would lose more is refused (*StoryTestLeft*), and the file is left as it was.

+ StoryTestKept(before, after, is_python)
------
----
+ still_reads: bool
+ refuse_lost(given_up, scenarios_given_up): None

## StoryTestLeft : OwnLinesNotWritten

What tells the chat that an edit left a story test as it was: the line in the way, when one is, and why. The edit stands in every other file, and waits in this one until it is made there.

## StoryWriting

How one language writes stories (`story_writing.py`): the one generic render, which writes a node read in this language and unchanged exactly as read, and the spelling the language gives as data (file name template, indents, the lines a story or scenario with nothing in it holds, the templates that open and close a scenario, a step, and an And step, the verbs, whether a repeated phase chains) or, where a template cannot say it, as its own operation. *PythonStoryWriting*, *BraceStoryWriting* (with *TypeScriptStoryWriting* and *JavaScriptStoryWriting*, which differ only in `story_test_import`), and *JavaStoryWriting* (doc comments, no code) are the languages.

+ StoryWriting(language: CodeLanguage | None)
------
----
+ story_file(epic, parent, written): tuple[str, str]
	// the path and text of the file holding a sub-epic's stories
+ story_lines(story): list[str]
+ verb_alone(step): str
	// the verb a step opens with when written as a statement of its own: the one listed for its keyword, else its phase
+ file_header, story_open, story_background_lines, scenario_background_lines
	// the parts a language spells as its own operation, with the protected `_step_lines(clause: StepClause, indent)`, `_clauses(steps)` and `_quoted(text)` it spells them with

## StorySyntax

How one language's story files write stories, scenarios and steps (`code_story_map.py`): the patterns a story test is read by. *BraceSyntax*, *PythonSyntax* and *JavaSyntax* are the languages; a language's story and scenario classes hold the one syntax (`syntax`).
------
----
+ steps_in(body), steps_from(calls): list[Step]
+ scenario_blocks(content): list[tuple]
+ backgrounds_in(content): list[Background]
+ example_names(content), example_imports(content)
+ story_name(content): str
	// without the tier a story test names after it
+ story_texts(content): list[str]
	// the text of each story in one file

## CodeStoryMapError : Exception

## PythonStoryMap : CodeStoryMap

The `python` format: Mamba story tests. Nodes: PythonEpic, PythonStory, PythonScenario. Its blocks are found by *PythonStoryFile*.

## BraceStoryMap : CodeStoryMap

The model TypeScript and JavaScript share; they write with a *BraceStoryWriting*. Nodes: BraceStory, BraceScenario. Its blocks are found by *BraceStoryFile*.

## ReshapedStoryFile

The scenarios a render brings, written onto the story file already there (`CodeStoryMap.reshape(rendered, existing)`, which the Render action asks of a format's adapter). The file is edited where it stands, matched by path: story to story and scenario to scenario by the names that are their paths, and step to step by its place in its scenario (the Stories schema's `named_by: place`), the steps chained onto each counted after it, never by a step's words. A member both hold stays as the file has it; a step at the same place whose words the scenarios write otherwise stays with its line and code and is named with the line the scenarios now write (`changed`, which the Render action answers as `signature_differs`), an example the scenarios link by path and the story test names in words counting as the same words; one only the render holds is written in empty; one only the file holds stays with its code under a line saying it is no longer in the model. Only lines are added, so the same scenarios written onto the result change nothing. A file the language finds no story block in, such as a step library, is left as it is.

------
+ reshaped(): Reshaped
	// the text to save, the members kept, added and changed, each named story.scenario.step

## ScriptStoryMap : BraceStoryMap

The story tree of a script language, TypeScript or JavaScript, which hold the same story files: a story test (`_story.test`), a shared story file (`.story.shared`), a screen spec, read by *ScreenSpecFile* as one story for each describe at its top, and the step library every story file imports. A screen spec is a browser story test, run by Playwright (`.story.ui.spec`, describing with `test.describe` and `test`), or a page-tier story test, run by vitest on the page's own components with no browser (`.story.ui.test`, describing with `describe` and `it`), and may end in the language's view extension (`.tsx`, `.jsx`); both are told by their names (`is_screen_spec_file`, `SCREEN_SPEC_STEMS` in `story_map_files.py`). Nodes: ScriptStory. A language names its extension and its view extension, its code language, its step library seed, and how a story file imports the step library.

------
+ story_test_folder: str
	// the step library folder: the stories workspace root, else the deploy root, unless named
+ story_test_import_path: str
	// property: the step library as a path from the workspace root, without its extension
- _story_test_file_path: str
	// property: where the step library a new tree is seeded with is written
+ seed_file: Path
	// the step library a new tree in this language is seeded with

## TypeScriptStoryMap : ScriptStoryMap

The `typescript` format. Nodes: TypeScriptEpic, TypeScriptStory, TypeScriptScenario. A story file imports the step library by its path from the workspace root.

## JavaScriptStoryMap : ScriptStoryMap

The `javascript` format. Nodes: JavaScriptEpic, JavaScriptStory, JavaScriptScenario. A story file imports the step library by the path from its own folder, with the file's extension.

## CodeStory : Story, CodeStoryNode

A story read from a story file. Each language gives its patterns (`_NAME`, `_STORY_START`, `_STORY_MARK`); reading is one way for every language.
------
----
+ from_block(block: StoryBlock, lead: list[str], text: str): CodeStory
	// class operation: the story one story block holds, with one scenario per scenario block, its code read from the same block
+ load_all(content: str): list[CodeStory]
	// class operation: a file read from its text, split where each story starts (a file the language cannot read in blocks)
+ load(content: str, scenario_blocks: list[StoryBlock] | None = None): CodeStory
	// class operation: name, description (actor, kind, domain terms, evidence), backgrounds, and scenarios
+ read_code(block: StoryBlock, lead: list[str], scenarios: list[StoryBlock]): None
	// this story's own code from the block it was written as: background step bodies, setup, written, then each scenario's from its block, in order
	-> CodeScenario.read_code(block, lead)

## CodeScenario : Scenario, CodeStoryNode
------
----
+ scenario_blocks(content: str): list[tuple]
	// class operation over the language's `_SCENARIO`; BraceScenario reads balanced braces
+ example_imports(content: str): str
	// class operation: the lines of a story file that import its examples
+ example_names(content: str): list[str]
	// class operation over the language's `_IMPORT` and `_EXAMPLES_LINE`
+ read_code(block: StoryBlock, lead: list[str]): None
	// background and step bodies, setup, and written from the scenario's own block
	-> Step.read_code(block)

## StoryFile

One story file in code, read once into its stories and the file's own code around them; no story is matched to a block by its name. Its model picks its kind once (`CodeStoryMap.story_file`). This kind reads the stories from the text alone, as a language that reads no blocks does.

+ StoryFile(model: CodeStoryMap, path: str, content: str, project: Path | None = None)
------
+ stories: list[CodeStory]
+ own_code: WrittenBlock | None
----
+ story_blocks(): list[StoryBlock] | None
	// none for this kind
+ read_text(): list[CodeStory]
	// the named fallback: the stories the text writes, read with *StorySyntax*

## BlockStoryFile : StoryFile

A story file whose language finds its blocks: each story is made from its block and placed on its lines, and the file's own code above, between, and below them is kept. A file whose blocks cannot be read (a Python story test that does not parse) falls back to `read_text`. *PythonStoryFile* and *BraceStoryFile* are its kinds; *ScreenSpecFile* and *SharedStoryFile* are kinds of *StoryFile* that read their own shapes.
------
----
+ story_blocks(): list[StoryBlock] | None
+ comment_above(block): str
	// the comment lines right above a block, which describe its story
	-> CodeStory.from_block(block, lead, text)

## StoryBlock

One block of a story file: a story, background, scenario, or step call, an abstract class *PythonBlock* and *BraceBlock* extend for their language.
------
----
+ name, line_span, opening_line, is_chained, inside_lines, body, body_text, text, language
+ realization(): CallGraph
	// the statements a step block opens with as comments, as a story file writes a Given's or a When's realization (flat statements such as cart = new Cart(customerProfile), or calls with arrows under them); a step reads it back as its call graph (`Step.read_code`) and keeps the block's body as read
+ written(lead): WrittenBlock
+ split_inside(children): tuple
+ scenarios(), backgrounds(scenarios), steps(skip): list[StoryBlock]
+ setup(children): CodeBody

## StoryRecording

One writing of a story map onto the practice that holds Stories: the practice and graph it writes to, where each node
sits in the files the map was read from (its *StorySources*), and how many stories it has announced. Each node's
`record` adds itself through it, and sets on its node the facts it does not hold itself.

+ StoryRecording(story_map: StoryMap, practice: PracticeGuidance, on_node: Callable | None)
------
----
+ write(): None
+ write_stories_read_again(): None
	// only the stories whose parts a refresh dropped, onto the nodes the graph holds; a story no map holds, from a scenarios file the refresh read, under no epic
+ add(story_object, node_id, lines: Source): Node
	// named by the object's recorded_name and typed by its recorded_type, at lines
+ source_of(file): StorySource
	// the file the map was read from at file; an empty one when it was read from none there
+ name_span(file, name, folder): Source
+ span_of(node, file, fallback_text=""): Source
	// the lines its reader named on the node (its source's start and end line), else the next line of file holding its text

Each node's `record` is handed the node its parent was added as (and the file a background, scenario, or step sits in), not read from `parent`: a story test's scenarios are shared by every Story of that name in a merged map, and an example's graph parent is the scenario that uses it, not its scope (`stories/.context/cdr/0004-a-node-records-under-the-parent-that-walks-it.md`).

## StoriesOffTheMap

The stories only story tests in code hold, which the story map has no story for, as the knowledge graph holds them: each sits under the epics its test's folders name, some of them epics only such tests give. Those under one top epic are read again together, so the parts each epic counts and the order they stand in come out as a whole read gives them, and no other story file is read.

------
----
+ holds(node: Node): bool
+ read_with(files: set[str]): dict[int, Node]
+ beside(names: Iterable[str]): dict[int, Node]
+ top_epics_on_the_map(files: set[str]): list[Node]
## StoriesReadAgain

Which files a refresh of a few story files reads with them: every file a part of the stories they write was read from, so each of those stories is read whole and every other story keeps its nodes. A story off the map is read with the others under its top epic (*StoriesOffTheMap*).

------
----
+ files_with(files: list[Path]): list[Path] | None
## StoryPartFiles

The files the parts of a story were read from: the files of the nodes under it, each file it is headed in, and each file in code that writes one of its scenarios; and the stories with a part read from a file.

------
----
+ stories_in(files: Iterable[str]): dict[int, Node]
+ closed_over(stories: dict[int, Node]): set[str]
+ files_of(story: Node): set[str]
## MapReadAlone

The story maps among the files of one refresh, read by themselves: the map they hold, what the graph held of them that only story files give, and the nodes the refresh keeps, since each reads from the map just as the graph holds it but for its lines.

## MapsParsed

The story maps a refresh asks for, each parsed once while its file and the thin slices beside it stay as they were.

## RecordedPart

An epic, a sub-epic or a story as a recording writes it on the graph: its graph id, the lines it is written on, and the facts its node is given beside those the part itself holds.

## StoryMapLinks

Where each epic, sub-epic and story of a story map drawn in a folder links, written as paths from that folder: the places each part carries from its node in the knowledge graph (*NodeLinks*). A part no node made, such as one of a map read from its file, carries none and is drawn as plain text. It walks no folder and matches no name.

+ StoryMapLinks(folder: Path)
	// the folder the drawing or document is written in
------
----
+ entry_for(node): str
	// the node's story map entry, `story-map.md#anchor`
+ story_file(story: Story): str
	// the story's own scenarios file, else the heading naming it in a file holding others, else its story test in code
+ target(node): LinkTarget | None
	// a story's own file, else its entry: what a drawing's cell links to
+ story_path(story: Story): Path | None
+ screen_files(story: Story): list[tuple[str, Path]]
+ written(target: LinkTarget | None): str
+ code_link(target: LinkTarget | None): dict[str, str]
	// the attributes the draw.io editor of VS Code and Cursor opens the target with, at its heading's line
+ relative(path: Path): str

## NodeLinks

The links an epic or a story's node in the knowledge graph gives the part made of it, carried on the part (`StoryNode.node_links`, copied with it into every format and across to a render's worker process in story-graph.json under `links`). Each place is a *LinkTarget*: the file, its heading's anchor and its line.
------
+ entry: LinkTarget | None
	// the heading of the markdown story map the node was read from
+ file: LinkTarget | None
	// a story's own scenarios file, or the heading naming it in a file holding others, else its first story test in code
	// looked for when it is first read, for a story whose files the graph, opened by names, has not read
+ screens: tuple[tuple[str, Path], ...]
	// each screen a story is shown on whose prototype is a file in the folder the graph reads

## GraphStoryLinks

The *NodeLinks* of the knowledge graph's Stories nodes, each read from the node alone: its `Source`, the headings naming it in markdown scenarios files (`headings_of`), its story tests (`StoryTree.story_tests`) and its `shownOn` edges. A markdown file's headings are read once, for the anchors GitHub gives them.

+ GraphStoryLinks(tree: StoryTree)
------
----
+ of(node: Node): NodeLinks
