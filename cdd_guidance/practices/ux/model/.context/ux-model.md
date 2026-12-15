# UX map

*UxMap* is one information architecture: screens, then each screen's regions, controls, and interactions, then the transitions between screens, the content types and nav components the screens share, and one context of notes and invariants. Every node is a graph node (*ModelNode*), so a map is also the UX practice's part of the knowledge graph.

Each format is a *UxMap* subclass, listed by `Ux` under `formats`: drawio, html, markdown, json, claude_artifact. The Claude artifact is the one format whose adapter each fidelity names (CDR 0006, `PracticeFormats.at`): the information architecture draws it as a Claude Whiteboard board (*WhiteboardUxMap*), the mockup as the Claude Design canvas (*ClaudeDesignUxMap*, `draws_design_canvas`), so a caller asks the formats at its fidelity (`FidelityGuidance.formats`), or at the fidelity that declares a file (`PracticeFormats.writing`). A format names the node types that write it its own way, and reads with `parse(content)` into a new map of its class and writes with `render(canonical)`. The UX practice registers itself on *UxNode*, so the model never imports its practice. JSON and HTML carry the whole map. Draw.io carries screens, their regions, and transitions. Markdown carries the scope and the context. Claude Design writes a prototype page per screen and the canvas.json that places them, and reads the whole map back from them.

```
ux_map = JsonUxMap.create().parse(text)         # the text of ux-map.json or ux.json
drawio = DrawioUxMap.create().render(ux_map)
```

# practices/ux/model

- **Purpose:** Keep the information architecture as one UX map — screens, regions, controls, and the transitions between screens — so a diagram, a JSON file, and an HTML mockup stay the same hierarchy every later fidelity reads.
- **Seam (terms):** UxMap, Screen, Region, Control, StoryDemoControl, StoryStep, Interaction, StepPair, UxComponent, Transition, ContentType, NavComponent, UxContext, ReferencePaths, and one UxMap subclass per format
- **Dependencies (one-way):** harness/graph (*ModelNode*, *ModelChildren*, *Graph*), harness/annotations (*Name*); the Claude Design story canvas also uses practices/stories/model (*DiagramStoryMap*, *StoryMap*) and harness/design_canvas (*DesignCanvas*)

These dependencies are owned by the modules named; this model only uses them. A screen names the stories, scenarios, and steps it shows as text keyed the way Stories keys them; the graph turns each name into a `shownOn` edge from the Stories node to the screen (`harness/graph/schema_edges.py`). An interaction names the scenario's When→Then pair it carries out, its When and the Thens that answer it together, as links to the steps' paths; the UX reading turns the pair into `whenStep` and `thenSteps` edges from the interaction and a `pairedOn` edge from each step back to it. A link from one screen to another — a transition, a tab's chrome, an interaction's destination, a nav destination — holds the *Screen* itself, so renaming a screen keeps it.

## UxNode : ModelNode

Every node of the map. Each child belongs to its owner on the graph: a screen, transition, content type, nav component, and context to the map; a region to its screen; a control to its region; an interaction to its control.

+ UxNode(name: str, sequential_order: int, graph: Graph | None = None)

## UxMap : UxNode

+ UxMap(name: str = "UxMap", sequential_order: int = 0, graph: Graph | None = None)
------
+ scope: str
+ story_references: ReferencePaths
	// paths to story JavaScript. A path is stored once
+ object_references: ReferencePaths
	// paths to object-model JavaScript. A path is stored once
+ screens: list[Screen]
	// composition — a screen has no map outside this UX map
+ transitions: Transitions
	// composition
+ content_types: ContentTypes
	// composition
+ nav_components: NavComponents
	// composition
+ context: UxContext
	// composition — the map has one context
+ map_file_suffixes: tuple[str]
	// class field: the file endings this format's map is written with; none for a format no file is read back from
+ not_a_map_failures: tuple[type[Exception]]
	// class field: what reading a file fails with when the file is not this format's map after all
----
+ create(name: str | Graph = "UxMap", sequential_order: int = 0, graph: Graph | None = None): UxMap
	// class operation: a new map; given a graph in place of a name, a map whose nodes live on that graph
+ reads_file(file: Path, text: str): bool
	// each format: whether file, which holds text, is a UX map in this format (FormatAdapter's, which reads none)
