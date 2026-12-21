# harness/graph

A *Graph* holds the practices it is given and, for each, a *PracticeNodes*: that practice's part of the graph, a tree of *Node* objects read from source, with its edges and the run of its graph rules; *PracticeGraphRule* checks report *Violation* records, and *SavedGraph* is the graph as `.context/graph.json` keeps it. What a practice gives the graph is its *PracticeReading* (harness/guidance), not a class of this module, and the graph's own jobs sit in parts of their own files: `graph_practices.py` (*GraphPractices*), `load_scope.py` (*LoadScope*), `graph_build.py` (*GraphBuild*, the build that reads files into the graph in the server), `explorer.py` (the explorer's answers), `saved_graph.py`, `model_node.py`, `pattern_overlays.py`. The whole model of this module, internals included, is `harness/graph/.context/graph-populate-model.md`; that document is canonical, and this section shows only the classes other modules use.

- **Purpose:** Turn a working copy into a graph of its practices that rules can check and a person can explore.
- **Seam (terms):** Graph, GraphPractices, PracticeNodes, LoadScope, FormatSettings, CurrentFormat (CDR 0006, `format_settings.py`), Node, NodeIdentity, Source, ModelNode, ModelChildren, ModelReferences, GraphOverlay, PatternOverlays, PracticeGraphRule, RuleCheckContext, Violation, SavedGraph, SavedNode, SavedPractice, SavedGraphOutdated; `schema_sync_paused()` (`model_node.py`), `scanned_files(root, suffixes)`, listed from one walk of each folder kept in the process (`WALKS`, a *KeptWalks*, whose `walked_once` has a call that lists every practice's candidate files walk each folder once), and `skips_folder(name)` (`skipped_folders.py`), `GRAPH_APP_PORTS` (`graph_app.py`); the spec support RuleFixture, RulePair, SchemaRuleRun (`rule_fixture.py`), which each practice's `rules/rule_examples.py` imports
- **Dependencies (one-way):** harness/annotations, harness/agent_tools, harness/installation, harness/mcp, harness/guidance

## Graph

One graph. Builders fill nodes, edges, and rules; the explorer reads the tree. Each of its jobs is a part it makes once and keeps.

+ Graph(practices: Iterable[PracticeGuidance] | None = None)
------
+ << composition >> build: GraphBuild
+ << composition >> practices: GraphPractices
+ scope: LoadScope
+ << composition >> applied_patterns: PatternOverlays
+ << composition >> schema_edges: SchemaEdges
+ << composition >> edges: GraphEdges
+ << composition >> reads: GraphReads
+ folder: str
+ overlays: list[str]
+ saved_file: SavedGraphFile
+ << composition >> format_settings: FormatSettings
	// proposed, CDR 0006
----
+ for_call(call: ToolCall): Graph
+ node(node_id: str): Node | None
+ load_files(folder: str, practices: list[str], files: list[str], overlays: list[str] | None = None, call: ToolCall | None = None): GraphLoaded
+ refresh(paths: list[str], call: ToolCall | None = None): GraphLoaded
+ save_json(): GraphSaved
+ set_overlays(overlays: list[str], call: ToolCall | None = None): AppliedOverlays
	// its message names the patterns applied, and any refused with the patterns the project can use
+ filter: Filter
	// the node types, relationships and overlays every pane shows, one for the session (Increment 3); the practices stay on the GuidanceSelection
+ set_filter(node_types: list[str], relationships: list[str], overlays: list[str]): Graph
	// an MCP tool, graph.set_filter; moves the Session's version, so every pane reads again
+ show_rules: bool
	// whether panes draw violations on their nodes at all; the RulesCollection still chooses which rules count
+ toggle_show_rules(): Graph
	// an MCP tool, graph.toggle_show_rules; moves the Session's version
---<<extends>>--> GraphExplorer
---<<makes its practices with>>--> PracticeCatalogue
---<<gives each practice its part through>>--> PracticeReading
---<<creates>>--> PracticeNodes
---<<creates>>--> GraphPractices
---<<creates>>--> LoadScope
---<<creates>>--> PatternOverlays
---<<creates>>--> GraphBuild
---<<keeps>>--> PracticeGuidance
---<<restores from>>--> SavedGraph
---<<reads the call's session from>>--> ToolCall

## DrawnEdits

The base every view that edits a node of the knowledge graph sends its edits through (EditSending), kept beside the graph's client: the installer writes it into the install's harness/graph beside graph.ts (drawn-edits.ts, with its views in node-edits-views.tsx), from the templates in harness/installation/templates/typescript/harness/graph, whenever it writes node kinds, so apps import it as @cdd/harness/graph/drawn-edits (card 2c07e4fa0690; the person, 2026-12-16: "Shouldn't these be in the same place base node exists and follow the same view architecture"). It holds what the view shows as the graph last read it, with every edit drawn on it that no read has shown yet, so each edit shows the moment it is sent and is kept or taken back by the graph's answer, and the view says Saving, Saved or 'Not saved: reason' with SavingView. A view sets what an edit draws (Drawing) and what its answer says beside Saved (AnswerSaid), each answer's note on a line of its own until the next edit is sent. Generic in what it draws on: the Knowledge Graph's trees (TreeDrawing, carryFirstIds, in the panel's explorer-trees.ts), which lend it to the Node Editor while they show; the Node Editor's own with no tree, which draws nothing (DRAWS_NOTHING); the Story UI's story map (StoryMapClient.edited); and every generated node view, which sends each field save and operation through useEditSending: the sending a page lends (EditsSentThrough), else its own, which draws nothing and shows SavingView under the view, so a practice's view with no hand code says Saving and Saved by itself. A refusal is said once, by the sending. A read that started before the one shown is dropped. No Python object stands behind it.

## NodeView

The base node view every node of the knowledge graph is drawn on (card 602de6204bc1; the person, 2026-12-16: "baseNodView (not generated) -> base Practice view (generated) -> app view"). Written by hand as the template harness/installation/templates/typescript/harness/graph/node-view.tsx, which the installer writes into the install's harness/graph beside graph.ts and DrawnEdits whenever it writes node kinds. It reads the node first and says why a read failed, with Try again (useNodeRead, ReadFailedView), sends each edit a node's view hands it through the base node's sending (useEditSending), drawn at once and said Saving, Saved or 'Not saved: reason', reads the node back once the edit is saved unless the edit answered the node itself, saying a read back that failed apart from a failed save, keeps what the person typed in each field of an edit still saving or refused, so a field shows their words until the edit saves or the page lets every refused entry go (NodeEdited.refused, RefusedEntries; card 5257b958bc64, B5, in place of the Story UI's own StoryMapClient.typedRefused), and gives what the person entered, a field's value or an operation's values (NodeEntry), to the one place a page catches it (EntriesCaughtBy, NodeEntered), such as to send a comment to a chat; the Knowledge Graph's tree gives its adds, renames, removes and moves to the same catch (useEntriesCaught). Each of these is said by a part a practice or an application may set in place of the base's own (NodeViewParts: savingView, readView, entered; card a61f0a433ad0, the person, 2026-12-16: "The base story views need to be sub classed so they fit into their apps"): a practice in client/{practice}-node-view-parts.tsx, kept by hand and written by the installer beside its generated base view, so it survives every install; an application for each practice it draws with NodeViewPartsFor, over the practice's. Each practice's generated base view ({Practice}NodeViewGenerated, in practices/<practice>/<practice>-node-view.tsx) builds on it with the practice's parts and draws it as the practice's; each practice node class's generated {Object}ViewGenerated builds on its practice's base view and draws only its own fields and operations; each application's view (the Story UI, the Knowledge Graph, the Node Editor) builds on those. Only practice node classes, those the knowledge graph holds, are drawn on it.

