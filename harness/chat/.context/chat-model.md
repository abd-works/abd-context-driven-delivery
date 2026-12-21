# harness/chat

*Chat* is a Claude Code chat reached from outside it, so the session board can see which chats are connected and send one a command; *ChatCommand* is a command a chat takes at its check-in, and *ChatMessage* is a command as the board lists it. A chat holds the *Comments* a person wrote for it on any pane, each a *Comment* on a knowledge graph node: a *FileComment* on a text selection, a *SubjectComment* on a subject a pane names by its path.

- **Purpose:** Let the board drive any connected chat — send it a command and follow that command until the chat has shown and finished it — and keep the comments a person writes for that chat until the chat has worked on them, without the chats and the board sharing a process.
- **Seam (terms):** Chats, Chat, ChatCommand, FileToOpen, ChatMessage, ChatMessages, ChatNotConnectedError, ChatMessageMayBeShowing, Comments, Comment, FileComment, SubjectComment, CommentSubject, CommentState; the MCP operations `chats.open`, `chat.every`, `chat.send`, `chat.messages`, `chat.messages_after`, `chat.remove`, `chat.resend`, `chat.check_in`, `chat.confirm`, `chat.finish`, and the comments' operations (`comments.*`, `comment.*`), which step 4 of card a3aaf73b9434 publishes
- **Dependencies (one-way):** harness/agent_tools (*SessionOpening*, which finds the session a chat's folder has open), harness/installation, harness/mcp, harness/guidance (*WorkedSession*, the session a comment's file is read through), harness/graph (*Node*, which every comment is on)

## Chats

The Claude Code chats on this machine, and a new one opened in the Claude app through the opener the chats hold. Listing the chats moves to *Chat* (`Chat.every()`).

+ Chats(folder: Path, opener: ChatOpener, asking: str = "")
------
----
+ load(call: ToolCall | None = None): Chats
+ new_chat(folder: str, prompt: str): NewChat
+ open(folder: str, prompt: str): str
---<<annotated with>>--> LanguageAdapter

## Chat

Reach a Claude Code chat from outside it, send it a command, and keep the comments a person wrote for it. A chat is a folder every process can read: the chat alone writes its state when it checks in, a sender adds one file per command to its waiting folder, and its comments are kept beside them.

- **Listing the Chats.** The Chat lists every chat that checked in lately, from the marks the chats folder keeps, with its name, whether a turn runs, and its folder.
- **Messages.** The Chat puts each message into its *ChatMailbox* and follows it to shown, done or failed.
- **Comments.** The Chat has its *Comments*, the comments a person wrote for it on any pane; the Comments send each one to the Chat's mailbox.

+ Chat(folder: Path)
------
+ id: str
+ name: str
+ is_busy: bool
+ folder: str
+ is_connected: bool

// Listing the Chats
+ {static} every(): list[Chat]
	// from Claude's list of chats: the chats folder's check-in marks, never every chat folder ever made; replaces Chats.list
+ {static} load(chat: str): Chat

// Messages
+ send(kind: CommandKind, text: str): Chat
+ messages(): list[ChatMessage]
+ messages_after(version: int, wait_seconds: float = MESSAGES_WAIT_SECONDS): ChatMessages
+ check_in(is_busy: bool = False, name: str = '', folder: str = ''): list[ChatCommand]
+ confirm(message: str, is_shown: bool, reason: str = ''): Chat
+ finish(message: str): Chat
+ resend(message: str): Chat
+ remove(message: str): Chat

// Comments
+ << composition >> comments: Comments
	// moved here from Session's file_comments; kept in comments.json in own_folder, with no carry-over from the session's file-comments.json
+ own_folder: Path
	// the chat's own folder, where its state, its messages and its comments are kept
---<<loads>>--> ChatPointer
---<<reads and writes its state with>>--> JsonFile
---<<creates>>--> ChatCommand
---<<creates>>--> ChatMessage
---<<raises>>--> ChatNotConnectedError
---<<raises>>--> ChatMessageMayBeShowing
---<<annotated with>>--> LanguageAdapter

## ChatMailbox

The messages sent to one chat, each its own file in the folder of the state it is in: waiting, taken, shown, done or failed. A sender puts a message in and follows it as the chat takes it, shows it and finishes it; its version says what the messages read as, from each file's name, state, modification time and size and whether the chat checks in, so a page waiting on them reads no message whole.