+ content_beside(file: Path): TextOrData
	// what a render reads of the map from file when the format writes it as several files; none for a format whose file alone holds it
+ parse(content: str): UxMap
	// each format: a new map of this class read from content
+ render(canonical: UxMap): str
	// each format: canonical written in this format
+ append_screen(screen: Screen): None
+ find_screen(name: str): Screen
	// raises ScreenNotOnMap when the map has no screen of that name

## ScreenNotOnMap : KeyError
------
+ name: str

## Screen : UxNode

+ Screen(name: str, sequential_order: int, graph: Graph | None = None)
	// its slug (from its name while it is given none), layout, description and chrome_of are set once it is made
	// slug defaults to the name's title slug
------
+ slug: str
+ layout: str
+ description: str
+ chrome_of: Screen | None
	// the screen whose chrome this tab shares
+ chrome_of_name: str
	// that screen's name; blank while it is the chrome of none
+ inactive_tabs: list[str]
+ shows: list[Story]
	// the stories on the screen's graph it shows; each records shownOn this screen
+ shows_scenarios: list[Scenario]
+ story_keys: list[str]
	// the stories it shows as the formats write them, each a link carrying its target: [Story](file#heading) or [Story](#identity)
+ story_links: list[StoryLink]
	// the stories it shows, in order: each link holds its Story once the screen's graph has it, else only its name
+ scenario_keys: list[str]
	// as [Story › Scenario](file#heading) or [Story › Scenario](#identity)
+ domain_terms: list[str]
+ domain_concepts: list[str]
+ image: str
	// a capture of the screen
+ prototype: str
	// the screen's Claude Design artboard; it wins over image wherever both exist
+ regions: list[Region]
	// composition — a region has no screen outside this screen
+ interactions: list[Interaction]
	// the When→Then pairs carried out on the screen that no control sets off; a scenario's steps reach the screen only through interactions' pairs
+ steps_served_alone: dict[str, Any]
	// an old map's fields that link steps on their own (step_keys, step_states, story_steps, item_story_steps), as read; a control holds them too. Every format reads, keeps and writes them (a draw.io callout or a whiteboard card as a line headed by the field, its value as JSON; an older Steps: line reads as step_keys), every copy and the graph's slice carry them, and steps-reach-a-screen-through-pairs reports each until remove_steps_served_alone takes it out
----
+ apply_layout(layout_id: str): None
	// sets layout. The caller appends the regions. This does not create regions
+ append_region(region: Region): None
+ show_story(story: Story | str): None
+ show_scenario(scenario: Scenario | str): None
	// each the node, or a link carrying its target; a bare key is refused (StoryLinkWithoutTarget); each is held once as a StoryLink, and the graph's shows and shownOn edges follow it. A step is never shown alone (StepServedAlone); a map kept as the knowledge graph's slice also holds which steps of its interactions' pairs a screen or a control shows itself (*ShownSteps*, its showsSteps edges), which link, unlink and relink add, take out and change as they do a story's and a scenario's link (*ServedLinks*, *ShownStepLinks*); an old map's fields of steps served alone are kept as read instead (steps_served_alone)
+ append_interaction(interaction: Interaction): None
+ attach_domain_term(term: str): None

## ShownSteps

The steps a screen or a control of a map kept as the knowledge graph's slice shows itself, beside its stories and scenarios (`shown_steps.py`): its `showsSteps` edges, each keeping its step's path, so a reworded step is found again at its place, and what else the edge held, such as where the screen is. A step no interaction of the screen or control carries out is refused (*LinkNotWritable*, by *ShownStepLinks*), and so is any step in a nested map, which holds a step only in an interaction's pair.
------
+ links: list[str]
	// each step by a markdown link to its path; a stale link by the old id the slice names it by
+ unpaired: list[str]
	// the steps no interaction of the node carries out, which a map drawn in another format loses and names in unwritten_links
----
+ named(written: str): str | None
+ step_at(written: str): Step | None
+ pairs(written: str): bool
+ set_to(links: list[str]): None

## StoryLink

A story or scenario a screen shows, or a step of an interaction's pair: the Stories node once it is on the screen's graph, so a renamed story keeps its screens; until then the link the formats store, which always carries its target: a file and heading, or an identity.
------
+ kind: str
	// Story, Scenario, or Step