## RefusedEntries

What a page lets go of at once: what the person typed in each refused edit of every node view drawn inside it (NodeEdited.refused), let go together when the person dismisses the failure that said why it was not saved, or a Retry saves it, so each field shows what its node holds again (card 5257b958bc64, B5). Lent to the node views with RefusedEntriesKeptBy, beside node-view.tsx in the same template; the Story UI's canvas lends one per page. A node view drawn with none lets go only of what it sent itself, once that saves.

## GraphExplorer

`@hosted_only`, extended by *Graph*: the explorer's queries, published as the graph's own tools under the toolset name `graph`. Each query makes a *Filter* for the *FilterRequest* its call sends, so no filter stays chosen on the server between calls.
------
----
+ overlay_of(folder: str): Overlay
+ practice_names(): list[str]
+ inventory(): Inventory
+ filter_choices(practices: list[str], node_types: list[str], practices_before: list[str] | None = None): FilterChoices
+ source(node_id: str): NodeSource | None
+ source_members(): list[NodeSource]
+ return_nodes(filter: FilterRequest | None = None): list[FilteredNode]
+ explorer_trees(filter: FilterRequest | None = None): list[ExplorerEntry]
+ explorer_branch(node_id: str, filter: FilterRequest | None = None): ExplorerEntry | None
+ made_in_tree(nodes: list[Node]): list[MadeInTree]

