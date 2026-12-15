# space/session/comments
*Comments* are what a person writes for an AI chat about anything a pane shows: a node or an edge of the knowledge graph in any practice, the lines of a file no practice reads, or a violation or a ticket. Each comment is kept in the session's work folder until it is sent, and the chat marks it processed once it acts on it.

*NodeComment* is a comment on a node or an edge, kept by the path to it (practice, node, edge, node), never by its lines, so it stays on its node when lines above it move and every pane that shows the node shows it. *LinesComment* is a comment on lines of a file no practice reads, such as a plain document. *SubjectComment* is a comment on a violation in a report or a ticket on the board. Every kind is a *Comment*: it is not sent, then sent, then processed, and its prompt tells the chat what it is on.

- **Purpose:** keep the comments a person writes on any pane for the chat, find them again on what they are about, and send them to the chat.
- **Seam (terms):** Comments, Comment, NodeComment, LinesComment, SubjectComment, the `comments` toolset
- **Dependencies (one-way):** harness/chat (sending), harness/graph (finding a node by its path), space/session/files (a file's text, for a LinesComment's lines)

Sources / context: the Increment 3 sketch, `.context/main-sketch.md` (session/comments), and the stories Comment On Any Window in `.context/story-map.md`. Taken out of `space/session/files` (`file_comments.py`), whose *FileComments* and *FileComment* become *Comments* and *LinesComment*.

## Constraint

A comment on lines of a file a practice reads is a NodeComment on the node written there, never a LinesComment, so a comment follows its node however the file changes. Call the `comments` tools by the comment's path or file; the `file-comments` tools go, with no alias left behind.