+ node: Story | Scenario | Step | None
+ key: str
	// the node's key once it holds the node, else the key it was given
+ target: str
	// the file and #heading, or #identity, the link names; a step's is its own identity, else its scenario's with /step-N, its place there
----
+ from_item(kind: str, item: Story | Scenario | Step | str): StoryLink
+ resolved_in(story_tree: StoryTree | None, written_in): Story | Scenario | Step | None
	// finds the node its target or key names in Stories' StoryTree and holds it from then on
+ found_in(written: WrittenStoryNodes, written_in): Story | Scenario | Step | None
	// the node carrying its identity, else the node written at its heading, through the nodes by file a run of links shares

## StoryLinkWithoutTarget : ValueError

A link that names neither a file and heading nor an identity, such as a bare name or key, or a step link naming neither its own identity nor a place in its scenario: refused, naming the link, so no story is joined by matching its words.

## StepPlaceOutOfRange : ValueError

A step link whose place is past the last step of the scenario it names: refused when the link is followed, naming the link and how many steps the scenario has.

## Region : UxNode

+ Region(name: str, sequential_order: int, graph: Graph | None = None)
	// its area is set once it is made
------
+ area: str
+ controls: list[Control]
	// composition
----
+ append_control(control: Control): None

## Control : UxNode

+ Control(name: str, sequential_order: int, graph: Graph | None = None)
	// its control_type, label (its name while it names none) bound_field and bound_property are set once it is made
------
+ control_type: str
	// what the control is on the screen: button, field, list
+ label: str
	// the name when none is given
+ bound_field: str
+ bound_property: str
	// the expose path this control displays. The control does not own the domain value
+ states: list[str]
+ interactions: list[Interaction]
	// composition
----
+ append_interaction(interaction: Interaction): None

## StoryDemoControl : Control

A control that runs story steps in the Story Demo's Play and Interactive modes.

+ StoryDemoControl(name, sequential_order, graph = None)
	// its story fields are set once it is made, or taken from another (`take_story_fields(source)`)
------
+ story_steps: list[StoryStep]
	// read only: the steps of the pairs its interactions carry out, the When then its Thens; Play emphasizes them, Interactive runs the When
+ set_input: str
	// the scenario input this control's value fills
+ item_story_steps: list[StoryStep]
	// read only: the pair of its interaction whose trigger is "each item", which each item of a bound list runs
+ item_value: str
+ item_label: str

## StoryStep

A story step a control runs: its kind (given, when, then) and the step text Stories wrote. Frozen.
------
+ kind: str
+ label: str
----
+ from_value(value: StoryStep | Mapping): StoryStep
	// class operation: a step from a file's {kind, label} object, or the step itself
+ from_values(steps: Iterable[StoryStep | Mapping] | None): list[StoryStep]
	// class operation: each step a file lists, in its order
+ as_dict(): dict

## Interaction : UxNode

+ Interaction(name: str, sequential_order: int, graph: Graph | None = None)
	// its trigger (its name while it names none), effect, destination and pair are set once it is made
------
+ trigger: str
	// the name when none is given
+ effect: str
+ destination: Screen | None
	// association to a screen on the same map
+ destination_name: str
	// that screen's name; blank while it goes to none
+ pair: StepPair | None
	// the scenario's When→Then pair it carries out: the When is what sets it off, the Thens are what it shows; none while it carries out none
+ step_pair: dict
	// the pair as every format writes it, {when, thens}, each a link to the step's path; empty while it carries out none. Set, it reads the pair back
+ state: dict | None
	// where the screen is while the pair runs; none keeps the state it was in
+ example_states: dict
	// each outline row's own state, by the row's node id
+ run_steps: list[StoryStep]
	// the pair as the Story Demo runs it: the When, then each Then
----
+ pair_with(when: Step | str, thens: list[Step | str]): None
	// each step the Stories node or a link to its path; half a pair is refused (HalfStepPair)

## StepPair

One When of a scenario with the Then steps that answer it, an And or But continuing a Then among them (`story_link.py`). An interaction links to a pair, never to a When or a Then alone. Each step is a *StoryLink* to its path. Every read checks a pair with *PairFit*: a When that is no When, a Then that answers another When, a Then of its When left out, or a link that reaches no step stops the read (*NoStepPair*).

