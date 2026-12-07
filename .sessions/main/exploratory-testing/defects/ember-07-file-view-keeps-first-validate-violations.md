# ember-07: the Files app lists each violation twice once the file's lines move, the second copy at the first validate's old lines, and Fix all sends both to the chat

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Review Generated Work In File Viewer > Review Graph Violations In Files App (a file's broken rules on its lines) and the Files app's Fix all / Fix rule (`file-comments.fix`).
- **Module and class:** `space/session/files/session_file.py`, `SessionFile.violations` / `_own_violations` / `_last_validate`: what the file's own read finds now is merged with the session's saved `graph.json`, and `_unique` keys on (rule, line, end_line, message), so the same violation at an old line stays as a second one. The session's `graph.json` was written by the first validate (02:16:20) and not by the two later validates (02:18:42, 02:18:57), so "the session's last validate" is the first one.
- **Severity:** wrong result (fixes sent twice, half of them on the wrong lines, such as a blank line).

## Steps

Sandbox server from the build under test (16e09201d); ticket `book-pet-visits`.

1. `validate.validate(guidance=[stories-scenarios], session=.sessions/book-pet-visits/session.json)` with `*When* upload` at line 22 of `story_tests/manage-pets/register-pets/register_pets_story.test.md`.
2. Edit the file so `*When* upload` moves to line 23 (one net line added above it); validate again (twice in my run). `ticket.violations` now lists the step's violations at 23 and 24 (correct).
3. `session.file(path=story_tests/manage-pets/register-pets/register_pets_story.test.md, rules=true)`.
4. `file-comments.fix(path=<same>, chat=<a connected chat>)`, then `chat.messages`.

## Expected

The file view lists each broken rule once, on the lines that hold it now; Fix all sends one fix per broken place ("Places on the same lines share one comment", `file-comments.fix`).

## Actual

Step 3 lists 12 violations for 6 broken places; the second set is offset by the line moved, from the first validate:

```
21 24 person-stories-show-the-person-acting      20 23 person-stories-show-the-person-acting
23 23 plain-english-gwt-steps                     22 22 plain-english-gwt-steps   (line 22 is blank)
23 23 when-holds-the-operation                    22 22 when-holds-the-operation
24 24 plain-english-gwt-steps                     23 23 plain-english-gwt-steps   (Then ok's fix now on When upload)
```

Step 4 queued five comments, `L21-L24`, `L23-L23`, `L24-L24`, `L20-L23` and `L22-L22`, in one message: the chat is asked to fix "Step 'upload'" on the blank line 22 as well as on line 23, and "Step 'ok'" on line 23.

## Tier that should catch it

Unit: a `session_file` spec whose saved `graph.json` holds a node at an older line than the file's own read. Heavy: no heavy spec validates, edits, validates again, then reads the file view. Also check why later validates did not write the session's `graph.json`.
