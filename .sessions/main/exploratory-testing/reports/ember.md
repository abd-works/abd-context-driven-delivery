# Ember - charter 1: board comments reach the right file and chat

**Build under test:** `main` at `16e09201d` (`C:\dev\abd-context-driven-delivery-hardening\build-under-test`), run read-only through `PYTHONPATH` with the main checkout's venv.
**Sandbox:** `C:\dev\_et\release-2\ember\work` (repo `work/repo`, notes `work/notes.md`), `CDD_HOME=C:\dev\_et\release-2\ember\cdd_home`, cdd server on port 9011 (a `SpecServer` on that home), driver scripts in `C:\dev\_et\release-2\ember\tools` (`drive.py`, `par.py`, `race_send.py`).
**Test data:** a pet clinic repo: a 20-story map, 4 scenario files, ticket `book-pet-visits` moved to Specification and validated on `stories-scenarios` (11 violations and 3 candidates, 14 listed). The scenario files were edited, one renamed, between comments and sends.

## What I tested

All through the sandbox's cdd server, as the board and Files app call it (`file-comments.*`, `ticket.*`, `validate.validate`, `chat.*`, `render.*`):

- A comment on a violation and on a ticket, added, sent, taken by a chat, refused, finished, cleared (main flow works: the message names the rule, the report, the error with its lines, and the session).
- Sending the same comment twice; Send all after a send; an unconnected chat; empty subject and text; a backlog item with no session.
- A violation's lines moved by an edit, then validated again, with comments open on it.
- A file comment on a file then renamed, and on lines then moved.
- Eight callers adding comments at once; a send racing three adds.
- The Files app's Fix all (`file-comments.fix`) after the file's lines moved.
- Whiteboard comments: story map rendered to whiteboard, `record_board`, `answer_board_comment` with each form of the board's address, and after the whiteboard file moved.
- Design canvas comments on explorer rows (a hand-made `versions.json`): steps, steps cut short with an ellipsis, stories with and without scenarios files, scenario labels, address forms.

## Defects found

| File | Card | Severity | Owner |
|---|---|---|---|
| `defects/ember-01-forgotten-message-reads-processed.md` | f064025f4c3c | wrong result | Anvil |
| `defects/ember-02-violation-comment-follows-line-number.md` | d9b196e2ec2e | wrong result | Anvil |
| `defects/ember-03-file-comment-stays-on-old-path-and-lines.md` | e87a7d1100a5 | wrong result | Anvil |
| `defects/ember-04-concurrent-comment-writes-lose-comments.md` | 802f5c6cb87e | wrong result | Anvil |
| `defects/ember-05-board-comment-address-form-not-matched.md` | 6b2a4a5fa1e3 | wrong result | Forge (now Tenon on the queue) |
| `defects/ember-06-canvas-story-row-names-scenarios-file-with-map-rules.md` | 02fdd0ec5c09 | question | Lathe |
| `defects/ember-07-file-view-keeps-first-validate-violations.md` | ab2c5b9729cf | wrong result | Anvil |

The worst:
- **ember-01**: a comment the chat never showed reads "processed" once the chat has had 20 later messages, and Clear processed deletes it. The chat bar's refreshes alone reach 20 quickly, so comments are lost without anyone seeing it.
- **ember-04**: comments written at the same moment overwrite each other. In 4 runs, 1 or 2 of 8 comments were lost each time. In 1 of 5 races, a sent comment went back to "not sent", and Send all then sent it again.
- **ember-02 / ember-03 / ember-07**: every comment and fix is keyed by line number. Once the agent edits the file, comments move onto another violation or line, or onto a file that no longer exists. The Files app then shows each violation twice, and Fix all sends fixes onto blank lines.

## Confusing

- How a comment on a violation is identified is not written down anywhere. The anchor is the rule plus `file:line`, and the `about` text is frozen when the comment is written. Neither is described in the scenarios, which never change the file between the comment and the send.
- The session's `graph.json` ("the session's last validate") was written by the first validate only. Two later validates left it alone.
- The answer to a design canvas comment works at the story map fidelity but names the scenarios file (ember-06).
- When a whiteboard file has been moved, the answer says only "change the file it is drawn from" and hands over no rules. The whiteboard holds its source's text, but not its path. Noted, not reported.

## Not reached

- **The board page itself through Playwright:** right-click Add comment, the comment box, a double-click on Send before the state refreshes, and the Fix button in the report panel. These were tested only at the tool boundary the page calls.
- **Routing to the right chat:** a ticket's `working_chat`, a picked chat, and a chat that switched sessions. `board.chats` lists only real Claude Code processes (`OpenChats`), so fake chats that check in never show as a ticket's chat. In the sandbox, `working_chat` stayed `None` even after a chat ran `sessions.switch` into the ticket.
- `send_open` across several sessions, and the Files app's own comment views.

## Where the risk still is

- Concurrency on every `JsonFile` read-modify-write in `space/session` (comments, and likely `_board.json` and session.json writes made the same way).
- Anything keyed on line numbers while an agent edits: comments, violation subjects, fix prompts, and the saved session graph.
- Chat message forgetting (`KEPT_MESSAGES`) wherever a state is read back from the mailbox, not only comments.
- How a comment gets to a real chat: the ticket's chat against the picked chat, after a server restart, and while the chat is busy. Nobody has exercised this with a real chat in this round.