+ StepPair(when: StoryLink, thens: list[StoryLink])
------
+ when: StoryLink
+ thens: tuple[StoryLink]
+ links: list[StoryLink]
	// the When's, then each Then's
----
+ of(when: Step | str, thens: list[Step | str]): StepPair
	// class operation; refuses a pair with no When or no Thens (HalfStepPair)
+ from_record(record: {when, thens}): StepPair
	// class operation: the pair a format writes
+ as_record(): dict
	// {when: link, thens: [link, ...]}

## HalfStepPair : ValueError

A pair that names a When and no Then, or Thens and no When: refused, naming it, so a When or a Then is never linked to an interaction alone.

## UxComponent : UxNode

A structural peer of the screens on the map: a transition, a content type, or a nav component.

## Transition : UxComponent

+ Transition(name: str, sequential_order: int, graph: Graph | None = None)
	// joining(from_screen, to_screen) sets the screens it joins; its trigger (its name while it names none) and nav_type are set once it is made
------
+ from_screen: Screen | None
+ to_screen: Screen | None
+ from_name: str
+ to_name: str
	// the names of the screens it joins; blank for a screen it lacks
+ trigger: str
+ nav_type: NavType
	// an action, a tab (drawn dashed on the site map), or a kind a sketch names; saved as the string it is written as
----
+ kind_written_by(adapter: Any): type

## NavType : str

+ NavType.ACTION, NavType.TAB
------
+ is_tab: bool
+ is_named_on_label: bool
	// every kind but an action and a tab, which a drawing writes before the trigger: `[top nav] Check out`
----
+ NavType.from_drawn(kept: str, dashed: bool): NavType
	// the kind a drawn transition keeps by name, else a tab for a dashed line, else an action

## Served

What a screen or a control serves (`ServesStories.served`), in the one notation every text format lists it in: a line
for each kind it serves any of, `Stories: Browse Books · Check Out`, the things joined by ` · `.

+ Served(node: ServesStories)
------
+ stories, scenarios, steps: list[StoryLink]
----
+ kind_headed(heading: str): str
+ serve(kind: str, shown: str): None
+ as_lines(link_text: Callable[[StoryLink], str]): list[str]
+ read_lines(lines: list[str]): None

## ContentType : UxComponent

+ ContentType(name: str, sequential_order: int, graph: Graph | None = None)
------
+ hierarchy: str
+ key_actions: list[str]
----
+ kind_written_by(adapter: Any): type

## NavComponent : UxComponent

+ NavComponent(name: str, sequential_order: int, graph: Graph | None = None)
------
+ ux_type: str
+ destinations: list[Screen]
----
+ kind_written_by(adapter: Any): type

## UxContext : UxNode

+ UxContext(name: str = "context", sequential_order: int = 0, graph: Graph | None = None)
------
+ notes: list[str]
+ invariants: list[str]
----
+ remove(): UxContext
+ emptied(): UxContext

## UxComponentCollection

One kind of *UxComponent* on the map. Appending records the map's edge to the component and renumbers the collection. *Transitions*, *ContentTypes*, and *NavComponents* each accept only their own type.

+ UxComponentCollection(owner: UxNode)
------
----
+ append(component: UxComponent): None
	// raises TypeError for a component of another kind

## ReferencePaths

Ordered paths to story or object-model JavaScript, each stored once.

+ ReferencePaths(paths: Iterable[str] | None = None)
------
----
+ add(path: str): None
+ replace(paths: Iterable[str]): None
+ as_list(): list[str]

---

## Formats

Each format class below is a *UxMap* subclass. It overrides `parse` and `save`, says which files are its own (`map_file_suffixes`, `reads_file`) and what reading a file that is no map fails with (`not_a_map_failures`), and names the node types it is made of (`screen_type`, `region_type`, `control_type`, `story_demo_control_type`, `transition_type`, `content_type_type`, `nav_component_type`), which its reading and `copy_of` make. `render(canonical)` asks the format's own map to copy the map it is given (`copy_of`, an instance method as a story map's is); the copy is detached, keeping the stories each screen shows by key, and writes itself with `save`. Each format's map reads its own file in `parse`, and its screens, regions, and other nodes read their own part of it.

## JsonUxMap : UxMap

The `json` format: the whole map as one JSON document; every other format can round-trip through it. Files: `ux-map.json`, `ux.json`.
------
----
+ parse(content: str | dict): UxMap
	-> from_document(document)
