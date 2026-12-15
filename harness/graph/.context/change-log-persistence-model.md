# harness/graph

This is the proposed object model for [plan-change-log-persistence.md](../../../.sessions/main/plan-change-log-persistence.md), which also lists the code it removes. It names only the classes the plan adds or changes. Every other class stays as `harness/graph/.context/graph-populate-model.md` writes it, and that document stays canonical. Once the code is written, these classes move into it.

It follows the shape the code already has (`patterns/cdd_architecture`, `edits-live-on-the-base-node`): the knowledge graph's *Node* and *ModelNode* stay the base, and a practice's node classes, such as *StoryNode*, keep their type-safe edits, each built on a base edit. What changes is the base node a practice's node class extends: a *PersistentNode*, a subtype of *ModelNode*, whose base edits persist themselves. A PersistentNode is persisted as a node is today, in the graph's JSON (*SavedNode*), and on top of that it appends each edit to the graph's *ChangeLog* and writes its own lines (*NodeLines*) in every format the graph has active. No class beside the nodes decides how an edit is saved.

- **Purpose:** Keep every edit the moment it is made, and bring each format the person uses up to it.
- **Seam (terms):** Graph, PersistentNode, NodeChange, ChangeLog, FilesOfChange, FailedWrite, HandEditConflict, FilesInConflict, HandEdit, WriteFailuresTold, DrawingMerge; the MCP operations `graph.synch` and `graph.discard`
- **Dependencies (one-way):** harness/guidance (*PracticeFormats*, *FidelityGuidance*), harness/annotations, harness/agent_tools

## Constraint

Change a model only through its node operations. Each base edit on a *PersistentNode* records its *NodeChange* in the log first and only then changes the node and writes it, so an edit the log does not hold was never answered. The log is the only record of what is not yet in the files: no second file says what waits, what is in conflict or what was written, so nothing can be lost apart from it. Write a format's file only through the node's own lines (*NodeLines*, kept once by *FileTexts*), and only as a whole file swapped in. A file changed by hand is never written over: the edit is made on the file as the person left it when all their words stay, and else every screen shows the tool's edit and the file keeps the person's until the person chooses (*FilesInConflict*; for a drawing, element by element, *DrawingMerge*). Read a file's text only through the one function that knows the files in conflict, or one screen shows the person's words while another shows the tool's. Which formats are active stays where the session already keeps it, in each fidelity's `formats` in `session.json`; the graph reads it as its `active_formats` and keeps no second list.

What the design holds, case by case:

1. **A person and a tool change the same words.** Ann renames the story Browse Books to Find Books in `story-map.md`; a tool then renames it to Search Books. The change is logged and waits for the file, the log keeps the text the graph had read, every screen shows Search Books, and the file keeps Find Books. The change stays in the log until the conflict ends, so it is written then or discarded by name, and a restart shows the same (*FilesInConflict*).
2. **The waiting change's node is gone from the file.** Ann takes the story out of the file; the tool's rename of it can never be written. It holds back only the later changes that meet its files (*FilesOfChange*), and the log trims every other change past it (*ChangeLog*, Trimming). The failure names the change by its position, its operation and its node, and `graph.discard` takes it out, for the person or the chat.
3. **Killed after the file was written, before the log said so.** A story was added and its file swapped in, and the server was killed. The log's last line says which text it was about to write. The file holds exactly that text, so the change is marked written and not made again (*ChangeLog*, Writing a File).
4. **Killed while a file is being written.** The new text is written beside the file and swapped in (*FileSwap*), so the file is the old one or the new one, never half of one. The log's line then says which of the two it is.
5. **A refresh beside an edit.** A refresh reads a file's text and puts its nodes on the graph without letting the graph go in between, and an edit needs the graph, so no edit falls between the two. Before it reads a file it makes the writes still waiting for that file after an answered edit, so it never reads a file older than the graph (*Graph*, Refreshing Beside Edits).
6. **Another branch is checked out under the running server.** Each branch has a log of its own. The edits waiting on `main` stay in the log of `main`, none is written into the files of `fix-cart`, the person is told how many wait on which branch, and they go on when `main` is back (*ChangeLog*, A Log for Each Branch). A commit or a pull on the same branch changes no log: the files it changed are read as any file changed outside the tools.
7. **The order at a restart.** The log is read first. Each file is then read as it is on disk, a file in conflict as the text the log keeps. A change waiting for a file is made on it at once when the file's text is the one the log knows; a file changed by hand while no server ran is treated with care, since nobody knows which words are the person's (*ChangeLog*, Starting Again).

