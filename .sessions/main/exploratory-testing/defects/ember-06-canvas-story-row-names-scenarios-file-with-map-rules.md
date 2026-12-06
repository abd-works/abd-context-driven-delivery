# ember-06 (question): a design canvas comment on a story row names the story's scenarios file to change, but hands over the story map's rules and never names the story map

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Build Design Canvas Screens / answer a design canvas comment (`.claude/rules/board-comments.md`: "the tool finds what the anchor names, the scenarios file and line that hold it ... and hands over the rules of the fidelity that writes it").
- **Module and class:** `cdd_guidance/actions/render/canvas_comment.py`, `CanvasComment.fidelity` (STORY_MAP for a Story) and `CanvasComment._written_in` (a story's heading in its scenarios file first, the story map's line only for a story with no scenarios file); `Render._canvas_drawn_from` works on the fidelity `fidelity` names.
- **Severity:** question (likely wrong result: a story renamed from the canvas is renamed in one file of two).

## Steps

Sandbox server from the build under test (16e09201d); ticket `book-pet-visits`; a canvas version kept at `ux/design-canvas/versions.json` = `{"version-1": "https://claude.ai/code/artifact/ember-canvas-1"}`.

1. `render.answer_board_comment(board=https://claude.ai/code/artifact/ember-canvas-1, anchor="Book Visit")` (a story row whose story has a scenarios file).
2. Same with `anchor="Calendar"` (a story on the map with no scenarios file).

## Seen

1. `- Story 'Book Visit'; change story_tests/book-pet-visits/book-a-visit/book_a_visit_story.test.md#L10; no screen of the UX map shows it.` followed by the stories-story-map rules (`verb-noun-format`, `child-count-fits-layer`, `story-map-links-to-markdown`, ...). `.context/story-map.md` is not named.
2. `- Story 'Calendar'; change .context/story-map.md#L17` with the same rules.

## Question

For a comment on a story row such as "rename this story", which file should the agent change? As answered, it edits the `## Story:` heading in the scenarios file under the story map's rules, the story map keeps the old name, and the scenarios file then names a story the map does not hold (`scenarios-name-a-story-on-the-map`). Expected, I think: name both the story map's line (the file the handed rules write) and the scenarios heading, or hand the rules of the fidelity whose file is named.

## Tier that should catch it

Unit: a `canvas_comment` spec on a story with a scenarios file, checking the files named against the fidelity worked on.