+ from_document(document: dict): JsonUxMap
	// class operation: a new map of this class read from a decoded document
	-> _read_record(data)
- _read_record(data: dict): None
	// its own fields, then each part reading its own record
	-> JsonScreen.from_record, JsonScreen.read_record, JsonTransition.from_record, JsonContentType.from_record, JsonNavComponent.from_record
	Invariant: every screen is on the map before any link to a screen is read, so a transition, a tab, or a destination names a screen that is already there
+ screen_named(name: str): Screen | None
+ render(canonical: UxMap): str
	-> copy_of(canonical).save
+ document(): dict
	// this map: each screen, transition, content type, and navigation component writes its own record; a link to a screen is written as that screen's name; an interaction writes its When→Then pair under `pair`, {when, thens}, only when it carries one out

Its nodes are JsonScreen, JsonRegion, JsonControl, JsonStoryDemoControl, JsonTransition, JsonContentType, and
JsonNavComponent, each writing its own record (`as_record()`) and reading one back (`from_record`). The HTML format's
controls subclass the JSON controls, since the page carries the JSON document.

## HtmlUxMap : JsonUxMap

The `html` format: the mockup review page, product screens on the left and the story explorer on the right, with the JSON map embedded in a `ux-map-json` comment. It is the JSON format inside a page: parse and render ask the JSON format for the document the page carries. Files: any `.html` page that carries the comment.
------
----
+ parse(content: str): UxMap
	-> carried_document(content), from_document
+ carried_document(content: str): dict
	// the JSON document the page carries; raises UxMapNotEmbedded when the page carries no ux-map-json comment
+ save(): str
	// fills templates/html/mockup_shell.html; each HtmlControl writes its own markup and the data attributes the Story Demo runner reads
	-> ExplorerTree(screens).as_json()
	-> JsonUxMap.save

## ExplorerTree

The story explorer's tree of a map (`explorer_tree.py`), which the mockup page carries as `#story-explorer-tree` for
`story-demo/screen-tree.js` to draw; the JavaScript decides nothing about where a screen sits. Each epic of the story
map above the stories the screens show comes in the order the screens first show it; under it come its sub-epics at any
depth that hold a shown story, then the screens under each by the stories they show there, ranked by the first of those
in story-map order. A screen whose stories sit on the epic itself hangs on the epic, and a screen can sit under several
epics. With no story map on the map's graph, the screens are listed flat. Each screen holds its stories, their
scenarios, and their steps, read from the story map through Stories' *StoryTree* (`Stories.story_tree`), which reads the
graph's edges and saved facts, so a graph opened from its save gives the tree a fresh build gives. Each step carries its
screen's `domain_terms` (`domainTerms`), the only words the page underlines.

+ ExplorerTree(screens: list[Screen])
------
+ story_tree: StoryTree | None
	// the story map's tree on the graph of the stories the screens show; none when they show none on a graph
+ screens: list[ExplorerScreen]
	// each screen by the slug the page marks it with, holding the stories it shows
+ nodes: list[dict]
	// epic → sub-epic → screen → story → scenario → step, each with its kind, name, and key
+ screen_keys: dict[str, list[str]]
	// for each screen, the keys the explorer opens to show it: its epic's, its sub-epic's, and its own, where it first sits
----
+ as_json(): dict
	// `{nodes, screenKeys}`, as the page carries it

## HtmlControl : Control, HtmlStoryDemoControl : StoryDemoControl, HtmlControl

The HTML page's controls: `html()` writes a visible affordance for the control type with the data attributes its interactions and the Story Demo runner read.

## UxMapNotEmbedded : ValueError

## DrawioUxMap : UxMap

The `drawio` format: a Site Map page and a Detailed IA page, written through the vendored drawio-ux command line (`drawio_ux.mjs`). Files: any `.drawio` the command line wrote, or one with a Site Map or Detailed IA page.

------
+ cli_timeout_seconds: float
----
+ parse(content: str): UxMap
	// raises UnreadableDrawio when content is not XML; JSON content is read with source json
	-> _read_pages
- _read_pages(root_element: Element): None
	// screens from the Site Map page (DrawioScreen.from_cell), then each screen reads its regions from its own box on the Detailed IA page (DrawioScreen.read_regions, DrawioRegion.from_cell), then the transitions drawn between screens. An edge labelled "there / back" is two transitions
