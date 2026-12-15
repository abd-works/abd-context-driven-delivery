# Graph

`Graph` reads a working copy into the practices it holds: the `PracticeGuidance` objects it is given, which a session gives from its own practices and a graph no session holds makes with `PRACTICE_CATALOGUE.create_all`. Each practice holds the graph (`practice.graph`), and the graph keeps every practice's nodes and edges itself, indexed by the practice. The graph names no practice: each practice's `PracticeGuidance` class says what the graph reads from it, and each pattern is a *PracticeGuidance* that makes its `GraphOverlay` once and keeps it as `graph_overlay`; the graph holds one *PatternOverlays* (`graph.applied_patterns`), which makes each pattern its overlays name once, when its overlays are set, so the practices depend on the graph and never the other way round.

A practice reader parses its files with the practice's own model and adds each parsed object (a class, an operation, a story, a spec's observation) to its practice in the graph as the node itself (`practice.reading.in_graph.add(node, ...)`), so a rule reads its measurements from the same object the explorer shows. A node with no parsed object behind it, such as a story's example or a LERN tier file, is a plain `Node` made with `practice.reading.in_graph.add_named`. Edges are recorded through the graph's *GraphEdges* (`graph.edges.link`, `.relate`, `.group`), on the parent's practice; an edge's place under its parent in the explorer tree comes from `_EDGE_ORDER`.

A load runs in this order (`GraphBuild._read_working_copy` in `graph_build.py`): each practice's reading part `read`s, in the order its `reads_after` needs, and links its nodes to the nodes of the practices it read after; then each applied overlay `read`s; then each practice's `reading.in_graph.rule_run.check()` runs its checks and records each finding as a `Violation` on its node; then each practice `rebuild_tree`s. `save_json` writes the result to `{folder}/.context/graph.json`, and a later `load_working_copy` reads that file back instead of parsing when it is still current.

A node's id is `{practice}:{type}:{file or folder}:{name}`, with the owning class or operation added when the name alone is not unique. The practice sections below give each one.

---

## Graph

The toolset the graph tools run on. A session holds one (`Session.graph`), with the session's practices in it; each project's cdd runtime also holds one for calls that work in no session. Annotated `@language_adapter(language="typescript")`, so the explorer app calls the same operations through the generated `GraphClientGenerated`. Each of its jobs is a part it makes once and keeps; its MCP operations are the one entry and hand each job to its part. It extends *GraphExplorer*, the `@hosted_only` class whose queries are published under the toolset name `graph` too. The call a tool answers stops here: a tool says whether its build runs apart, in a worker process (`call.request.answers_a_chat`), and hands its reads that word.
------
+ practices: GraphPractices
	// the practices it holds, those a load reads, and those open now
+ scope: LoadScope
	// the folder and files of the load or refresh it last made; each read makes its own
+ build: GraphBuild
	// loads, refreshes, and rule runs, here or in a worker for a chat's call
+ schema_edges: SchemaEdges
+ applied_patterns: PatternOverlays
+ overlays: list[str]
	// pattern overlay roots, each a folder holding practices/; setting them holds the pattern each one is and asks it for its GraphOverlay
+ folder: str
	// the loaded folder; graph.json lives in its .context
+ << composition >> file_texts: FileTexts
	// the text of each file its nodes are written in, kept once for the nodes' line edits (ModelNode.lines)
+ << composition >> format_settings: FormatSettings
	// (proposed, CDR 0006) the current format each fidelity is read from, and the formats each group is written in
+ << composition >> render_stamps: RenderStamps
	// (CDR 0006) all it keeps of each drawing its nodes' edits drew; synch takes each one changed by hand as it is first
----
+ Graph(practices=None)
	// holds practices, each of which then holds this graph and its PracticeNodes; with none, a set of its own from PRACTICE_CATALOGUE.create_all(fidelity=None)
+ reads: GraphReads
	// what the graph reads and when, each read run alone; every load tool hands its call to it in one line
+ for_call(call): Graph
	// the call's session's graph, so every graph tool a call in that session makes runs on it
+ node(node_id): Node | None
+ link(kind, parent, child, display="direct"): None
	// -> record(EdgeType.from_kind(kind, display), parent, child)
+ record(edge_type, parent, child): None
	// on practices.part_of(parent.practice)
+ edges_from(kind, parent): list[Edge]
+ direct_parent(child): Node | None
+ load_working_copy(folder, practices, database=None, overlays=None, force=False, call=None): GraphLoaded
	// @mcp. holding reads.changing, chooses the scope, the practices' roots, and the overlays, then -> reads.load(force, apart)
+ load_practice_roots(call=None): GraphLoaded
	// @mcp. -> reads.practice_roots(apart)
+ load_files(folder, practices, files, overlays=None, call=None): GraphLoaded
	// @mcp, /load-files. holding reads.changing, scope = LoadScope.of_paths(folder, files), then -> reads.edited_files(apart); never touches the saved graph
+ refresh(paths, call=None): GraphLoaded
	// @mcp. -> reads.refresh(paths, apart)
+ save_json(): GraphSaved
	// @mcp. -> saved_file.save(SavedGraph.from_graph(self)); practices already saved and not loaded now stay
+ saved_file: SavedGraphFile
+ set_overlays(overlays, call=None): AppliedOverlays
	// @mcp. -> AppliedOverlays(reads.apply_overlays(overlays, apart)), which names the overlays now applied

## GraphExplorer

`@hosted_only`, extended by *Graph*: the explorer's queries, published as the graph's own tools under the toolset name
`graph`. Each query makes a *Filter* for the *FilterRequest* its call sends, so no filter stays chosen on the server.
------
----
+ overlay_of(folder): Overlay
	// @mcp. raises GraphFailure when the folder and its parents hold no practices/
+ practice_names(): list[str]
	// @mcp. the key of every practice the graph holds
+ inventory(): Inventory
+ filter_choices(practices, node_types, practices_before=None): FilterChoices
+ source(node_id): NodeSource | None
+ source_members(): list[NodeSource]
+ return_nodes(filter: FilterRequest | None = None), explorer_trees(filter=None), explorer_branch(node_id, filter=None)
	// @mcp. explorer_trees sends each root with the entries below it closed; explorer_branch sends one
	// entry's next level, so the page reads only the levels a person opens; each is an ExplorerLevel, built only
	// for the level sent, the same answer as serialize(...).kept_by(filter).opened()

## GraphReads (graph_reads.py)

What a graph reads, and when: the graph makes it once and keeps it (`graph.reads`). It holds the lock that runs a load,
a refresh, and a write alone (`changing`), since calls in one session can arrive at once. `apart` says a build runs in a
worker process; the graph's tools work it out from the call they answer.

+ GraphReads(graph)
------
+ changing: RLock
----
+ open(folder): None
	// every practice rooted on folder, holding its root node alone
+ open_saved(folder): None
	// open, then hold the saved graph's practices on their saved roots
+ load(force, apart): GraphLoaded
	// the chosen practices from the saved graph when it holds them, else read and saved
+ edited_files(apart): GraphLoaded
	// build from only the edited files the scope names
+ practice_roots(apart): GraphLoaded
	// every practice on the project's folder, reading the files under each practice's session_folders that are there, as load_files reads them; nothing saved
+ refresh(paths, apart): GraphLoaded
+ hold_whole(apart=False): None
	// load the whole working copy when the graph holds only some files; waits for a whole read under way that read some practices first as it takes the reads (taken), letting them go if it held them
+ current(apart, practices=None, files=None, drawn=None): GraphRebuilt
	// drawn: the practices a view draws with what they link to of the rest (the design canvas: Stories, UX and the classes its steps name); made current as for no practice named, but answered once those are held while a whole read reads them first
+ reads_some_first: bool
+ shows_first(practices): bool
	// whether the graph holds practices, read first, while the rest is read
+ after_rest(then): None
	// then called once the rest is read, on the thread that read it; at once on a thread of its own when no such read is under way; never when the read fails
- _read_views_first(rebuilt, manifest): None
	// for a chat's call that must read the graph whole, holding neither the graph's reads nor the Change Log's turn as an edit or a batch does (_reads_views_first): the practices whose reading says read_first (Stories, UX) read alone, no rules, and held; then _read_rest on a thread of its own
- _read_rest(manifest, since): None
	// the whole read with the rules, saved, every practice from nothing of it (BuildTask beside_views), holding the reads only to make its order and take its answer; a call naming only the practices read first reads them as held meanwhile and an edit naming only their nodes is made on them (_taken_beside_views, unchanging and changed_in_place told its practices), every other call waits, letting the reads go if it held them (taken, _rest_waited_for); then the files the Change Log's changes after since name read again (_changed_since_read_again)
