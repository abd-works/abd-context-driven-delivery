# Scout-7: Removing a story from the story map leaves it listed in its increment in thin-slice.md (moved to the end of the list), while show no longer lists it

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Edit Descriptions And Increments On Story Map, scenario "Increments are edited through the story map and kept in its thin slice" ("every other line of this repository's thin slice stays as written" - the increment's list should say what the map's increments say).
- **Module and class:** `cdd_guidance/practices/stories/model/story_map.py` `StoryNode.remove` / `_leave` (takes the story off its epic only, not off `Increment.stories`); `OpenedStoryMap._write_formats` -> `edited.slicing.write(edited.increments)` (the thin slice writer keeps the line it does not recognise, at the end).
- **Severity:** wrong result (the thin slice names a story the map no longer holds; the file and what the Story UI shows disagree)

## Steps

Server 48101, build 834b670f4, project `C:\dev\_hardening\every-view\story-map-edits\small`, session `scout-map`, story map with `.context/thin-slice.md` beside it.

1. `story-map.new_increment {"file":".context/story-map.md","name":"Polish"}` (got `in-vwbpnu`).
2. `increment.add_story` Polish with `st-aaaa05` (Follow Order), then with `st-aaaa03` (Submit Order 1). Thin slice: `- *Follow Order*`, `- *Submit Order 1*`. (Adding st-aaaa05 twice keeps one line - good.)
3. `story.remove {"file":".context/story-map.md","identity":"st-aaaa05"}`
4. `story-map.show {"file":".context/story-map.md"}` and read thin-slice.md.

## Expected

The story leaves the map, the drawio, and the increment that delivered it; thin-slice.md's Polish lists only Submit Order 1.

## Actual

story-map.md and story-map.drawio lose the story. thin-slice.md still lists it, moved below the other: 

```
-- *Follow Order*
 - *Submit Order 1*
+- *Follow Order*
```

show answers Polish with `['st-aaaa03']` only, so the Story UI and the file disagree, and the Stories rules reading the thin slice will see a story with no node.

## Tier that should catch it

Unit/heavy: `thin_slice_render_spec.py` or `story_map_edits_spec.py` "increments" context: remove a story an increment delivers and read the thin slice. Examples cover add_story and remove_story, not removing the story itself.

## Triage and fix (Dash, card e605f0e0bcc3: story map edits go through the knowledge graph)

- **Status:** confirmed, fixed. Two causes: the removed story stayed in the increment that delivered it, and the lines after the map's last story (the rule and Scope boundary) were read as that story's description, so removing the last story dropped them and the Render write path put them under "Kept from this file".
- **Fix:** `NodeChanges.made_on_increments` takes a removed story off every increment before the thin slice is written; the thin slice is written from the lines it was read with (`FilesWritten.save(as_read=True)`), so a dropped bullet is not put back. `OutlineLines.take_after` (`markdown/map_reading.py`) keeps the document's lines after the last node as the map's own, written after the outline.
- **Tests:** `story_map_edits_spec.py`, context "whose story is removed while an increment delivers it"; heavy `story_map_edits_through_graph_heavy_spec.py`, "removing a story an increment delivers".