+ render(canonical: UxMap): str
	// copies ux_map into a DrawioUxMap (DrawioScreen, DrawioRegion), which draws itself
- _cli_state(target: str): dict
	// its screens' and regions' own cli_record parts, and its transitions
+ save(): str
	// raises DrawioCliMissing, DrawioCliFailed, or DrawioCliTimedOut

## MarkdownUxMap : UxMap

The `markdown` format: the scope, then the invariants and notes as bullet lists under their own headings. It carries no screens. Files: `ux-context.md`.
------
----
+ parse(content: str): UxMap
	-> ContextFile
+ render(canonical: UxMap): str
+ context_written(text: str, invariants: list[str], notes: list[str]): str
+ context_rewritten(lines: list[str], invariants: list[str], notes: list[str]): list[str]

## MarkdownUxContext : UxContext

The context of a map kept in its context file alone, as a project whose information architecture is kept in markdown keeps it. An edit of it writes the file once, only the lines of the notes and invariants it changes; a rename is refused, since the file writes no name for it.

## ContextFile

A UX context file's lines as a person writes them: each list item is an invariant under the Invariants heading and a note under any other, with the indented lines it goes on to; a paragraph, a sub heading and a block of code are text, no note. A file of plain lines alone has a note on each line. Writing it changes only the lines of the items that differ, each in its own form, and is refused, naming the lines, when other text would change.

------
----
+ with_context(invariants: list[str], notes: list[str]): list[str]
+ with_context_under_headings(invariants: list[str], notes: list[str]): list[str]
+ with_bullets(heading: str, items: list[str]): list[str]

## ClaudeDesignUxMap : UxMap

The `claude_artifact` format at the mockup, the design canvas: one prototype page per screen (`screens/<slug>.dc.html`, the HTML mockup of that screen, opening on it, with every other screen by name so its links read back), and `canvas.json` placing one board per page, each on its own canvas page. Read back, it joins each page's screen into one map, so a mockup goes to the canvas and back whole.

------
+ folder: str
+ page: str
+ width: int
+ height: int
----
+ render(canonical: UxMap): CanvasFiles
	// the canvas's files by path in the version's folder: project/canvas.json and project/screens/<slug>.dc.html
+ files(): CanvasFiles
	-> DesignCanvas.add_page, DesignCanvas.place, DesignCanvas.files
	-> HtmlUxMap.from_document, HtmlUxMap.save
- _page_name(screen: Screen): str
+ parse(content: CanvasFiles | str): UxMap
	-> HtmlUxMap.carried_document
	-> JsonUxMap.from_document
	// raises NotAClaudeDesignCanvas for JSON that places no boards
	// raises ClaudeDesignScreenMissing for a placed screen whose page the canvas does not hold
+ content_beside(canvas_json: Path): CanvasFiles
	// canvas.json and each prototype page in its project folder, which a render reads
+ reads_file(file: Path, text: str): bool
	// a prototype page HTML reads, or a canvas.json placing only screen pages
- _board_of(name: str, title: str, size: ScreenSize = None): CanvasBoard
+ prototype_names(): list[str]
+ names(files = ()): list[str]
+ title(name: str): str
+ page_of(name: str): str
+ pages(files = ()): list[dict]
+ boards(files = (), reserved = 0, sizes = None): dict[str, dict]
	// each over this map's own screens; a board takes its screen's own size from sizes, else width × height

## ClaudeDesignStoryMap

The Claude Design story canvas — the story map, the story explorer, and the screens each story is shown on — is a Stories *DiagramStoryMap* drawn in `claude_design/story_canvas.py`, described in `claude_design/story_canvas.md`. It holds the UX map it is drawn with as a *ClaudeDesignUxMap*, which places the screens, and its *DesignCanvas*, which answers what the canvas project already holds. It is drawn from the session's knowledge graph (*StoryCanvasGraph*); its story explorer opens a class box for each domain term a step links, from its *ClassCards*, and shows each box's examples from its *ExampleTables*, both read from the graph.

## StoryCanvasGraph

