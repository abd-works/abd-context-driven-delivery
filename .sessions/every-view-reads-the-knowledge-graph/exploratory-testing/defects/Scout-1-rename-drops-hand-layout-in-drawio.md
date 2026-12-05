# Scout-1: Renaming a story or epic through the story map tools throws away where a person placed its cards in story-map.drawio

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain, scenario "An edit is saved in the story map file and rendered to the chosen formats" (the drawio half); render's promise "keeping the layout people gave a drawing already there".
- **Module and class:** `cdd_guidance/practices/stories/model/drawio/nodes.py`, `_KeptPlaces` (`from_text`, `place`): kept places are looked up by draw.io cell id, and the cell id is the slug path of names (`manage-orders/place-orders/follow-order`), not the identity (`cdd_id="st-aaaa05"`) the cell also carries. Saved through `OpenedStoryMap._write_beside`.
- **Severity:** wrong result (hand layout lost silently on every rename or move; nothing in the answer says so)

## Steps

Server on 48101, build 834b670f4, project `C:\dev\_hardening\every-view\story-map-edits\small` (own git repo, session `scout-map`), story map:

```
# (E) Manage Orders <!-- id:ep-aaaa01 -->
## (E) Place Orders <!-- id:ep-aaaa02 -->
### (S) Customer --> Place Order <!-- id:st-aaaa03 -->
### (S) Customer --> Cancel Order <!-- id:st-aaaa04 -->
### (S) Customer --> Track Order <!-- id:st-aaaa05 -->
## (E) Pay For Orders <!-- id:ep-aaaa06 -->
...
```

1. `fidelity-session-output.choose_format {"session":".sessions/scout-map/session.json","practice":"stories","fidelity":"story_map","format":"drawio","is_chosen":true}`
2. `story.rename {"file":".context/story-map.md","identity":"st-aaaa05","name":"Follow Order"}` - writes story-map.drawio; the card sits at x=145 y=345.
3. By hand, move that card in story-map.drawio to x=745 y=845 (the `mxGeometry` of the `UserObject` with `cdd_id="st-aaaa05"`).
4. Control: `story.rename` another story (`st-aaaa08`). The moved card stays at 745/845 - layout is kept.
5. `story.rename {"file":".context/story-map.md","identity":"st-aaaa05","name":"Watch Order"}`
6. Also: `epic.rename {"file":".context/story-map.md","identity":"ep-aaaa02","name":"Take Orders"}` after a hand move.

## Expected

The renamed card keeps the place the person gave it, since the cell carries the same identity (`cdd_id`) before and after; the module context says draw.io and markdown share node identity, and render keeps "the layout people gave a drawing already there".

## Actual

Step 5: the cell is rewritten as `id="manage-orders/place-orders/watch-order" cdd_id="st-aaaa05"` at `x="145" y="345"` - back at the computed layout. Step 6: renaming the sub-epic changes every story cell id under it (`manage-orders/take-orders/follow-order`), so every hand-placed card under the renamed epic jumps back. The same follows for `move_before` into another epic (the path changes). The actor cells (`.../<story>/actor`) are lost the same way.

## Tier that should catch it

Unit: `drawio_round_trip_spec.py` / `drawio_identity_spec.py` can render a map, move a cell in the text, rename the node, and render with `previous`. No example renames a node between two renders with a kept layout, so the lookup by slug id was never exercised against a changed name.

## Triage (Quill, card c91a3eabd081)

- **Status:** confirmed. Reproduced at the unit tier from this file alone: a map with identities drawn, the card of `st-aaaa05` and its actor moved by hand, then the story (or its sub-epic `ep-aaaa02`) renamed and drawn again over that drawing; the card came back at the computed layout.
- **Severity:** wrong result, silent loss of hand layout (major).
- **Cause:** `_KeptPlaces` looked kept places up only by cell id, a path of names, which a rename or a move to another epic changes.
- **Fix:** `_KeptPlaces.follow` learns, by the identity (`cdd_id`) each drawn node carries, which cell of the old drawing each renamed or moved node was; `place` looks a cell up under that old id, and a cell drawn under a renamed node (its stories, actor, estimate, screens) under the old path with the same tail.
- **Test that holds it:** `cdd_guidance/practices/stories/model/drawio/drawio_identity_spec.py`, "a story map drawn again after a node was renamed" (story renamed: card and actor kept; sub-epic renamed: card kept).
