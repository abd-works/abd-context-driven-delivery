# space/session/files

The files a session works with, as its pages list, read, show, and comment on them, and the comments a person makes on what the board shows of a ticket (a violation of its report, or the ticket itself), kept beside them; the session's core makes these and mixes *SessionExplorer* into *Session*.

- **Purpose:** List, read, save, show, and comment on the files a session works with, without letting a call reach a file outside the session's roots.
- **Seam (terms):** SessionFiles, FileManager, FileEntry, FileText, PathOutsideRootsError, SessionFile, FileTooLongToShowError, FileComments, Comment, FileComment, SubjectComment, CommentSubject, SessionExplorer
- **Dependencies (one-way):** harness/agent_tools, harness/installation, harness/mcp, harness/chat, harness/graph, harness/markdown, harness/git

## SessionExplorer <!-- id:cl-tngttl -->

Mixed into *Session*: the published graph tools a page browsing the session's files calls, each reading the session's graph itself.

----
+ graph_trees(paths: list[str], node_filter: FilterRequest | None = None, call: ToolCall | None = None): ExplorerTrees
	-> SessionPaths.in_project
	-> Graph.load_files
	-> Graph.explorer_trees
+ graph_branch(node_id: str, paths: list[str]): ExplorerEntry | None
	-> Graph.explorer_branch
+ graph_node_ranges(node_id: str, paths: list[str]): list[Range]
	-> NodeSpans.collect
+ graph_members(): list[NodeSource]
	-> Graph.source_members

## FileManager <!-- id:cl-5emu54 -->

List and read the files under a session's roots, the folders its practices work in, named from its workpath. Moved here from tools/file_manager.

+ FileManager(workpath: Path | str, roots: tuple[Path, ...])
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
---<<creates>>--> Folder
---<<creates>>--> FileText
---<<raises>>--> PathOutsideRootsError
---<<raises>>--> VersionControlPathRefused
---<<raises>>--> FileChangedSinceReadError
---<<annotated with>>--> LanguageAdapter
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> NoSessionLog

## FileEntry <!-- id:cl-zwbr6e -->

One file something declares, such as a fidelity's output, as a path from the project, and whether it is there yet.

+ FileEntry(path: str, exists: bool)
------
+ path: str
+ exists: bool
----

## FileText <!-- id:cl-catv2n -->

The text of one file, with its path from the workpath; no text for a file that is not there, which `exists` tells from a file that is there and empty.

+ FileText(path: str, text: str, version: str, exists: bool = True)
------
+ path: Annotated[str, SourceFile]
+ text: str
+ version: str
+ exists: bool
----

## VersionControlPathRefused : PermissionError <!-- id:cl-3secr1 -->

A read or write aimed inside a repository's .git folder, which holds git's own record: a hook written there runs on the person's next commit; or a delete of a folder holding one, such as a nested repository's.

+ VersionControlPathRefused(path: str, held: str = '')
------
+ path: str
----

## FileChangedSinceReadError : RuntimeError <!-- id:cl-ga86qm -->

A write of a file that is no longer the version its caller read: changed, made or deleted on disk since, so saving would lose that change unseen.

+ FileChangedSinceReadError(path: str, version: str, on_disk: str)
------
+ path: str
+ version: str
+ on_disk: str
----

## FileDeletion <!-- id:cl-ogi0pp -->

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

## ReadOnlyDeleteRefused : PermissionError <!-- id:cl-tgq503 -->

A delete of a read-only file, or of a folder holding one, which Windows would stop half-way on. Nothing is deleted.

+ ReadOnlyDeleteRefused(path: str, read_only: str)
------
+ path: str
----

## FolderPartlyDeleted : OSError <!-- id:cl-36ic6l -->

A folder's delete the file system stopped part of the way after every check passed, such as on a file another program holds open: it says part is gone.

+ FolderPartlyDeleted(path: str, reason: OSError)
------
+ path: str
----

## PathOutsideRootsError : ValueError <!-- id:cl-horid5 -->

A path outside every root of the session, which a page may name but never reach.

+ PathOutsideRootsError(path: str)
------
----

## FileTooLongToShowError : ValueError <!-- id:cl-iq4wty -->

The viewer asked for a file longer than it shows, `VIEWER_SHOWS_LINES` (30,000) lines: drawing it would freeze the page.

+ FileTooLongToShowError(path: str, lines: int, shown: int = VIEWER_SHOWS_LINES)
------
+ path: str
+ lines: int
+ shown: int
----

## FileComments <!-- id:cl-knuqt0 -->

