# space/session/files

The files a session works with, as its pages list, read, show, and comment on them, and the comments a person makes on what the board shows of a ticket (a violation of its report, or the ticket itself), kept beside them; the session's core makes these and mixes *SessionExplorer* into *Session*.

- **Purpose:** List, read, save, show, and comment on the files a session works with, without letting a call reach a file outside the session's roots.
- **Seam (terms):** SessionFiles, FileManager, FileEntry, FileText, PathOutsideRootsError, FileGeneratedFromGraph, NodeCallout, FileTooLongToShowError, SessionExplorer
- **Dependencies (one-way):** harness/agent_tools, harness/installation, harness/mcp, harness/chat, harness/graph, harness/markdown, harness/git

## SessionExplorer

Mixed into *Session*: the published graph tools a page browsing the session's files calls, each reading the session's graph itself. Each tree and branch it answers carries, on every entry, the violations of the node and of every node under it added up (*ViolationTotals*), so the Knowledge Graph tree shows a broken story on its closed epic. They are the violations the guidance panel's counts count for the session's chosen stages and practices (*GuidanceSelection.violations_counted*), so a practice's root counts what that practice's chip counts: a violation that names no node counts on its practice's root, and an area of the root, such as the Story Map, counts what the entries it shows count (card e187f9643de7).

------
----
+ graph_trees(paths: list[str], node_filter: FilterRequest | None = None, call: ToolCall | None = None): ExplorerTrees
	-> SessionPaths.in_project
	-> Graph.load_files
	-> Graph.explorer_trees
	-> ExplorerTrees.totalled
+ graph_branch(node_id: str, paths: list[str]): ExplorerEntry | None
	-> Graph.explorer_branch
	-> ExplorerEntry.totalled
+ graph_node_ranges(node_id: str, paths: list[str]): list[Range]
	-> NodeSpans.collect
+ graph_members(): list[NodeSource]
	-> Graph.source_members
+ graph_changes_after(position: int): GraphChanges

## GraphChanges

The change log's last position, which a page waits past next, and each node edited after the position the page asked about (session.graph_changes_after), in the order made; a position past the one asked about with no node changed means the log no longer holds those edits, so the page reads its trees whole again.

------
+ position: int
+ changed: list[ChangedNode]
----
+ {static} of(changes: ChangeLog, position: int): GraphChanges

## ChangedNode

One node an edit changed: its practice, the path it had before the edit, and the path it has after it, the same for an edit that left it where it was, another for a rename or a move, none once the edit removed it. A page reads again the entries of its tree those paths sit in.

------
+ practice: str
+ path: str
+ path_after: str | None

## FileManager

List and read the files under a session's roots, the folders its practices work in, named from its workpath. Moved here from tools/file_manager.

+ FileManager(workpath: Path | str, roots: tuple[Path, ...], record: OwnRecord | None = None, listing: WorkingCopyFiles = WORKING_COPY_FILES, browser: SystemFileBrowser | None = None)
------
+ workpath: Path
+ roots: tuple[Path, ...]
----
+ load(call: ToolCall): FileManager
	-> ToolCall.session
+ list(folder: str = ''): Folder
+ read(path: str): FileText
	// never reads a path outside the session's roots; such a path raises PathOutsideRootsError, and one inside a .git folder VersionControlPathRefused
+ write(path: str, text: str, version: str = ''): FileText
	// a file on disk that is no longer the version its read answered raises FileChangedSinceReadError and is left as it is
+ find(pattern: str): list[Path]
+ unfollowed(path: str): Path
	// the path with its folders read through any link but not its last part, so a link names itself, as a delete needs; refused as read refuses
+ reveal(path: str): FolderEntry
+ linked_file(diagram: str, link: str): LinkedFile
+ choose_folder(title: str): str
---<<creates>>--> Folder
---<<creates>>--> FileText
---<<raises>>--> PathOutsideRootsError
---<<raises>>--> VersionControlPathRefused
---<<raises>>--> FileChangedSinceReadError
---<<annotated with>>--> LanguageAdapter
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> NoSessionLog

## SystemFileBrowser

The system's file browser and folder chooser on the machine the cdd server runs on, which is the person's own: Windows Explorer with a file selected, Finder revealing it on a Mac, and elsewhere its folder in the desktop's file manager.

------
----
+ show(path: Path, is_folder: bool): None
+ choose_folder(title: str): str

## FileEntry

One file something declares, such as a fidelity's output, as a path from the project, and whether it is there yet.

+ FileEntry(path: str, exists: bool)
------
+ path: str
+ exists: bool
----

## FileText

The text of one file, with its path from the workpath; no text for a file that is not there, which `exists` tells from a file that is there and empty.

+ FileText(path: str, text: str, version: str, exists: bool = True)
------
+ path: Annotated[str, SourceFile]
+ text: str
+ version: str
+ exists: bool
----

## LinkedFile

The file a link in a diagram names, read beside the diagram: its path from the workpath, the heading its anchor names, and whether it is there to open.

+ LinkedFile(path: str, anchor: str, exists: bool)
------
+ path: str
+ anchor: str
+ exists: bool

## VersionControlPathRefused : PermissionError

A read or write aimed inside a repository's .git folder, which holds git's own record: a hook written there runs on the person's next commit; or a delete of a folder holding one, such as a nested repository's.

+ VersionControlPathRefused(path: str, held: str = '')
------
+ path: str
----

## FileChangedSinceReadError : RuntimeError

A write of a file that is no longer the version its caller read: changed, made or deleted on disk since, so saving would lose that change unseen.