## Graph

What changes: the *Graph* holds its *ChangeLog* as a part it makes once, and answers its active formats. It loads from its saved graph and the files changed since, then writes in each active format the changes its log holds after that format's position, so a change no format wrote, such as one kept before a stopped server wrote it, is written once and a change a format holds is never written twice. A format is switched on by setting the graph's active formats, and every format added is synched with the log at once, by replaying the changes it missed on the nodes they name.

- **Keeping Changes.** Every base edit of a *PersistentNode* appends to the Graph's *ChangeLog*. On loading, the Graph reads its log first, then the files, then synchs every active format from its own position in the log.
- **Writing Formats.** The Graph answers which formats are active, read from each fidelity's formats in the session, and setting them saves them there and synchs each format added. Synching asks each change an active format missed, such as after a failed write, to write itself again in that format. Once every format holds a change, and the saved graph where the graph keeps one, the Graph asks the log to drop it. A graph opened by names keeps no saved graph, since it reads every file as it opens: its log is trimmed after each synch and as the graph is let go of, where today nothing trims it.
- **Keeping Hand Edits.** The Graph holds its *FilesInConflict* as a part it makes once, so every read of a file a person and a tool changed at the same place takes the text the graph goes by. It keeps the text of each file it reads, packed, as it hashes the file: 792 files, 9.1 MB, 2.7 MB packed. Without that text nobody can tell the words a person just wrote from those the file always held, and a tool that describes a story writes over the description the person wrote a minute before. That happens today.
- **Refreshing Beside Edits.** A refresh never holds an edit back for longer than it takes to read one file. It reads each named file in a build of its own, as an edit's own read of a file does, which takes the file's text and replaces its nodes while it holds the graph, after making the writes still waiting for that file (*WritesAfterAnswer*); no text read is carried over a moment the graph was let go: only the practices that read that file, with no rule run and the links of the practices that read after them owed (*LinksOwed*). Between two files, then before the owed links and before each step of the rules, it lets the graph go while a call waits for it. The graph is whole after each build, so an edit made in between finds every node, and the next step works on the graph as that edit left it. A file in conflict is not read: its nodes stay as the tool's edits left them. The refresh answers once all its steps are done. When a tool names a node the Graph does not hold, the file it names is read again first if it changed by hand since the Graph read it, and only then is the node answered as missing.