------
+ version: int

## ChatMessages

The latest messages sent to a chat, as a page waiting on them reads them, with the version they read as then: one number that changes whenever a message is sent, moves on, or is removed, or the chat stops or starts checking in. chat.messages_after answers it.

------
+ messages: list[ChatMessage]
+ version: int

## ChatCommand

A command a chat takes at its check-in: the message it came in, and what to do with its text.

+ ChatCommand(message: str, kind: str, text: str)
------
+ message: str
+ kind: str
+ text: str
----

## FileToOpen

A file a chat is asked to show in its chat bar's file viewer, as an open_file message's text names it: its path, the checkout whose Files page opens it, and the session it is read in there. The sender names the checkout and the session the asking call works in, so the file opens there whichever checkout the receiving chat works in (issue 305).

+ FileToOpen(path: str, project: Path | str, session: str)
+ in_session(path: str, session: SessionShowingFiles): FileToOpen
	// the session's name and the root of the checkout it works in
------
+ text: str
	// JSON: path, project, session
----

## ChatMessage : ChatCommand

A message sent to a chat, as the board lists it: when it was sent, where it stands, and why it failed.

+ ChatMessage(message: str, kind: str, text: str, sent_at: float, state: MessageState, reason: str)
------
+ sent_at: float
+ state: MessageState
+ reason: str
----

## ChatNotConnectedError : LookupError

Raised when a command is sent to a chat whose mod has not checked in lately.

+ ChatNotConnectedError(chat: str)
------
----

## ChatMessageMayBeShowing : RuntimeError

Raised when a message the chat took moments ago is resent: the chat may still be showing it, and would show it twice.

+ ChatMessageMayBeShowing(chat: str, message: str)
------
----

## Comments

The *Comments* are the comments a person wrote for one chat, on any pane: lines selected in the Files app, a node of the knowledge graph, a violation in a report. They replace *FileComments*, which kept a session's comments and took the chat on every send; now the Comments belong to their *Chat*, so every send goes to it and no caller names a chat again.

The Comments keep each comment in the chat's own folder, so they stay when a page reloads, and hold that file from its read to its write, since the board, the Files app and an agent's fix change one chat's comments from several processes. They read a comment's file and the graph its node is in through the session the chat's folder has open (*SessionOpening*, as a *WorkedSession*), so harness/chat imports nothing from space.

- **Keeping the Comments.** The Comments list every comment in the order written, find one by its place in that list, and count them. A new comment goes last, in place of one already on the same node or the same lines. A page waits on them with `show_after`, as it waits on a chat's messages, rather than reading them on a timer.
- **Sending Them.** The Comments not sent yet are a Comments of their own; the Comments send them to the chat in one message, and each comment is sent once the chat has it.
- **Clearing the Processed.** The Comments the chat has worked on are a Comments of their own; the Comments delete them, keeping those not sent or still sent.

+ Comments(chat: Chat)
------
+ << association >> chat: Chat

// Keeping the Comments
+ << composition >> every: list[Comment]
	// in the order written; a FileComment on the lines that hold its text now, or where it was written once its file no longer holds it
+ [index: int]: Comment
	// see question 1: the person's model addresses a comment by its place; every caller today addresses it by its anchor
+ count: int
+ at(anchor: str): Comment
	// the comment at anchor (decision 29.1: a comment is addressed by its anchor); refused once none is
	---<<raises>>--> CommentNotFoundError
+ add_on(node: Node | None, text: str, selection: Range | None = None, subject: CommentSubject | None = None): Comment
	// a FileComment on the lines selection names, when given, else a SubjectComment on node, about subject when given (a violation or a ticket); a new comment on the same lines, or the same node and subject, replaces the one there; a selection and a subject together are refused, and so is no node, unless subject is a ticket (decision 37). Named add_on, not add, because the published add takes a path (decision 34) and Python has one operation to a name
	---<<raises>>--> SelectionAndSubjectError
	---<<raises>>--> NodeRequiredError
+ add(practice: str, path: str, text: str, start_line: int = 0, end_line: int = 0, subject: str = "", about: str = ""): Comments
	// the published comments.add (decision 34): finds the node, the innermost node whose lines hold start_line to end_line of the file at path, else the node of practice at path, else none when path is empty, for a ticket's comment; then add_on
	---<<raises>>--> NoNodeOnLinesError
	---<<raises>>--> NoNodeAtPathError