+ changed_in_tree(node_id: str): list[MadeInTree]
---<<creates>>--> Filter
---<<creates>>--> FilterChoices

## GraphPractices

The practices one graph holds, which the graph makes once and keeps (`graph.practices`): code that knows a practice's class reaches it by that class, and only a call that names a practice by its key looks it up by key.

A practice whose class subclasses another practice the graph holds, and reads with the same kind of reading, shares that practice's reading and formats (`shares_reading_of`), so the graph makes one reading for each kind and reads each file once; it is kept in `sharing`, which `named` and `of` also answer, and `of(Bdd)` is BDD itself, never Agent BDD.

+ GraphPractices(graph: Graph, held: Iterable[PracticeGuidance], sharing: Iterable[PracticeGuidance] = ())
------
+ held: dict[str, PracticeGuidance]
+ sharing: dict[str, PracticeGuidance]
+ opened: dict[str, PracticeGuidance]
+ chosen: list[PracticeGuidance]
+ roots_by_key: dict[str, Path]
----
+ named(key: str): PracticeGuidance
+ of(kind: type): PracticeGuidance
+ loaded(kind: type): PracticeGuidance | None
+ part_of(practice: PracticeGuidance): PracticeNodes
+ choose(roots: dict[PracticeGuidance, Path]): None
+ open_chosen(): None
+ reopen(saved: SavedGraph, folder: Path): None
+ hold(saved: SavedGraph, folder: Path | None): None
+ rebuild_trees(): None
---<<keeps>>--> PracticeGuidance
---<<reads the part of a practice from>>--> PracticeNodes
---<<restores each practice from>>--> SavedGraph
---<<raises>>--> UnknownPractice

## GraphReads

What a graph reads, and when (`graph.reads`): open it on a folder by names, the one way a graph is read (`open_names`, which `Graph.load_json` calls through `load_saved`), from its saved graph when it can use it, else from the files holding the hierarchy; open the files of the nodes a view opens (`open_files`); load its practices' session roots or some files; refresh the files an action wrote; apply pattern overlays. Each read runs alone, in the process that holds the graph (CDR 0008). The graph's load tools choose what to read while they hold its lock (`changing`).

+ GraphReads(graph: Graph)
------
+ << association >> graph: Graph
----
+ changing: RLock
----
+ open(folder: Path): None
+ edited_files(): GraphLoaded
+ practice_roots(): GraphLoaded
+ refresh(paths: list[str], checks: bool = True): GraphLoaded
+ refreshed(paths: list[str], checked: Path, joins: bool = False, practices: list[str] | None = None): int
+ apply_overlays(overlays: list[str]): Graph
+ made_current_waiting(practices: list[str], files: list[Path] | None): None
+ open_names(folder: Path): GraphRebuilt | None
- _manifest_before_read(sources: GraphSources): GraphManifest
---<<runs each BuildTask on>>--> GraphBuild
---<<creates>>--> LoadScope

## PathsOpened

The paths whose files GraphReads.open_path read, kept while the graph holds the same files and nothing it holds changed since (GraphBuild.revision): a path asked again reads nothing, where working its files out again walked the story folders of every story a screen links for each look-up of it, as an edit's load, its writes before the answer and the drawing after it each make (card 4a59321f0013).

## GraphSynch

One `graph.synch`: it writes every change the change log keeps that an active format has not written, in turns of half a second. Before each turn it has the graph's reads make current, in one read of each practice, the files the waiting changes were made in, and it holds the turn edits take only while it writes, so an edit that waits is made between two of its turns. It keeps what it has written and the formats whose write failed, and answers what still waits.

## PracticeNodes

One practice's part of the graph that holds it: the root node its explorer tree starts from, the folder its source is read from, and its nodes, which it holds itself by type and by id. The graph makes one for each practice it holds and gives it to the practice, which reads it as `practice.reading.in_graph`.

