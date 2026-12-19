# harness/graph

This is the proposed object model for [plan-change-log-persistence.md](../../../.sessions/main/plan-change-log-persistence.md), which also lists the code it removes. It names only the classes the plan adds or changes. Every other class stays as `harness/graph/.context/graph-populate-model.md` writes it, and that document stays canonical. Once the code is written, these classes move into it.

It follows the shape the code already has (`patterns/cdd_architecture`, `edits-live-on-the-base-node`): the knowledge graph's *Node* and *ModelNode* stay the base, and a practice's node classes, such as *StoryNode*, keep their type-safe edits, each built on a base edit. What changes is the base node a practice's node class extends: a *PersistentNode*, a subtype of *ModelNode*, whose base edits persist themselves. A PersistentNode is persisted as a node is today, in the graph's JSON (*SavedNode*), and on top of that it appends each edit to the graph's *ChangeLog* and writes its own lines (*NodeLines*) in every format the graph has active. No class beside the nodes decides how an edit is saved.

- **Purpose:** Keep every edit the moment it is made, and bring each format the person uses up to it.
- **Seam (terms):** Graph, PersistentNode, NodeChange, ChangeLog, FilesOfChange, FailedWrite, HandEditConflict, FilesWaiting, HandEdit, WriteFailuresTold, DrawingMerge, ChangeDiscarded; the MCP operations `graph.synch` and `graph.discard`
- **Dependencies (one-way):** harness/guidance (*PracticeFormats*, *FidelityGuidance*), harness/annotations, harness/agent_tools

## Constraint

Change a model only through its node operations. Each base edit on a *PersistentNode* records its *NodeChange* in the log first and only then changes the node and writes it, so an edit the log does not hold was never answered. The log is the only record of what is not yet in the files: no second file says what waits or what was written, so nothing can be lost apart from it.

A change writes several files, so the log says for each file apart what it is to hold. Just before each file is written, the text it holds and the text it is to hold go in the log, on disk; the edit ends with one line that says it was answered, once every markdown and code file holds it. An edit with no such line was told to nobody as made, so it is taken back whole, when it fails (*FilesOfEdit*) and when its server was killed (*EditsLeftHalfway*). During the edit some of its files hold it and others not yet. A file the system will not write, as one another program holds open, does not fail the edit: it waits with its text in the log, needs nothing more from the knowledge graph, and is written from the log at the next edit, after a restart, or when a person unlocks it. Everything that reads a file which still waits reads the text it waits for, so the next edit is made on that text, and a file that waits never stands in the way of a later edit. A drawing has no such text: it is drawn from the graph as it is now, so it needs no change made again.

A file changed outside this session is told from one its tools changed by its text alone: it holds no text the log keeps for it. A person changed it, another session, or git; the log cannot say which, so no message says it was a person. It is never written over. The two texts are joined, and when both changed the same words every screen shows the tool's edit and the file keeps the other text until someone chooses (*FilesWaiting*; for a drawing, element by element, *DrawingMerge*). Texts are compared and joined without their line endings and their byte-order mark, and a file is written back with those it has: git here writes Windows line endings at a checkout, and 322 files have them while 122 do not. Write a file only as a whole file swapped in, and read a file's text only through the one function that knows the files waiting, or one screen shows one text while another shows the other. Which formats are active stays where the session already keeps it, in each fidelity's `formats` in `session.json`; the graph reads it as its `active_formats` and keeps no second list.

What the design holds, case by case:

1. **A person and a tool change the same words.** Ann renames the story Browse Books to Find Books in `story-map.md`; a tool then renames it to Search Books. The log keeps the text the graph had read and the text with Search Books. They do not join with Ann's, so every screen shows Search Books and the file keeps Find Books, until Ann writes either name there or the change is discarded. A restart shows the same.
2. **The waiting change's node is gone from the file.** Ann takes the story out of the file while the tool renames it, or deletes the file. That is the same conflict, told the same way; `graph.discard` takes the change out by its position. It holds back no other change of any other file.
3. **Killed after some of the change's files were written.** A class's operation is renamed: `ledger.py` holds the new name, and the server is killed before `desk.py`, which calls it, is written. The log holds the text before and after of both, and no line that says the edit was answered. The next server finishes the edit and never puts back what is on disk: `ledger.py`, which holds the edit, is left untouched and counted as written in its formats, the edit is marked answered with its changes kept, and the replay at start writes the change in `desk.py` and every format that does not hold it yet, once each. The chat whose call was cut off is told in one line that the edit was finished from the change log (*EditsLeftHalfway*). When a file of the edit holds neither what the edit wrote nor what it held before, another hand changed it, so the finish is refused: every file stays as it is, the changes leave the log, and the chat is told one line per file. A discard left halfway, and an edit that kept no change, are still taken back.
4. **Killed while a file is being written.** The new text is written beside the file and swapped in (*FileSwap*), so the file is the old one or the new one, never half of one. Which of the two it is, its text says.
5. **A file that cannot be written, and edits go on.** `desk.py` is locked while Ledger is renamed Journal, and then Book. `desk.py` waits with the text that says Journal; the second edit is made on that text, so it then waits with the one that says Book. Once it is unlocked that text is written, and it is the same when the card is the file that is locked, or a module is renamed in between. Nobody is told a person changed a file, since each file holds a text the log knows.
6. **Another server still makes the edit.** The server a restart replaces, a worker or a chat's own process can have the same log open in the middle of an edit. Each line of an unanswered edit names the process that makes it, by its id and when it started, and only an edit whose process is gone is taken back, so a server that opens the log leaves the other's edit alone. The process id alone would not do: the system gives it to a later process.
7. **A refresh beside an edit.** A refresh reads a file's text and puts its nodes on the graph without letting the graph go in between, and an edit needs the graph, so no edit falls between the two. A file that waits is read as the text it waits for, so a refresh never reads a file older than the graph (*Graph*, Refreshing Beside Edits).
8. **Another branch is checked out under the running server.** There is one log, and each line of texts names the branch it was worked out on. Ledger is renamed Journal on `fix-cart`, `ledger.py` is written and `desk.py` is locked. When `main` is checked out with `git checkout -m`, as a session's branch is, the changed `ledger.py` comes along, so `desk.py` is written there too, and the two still agree. When it does not come along, `desk.py` is left alone and the chat is told once that it waits for `fix-cart`; a tool's text written there alone would import a class `main` does not have (*FilesWaiting*, Another Branch).
9. **The order at a restart.** The log is read first, and each edit its server was killed in the middle of is settled: finished, refused and kept as it is, or, for a discard, taken back (case 3). The files that wait are tried, each is then read as it is on disk, and one that still waits as the text it waits for. Then the changes a format has not written are made, in order (*ChangeLog*, Starting Again).
10. **The person already wrote what the tool was to write.** A card waits for the name Journal, and the person writes Journal there by hand. The two texts join with nothing left to write, and the change is done.
11. **A folder moves, or a file is made or taken away.** An aggregate is renamed and the folder of its code with it, with every file in it, those nobody read too. Each file is written at its new place and then taken from the old, so its words are in one of the two at every moment, and the log keeps both. A server killed in between is followed by one that puts each file back where it was, takes away the files the edit made and the folders made for them, and writes those it took away again (*FileTexts* `move`, `take_away`, `put_back`). Any cut edit that takes a file away, a folder move or a removed file, is taken back this way rather than finished as in case 3 (*EditsLeftHalfway*): its replay moves or removes the whole of what it names and refuses a folder it began to move, which is there already, so finishing it would leave the module split between its two folders while its chat was told it was finished. Finishing a move forward needs each operation that moves a folder to accept the part it moved already (card 0addf4996dae).
12. **A pull while a file waits.** It is the same as a person's change: the text that came is joined with the text that waits, and a file that came with the tool's text is done. That git wrote other line endings is no change.
13. **A join that reads well and no longer works.** The tool renames `record` to `keep` while a person writes a new call of `record`. The lines join, so the new call is kept and named to the chat as a line that still says `record`. A joined file the practice cannot read, or that holds one name twice, such as two methods `audit`, is not written: it is a conflict (*FilesWaiting*, Checking a Join).
14. **An old copy saved from an open editor.** A person opened two files in the morning; tools edited them five times; the person saves both. The five edits are gone from the files, though neither waited for anything. The saves are kept, and the chat is told once, in one message, which edits they took out, so each can be made again (*FilesWaiting*, A Written Edit Taken Out).
15. **Two additions at one place.** The tool adds a story after Pay by Card, and a person adds another one there. Each side added whole stories, so both stay, the person's first. When both added lines that are not whole nodes, such as two steps' words or two lines of one method, nobody can say which comes first or whether both are meant: that is a conflict (*FilesWaiting*, Checking a Join).
16. **An edit that was half written is taken back.** `ledger.py` says Journal, `desk.py` is locked, and the person presses Fix and discards the rename. Both files are put back: the rename is taken out of `ledger.py` too, and the drawings that show it are drawn without it. When a later edit or somebody outside the session wrote in one of them since, nothing is put back, and the answer names that file (`graph.discard`, *ChangeDiscarded*).

