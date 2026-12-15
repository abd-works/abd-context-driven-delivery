# harness/graph

This is the proposed object model for [plan-change-log-persistence.md](../../../.sessions/main/plan-change-log-persistence.md), which also lists the code it removes. It names only the classes the plan adds or changes. Every other class stays as `harness/graph/.context/graph-populate-model.md` writes it, and that document stays canonical. Once the code is written, these classes move into it.

It follows the shape the code already has (`patterns/cdd_architecture`, `edits-live-on-the-base-node`): the knowledge graph's *Node* and *ModelNode* stay the base, and a practice's node classes, such as *StoryNode*, keep their type-safe edits, each built on a base edit. What changes is the base node a practice's node class extends: a *PersistentNode*, a subtype of *ModelNode*, whose base edits persist themselves. A PersistentNode is persisted as a node is today, in the graph's JSON (*SavedNode*), and on top of that it appends each edit to the graph's *ChangeLog* and writes its own lines (*NodeLines*) in every format the graph has active. No class beside the nodes decides how an edit is saved.

- **Purpose:** Keep every edit the moment it is made, and bring each format the person uses up to it.
- **Seam (terms):** Graph, PersistentNode, NodeChange, ChangeLog, FailedWrite, HandEditConflict, HandEdit, WriteFailuresTold; the MCP operation `graph.synch`
- **Dependencies (one-way):** harness/guidance (*PracticeFormats*, *FidelityGuidance*), harness/annotations, harness/agent_tools

## Constraint

Change a model only through its node operations. Each base edit on a *PersistentNode* records its *NodeChange* in the log first and only then changes the node and writes it, so an edit the log does not hold was never answered. Write a format's file only through the node's own lines (*NodeLines*, kept once by *FileTexts*): a file changed by hand since its text was kept is refused (*FileChangedOutside*) and sent to the chat as a *HandEdit*. Which formats are active stays where the session already keeps it, in each fidelity's `formats` in `session.json`; the graph reads it as its `active_formats` and keeps no second list.

## Graph

What changes: the *Graph* holds its *ChangeLog* as a part it makes once, and answers its active formats. It loads from its saved graph and the files changed since, then writes in each active format the changes its log holds after that format's position, so a change no format wrote, such as one kept before a stopped server wrote it, is written once and a change a format holds is never written twice. A format is switched on by setting the graph's active formats, and every format added is synched with the log at once, by replaying the changes it missed on the nodes they name.

- **Keeping Changes.** Every base edit of a *PersistentNode* appends to the Graph's *ChangeLog*. On loading, the Graph reads the files changed since its save, then synchs every active format from its own position in the log.
- **Writing Formats.** The Graph answers which formats are active, read from each fidelity's formats in the session, and setting them saves them there and synchs each format added. Synching asks each change an active format missed, such as after a failed write, to write itself again in that format. Once the saved graph and every active format hold a change, the Graph asks the log to trim up to it.

+ Graph(practices: Iterable[PracticeGuidance] | None = None)
------
+ synch_turn(): Iterator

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
- **Telling the Chat.** A write *FileTexts* refuses because the file changed by hand (*FileChangedOutside*) becomes a *HandEdit*; any other failed write becomes a *FailedWrite*. Either is told to the chat through the graph's *WriteFailuresTold*, and the format's place in the log stays before the change, so nothing is lost. The chat closes the loop: it applies a hand edit through the node tools, which persist it like any edit, and after a failed write it fixes the file or the code and calls `graph.synch`, which writes every change the format missed.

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

The *ChangeLog* is the session's record of every edit not yet folded into the saved graph and every active format. It is a JSONL file in the session's folder and is never committed. The ChangeLog appends each *NodeChange* as one line and flushes it to disk before it answers, so a change it has answered survives a crash. It keeps how far each format has written, answers the changes after a position, and drops the changes up to a position once the saved graph and every active format hold them.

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

## FailedWrite

A *FailedWrite* is a change a node could not write in one format: the change, the format, the file and the error. The file is the one that format writes for the node (`PersistentNode.file_in`): where the graph places the node in that format, a drawing beside a file it is written in, and only else the file its tools named it by, since a failure naming a file the format never writes sends the chat to fix the wrong file (card 65dea786592b). It is what the chat is told, and what the chat synchs once it has fixed the file or the code.

+ FailedWrite(change: NodeChange, format: str, file: Path, error: str)
------
+ << association >> change: NodeChange
+ format: str
+ file: Path
+ error: str

## HandEditConflict

A *HandEditConflict* is a *FailedWrite* of a change whose node its file, changed by hand, no longer holds, as when the person renamed the node there while the change waited behind the *HandEdit*: `graph.synch` reads the file again and finds no node where the change and the changes after it put it. It says the file was changed by hand, which node it no longer holds, and that putting the node back as the change found it lets the next synch write the change, so the badge and the chat keep saying what the person did and how to clear it rather than only that no node was found. The format keeps the file on disk as its failed file, so the synch after the person puts the node back reads the file again. Only a synch that may read the file again tells one: the replay of the Change Log as the graph loads reads no file again, so it cannot know the file was changed by hand, and a node it does not find is told as a plain *FailedWrite* whose change waits for `graph.synch`, which reads the file again (issue #218).

+ HandEditConflict(change: NodeChange, format: str, file: Path, error: str)
------
+ << extends >> FailedWrite

## HandEdit

A *HandEdit* is a change someone made to a format's file outside the tools, found when *FileTexts* refuses a write because the file changed since its text was kept: the file, its format, and the difference between the kept text and what the file now holds. The chat reads it and applies it through the node tools. Those changes come back through the log, and the node then writes the file again.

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