+ PracticeNodes(graph: Graph, practice: PracticeGuidance)
------
+ << association >> graph: Graph
+ << association >> practice: PracticeGuidance
+ << composition >> edge_index: EdgeIndex
+ << composition >> rule_run: PracticeRuleRun
+ << composition >> loading: PracticeLoading
+ << composition >> restore: PracticeRestore
+ source_root_path: Path | None
+ source_root: str
+ root: Node
+ node_types: list[str]
----
+ nodes(type: str | None = None): list[Node]
+ nodes_read_now(type: str | None = None): list[Node]
+ node(node_id: str): Node | None
+ holds(node_id: str): bool
+ offer_node_types(types: Iterable[str]): None
+ add(node: Node, node_id: str, location: Location): Node
+ add_file(type: str, relative: str, name: str): Node
+ hold(node: Node): None
+ release(node: Node): None
+ drop(dropped: set[int]): set[int]
+ let_go_of_group(group: Node): None
+ cut_ties(): None
+ put_in_source_order(): None
+ unused_node_id(type: str, name: str): str
+ file_named_by_tools(node: Node): str
+ file_read_from(node: Node): str
+ held_ids(): dict[str, Node]
+ held_since_ids(before: dict[str, Node]): list[Node]
---<<keeps>>--> Node
---<<creates>>--> Source
---<<creates>>--> EdgeIndex
---<<creates>>--> PracticeRuleRun
---<<creates>>--> PracticeLoading
---<<creates>>--> PracticeRestore

## PracticeLoading

What a load, a refresh, or a restore does to the nodes one practice holds (`practice.reading.in_graph.loading`): open the practice on a root with its root node alone, close it, let go of its nodes for good with each node's ties to the others cut, as the graph is let go of or holds a saved graph's nodes in their place, so reference counting frees them though the graph is frozen out of the collector's reach (card 31d5f328a751), and drop the nodes read from files read again.

+ PracticeLoading(part: PracticeNodes)
------
+ << association >> part: PracticeNodes
----
+ open(root: Path | None): None
+ close(): None
+ let_go(): None
+ forget_files(files: Iterable[Path]): set[int]
+ from_root(files: Iterable[Path]): set[str]

## LoadScope

The folder one load or refresh reads, and the files it is limited to; the graph keeps the scope of the read it last made (`graph.scope`), which the practices' readers ask while they read.

+ LoadScope(folder: Path | None, named: Iterable[Path] | None = None)
------
+ folder: Path | None
+ named: list[Path] | None
+ edited_files: list[Path] | None
+ folders: list[Path] | None
----
+ of_paths(folder: Path, paths: Iterable[str], skipped: frozenset[str] = frozenset()): LoadScope
+ refreshing(paths: Iterable[str]): LoadScope
+ source_files(root: Path, suffixes: set[str]): list[Path]
---<<lists files with>>--> scanned_files

## Node

children is the list its tree's populate writes on this node. Direct edges are the children; grouped and relationship edges sit under one child named for the kind. *NodeIdentity* (`type`, `node_id`, `name`) is what a node is called, as one value.

+ Node(practice: PracticeGuidance, identity: NodeIdentity, source: Source)
------
+ << association >> practice: PracticeGuidance
+ type: str
+ node_id: str
+ name: str
+ << composition >> source: Source
+ stage: str
+ data: dict
+ << aggregation >> children: list[Node]
+ parent: Node | None
+ << composition >> tree: NodeTree
+ graph_facts: tuple[str, ...]
+ facts: dict
+ graph: Graph
+ schema: PracticeSchema
+ fidelity: FidelityGuidance | None
+ fidelities: list[FidelityGuidance]
+ rules: GraphRulesCollection
+ file_language: str | None
+ places: dict[str, Location]
+ failed_rules: list[str]
+ passing_rules: list[str]
+ all_places: list[tuple[str, Location]]
+ file_named_by_tools: str
+ removal_question: str
----
+ set_fact(key: str, value): None
+ get_fact(key: str, default = None): None
+ merge_fact(key: str, values: list): None
+ has_fact(key: str): bool
+ forget_rules(): None
+ cut_ties(): None
+ place(file: str, start_line: int, end_line: int): None
+ written_at(location: Location): None
+ place_in(file: str): Location | None
---<<creates>>--> NodeTree
---<<reads its part of the graph from>>--> PracticeReading
---<<calls changed on>>--> PracticeNodes
---<<calls from_parent on>>--> GraphEdges
---<<reads schema from>>--> PracticeRuleRun
---<<creates>>--> GraphRulesCollection

## NodeTree

One node's place in its practice's explorer tree (`node.tree`): it puts the node under its parent and the nodes its edges lead to under it, takes it out again for a rebuild, letting go of the groups it made under the node, which the next placing makes again, takes it out for good as the graph lets go of the node (`cut_ties`), and writes the node's entry with the entries below it.