+ refreshed(paths, checked, apart=False): None
	// refresh, and write the nodes read from paths at checked, as one change; the worker writes them when apart
+ apply_overlays(overlays, apart): Graph
	// apply the overlays and load the open folder again with them; answers the graph

## ViewsFirst (views_first.py)

The practices a whole read for a chat's call reads first, held while the rest is read after the call answers.

+ ViewsFirst()
------
+ under_way: bool
----
+ began(keys), shown()
+ ended(): list[Callable]
	// what waited for the rest, for the read to call once it has read it
+ after_rest(then): bool
	// keep then for the read under way; false when none is
+ shows(practices): bool
	// whether the graph holds every practice named, read first, while the rest is read
+ wait(practices=None): None
	// until the practices read first are held, when all those named were; else until the rest is read

## GraphPractices (graph_practices.py)
------
+ held: dict[str, PracticeGuidance]
	// every practice the graph holds that reads into it, read or not
+ sharing: dict[str, PracticeGuidance]
	// every practice that shares the reading of the practice it builds on (its class a subclass of that one's), such as Agent BDD; no load, close, or save names it
+ opened: dict[str, PracticeGuidance]
	// the practices open in the graph, which hold its nodes
+ chosen: list[PracticeGuidance]
	// the practices the next load reads, each on the root its part keeps
----
+ named(key), of(kind), loaded(kind), part_of(practice)
	// of opens the practice of that class; loaded answers it only when open; part_of refuses a practice another graph holds
+ choose(roots), roots_by_key, open_chosen(), reopen(saved), restore(saved), hold(saved)
	// restore: the saved overlays, then hold(saved)
+ rebuild_trees()

## LoadScope (load_scope.py)
------
+ folder: Path | None
+ named: list[Path] | None
	// every file a load of edited files or a refresh names, gone or not; None for the whole folder
+ edited_files: list[Path] | None
	// the named files that are there to read
----
+ of_paths(folder, paths, skipped=()): LoadScope
+ refreshing(paths): LoadScope
	// skips the folders no practice reads, keeps a gone file so its nodes drop
+ source_files(root, suffixes): list[Path]
+ folders: list[Path] | None

## GraphBuild (graph_build.py)
------
----
+ run(task: BuildTask, state=None), carry_out(order), changed()
	// a task that runs apart (BuildTask(step, saves, checked, apart, rules_batch)) builds in a worker (WorkerBuild); rules_batch (RulesBatchNotYetRun) says what it runs of what the rules have not yet run (RulesNotRun): every rule not yet run, only the rules its own files have not yet run (RULES_OF_READ_FILES_NOT_YET_RUN), as a check after an edit and a start's warm run, or one batch a catch-up runs in the background (RulesBatchNotYetRun.from_rules_not_run: one check over the whole of a practice, or as many not yet run nodes as BatchSizes gives the practice: NODES_NOT_YET_RUN_A_BATCH first, then sized from the last batch's time to take about BATCH_SECONDS, between FEWEST_BATCH_NODES and MOST_BATCH_NODES, at most doubling; with either go the practice's rules not yet run by name that check no whole practice, such as a node rule, which run nothing as a batch of their own, GraphReads._whole_checks_opened naming each practice's checks over the whole practice), through GraphReads.run_rules_batch_not_yet_run, which PutOffReads runs a batch at a time, giving way between batches and saving every RULES_RUN_SAVE_SECONDS; the worker's answer is taken whole (practices.hold) or as changes (WorkerBuild, each practice's restore). HeldAnswer counts each change, so an order names the last answer while the graph still holds it
	// a batch costs about what its rules cost (card 0a45fcb26c4c): an order that names its answer, holding no graph, is written with each part encoded whole (_NAMED_ORDER_DEPTH); a refresh of no file on a graph unchanged since its overlays read it reads only the overlays it never read (OverlaysRead, overlays_read.py); RulesNotRun keeps the ids not yet run sorted, so a batch takes the first ones (first_nodes) and run_for keeps the rest in order, sorting nothing; SettledHeap.settle_new counts what it freezes as the young objects it collected, never walking the frozen ones (get_freeze_count)
+ OverlaysRead: build_began(since, reads_files), left_to_read(overlays), read(overlays, revision)
	// the overlays the last builds read and the revision once they had read: what they recorded holds for a build that reads no file while the graph has not changed since

## LinksOwed (links_owed.py)

The practices refreshes made for a chat's edits on a graph opened by names left unread, and the files those refreshes read: each would have been read again only to link its nodes to what a practice the refresh read holds, as DDD, Stories, UX and BDD link to a code file's classes. The graph reads them again over those files in one build (BuildStep.LINK) once the edit answered, in the background, giving way to every call; before a refresh that runs the rules, and before a call naming no practice (card 68a06042552d).

## PracticeNodes
------
+ root, source_root, nodes(type=None), nodes_read_now(type=None), node(node_id), holds(node_id), node_types, offer_node_types(types), add(...), add_file(type, relative, name=""), hold(node), release(node), drop(dropped), put_in_source_order(), unused_node_id(type, name)
	// add_file: the practice's node for a whole file or folder (a pattern's tier file, an aggregate's folder), the one held or a new one; one place for every pattern overlay
	// it holds its nodes itself, by id, by type, and the relationship groups its tree puts edges under
+ edge_index: EdgeIndex
	// the edges by kind (edge_index.of(kind)), with the kinds' EdgeTypes and the indexes by pair, by parent, and by direct child
+ rule_run: PracticeRuleRun
	// schema, schema_with(overlays), checks, rule_labels, rule_labels_for(types), check(), renew()
+ loading: PracticeLoading
	// open(root), close(), forget_files(files): what a load, a refresh, or a restore does to the nodes the practice holds
+ restore: PracticeRestore
	// nodes(saved), changes(changes), links(saved): one way to take saved state, for a restore and a worker's changes

## Inventory
------
+ practices: dict[str, PracticeInventory]
+ overlays: list[str]
+ available_overlays: list[str]
	// each folder under cdd_guidance/patterns that holds practices/; all three read from the graph

## AppliedOverlays

Extends `Inventory`.
------
+ message: str

## PracticeInventory

One loaded practice as the explorer's inventory shows it, read from the graph that holds it (explorer.py).
------
+ node_counts: dict[str, int]
+ edge_count: int
+ node_types: list[str]
+ edge_types: list[str]
	// in _EDGE_ORDER
+ rules: list[str]
	// -> practice.reading.in_graph.rule_run.rule_labels
	// no tree: graph.explorer_trees answers each practice's tree as the explorer's filter leaves it; a whole
	// repository's tree runs to hundreds of megabytes, which no page reads and no call sends within ten minutes

## Node

A parsed object a practice reader added, or a plain node read back from `graph.json`. Model objects that build their own edges extend `ModelNode`.

+ Node(practice, identity: NodeIdentity, source)
	// NodeIdentity(type, node_id, name): what a node is called, as one value
------
+ practice: PracticeGuidance
+ type: str
+ node_id: str
+ name: str
+ source: Source
+ stage: str
	// one of STAGES.names (harness/guidance/stages.py), or empty
+ data: dict
	// facts only the reader knows, such as a class's folder; a reloaded node holds every saved fact here
+ graph_facts: tuple[str, ...]
	// class attribute: the parsed object's attributes that save with the graph
+ children: list[Node]
+ parent: Node | None
+ tree: NodeTree
	// its place in the explorer tree, made once
+ facts: dict
	// graph_facts attributes, then data; what graph.json keeps
+ rules: GraphRulesCollection
	// -> GraphRulesCollection.from_node on first read
+ file_language: str | None
	// python, typescript, javascript, drawio, or graph
+ places: dict[str, Location]
	// where it is written, by format: its own file's format first, then each format written_at gave it
+ failed_rules: list[str]
+ fidelity: FidelityGuidance | None
+ fidelities: list[FidelityGuidance]
	// the practice's fidelities its schema.yaml says create this node type, and every higher one
----
+ get_fact(key, default=None): FactValue
	// this node's fact, else the nearest ancestor's: a fact a whole file owns is kept once, on the file's top node
+ set_fact(key, fact): None
+ set_facts(facts: NodeFacts): None
	// each fact as set_fact records it: an overlay records the facts a tier file's reader found in one call
+ merge_fact(key, values): None
+ has_fact(key): bool
+ place(file, start_line, end_line): None
	// a practice whose reader finds a node by a nearby line, as Stories' recording does, moves it onto the lines that declare it
