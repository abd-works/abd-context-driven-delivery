# harness/graph

This is the proposed object model for [plan-change-log-persistence.md](../../../.sessions/main/plan-change-log-persistence.md), which also lists the code it removes. It names only the classes the plan adds or changes. Every other class stays as `harness/graph/.context/graph-populate-model.md` writes it, and that document stays canonical. Once the code is written, these classes move into it.

It follows the shape the code already has (`patterns/cdd_architecture`, `edits-live-on-the-base-node`): the knowledge graph's *Node* and *ModelNode* stay the base, and a practice's node classes, such as *StoryNode*, keep their type-safe edits, each built on a base edit. What changes is the base node a practice's node class extends: a *PersistentNode*, a subtype of *ModelNode*, whose base edits persist themselves. A PersistentNode is persisted as a node is today, in the graph's JSON (*SavedNode*), and on top of that it appends each edit to the graph's *ChangeLog* and writes its own lines (*NodeLines*) in every format the graph has active. No class beside the nodes decides how an edit is saved.

- **Purpose:** Keep every edit the moment it is made, and bring each format the person uses up to it.
- **Seam (terms):** Graph, PersistentNode, NodeChange, ChangeLog, FilesOfChange, FailedWrite, HandEditConflict, FilesInConflict, FileInConflict, HandEdit, WriteFailuresTold, DrawnElements, DrawingMerge; the MCP operation `graph.synch`
- **Dependencies (one-way):** harness/guidance (*PracticeFormats*, *FidelityGuidance*), harness/annotations, harness/agent_tools

## Constraint

Change a model only through its node operations. Each base edit on a *PersistentNode* records its *NodeChange* in the log first and only then changes the node and writes it, so an edit the log does not hold was never answered. Write a format's file only through the node's own lines (*NodeLines*, kept once by *FileTexts*): a file changed by hand since its text was kept is refused (*FileChangedOutside*), and nothing a person wrote in it is ever written over. The edit is made all the same: it is put beside the hand edit where both can stand, and where they cannot, every screen shows the tool's edit and the file keeps the person's until the person chooses (*FilesInConflict*; for a drawing, element by element, *DrawingMerge*). Read a file's text only through the one function that knows the files in conflict, or one screen shows the person's words while another shows the tool's. Which formats are active stays where the session already keeps it, in each fidelity's `formats` in `session.json`; the graph reads it as its `active_formats` and keeps no second list.

## Graph

What changes: the *Graph* holds its *ChangeLog* as a part it makes once, and answers its active formats. It loads from its saved graph and the files changed since, then writes in each active format the changes its log holds after that format's position, so a change no format wrote, such as one kept before a stopped server wrote it, is written once and a change a format holds is never written twice. A format is switched on by setting the graph's active formats, and every format added is synched with the log at once, by replaying the changes it missed on the nodes they name.

- **Keeping Changes.** Every base edit of a *PersistentNode* appends to the Graph's *ChangeLog*. On loading, the Graph reads the files changed since its save, then synchs every active format from its own position in the log.
- **Writing Formats.** The Graph answers which formats are active, read from each fidelity's formats in the session, and setting them saves them there and synchs each format added. Synching asks each change an active format missed, such as after a failed write, to write itself again in that format. Once the saved graph and every active format hold a change, the Graph asks the log to trim up to it.
- **Keeping Hand Edits.** The Graph holds its *FilesInConflict* as a part it makes once, so every read of a file a person and a tool changed at the same place takes the text with the tool's edits. It keeps the text of each file it reads, packed, as it hashes the file: 792 files, 9.1 MB, 2.7 MB packed. That text is what a *FileInConflict* starts its merge from; without it nobody can tell a hand edit from what the file always held.
- **Refreshing Beside Edits.** A refresh never holds an edit back for longer than it takes to read one file. It reads each named file in a build of its own, as an edit's own read of a file does: only the practices that read that file, with no rule run and the links of the practices that read after them owed (*LinksOwed*). Between two files, then before the owed links and before each step of the rules, it lets the graph go while a call waits for it. The graph is whole after each build, so an edit made in between finds every node, and a file an edit changes meanwhile is read again by the step after. The refresh answers once all its steps are done. When a tool names a node the Graph does not hold, the file it names is read again first if it changed by hand since the Graph read it, and only then is the node answered as missing.