+ NodeTree(node: Node)
------
+ << association >> node: Node
----
+ populate(parent: Node | None = None): None
+ leave(): None
+ cut_ties(): None
+ rebuild(): None
+ serialize(seen: set[str] | None = None, via: Node | None = None, stack: set[str] | None = None, label: str = ""): ExplorerEntry
---<<calls from_parent on>>--> GraphEdges
---<<creates>>--> ExplorerEntry
---<<creates>>--> PlaceLabels

## ModelNode : Node

Base model object for one practice. An object made without a graph is detached: it belongs to no practice and records no edge until a practice adopts it with its whole tree (`join`) or an owner on a graph takes it as a part.

+ ModelNode(name: str, sequential_order: int, graph: Graph | None = None)
------
+ sequential_order: int
+ has_source_file: bool
+ node: ModelNode
+ << association >> graph: Graph
----
+ practice_kind: type
+ semantic_type(): str
+ finish_building(): None
+ keeps_list(listed: ModelChildren | ModelReferences): None
+ attach(child, kind: str): None
+ join(practice): None
+ subtree(): list[ModelNode]
+ batch_schema_sync(): Iterator[None]
+ schema: NodeSchema
	// what its node type allows, read from its practice's model/schema.yaml (Increment 3, the generic node editor)
+ add_child(node_type: str, name: str): ModelNode
	// an MCP tool, model-node.add_child: allowed only for a type in schema.child_types, and carried out by the practice's own type-safe operation for that type, such as Epic.new_story, so a story under a step is refused
	---<<raises>>--> NodeTypeNotAllowed
+ set_property(name: str, value: str): ModelNode
	// an MCP tool, model-node.set_property: allowed only for a property in schema.properties, carried out by the practice's own edit for it, such as Story.change_actor, else by changing the field
	---<<raises>>--> PropertyNotAllowed
---<<joins a practice through>>--> GraphPractices
---<<calls add on>>--> PracticeNodes
---<<calls record on>>--> GraphEdges
---<<calls held on>>--> SchemaEdges
---<<keeps>>--> ModelChildren
---<<keeps>>--> ModelReferences
---<<creates>>--> Source
---<<raises>>--> ModelDetached

## NodeSchema

The *NodeSchema* is what one node type allows, read from its practice's `model/schema.yaml`: the child types it may hold, the properties it carries, and the node tools its practice publishes for it. It is the one list the generic node editor offers from, so a pane offers only what the practice allows, and a ModelNode refuses anything else.

+ NodeSchema(practice: PracticeSchema, node_type: str)
------
+ node_type: str
+ child_types: list[str]
	// such as an epic's sub-epic and story
+ properties: list[str]
	// each property the schema gives the type, such as a story's actor
+ edits: list[str]
	// the node tools its practice class publishes for the type, such as epic.new_story and story.change_actor
---<<reads>>--> PracticeSchema

## JudgedRelationship

One relationship a schema type gives its nodes, as the conforms-to-schema rule judges it: the owner type, the field that names it, the node types it may lead to, and the schema that writes it. *RequiredRelationship* is one every node of the type must have, and *SingleRelationship* one that leads a node to one node at most; each says what a node breaks of it. Whether a required one is due at the fidelity worked and asked of one node, which its practice's reader may exempt (`exempt_relationships`), is answered in one place, `PracticeSchema.requires`: the rule and an edit of links (*LinkEdit*) both read it there, so no edit writes what the rule then reports.

------
----
+ findings(context: RuleCheckContext): list[Finding]
+ fault_of(node: Node, context: RuleCheckContext): str

## SingleRelationship : JudgedRelationship

One relationship a schema lets lead a node to one node at most, written alone in `model/schema.yaml` (`root: entityRoot`) instead of as a list (`PracticeSchema.limits`). A node that leads to two or more by it breaks it, at every fidelity.

## CountedRelationship : JudgedRelationship

One relationship a schema writes a cardinality for (`operations: cddAgenticOperation [1..*]`), with the count it allows, the types as the schema writes them, and whether it narrows the base type's attribute of the same name, its comment starting `from` (`PracticeSchema.counts`). A node breaks it by leading to a node of a type it does not name, or, once it leads to one of them, by leading to fewer or more than the count. No node at all is *RequiredRelationship*'s finding, and more than one where the count allows one is *SingleRelationship*'s, so no gap is reported twice. Only the cdd_tool pattern's schemas write cardinalities, so no other practice's nodes are judged by it.

## NodeTypeNotAllowed : ValueError

An add of a child type the parent's schema does not allow, such as a story under a step. It names the node, the type asked for and the types the node allows.