The story map a design canvas draws, read from the Stories nodes of the session's knowledge graph (`claude_design/story_canvas_graph.py`), and what the canvas asks the graph about each part it draws: the node it was drawn from, the screens it is shown on (`shownOn`), where each story and scenario is written (the node's *Source*), and the class cards and example tables its steps open. The canvas reads every link it shows from the graph's edges, never from the files the graph was read from. Its scenarios, backgrounds, steps and outline rows are made in the canvas's classes by the Stories practice's *GraphStoryParts*, the one maker the Story UI's map uses too, which also keeps the node each part was made from (`node_of`).

+ StoryCanvasGraph(graph: Graph)
------
+ graph: Graph
+ tree: StoryTree
+ class_cards: ClassCards
	// the card of every class a step of the graph names or invokes, read once
+ example_tables: ExampleTables
	// the examples of every class a card shows, read once
----
+ drawn_on(canvas: StoryMap): StoryMap
	// canvas, holding the graph's epics, sub-epics, stories, backgrounds, scenarios, steps and outline rows; StoryMapNotOnGraph when it holds no epic
+ node_of(part: StoryNode): Node
+ nodes_of(parts: list[StoryNode]): list[Node]
+ shown_on(part: StoryNode, screens: list[Screen]): list[Screen]
	// the screens of the UX map its node's shownOn edges reach, a control's by its screen
+ place_of(part: StoryNode): str
	// where its node is written, as an absolute path:line

## ClassCard

A class as a story explorer class box shows it (`claude_design/class_cards.py`): its name with « » around its stereotypes; its language, the class's `description`; its members, one section for each `concept` they serve, each member's line with the lines a markdown model sets in under it; and each other class it depends on or associates with, by each spelling its text writes, with that class's card key. Each line is read as plain words, without markdown's marks.

+ ClassCard(title: str, language: str, sections: list[dict], links: dict[str, str] = {})
------
+ title: str
+ language: str
	// the definition and the terms the class owns
+ sections: list[dict]
	// `{n: concept, m: [{x: line, d: lines set in under it}]}`, tabs as spaces
+ links: dict[str, str]
+ text: str
	// its language and every member's lines, where the classes it names are found
----
+ shown(): dict
	// `{title, language, sections, links}`, as the explorer's data holds it

## ClassCards

The class card each term a step names a class by opens, read from the knowledge graph, by the class node's id: each class a step `names` through a linked term, keeping the term the link writes, and each class holding an operation the step `invokes`, by its name; with the card of each class those depend on or associate with, so a class a box names opens its own box. Each linked term opens the class its own step's edge names, never a class found by its words: a word linked to Cart in one step and to Line in another opens each step's own class, and a word a step says without a link opens no box.

+ ClassCards(graph: Graph = None)
------
+ MEMBER_EDGES = (participants, owns)
+ ASSOCIATION_EDGES = (dependsOn, associates)
+ MEMBER_TYPE_EDGES = (hasType, returnType)
+ USED_EDGES = (invokes, retrievedUsing)
----
+ read(steps: Iterable[Node]): ClassCards
+ key_of(class_node: Node): str
+ classes(): list[Node]
+ links_of(step: Node): list[list[str]]
	// each term the step's own names edges keep, with its card key
+ used_by(node: Node): list[str]
	// the node ids of the members a step's or example's own invokes and retrievedUsing edges reach
+ shown(): dict[str, dict]
	// each card once, by its key; each member with its id, line, set-in lines, and the classes its own type edges name (l)

## ExampleTables

The examples a story explorer class box shows (`claude_design/example_tables.py`), read from the knowledge graph: read only from its edges, never by matching words: each class a card shows holds the examples that demonstrate it (`demonstratedThrough`): an example a step writes beside a linked term, and each row of a table whose heading or column header links the class; a row each from the row the example saves, named by its name. A step group names the rows of the examples its steps observe themselves (`observes` with no `through_givens` fact), not those a Then observes through its Givens; an outline's rows join the examples of each class a step that fills their placeholders links.

+ ExampleTables(cards: ClassCards)
------
+ rows: dict[str, list[dict]]
	// each class's rows by its card key: table title (t), columns (c), values (v), name (n), the members its example reads (u), the classes its table's headings link (h)
----
+ named_by(steps: Iterable[Node]): dict[str, list[int]]
	// the rows of the examples steps observe, by class, at their places
+ outline(key: str, title: str, rows: Examples): list[int]
	// an outline's own rows among key's, titled by the outline, added once
+ shown(): dict[str, list[dict]]