+ FileChangedSinceReadError(path: str, version: str, on_disk: str)
------
+ path: str
+ version: str
+ on_disk: str
----

## FileDeletion

The delete of one file, folder or link a person chose in the Files app's file menu (`session.delete_file`, through SessionFiles): a link is removed and what it points to kept; a folder goes with every file in it only once every path it holds was checked, never through a link, so a refused delete deletes nothing.

+ FileDeletion(path: str, target: Path, record: OwnRecord)
------
----
+ run()
	// refuses a folder holding a .git folder, the session's session.json or a folder holding it, and a read-only file or a folder holding one
---<<raises>>--> VersionControlPathRefused
---<<raises>>--> SessionRecordWriteRefused
---<<raises>>--> ReadOnlyDeleteRefused
---<<raises>>--> FolderPartlyDeleted

## ReadOnlyDeleteRefused : PermissionError

A delete of a read-only file, or of a folder holding one, which Windows would stop half-way on. Nothing is deleted.

+ ReadOnlyDeleteRefused(path: str, read_only: str)
------
+ path: str
----

## FolderPartlyDeleted : OSError

A folder's delete the file system stopped part of the way after every check passed, such as on a file another program holds open: it says part is gone.

+ FolderPartlyDeleted(path: str, reason: OSError)
------
+ path: str
----

## PathOutsideRootsError : ValueError

A path outside every root of the session, which a page may name but never reach.

+ PathOutsideRootsError(path: str)
------
----

## FileNotThere : FileNotFoundError

A path inside the session's roots that names no file or folder, so there is nothing to show in the system's file browser.

## PathOutsideAreasError

A delete of a file none of the session's areas holds, or of a folder holding one: the session works on its areas alone, so what lies outside them is another's work. It names the path and the file in it that is outside them. A session with no areas, and what lies in the session's own folders, never raises it.

------
+ path: str

## FileTooLongToShowError : ValueError

The viewer asked for a file longer than it shows, `VIEWER_SHOWS_LINES` (30,000) lines: drawing it would freeze the page.

+ FileTooLongToShowError(path: str, lines: int, shown: int = VIEWER_SHOWS_LINES)
------
+ path: str
+ lines: int
+ shown: int
----

## FileGeneratedFromGraph

The *FileGeneratedFromGraph* is one file as the session's knowledge graph gives it: what the Content Viewer shows of it. It is renamed from *SessionFile* in Increment 3 (`.context/main-sketch.md`, session/files), with its tool, its generated data and every caller, in one pass. The FileGeneratedFromGraph reads its text through the *FileManager*, and asks the session's *Graph* for the nodes written on its lines, their folds, their edges and their violations.

The FileGeneratedFromGraph draws one *NodeCallout* for each edge from a node written on its lines to a node of any practice, of any kind, so the viewer navigates along the graph's edges and has no callout kinds of its own. It leaves out what the Graph's filter leaves out, and draws violations only while the Graph shows rules.

- **Text and Folds.** The FileGeneratedFromGraph holds the file's text, its folds and the lines changed since the last commit.
- **Callouts.** The FileGeneratedFromGraph draws a NodeCallout for every edge of the nodes on its lines, filtered by the Graph's filter.
- **Violations.** The FileGeneratedFromGraph places the violations of its nodes on their lines, while the Graph shows rules. It adds what a judge found in the file, which no graph rule finds: the findings of the judgment of each fidelity's latest judged validation report, kept beside that report (*JudgedFindings*), each over the innermost class or member holding the line the judge named.

+ FileGeneratedFromGraph(session: Session, path: str)
------
+ path: str
+ << association >> session: Session
+ outline_fold_lines: list[int]
+ sections: list[Fold]

// Text and Folds
+ << composition >> text: FileText
+ folds: list[Fold]
+ changes: list[FileChange]
	-> [WorkingTree](../../../repo/.context/repo-model.md#workingtree).committed_text

// Callouts
+ << composition >> callouts: list[NodeCallout]
	// one for each edge from a node written on this file's lines, any kind, any practice; replaces callouts (FileCallout), steps (StepCallout) and reaches (LinesReached)
	-> [Graph](../../../../harness/graph/.context/graph-model.md#graph).filter
	// a relationship or node type the Graph's filter leaves out draws no callout

// Violations
+ violations: list[FileViolation]
	-> [Graph](../../../../harness/graph/.context/graph-model.md#graph).show_rules
	// none while the Graph's show rules is off

## NodeCallout

The *NodeCallout* is one edge of the knowledge graph, shown in place under the line it is named on. It replaces *FileCallout*, *StepCallout* and the viewer's use of *LinesReached*. The NodeCallout names the edge's kind as a label and holds the node it reaches with that node's lines as its file holds them now, so the Content Viewer draws every edge the same way, and following it is a selection like any other, by its path.

- **Reaching the Node.** The NodeCallout holds the edge, the node it reaches, its lines, and what the edge names that is not there.

+ NodeCallout(line: int, edge: str, node: Node, path: SelectionPath)
------
+ line: int
	// the line the edge is named on, else the first line of the node it leaves from
+ edge: str
	// the edge's kind, such as links, invokes, realizes or shownOn: a label, never a branch in the browser
+ << association >> node: Node
+ text: str
	// the node's lines as its file holds them now
+ missing: str
	// what the edge names that is not there; empty when it reaches a node
+ path: SelectionPath
	// this file's node, the edge, then the node it reaches

Comments on files moved to `space/session/comments` ([comments-model.md](../../comments/.context/comments-model.md)) in Increment 3.
