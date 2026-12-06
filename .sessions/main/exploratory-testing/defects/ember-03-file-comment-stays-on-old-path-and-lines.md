# ember-03: a file comment stays on its old path and line numbers when the file is renamed or its lines move, and is sent naming a missing file or the wrong lines

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Review Generated Work In File Viewer > Review Files In Files App (Add / Send file comments); no scenario covers a file renamed, deleted, or edited above the comment before it is sent.
- **Module and class:** `space/session/files/file_comments.py`, `FileComment` / `FileComments.send`, `_sent`; `space/session/files/file_range.py`, `Range` (path and line numbers fixed when written, never found again from `selected_text`).
- **Severity:** wrong result.

## Steps

Sandbox server from the build under test (16e09201d); ticket `book-pet-visits`; a connected chat `ember-chat-3`.

Renamed file:
1. `file-comments.add(session=.sessions/book-pet-visits/session.json, path=story_tests/manage-pets/track-health/track_health_story.test.md, start_line=20, end_line=22, text="Say which notes the Vet writes")`.
2. The agent renames the file: `git mv .../track_health_story.test.md .../track_pet_health_story.test.md`.
3. `file-comments.on(path=<new path>)` -> `[]`; `file-comments.on(path=<old path>)` -> the comment.
4. `file-comments.send(anchor="story_tests/manage-pets/track-health/track_health_story.test.md:L20-L22", chat="ember-chat-3")`.

Lines moved:
5. `file-comments.add(path=story_tests/book-pet-visits/find-a-slot/find_a_slot_story.test.md, start_line=20, end_line=21, text="Name the open slots example")` on `*When* stuff happens` / `*Then* it works`.
6. Insert two lines under the file's `# Sub-epic:` heading.
7. `file-comments.on(path=...)`.

## Expected

The comment follows what it was written on (the file under its new name; the lines that still hold its `selected_text`), or the person is told it no longer matches its file before it is sent (Review Files In Files App: a comment is anchored to the lines it is on and goes to the chat "with the selected text and the file's name").

## Actual

Renamed: the comment no longer shows on the renamed file in the Files app, yet Send (and Send all) succeeds and the chat is told to work on a file that does not exist; `sent_text` is stored empty, so "Show Changed File After Comment" has nothing to compare:

```
story_tests/manage-pets/track-health/track_health_story.test.md:20-22: Say which notes the Vet writes
> 20 | #### Scenario: notes
```

Lines moved: the comment stays at `:L20-L21`, which now hold `#### Scenario: no slots` and a blank line, so the Files app marks the wrong lines and the chat is sent line numbers that no longer hold the quoted text:

```
story_tests/book-pet-visits/find-a-slot/find_a_slot_story.test.md:L20-L21 '*When* stuff happens\n*Then* it works'
```

## Tier that should catch it

Unit: `file_comments_spec.py` with the fake session file renamed or edited between add and send. Every spec adds and sends against an unchanged file.