+ NodeTypeNotAllowed(node: str, node_type: str, allowed: list[str])

## PropertyNotAllowed : ValueError

A change of a property the node's schema does not give it. It names the node, the property and the properties the node allows.

+ PropertyNotAllowed(node: str, name: str, allowed: list[str])

## ModelChildren : list

The list of the parts an owner is made of. Appending a part makes the owner its parent and records the edge.

+ ModelChildren(owner: ModelNode, kind: str)
------
+ << association >> owner: ModelNode
+ kind: str
----
+ append(item): None
+ extend(items: Iterable): None
+ insert(index: int, item): None
+ pop(index: int = -1): None
+ refill(incoming: Iterable): None
+ reconcile(sources: Iterable, load: Callable): None
+ put(child: ModelNode, before: str = ""): None
+ made(child: ModelNode): ChildMade
---<<calls attach on>>--> ModelNode
---<<calls detach on>>--> ModelNode

## ModelReferences : list

The list of model objects an owner refers to without owning them, such as the stories an increment delivers; each one is a relationship edge.

+ ModelReferences(owner: ModelNode, kind: str)
------
+ << association >> owner: ModelNode
+ kind: str
----
+ append(item): None
+ extend(items: Iterable): None
+ insert(index: int, item): None
+ pop(index: int = -1): None
+ refill(incoming: Iterable): None
+ record_all(): None
---<<calls refer on>>--> ModelNode
---<<calls detach on>>--> ModelNode

## Source

Source text Monaco displays: file, start and end line, and text with each call marked.

+ Source(path: str, line_start: int, line_end: int, root: str = '')
------
+ file: str
+ start_line: int
+ end_line: int
+ root: str
+ calls: list[Call]
+ text: str
+ contents: str
----
+ whole_file(relative: str, root: str): Source
+ load_calls(raw: str): None
+ insert_calls(raw: str): str
+ align_to_label(label: str): None
+ widen_to_call_close(): None
+ align_to_example_export(root: str, name: str, files: Iterable[Path]): None
---<<keeps>>--> Call

## FormatSettings

**Proposed (card b9bffb4035aa, CDR 0006).** For each fidelity of each practice, the one current format group the graph reads its nodes from and writes their edits to, and the formats each group is written in, settled from CDD's own defaults, the fidelity's guidance and the project's `.context/config.json` `formats` section (every practice, one practice, one practice at one fidelity). Code is written in the languages the config names, or the ones the repository's files are in when it names none; a diagram in the tools the config names, `drawio`, `miro` or `claude_artifact` (a Claude Whiteboard board or the Claude Design canvas). The session's format choices and the Render action ask it which formats a group writes; every format outside the current group is rendered from the graph and never read into it. The whole design is in `graph-populate-model.md`, section *Formats: one current format read, every other format rendered*.

+ FormatSettings(config: ContextConfig, root: Path)
------
----
+ current_of(fidelity: FidelityGuidance): CurrentFormat
+ formats_of(fidelity: FidelityGuidance, group: str): list[Format]
+ render_formats_of(fidelity: FidelityGuidance, switched_on: list[Format]): list[RenderFormat]
---<<reads>>--> ContextConfig
---<<asks>>--> LoadScope
---<<creates>>--> CurrentFormat
---<<creates>>--> RenderFormat

## CurrentFormat

**Proposed (CDR 0006).** The one format group a fidelity's nodes are read from and written to, with the formats of it the project writes; only the code group names several, one for each language, since each is its own files.

+ CurrentFormat(fidelity: FidelityGuidance, group: str, formats: tuple[Format, ...])
------
+ group: str
+ formats: tuple[Format, ...]
----
+ reads(file: Path): bool

## GraphOverlay

What one pattern gives the graph on top of the practices: the nodes it reads and the rules it adds to each practice, which live in `<pattern>/practices/<practice>/rules`. A pattern makes its overlay once and keeps it as `graph_overlay`.

+ GraphOverlay(pattern: Any)
------
+ << association >> pattern: PracticeGuidance
+ name: str
+ direct_kinds: frozenset[str]
----
+ display_of(kind: str): str
+ read(graph: Graph): None
+ practice_file(practice_key: str, name: str): Path
+ rules_for(practice: Any): dict[str, PracticeGraphRule]
---<<finds rules with>>--> PracticeReading
---<<loads>>--> PracticeGraphRule

## PatternOverlays

The pattern overlays one graph applies. The patterns package registers its pattern classes here when it is imported, and each graph makes each pattern once, the first time it applies it or reads its schemas, so the graph never imports a pattern.