+ version: int
	// kept from FileComments.version: one number that changes whenever a comment is written, edited, removed or moved along by the chat; 0 while there are none
+ show_after(version: int, wait_seconds: float = COMMENTS_WAIT_SECONDS): Comments
	// kept from FileComments.show_after: at once when the comments read other than at version, else as soon as they change, else after wait_seconds unchanged; a page holds one open while a comment is with the chat

// Sending Them
+ not_sent: Comments
	// the comments no chat has been sent yet: what Send all sends
+ send_all(): Comments
	// of not_sent: one message holding every comment's prompt; a chat that is not connected refuses it and the comments stay not sent; a FileComment whose file no longer holds its lines is refused before anything is sent
	-> ChatMailbox.put
	---<<raises>>--> FileCommentNoLongerOnItsLinesError

// Clearing the Processed
+ processed: Comments
	// the comments the chat has worked on: what Clear processed deletes
+ clear(): Comments
	// of processed
---<<reads its session through>>--> SessionOpening
---<<reads files and the graph through>>--> WorkedSession
---<<raises>>--> CommentNotFoundError

Invariants:
- One comment on any one node, and one on any one range of lines: a new one replaces the one there.
- A change holds the chat's comments file from its read to its write, so a change in another process is never written away.

## Comment <<abstract>>

The *Comment* is one comment for the chat, on a knowledge graph *Node*: no comment is made without one, but a comment about a ticket, which is on no node (decision 37). It is today's *Comment*, with *FileComment* and *SubjectComment* under it, and the two stay apart, because one is on a text selection and the other on something a pane names by its path.

The Comment keeps its node by the node's path and asks the graph for the node each time it is read, so it stays on its node when lines above it move, and every pane that shows the node shows it. Its state is never kept on it: the Comment reads it from the message it was sent in, in its chat's mailbox. A Comment starts not sent, is sent once its chat has the message, and is processed once the chat's turn that worked on it has ended; editing its words makes it not sent again, so the chat is sent the new words.

- **Its Node and Words.** The Comment is on its node and says its text; it tells the chat what it is on in its prompt, which each subtype writes.
- **Sending.** The Comment sends itself to its Comments' chat, is edited, and deletes itself from its Comments.

+ Comment(comments: Comments, node: Node | None, text: str)
------
+ << association >> comments: Comments
+ chat_id: str
	// the chat it is written for, its Comments' chat; with its anchor, what a page names it by (comment.send, edit, delete)

