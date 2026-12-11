---
fidelity: [model]
artifact: [ce-domain-model]
format: md
---

# space/session/comments

**Sources / context:** `.context/main-sketch.md` (session/comments), `.context/story-map.md` (Comment On Any Window, Manage Comments And Reviews), `story_tests/interact-with-knowledge-graph-using-ui-components/comment-on-any-window/comment_on_any_window_story.test.md`, `story_tests/interact-with-generated-content-using-guidance-panel/manage-comments-and-reviews/queue-comments-as-cards/`

**Module:** `space/session/comments`

The comments a person writes for an AI chat on anything a pane shows: a node or an edge of the knowledge graph, lines of a file no practice reads, or a subject such as a violation or a ticket. Taken out of `space/session/files` in Increment 3: *FileComments* is renamed *Comments* and *FileComment* *LinesComment*, the `file-comments` tools become `comments` tools, and *NodeComment* is new.

- **Purpose:** keep the comments a person writes on any pane for the chat, find them again on what they are about, and send them to the chat.
- **Seam (terms):** Comments, Comment, LinesComment, NodeComment, SubjectComment, CommentSubject
- **Dependencies (one-way):** harness/chat, harness/graph, space/session/files

## Comments

A session's comments, kept in its work folder's `comments.json` so they stay when a page reloads, and sent to a chat for the agent to act on. A comment is on lines of a file (the Files app) or on a subject that is not lines of a file (the board's violations and tickets); both kinds are kept, sent, edited and cleared by the same operations, by their anchor. Each change holds `comments.json` from its read to its write (`JsonFile.held`), since the board, the Files app and an agent's fix change one session's comments from several processes at once.

+ Comments(session: Session)
+ load(session: str, call: ToolCall): Comments
	// tool subject: the comments of the session whose session.json is session
------
+ session_file: str
	// data field
+ << composition >> comments: list[LinesComment]
	// data field: every comment on lines of a file, in the order written
+ << composition >> node_comments: list[NodeComment]
	// data field: every comment on a node or an edge of the knowledge graph, in the order written
+ << composition >> subject_comments: list[SubjectComment]
	// data field: every comment on a subject, such as a violation or a ticket, in the order written
----
+ show(): Comments
	// every comment of the session, each with its state
+ on(path: str): list[LinesComment | NodeComment]
	// the comments on lines of the file, and the comments on the nodes written on it, each on the node's lines now
+ on_node(path: SelectionPath): list[NodeComment]
	// the comments on a node or an edge, for any pane's node view
+ about(subject: str): list[SubjectComment]
	// the comments on the subject its anchor names
+ add(path: str, start_line: int, end_line: int, text: str): Comments
	// a new comment on the same lines replaces the one there
	-> SessionFiles.file
	-> FileGeneratedFromGraph.range
+ add_on_node(path: SelectionPath, text: str, format: str): Comments
	// a NodeComment on the node or edge the path ends at, made in format, such as markdown, drawio or knowledge graph; a comment made on lines of a file a practice reads is added here, on the node written there, in that file's format
	// a path the graph no longer holds, such as a story another chat removed since the pane drew it, keeps no comment
	---<<raises>>--> NodeCommentNamesNothing
+ add_about(subject: str, about: str, text: str): Comments
	// subject and about are what the subject's owner wrote as its comment_subject (ViolationPrompts, TicketPrompts); a new comment on the same subject replaces the one there
+ edit(anchor: str, text: str): Comments
	// the edited comment is not sent, so the chat is sent the new words
	---<<raises>>--> CommentNotFoundError
+ remove(anchor: str): Comments
	---<<raises>>--> CommentNotFoundError
+ send(anchor: str, chat: str): Comments
	// handed to the chat as work, naming the session: a card titled by the comment on the chat's prompt queue while the queue is on, else a fill in the chat's prompt for the person to send, as before; a chat that is not connected refuses it and the comment stays not sent; a comment on lines its file no longer holds is refused before anything is handed over
	-> [Chat](../../../../harness/chat/.context/chat-model.md#chat).hand_work
	---<<raises>>--> ChatNotConnectedError
	---<<raises>>--> LinesCommentNoLongerOnItsLinesError
+ fix(path: str, chat: str, rule: str = "", cross_file: bool = False): Comments
+ send_open(chat: str): Comments
	// every comment not sent, on files and on subjects alike, in one message
+ clear_processed(): Comments
	// deletes the comments the chat has worked on

## Comment

What every comment holds, whatever it is on: its words, and the chat and message it was sent in once it is sent. Its state is read from the chat's message, never kept twice.

+ Comment(text: str, sending: CommentSending | None = None)
+ from_record(record: CommentRecord): LinesComment | NodeComment | SubjectComment
	// on a subject when the record names one, else on lines of a file
------
+ text: str
	// data field
+ state: FileCommentState
	// data field: not_sent until a chat queued it; sent until the chat's turn that worked on it ended, or for a comment handed over as a card until that card is done; processed after
+ anchor: str
	// abstract
+ path: str
	// the file it is on; empty for a comment on no file
+ prompt: str
	// abstract: what the chat reads
+ title: str
	// what the comment asks, its own words on one line, such as Name whose cart it is; the title of the card it becomes
+ sent_text: str
----
+ reworded(text: str): LinesComment | NodeComment | SubjectComment
	// abstract: the same place, new words, not sent
+ sent_in(sending: CommentSending): LinesComment | NodeComment | SubjectComment
	// abstract

## LinesComment : Comment

One comment on a range of a file, with the text the range held when it was written, and the whole file's text when it was sent.

+ LinesComment(range: Range, text: str, sending: CommentSending | None = None)
------
+ anchor: str
	// data field: such as src/checkout/order.py:L12-L14
+ << composition >> range: Range
	// data field
+ prompt: str
	// the file and lines with the comment, then each line marked >
----
+ found_in(file: FileText): LinesComment | None
	// on the lines of the file as it reads now that hold what the comment was written on, moved with them when lines were added or removed above it; none once the file is gone or holds that text nowhere
	-> Range.found_in

## CommentSubject

Something a person comments on that is not lines of a file, such as a violation in a validation report or a ticket on the board. The object it names writes it, since only that object knows its own context.

+ CommentSubject(anchor: str, about: str)
------
+ anchor: str
	// data field: such as ticket checkout-flow, or stories-story-map violation verb-noun-format on node-1: Name the story with a verb
+ about: str
	// data field: what the chat is told the subject is, a line at a time
----

## SubjectComment : Comment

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

## NodeComment : Comment

The *NodeComment* is a comment on a node or an edge of the knowledge graph, in any practice. It is kept by the path to its node, never by its lines, so it stays on its node when lines above it move, and every pane that shows the node shows it. The NodeComment asks the session's *Graph* for the node its path ends at, as the graph holds it now, and tells the chat the node's details: its practice, its level, its name, its fidelity and the format the comment was made in, with its file and lines.

- **Finding Its Node.** The NodeComment finds its node by its path, and is listed as naming nothing once the graph no longer holds the node.
- **Its Node's Details.** The NodeComment remembers the format it was made in, since a node is written in several formats and only the pane knows which one the person looked at; the rest of the node's details are read from the node as the graph holds it now.

+ NodeComment(path: SelectionPath, text: str, format: str, sending: CommentSending | None = None)
------
+ anchor: str
	// data field: its path, written as practice, then each node and edge
// Finding Its Node
+ path: SelectionPath
	// data field
+ node: Node
	// the node the path ends at, as the graph holds it now
	-> [Graph](../../../../harness/graph/.context/graph-model.md#graph).node
	---<<raises>>--> NodeCommentNamesNothing
// Its Node's Details
+ format: str
	// data field: the format the comment was made in, such as markdown, drawio or knowledge graph
+ prompt: str
	// the comment, then the node's practice, level, name, fidelity and format, its file and lines now, and its path written id:<path>, which the card it becomes is found by on every pane that shows the node

## NodeCommentNamesNothing : LookupError

The path a NodeComment was made on reaches no node the graph holds now, such as a story removed from the map.

+ NodeCommentNamesNothing(path: SelectionPath)
------
+ path: SelectionPath
