# ember-04: comments written at the same moment overwrite each other: a comment is lost, or a sent comment reverts to not sent and Send all sends it twice

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Maintain Tickets > Comment On Ticket; Validate Fidelity Outputs On Board > Comment On Report Violation; Review Files In Files App (Send all). No scenario covers two callers at once.
- **Module and class:** `space/session/files/file_comments.py`, `FileComments.add`, `add_about`, `edit`, `remove`, `fix`, `_sent`, `_save`: each reads `file-comments.json`, changes the list, and writes it back whole, with no lock between the read and the write.
- **Severity:** wrong result (a person's comment silently lost; a comment sent to the chat twice).

## Steps

Sandbox server from the build under test (16e09201d), ticket `book-pet-visits`, scripts in `C:\dev\_et\release-2\ember\tools` (`par.py`, `race_send.py`).

Lost comments:
1. Eight MCP connections each call `file-comments.add_about(session=.sessions/book-pet-visits/session.json, subject="ticket runa-<i>", about="x", text="comment <i>")` at the same moment.
2. `file-comments.show`.

Sent twice:
3. Add a comment on `ticket send-r3`; a chat `ember-chat-4` is connected.
4. At the same moment: one connection calls `file-comments.send(anchor="ticket send-r3", chat="ember-chat-4")`, three others call `file-comments.add_about` on other subjects.
5. `file-comments.show`, then `file-comments.send_open(chat="ember-chat-4")`, then `chat.messages`.

## Expected

Every comment added is kept; a comment queued for the chat is kept as sent, so Send all sends only comments not yet sent ("the comments already sent are not sent again", `send_open`).

## Actual

Four runs of step 1 kept 7, 7, 6 and 6 comments of 8, with no error returned to any caller.

In one of five runs of step 4 the sent comment came back `not_sent` though its message was queued, and one of the three adds was lost; Send all then queued it again:

```
r3 sent comment state: not_sent | messages queued: 1 | adds kept: 2 of 3
messages naming ticket send-r3: 2
```

The board, the Files app, and an agent's `file-comments.fix` all write the same session's comments, so a person commenting while the agent sends fixes meets this.

## Tier that should catch it

Heavy: two processes writing one session's comments through the real server, as `tool_calls_heavy_spec.py` does for other tools. Unit specs call one operation at a time.