A session's comments, kept in its work folder's `file-comments.json` so they stay when a page reloads, and sent to a chat for the agent to act on. A comment is on lines of a file (the Files app) or on a subject that is not lines of a file (the board's violations and tickets); both kinds are kept, sent, edited and cleared by the same operations, by their anchor. Each change holds `file-comments.json` from its read to its write (`JsonFile.held`), since the board, the Files app and an agent's fix change one session's comments from several processes at once.

+ FileComments(session: Session)
+ load(session: str, call: ToolCall): FileComments
	// tool subject: the comments of the session whose session.json is session
------
+ session_file: str
	// data field
+ << composition >> comments: list[FileComment]
	// data field: every comment on lines of a file, in the order written
+ << composition >> subject_comments: list[SubjectComment]
	// data field: every comment on a subject, such as a violation or a ticket, in the order written
----
+ show(): FileComments
	// every comment of the session, each with its state
+ on(path: str): list[FileComment]
+ about(subject: str): list[SubjectComment]
	// the comments on the subject its anchor names
+ add(path: str, start_line: int, end_line: int, text: str): FileComments
	// a new comment on the same lines replaces the one there
	-> SessionFiles.file
	-> SessionFile.range
+ add_about(subject: str, about: str, text: str): FileComments
	// subject and about are what the subject's owner wrote as its comment_subject (ViolationPrompts, TicketPrompts); a new comment on the same subject replaces the one there
+ edit(anchor: str, text: str): FileComments
	// the edited comment is not sent, so the chat is sent the new words
	---<<raises>>--> FileCommentNotFoundError
+ remove(anchor: str): FileComments
	---<<raises>>--> FileCommentNotFoundError
+ send(anchor: str, chat: str): FileComments
	// queued as a fill in the chat's prompt, naming the session; a chat that is not connected refuses it and the comment stays not sent; a comment on lines its file no longer holds is refused before anything is queued
	-> Chat.mailbox
	---<<raises>>--> ChatNotConnectedError
	---<<raises>>--> FileCommentNoLongerOnItsLinesError
+ fix(path: str, chat: str, rule: str = "", cross_file: bool = False): FileComments
+ send_open(chat: str): FileComments
	// every comment not sent, on files and on subjects alike, in one message
+ clear_processed(): FileComments
	// deletes the comments the chat has worked on

## Comment <!-- id:cl-3xcdog -->

What every comment holds, whatever it is on: its words, and the chat and message it was sent in once it is sent. Its state is read from the chat's message, never kept twice.

+ Comment(text: str, sending: CommentSending | None = None)
+ from_record(record: CommentRecord): FileComment | SubjectComment
	// on a subject when the record names one, else on lines of a file
------
+ text: str
	// data field
+ state: FileCommentState
	// data field: not_sent until a chat queued it; sent until the chat's turn that worked on it ended; processed after
+ anchor: str
	// abstract
+ path: str
	// the file it is on; empty for a comment on no file
+ prompt: str
	// abstract: what the chat reads
+ sent_text: str
----
+ reworded(text: str): FileComment | SubjectComment
	// abstract: the same place, new words, not sent
+ sent_in(sending: CommentSending): FileComment | SubjectComment
	// abstract

## FileComment : Comment <!-- id:cl-13u246 -->

One comment on a range of a file, with the text the range held when it was written, and the whole file's text when it was sent.

+ FileComment(range: Range, text: str, sending: CommentSending | None = None)
------
+ anchor: str
	// data field: such as src/checkout/order.py:L12-L14
+ << composition >> range: Range
	// data field
+ prompt: str
	// the file and lines with the comment, then each line marked >
----
+ found_in(file: FileText): FileComment | None
	// on the lines of the file as it reads now that hold what the comment was written on, moved with them when lines were added or removed above it; none once the file is gone or holds that text nowhere
	-> Range.found_in

## CommentSubject <!-- id:cl-z36lu0 -->

Something a person comments on that is not lines of a file, such as a violation in a validation report or a ticket on the board. The object it names writes it, since only that object knows its own context.

+ CommentSubject(anchor: str, about: str)
------
+ anchor: str
	// data field: such as ticket checkout-flow, or stories-story-map violation verb-noun-format on node-1: Name the story with a verb
+ about: str
	// data field: what the chat is told the subject is, a line at a time
----

## SubjectComment : Comment <!-- id:cl-b61ifd -->

One comment on a subject, with the words that say what the subject is as they read when the comment was written.

+ SubjectComment(subject: CommentSubject, text: str, sending: CommentSending | None = None)
------
+ anchor: str
	// data field: its subject's anchor
+ << composition >> subject: CommentSubject
	// data field
+ prompt: str
	// Comment on {anchor}: {text}, then what the subject is
----