+ written_at(location: Location): None
	// one thing written in several formats is one node: it keeps the most detailed format's file as its source and each
	// other format's place as the written_in fact, one place for each format, the first given kept unless its own file gives it again
+ forget_rules(): None

## NodeTree

One node's place in its practice's explorer tree, which the node makes once and keeps (`node.tree`). The node keeps
its `parent` and `children`; this part keeps whether its children are placed yet.

+ NodeTree(node)
------
----
+ populate(parent=None): None
	// for each edge kind by order, for each edge leaving the node:
	//   direct: edge.child.tree.populate(node)
	//   grouped | relationship: edge.child.tree.populate(holder), holder being the node's child named for the kind
	// the types a practice lists in source_ordered_types follow their source lines
+ leave(): None
	// out of the tree, so the next populate places it again
+ rebuild(): None
	// on a practice's root: every node of the practice leaves the tree, then the root places them again
+ serialize(seen, via, stack, label): ExplorerEntry
	// the full child list only at the node's home parent; a relationship copy is empty; a node already on the path is a stub
	// each entry carries the label PlaceLabels gives it at its place (via, else its home parent)

## ModelNode

Extends `Node`. A model object that is its own node in the graph it was made on (`model_node.py`). Appending a child to one of its `ModelChildren` lists records the edge.

A practice's model is a wrapper over the graph: given the graph, the practice's root model object is loaded on it, and
each model object stands on one graph node, itself when the graph holds it as a reader made it, else the plain node a
saved graph restored, whose name, source, facts and edges it reads and changes. A model is never a detached copy of the
graph's nodes, saved by rendering its files and reading them back.

Its edits are the ones every practice's model shares; a practice's node class builds its type-safe operations on them,
such as `Epic.add_sub_epic(sub_epic)` on `add`, and a format's node class says how its lines are written
(`written_lines`). Each edit changes the graph node it stands on, then writes the node's own lines in its file
(`lines`), and answers; no file is rendered whole or read back, and no rule runs.
------
+ practice_class: type | None
	// class attribute: a practice's module sets itself on its model's base class when it is imported (`StoryNode.practice_class = Stories`), so the model never imports its practice
+ practice_kind: type
	// the practice class of this object's class or its nearest base; the graph holds that practice (graph.practices.of). A model class naming none raises ModelWithoutPractice
+ _semantic_type_name: str
+ _belongs: set[tuple[str, str]]
	// (child type, parent type) pairs that also record a belongsTo edge back
+ sequential_order: int
+ has_source_file: bool
+ graph: Graph
----
+ batch_schema_sync(): contextmanager
	// holds schema-edge rebuilds until a batch of links is done
- _link(child, kind): None
	// -> practice.record(kind, direct), belongsTo when the pair is listed, -> graph.schema_edges.sync()
	// each edit is made on the graph node, then written through lines, before it answers
	// a node no format writes (no source file) changes the graph only
+ rename(name: str): None
	// its name, and its graph id, which ends in its name; refused when another node already holds that id
	-> lines.write_over(written_lines())
+ change(fact: str, value: FactValue): None
	// one of its facts, such as a description
	-> lines.write_over(written_lines())
+ remove(): None
	// off its parent, with every node under it; every edge joining one of them dropped; its parent's child count counted again
	-> lines.take_out()
+ move_before(sibling: ModelNode): None
	// just before sibling, a node of its own type under the same parent or another; never before a node under itself
	-> lines.move_before(sibling.lines)
+ add(child: ModelNode, kind: str, before: ModelNode | None = None): None
	// child one of its parts under an edge of kind, last or just before before; child joins its practice
	-> child.lines.put_after(<the lines of the node written just before child>, child.written_lines())
+ << composition >> lines: NodeLines
	// its lines in its file, made once from its source
+ written_lines(): list[str]
	// the lines its format writes it on; none on the base node, so a node no format writes writes nothing

## NodeLines

The lines one node is written on in its file (`node_lines.py`): its source's first to last line, in the text the graph
keeps of that file (*FileTexts*). Every write changes that kept text and the file, then moves the lines of every other
node of the file by as many lines as it added or took out, so the graph names their places as a read of the file would.

+ NodeLines(node: Node, texts: FileTexts)
------
+ text: list[str]
	// its lines as the file now holds them
----
+ write_over(lines: list[str]): None
+ take_out(): None
+ taken_back(): None
	// the lines its last write put in taken out, every line after them moved up again, as a refused new card leaves it
+ put_after(above: NodeLines | None, lines: list[str]): None
	// just after above's lines, or at the top of the file when none
+ move_before(other: NodeLines): None
	// its block of lines put just before other's
- _moved(start: int, removed: int, added: int): None
	// every node the graph read from this file: its source and each place it is written in moved past the change
	-> texts.write(file, text)
---<<writes the file through>>--> FileTexts

## FileTexts

The text of each file the graph's nodes are written in, kept once (`file_texts.py`), so a node edits its lines without
reading or rendering its whole file. Those are current-format files only: a drawing is a render format, read and written
through *RenderStamps*, which keep no text of it (CDR 0006). Before a write it compares the file's modification time and size with what it
kept, and reads that one file again when another hand changed it; it never reads the files related to it. A stamp
taken within a clock tick of the file's modification time is unsure, since a save of the same size in that tick leaves
the time and size as they were: such a file is compared by its text until a stamp is taken once the tick is past, as
git checks a racily clean entry (card 2dcfb41d162f). A stamp is sure only beside a text just read from the disk or just
put there. Beside any other, such as one the file waits for, one the graph read before a person changed it, or one a
refused edit put back, it is unsure: kept as the file's own, that text was written over the person's by the next edit
(card 8821c7a75dd6).

While a batch of edits holds its writes, a file drawn whole from the graph, as a UX map kept as the graph's slice is, is
drawn once, when its text is next asked for or the batch ends, however many of the edits change it (card 11111d3f4095).

+ FileTexts()
------
----
+ of(path: Path): list[str]
	// the file's lines, read the first time it is asked for
+ write(path: Path, lines: list[str]): None
	// the file written, and its modification time and size kept with its lines
	// refused (FileChangedOutside) when the file changed since it was kept and the lines given were edited from the old text
+ write_drawn(path: Path, drawn: Callable[[], list[str]]): None
	// the whole file written as drawn gives its lines from what the graph holds; asked once for a batch, at its end or
	// when the text is next asked for, after every other file is written
+ kept(path: Path): list[str]
	// the file's lines as they stood before a drawing that waits, which it does not ask for
+ new_line(path: Path): str
	// the line ending its first line ends with, which a line written into it ends with too
+ forget(path: Path): None

## EditPartlyTakenBack

An edit failed partway and some of the files it wrote could not be put back (`files_of_edit.py`): changed by another hand since, or refused by the system. It names each with what it holds now, so a person checks it, and never says that nothing changed.

------
+ failure: Exception
+ files: list[Path]

## ModelChildren

Extends `list`. `append`, `extend`, `insert`, `pop`, and slice assignment record or remove the owner's edge. Appending a
part makes the owner its parent.

## ModelReferences

Extends `list`. The objects an owner refers to without owning them, such as the stories an increment delivers. Appending
records a relationship edge and leaves the object under its own parent; an owner that moves to another graph records
its references there.
------
+ owner: ModelNode
+ kind: str

## EdgeType
------
+ kind: str
+ order: int
+ display: str
	// direct | grouped | relationship
----
+ from_kind(kind, display="direct"): EdgeType
	// the order _EDGE_ORDER gives the kind; a kind only an overlay schema names sits at 2 when direct, 7 otherwise

## Edge
------
+ kind: str
+ order: int
+ display: str
+ parent: Node
+ child: Node
+ stage: str
	// the child's

## _EDGE_ORDER

Where each kind's group sits under a node in the explorer tree, lowest first. `EdgeType.from_kind(kind, display)` reads it.

```
1  decomposedInto relative root descriptions participants screens
2  owns background contexts parameters aggregates given
3  scenarios properties observations
4  steps demonstrates shownOn specifiedBy specifies
5  examples belongsTo
6  hasParameter increments accesses
7  hasType returnType stories associates
8  observes demonstratedThrough
9  ands uses invokedBy
10 returns
11 retrievedUsing
12 invokes
13 dependsOn
14 usedBy
```

## Source

The text the explorer's source view shows.
------
+ file: str
+ start_line: int
+ end_line: int
+ root: str
+ calls: list[Call]
+ language: str
+ text: str
	// the lines start..end with /* call:name */ after each call; what a call opens in place comes from the graph's edges (NodeSource.reaches), never these marks