+ Graph(practices: Iterable[PracticeGuidance] | None = None)
------
+ in_conflict: FilesInConflict
+ synch_turn(): Iterator
+ text_read(path: Path): str | None
+ refresh(paths: list[str], call: ToolCall | None = None): GraphLoaded
	// one build for each file, its text read and its nodes replaced in one hold of the graph, let go between files while a call waits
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
	// a format writes a change only after every earlier change that meets its files; the changes of other files go on
	// each file in conflict is tried again first
	-> [FilesInConflict](change-log-persistence-model.md#filesinconflict).settle(path)
	-> [ChangeLog](change-log-persistence-model.md#changelog).position_of(fidelity, format)
	-> [ChangeLog](change-log-persistence-model.md#changelog).after(position)
	-> [NodeChange](change-log-persistence-model.md#nodechange-value-object).write_on(graph, format)
+ discard(position: int, format: str = ""): FormatsSynched
	// with no format the edit is undone: it leaves the log, its file is read again and the changes still waiting for that file are tried again; with a format, only that format stops waiting for it
	// a later change that stood on it, such as an edit under the name a discarded rename gave, finds no node and is told by name in its turn
	// refused for a change that waits nowhere, naming those that do
	-> [ChangeLog](change-log-persistence-model.md#changelog).withdraw(change)
	-> [ChangeLog](change-log-persistence-model.md#changelog).took(written, position)
	-> synch()
+ save_json(): GraphSaved
	-> [ChangeLog](change-log-persistence-model.md#changelog).trim(saved_at)

## PersistentNode : ModelNode

The *PersistentNode* is the base node every practice's node class extends, as *StoryNode* extends *ModelNode* today. Its base edits (rename, change a field, remove, move before a sibling, add under a parent) each persist themselves in three ways, in this order: it appends the edit as a *NodeChange* to the graph's log, it changes itself and its tree in the graph, which the graph's JSON saves as it saves any node (*SavedNode*), and it writes its own lines in every active format.

- **Keeping the Change.** The edit is a *NodeChange* in the log before the node changes, so a crash never loses an answered edit and a replay makes the same edit again. The node is then saved in the graph's JSON as a *SavedNode*, as every node is today.
- **Writing Its Formats.** For each of the graph's active formats, the node writes its own lines where that format places it (`places`), through the practice's formats, and records in the log that the format has written the change. Its own file is written before the edit is answered; the code files and the drawings after it, and only once the call is answered (*WritesAfterAnswer*, `CALLS_BEING_ANSWERED`), so a restart finds a write that never began as a change still waiting. A format that is behind looks for the node under its path now and under every path it has held since (`ChangeLog.former_paths`), since a file keeps the old name until the rename is written there.
- **Keeping a Hand Edit.** When a person changed the file since the graph read it, the node is found in the file as the person left it and the edit is made there. It is written when the person's words all stay (*HandEdit* `stays_in`), and the graph reads the file again with both. Else, or when the node is not there, the file is left as it is and is in conflict (*FilesInConflict*), the graph takes the edit, and the chat is told once. In each case every screen shows the tool's edit.
- **Telling the Chat.** A hand edit in another format than the one the node is written in becomes a *HandEdit*, a file in conflict a *HandEditConflict*, and any other failed write a *FailedWrite*. Each is told to the chat through the graph's *WriteFailuresTold*. After a *HandEdit* or a *FailedWrite* the format's place in the log stays before the change, so nothing is lost: the chat applies the hand edit through the node tools, or fixes the file or the code and calls `graph.synch`, which writes every change the format missed.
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
	// in the file the node is written in, the edit is made on the person's file when their words stay, else the file is in conflict
	-> [HandEdit](change-log-persistence-model.md#handedit).stays_in(written, change)
	-> [FilesInConflict](change-log-persistence-model.md#filesinconflict).keep(path, read)
	// the log says which text each file will hold before any is swapped in
	-> [ChangeLog](change-log-persistence-model.md#changelog).writing(changes, texts)
	// a drawing changed by hand is joined with its render element by element
	-> [DrawingMerge](change-log-persistence-model.md#drawingmerge).DrawingMerge(last_drawn, on_disk, rendered)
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

It also keeps what a format written later cannot find out any more. `held_in` is the file that wrote the node's own lines in each other format, code among them, when the change was made, so a format that now finds the node in no file of its own can tell a node lost by a hand edit, which waits and is told, from one the format never held, which passes. `written_at` is what a removed node had in each other format, read while the graph still held it. `new_path` is the path a rename gave the node, which every later path follows, so the log and the graph join a node by its path and never by its name. `read_as` is new: the hash of each of these files as the graph had read it, so a change written only after a restart knows whether a person changed the file meanwhile.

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
+ read_as: dict[str, str]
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

The *ChangeLog* is the session's record of every edit not yet in every file. It is a JSONL file in the session's folder and is never committed. Most of it stands today and stays: it appends each *NodeChange* as one line and flushes it to disk before it answers; it keeps how far each fidelity's format has written (`passed`), and each later change that format wrote while an earlier one waits for another file (`took`); it follows a path through the renames and moves made since (`path_since`), and back to every path the node held before (`former_paths`); and it takes a change out by a line of its own (`withdraw`). New are four things, each a line of the same file or a rule for it.

- **Writing a File.** Before a change's files are swapped in, one line says which change, or which changes of a batch, are being written and the hash of the text each file will hold; the line that says it is written follows, as today. A replay looks at the first line. A file that holds that text already shows the change and is passed over; a file that does not is written. So a change killed between two of its files is finished in the second and never made twice in the first.
- **Files in Conflict.** A line keeps the text the graph had read of a file when a conflict began, and another says the conflict ended. The changes themselves stay in the log as waiting for that file. There is no file of conflicts beside the log, whose loss would lose an edit.
- **Trimming.** A trim drops each change every format holds, whatever waits before it, where today it drops only the changes before the first that waits, so one stuck change kept all that came after. It keeps the renames, moves and removals made after a change that still waits, since they say where its node is now, and the last known hash and the conflict text of each file something waits for. A format switched off waits as an active one does, so it catches up once it is switched on.
- **A Log for Each Branch.** The file is named for the branch checked out, such as `change-logs/main.jsonl`, or for the commit when no branch is; its first line says the branch and the commit it was begun on, and today's one log is taken as the log of the branch then checked out. Before each edit, each write after an answer, each refresh and each synch, the branch is read from git's HEAD, a file of a few bytes. When it is another one, what still waited in memory is left to the old branch's log, the files whose content changed are read again, the new branch's log is opened and its own waiting changes are written, and the chat is told once how many edits wait on the branch that was left. Git puts the files in place a moment before HEAD names the new branch, so an edit that finds its file changed while git's index was written within the last two seconds, or is locked, waits that moment out and reads HEAD again before it takes the change for a hand edit. No commit is compared after that: a commit or a pull on the same branch changes files, and files are compared by their content.

**Starting Again.** The log is read before any file. For each change still waiting for a file, the last hash the log knows of that file, from a write it made or from the change's `read_as`, is compared with the file. The same: nobody touched it, and the change is written. Another: a person changed it while no server ran, and which words are theirs cannot be known. The change is then written only when it takes nothing out of the file but the old name its path found, as an addition or a rename does. Else it waits and is told with the words it would take out, and the person has it made again or discarded. Today it is written over them.

**Stopping at any moment** loses no answered edit and leaves a log the next server reads. A line the server was stopped in the middle of has no end, and its edit was never answered: the next append first cuts the file back to its last whole line, as `RenderStampsFile` does, and a read leaves that part out. Today the next line joins it, and every read of the log then fails (*ChangeLogUnreadable*). A trim writes the lines it keeps in a file beside the log and swaps it in (*FileSwap*): today it empties the log before it writes it again, so a server stopped in between loses every change not yet written. An append and a trim each hold the log's lock file (*LockFile*) while they write, since the server that ends and the one started in its place both have the log open for a moment. A line with an end that does not read is still refused with the file and its position, never skipped.

**Why a position for each fidelity's format stays.** Draw.io is switched off for the story map while forty edits are made, then on again. Only a position of its own says which forty changes it missed; the other formats wrote them all. It is in the code today and the design adds nothing to it.

+ ChangeLog(folder: Path, branch: str)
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
+ trim(saved_at: int | None = None): None
	// drops each change every format holds, and the saved graph where there is one (saved_at), whatever waits before it
+ writing(changes: list[NodeChange], texts: dict[str, str]): None
	// the changes of a batch together, since it writes each file once
	// on disk before any of the files is swapped in
+ shows(change: NodeChange, file: str): bool
	// whether file holds the text the log said change would leave in it
+ known_hash(file: str, change: NodeChange): str
+ took(written: FidelityFormat, position: int): None
+ withdraw(change: NodeChange): None
+ conflict_begun(file: str, read: str): None
+ conflict_ended(file: str): None
+ conflicts: dict[str, str]
	// the text the graph goes by of each file in conflict
+ former_paths(practice: str, path: str): list[str]
+ wrote(written: FidelityFormat, position: int): None
+ holds(written: FidelityFormat, position: int): bool
+ waiting_for(written: FidelityFormat): list[NodeChange]
+ left_waiting(written: FidelityFormat, missed: list[int]): None
+ passed_over(written: FidelityFormat, position: int): None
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

A *HandEditConflict* is the *FailedWrite* told when a file comes into conflict (*FilesInConflict*): the person and a tool changed the same words in it, or the person took the tool's node out. It names the change by its position, its operation and its node, says what the person changed and what the tool changed, that every screen shows the tool's version and that the file still holds the person's. Fix sends that to the chat with the two ways out: the chat puts the tool's version in the file, or discards the change (`graph.discard`).

It is told once, when the conflict begins. The badge goes on showing it from the log's line, before and after a restart, until the conflict ends.

+ HandEditConflict(change: NodeChange, format: str, file: Path, error: str)
------
+ << extends >> FailedWrite

## FilesInConflict

*FilesInConflict* are the files of one graph that a person and a tool changed at the same place, so the two changes cannot both be written. The person decided on 2026-12-14 that every screen then shows the tool's edit until Fix is pressed, and the hand edit stays in the file untouched. What the screens show of such a file is one thing: the text the graph had read before the person changed it, with the changes that wait for the file made on it. The log holds both, so after a restart the graph reads that text in place of the file and the replay makes the waiting changes on it, as it does for any file.

The conflict ends when every change waiting for the file can be made, in order, on the file as it is now, with the person's words kept: when the person puts the words back or writes the tool's version there, or once the change is discarded. The file is then written and read again. That is tried each time the file changes and at `graph.synch`.

There is no merge of three texts. The edit made on the person's file keeps both already when they touched different words, on one line too. One case is told as a conflict that a merge would have settled: the person renames a sub-epic and a tool then renames a story under it, so the story is not at its path in the person's file. Nothing is lost, and it ends once the sub-epic is renamed through its tool.

While a file is in conflict its whole text is the one the graph goes by, so what the person changes elsewhere in it shows once the conflict ends. A validate that checks such a file says so in its answer: the line numbers are those of the text with the tool's edits, not of the file on disk. The graph of the whole checks (*WholeCheck*) goes by the same texts, so a validate judges what the screens show.

A practice's reader, *FileLines* and `Source.whole_file` each read a file's text through one function beside `long_path` in `file_lines.py`, which asks the files in conflict of the graph that is reading on this thread (*BuildReads*) and else reads the disk. One map for the whole process would be wrong, since two sessions working in one checkout can each keep a text of their own for the same file. 21 places in the practices open a file themselves today, and about 9 more on the same paths: each calls that function. A spec opens, refreshes, views and edits a small shop with one file kept apart, and fails when that file is read from disk.

------
+ paths: list[Path]
----
+ text_of(path: Path): str | None
	// the text the graph goes by; none for a file not in conflict, which is read from disk
+ keep(path: Path, read: str): None
	-> [ChangeLog](change-log-persistence-model.md#changelog).conflict_begun(file, read)
+ settle(path: Path): bool
	// whether every change waiting for the file was made on it as it is now
	-> [HandEdit](change-log-persistence-model.md#handedit).stays_in(written, change)
	-> [ChangeLog](change-log-persistence-model.md#changelog).conflict_ended(file)

## HandEdit

A *HandEdit* is a change someone made to a format's file outside the tools, found when *FileTexts* refuses a write because the file changed since its text was kept: the file, its format, and the difference between the kept text and what the file now holds. In the file the edited node is written in, the tool's edit is made on top of it when the person's words all stay, and else the file is in conflict (*FilesInConflict*). In another format, such as a scenario the person renamed in a story test, it is told to the chat, which reads it and applies it through the node tools; the person's words stay in that file meanwhile.

+ HandEdit(file: Path, format: str, difference: str)
------
+ file: Path
+ format: str
+ difference: str
----
+ of(refused: FileChangedOutside, format: str): HandEdit
	// the difference is between the text the graph read and what the file now holds
+ stays_in(written: str, change: NodeChange): bool
	// written is the person's file with the tool's edit made on it: no word the person put in is gone, and no word they took out is back
	// a rename is read with the new name in place of the old; a move also asks that the node still stands among its siblings where the graph held it

## WriteFailuresTold <<Interface>>

*WriteFailuresTold* is how a node reaches the chat without the graph importing the chat. The session gives the graph its own, which sends each message to the chat that opened the session. A graph no session holds is given one that writes to the log alone.

------
----
+ failed(write: FailedWrite): None
+ hand_edit(edit: HandEdit): None

## DrawingMerge

A *DrawingMerge* joins a drawing a person changed with a render of the model, element by element, by comparing three things: the drawing as a tool last wrote it, the file as it is now, and the new render. Today only moved and added elements are kept: words, a colour or a box the person changed or took off in a draw.io or whiteboard file are drawn over at the next draw, and `graph.synch` says so in its answer.

The drawing as last written is one packed copy for each drawing a tool writes, in the session's folder, replaced at each write and never committed. It is read only when the drawing was changed by hand, and only when its hash is the one the drawing's *RenderStamp* keeps; nothing is kept for each element, and a drawing the graph wrote is still drawn by its changed part alone. Without the copy one ordinary case fails: the person colours the box of Browse Books, and a tool renames the story. The box then shows a colour and a name the new render does not, and nothing says that the name is merely old while the colour is the person's, so either the colour is drawn over or a conflict is told that is none.

- The file shows what the last render drew: the new render is taken.
- The person changed the element and the model did not: the person's stays.
- The person took the element off and the model did not change it: it stays off.
- Both changed it: the person's stays, and it is told, naming the element, the model's words and the person's.
- Where an element stands is always the person's, and an element only the file holds stays.

Every other element is drawn and the edit passes, so one box in conflict never holds the drawing back. The copy kept afterwards is this render, except that an element in conflict stays in it as it was: each `graph.synch` then tells it again, and it clears when the model says what the person wrote, the person puts it back, or the person renders the drawing again.

A drawing with no copy, as each one is until a tool next writes it and after another branch is checked out, works as today: drawn over while it is as the graph wrote it or as git holds it, refused and told when changed by hand. Markdown and code need no copy, since the graph keeps the text of each file it reads.

+ DrawingMerge(last_drawn: str, on_disk: str, rendered: str)
------
+ text: str
+ in_conflict: list[str]
+ drawn_now: str
	// this render, but with each element in conflict as it was last drawn, so the next synch tells it again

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
