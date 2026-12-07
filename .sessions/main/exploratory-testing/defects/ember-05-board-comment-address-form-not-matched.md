# ember-05: answer_board_comment finds a whiteboard only by the exact address string recorded, so the same board given as claude.ai/artifact/<id> (or with a trailing slash or query) is answered "not one CDD published"

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Draw Practice Models On Claude Whiteboard (answer a board comment from its whiteboard file); the rule `.claude/rules/board-comments.md`.
- **Module and class:** `cdd_guidance/actions/render/render.py`, `Render._file_published_to` (`Whiteboard.board_of(file) == board`); `BoardAddressRefused.BOARD` itself documents that Claude gives one artifact two addresses, `claude.ai/artifact/{id}` and `claude.ai/code/artifact/{id}`.
- **Severity:** wrong result (the comment's change goes onto the board alone, and the next render undoes it).

## Steps

Sandbox server from the build under test (16e09201d), ticket `book-pet-visits`.

1. `render.render(guidance=[stories-story-map], format=whiteboard, paths=[.context/story-map.md], session=.sessions/book-pet-visits/session.json)` -> `.context/story-map.whiteboard`.
2. `render.record_board(path=.context/story-map.whiteboard, url=https://claude.ai/code/artifact/ember-board-1)`.
3. `render.answer_board_comment(board=...)` with each of:
   - `https://claude.ai/code/artifact/ember-board-1`
   - `https://claude.ai/artifact/ember-board-1`
   - `https://claude.ai/code/artifact/ember-board-1/`
   - `https://claude.ai/code/artifact/ember-board-1?version=3`

## Expected

All four name the same board, so each answer is "The board was published from .context/story-map.whiteboard, which stories-story-map draws. Change .context/story-map.md." with the story map's rules. `record_board` accepts either form as the board's address, so the lookup should match the artifact's id, not the string.

## Actual

Only the exact recorded string is found. The other three fail:

```
BoardNotKept: No whiteboard file or design canvas version under C:\dev\_et\release-2\ember\work\repo keeps the board https://claude.ai/artifact/ember-board-1 as the board it was published to
```

and `board-comments.md` then tells the agent to "answer the comment as an ordinary request", so the person's change is made on the board alone and lost at the next render. The board address a comment arrives with depends on where the person opened the board (claude.ai or Claude Code), not on how it was published.

## Tier that should catch it

Unit: a `render` spec answering a comment with the other address form of a recorded board. Specs record and answer with the same string.

## Also on a design canvas

The same exact match holds for design canvas versions (`harness/design_canvas/versions.py`, `CanvasVersions.published_at`: `published == link`). With `ux/design-canvas/versions.json` = `{"version-1": "https://claude.ai/code/artifact/ember-canvas-1"}`, `answer_board_comment(board=https://claude.ai/code/artifact/ember-canvas-1, anchor="Pick Pet")` names the story and its file, while `board=https://claude.ai/artifact/ember-canvas-1` fails with the same `BoardNotKept`.