----
+ whole_file(relative, root): Source
+ align_to_label(label): None
+ widen_to_call_close(): None
+ align_to_example_export(name, files): None

## Call
------
+ line: int
+ order: int
+ operation: str

## FilterRequest, FilterChoices, Filter (node_filter.py)

*FilterRequest* is the TypedDict a call sends: practice(s), type(s), name, rules, relationships, violations, path(s).

*FilterChoices* (`graph.filter_choices`) answers what the explorer's filter offers, made for one question and kept by no one.


*Filter* is made for one request; no filter stays chosen on the graph between calls.
------
+ node_types, offered_node_types, relationships, rules: list[str]
	// after a change of practice, the chosen node types the new practices still hold stay chosen, with every type of each practice added
+ practices, node_types, relationships, rules, paths: list[str]; violations: bool; name: str
----
+ matches(node): bool
+ lists(file): bool
+ collect(roots): list[FilteredNode]
+ FilterChoices(graph, practices, node_types, practices_before=None)
+ Filter(graph, request: FilterRequest | None)

## A practice in the graph (PracticeReading)

What one practice gives the graph is its reading part, a *PracticeReading* (`harness/graph/practice_reading.py`) the practice holds as `practice.reading`, of the kind its class names (`reading_type`); the base reads nothing and checks the rules in `{package}.rules`, so a practice that only checks rules names no kind of its own. Each practice's kind of reading lives in `{practice}/model/graph_reading.py`, or in its own `{practice}/reading/` package for Clean Engineering and DDD, whose class models other practices import.


`PracticeReading.checks()` is its part of the graph's `checks`, which adds each active overlay's `rules_for(practice)` to the practice's own, then each always-on supplement the practice holds (`practice.supplements`), whatever overlays the session chose (`PatternOverlays.checks_of`). A practice's schema reads the same overlays (`PatternOverlays.overlays_for(practice)`: the applied patterns', then its supplements'), so a supplement's `practices/<practice>/model/rules.yaml` gives its node types the supplement's rules, labelled with its name (`tdd.bdd.Spec.unit-tier-fakes-every-boundary`), and their prose comes from the supplement's sections. The build reads each supplement's overlay after the practices, as it reads each pattern's, so it records its facts on their nodes; `node.rules` keeps those whose `node_types` hold the node's type, its file language's, or the Clean Engineering type a pattern's schema anchors it to.
------
+ graph: Graph | None
	// the graph that holds this practice; none for a practice no graph holds
+ in_graph: PracticeNodes | None
+ package: str
	// the practice's Python package, from PracticeCatalogue
+ reads_after: tuple[type[PracticeGuidance], ...]
	// the practices read first, by their classes; the build finds each open one with graph.practices.loaded(kind)
+ reads_of_earlier: dict[type[PracticeGuidance], EarlierReads]
	// what it reads of each of reads_after when a refresh reads it again only because that one was: the facts, the
	// edge kinds whose ends and whose facts, the file suffixes whose lines; none declared = EarlierReads.every().
	// PracticesReadAgain leaves it as it is when the change so far there (ChangeSoFar) reaches none of it and no
	// edge between the two practices came or went (RuleReach.joins_between), as one it makes from a dropped node;
	// earlier_reads_heavy_spec records each read (EarlierReadsRecorder) and fails on anything it leaves out
+ node_types: tuple[str, ...]
	// offered by the explorer before any node of them is read
+ graph_checks: dict[str, PracticeGraphRule]
	// read once
----
+ held_in(graph, nodes): None
	// the graph hands the part itself and the practice's PracticeNodes
+ checks(): dict[str, PracticeGraphRule]
	// graph_checks with the rules the graph's overlays add
+ read(): None
	// offers node_types, then read_working_copy
+ read_working_copy(): None
	// reads the practice's nodes, then links them to the nodes of the practices it reads after
+ own_graph_checks(): dict[str, PracticeGraphRule]
	// -> rules_in(f"{package}.rules")
+ rules_in(module_path: str): dict[str, PracticeGraphRule]
	// a module function of practice_reading.py, not an operation: the module's BY_SLUG, else its RULES; a pattern's overlay reads its rules modules with it too

## GraphOverlay

What one pattern or one practice supplement gives the graph on top of the practices.

+ GraphOverlay(pattern: PracticeGuidance)
	// made once by the pattern or supplement that owns it, as its graph_overlay
------
+ pattern: PracticeGuidance
	// the pattern's or supplement's guidance, which gives each overlay rule its prose
+ name: str
	// its folder name, such as lern_domain_driven or tdd
----
+ read(graph: Graph): None
+ rules_for(practice: PracticeGuidance): dict[str, PracticeGraphRule]
	// read once per practice: its own practices/{practice}/rules, then its shared rules/ bound to that practice
	-> rules_in(f"{package}.practices.{practice.key}.rules")
	-> rules_in(f"{package}.rules")
	-> SharedPracticeGraphRule.for_practice(practice)

## PracticeGraphRule

One rule a practice checks on loaded nodes (`practice_rule.py`). A practice writes each rule as a subclass in its `rules` package.
------
+ slug: str
+ node_types: tuple[str, ...]
----
+ check(node, context: RuleCheckContext): list[Finding]
	// one Finding per violation on node
+ check_practice(context: RuleCheckContext): list[Finding]
	// each Finding names the node it was found on, from one pass over the whole practice
+ applies_to(node_type): bool
	Invariant: check and check_practice read only node facts (`get_fact`), node identity and source, and the graph's edges, and compare them with the rule's limit; a fact that compares a node with others is recorded by the practice's read, never worked out here (CDR 0004)

## SharedPracticeGraphRule : PracticeGraphRule

One rule an overlay checks on several practices' nodes, such as TDD's `one-outcome-per-test` on BDD observations and Stories Thens (`practice_rule.py`). It lives once, in the overlay's `rules/` package; each practice runs a copy bound to its own node types.

------
+ node_types_by_practice: dict[type[PracticeGuidance], tuple[str, ...]]
	// each practice's class to the node types it checks there, such as {Bdd: ("Observation",), Stories: ("Then",)}
----
+ for_practice(practice: PracticeGuidance): PracticeGraphRule | None
	// a copy whose node_types are that practice's, matched by its class; none for a practice it does not name
	Invariant: check reads only facts every named practice's reading records on its nodes

## RuleCheckContext
------
+ practice: PracticeGuidance
----
+ node_data(node): dict

## Finding

One thing a check found (`violation.py`): no longer a `str`, so a check that returns a plain string fails as soon as
it fires.

+ Finding(node: Node, message: str, lines: tuple[int, int] | None = None)
	// lines: the lines it is on when they are not the node's own, such as a module helper only one class uses

## GraphRulesCollection

A plain holder of the node's *GraphRule*s by slug (`entries`). The rules that apply to one node, built by `GraphRulesCollection.from_node` from the slugs the practice's `model/schema.yaml` lists on the node's type (plus each active overlay's `schema.yaml` and `rules.yaml`). In the explorer tree it is the node's `rules` child. It keeps only the rules made by slug (`of_slug`, `entries`) and those that found something: every rule is given to a rules run or a view made now, and a rules run lets go of those that found nothing (card b60121333034).
------
+ node: Node
+ slugs: list[str]
	// the slug of every rule, making none
+ made: list[GraphRule]
	// the rules kept: those that found something, and those asked for by slug since
+ shown: list[GraphRule]
	// every rule, those not made yet made now and not kept, or only the failing chosen ones when the graph's filter asks for violations
+ violations: list[Violation]
+ failed_slugs: list[str]
+ passing_slugs: list[str]
----
+ chosen(violations_only, selected): list[GraphRule]
+ record(check: PracticeGraphRule, finding: Finding): None
	// the rule check's slug names on this node keeps the finding; a check the node has no rule for records nothing
+ found(rule: GraphRule, finding: Finding): None
	// keeps the finding on rule, one of these rules, and keeps the rule
+ keep_only_failing(): None
	// lets go of each rule made that found nothing, as Node.let_rules_go_unless_found does on a node they found something on
+ restore(violation): None

## GraphRule

One schema rule on one node; it holds the graph check that runs it (a *PracticeGraphRule*) when one exists, rather
than being one, and is no guidance *Rule*: a rule an agent judges has no check and keeps only the prose.
------
+ node: Node
+ slug: str
+ body: str
	// the rule's prose from the practice's or pattern's guidance (PracticeSchema.rule_prose)