// Its Node and Words
+ node: Node | None
	// the knowledge graph node the comment is on, addressed by its path, as the graph holds it now; none for a comment about a ticket
	-> [Node](../../graph/.context/graph-model.md#node).path
+ text: str
+ anchor: str
	// abstract: the path it is addressed by, one comment to each; the node's path for a SubjectComment, the file and lines for a FileComment
+ prompt: str
	// abstract: what the chat reads

// Sending
+ state: CommentState
	// read from the chat, never kept on the comment: NOT_SENT until the chat has its message, SENT until the chat's turn that worked on it ended, then PROCESSED; a message the chat could not show leaves it NOT_SENT
	-> [ChatMailbox](#chatmailbox).message
+ send(): Comment
	// one message holding its prompt and the session it was written in; refused while the chat is not connected, and the comment stays not sent
	-> [ChatMailbox](#chatmailbox).put
	---<<raises>>--> ChatNotConnectedError
+ edit(text: str): Comment
	// kept from FileComments.edit, which the comment box's Save calls: the same node or lines, new words, not sent
+ delete(): Comments

Invariants:
- A comment always has a node, but a SubjectComment about a ticket, which never has one.
- A comment's state is read from its chat's message, never written on the comment.

## FileComment : Comment

The *FileComment* is a comment on a text selection: a range of lines of a file, with the text those lines held when it was written. Its node is the innermost node whose lines hold that range, read from the graph. The FileComment moves with its lines when lines are added or removed above them, and is refused once its file no longer holds that text anywhere. When it is sent, it keeps the whole file's text as it read then, so the Files app shows what the chat changed once the comment is processed.

+ FileComment(comments: Comments, node: Node, text: str, range: Range)
------
+ << composition >> range: Range
+ anchor: str
	// the lines it is on, such as src/checkout/order.py:L12-L14
+ prompt: str
	// the file and lines with the comment, then each line of the range marked >
+ sent_text: str
	// the whole file's text when the comment was sent; empty before
----
+ found_in(file: FileText): FileComment | None
	// on the lines of the file as it reads now that hold what it was written on; none once the file is gone or holds that text nowhere
	-> Range.found_in

## SubjectComment : Comment

The *SubjectComment* is a comment on a node of any practice, as a pane names it by its path. It has its node, and may also have a subject, a violation, which says what the comment is about on that node, as the violation's `node_id` names it, with the practice of the violation's fidelity. A comment about a ticket is the one comment with no node: its subject is the ticket, and its node is left empty, since a ticket is on no node of any practice. The SubjectComment keeps the words that tell the chat what its subject is, as they read when it was written, since only the object that names a subject knows its own context. With no subject, those words are the node's own, made by `CommentSubject.from_node`.

+ SubjectComment(comments: Comments, node: Node | None, text: str, subject: CommentSubject | None = None)
------
+ << composition >> subject: CommentSubject | None
	// a violation or a ticket the comment is about, as it names itself (ReportViolation.comment_subject, Ticket.comment_subject); none for a comment on the node alone
+ anchor: str
	// its subject's anchor when it has one, else its node's path
+ prompt: str
	// Comment on {anchor}: {text}, then what the subject is, or what the node is

## CommentSubject

The *CommentSubject* is what a SubjectComment is about on its node, and the words that tell the chat what it is. The object it names writes it: a violation in a report (*ReportViolation*) or a ticket on the board (*Ticket*), each from its own context; a comment on a node alone gets the node's (`from_node`).

+ CommentSubject(anchor: str, about: str)
------
+ anchor: str
	// such as stories:sell-books/fill-cart/add-book-to-cart, or stories-story-map violation verb-noun-format on node-1
+ about: str
	// what the chat is told the subject is, a line at a time
+ is_ticket: bool
	// whether it names a ticket, the one subject a comment may be about on no node
----
+ {static} of_ticket(name: str, about: str): CommentSubject
	// a ticket's subject, anchored ticket {name}; Ticket.comment_subject makes it
+ {static} from_node(node: Node, written_in: str): CommentSubject
	// its path, and its practice, kind, name and the file it is written in
	-> [Node](../../graph/.context/graph-model.md#node).path

## CommentState

The states a comment can be in, a fixed list of constants. Today's `FileCommentState = Literal["not_sent", "sent", "processed"]` and the module constants `NOT_SENT`, `SENT` and `PROCESSED` in `file_comments.py`, made one class.

------
+ << constant >> NOT_SENT = "not_sent"
+ << constant >> SENT = "sent"
+ << constant >> PROCESSED = "processed"

## CommentNotFoundError : LookupError

Raised when a comment is asked for that the chat's comments no longer hold, such as one deleted on another page. Today's *FileCommentNotFoundError*.

+ CommentNotFoundError(anchor: str)
------
+ anchor: str

## FileCommentNoLongerOnItsLinesError : LookupError

Raised when a FileComment is sent once its file no longer holds the text it was written on, anywhere: sending it would point the chat at lines that say something else.

+ FileCommentNoLongerOnItsLinesError(anchor: str, path: str)
------
+ anchor: str
+ path: str

## NoNodeOnLinesError : LookupError

Raised when a comment is asked for on lines no practice reads a node from, such as plain notes: those lines have no node, and a comment is always on one (decision 29.4).

+ NoNodeOnLinesError(anchor: str)
------
+ anchor: str

## SelectionAndSubjectError : ValueError

Raised when a comment is asked for on a text selection and about a subject at once: a comment is on lines, or about a subject on its node, never both (decision 29.3).

+ SelectionAndSubjectError(anchor: str, subject: str)
------
+ anchor: str
+ subject: str

## NoNodeAtPathError : LookupError

Raised when a comment is asked for on a path no node of the practice is at now, such as a node removed since the pane drew it: a comment on no node would be sent to the chat about nothing.

+ NoNodeAtPathError(practice: str, path: str)
------
+ practice: str
+ path: str

## NodeRequiredError : ValueError

Raised when a comment is asked for on no node and is not about a ticket: every comment but a ticket's is on a node, so the chat is told where to act (decision 37).

+ NodeRequiredError(subject: str)
------
+ subject: str

---

## Where each class comes from

Every class above is an existing class, renamed or moved; *Node* is the graph's own (`harness/graph/graph.py`), referenced and not copied. Callers are counted with grep over `.py`, `.ts` and `.tsx`, leaving out `node_modules`, `.venv`, `.sessions`, the generated `.claude` and `.cursor` installs and the catalog, as files / occurrences, on 2026-12-20 at commit 2600a3176.

| Model class | Comes from | Removed or renamed | Callers (Python, TypeScript) |
|---|---|---|---|
| Chat | `harness/chat/chat.py` *Chat* | `Chats.list` → `Chat.list` (static); `chats.list` tool → `chat.list` | 9 / 32, 7 / 16 |
| | | `Session.file_comments` → `chat.comments` | 19 / 34, 0 |
| Chats | `harness/chat/chat.py` *Chats* | `list` moved to *Chat* | counted above |
| Comments | `space/session/files/file_comments.py` *FileComments*, moved to harness/chat | class renamed | 6 / 30, 10 / 18 |
| | | `file-comments.*` tools → `comments.*` and `comment.*` (step 4) | 8 / 14, 6 / 14 |
| | | `load(session)` → `Chat.load(chat).comments` | the tool subject of every tool above |
| | | `session_file` data field removed: the comments belong to the chat, and a comment's prompt names its session | read by the generated client |
| | | `comments` and `subject_comments` → `every` | `subject_comments` 4 / 10, 11 / 17 |
| | | `not_sent_count` → `not_sent.count` | 3 / 3, 9 / 10 |
| | | `processed_count` → `processed.count` | 2 / 2, 9 / 10 |
| | | `send_open(chat)` → `not_sent.send_all()` | 4 / 5, 2 / 3 |
| | | `clear_processed()` → `processed.clear()` | 3 / 4, 2 / 3 |
| | | `add(path, start_line, end_line, text)` → `add(node, text, selection)` | 1 / 1 (+2 by tool name), 3 / 3 |
| | | `add_about(subject, about, text)` → `add(node, text, subject=...)` | 9 / 16, 3 / 4 |
| | | `add_on_node(practice, path, text)` → `add(node, text)`; its tool finds the node by practice and path | 3 / 5, 3 / 4 |
| | | `send(anchor, chat)` → `comments[i].send()` | 4 / 4, 3 / 3 |
| | | `edit(anchor, text)` → `comments[i].edit(text)` | 0, 4 / 4 |
| | | `remove(anchor)` → `comments[i].delete()` | 0, 3 / 3 |
| | | `show`, `show_after`, `version` kept | `show_after` 1 / 2 + 7 by tool name, 2 / 2 |
| | | `on(path)`, `about(subject)`, `fix(path, chat, rule, cross_file)`: no place in the person's model yet (question 6) | `on` 3 / 3 + 1 tool, `about` 2 / 2 + 1 tool, `fix` 2 / 3, 3 / 4 |
| Comment | *Comment* (abstract) | constructor `Comment(text, sending)` → `Comment(comments, node, text)`; `reworded` → `edit`; `sent_in`, `from_record`, `record` become private; *CommentSending* loses its `chat`, since a comment's chat is its Comments' chat, and stays private | `CommentSending` 1 / 10, 0 |
| FileComment | *FileComment* | constructor gains `comments` and `node` | 2 / 27, 2 / 2 |
| SubjectComment | *SubjectComment* | constructor gains `comments` and `node`; `subject` becomes optional, a violation or a ticket (the person, 2026-12-20) | 2 / 21, 2 / 2 |
| CommentSubject | *CommentSubject* | moves to harness/chat | 4 / 14, 0 |
| CommentState | `FileCommentState` and the constants `NOT_SENT`, `SENT`, `PROCESSED` | one constants class | `FileCommentState` 1 / 3; the constants imported 1 / 1, 4 / 4 |
| CommentNotFoundError | *FileCommentNotFoundError* | renamed | 1 / 2, 0 |
| FileCommentNoLongerOnItsLinesError | the same | moves to harness/chat | 2 / 5, 0 |
| NoNodeAtPathError | the same | moves to harness/chat | 3 / 6, 1 / 2 |
| Range, LineSpan (no card: the FileComment's part) | `space/session/files/file_range.py` | moved to `harness/chat/file_range.py` (commit after a14884533); they import only harness/installation | 4 importers, moved |
| Node | `harness/graph/graph.py` *Node* | none: referenced through its `path` | |