## Graph

What changes: the *Graph* holds its *ChangeLog* as a part it makes once, and answers its active formats. It loads from its saved graph and the files changed since, then writes in each active format the changes its log holds after that format's position, so a change no format wrote, such as one kept before a stopped server wrote it, is written once and a change a format holds is never written twice. A format is switched on by setting the graph's active formats, and every format added is synched with the log at once, by replaying the changes it missed on the nodes they name.

- **Keeping Changes.** Every base edit of a *PersistentNode* appends to the Graph's *ChangeLog*. On loading, the Graph reads its log first, then the files, then synchs every active format from its own position in the log.
- **Writing Formats.** The Graph answers which formats are active, read from each fidelity's formats in the session, and setting them saves them there and synchs each format added. Synching asks each change an active format missed, such as after a failed write, to write itself again in that format. Once every format holds a change, and the saved graph where the graph keeps one, the Graph asks the log to drop it. A graph opened by names keeps no saved graph, since it reads every file as it opens: its log is trimmed after each synch and as the graph is let go of, where today nothing trims it.
- **Keeping Hand Edits.** The Graph holds its *FilesWaiting* as a part it makes once, so every read of a file that waits takes the text it waits for. It keeps the text of each file it reads, packed (`FilesWaiting.was_read`): 792 files, 9.1 MB, 2.7 MB packed. Without that text nobody can tell the words a person just wrote from those the file always held, and a tool that describes a story writes over the description the person wrote a minute before. The graph is never let go of between two of these files.
- **Refreshing Beside Edits.** A refresh reads the files it names in one build, which holds the graph: an edit asked for meanwhile waits until they are read, and no text read is carried over a moment the graph was let go. The check after an edit then runs the rules a step at a time, and lets the graph go before each step while a call waits for it. The links of the practices that read after those files are made once the call has answered (*LinksOwed*). The graph is whole after each build, so an edit made in between finds every node, and the next step works on the graph as that edit left it. A file that waits is read as the text it waits for, so its nodes stay as the tool's edits left them; a reader on another thread finds the waiting edit and its text in one look, while the log is held still (`ChangeLog.held_still`). Each file is looked up by its whole path, asked for so that a save in progress does not change its name (`whole_path`): Windows otherwise names the file the save took away, and the old text is read. When a tool names a node the Graph does not hold, the file it names is read again first if it changed by hand since the Graph read it, and only then is the node answered as missing.