+ executable: bool
	// a check with this slug exists
+ runs: bool
	// its check applies to the node's type, or to the type it is anchored to
+ status: str
	// violating | passing | prompt (no check runs it)
+ violations: list[Violation]
----
+ check(context): list[Finding]
	// -> its check's check(node, context); none when no check runs it
+ record(finding: Finding): None
	// a NodeViolation on the lines finding names, else at the node's place
+ record(message): None
	// -> NodeViolation.at_node; the same message is kept once
+ restore(violation): None

## Violation

One place a rule is broken (`violation.py`). The saved graph keeps it, the explorer shows it under the node's rule, and the Validate action's report and the board read it back.
------
+ rule: str
+ practice: str
+ node_id: str
+ subject: str
	// what the node is, such as Operation `checkout`
+ location: str
	// the file, or unknown
+ line: int | None
+ end_line: int | None
+ message: str
+ severity: str
+ source: list[SourceLine]
+ described: str
----
+ from_data(data): Violation

*NodeViolation* : *Violation* is one found on a graph node: it holds the node's *GraphRule* (`found_by`), and its rule,
practice, node id, and subject are that rule's, its node's, and its practice's. It saves as the same data.

+ NodeViolation.at_node(found_by: GraphRule, message: str): NodeViolation
+ found_by: GraphRule
	// the data return_nodes sends and the saved graph keeps
+ is_under(prefixes): bool
+ quoted_from(location, source): Violation

## Explorer answers

`explorer.py`. Each is a `NodeAnswer`: it holds the node it describes and sends the node's `node_id`, `name`, and `type` from it.

- `ExplorerEntry` — one node at one place in the explorer tree, with the entries below it there and its `label`, what the tree shows for it there.
- `ExplorerLevel` — the entry a filter keeps for a node at its home place, opened one level, as `explorer_trees` and `explorer_branch` answer it: the same answer as the node's whole tree written out (`NodeTree.serialize`) and kept by the filter (`ExplorerEntry.kept_by`), worked out by one walk down the entries the tree writes at home that decides for each whether the filter keeps it at or below it, making an entry, a label and the rules (`answered_rules`, made for the answer alone when the node's rules were never made) only for the entries it sends. Writing the whole tree on every call took 6.5-8.7 s for Clean Engineering and 16.5-19.5 s for the Files app's view of one file on this repository, and kept a rule object for every node it passed (card 1e8d651968d6).
- `PlaceLabels` — the labels of the entries one place holds, decided together: a folder by its path from the folder above, entries sharing a label with their file, a link by its words.
- `FilteredNode` — a node `return_nodes` matched, with its practice, ancestors, children, and rules.
- `NodeSource` — a node's file, text, lines, owning class, and `files`, each file it is written in, one for each format, each member it calls and class it reaches on each line its `invokes` or `dependsOn` edge keeps (`reaches`, a *ReachedOn* each, from the edge's `named_on`), and for a node read from a markdown file its `heading_folds`, each heading's section by its anchor (*MarkdownText.sections*), which the source view folds by; the opened node also lists every class, operation, and property the loaded graph holds, each as its own `NodeSource`, so a call in it can be opened. The practices name those types in their `PracticeGuidance.class_types` and `member_types`.
- `GraphLoaded`, `GraphSaved`, `Overlay` — the message, path, or overlay root a tool answers with.

## graph.json

`saved_graph.py`. `SavedGraph` owns the document: `SavedNode`, `SavedEdge`, and `SavedPractice` write and read each record by field name, and `SavedGraphFile` is the file in a folder's `.context` and decides whether it is still current. A node names `node_id`, `name`, `type`, and `practice` as `return_nodes` does, and a violation is the same data a returned node's rule lists.

```
{ version: 2, overlays: [..],
  practices: { <practice>: { source_root, root_facts, nodes, edges, violations } } }
node:      { node_id, name, type, practice, file, line, end_line, stage, facts }
edge:      { parent, child, kind, order, display }
violation: { rule, practice, node_id, subject, location, line, end_line, message, severity, source }
```

`root_facts` holds the practice root's facts, such as a file another practice could not read. A document of any other `version` is `SavedGraphOutdated`: the loader reads the folder again, and a reader of its violations is told to load the working copy again.

## What a practice declares on its PracticeGuidance

The graph names no practice, so each practice's `PracticeGuidance` class says what only it knows:

- `class_types`, `member_types` — the classes and their operations and properties a source view can open.
- `types` — its *PracticeNodeTypes*: `read_kinds` (the relationships its reading records itself from explicit links, which the schema edges leave alone), `scope_types`.
- `steps()`, `is_used_from_elsewhere(node)`, `owner_of(node)` — a story test's steps, a node used from where something else declares it, and the class a member belongs to, as a file view asks them.
- `class_node_type` — the type its checks run on as a whole class; another practice's node inside one skips those checks.
- `source_ordered_types` — the types the explorer lists in file order.
- `anchor_types` — the `is:` words another practice uses for this practice's types; the practice whose types a schema builds on with `is:` is the practice's `extends`.
- `rule_types` — node types that also carry the rules the schema gives other types.

A pattern's `GraphOverlay` declares `direct_kinds`, the relationship kinds of its schema the explorer shows as children.

---

# Formats: one current format read, every other format rendered

**Status: accepted on 2026-12-14 (card fc90b51a4923). FormatSettings and CurrentFormat are built
(`format_settings.py`), and the readings read only the current format (UX's `_UxMapFiles` reads ux.json alone, Stories
reads its story map from markdown alone, Clean Engineering and DDD keep no model of a drawing, and
`PracticeFormats.graph_reads_drawings` is gone). RenderStamps are built (`render_stamps.py`, card e0901c7829f5): every
drawing a node edit draws again (*DrawnAgain*) is read from disk only while it is drawn, written, stamped and let go,
and *RendersKept* is gone. RenderFormat, as a class of its own that the Render action writes through, is still to
come: the Render action still writes its files itself.** The decision is `cdr/0006-the-graph-reads-one-current-format.md`.

Every fidelity of every practice has one **current format**: the one format group the knowledge graph reads that
fidelity's nodes from and writes their edits to. A **format group** is the kind of format a person picks, as
`Format.GROUPS` names it: markdown, diagram, code (and a group of its own for a format in none, such as `json`). The
group is the format; which language or tool it is written in is a setting of the project, not a format of its own:

- **Code** is written in any code language: the languages the project's CDD config names, or, when it names none, the
  languages the repository's files are already written in. A language is one CDD reads code in, such as python,
  typescript or javascript; a language the config names that CDD has no code adapter for is refused by name.
- **Diagram** is drawn in one or more of three tools: `drawio`, `miro`, and `claude_artifact`, a board in Claude. The
  Claude Whiteboard board and the Claude Design canvas are both Claude artifacts: the fidelity's own adapter for
  `claude_artifact` says which one it draws, a whiteboard for the story map and the models, the design canvas for UX
  mockup. The project's CDD config names which diagram tools it renders, as it names the languages of its code.

Every other format a session switches on for the fidelity is a **render format**: written from the graph by the Render
action, or by the Generate action when the content has to be moved with judgement, opened only while that write runs
and let go of at once. The graph never reads a render format into nodes and keeps nothing of one after it is written
but its *RenderStamp*.

Code is the one current group that names several formats at once: a fidelity whose current group is code reads every
language the project writes it in (python, typescript and javascript files in this repository), because each language
is its own files and gives its own nodes, never a second form of a node another file gave. Every other current group
names one format.

Each format keeps its own editable file and its paths from the fidelity's `outputs`; nodes in every format are joined by
their identity (`graph-identity.md`). This section changes only which file the graph reads and what it keeps.

The settings come in layers, each later one overriding the one before for what it names:

1. CDD's own, for every practice: a diagram is drawn in `drawio`; code is written in the languages the repository's
   files are already written in, of those CDD reads code in.
2. The fidelity's guidance: its `current` group in its practice markdown's YAML block, and the groups its `outputs` offer.
3. The project's `.context/config.json` `formats` section: under `"*"` for every practice, `"<practice>"` for one
   practice, `"<practice>.<fidelity>"` for one practice at one stage (a practice has one fidelity at each stage).
4. The session's switched-on formats (`ticket.choose_formats`), which say which render formats are written at all.

This project's `formats` section, as the person set it:

```json
"formats": {
  "*":         { "switched_on": ["current", "diagram"], "diagram": ["drawio"], "code": ["python", "typescript", "javascript"] },
  "ux":        { "switched_on": ["current"] },
  "ux.mockup": { "switched_on": ["current", "diagram"], "diagram": ["claude_artifact"] }
}
```

