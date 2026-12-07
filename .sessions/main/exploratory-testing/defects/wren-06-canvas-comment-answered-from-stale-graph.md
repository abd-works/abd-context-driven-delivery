# wren-06: a comment on a design canvas is answered from a stale graph: after a scenario file is edited on disk, the answer points at a line that no longer holds the step, and the step's new wording is refused until someone refreshes the graph by hand

**Charter:** 8
**Tester:** Wren
**Story:** no scenario covers this. Promise: `render.answer_board_comment` docstring ("the knowledge graph finds the story, scenario, step or example the anchor names, the file that holds it"), `.claude/rules/board-comments.md`; charter 8 aim "a board comment on a canvas answered from a stale graph".
**Module and class:** `cdd_guidance/actions/render/render.py` `Render._canvas_drawn_from` reads through `harness/graph/graph_reads.py` `GraphReads.read_whole`, which reads "a graph that holds [the whole working copy] already ... as it is" and refreshes only when `_stale_because` is set; a file changed on disk outside the server's tools never sets it.
**Severity:** wrong result (the agent is sent to the wrong line, or told the step does not exist).

## Steps

1. Project `C:\dev\_et\release-2\wren\work\full`, sandbox cdd server on 9081, session `main` open for the chat. Canvas `ux/design-canvas/version-1` rendered, its link kept in `versions.json` as `https://claude.ai/design/p/wren-local-only-0001` (recorded locally with `CanvasVersion.publish_at`; nothing published).
2. MCP `render.answer_board_comment {"board": "<link>", "anchor": "When the Customer opens My Paradise"}` -> OK, names `.../display_plans_story.test.md#L22`. Correct.
3. Edit the scenario file on disk, as a person or another tool would: insert 4 lines above the scenario, and reword the step to `*When* the **Customer** opens the plan catalog` (now line 26; line 22 is now inside a `realization` block).
4. Same call with the new wording `When the Customer opens the plan catalog`.
5. Same call with the old wording `When the Customer opens My Paradise` (what the published canvas still shows, so what a comment's anchor carries).
6. MCP `graph.refresh {"paths": ["tests/story_tests/choose-lines/display-plans/display_plans_story.test.md"]}`, then steps 4 and 5 again.

## Expected

The answer reads the files as they are now: step 4 names `#L26`; step 5 names the same step (re-linked by its identity, as *SliceLinks* re-links a reworded step on the UX map), or says plainly the step was reworded since the canvas was published and names where it now is.

## Actual

- Step 4: `AnchorNamesNoStory: The anchor 'When the Customer opens the plan catalog' ... names no story, scenario, step or example on the knowledge graph: refresh the graph with the story files ...`
- Step 5: OK, `Step 'When the Customer opens My Paradise' ... change .../display_plans_story.test.md#L22` - text the file no longer holds, at a line that now holds a realization block. Still so on repeated calls.
- After step 6: step 4 answers `#L26` (correct); step 5 is now refused with `AnchorNamesNoStory`, so a comment left on the published canvas, whose rows still show the old wording, can no longer be answered at all.

## Tier that should catch it

Heavy: a server-level spec that answers a canvas comment, edits the scenario file on disk, and answers again (the existing canvas-comment specs build the graph once and never change a file between calls). The second half (old wording refused after refresh) is a unit gap in `canvas_comment.py`: no example of an anchor whose step was reworded after publishing.
