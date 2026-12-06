# quill-04: An unchanged trip of this repository's story map through draw.io and back moves 51 stories to other parents, shifts 15 actors one story along, drops 30 heading links, and moves an epic heading below its first story

- **Charter:** 2, every view agrees with the graph after the first round's fixes (card 5c39ace87301)
- **Tester:** Quill
- **Story:** Deliver Work With Context Guidance > Produce Formal Artifacts > Take Practice Artifacts To Other Formats And Back > Take Artifact To Another Format And Back: "Keep the words a story map's drawing cannot hold" (story-map.md is as the person wrote it), "Move a story a person dragged under another sub-epic", "Keep the prose a drawing cannot show through a trip to draw.io and back". First-round Prism-2 (links rewritten), Prism-3 (drawing read back) and Quill-1 (actor of a dragged card lost) return together on the real map; on a 6-story map the same trip is clean.
- **Module and class:** `harness/guidance/practice_formats.py` / `StoriesFormats.draws_from_graph` reading the drawing beside its markdown (`_drawn_beside_its_markdown`, the Prism-3 fix), `diagram_story_map.py` `DiagramStoryMap._place_stories` placing each card under the sub-epic its position falls in, and the drawio writer's kept places (`drawio/nodes.py` `_KeptPlaces`) keeping the positions of the drawing already there; `markdown/map_reading.py` `ReplacedOutline` writing over the markdown.
- **Severity:** wrong result (a trip with no edit rewrites 215 lines of the story map: wrong parents, wrong actors, links gone, silently: `migrate: []`)

## Steps

Build 16e09201d, own server on 9021 from the build checkout, `CDD_HOME=C:\dev\_et\release-2\quill\cdd_home`, client `C:\dev\_et\release-2\quill\work\call.py`. Project `C:\dev\_et\release-2\quill\work\self`: a git repo holding a copy of the build's `.context/story-map.md`, `thin-slice.md`, `story-map.drawio`, `story-map.whiteboard`, `config.json` and `story_tests/`, session main, story map shown once (`story-map.show`, which only adds increment marks to thin-slice.md).

1. `render.render {"guidance":"stories-story-map","format":"drawio","paths":".context/story-map.md"}` (repeat while "still running"). Answer: `migrate: []`. The drawing holds the same 767 identities as the markdown, no cell added or removed.
2. Commit, then `render.render {"guidance":"stories-story-map","format":"markdown","paths":".context/story-map.drawio"}`. Answer: `migrate: []`, `unlinked: "Drawn without links: every link comes from the session's knowledge graph, and it holds no node of what was rendered ..."`.
3. `git diff .context/story-map.md` (kept at `C:\dev\_et\release-2\quill\work\evidence-quill-04-real-map-trip.diff`), compared heading by heading by identity.

## Expected

`story-map.md` is as the person wrote it (no edit was made in the drawing).

## Actual

215 lines changed, every node still present, no name changed, but:
- **51 stories under another parent**, e.g. Select Pattern Overlays For Session (`st-ty5z4s`) now above the `## (E) Deliver Work With Overlays` heading, so it reads as a story of the epic before; Comment On Ticket, Add Backlog Item, Split Ticket Into Child Tickets, Expand Parent Ticket, Detach Child Ticket, Reassign Ticket Parent, Place Parent At Leftmost Child Stage moved between sub-epics.
- **15 actors shifted one story along**: `#### (S) Person --> [Open Board](...)` became `#### (S) --> Open Board`; Display Board's Board App became Person; Arrange Board And Details' Person became Board App; and so on down the sub-epic.
- **30 story headings lost their link** to their story test (`[Open Board](../story_tests/.../show_tickets_on_board_story.test.md#story-open-board)` became `Open Board`).
- Story order differs from the file's.

The `unlinked` note says the graph holds no node of what was rendered, though `.context/story-map.md` is a file the graph reads.

## Tier that should catch it

Heavy: `story_map_drawing_rendered_back_heavy_spec.py` checks an unchanged trip on a small map; `format_trip_spec.py` uses fixture maps. Neither trips this repository's own story map with the drawing already beside it (with its hand layout). An example that renders the repository story map snapshot (`fixtures/repository-story-map`) to draw.io and back in a session, with the committed drawing beside it, and asserts the markdown unchanged, would catch it.