It replaces `default_formats`, whose `default` entry stood for the current format without naming it. The `diagram`
entry names the diagram tools a fidelity renders, `drawio`, `miro` or `claude_artifact`, as the `code` entry names the
languages; a project that names no `code` languages reads the ones its files are written in.

The current group of each fidelity, as the graph reads it today and as each fidelity's YAML will name it:

| Practice | Discovery | Specification | Implementation |
|---|---|---|---|
| Stories | story map: markdown | scenarios: markdown | acceptance tests: code |
| Clean Engineering | modules: markdown | model: markdown | code: code |
| DDD | bounded context: markdown | model: markdown | tactics: code |
| BDD | behavior: code | realization: markdown | development: code |
| UX | ia: json (the UX map) | mockup: json (the UX map) | front-end code: code |

What goes, since each kept or read a second form:

- (gone) `PracticeFormats.graph_reads_drawings` and the readings of drawings it allowed: Clean Engineering's and DDD's
  *DrawingsRead*, which kept a parsed model of every drawing beside a model document; the Stories reading of a story map
  drawn in draw.io; UX's reading of its map from `.drawio`, `.whiteboard`, `.md` and `.html` files beside `ux.json`.
- (gone) *RendersKept*, the last render of each drawing, with the shortcuts it allowed (a render skipped when the
  drawing stood as drawn, one part of a story map or one renamed node drawn alone, the ids before an edit taken from
  the last render): a draw reads the drawing from disk and renders the model each time.
- (done) *DrawnBefore* outlives no edit: it is made before the graph takes an edit, kept on the change, and let go once
  the drawings are drawn again.
- (done) *FileTexts* keeps the text of current-format files only: drawings are read and written through *RenderStamps*.
- Each fidelity's `default_format`, replaced by `current`; `ContextConfig.default_formats` and
  `FidelityFormats.default_formats`, replaced by *FormatSettings*.
- The `whiteboard` and `claude_design` formats and the `canvas` group, replaced by the one diagram format
  `claude_artifact`: `Format.GROUPS` names the diagram group `drawio`, `miro`, `claude_artifact`, and each fidelity's
  `outputs` name `claude_artifact` where they named `whiteboard` or `claude_design`, at the same paths.

## FormatSettings

The *FormatSettings* say, for each fidelity of each practice, which format group is its current one and which
formats each group is written in. The graph makes them once from the project's configuration and keeps them
(`graph.format_settings`); the practice readings ask them which files to read, and the Render action and the session's
format choices ask them which formats a group writes.

The FormatSettings read the layers in order, CDD's own first and the project's most specific last, so a project changes
one practice at one stage without restating the rest.

- **Current Format.** The FormatSettings give each fidelity its *CurrentFormat*: the group the nearest layer names, with
  the formats the nearest layer names for that group.
- **Formats of a Group.** The FormatSettings say which formats a group is written in for a fidelity: this project's
  diagrams are drawio, its code python, typescript and javascript, and UX mockup's diagram the Claude artifact its
  adapter draws, the design canvas. Code a project's config names no languages for is written in the languages the
  repository's files are in.
- **Render Formats.** The FormatSettings make a *RenderFormat* for each format the session switched on for a fidelity
  outside its current group.

**Invariants**
- A fidelity's current format is one group, and only the code group names more than one format in it.
- A fidelity none of the layers gives a current group is refused (*CurrentFormatNotSet*), naming the practice and the
  fidelity, never read in every format it declares.
- A code language or a diagram tool the config names that CDD has no adapter for is refused (*FormatNotRead*), naming
  it and the layer that named it, never skipped.

+ FormatSettings(config: ContextConfig, root: Path)
------

// Current Format
+ current_of(fidelity: FidelityGuidance): CurrentFormat
	// -> ContextConfig.formats_of(practice, fidelity)

// Formats of a Group
+ formats_of(fidelity: FidelityGuidance, group: str): list[Format]
- _languages_held(): tuple[Format, ...]
	// the code languages of the files under root, by extension, among those CDD reads code in; asked once
	-> LoadScope.source_files(root, suffixes)

// Render Formats
+ render_formats_of(fidelity: FidelityGuidance, switched_on: list[Format]): list[RenderFormat]
	// every switched-on format outside the fidelity's current group, each once
---<<reads>>--> ContextConfig
---<<asks>>--> LoadScope
---<<creates>>--> CurrentFormat
---<<creates>>--> RenderFormat

## CurrentFormat

The *CurrentFormat* is the one format group a fidelity's nodes are read from and written to, with the formats of that
group the project writes. A practice's reading reads a file into nodes only when one of its fidelities' CurrentFormats
reads it, and a node tool writes a node's own lines into its current-format file, every render format after.

+ CurrentFormat(fidelity: FidelityGuidance, group: str, formats: tuple[Format, ...])
------
+ group: str
+ formats: tuple[Format, ...]
+ suffixes: frozenset[str]
	// the extensions of formats; a drawing's extension is never among them unless the diagram group is current
----
+ reads(file: Path): bool
	// whether file is one of the fidelity's outputs in one of formats; a drawing beside a model document is not
	// -> FidelityGuidance.outputs

## RenderFormat

A *RenderFormat* is a format a session switched on for a fidelity outside its current group. The RenderFormat writes
its file from the model the graph holds, opening the file only while the write runs, so a person's layout and the cells
only the drawing holds are kept, and then lets the file and its model go. A change a person made in a render format is
brought into the current format by the Render action when every change joins a node by its identity, else by the
Generate action, and only then does the graph read it.

+ RenderFormat(fidelity: FidelityGuidance, format: Format, stamps: RenderStamps)
------
+ format: Format
----
+ write(drawn: ObjectModel): RenderStamp
	// the file is read from disk, written over, stamped, and let go; nothing of its text or model stays in memory
	// refused (FileChangedOutside) when stamps.changed_by_hand(file), so a person's edit is never written over
	// -> PracticeFormats.render
	// -> RenderStamps.stamp
---<<asks>>--> RenderStamps

## RenderStamps

The *RenderStamps* keep, for each render-format file the graph wrote, only its *RenderStamp*: its size, its
modification time, a hash of what was written and whose render wrote it (*RenderedBy*), never its text or a model of
it. A stamp that no longer matches the file says a person changed it since the last write. Whose render wrote a file
is how a fidelity tells its own drawing from another practice's drawing that its declared paths name too, such as a
story map's drawing in an epic's `.context` under UX mockup's `{epic}/.context/{screen}.drawio`, without reading it
(card e7b9a3baf139): *PracticeFiles* places each file a render of a practice that places its files by what they hold
(UX) wrote at the fidelity whose render it was (`rendered_by`), and `UxReading.holds_none_of_its_model` answers that a
drawing, board or HTML page in a render format no UX render stamped holds none of UX's model, so mockup's
`{epic}/{screen}.html` lists no page a UX render did not write (card e01cb67f39a6); a page in UX's current format is
UX's by where it is written, as before. The Render action stamps each drawing, board or page it saves in a render
format of the fidelity it renders at (`Format.is_drawing_board_or_page`); a node edit's drawing is stamped with the fidelity whose
declared outputs name it, and an edit that says no fidelity keeps whose its stamp already says. Stamps are saved with
the graph, beside its manifest and not in it (`rendered`, *SavedStamps*), every field, each drawing by its path from the
project, so a save with no manifest, as after the graph's overlays changed, keeps them too; the next cdd server restores
them wherever it takes the saved graph as its graph's (cards 264a2f807953, 24d58cf0409a): each drawing is listed at the
fidelity that rendered it again, and a drawing changed by hand while no server ran no longer matches its stamp's size
and time, then hash, so its next write is refused. What a save keeps of them is `RenderStamps.saved`: nothing from a
graph whose stamps were neither restored nor written in its process, as a kept worker's, so *SavedGraphFile* keeps the
record the file holds, never writing none over the server's; every stamp, whole, once the saved stamps are restored;
and before that only those stamped in this process, which the save puts over the file's stamp of each other drawing
(`SavedStamps.over`), from the file as *SavedGraphFile* last read or wrote it, or as it reads it for its practices, so
graph.json is read no extra time. Restoring merges by drawing too: a drawing this process stamped keeps its own stamp,
every other takes its saved one (card 24d58cf0409a). A graph read whole again because the
saved graph cannot be used, its graph key differing or its shape older, as after an upgrade, still keeps the stamps the
file holds whose drawing still matches (`restored_still_matching`, card 9fc3aeeed014), since stamps say what is on disk,
not what the graph was made under: *SavedGraphUnusable* carries them (`rendered`) from the read that refused the file,
so graph.json is read no extra time, and a drawing changed since keeps no stamp. *SavedGraphFile* reads the stamps
under its own folder (`SavedStamps.rooted_at`), whatever project the record names, so a graph.json copied to another
checkout, which its graph key already refuses, carries no stamp of the old checkout's drawings into the new one (card
8ccf373dd0e5). Every save drops the stamp of a drawing gone from disk (`SavedStamps.standing`), so the record does not
grow with each drawing ever deleted; and a drawing whose stamp `let_go_of_deleted` let go, deleted from disk, is
remembered until it is stamped again (`let_go`), so neither a save that is not whole nor a restore takes the file's older
stamp of it back, which would refuse the drawing made again as a hand edit. A graph.json whose stamps record is not one
is refused, as one whose manifest is not (*SavedGraphUnusable*); a save that reads such a file for its practices writes
over it, since what it kept is read again from the working copy, but logs a warning naming the file and why first (card
3eef3c04272b).