+ Graph(practices: Iterable[PracticeGuidance] | None = None)
------
+ in_conflict: FilesInConflict
+ synch_turn(): Iterator
+ text_read(path: Path): str | None
+ refresh(paths: list[str], call: ToolCall | None = None): GraphLoaded
	// one build for each file, and the graph let go between them while a call waits
	-> [FilesInConflict](change-log-persistence-model.md#filesinconflict).settle(path)
	-> [FilesInConflict](change-log-persistence-model.md#filesinconflict).text_of(path)

// Keeping Changes
+ << composition >> changes: ChangeLog
+ load(folder: Path): GraphLoaded
	// the changes a format has not written are written before the graph answers any call; a log line that does not parse refuses the load, naming the file, the line and the position before it
	-> synch()

// Writing Formats
+ active_formats: list[str]
	// read from each fidelity's formats in the session, never kept by the graph
+ active_formats = formats: list[str]
	// saved to each fidelity's formats in the session; every format added is synched before the setter returns
	-> synch()
+ synch(): int
	// every active format is written a change only after every change before it
	// each file in conflict is merged again first
	-> [FilesInConflict](change-log-persistence-model.md#filesinconflict).settle(path)
	-> [ChangeLog](change-log-persistence-model.md#changelog).position_of(fidelity, format)
	-> [ChangeLog](change-log-persistence-model.md#changelog).after(position)
	-> [NodeChange](change-log-persistence-model.md#nodechange-value-object).write_on(graph, format)
+ save_json(): GraphSaved
	// the log is trimmed only to the position this save covers and every active format has passed
	-> [ChangeLog](change-log-persistence-model.md#changelog).trim_to(position)

## PersistentNode : ModelNode

The *PersistentNode* is the base node every practice's node class extends, as *StoryNode* extends *ModelNode* today. Its base edits (rename, change a field, remove, move before a sibling, add under a parent) each persist themselves in three ways, in this order: it appends the edit as a *NodeChange* to the graph's log, it changes itself and its tree in the graph, which the graph's JSON saves as it saves any node (*SavedNode*), and it writes its own lines in every active format.

- **Keeping the Change.** The edit is a *NodeChange* in the log before the node changes, so a crash never loses an answered edit and a replay makes the same edit again. The node is then saved in the graph's JSON as a *SavedNode*, as every node is today.
- **Writing Its Formats.** For each of the graph's active formats, the node writes its own lines where that format places it (`places`), through the practice's formats, and records in the log that the format has passed the change.
- **Keeping a Hand Edit.** When a person changed the file since the graph read it, the node tries three ways in turn. First it makes the edit on the node as the person's file now holds it, and keeps that when the person's words survive. Else it makes the edit on the text the graph read, and the three texts are merged by lines. Else the file is left as the person has it and is kept apart (*FilesInConflict*), the graph takes the edit, and the chat is told once. In each case every screen shows the tool's edit.
- **Telling the Chat.** A hand edit in another format than the one the node is written in becomes a *HandEdit*, a file kept apart a *HandEditConflict*, and any other failed write a *FailedWrite*. Each is told to the chat through the graph's *WriteFailuresTold*. After a *HandEdit* or a *FailedWrite* the format's place in the log stays before the change, so nothing is lost: the chat applies the hand edit through the node tools, or fixes the file or the code and calls `graph.synch`, which writes every change the format missed.
- **Answering the Chat.** A tool answers the node as the graph holds it at that moment, found again by its path, since a refresh may have replaced the graph's nodes between the edit and the answer; the old node has lost its parents, and its path with them.

+ PersistentNode(name: str, sequential_order: int, graph: Graph | None = None)
------
+ field_edited(field: str, text: str): PersistentNode
+ linked(relation: str, target: str): PersistentNode
	// target is the other node's path, or a markdown link to it; a link the node has already changes nothing
	-> [LinkEdit](change-log-persistence-model.md#linkedit).checked()
+ unlinked(relation: str, target: str): PersistentNode
	// target may name a path no node is at any more
	-> [LinkEdit](change-log-persistence-model.md#linkedit).checked()
+ relinked(relation: str, old: str, new: str): PersistentNode
	// new takes the place old has among the links
	-> [LinkEdit](change-log-persistence-model.md#linkedit).checked()
+ moved_under(parent: PersistentNode, before: str): PersistentNode
	// before is the path of a child of parent; empty puts the node last
	-> [NodeMove](change-log-persistence-model.md#nodemove).checked()
	-> lines_moved_under(move)
	-> MovedInGraph.made_under(node, parent, before)
+ lines_moved_under(move: NodeMove): bool
	// a markdown heading moves with every node headed under it; another format says how it moves a node's lines
+ added(kind: str, name: str, before: str, fields: Mapping[str, Any]): PersistentNode
+ child_written(add: NodeAdd): Node
+ for_chat(call: ToolCall): object

// Keeping the Change
+ persist(change: NodeChange): PersistentNode
	// a node is never changed before its change is in the log
	-> [ChangeLog](change-log-persistence-model.md#changelog).append(change)
	-> _write_json()
	-> _write_formats(change)
+ replay(change: NodeChange): PersistentNode
	// a change replayed from the log is never appended to it again
- _write_json(): None
	// put off, as the graph's JSON is saved today, so an edit never waits for graph.json; the log holds the change until then
	-> [SavedNode](graph-model.md#savednode).from_node(node)
	-> [Graph](change-log-persistence-model.md#graph).save_json()

// Writing Its Formats
- _write_formats(change: NodeChange): None
	-> write_in(format, change)
+ write_in(format: str, change: NodeChange): None
	// a format whose file changed by hand is never written over
	-> [NodeLines](graph-populate-model.md#nodelines).write_over(lines)
	-> [ChangeLog](change-log-persistence-model.md#changelog).passed(fidelity, format, change.position)
	// only for a format on for the node's fidelity; a format off never passes a change
	// in the file the node is written in, a hand edit is kept and the tool's edit put beside it, else the file is kept apart
	-> [FileInConflict](change-log-persistence-model.md#fileinconflict).keeps_hand_edit(on_disk, written, change)
	-> [FileInConflict](change-log-persistence-model.md#fileinconflict).merged_with(on_disk)
	-> [FilesInConflict](change-log-persistence-model.md#filesinconflict).keep(path, read, edited)
	// a drawing changed by hand is joined with its render element by element
	-> [DrawnElements](change-log-persistence-model.md#drawnelements).renamed(ids)
	-> [DrawingMerge](change-log-persistence-model.md#drawingmerge).DrawingMerge(last_drawn, on_disk, rendered)
	-> [DrawnElements](change-log-persistence-model.md#drawnelements).changed_since(last_drawn)
	-> _tell_hand_edit(format, refused)
	-> _tell_failed(format, change, error)

// Telling the Chat
- _tell_hand_edit(format: str, refused: FileChangedOutside): None
	// the file's lines are never written over; the chat applies the edit through the node tools, which persist it like any edit
	-> [HandEdit](change-log-persistence-model.md#handedit-value-object).of(refused, format)
	-> [WriteFailuresTold](change-log-persistence-model.md#writefailurestold-interface).hand_edit(edit)
- _tell_failed(format: str, change: NodeChange, error: Exception): None
	// the format's place stays before the change, so the chat's graph.synch writes it once the file or the code is fixed
	-> [WriteFailuresTold](change-log-persistence-model.md#writefailurestold-interface).failed(write)

## FieldText

*FieldText* is the text an edit gives one field of a node, read as the type the node's kind says the field holds (`PersistentNode.editable_fields`): text as it is, a list, a mapping, a number or a yes or no as JSON. It refuses a field the kind does not write (*FieldNotEditable*), saying which tool edits it or why none does, and text that writes no value of the field's type (*FieldTextUnreadable*), before any line is written.

## WrittenLinks

*WrittenLinks* is how the formats of a kind of node write its links of one relation (`PersistentNode.editable_links`): the relation, the fact that holds each link as it is written, and the edge each target records back. It reads and writes them on a node, finds the node a path leads to among the types the practice's schema lets the relation lead to (`PracticeSchema.linked_types`), and says why a path cannot be linked. A practice extends it for a relation whose links it writes another way or that asks more of its target.

+ WrittenLinks(relation: str, fact: str, back: str = "")
------
+ held_by(node: PersistentNode): list[str]
	// each link as its file writes it, in order
+ written_in(read: PersistentNode): list[str]
+ write_in(read: PersistentNode, links: list[str])
+ taken(moved: MovedInGraph, node: PersistentNode, links: list[str])
	// the graph drops and relates the relation's edges, and each edge back, as a read of links would
+ named_by(node: PersistentNode, written: str): str
	// the path of the link written names
+ target_of(node: PersistentNode, path: str): Node | None
+ text_of(target: Node): str
	// the link a path given alone is written as
+ refused(node: PersistentNode, path: str): str
	// why node cannot be linked to the node at path; empty when it can
	-> PracticeSchema.linked_types(node_type, relation)

## LinkEdit

*LinkEdit* is one link of a node added, taken out, or put in another's place. Before any line is written it refuses a relation the node's kind does not write (*RelationNotEditable*), saying which tool edits it or why none does, a link to take out that the node does not have (*LinkNotHeld*), and a link to put in that the relation cannot hold (*LinkNotWritable*). Every check of a link is made here, so a check of how many links of a relation a node may have belongs here too.

+ LinkEdit(node: PersistentNode, relation: str, taken_out: str, put_in: str)
------
+ checked(): LinkEdit
	-> [WrittenLinks](change-log-persistence-model.md#writtenlinks).refused(node, path)
+ made_on(links: list[str]): list[str]
+ is_made_on(links: list[str]): bool
+ write_in(read: PersistentNode)
+ is_written_in(read: PersistentNode): bool
+ taken(moved: MovedInGraph)

## NodeMove

*NodeMove* is one node moved under a parent, just before a child the parent holds or last. It refuses a move the graph cannot hold (*NodeNotMovable*), saying why, before any line is written: under the node itself or a node under it, under a parent the practice's schema puts no node of its kind under (`PracticeSchema.holds_under`), under a parent written in another file, before a node the parent does not hold, or beside a node of its name.

+ NodeMove(node: PersistentNode, parent: PersistentNode, before: str)
------
+ parent: Node
+ sibling: Node | None
+ changes_nothing: bool
----
+ checked(): NodeMove

## NodeAdd

*NodeAdd* is one new node put under a parent, just before a child the parent holds or last, with the facts it is given. It refuses an add the graph cannot hold (*NodeNotAddable*), saying why, before any line is written: a type the practice's schema does not put under the parent (`PracticeSchema.holds_under`) or no tool adds there (`PersistentNode.child_kinds`), a fact the type does not take, no name or one a child already has, or a place no child of the parent is at.

------
+ parent: Node
+ sibling: Node | None
----
+ checked(): NodeAdd
------

## NodeRename

*NodeRename* is one node called by a new name. It refuses a rename to a name another child of the node's parent already has (*NodeNotRenamable*), naming that child, before anything is logged or written, as the persisted decorator checks every rename tool, whichever kind of node writes it. A part of a model no practice holds, such as a story of a story map shown, is checked against the node the graph holds at the path the new name gives it. The same name under another parent, and a node its place names, such as a step, are allowed.

## DeclaredTools

*DeclaredTools* is the node tools one kind of node gets from what its class says is edited of it: `edit_field` from `PersistentNode.editable_fields`, `link`, `unlink` and `relink` from `editable_links`, `move_under` from `movable_under`, `move_before` and `remove` from `ordered_under`, and `new_<type>` for each type of `child_kinds`. They are made once, on the class that declares them, each calling the base edit of *PersistentNode*; a class that writes one of these tools itself keeps its own.

------
----
+ made(): Iterator[Callable]
## NodeChange

A *NodeChange* is one edit to the model, as the node tool that made it was called, such as `story.rename` on `sell-books/fill-cart/add-book-to-cart`, from Add Book, to Add One Book. The NodeChange keeps its place in the log, the node path it was made on and the node's name before it, the operation with its arguments, and where it came from: the UI, a chat, or the chat applying a hand edit.

It also keeps what a format written later cannot find out any more. `held_in` is the file that wrote the node's own lines in each other format when the change was made, so a format that now finds the node in no file of its own can tell a node lost by a hand edit, which waits and is told, from one the format never held, which passes. `written_at` is what a removed node had in each other format, read while the graph still held it. `new_path` is the path a rename gave the node, which every later path follows, so the log and the graph join a node by its path and never by its name.

The NodeChange replays itself by finding its node on a graph and asking it to make the same edit again without logging it, and writes itself in one format by asking its node to write its lines there. Nothing else parses a change.

+ NodeChange(position: int, node_path: str, node_name: str, operation: str, arguments: dict[str, str], source: ChangeSource)
------
+ position: int
+ node_path: str
+ node_name: str
	// the node's name before the edit, so a format whose text holds more than the name, such as a class card's label, replaces only the old name
+ operation: str
+ arguments: dict[str, str]
+ source: ChangeSource
+ line: str
	// one JSON object on one line, so a change cut short by a crash is the last line alone and is refused by its position
+ held_in: dict[str, str]
----
+ from_line(line: str): NodeChange
	// a line that does not parse is refused with the log file and the position before it, never skipped
+ replay_on(graph: Graph): PersistentNode
	-> [Graph](graph-populate-model.md#graph).node(node_path)
	-> [PersistentNode](change-log-persistence-model.md#persistentnode--modelnode).replay(change)
+ write_on(graph: Graph, format: str): None
	-> [Graph](graph-populate-model.md#graph).node(node_path)
	-> [PersistentNode](change-log-persistence-model.md#persistentnode--modelnode).write_in(format, change)

## ChangeLog

The *ChangeLog* is the session's record of every edit not yet folded into the saved graph and every active format. It is a JSONL file in the session's folder and is never committed. It appends each *NodeChange* as one line and flushes it to disk before it answers, so a change it has answered survives a crash. It keeps how far each fidelity's format has written, with each later change the format wrote while an earlier one waits for another file, and it drops the changes up to a position once the saved graph and every format hold them.

Stopping the cdd server at any moment loses no answered edit and leaves a log the next server reads. A line the server was stopped in the middle of has no end, and its edit was never answered: the next append first cuts the file back to its last whole line, as `RenderStampsFile` does, and a read leaves that part out. Today the next line joins it, and every read of the log then fails (*ChangeLogUnreadable*). A trim writes the lines it keeps in a file beside the log and swaps it in (*FileSwap*): today it empties the log before it writes it again, so a server stopped in between loses every change not yet written. An append and a trim each hold the log's lock file (*LockFile*) while they write, since the server that ends and the one started in its place both have the log open for a moment, and a line one appends while the other swaps would go with the old file. A line with an end that does not read is still refused with the file and its position, never skipped.

+ ChangeLog(file: Path)
------
+ last_position: int
----
+ append(change: NodeChange): NodeChange
	// a change is on disk before append returns; positions only ever grow by one
+ after(position: int): list[NodeChange]
	-> [NodeChange](change-log-persistence-model.md#nodechange-value-object).from_line(line)
+ passed(fidelity: str, format: str, position: int): None
+ position_of(fidelity: str, format: str): int
	// kept per fidelity and format: a format switched off for one fidelity keeps its position and falls behind without error, even while another fidelity has it on
+ trim_to(position: int): None
	// never drops a change an active format has not passed, or that the saved graph does not hold
+ wrote(written: FidelityFormat, position: int): None
+ holds(written: FidelityFormat, position: int): bool
+ waiting_for(written: FidelityFormat): list[NodeChange]
+ left_waiting(written: FidelityFormat, missed: list[int]): None
+ passed_over(written: FidelityFormat, position: int): None
+ held_by(written: FidelityFormat): int
+ failed(format: str, failure: str, file: Path, position: int, through: int | None = None): None
+ failures_at(format: str): dict[int, Path]
+ changes_since(position: int): ChangesSince
+ path_since(path: str, position: int): str | None
+ turn_let_go(): Iterator[None]

## FilesOfChange

*FilesOfChange* are the files one change writes in one format, so a change that waits holds back only the later changes of its own files. They are the file its tools named, when that file is the format's; the file that held the node in the format when the change was made (*NodeChange* `held_in`); where the graph writes the node in the format now; and, for a move or an addition, the file of the parent or the sibling it names. In a code format they are also the files of the nodes under it, whose code names it, and so for a change that moves its path. A drawing draws a node from every file it is written in, so in a drawn format they are the files of every format. A change that is in no file of the format goes by the file its tools named.

------
+ files: set[str]
----
+ meet(other: FilesOfChange): bool

## FailedWrite

A *FailedWrite* is a change a node could not write in one format: the change, the format, the file and the error. The file is the one that format writes for the node (`PersistentNode.file_in`): where the graph places the node in that format, a drawing beside a file it is written in, and only else the file its tools named it by, since a failure naming a file the format never writes sends the chat to fix the wrong file (card 65dea786592b). It is what the chat is told, and what the chat synchs once it has fixed the file or the code.

+ FailedWrite(change: NodeChange, format: str, file: Path, error: str)
------
+ << association >> change: NodeChange
+ format: str
+ file: Path
+ error: str

## HandEditConflict

A *HandEditConflict* is the *FailedWrite* told when a file is kept apart (*FilesInConflict*): the person and a tool changed the same place in it. It says which file, what the person changed there and what the tool changed, that every screen shows the tool's version, and that the file still holds the person's. Fix sends that to the chat, which puts in the file what the person then chooses. The conflict ends when the three texts merge with no line changed by both, as when the person puts the line back, writes the tool's version there, or the chat makes the hand edit through a node tool.

It is told once when the conflict begins. The badge goes on showing it from the file kept, before and after a restart, and not from the Change Log's failures, since a later change the format writes clears those. When no text the graph read is known, as for a file changed while no cdd server ran, nobody can tell a hand edit from what the file always held: the change is made on the file as it is, and one whose node is not there is told as a plain *FailedWrite* (issue #218).

+ HandEditConflict(change: NodeChange, format: str, file: Path, error: str)
------
+ << extends >> FailedWrite

## FilesInConflict

*FilesInConflict* are the files of one graph that a person and a tool changed at the same place, so the two changes cannot both be written. The person decided on 2026-12-14 that every screen then shows the tool's edit until Fix is pressed, and the hand edit stays in the file untouched. For each such file it keeps a *FileInConflict*, and every read the graph makes of the file takes the text with the tool's edits (`text_of`), never the file on disk.

They are kept in `files-in-conflict.json` beside the Change Log, out of git by a line of its own in `.sessions/.gitignore`, written beside and swapped in (*FileSwap*) each time one changes. `GraphReads.open_names` restores them before it reads any file, when the cdd server starts and when a graph let go of while idle is opened again, so the screens show what they showed before. The graph of the whole checks (*WholeCheck*) and a build in a worker are given the same ones, so a validate judges what the screens show.

A practice's reader, *FileLines* and `Source.whole_file` each read a file's text through one function beside `long_path` in `file_lines.py`, which asks the files in conflict of the graph that is reading on this thread (*BuildReads*) and else reads the disk. One map for the whole process would be wrong, since two sessions working in one checkout can each keep a text of their own for the same file. 21 places in the practices open a file themselves today, and about 9 more on the same paths: each calls that function. A spec opens, refreshes, views and edits a small shop with one file kept apart, and fails when that file is read from disk.

------
+ kept: list[FileInConflict]
----
+ text_of(path: Path): str | None
	// the text with the tool's edits; none for a file not in conflict, which is read from disk
+ keep(path: Path, read: str, edited: str): FileInConflict
	-> [FileInConflict](change-log-persistence-model.md#fileinconflict).FileInConflict(path, read, edited)
+ settle(path: Path): bool
	// tried each time the file on disk or the kept text changes, and at graph.synch; a clean merge is written and read again, and the kept texts are dropped

## FileInConflict

A *FileInConflict* is one file a person changed by hand while a tool edits it: the text the graph read before the person changed it, and that text with the tool's edit made on it. With the file on disk they are the three texts of a three-way merge: what both started from, the tool's version and the person's. The merge is made by lines, by `git merge-file`, so changes to different lines both stand. It is kept (*FilesInConflict*) only when the three do not merge. Its *NodeChange*s then count as written in the file's own format, because the kept text holds them on disk: no later edit waits behind them, a restart replays nothing, and a synch writes nothing twice.

+ FileInConflict(path: Path, read: str, edited: str)
------
+ path: Path
+ read: str
+ edited: str
----
+ keeps_hand_edit(on_disk: str, written: str, change: NodeChange): bool
	// whether the person's words survive in written, the file on disk with the tool's edit made on the node found there: no word the person put in is gone, and no word they took out is back
	// a rename is read with the new name in place of the old; a move also asks that the node still stands among its siblings where the graph held it
+ merged_with(on_disk: str): str | None
	// none while a line is changed by both

## HandEdit

A *HandEdit* is a change someone made to a format's file outside the tools, found when *FileTexts* refuses a write because the file changed since its text was kept: the file, its format, and the difference between the kept text and what the file now holds. In the file the edited node is written in, the edit is put on top of it when both can stand (*FileInConflict*). In another format, such as a scenario the person renamed in a story test, it is told to the chat, which reads it and applies it through the node tools; the person's words stay in that file meanwhile.

+ HandEdit(file: Path, format: str, difference: str)
------
+ file: Path
+ format: str
+ difference: str
----
+ of(refused: FileChangedOutside, format: str): HandEdit
	// the difference is between the text FileTexts kept and what the file now holds

## WriteFailuresTold <<Interface>>

*WriteFailuresTold* is how a node reaches the chat without the graph importing the chat. The session gives the graph its own, which sends each message to the chat that opened the session. A graph no session holds is given one that writes to the log alone.

------
----
+ failed(write: FailedWrite): None
+ hand_edit(edit: HandEdit): None

## DrawnElements

*DrawnElements* is what the last render drew of each element of a drawing, by the element's id: a hash of its words, its style and the two ends of an arrow, never its place, since a place is always the person's. It is kept with the drawing's *RenderStamp*, so a draw can tell what the person changed from what the model changed. An id is the path of a node in draw.io and a hash of path names on a whiteboard, so when a node is renamed or moved the record takes the new ids with the drawing (*DrawnKeys*).

In `render-stamps.jsonl` a stamp's line keeps only the elements that differ from the drawing's line before, and the file is written again whole once it grows past its limit, as today. This repository's 208 drawings hold 15,362 elements: 0.95 MB of records in all, the largest 211 KB for the 1,690 elements of `story-map.drawio`, which every edit of the map would otherwise write again.

------
----
+ from_drawing(drawing: str, format: Format): DrawnElements
+ changed_since(before: DrawnElements): DrawnElements
+ renamed(ids: dict[str, str]): DrawnElements

## DrawingMerge

A *DrawingMerge* joins a drawing a person changed with a render of the model, element by element, by comparing three things: what the last render drew (*DrawnElements*), the file as it is now, and the new render. Today only moved and added elements are kept: words, a colour or a box the person changed or took off in a draw.io or whiteboard file are drawn over at the next draw, and `graph.synch` says so in its answer.

- The file shows what the last render drew: the new render is taken.
- The person changed the element and the model did not: the person's stays.
- The person took the element off and the model did not change it: it stays off.
- Both changed it: the person's stays, and it is told, naming the element, the model's words and the person's.
- Where an element stands is always the person's, and an element only the file holds stays.

Every other element is drawn and the edit passes, so one box in conflict never holds the drawing back. The record kept afterwards is what this render drew, except that an element in conflict keeps its old record: each `graph.synch` then tells it again, and it clears when the model says what the person wrote, the person puts it back, or the person renders the drawing again.

A drawing with no record, as each one is until it is next rendered, works as today: drawn over while it is as the graph wrote it, refused and told when changed by hand. Only a drawing the person changed takes this way; one that is as the graph wrote it is still drawn by its changed part alone. Markdown and code need no such record, since their own lines are merged (*FileInConflict*).

+ DrawingMerge(last_drawn: DrawnElements, on_disk: str, rendered: str)
------
+ text: str
+ in_conflict: list[str]
+ drawn_now: DrawnElements
	// what this render drew, but an element in conflict keeps its old record, so the next synch tells it again
	-> [DrawnElements](change-log-persistence-model.md#drawnelements).from_drawing(rendered, format)

## SavedGraph

What changes: the saved graph records the log position it holds.

+ SavedGraph(overlays: list[str], practices: dict[str, SavedPractice], held_beside: list[str] | None = None, log_position: int = 0)
------
+ log_position: int
	// a saved graph never holds a change past its log position, and never misses one before it

---

# space/session

## SessionGraph

What changes: the *SessionGraph* gives its graph a *WriteFailuresTold* that sends each failed write and hand edit to the session's chat with `chat.send('failure', …)`, which the chat bar and the Story UI's *StoryMapFailures* already show. It no longer saves files, takes outside changes, or falls back to reading files again.

+ SessionGraph(session: Session)
------
----
+ failed(write: FailedWrite): None
	// the message names the change, the format, the file and the error, and asks the chat to fix them and call graph.synch
	-> chat.send(kind, text)
+ hand_edit(edit: HandEdit): None
	// the message holds the difference and asks the chat to apply it through the node tools, such as story.rename
	-> chat.send(kind, text)
