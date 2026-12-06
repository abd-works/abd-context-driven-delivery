# ember-01: a comment the chat never showed reads "processed", and Clear processed deletes it, once the chat has 20 later messages

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Move Work Forward On Session Board > Maintain Tickets > Comment On Ticket, scenario "Clear a ticket's comment once the chat has worked on it"; also Validate Fidelity Outputs On Board > Comment On Report Violation, and the Files app's comment states (not sent, sent, processed).
- **Module and class:** `space/session/files/file_comments.py`, `Comment.state` (a message the mailbox no longer holds counts as PROCESSED); with `harness/chat/chat.py`, `ChatMailbox._forget_old_messages`, which forgets TAKEN, SHOWN and FAILED messages as well as DONE ones past `KEPT_MESSAGES` (20).
- **Severity:** wrong result (the person's comment is lost without the chat ever working on it).

## Steps

Sandbox server from the build under test (16e09201d), project with a ticket `book-pet-visits`.

1. A chat `ember-chat-2` checks in (`chat.check_in`).
2. `file-comments.add_about(session=.sessions/book-pet-visits/session.json, subject="ticket book-pet-visits", about=..., text="Split out payments")`, then `file-comments.send(anchor="ticket book-pet-visits", chat="ember-chat-2")`. State: `sent`.
3. The chat takes it at its next check-in, then refuses it: `chat.confirm(message=<id>, is_shown=false, reason="prompt box busy")`. State: `not_sent` (correct).
4. Send the chat 20 more messages (`chat.send kind=refresh`, as the chat bar's refreshes do after each Files app change), the chat checking in after each.
5. `file-comments.show` -> the comment's state is `processed`.
6. `file-comments.clear_processed` -> the comment is deleted.

The same happens to a comment whose message the chat only took (never confirmed shown, never finished): step 3 skipped, it reads `processed` after 20 more messages.

## Expected

A comment stays `not_sent` while its message failed, and `sent` until the chat's turn that worked on it ended (`Comment.state` docstring; Maintain Tickets "Clear a ticket's comment once the chat has worked on it": only comments the chat has worked on are cleared). Clear processed keeps every comment the chat never worked on.

## Actual

```
after refuse [('ticket book-pet-visits', 'not_sent')]
after 20 more [('ticket book-pet-visits', 'processed')]
after clear []
```

`Comment.state` reads a message the mailbox no longer holds as processed ("the chat forgot it once handled"), but the mailbox forgets taken, shown and failed messages too, not only done ones.

## Tier that should catch it

Unit: a `file_comments_spec.py` example with a fake mailbox that forgets a failed or taken message. No spec sends more than `KEPT_MESSAGES` messages after a comment, so none meets the forgetting.