What a person changed on a drawing by hand stays on it: it is read for a write as a tool last drew it (`read`), and what
they changed is put onto what is written (`write`), as *DrawingMerge* says, the text it was last drawn with kept by
*DrawingsLastDrawn* (card 8821c7a75dd6). Where that text is not kept, a drawing changed by hand is refused until it is
rendered again (`stamp`), as the refusal tells the chat; `graph.synch` leaves it as it is, its edits waiting. Each drawing with no stamp, as one made before stamps were kept or brought by git,
is stamped as it is when a server opens its checkout (`opened_on`, *DrawingsInGit*), so only a drawing with changes git
does not hold, which counts as changed by hand, is refused from the start (card 335eeb2ad3ed). *Graph* holds one (`render_stamps`), told each write so the manifest keeps the file as it is, as *FileTexts*
tells it; *DrawnAgain* and *RemovalWritten* read and write every drawing through it.

+ RenderStamps(written: Callable[[Path], None], clock: Callable[[], int])
------
----
+ read(file: Path): str
	// the file's text for one write, kept nowhere: a drawing changed by hand as a tool last drew it, each cell where the person put it; refused (FileChangedOutside) when that is not known
+ as_it_is(file: Path): str
	// the file's text, a hand edit included: what the cells before an edit are found on, which writes nothing
+ revision: int
	// counted up when whose render wrote a stamped file changes, or a stamp is let go: when rendered_by is worth asking again