+ PatternOverlays(overlays: list[str] | tuple[str, ...] = (), registered: ClassRegistry = REGISTERED_PATTERNS, session: OverlaidSession | None = None, project: Path | None = None)
------
+ every: list[PatternOverlay]
	// every pattern the project works with, applied or not: what `session.pattern_overlays` offers a person
+ [key: int | str]: PatternOverlay
+ paths: list[str]
+ patterns: list[PracticeGuidance]
+ refused: list[str]
	// each overlay apply was asked for that names no registered pattern holding practices, by name or by its folder: a pattern the project does not list, a name that is no pattern, another project's pattern folder; none of it is applied
+ graph_overlays: list[GraphOverlay]
+ every_graph_overlay: list[GraphOverlay]
+ available: list[str]
----
+ register(*pattern_classes): None
+ apply(overlays: list[str] | tuple[str, ...]): None
+ add_from_folder(folder: str): PatternOverlay
	// pattern-overlays.add_from_folder: lays the pattern the folder keeps on the session's graph; NotAPatternError for a folder that keeps none
+ choose(names: list[str]): PatternOverlays
	// pattern-overlays.choose: exactly these, kept in session.json, laid on the session's graph, the guidance version raised; a graph's own overlays, kept by no session, refuse it
+ checks_of(practice: Any, overlays: list[str] | None = None): dict[str, PracticeGraphRule]
+ root_of(overlay: str): Path
	// what the explorer's overlay_of asks of a folder; apply chooses only registered patterns
- _with_bases(name: str, patterns: list[PracticeGuidance], seen: tuple[str, ...]): None
	// Put the pattern called name on patterns after each pattern it builds on, each once; seen are the patterns that build on it, so a pattern that builds on itself through others stops there.
---<<creates>>--> PracticeGuidance
---<<reads graph_overlay of>>--> GraphOverlay
---<<finds the folder of a pattern with>>--> class_folder

## PatternOverlay

One pattern a session can lay on its graph, such as cdd_tool, published as `pattern-overlay`.

+ PatternOverlay(overlays: PatternOverlays, name: str)
------
+ name: str
+ icon: str
+ folder: str
+ applied: bool
----
+ apply(is_applied: bool = True): PatternOverlay
	// lays it on beside those applied, or takes it off

## PracticeGraphRule

One graph rule: the node types it checks and what it reports on a node or on the whole practice.

------
+ slug: str
+ node_types: tuple[str, ...]
+ reads: EarlierReads | None
	// what check_practice reads of its practice; a refresh runs it again only when its change there (ChangeSoFar)
	// reaches that, and a node read again keeps what it found on the node it replaces, at the lines it moved to;
	// none runs it on every refresh. ConformsToSchema and IncreaseReusePerStory also run when what they last checked
	// against changed: the fidelity's stage and the practices held, or the count of stories
+ checks_each_node: bool
----
+ check(node, context: RuleCheckContext): list[Finding]
+ check_practice(context: RuleCheckContext): list[Finding]
+ changed_by(change: ChangeSoFar, practice): bool
+ applies_to(node_type: str): bool
---<<checks a node within>>--> RuleCheckContext

## RuleCheckContext

The practice one load checks, the graph that holds it, and the folder its source was read from.

+ RuleCheckContext(practice, source_root: Path | None)
------
+ << association >> practice: PracticeGuidance
+ << association >> graph: Graph
+ source_root: Path | None
----
+ index(kind: type): None
+ targets(node, kind: str): list
+ nodes(type: str | None = None): list
+ edges(kind: str): list
+ node(node_id: str): None
+ child_count(node, edge_kinds: tuple[str, ...]): int
+ children(node, edge_kind: str): list
+ node_data(node): dict
---<<calls nodes on>>--> PracticeNodes
---<<calls edges on>>--> PracticeNodes
---<<calls from_parent on>>--> GraphEdges
---<<calls node on>>--> Graph

## Violation

A rule broken at one place: the rule and the practice that checks it, the node it was found on, what that node is (`Operation `checkout``), the file and lines, the message, and how severe it is. A violation found on a graph node is a *NodeViolation*, which holds the node's rule that found it (`NodeViolation.at_node`).

