# Scout-6: A story's name across the story map and its scenarios file: renaming it in the scenarios file is always refused, renaming it in the map leaves the scenarios file stale until a show rewrites it, and that show writes the heading as `# Story:` (wrong level)

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Edit Scenario Files Through Story Model ("every other line of chat bar scenarios stays as written") and Save Story Map Edit Through Domain ("The Story UI editor shows an edit the agent made through the tools"). No scenario renames a story that has a scenarios file.
- **Module and class:** `cdd_guidance/practices/stories/model/story_map.py` `StoryMap.show` (gives identities and saves whenever a written part has none - the scenarios file's holder epic "Stories" never has one, so every show of a scenarios file can write it); `OpenedStoryMap._write_formats` / `_reads_back` (`opened_story_map.py`); `GraphStoryMap` (`graph_story_map.py`) showing the merged story node under the story map's name; the scenarios-file markdown writer, which writes the story heading one level too high.
- **Severity:** wrong result (a read call rewrites a file and breaks its heading structure) and blocks work (a story cannot be renamed from its scenarios file)

## Steps

Server 48101, build 834b670f4, fresh project `C:\dev\_hardening\every-view\story-map-edits\small2`, session `s2` (`sessions.switch {"name":"s2","create":true}`). Files:

- `.context/story-map.md`: `## (E) Take Orders <!-- id:ep-bbbb02 -->` holding `### (S) Customer --> Submit Order <!-- id:st-bbbb03 -->`
- `story_tests/manage-orders/take-orders/take_orders_story.test.md`: `# Sub-epic: Take Orders <!-- id:ep-bbbb02 -->`, `## Story: Submit Order <!-- id:st-bbbb03 -->`, one scenario with three steps, all with identities.

1. `story.rename {"file":".context/story-map.md","identity":"st-bbbb03","name":"Place Order"}` - story-map.md changes; the scenarios file still says `## Story: Submit Order`.
2. `story-map.show {"file":"story_tests/manage-orders/take-orders/take_orders_story.test.md"}` - answers the story as Place Order, and **writes the file**: `## Story: Submit Order <!-- id:st-bbbb03 -->` becomes `# Story: Place Order <!-- id:st-bbbb03 -->`.
3. Repeatable: put `## Story: Submit Order` back by hand, commit, call show again - same rewrite. With the names agreeing, show writes nothing.
4. With `## Story: Place Order` restored by hand: `story.rename {"file":"story_tests/manage-orders/take-orders/take_orders_story.test.md","identity":"st-bbbb03","name":"Place New Order"}`.

## Expected

- A rename of a story reaches every Stories file that writes that identity in the same save (or is reported as not reaching it); the Story UI on the scenarios file does not show a name the file does not hold.
- `story-map.show` is a read: it writes a file only to give a part its identity, and then changes only that mark.
- A story heading in a scenarios file stays `## Story:` under `# Sub-epic:`.
- A story renamed from its scenarios file (the Story UI opened on it) is saved.

## Actual

- Step 2 rewrites the heading as `# Story: Place Order` - the story heading now sits at the sub-epic's level, so the file's structure is wrong.
- Step 4: `StoryMapEditRefused: save on StoryMap refused: story_tests/.../take_orders_story.test.md would not keep the edit: markdown does not read it back`, every time - a story cannot be renamed from its scenarios file, and the reason does not say why (the map's name wins on the graph).
- Seen also on project `small`: after these refusals some renames on the story map file itself were refused the same way while a scenarios file was present, and the map was shown with the two stories of a sub-epic in the reverse of the file's order (graph children were in the right order); not reduced to a clean repro.

## Tier that should catch it

Heavy (`story_map_edits_spec.py`, real server): rename a story on the map with a scenarios file beside it, show the scenarios file, and check its text; rename from the scenarios file. The spec's scenarios-file examples never rename a story that the map also holds.