+ write(file: Path, written: str, by: RenderedBy | None, over: str | None, ids: Mapping[str, str]): RenderStamp
	// what a person changed on a drawing is put onto written first; staged beside and swapped in (FileSwap), stamped, told to written; refused (FileChangedOutside) when what they changed is not known, or the file changed since over was read
	-> [DrawingMerge](change-log-persistence-model.md#drawingmerge).onto(written, ids)
+ stamp(file: Path, written: str, by: RenderedBy | None): RenderStamp
	// by none keeps whose render the file's stamp already says
+ rendered_by(practice: str): dict[Path, str]
	// each file still there a render of practice wrote, with the fidelity whose render it was
+ changed_by_hand(file: Path): bool
	// a file with no stamp is one git ignores or one made since the checkout was opened, so it is read over as it is
+ saved(project: Path): SavedStamps | None
	// none when nothing is stamped or restored, as a kept worker's graph, so its save keeps the file's; whole once restored
+ kept(): dict[Path, RenderStamp]
	// each stamp by the file's whole path
+ restored(stamps: dict[Path, RenderStamp])
	// the stamps a saved graph kept, each as it was saved, for each drawing this process has not stamped
+ restored_still_matching(stamps: dict[Path, RenderStamp])
	// as restored, only the stamps whose drawing still matches: what a graph read whole again under another key keeps
+ opened_on(in_git: DrawingsInGit)
+ let_go_of_deleted(): list[Path]
+ holds_changes_by_hand(file: Path): bool
	// changed by hand since the last write, or before and still beside what it wrote
---<<keeps>>--> RenderStamp

## DrawingsInGit

The drawings and boards of the checkout that holds a folder, as git knows them, asked once for all of them: none of a folder in no checkout, and none git ignores (card 335eeb2ad3ed). *RenderStamps* stamps from them each drawing it keeps no stamp of as a server opens the checkout.

------
+ is_there: bool
----
+ all(): list[Path]
+ uncommitted(): list[Path]

## RenderStampsFile

The render stamps on disk, `render-stamps.jsonl` in the folder the Change Log is kept in, out of git (card 335eeb2ad3ed). A line is written for each stamp taken and each let go, and the last line of a drawing stands, so the cdd server that ends and the one started in its place both write the file and neither loses a stamp of the other's. *RenderStamps* reads what was written since it last read before it answers anything, so a graph opened by names, which reads no saved graph, refuses to draw over a drawing a person changed before the server started or after, and takes a drawing the other server drew for no hand edit. Each drawing is named from the folder, so the stamps stay true of a checkout moved with it. A line that is no stamp is refused, naming the file and the line (*RenderStampsUnreadable*). Once the file is past a megabyte, the next server writes it again with each drawing's last stamp alone.

------
----
+ since_read(): dict[Path, RenderStamp | None]
+ keep(drawing: Path, stamp: RenderStamp | None)

## DrawnPlaces

Where CDD last drew the cells of each drawing, a file for each drawing in the folder `drawn-places` of the checkout's main session, out of git, which every session of the checkout shares (`opened_on`); a new worktree starts from the main clone's record while its drawing is the main clone's (card 9b99bbcde8f2). Each time a drawing is written over, it compares the drawing as it stood with where CDD last drew it, keeps the places a person gave, and answers in words each one the new drawing did not keep. For a drawing with no record, as in a new clone, the render says where a layout alone puts each cell (`CellsPlaced.laid_out`): each that stands elsewhere may be a person's, and one the new drawing does not keep is told once as places that may have been put back, for a whole sub-epic dragged together and a bar made wider too; nothing is said when nothing was put back. A record that cannot be read is refused, naming the file (*LastDrawnUnreadable*).

## SavedStamps

The render stamps a save of the graph keeps, beside its manifest (card 24d58cf0409a): whole when they are every stamp
the graph keeps, so a save writes them as they are; not whole when the graph stamped drawings before it restored any.

------
+ project: Path
+ stamps: dict[Path, RenderStamp]
+ whole: bool
+ let_go: frozenset[Path]
	// the drawings the graph let go of, deleted from disk, before it restored any
----
+ {static} from_record(record: dict): SavedStamps
	// RenderStampsUnreadable naming what is wrong when record is not one, and the drawing by its whole path
+ record: dict
	// the project, and each stamp by its drawing's path from it
+ rooted_at(project: Path): SavedStamps
	// each drawing at the same name under project, the folder whose saved graph file read them; one outside the project whole
+ over(kept: SavedStamps | None): SavedStamps
	// as they are when whole or the file keeps none; else the file's stamp of each drawing these do not stamp nor let go, and these
+ standing(): SavedStamps
	// without the stamp of a drawing gone from disk: what every save writes
---<<keeps>>--> RenderStamp

## RenderStamp

A *RenderStamp* is what is left in memory of one write of a render-format file: enough to tell the graph's own write
from a person's, about a hundred bytes for each file.

------
+ size: int
+ modified: int
+ written_hash: bytes
	// 16 bytes of blake2b over what was written
+ unsure: bool
	// taken within a clock tick of the file's time, so compared by its hash, as FileTexts judges a racily clean file
+ by: RenderedBy | None
	// whose render wrote the file; none when the writer did not say
----
+ {static} from_written(file: Path, written: str, by: RenderedBy | None, clock: Callable[[], int]): RenderStamp
	// the file's size and modification time as it stands after the write, and the hash of written
+ matches(file: Path): bool
	// size and modified compared first; the hash only when either differs or the stamp is unsure
+ {static} from_record(record: dict): RenderStamp
	// the stamp a saved graph keeps; RenderStampsUnreadable naming the field missing or of the wrong type, never cast
+ record: dict
	// every field as JSON keeps it in the saved graph's rendered record
+ {static} as_it_is(file: Path, clock: Callable[[], int]): RenderStamp
+ {static} of_no_known_text(): RenderStamp

## RenderedBy

The practice, by its key, and the fidelity whose render wrote a render-format file, kept on its *RenderStamp*.

------
+ practice: str
+ fidelity: str

# Clean Engineering

*CleanEngineering*, with its readers in `cdd_guidance/practices/clean_engineering/reading/graph_reading.py`. It reads each source file with its language's class model, then the model documents `{folder}/.context/*-model.md` of the folders in scope.

## Nodes

```
Module      clean_engineering:Module:{folder}                 a folder that owns .context/module-context.md
Package     clean_engineering:Package:{folder}                any other folder with source
OoadClass   clean_engineering:OoadClass:{file}:{class}        facts: folder, plus the class's graph_facts
Property    clean_engineering:Property:{file}:{name}:{class}  facts: owner; a getter's measurements
Operation   clean_engineering:Operation:{file}:{name}:{class} facts: parameters, owner, line_count, callees, ...
Parameter   clean_engineering:Parameter:{file}:{name}:{class}.{operation}
```

A file's top-level functions are operations of the `_module` class its language model gives that file. The Clean Engineering practice keeps the class model each model document describes and answers `described_member(owner, name)`; the graph holds no copy of those members.

## Edges

```
owns         direct        Practice|Module -> Module|Package, Module|Package -> OoadClass, OoadClass -> Operation
belongsTo    relationship  Package -> enclosing folder, OoadClass -> its folder
properties   grouped       OoadClass -> Property
relative     direct        OoadClass -> Property whose type names another loaded class
hasType      relationship  Property -> OoadClass its type names
dependsOn    relationship  OoadClass -> OoadClass a property's type names
hasParameter relationship  Operation -> Parameter
returns      relationship  Operation -> OoadClass its return type names
```

`invokes`, `invokedBy`, `usedBy`, `demonstrates`, `demonstratedThrough`, and `retrievedUsing` are recorded here by Stories and BDD when they link.

## Rules

`cdd_guidance.practices.clean_engineering.rules`.

# DDD

*Ddd*, with its readers in `cdd_guidance/practices/ddd/reading/graph_reading.py`. `reads_after = (CleanEngineering,)`: its building blocks are the classes Clean Engineering read, seen through the stereotype their declaration gives them, or, in a folder a bounded context covers or where a class carries a DDD stereotype, the one their name gives them (`TacticalClass.inferred_kind`); a class with neither is not a building block. A building block is a `BuildingBlock` node that holds the class and works out its tactical facts from the class's operations; the class's own facts stay the class's, and the class stays Clean Engineering's node.

## Nodes

```
BoundedContext  ddd:BoundedContext:{folder}:{name}   a folder holding .context/bounded-context.md; the whole folder when none does
Aggregate       ddd:Aggregate:{folder}               a folder outside tests/ and test-utils/ holding building blocks
EntityRoot | Entity | ValueObject | Repository
                ddd:{kind}:{file}:{class}            facts: folder, the class's facts, tactical facts
```

## Edges

```
owns        direct        Practice|BoundedContext -> BoundedContext, BoundedContext -> Aggregate, Aggregate -> member
root        direct        Aggregate -> EntityRoot
belongsTo   relationship  BoundedContext -> outer context, Aggregate -> BoundedContext, member -> Aggregate
accesses    relationship  Repository -> the EntityRoot its operations return
associates  relationship  EntityRoot -> EntityRoot whose file it links, `// foreign [Name](path)`
```

## Rules

`cdd_guidance.practices.ddd.rules` together with every Clean Engineering rule.

# Stories

*Stories*, with its readers in `cdd_guidance/practices/stories/model/graph_reading.py`. It reads the TypeScript and JavaScript story tests into a story model (`TypeScriptStoryMap`), or the story maps (`StoryMap`) when there are none, and `StoryMap.record` has each object add itself to the practice graph.

## Nodes

```
Epic | SubEpic       stories:{Epic|SubEpic}:{folder}:{name}
Story                stories:Story:{file}:{name}
Background           stories:Background:{file}:{label}
Scenario             stories:Scenario:{file}:{name}
Given | When | Then | Step
                     stories:{type}:{file}:{line}:{label hash}   facts: keyword, text, phase, callees, ...
Example              stories:Example:{file}:{name}               a plain node
TestRun              {results.json of the run}                   read on demand only; facts: release, sub_epic_folder, report, accepted
TestResult           {TestRun id}:{entry number}                 read on demand only; facts: key, screen, by, result, verdict, reason, place,
                                                                 and the identities of the step, scenario, story, sub_epic and epic it tested
```

`TestRun` and `TestResult` are on demand (`StoriesReading.on_demand_types`): no load or save reads or keeps them, and `GraphPractices.load_on_demand` reads them from `.sessions/<release>/e2e-test-results/<epic>/<sub-epic>/<run>/results.json` when a view asks (`TestRuns`, `cdd_guidance/practices/stories/model/test_runs.py`).

## Edges

```
decomposedInto  direct        Practice|Epic -> Epic|SubEpic|Story
background      direct        Story -> Background
scenarios       direct        Story -> Scenario
steps           direct        Scenario|Background -> step
ands            direct        step -> its continuation
examples        direct        Scenario -> Example
results         direct        TestRun -> TestResult               (on demand)
tested          relationship  TestResult -> the step it tested    (by the step's kept identity, else the place it ran from)
```

`link` (when Clean Engineering is loaded):

```
invokes         relationship  step -> Operation it calls          (Operation -> step as invokedBy on Clean Engineering)
uses            relationship  Epic -> Module of those operations  (the top-level epic whose tree holds the step; usedBy back on Clean Engineering)
observes        relationship  phased step -> Example its body names
demonstrates    grouped       Example -> OoadClass it names       (demonstrates, demonstratedThrough back on Clean Engineering)
retrievedUsing  relationship  Example -> Property it reads        (and back on Clean Engineering)
```

## Rules

`cdd_guidance.practices.stories.rules`.

# BDD

*Bdd*, with its readers in `cdd_guidance/practices/bdd/model/graph_reading.py`. Each spec file's language model (`PythonBddModel`, `TypeScriptBddModel`) parses its describe tree, whose objects are added as they are.

## Nodes

```
Spec          bdd:Spec:{file}
Description | Context | Observation
              bdd:{type}:{file}:{line}:{name}
```

## Edges

```
owns          direct        Practice -> Spec
descriptions  direct        -> Description
contexts      direct        -> Context
observations  direct        -> Observation
invokes       relationship  Observation -> Operation|Property it drives   (link; invokedBy back on Clean Engineering)
```

## Rules

`cdd_guidance.practices.bdd.rules`.

# UX

*Ux*. A working-copy load reads no UX files. It offers the node types `UxMap`, `Screen`, `Region`, `Control`, `StoryDemoControl`, `Interaction`, `Transition`, `ContentType`, `NavComponent`, `UxContext`, and checks `cdd_guidance.practices.ux.rules` on UX maps put on a graph.

# Pattern overlays

Each adds nodes and rules when `overlays` names it. Its rules live in `cdd_guidance/patterns/{pattern}/practices/{practice}/rules`, and its node types and rule slugs in that folder's `model/schema.yaml` and `model/rules.yaml`.

- `lern_domain_driven` (`LernOverlay`) — on DDD: each aggregate's tier files (`NodeRoot`, `ClientRoot`, `Route`, `JsonStore`, `View`), and the behavior test files (`BehaviorShared`, `BehaviorDomain`, `BehaviorServer`, `BehaviorPlaywright`, `BehaviorE2e`); on Stories: the story test files (`StoryShared`, `ServerSpec`, `DomainSpec`, `PlaywrightSpec`). Edge kinds come from the pattern schema (`owns`, `views`, `nodeRoot`, `interacts`, `calls`, `writes`, `nodeRepository`, `view`, `clientRoot`, ...). A bounded context's `ContextMapping`s, from its `Local → Remote` lines, are DDD's own nodes (`DddReading`), whether or not a pattern is applied.
- `cdd_architecture` (`CddArchitectureOverlay`) — on Clean Engineering: `ArchPractice` for each practice class, linked by `describedBy`, `formats`, `reading`, and `declares` to its `ArchPracticeDocument`, `ArchPracticeFormats`, `ArchPracticeReading`, and `ArchNodeSchema`; `ArchModelParse` for each file that reads a model's text outside the readings; and `AccessRoute`, `AccessNode`, `AccessHandWrittenAdapter`, and `AccessAnnotatedToolset`, one per file, with the facts its rules read.
- `cdd_claude_mod` (the base `GraphOverlay`) — adds no nodes; its guidance gives its rules their prose.

The behaviour of a load on `harness/graph/_examples/input` is specified in `harness/graph/graph_spec.py`.
