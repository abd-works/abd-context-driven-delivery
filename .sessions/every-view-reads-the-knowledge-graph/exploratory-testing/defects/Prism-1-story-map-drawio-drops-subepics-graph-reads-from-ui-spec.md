# Prism-1: Rendering the story map to its own drawing leaves two sub-epics undrawn, deletes their actor cells, and lists them as "no longer in the source"

- **Charter:** 2, Renders keep what files hold (card 1d2d439aa2d5)
- **Tester:** Prism
- **Story:** Deliver Work With Context Guidance > Produce Formal Artifacts > Render Artifacts Into Other Formats > Render Onto File Already There, scenario outline "Hand what the source no longer holds to the agent to decide" (row `.context/story-map.md` onto `.context/story-map.drawio`); also Take Artifact To Another Format And Back, "Keep the prose a drawing cannot show through a trip to draw.io and back".
- **Module and class:** `cdd_guidance/actions/render/render.py` `Render._render_files` -> `harness/guidance/practice_formats.py` `RenderRequest.from_files` / `PracticeFormats.graph_drawn` (the graph-drawn model of the story map). The graph places the sub-epics See Work On Session Board and Steer Ticket Sessions with their source in `story_tests/.../see-work-on-session-board.story.ui.spec.ts` (and the like), not in `.context/story-map.md`, so the graph-drawn model of `story-map.md` lacks them.
- **Severity:** wrong result (the drawing loses cells silently; the migrate list misleads the agent into deleting live stories)

## Steps

Sandbox server on 48102, build 834b670f4, clone `C:\dev\_hardening\every-view\renders\project` at 834b670f4, main session.

1. `render.render {"guidance":"stories-story-map","format":"drawio","paths":".context/story-map.md"}` (repeat the call until it stops answering "still running").
2. Compare `.context/story-map.drawio` with `git show HEAD:.context/story-map.drawio` cell by cell.
3. For control: `cp .context/story-map.md .context/smcopy.md` and render `.context/smcopy.md` to drawio (a file the graph does not read).
4. `graph.return_nodes {"filter":{"name":"See Work On Session Board"}}`.

## Expected

The markdown holds `## (E) See Work On Session Board` (line 358) and `## (E) Steer Ticket Sessions`, with their `### (E)` sub-epics and `#### (S)` stories. The render draws them as it draws every other sub-epic, and `migrate` lists only what the drawing holds that the markdown does not (render description: "a cell or element only the drawing held stays in it; its result names ... what was kept that way as migrate").

## Actual

- `migrate` holds 33 entries, every one of them a sub-epic or story under See Work On Session Board or Steer Ticket Sessions, such as `move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/open-board 'Open Board'`, each with `may_have_replaced_it: []`. The `decide` text tells the agent these are things "the source ... no longer holds", so an agent following it removes 33 live stories.
- The 26 actor cells of those stories (`.../open-board/actor`, value `Person`, and so on) are deleted from the drawing: 632 actor cells before, 606 after. The cards survive only as leftovers, with their old geometry.
- The control render of the same markdown under another name (`smcopy.drawio`, no graph) draws all 1400 cells, these 26 actors included.
- The graph answers See Work On Session Board with `source.file` `story_tests/move-work-forward-on-session-board/see-work-on-session-board/see-work-on-session-board.story.ui.spec.ts`, and its children include test titles read as stories, such as `the Person resizes the board to 5000 pixels`.

## Tier that should catch it

Heavy: `render_saves_beside_source_heavy_spec.py` renders a small story map whose sub-epics are all written in the markdown only. No test renders a story map in place when a story test in code names one of its sub-epics, which is how the graph comes to place that sub-epic in the code file. A unit spec of `graph_drawn` with a graph holding a sub-epic sourced elsewhere would catch it too.

## Also seen on the way back (Prism, same root)

Rendering `.context/story-map.drawio` back to markdown over `.context/story-map.md` (`render.render {"guidance":"stories-story-map","format":"markdown","paths":".context/story-map.drawio"}`) takes both sub-epics, 134 lines (old lines 358-491), out of their place under Move Work Forward On Session Board and puts them at the end of the file under `## Kept from this file, no longer in the model`, and its `migrate` lists every one of those lines as no longer in the model. One trip through draw.io and back moves two live sub-epics out of the story map; the scenario "Keep the words a story map's drawing cannot hold" says the file comes back "as the person wrote it".

## Triage and fix (Bolt, cards 2fda74a151b7 and 6b4bfbcece20)

- **Status:** confirmed. **Severity:** blocks work (live stories listed for deletion, actor cells dropped). Same root and same fix as Scout-10; the full root cause, fix and test are in `Scout-10-show-deletes-two-epics-from-real-story-map.md`, "Triage and fix".
- In short: the screen spec reader read each nested `test.describe` (a scenario) as a story, and an epic took its place from the first story under it even when only code held that story, so See Work On Session Board and Steer Ticket Sessions were placed in their ui specs and the graph-drawn map of `story-map.md` lacked them. Both are fixed in the Stories reading; the graph-drawn map of this repository now holds every epic the markdown holds.
- The render back to markdown seen on the way back reads the same graph, so it no longer moves the two sub-epics under "Kept from this file". Not re-run end to end here (unit tier only, per the standing rules); heavy `render_saves_beside_source_heavy_spec.py` with a screen spec beside the map is still worth adding.