+ Graph(practices: Iterable[PracticeGuidance] | None = None)
------
+ waiting: FilesWaiting
+ << composition >> file_texts: FileTexts
+ << composition >> render_stamps: RenderStamps
+ synch_turn(): Iterator
+ text_read(path: Path): str | None
+ refresh(paths: list[str], call: ToolCall | None = None): GraphLoaded
	// one build for each file, its text read and its nodes replaced in one hold of the graph, let go between files while a call waits
	-> [FilesWaiting](change-log-persistence-model.md#fileswaiting).text_of(path)
+ load_practice_roots(call: ToolCall | None = None): GraphLoaded
+ made_in_tree(nodes: list[Node]): list[MadeInTree]

// Keeping Changes
+ << composition >> changes: ChangeLog
+ load(folder: Path): GraphLoaded
	// the changes a format has not written are written before the graph answers any call; a log line that does not parse refuses the load, naming the file, the line and the position before it
	-> synch()

// Writing Formats
+ active_formats: list[str]
	// read from each fidelity's formats in the session, never kept by the graph
	// once set, saved to each fidelity's formats in the session; every format added is synched before the setter returns
	-> synch()
+ synch(): int
	// each file that waits is written first; then each format makes the changes it has not worked out, in order, one whole change at a time
	-> [FilesWaiting](change-log-persistence-model.md#fileswaiting).tried()
	-> [ChangeLog](change-log-persistence-model.md#changelog).position_of(fidelity, format)
	-> [ChangeLog](change-log-persistence-model.md#changelog).after(position)
	-> [NodeChange](change-log-persistence-model.md#nodechange-value-object).write_on(graph, format)
+ discard(position: int, format: str = ""): FormatsSynched
	// with no format the whole edit is undone, with every change of its batch, in the files it was written in and in those that wait; with a format, only that format stops waiting for it and no file is written (*ChangeDiscarded*)
	-> ChangeDiscarded(graph, position).whole(call)
	-> ChangeDiscarded(graph, position).in_format(format)
	-> synch()
+ save_json(): GraphSaved
	-> [ChangeLog](change-log-persistence-model.md#changelog).trim(saved_at)

## PersistentNode : ModelNode

The *PersistentNode* is the base node every practice's node class extends, as *StoryNode* extends *ModelNode* today. Its base edits (rename, change a field, remove, move before a sibling, add under a parent) each persist themselves in three ways, in this order: it appends the edit as a *NodeChange* to the graph's log, it changes itself and its tree in the graph, which the graph's JSON saves as it saves any node (*SavedNode*), and it writes its own lines in every active format.

- **Keeping the Change.** The edit is a *NodeChange* in the log before the node changes, so a crash never loses an answered edit and a replay makes the same edit again. The node is then saved in the graph's JSON as a *SavedNode*, as every node is today.
- **Writing Its Formats.** For each of the graph's active formats, the node writes its own lines where that format places it (`places`), through the practice's formats, on the texts *FileTexts* keeps; the log has each file's text before and after before the file is swapped in. All of that is done before the edit is answered, the code's files too, so an answered edit is in every file but one that waits. Working the texts out is what takes time: measured on this repository, the largest so far, a class of the graph renamed everywhere takes 14 s. Only the drawings are drawn after the answer (*WritesAfterAnswer*), from the graph as it is then; a server killed before one draws it as the next opens. A format that is behind looks for the node under its path now and under every path it has held since (`ChangeLog.former_paths`), since a file keeps the old name until the rename is written there.
- **Keeping a Hand Edit.** An edit is made on the text the graph read of each file, also of one changed outside since (`FilesWaiting.edited_as_read`), so a name it finds is the name the caller saw. Once the edit is made, that text and the file's own are joined (*FilesWaiting*). A file opened beside one changed outside reads that one as the graph holds it too, such as the story map that says whose scenarios a file has. Where they cannot be, the file is left as the person has it, the graph keeps the edit, and the chat is told once. In each case every screen shows the tool's edit.
- **Telling the Chat.** A file whose two texts cannot be joined becomes a *HandEditConflict*, and any other failed write a *FailedWrite*. Each is told to the chat through the graph's *WriteFailuresTold*. Nothing is lost meanwhile: the file waits with its text in the log, or the change waits for the format that could not work it out, until the chat fixes the file or the code and calls `graph.synch`.
- **Answering the Chat.** A tool answers the node as the graph holds it at that moment, found again by its path, since a refresh may have replaced the graph's nodes between the edit and the answer; the old node has lost its parents, and its path with them. The answer names, in one line, each file that still waits and why, such as one that is locked, so a chat that runs a test next knows which file is old.

+ PersistentNode(name: str, sequential_order: int, graph: Graph | None = None)
------
+ moves_keeping_paths: frozenset[str] = frozenset({"move_before"})
+ id_held_at_path: str
+ read_path_held: str
+ path_held: str
+ child_labels: Mapping[str, str]
+ child_added_by: Mapping[str, AddedBy]
+ checks_before_logging: bool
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
- _drawings_from_before_marks_taken(): None
+ path_moved_to(edit: str, arguments: Mapping[str, Any]): str | None
+ refused_if_own_code_left(): None
+ {static} loaded_types(): tuple[str, ...]
+ refused_before_logging(edit: str, arguments: Mapping[str, Any]): None
	// called by persisted after the rename and move checks, before the change log keeps the edit; a kind that can tell from its file's lines that the edit refuses itself refuses it here, so a refused edit never waits in the log behind an earlier change
+ hand_edit_read_in(refused: FileChangedOutside): bool
+ waits_behind_earlier(change: NodeChange): bool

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
	// only for a format on for the node's fidelity; a format off never passes a change
	-> [NodeLines](graph-populate-model.md#nodelines).write_over(lines)
	// the log keeps each file's text before and after it is swapped in, and the format passes the change, whatever file still waits
	-> [ChangeLog](change-log-persistence-model.md#changelog).write_kept(write)
	-> [FilesWaiting](change-log-persistence-model.md#fileswaiting).refused(path, why)
	// a drawing changed by hand is joined with its render element by element, as RenderStamps writes it
	-> [RenderStamps](graph-populate-model.md#renderstamps).write(drawing, rendered, by, over, ids)
	-> _tell_failed(format, change, error)

// Telling the Chat
- _tell_failed(format: str, change: NodeChange, error: Exception): None
	// the format's place stays before the change, so the chat's graph.synch writes it once the file or the code is fixed
	-> [WriteFailuresTold](change-log-persistence-model.md#writefailurestold-interface).failed(write)

// Moving Among Its Siblings
+ moved_after(other: PersistentNode): Any

//
+ child_saved(child: ModelNode): Any

## FieldText

*FieldText* is the text an edit gives one field of a node, read as the type the node's kind says the field holds (`PersistentNode.editable_fields`): text as it is, a list, a mapping, a number or a yes or no as JSON. It refuses a field the kind does not write (*FieldNotEditable*), saying which tool edits it or why none does, and text that writes no value of the field's type (*FieldTextUnreadable*), before any line is written.

## WrittenLinks

*WrittenLinks* is how the formats of a kind of node write its links of one relation, as the `written:` block of the node's type in its practice's schema names it, a field or a writer of the practice's reading (`PracticeReading.links_written_by`, `PersistentNode.link_fields`): the relation, the fact that holds each link as it is written, and the edge each target records back. It reads and writes them on a node, finds the node a path leads to among the types the practice's schema lets the relation lead to (`PracticeSchema.linked_types`), and says why an edit of them cannot be made, each time by asking the practice's schema: a path that leads to no node of those types (`refused`), a second link where the schema lets the relation lead to one node (`refused_as_second`, `PracticeSchema.leads_to_one`), and the last link of one the schema requires (`refused_as_last`, `PracticeSchema.requires`), which is the question the conforms-to-schema rule asks of every node. `refused_for_type` and `target_for_type` say the same for a node not on the graph yet, such as one being added. A practice asks here and repeats none of it; it extends *WrittenLinks* for a relation whose links it writes another way, or that asks of its target what no schema says, such as that another aggregate is entered only by its root.

+ WrittenLinks(relation: str, fact: str, back: str = "")
------
+ are_told_by_words: bool
	// whether a node may write several links to one node, told apart by what they say, as a class card's arrows are
----
+ leads_to_one(node: Node): bool
+ held_by(node: PersistentNode): list[str]
	// each link as its file writes it, in order
+ written_in(read: PersistentNode): list[str]
+ write_in(read: PersistentNode, links: list[str])
+ taken(moved: MovedInGraph, node: PersistentNode, links: list[str])
	// the graph drops and relates the relation's edges, and each edge back, as a read of links would
+ named_by(node: PersistentNode, written: str): str
	// the path of the link written names
+ target_of(node: PersistentNode, path: str): Node | None
+ held_named(node: PersistentNode, written: str): list[str]
	// the links node writes that a caller's link names
+ text_of(target: Node): str
	// the link a path given alone is written as
+ refused(node: PersistentNode, path: str): str
	// why node cannot be linked to the node at path; empty when it can
	-> PracticeSchema.linked_types(node_type, relation)
+ text_from(node: PersistentNode, target: Node): str

## JoinedLinks

*JoinedLinks* are the *WrittenLinks* of a relation a node's file writes in words of its own, such as a member's type or a link to a heading of another document, so no fact holds them by the paths they lead to. The node holds those the knowledge graph joins it to by the relation, as a read of its file joined them. DDD's blocks and aggregates and UX's screens link this way.

## LinkEdit

*LinkEdit* is one link of a node added, taken out, or put in another's place. Every practice's link tools check an edit here, before any line is written. It refuses a relation the node's kind does not write (*RelationNotEditable*), saying which tool edits it or why none does, and one the schema gives the node's type no link of, saying which it gives it; a link to take out that the node does not have (*LinkNotHeld*), or one of several to the same node that the call names by that node alone (*SeveralLinksHeld*), naming each; the last link of a relation the schema requires of the node (*LinkRequired*), with the relink call that leads it to another node; and a link to put in that the relation cannot hold (*LinkNotWritable*): one that leads where the relation cannot, or a second one where the schema lets the relation lead to one node, refused with the relink call that puts it in the first one's place. A relation the schema writes optional (`name?:`) may lose its last link.

+ LinkEdit(node: PersistentNode, relation: str, taken_out: str, put_in: str)
------
+ checked(): LinkEdit
	-> [WrittenLinks](change-log-persistence-model.md#writtenlinks).refused(node, path)
+ made_on(links: list[str]): list[str]
+ is_made_on(links: list[str]): bool
+ write_in(read: PersistentNode)
+ is_written_in(read: PersistentNode): bool
+ taken(moved: MovedInGraph)

## LinksReaching

*LinksReaching* are the links that reach a node a node tool is about to remove, rename or move, or a node under it, from nodes outside them, in any practice: each edge on an open practice's edges whose holder's formats write it as a link (`PersistentNode.link_fields`, from the `written:` block of its type in its practice's schema), read before the edit as the holder writes it (*ReachingLink*), with the file and path its tools load the holder by. A removal takes each out (*LinksToRemoved*) and a rename or a move leads each to its node's new path (*LinksToMoved*), always by the holder's own link edit, so there is one way a link follows its node, in every practice.

------
+ graph: Graph
+ reaching: list[ReachingLink]
----
+ taken_in(): list[Node]

## LinkTargetsWritten

## LinksToRemoved : LinksReaching

*LinksToRemoved* are the *LinksReaching* of a node a node tool is about to remove: before any kind's `remove` (`persisted`), each is taken out by its holder's own `unlink` edit, an edit of its own in the change log written in every format, never refused as the last link of a relation the schema requires (`TAKING_OUT_LINKS_TO_REMOVED`), since nothing is left to lead it to. The links and the removal are one edit (*FilesOfEdit*): a removal refused or failed puts every link back.

------
+ held: list[HeldLink]
----
+ taken_out(held: list[HeldLink]): list[tuple[HeldLink, Exception]]
+ left_checked(left: list[tuple[HeldLink, Exception]])

## LinksToMoved : LinksReaching

*LinksToMoved* are the *LinksReaching* of a node a node tool is about to rename or move (`rename`, `move_under`, `move_to`, wrapped by `persisted`), held as each holder writes it before the edit (*MovedLink*). Once the edit is made, each node is at the path the edit's change gives it (`NodeChange.path_after`, or the kind's `moved_to_file` for a move to another file), and each link still held as it was written is led there by the holder's own `relink` edit, its words naming each renamed level by its new name (`LinkText.led_to`). A link the edit wrote itself, as a class's name in another's declaration, and one the graph joins from the holder's own words (*JoinedLinks*), are left as the edit left them. A relink may lead a link another tool of its holder puts in, as an interaction's screen sets its When→Then pair (`LEADING_LINKS_TO_MOVED`), and a relink replayed from the change log is made the same way (`PersistentNode.replay`). The links and the edit are one edit (*FilesOfEdit*): a refused or failed relink puts every file back, and the formats besides each holder's own are written once the last relink is made (*WritesPutOff*). Whoever keeps links outside the practices' files, as the session's idea file keeps its Story links, is told the new paths (*MovesTold*).

------
+ held: list[MovedLink]
----
+ led_on(held: list[MovedLink], change: NodeChange)
+ told(change: NodeChange)

## LinksToRenumbered : LinksToMoved

*LinksToRenumbered* are the links that reach the siblings whose paths change when a node whose path is its place among them, as a step's `step-2` (`path_names_it` false), is moved before another sibling or taken out: each sibling after the place it left or took is at the path its new place gives, and the links to it, and to the nodes under it, are led there as *LinksToMoved* leads a rename's.

------
----
+ starts(): list[Node]

## HeadingLinks

*HeadingLinks* leads the links of markdown documents to a heading an edit gives other words: a link to `#late--job` leads nowhere once `## Late : Job` reads `## Late : Task`, whether the edit renames the node or only rewords its heading, as setting a class's bases does. `persisted` wraps every saved edit in it, inside one `edit_whole`: it notes what each file the edit writes held before and after (`FileTexts.noted`, as a reader, not an edit that puts files back), pairs the headings of each markdown file written by their place when the file keeps as many and a heading's words are gone (a move only reorders them), and leads each link of every markdown document of the project, in the same file too, to the new anchor, its words given the node's new name when they were its old name alone. In a file the edit wrote, a link to an anchor some heading still has may be one the edit led already, so it is left. Links in code files are code's to write, and a link the graph holds as an edge is led by its holder's relink (*LinksToMoved*) before this reads it. It took the place of Clean Engineering's own rewrite (`CardHeadings.followed`), so one markdown writer leads every practice's heading links (card a8a4d9d9dfb9).

## MovesTold

*MovesTold* is who is told each rename or move of a node, by the practice's key and the path each node is at now: nobody on a graph alone; a session's graph tells its idea file, whose Story links the knowledge graph does not hold (`SessionGraph.moved`). It is told on every rename or move, whether or not a link the graph holds reaches the node.

------
----
+ moved(practice: str, moved_to: Callable[[str], str])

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

*NodeAdd* is one new node put under a parent, just before a child the parent holds or last, with the facts it is given. It refuses an add the graph cannot hold (*NodeAddRefused*), saying why, before any line is written: a type the practice's schema does not put under the parent (`PracticeSchema.holds_under`) or no tool adds there (`PersistentNode.child_kinds`), a fact the type does not take, no name or one a child already has, or a place no child of the parent is at. The refusal says it in plain words, naming the kind as a person says it and the parent by its name, such as "cannot add a screen called Basket under Shop: Shop already holds a screen called Basket", and `graph.batch` answers it for each edit both with its kind (`EditAnswered.failure`) and in those words alone (`EditAnswered.refusal`), which the Graph app shows the person.

------
+ parent: Node
+ sibling: Node | None
----
+ checked(): NodeAdd
------

## NodeRename

*NodeRename* is one node called by a new name. It refuses a rename to a name another child of the node's parent already has (*NodeNotRenamable*), naming that child, before anything is logged or written, as the persisted decorator checks every rename tool, whichever kind of node writes it. A part of a model no practice holds, such as a story of a story map shown, is checked against the node the graph holds at the path the new name gives it. The same name under another parent, and a node its place names, such as a step, are allowed.

## NodeMovedOnto

*NodeMovedOnto* is one node a move gives a path, the path its move tool would leave it at (`PersistentNode.path_moved_to`). The persisted decorator checks it for every move tool, whichever kind of node writes it, before anything is logged or written, as it checks *NodeRename* for every rename: a move to a path another node of the practice already stands at is refused (*NodeNotMovable*), naming that node, such as a sub-epic moved under an epic holding a story of its name, a class moved to a folder holding a module or a package of its name, or a spec moved to a file named like another spec. A move that leaves the node at the path it has, such as a class moved to a file of its own in its module, is allowed. Every edit named `move_...` says the path it gives, or is one its kind declares keeps the node's path (`PersistentNode.moves_keeping_paths`), such as an increment's `move_story`, which only orders its stories; any other move is refused, since the path it would take cannot be told and the move could not be checked. A model that names no practice is refused too (*ModelWithoutPractice*), since no graph can be asked what stands at the path.

------
----
+ checked(): NodeMovedOnto

## DeclaredTools

*DeclaredTools* is the node tools one kind of node gets from what its class says is edited of it: `edit_field` from `PersistentNode.editable_fields`, `link`, `unlink` and `relink` from the `written:` blocks of the types it edits in its practice's schema, the patterns' schemas that add to it and the schema of the practice it extends (*KindSchema*, through *WrittenBlocks*), the one place a link is declared, `move_under` from `movable_under`, `move_before` and `remove` from `ordered_under`, and `new_<type>` for each type of `child_kinds`. They are made once, on the class that declares them, each calling the base edit of *PersistentNode*; a class that writes one of these tools itself keeps its own. `move_after` is published by the base for every kind with a `move_before`, declared from `ordered_under` or written by hand, as one edit that moves the node before the other and the other before it (`PersistentNode.moved_after`), refused as that kind's `move_before` refuses it.

------
----
+ made(): Iterator[Callable]
+ move_after(): Callable

## AddedBy

A child type its kind adds through a tool written by hand, declared in ``child_added_by`` as ``{"Then": AddedBy("new_step", "text", step_type="then")}``: the tool, the argument the name a person types is given as, and the arguments the tool is given besides, so the Knowledge Graph's + offers the child by its type and adds it through that tool, with no second tool for it (*NodeKind*).

+ AddedBy(tool: str, typed: str, **given: str)
------
## NodeChange

A *NodeChange* is one edit to the model, as the node tool that made it was called, such as `story.rename` on `sell-books/fill-cart/add-book-to-cart`, from Add Book, to Add One Book. The NodeChange keeps its place in the log, the node path it was made on and the node's name before it, the operation with its arguments, and where it came from: the UI, a chat, or the chat applying a hand edit.

It also keeps what a format written later cannot find out any more. `held_in` is the file that wrote the node's own lines in each other format, code among them, when the change was made, so a format that now finds the node in no file of its own can tell a node lost by a hand edit, which waits and is told, from one the format never held, which passes. `written_at` is what a removed node had in each other format, read while the graph still held it. `new_path` is the path a rename gave the node, which every later path follows, so the log and the graph join a node by its path and never by its name. `read_as` is new: the hash of each of these files as the graph had read it, so a change worked out late, because its format was off or failed, knows whether the file was changed meanwhile.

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
	-> [Graph](change-log-persistence-model.md#graph).node(node_path)
	-> [PersistentNode](change-log-persistence-model.md#persistentnode--modelnode).replay(change)
+ write_on(graph: Graph, format: str): None
	-> [Graph](change-log-persistence-model.md#graph).node(node_path)
	-> [PersistentNode](change-log-persistence-model.md#persistentnode--modelnode).write_in(format, change)

## ChangeLog

The *ChangeLog* is the session's record of every edit not yet in every file. It is a JSONL file in the session's folder and is never committed. Most of it stands today and stays: it appends each *NodeChange* as one line and flushes it to disk before it answers; it keeps how far each fidelity's format has written (`passed`), and each later change that format wrote while an earlier one waits for another file (`took`); it follows a path through the renames and moves made since (`path_since`), and back to every path the node held before (`former_paths`); and it takes a change out by a line of its own (`withdraw`). New are four things, each a line of the same file or a rule for it.

- **The Text of Each File.** Just before a file is swapped in, one line keeps the edit it is of, the process that makes the edit and the chat that asked for it, the branch checked out, and the file's text before and after, packed (*FileWrite*); of the text after only the lines the change is in, so a story map of 380 KB is kept once, not twice. There is no text before for a file the edit makes, which then names the folder made for it, and none after for one it takes away. A folder that moves is each of its files written at the new place and taken from the old. The edit's changes name it the same way. When it is answered, one last line says so and holds the places every format moved to, so no format has passed a change whose files are taken back. A batch is one edit, and so is a turn of `graph.synch`.
- **Letting Texts Go.** The texts of an edit are kept together until the last of its files is written and every markdown and code format active as it was made has written each of its changes, since a discard puts every one of them back. The line that answers the edit names the formats that had not (`left`). What a later `graph.synch` writes for one of its changes names that change (`at`), and is counted to the edit once the synch is answered (`counted`). After that one thing more is kept for a day: the lines the change changed, before and after, with the lines around them, in each file, to name it when an old copy is saved over it. A trim runs when what is no longer needed passes 5 MB, when the graph opens and when it is let go of. The story map is 380 KB and packs to 150 KB in 8 ms, and an append flushes it in 1 ms, so some thirty edits of it fit between two trims. In memory the log keeps where each text stands in its file, not the text itself.
- **Trimming.** A trim drops each change every format has passed and every file holds, whatever waits before it, where today it drops only the changes before the first that waits, so one stuck change kept all that came after. It keeps the renames, moves and removals made after a change that still waits, since they say where its node is now. A format switched off waits as an active one does, so it catches up once it is switched on.
- **One Log for Every Branch.** The log stays one file, `change-log.jsonl`, whatever branch is checked out: the positions other parts keep, such as the saved graph's, a drawing's stamp and a story map shown on a page, are positions of that one log. Only the texts name their branch. `.sessions/.gitignore` names the log and what stands beside it.
- **A Log Written Before This.** A change logged without texts is one its format has passed, whose files are written, or one that waits, which is made as a change of a format that failed is. Nothing is converted.

**Starting Again.** The log is read before any file. Each edit it never says was answered, whose process is gone, is taken back first, the last begun first (*EditsLeftHalfway*): a file is put back only while it holds a text the edit wrote, line endings set aside, so one a person or git changed since is left as it is and named to the chat; that never stops a server from starting. One line then says the edit was taken back, which takes its changes out of the log too. Each file that waits is tried next (*FilesWaiting*). The changes a format has not passed are then made in order, one whole change at a time: its files written, the graph reading them, and only then the next change. A format switched on after a time off catches up the same way. Today the changes are made one after another on files that stand at different changes, so a rename finds one file by the new name and loses the other.

Such a change was never written there: its format was off, or failed. Its file may hold words written since. When the file's hash is the change's `read_as`, or the one the last change left, nobody touched it. Otherwise the change is made only when it takes nothing out of the file but the old name its path found, as an addition or a rename does; else it waits and is told with the words it would take out.

**Stopping at any moment** loses no answered edit and leaves a log the next server reads. A line the server was stopped in the middle of has no end, and its edit was never answered: the next append first cuts the file back to its last whole line, as `RenderStampsFile` does, and a read leaves that part out. Today the next line joins it, and every read of the log then fails (*ChangeLogUnreadable*). A trim writes the lines it keeps in a file beside the log and swaps it in (*FileSwap*): today it empties the log before it writes it again, so a server stopped in between loses every change not yet written. An append and a trim each hold the log's lock file (*LockFile*) while they write, since the server that ends and the one started in its place both have the log open for a moment. A line with an end that does not read is still refused with the file and its position, never skipped.

**Why a position for each fidelity's format stays.** Draw.io is switched off for the story map while forty edits are made, then on again. Only a position of its own says which forty changes it missed; the other formats wrote them all. It is in the code today and the design adds nothing to it.

+ ChangeLog(file: Path | None)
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
+ edit_whole(chat: str): Iterator[EditInLog]
	// what this thread logs and writes while the block runs is one edit's, until the line that says it was answered
+ write_kept(write: FileWrite): None
	// on disk before the file is written; nothing outside an edit
+ left_halfway: list[EditInLog]
	// each edit no line says was answered, whose process is gone, the last begun first
+ taken_back(edit: EditInLog): None
	// its changes leave the log in the same line
+ waits(edit: EditInLog, file: str, why: str): None
+ written(file: str, edits: list[EditInLog]): None
	// each edit that waits for no other file is let go of
+ files_waiting: dict[str, list[EditInLog]]
	// each file that waits, with the edits that wait for it, the last made last
+ edit_held(position: int): EditInLog | None
	// the answered edit that made the change, with every text of its files, while it waits for a file or a format
+ edits_held: list[EditInLog]
+ writing(position: int): Iterator[None]
	// what a synch writes while the block runs is for that change of an earlier edit
+ took(written: FidelityFormat, position: int): None
+ withdraw(change: NodeChange): None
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
+ taken_out_of(file: str, now: str, branch: str): list[LinesOfEdit]
	// what somebody saved as file, read while branch is checked out
+ told_taken_out(edits: list[LinesOfEdit]): None
+ drawings_show_undone(drawings: list[DrawingUndone]): None
+ undone_drawings(written: FidelityFormat): list[DrawingUndone]
+ drawn_without(undone: list[DrawingUndone]): None
+ wait_past(position: int, seconds: float): None
+ stops_waiting(file: str, edit: EditInLog): None
+ kept_to_finish(edit: EditInLog, reached: list[str]): None

## FilesOfEdit

*FilesOfEdit* runs an edit that writes several files and takes it back when it fails partway (`files_of_edit.py`): each file holds what it did before, the graph reads it again, and the changes the edit logged leave the log, no other chat's among them. Every file is noted as it is written, moved or taken away (*FileTexts*), so an edit says only which files it wants refused before any is written, when one was changed outside since the graph read it. A file changed by another hand after the edit wrote it is left as it is and named (*EditPartlyTakenBack*).

+ FilesOfEdit(graph: Graph, files: Iterable[Path], folders: Iterable[Path])
------
+ or_taken_back(but_for: tuple[type[Exception], ...], is_read_again: bool): Iterator[None]
	-> [ChangeLog](change-log-persistence-model.md#changelog).edit_whole(chat)
	-> FileTexts.put_back(path, before, wrote, folder_made)

## EditsLeftHalfway

*EditsLeftHalfway* are the edits in a graph's log whose server was killed before it answered them (`edits_left_halfway.py`). Each is settled as the graph opens, and before an edit for one left since. An edit whose every file holds what it wrote last is kept as its files hold it: its changes leave the log, the graph reads the files as they are, and the chat that asked for it is told in one line which files hold it and that graph.synch brings the other formats to it (GitHub #303: a person had committed such a file before the next server put it back).

An edit that made a change, takes no file away and reached only some of its files is finished from the log, never by putting a file back, even for a moment, so a server killed again meanwhile loses nothing. Each active format whose every file of the edit holds what it wrote takes the edit's changes (`ChangeLog.took`), then the edit is answered with its changes kept (`ChangeLog.kept_to_finish`), so the replay as the graph is read (`Graph.replayed_from_log`) writes them in each format that does not hold them, and none twice; a file the edit reached is left untouched. The chat is told in one line that the edit is finished from the change log, which files it is written in and which held it already. An edit left since the graph opened is finished the same way before the next edit (`finished_any`, *FilesOfEdit* `edit_whole`).

When a file of such an edit holds neither what the edit wrote nor what it held before, another hand changed it since, so the edit is not finished: every file is left as it is, its changes leave the log, and the chat is told one line for each file, saying which holds the edit, which a hand changed and which the edit never reached. A discard left halfway, an edit that kept no change, and an edit that takes a file away, as a folder move or a removed file does, are taken back through the same `FileTexts.put_back` a failed edit uses, and the chat is told in one line (*WriteFailuresTold* `taken_back`). The replay moves or removes the whole of what such an edit names and refuses a folder it began to move, so finishing it would leave the folder split between its two places.

+ EditsLeftHalfway(graph: Graph)
------
+ finished_any: bool
+ settled(): list[Path]
	-> [ChangeLog](change-log-persistence-model.md#changelog).left_halfway
	-> [ChangeLog](change-log-persistence-model.md#changelog).taken_back(edit)

## ChangeDiscarded

*ChangeDiscarded* undoes an edit that still waits somewhere, for a file or for a format that failed (`change_discarded.py`). An edit nothing waits for is undone with the node tools, as any other edit is. Called from inside `graph.batch` it is refused, since the batch is one edit itself.

- **All or none.** Each file the edit wrote is looked at before one is written. The discard is refused, naming the file, when a later edit wrote in it, when somebody outside the session did, or when the edit was made on another branch whose files did not come along. The files are then put back as one edit of its own (*FilesOfEdit*), so one the system refuses puts the others back as the edit left them, and a server killed in the middle is followed by one that does the same and tells the chat that the change was not discarded. A file another program holds open waits to be put back, as with any edit.
- **A file that waits** with somebody else's words in it, or that was taken away, only stops waiting. Nothing the edit wrote is in it.
- **One format alone.** Named with a format, the discard writes no file: each fidelity of that format that has not written the change holds it from now on, and each file of that format that waits for the edit because somebody else wrote there stops waiting, as it is, and the graph reads it again (`ChangeLog.stops_waiting`), once its text holds the edit (*EditHeld*): the hand that changed it wrote the edit there too, which no join of the two texts can tell. A file that lacks the edit's words, or was taken away, refuses the discard by its name, so no edit is lost without a word. The answer names the files that stopped waiting (`stopped_waiting`) and the other code files that waited only with them, which the next `graph.synch` writes (`written_by_synch`) (cards 1b8045e1e563, 7f62f1f11f3e).
- **The log.** The edit and its changes leave the log in the one line that answers the discard, so no read of the log finds the files put back and the change still there.
- **Drawings.** Each drawing that shows the edit is drawn again after the answer. Its cells get back the ids they had before the edit, so a card a person placed stays there. A card the edit took off is drawn anew, at a place of the layout's choosing. The line that answers the discard also keeps each of these drawings, with the ids its cells had (*DrawingUndone*), until it is drawn without the edit. So a drawing held open or changed by hand is told once, `graph.synch` draws it and names it under `waiting` while it cannot, and a server that ended before it was drawn is followed by one that draws it as the graph loads (`DrawingsCaughtUp.draw_next_undone`).

+ ChangeDiscarded(graph: Graph, position: int)
------
+ whole(call: ToolCall): None
	-> [ChangeLog](change-log-persistence-model.md#changelog).edit_held(position)
	-> FileTexts.put_back(path, before, wrote, folder_made)
	-> [ChangeLog](change-log-persistence-model.md#changelog).drawings_show_undone(drawings)
	-> DrawingsCaughtUp.draw_next_undone()
+ in_format(format: str): FilesLetGo
	-> [ChangeLog](change-log-persistence-model.md#changelog).wrote(written, position)
	-> [ChangeLog](change-log-persistence-model.md#changelog).stops_waiting(file, edit)

## DrawingUndone

*DrawingUndone* is one drawing that still shows an edit `graph.discard` undid, until it is drawn from the graph again (`change_log.py`). The undone edit is in the log no more, so the log keeps this in its place: the fidelity's format that draws it, the first change of the edit, by which a draw that fails is told, and what the drawing drew while the graph held the edit.

------
+ written: FidelityFormat
+ change: NodeChange
+ before: dict

## FilesOfChange

*FilesOfChange* are the files one change writes in one format, so a change the format cannot work out, as when its code fails on what the file holds, holds back only the later changes of its own files. A file that merely waits to be written holds back nothing. They are the file its tools named, when that file is the format's; the file that held the node in the format when the change was made (*NodeChange* `held_in`); where the graph writes the node in the format now; and, for a move or an addition, the file of the parent or the sibling it names. In a code format they are also the files of the nodes under it, whose code names it, and so for a change that moves its path. A drawing draws a node from every file it is written in, so in a drawn format they are the files of every format. A change that is in no file of the format goes by the file its tools named.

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

A *HandEditConflict* is the *FailedWrite* told when a file changed outside the session no longer holds the node an edit was made on, and the text the graph read of it is not kept, so nothing can be joined. A file whose two texts do not join is told as any file that waits (*FileWaits*). It names the change by its position, its operation and its node, says what changed outside this session and what the tool changed, that every screen shows the tool's version and that the file still holds the other. Fix sends that to the chat with the two ways out: the chat puts the tool's version in the file, or discards the change (`graph.discard`). It is the only message that says a file was changed outside the session.

It is told once, when the conflict begins. The badge goes on showing it while the file waits, before and after a restart.

+ HandEditConflict(change: NodeChange, format: str, file: Path, error: str)
------
+ << extends >> FailedWrite

## OldNameLeft : FailedWrite

An *OldNameLeft* is the *FailedWrite* told when a renaming was joined into a code file with lines written there outside the session that still say the old name: which lines, and which name. Those lines are left as they are, and nothing needs calling again once they say the new one.

## FilesWaiting

*FilesWaiting* are the files of one graph whose last text the log keeps and the disk does not hold yet: one just worked out, one that is locked, one the server was stopped before, and one a person changed at the same place. Each is the same thing to everything that reads it: the text it waits for. The person decided on 2026-12-14 that every screen shows the tool's edit until Fix is pressed, and the hand edit stays in the file untouched.

What a write of such a file does follows from the text on disk:

- **The text after** is there: the file is written already.
- **No file** is there, though the tool did not make it: somebody deleted it. That is a conflict, and every screen shows the file gone; a file is never made again behind a person's back. Once it is put back it is written.
- **The text before** is there, or any other text the log keeps for the file, such as the one after the first of three edits: the last text is swapped in.
- **Any other text** came from outside this session. The two are joined against the text before, as git merges a file (`git merge-file`), by lines. Where both added lines at the same place, both stay, the file's first, when each side added whole nodes; git itself makes that a conflict. The joined text is written and read into the graph. Where both changed the same line nothing is written, the file goes on waiting, and the chat is told once (*HandEditConflict*). Two changes on one line, such as a new name and a new actor, are a conflict too. A line that holds the edit's words already, as once somebody put them beside their own, is no conflict: the file's line stays.

**The Code Files of One Edit.** A class renamed is written in its own file and in each file that uses it, and the code runs only when all of them say the same name. So the new text of each code file an edit changes is held in the log alone while the edit runs (`FileTexts.write`, `held_for_edit`), and every one is looked at before the first is written, as the edit is over (`written_together`). While one is in conflict, none of the others is written: all wait with it, the graph shows the edit in each, and the chat is told once, naming the file in conflict and those that wait with it. A later edit that shares one of these files waits too, with the rest of its own code files. Once somebody settles the conflict, all are written. An edit that also makes, moves or takes away code files cannot wait, since a moved file is at one place or the other: it is refused with every file as it was (*CodeFilesInConflict*). A code file another program holds open waits alone, and is written in the moment the program lets go of it. Markdown files and drawings do not wait with the code.

**Checking a Join.** A joined text is checked by its own words before it is written (*JoinChecked*), not by the graph, which makes one node of two that one parent holds by one name and so would not show them. It is a conflict when Python does not compile it (`ast.parse` takes a parameter named twice and `compile` does not) or it is no JSON, and when the tool and the file each gave one parent a part of one name. Of two additions at one place, each side's lines must be whole parts of one depth: headings in markdown, operations or classes in Python; in any other format that is a conflict. After a rename, each line of code from outside that still says the old name is left as it is and told with the edit (*OldNameLeft*). A file with git's conflict marks in it is not joined: it waits until the merge is settled.

**Another Branch.** A text worked out on another branch than the one checked out is written only while every other file of its change holds what the change wrote, or a later text of it. Else the file is left as it is and read from disk as it is, and the chat is told once which files wait for which branch. They are tried again at each change of the file, at each start and at `graph.synch`, so they go on once the branch is back. The branch is read from git's HEAD as a file is tried; nothing waits for it.

**Files Made, Taken Away and Moved.** A file a tool makes has no text before: when one was made there meanwhile it is a conflict, never joined, since two whole files do not make one. A file a tool takes away is taken away only while it holds the text before; else somebody's words are in it, so it stays and is told. A file that moves is one entry: it is written at its new place first, joined there with what changed at the old one, and only then goes from the old. A folder moves whole, once the texts of the change are worked out and before any is written: at its new place already, it is passed over; when both places hold files the edit is refused. A text that waits for a file in the folder then waits for it at the new place.

**A Written Edit Taken Out.** An editor that was open before tools wrote the file can save its old copy over their edits. For a day the log keeps the lines each edit changed in each markdown and code file: those only the text after has, those only the text before had, and the same of two lines that follow each other, by which a line put in or moved is told too (*LinesOfEdits*). Where no two do, as when a method is added after one that ends in the same line, it keeps the shortest run of lines only one of the texts has. As the graph reads a file again, and once each edit is over for every file saved since it was last looked at, each edit made there on the branch checked out is looked at (*EditsTakenOut*). It is taken out when the file has nothing of what it brought and something of what it took away again. Lines it put at the start or the end of a file are taken out when the file has none of the words they brought, since the person's own words may stand there in the old copy. An edit a tool makes on an old copy undid none of those the copy was without already, so they stay to be told. So is each later edit the file has nothing of, since a copy older than the one is older than the other too; but not one whose lines a later edit wrote over, while that one is still there. An edit that a tool or `graph.discard` undid leaves the log's lines with it. Nobody can tell an old copy from a person who undid the edit on purpose, so the file is left as it was saved, the graph reads it, and the chat is told once, in one message for all the files saved together, naming every edit taken out with the arguments of its call. Making one again is the same tool call. A file saved while no server ran is looked at as the next one opens the graph. What it does not see: an edit whose line the person also changed in the copy, when that line is all the edit wrote and no other edit was taken out with it.

A file is tried when its text is worked out, each time it changes on disk, when the server starts and at `graph.synch`; one the system refuses to write is told once as a *FileWaits*, a *FailedWrite* that names the change it waits with, why, and what ends the wait, and the format's badge shows it (`Graph.format_state`). The chat is told once for each file, but the answer of every edit that changed a file not written yet says so in `files_waiting`, with why and what ends the wait (`ToolCall.files_not_written`), since a caller who then runs the code must know the edit is not in it. A batch names such a file in `files_waiting`, not in `files_written`. An edit that names a node of a waiting file by a name only the disk holds is refused saying the same: that the file waits, and the name its node has there. A conflict so ends when the person puts the words back, writes the tool's version, or the change is discarded.

While a file waits its whole text is the one the graph goes by, so what the person changes elsewhere in a file in conflict shows once the conflict ends. A validate that checks such a file says so in its answer: the line numbers are those of the text with the tool's edits, not of the file on disk. The graph of the whole checks (*WholeCheck*) goes by the same texts, so a validate judges what the screens show.

A practice's reader, *FileLines* and `Source.whole_file` each read a file's text through `text_at`, or its bytes through `bytes_at`, beside `long_path` in `file_lines.py`. Both ask the files waiting of the graph that is reading on this thread (`TextsWaiting.read_here`, in `harness/process/texts_waiting.py`, below the practices' formats, which read files too) and else read the disk. One map for the whole process would be wrong, since two sessions working in one checkout can each keep a text of their own for the same file. A reader that keeps a file by its time and size keeps `mark_waiting` beside them, since neither changes as the file comes to wait. `files_waiting_spec.py` views and edits a small shop with one file held open, and fails when that file is read from disk meanwhile.

**What Waits and What Fails.** Only a write of a file that is there, which the system refuses as held open or read-only (*PermissionError*), waits. Such a refusal of a file the edit makes, moves or takes away fails the edit, and so does a full drive, whatever the file: the edit is then taken back whole, since nothing says when it could be written. A drawing never waits: it is drawn from the graph again.

This takes the place of two things: making a tool's edit again on the file as a person left it, and holding later edits back behind a file that waits (`EditWaitsInChangeLog`).

------
+ failures: list[FileWaits]
	// each file that waits, with the change it waits with and why
----
+ text_of(path: Path): str | None
	// the text the graph goes by; none for a file that does not wait, which is read from disk
	-> [ChangeLog](change-log-persistence-model.md#changelog).files_waiting
+ tried(files: list[str] | None = None): list[Path]
	// writes each file that waits, or each of files, that can be written now, before each edit, as the graph opens and at graph.synch; answers those the graph reads again, as their branch was checked out or left
	-> [JoinedText](change-log-persistence-model.md#joinedtext).of(beginning, tools, files)
	-> [JoinChecked](change-log-persistence-model.md#joinchecked).why_not
	-> [ChangeLog](change-log-persistence-model.md#changelog).written(file, edits)
+ refused(path: Path, why: str): bool
	// the write just kept in the log waits
	-> [ChangeLog](change-log-persistence-model.md#changelog).waits(edit, file, why)
+ tell_those_of(edit: EditInLog): None
	// tells each file that waits since edit, once the edit is answered
+ was_read(path: Path, data: bytes): None
	// keeps the text the graph stands on and the newest one read, which an edit is worked out from
+ edited_as_read(path: Path, kept: str | None): bool
	// a file changed outside since is read as the graph read it, until the edit is over
+ opened_beside(): Iterator[None]
	// a file opened meanwhile reads each file the graph holds as the graph holds it
+ edit_over(): list[Path]
	// reads are of the disk again; answers the files the graph is to read so
+ joined_since(edit: EditInLog): list[Path]
	// writes each file the edit changed that was changed outside too, where the two texts join
	-> tried(files)
+ held_for_edit(path: Path): bool
	// a code file's new text is in the log alone until the edit is over
+ written_together(noted: FilesNoted | None = None): None
	// all of the edit's code files are written, or all wait; with noted, an edit that cannot wait fails (*CodeFilesInConflict*)
+ not_written_of(edit: EditInLog): list[str]
	// what the edit's own answer says, each time
+ changes_in(format: str): list[NodeChange]

## EditHeld

Whether a file's text holds what an edit changed in it, whoever wrote it there: every line the edit put in, a stub body aside, each held by a whole line with the same words and signs, spacing aside, and not every line it took out back again. The file's name says whether its lines are markdown, whose `code`, *term* and **actor** marks a hand may leave out, or code, where only a string's words carry marks and a comment ending a line is no part of it, so `foo()  # x = 1` never holds `x = 1`, nor `return x + 1` hold `return x`. The one check a waiting file is held to, by graph.discard with a format and by the try of a file changed outside the session, which ends the wait of a file that holds its edits without telling anyone (card 7f62f1f11f3e, GitHub #275; card af2a92927b9e).

+ EditHeld(before: str | None, after: str | None, file: str)
------
----
+ is_in(now: str | None): bool

## HandEdit

A *HandEdit* is a change someone made to a format's file outside the tools: the file, its format, the text the tools last knew and the text it holds now. What a file holds is joined with a text a tool worked out from the same beginning by *JoinedText*.

+ HandEdit(file: Path, format: str, known: str, now: str)
------
+ file: Path
+ format: str
+ difference: str
+ carries_a_mark: bool = True

## JoinedText

A *JoinedText* is the one text two people's work on a file makes, line by line as git merges a file: what a tool worked out and what the file holds now, both from the text the graph read (`text_join.py`). A place where the file holds the tool's words already is settled, and the file's lines stay. Where both changed the same lines there is no joined text.

------
+ text: str
+ added_twice: tuple[AddedTwice, ...]
+ tools_lines: frozenset[int]
+ files_lines: frozenset[int]
----
+ {static} of(beginning: str, tools: str, files: str): JoinedText | None
	// none when both changed the same line; line endings and a byte-order mark make no difference
+ names_left(beginning: str, tools: str): dict[str, list[int]]
	// each name the tool took away that the file's own lines still say, with the numbers of those lines

## JoinChecked

A *JoinChecked* is a joined text checked as far as its own format tells, before it is written (`join_checked.py`). It looks only at what the join brought together, since what was wrong in the file before is no reason to keep a tool's edit from it.

+ JoinChecked(path: Path, joined: JoinedText)
------
+ why_not: str
	// why the text is not to be written; empty when it is

## LinesOfEdits

*LinesOfEdits* are the lines each edit of the last day changed, by file, the first made first (`lines_of_edits.py`). The change log keeps them, so an old copy saved over the edits is known for what it is.

------
----
+ wrote(edit: str, file: str, said: str, branch: str, before: str | None, after: str | None): str | None
	// answers the log's line; an edit this one undid leaves with it
+ taken_out(file: str, now: str, branch: str): list[LinesOfEdit]
	// one that is undone in now, and each later one now has nothing of
+ let_go(file: str, edits: list[LinesOfEdit]): str

## LinesOfEdit

A *LinesOfEdit* is what one edit changed in one file: the lines only the text after has, those only the text before had, and the same of two lines that follow each other, or as few more as it takes to tell the texts apart, by which a line put in or moved is told too.

------
----
+ is_in(text: TextLines): bool
+ is_undone_in(text: TextLines): bool
	// text has none of what the edit brought and something of what it took away

## EditsTakenOut

*EditsTakenOut* looks at each file the graph reads again for edits that somebody's save took out of it, and tells the chat of all of them in one message (`edits_taken_out.py`). The file stays as it was saved.

------
----
+ were_read(files: Iterable[Path]): None
+ every_file_told(): None
	// as the graph opens: files saved while no server ran
+ told(): None
	// also every file tools edited that was saved since it was last looked at, once an edit or graph.synch is over

## WriteFailuresTold <<Interface>>

*WriteFailuresTold* is how a node reaches the chat without the graph importing the chat. The session gives the graph its own, which sends each message to the chat that opened the session. A graph no session holds is given one that writes to the log alone.

------
----
+ failed(write: FailedWrite): None

## DrawingMerge

A *DrawingMerge* keeps what a person changed on a drawing by hand through the next draw of it, element by element, by comparing three things: the drawing as a tool last drew it, the file as it is now, and the new draw (`drawing_merge.py`, card 8821c7a75dd6). The draw is made over the file with each element as the tool last drew it, at the place the person gave it, so it changes only what the model changed; then what the person changed is put onto it. An element is compared field by field: its words, each part of its style or colour, its link and what an arrow joins. So a story a tool renames shows its new name in the colour a person gave its box.

Where the person changed a field and the model did not, the person's stays. Where they took an element off, it stays off, with whatever cannot be drawn without it. The words of a box are joined line by line, as a class's box says each member on a line of its own. Where both changed the same thing the person's stays and is told once, naming the element, what the person wrote and what the model says now; the model's is in the text kept as last drawn, so a later draw tells it only when the model changes it again. Where an element stands, and an element only the file holds, are the person's in every draw (*KeptDocument*). A drawing that cannot be read, such as one whose pages an editor packed, is refused, since an element not read would count as one taken off. A drawing git brought, as after another branch is checked out, is joined the same way.

Markdown and code need no text kept for this, since the graph keeps the text of each file it reads.

+ DrawingMerge(format: Format, last_drawn: str, on_disk: str)
------
+ is_by_hand: bool
	// whether the person changed more than where elements stand and what they drew themselves
+ as_last_drawn: str
	// the file with what the person changed as the tool last drew it: what the next draw is made over
----
+ onto(drawn: str, ids: Mapping[str, str]): Merged
	// drawn with what the person changed put onto it, and what both changed, in words; ids gives each renamed element its new id

## DrawingsLastDrawn

*DrawingsLastDrawn* keep the text of each drawing as a tool last drew it, so what a person changed on it since is told from what a tool drew (`drawings_last_drawn.py`). Each is one packed file in `last-drawn`, in the session's folder, out of git, replaced at each write or render of the drawing. It is read only for a draw of a drawing that holds a person's changes, and only while its hash is the one the drawing's *RenderStamp* keeps. A server opening a checkout keeps the text git holds of each drawing it stamps. Where none is kept, as for a drawing with changes git does not hold, a drawing changed by hand is refused until it is rendered again.

------
----
+ keep(drawing: Path, text: bytes): None
+ text_of(drawing: Path): bytes | None
+ let_go(drawing: Path): None

## SavedGraph

What changes: the saved graph records the log position it holds.

+ SavedGraph(overlays: list[str], practices: dict[str, SavedPractice], held_beside: list[str] | None = None, log_position: int = 0)
------
+ log_position: int
	// a saved graph never holds a change past its log position, and never misses one before it

---

# space/session

## SessionGraph

What changes: the *SessionGraph* gives its graph a *WriteFailuresTold* that sends each failed write, a conflict with a hand edit among them, to the session's chat with `chat.send('failure', …)`, which the chat bar and the Story UI's *StoryMapFailures* already show. It no longer saves files, takes outside changes, or falls back to reading files again.

+ SessionGraph(session: Session)
------
----
+ failed(write: FailedWrite): None
	// the message names the change, the format, the file and the error, and asks the chat to fix them and call graph.synch
	-> chat.send(kind, text)
