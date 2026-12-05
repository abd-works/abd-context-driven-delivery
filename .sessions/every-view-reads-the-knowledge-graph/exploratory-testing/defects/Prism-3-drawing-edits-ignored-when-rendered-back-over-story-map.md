# Prism-3: A story renamed or dragged to another sub-epic in story-map.drawio is ignored when the drawing is rendered back over story-map.md, and migrate says nothing

- **Charter:** 2, Renders keep what files hold (card 1d2d439aa2d5)
- **Tester:** Prism
- **Story:** Take Practice Artifacts To Other Formats And Back > Take Artifact To Another Format And Back: "Move a story a person dragged under another sub-epic" (Then Cancel Order is under Ship Orders) and "Keep the prose a drawing cannot show through a trip to draw.io and back" (a card the person renamed in the drawing is renamed in the markdown).
- **Module and class:** `cdd_guidance/actions/render/render.py` `Render._render_files` with `RenderedFile.previous`; `harness/guidance/practice_formats.py` `PracticeFormats.graph_drawn` / `RenderRequest.render`, and the Stories markdown adapter writing over the previous `story-map.md`. The same drawing rendered to a new file name (no previous markdown) does take both edits, so the edits are lost where the render merges with the file it writes over (or draws it from the graph's model of `story-map.md`).
- **Severity:** wrong result (a modeller's edits in draw.io are silently thrown away; this is the main use of the trip)

## Steps

Sandbox server 48102, clone at 834b670f4, main session; `.context/story-map.md` and `.context/story-map.drawio` as committed.

Rename:
1. In `.context/story-map.drawio` change the one `label="Call CDD Tool Through MCP"` (cell id `deliver-work-with-context-guidance/invoke-guidance-through-slash-commands/call-cdd-tool-through-mcp`, cdd_id `st-8umkh7`) to `label="Call CDD Tool Over MCP"`.
2. `render.render {"guidance":"stories-story-map","format":"markdown","paths":".context/story-map.drawio"}` (repeat until not "still running").
3. `grep -n "Call CDD Tool" .context/story-map.md`.

Drag:
1. Restore both files. In the drawing set that card's geometry to `x="2255" y="393"`, 60 px right of Describe Existing Artifacts, inside the sub-epic Turn Source Material Into Context.
2. Render the drawing to markdown as above.
3. Control: copy the same drawing to `.context/smdrag.drawio` and render that to markdown (no previous file).

## Expected

`story-map.md` names the story `Call CDD Tool Over MCP` (same `id:st-8umkh7`); after the drag, the story stands under `## (E) Turn Source Material Into Context`. Or, if the render chooses to keep the markdown's version, `migrate` names the drawing's rename or move so the agent can decide.

## Actual

- After the rename: line 102 still reads `### (S) Agent --> [Call CDD Tool Through MCP](...)`. No `migrate` entry mentions it (67 entries, all from Prism-1's sub-epics).
- After the drag: the story is still under Invoke Guidance Through Slash Commands (line 102).
- Control: `smdrag.md` (no previous) puts `### (S) Agent --> Call CDD Tool Through MCP <!-- id:st-8umkh7 -->` under `## (E) Turn Source Material Into Context`, and an earlier control with the rename wrote `Call CDD Tool Over MCP`. So the drawing reads correctly; the edits are lost only when the render writes over the existing markdown.
- `graph.refresh {"paths":[".context/story-map.drawio"]}` followed by the same render changes nothing.

## Tier that should catch it

Heavy: `drawio_round_trip_spec.py` and `markdown_story_map_round_trip_spec.py` run the adapters, not the Render action over a markdown file in a session whose graph has read that markdown. A heavy spec through `render.render` in a session (as `render_saves_beside_source_heavy_spec.py` does) with a renamed and a dragged card would catch it.

## Smaller reproduction (Prism)

A 24-line story map reproduces it in under a second, in a plain folder (`C:\dev\_hardening\every-view\renders\plain`, project header pointed at it; the copy of the original is `C:\dev\_hardening\every-view\renders\plain-sm.orig.md`):

1. `render.render {"guidance":"stories-story-map","format":"drawio","paths":".context/story-map.md"}`.
2. In `.context/story-map.drawio` change `label="Cancel Order"` to `label="Cancel Placed Order"`.
3. `render.render {"guidance":"stories-story-map","format":"markdown","paths":".context/story-map.drawio"}`.

The markdown still reads `### (S) Customer --> Cancel Order <!-- id:st-dddddd -->`, `migrate: []`. A drawing this build renders keeps the whole markdown in the root cell's `cddSourceDocument`; the render back may be taking the headings from that stored document instead of from the cards' labels. The committed big `story-map.drawio` had no stored document and lost the edits all the same, there by writing over the previous markdown.

With the markdown deleted first, the same render writes `Cancel Placed Order`: the stored document is not the cause; the edit is lost where the render merges with the markdown it writes over (`RenderedFile.previous`).

## Triage (Quill, card fff549acdb7c)

- **Status:** confirmed (wrong result, major). Reproduced in an in-process session render (`Render().for_call(ToolCall({}, project))`) on the 24-line map: after renaming Cancel Order in the drawing, the render to markdown writes Cancel Order again, `migrate: []`.
- **Cause:** not the markdown adapter nor `RenderedFile.previous`: `MarkdownStoryMap().render(DrawIOStoryMap().parse(drawing), Written(previous))` takes the rename. The render draws from the session graph (`PracticeFormats.graph_drawn`, Stories' `graph_reads_drawings`), and the graph reads a map from its markdown when the drawing sits beside it (`preferred_maps`), so the model it gives for `story-map.drawio` is the markdown's. A drawing under a new name has no markdown beside it, which is why the control takes both edits. Same cause as Scout-2.
- **Fix:** `StoriesFormats.draws_from_graph` reads a story map drawing with its markdown beside it from the drawing itself (`_drawn_beside_its_markdown`); the markdown it writes over still gives back its prose and the person's links (`ReplacedOutline`).
- **Test that holds it:** `cdd_guidance/practices/stories/story_map_drawing_rendered_back_heavy_spec.py` (renamed card, dragged card, unchanged trip; red before, green after) and `stories_formats_spec.py` "a story map drawing read back in a session".
- **Found on the way (not fixed, minor):** a card dragged after the last story of the map is written after the sections below the map (`## Scope boundary`), since those lines are read as the last story's description; and a card dragged without its actor comes back as `(S) --> Name`.