+ Violation(found_by: FoundBy, message: str, location: Location = NOWHERE)
------
+ rule: str
+ practice: str
+ node_id: str
+ subject: str
+ location: Annotated[str, SourceFile]
+ line: int | None
+ end_line: int | None
+ message: str
+ severity: str
+ source: list[SourceLine]
+ described: str
----
+ from_data(data: dict): Violation
+ by_rule(violations: list[Violation]): dict[str, list[Violation]]
+ is_under(prefixes: list[str]): bool
+ quoted_from(location: str, source: Source): Violation
---<<annotated with>>--> SourceFile
---<<keeps>>--> SourceLine

## SavedGraph

Every practice a folder's saved graph keeps, with the pattern overlays it was loaded with. A graph kept for the files a validate checks also names the folders of the other files the graph held (`held_beside`).

+ SavedGraph(overlays: list[str], practices: dict[str, SavedPractice], held_beside: list[str] | None = None)
------
+ overlays: list[str]
+ << composition >> practices: dict[str, SavedPractice]
+ held_beside: list[str]
+ document: dict
+ text: str
----
+ from_graph(graph: Graph, files: list[str] | None = None): SavedGraph
+ from_document(document: dict, source: str = ''): SavedGraph
+ from_text(text: str, source: str = ''): SavedGraph
+ from_file(path: Path): SavedGraph
+ from_nodes(nodes: list[dict]): SavedGraph
+ from_violations(violations: list[Violation], overlays: list[str] | None = None): SavedGraph
+ of_practices(keys: list[str]): SavedGraph
+ merged_over(older: SavedGraph | None): SavedGraph
+ holds(practice_roots: dict[str, Path], overlays: list[str]): bool
+ violations(practices: list[str] | None = None): list[Violation]
---<<reads practices of>>--> Graph
---<<creates>>--> SavedPractice
---<<raises>>--> SavedGraphOutdated

## SavedPractice

One practice as the saved graph keeps it: the folder its source was read from, the facts about the practice as a whole, its nodes, its edges, and the violations its rules found.

+ SavedPractice(name: str, source_root: str, root_facts: dict, nodes: list[SavedNode], edges: list[SavedEdge], violations: list[Violation])
------
+ name: str
+ source_root: str
+ root_facts: dict
+ << composition >> nodes: list[SavedNode]
+ << composition >> edges: list[SavedEdge]
+ violations: list[Violation]
+ violations_by_node: dict[str, list[Violation]]
+ record: dict
----
+ from_practice(practice: PracticeGuidance, files: list[str] | None = None): SavedPractice
+ from_record(name: str, record: dict): SavedPractice
+ root_in(folder: Path | None): Path | None
---<<reads nodes and edges of>>--> PracticeNodes
---<<creates>>--> SavedNode
---<<creates>>--> Violation

## SavedNode

One node as the saved graph keeps it: what it is, where it sits in its file, its stage, and its facts.

+ SavedNode(node_id: str, name: str, type: str, practice: str, file: str, line: int, end_line: int, stage: str, facts: dict)
------
+ node_id: str
+ name: str
+ type: str
+ practice: str
+ file: str
+ line: int
+ end_line: int
+ stage: str
+ facts: dict
+ record: dict
----
+ from_record(record: dict): SavedNode

## SavedGraphOutdated : Exception

A saved graph in another shape than this code writes. Load the working copy again to replace it.

+ SavedGraphOutdated(source: str, version: object)
------
----

## RuleFixture

Spec support: fixture files written to a folder of their own and read by one practice, the way a live load reads a working copy, so a rule is checked on the nodes the practice really reads.

+ RuleFixture(practice_class: type, files: dict[str, str])
------
+ context: RuleCheckContext
----
+ read_only(paths: list[str]): None
+ hits(rule): list[str]
---<<creates>>--> Graph
---<<creates>>--> RuleCheckContext

## RulePair

Spec support: a rule's failing fixture and its repaired fixture; the rule must flag the first and pass the second.

+ RulePair(rule, faulty: RuleFixture, repaired: RuleFixture)
------
----
+ check(): None
---<<checks>>--> RuleFixture

## SchemaRuleRun

Spec support: one rule's findings over one practice's nodes, as the graph's own check records them when validate runs it.

+ SchemaRuleRun(rule, context: RuleCheckContext)
------
----
+ hits(): list[str]
+ node_hits(node): list[str]
---<<reads nodes through>>--> RuleCheckContext

## GraphDelta

What one main commit changed in the knowledge graph, read from git's diff of the two saves of graph.json the graph history keeps for it and the commit before: the nodes added and removed, the nodes only renumbered (a node whose id changed only by its line, card 6e1e48157140), each node's measures changed, and the violations added and removed by rule.

------
----
+ {static} read_from(history_commit: str, message: str, diff: list[str]): GraphDelta
