# quill-01: After a story renamed in the drawing comes back through render, the next save of the story map moves that story below its sibling, though the edit named another story

- **Charter:** 2, every view agrees with the graph after the first round's fixes (card 5c39ace87301)
- **Tester:** Quill
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain, scenario "A story map laid out by hand is saved with every line an edit does not touch". Close to first-round Scout-8 (rename moves a story below its sibling), here with no scenarios file, after a draw.io trip.
- **Module and class:** `cdd_guidance/practices/stories/model/opened_story_map.py` *OpenedStoryMap* save (`_write_own`, `NodeLineEdits`), with the shown map's story order from `GraphStoryMap` (`graph_story_map.py`) once the graph has read the drawing (`StoriesFormats.draws_from_graph`, `_drawn_beside_its_markdown`, the Prism-3 fix). The drawing's cell order, where the hand-moved card's cell comes before its neighbour's, looks like the order the save takes.
- **Severity:** wrong result (a line the person did not touch moves; repeated edits keep the new order)

## Steps

Build under test 16e09201d, own server `python -m harness.mcp --port 9021` run from the build checkout, `CDD_HOME=C:\dev\_et\release-2\quill\cdd_home`. Script: `C:\dev\_et\release-2\quill\work\repro-order2.sh <folder>` (makes a fresh git project and runs every step through the MCP client `work\call.py`).

1. A story map (`.context/story-map.md`): epic Manage Orders > sub-epic Place Orders with Place Order `st-aaaa03`, Cancel Order `st-aaaa04`, `[Track Order](../docs/track.md)` `st-aaaa05`; sub-epic Pay For Orders with Pay By Card `st-aaaa07`, Refund Card Payment `st-aaaa08`; a `## Scope boundary` section after the map.
2. `fidelity-session-output.choose_format` stories / story_map / drawio chosen.
3. `story.rename {"identity":"st-aaaa05","name":"Follow Order"}` (writes `story-map.drawio`).
4. By hand, move Follow Order's card in the drawing to x=745 y=845.
5. By hand, change the label of Cancel Order's card in the drawing to `Cancel Order By Hand`.
6. `render.render {"guidance":"stories-story-map","format":"markdown","paths":".context/story-map.drawio"}`: the markdown takes the rename, order unchanged (Place, Cancel Order By Hand, Follow, Pay, Refund).
7. `render.render` markdown -> drawio, then drawio -> markdown again: order still unchanged.
8. `story.rename {"identity":"st-aaaa08","name":"Refund Card"}`.

## Expected

Only Refund Card Payment's heading changes (scenario "A story map laid out by hand is saved with every line an edit does not touch").

## Actual

After step 8 the markdown's stories under Place Orders read Place Order, `[Follow Order](../docs/track.md)`, Cancel Order By Hand: Cancel Order By Hand moved below Follow Order. The drawing lists the cells in that order too (Follow Order's cell before Cancel Order By Hand's), though Cancel Order By Hand's card is at x=85 and Follow Order's at x=745.

Without step 5 (no drawing-only rename), the same steps keep the order (`repro-order.sh`). In an earlier run of the same steps by hand, the save that moved it was a rename of Pay By Card, and the thin slice was rewritten correctly.

Also seen on step 7's render to drawio: `migrate` says `manage-orders/place-orders/cancel-order/actor 'Customer', drawn again as manage-orders/pay-for-orders/pay-by-card/actor`, pairing Cancel Order's old actor cell with another sub-epic's story; the drawing in fact draws `cancel-order-by-hand/actor`.

## Tier that should catch it

Unit: `story_map_edits_spec.py` has "a story map laid out by hand is saved with every line an edit does not touch", but no example renames a card in the drawing, renders it back, and then saves a different story from markdown; `stories_formats_spec.py` covers the render back but not a later save. A heavy example in `story_map_drawing_rendered_back_heavy_spec.py` that saves after the render and compares every other line would catch it.
