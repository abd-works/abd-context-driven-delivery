# Scout-3: Two story map edits at once: one is lost while its call answers success (with a torn map), or is refused as "markdown does not read it back"

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain. No scenario covers two edits at once (the Story UI and an agent, or two Story UI tabs, editing the same map).
- **Module and class:** `cdd_guidance/practices/stories/model/opened_story_map.py`, `OpenedStoryMap.save` / `_write_formats` / `_write_own` / `_reads_back`, reached from `StoryNode.load` -> `StoryMap.load` (each call shows, edits and writes the file with no lock and no check that the file is still the text it was read from). The session graph's `current()` also runs from both calls at once (session.log shows the whole graph rebuilt three times in the same second).
- **Severity:** wrong result (an edit reported saved is not in the file)

## Steps

Server 48101, build 834b670f4, project `C:\dev\_hardening\every-view\story-map-edits\small`, session `scout-map` (map with identities, markdown and drawio chosen). Run two calls at the same moment (two MCP clients, background `&` in bash):

```
story.rename          {"file":".context/story-map.md","identity":"st-aaaa03","name":"Submit Order 1"}
story.edit_description {"file":".context/story-map.md","identity":"st-aaaa05","description":"Desc round 1."}
```

Then again with "Submit Order 2" / "Desc round 2.". Also seen with three calls (two renames and an edit_description).

## Expected

Both edits are in story-map.md (and the drawio), or the second is refused with a reason that says another edit changed the file and to try again. A call that answers success has its edit in the file.

## Actual

- Round 1: both calls answered the map (success). The file holds `Submit Order 1`; "Desc round 1." is nowhere in it - the description edit was overwritten by the rename's write.
- Round 2: the rename answered `StoryMapEditRefused: save on StoryMap refused: .context/story-map.md would not keep the edit: markdown does not read it back` - a reason that is false (the markdown reads renames back fine); the description saved.
- Three-call run: the `edit_description` call answered success with a torn map: epic Pay For Orders with no stories, no increments, the old name Cancel Order for a story another call had just renamed, and without its own description; the file did not hold the description either.

## Tier that should catch it

Heavy: `story_map_edits_spec.py` drives a real server in process; an example that fires two edits from two threads and checks both land (or one is refused with a "changed under you" reason). Every example today runs one call at a time.

## Triage (Dash, card c54890a386d5)

- **Confirmed.** Reproduced from the report alone, with the calls interleaved deterministically: a map is shown for one edit, another call saves an `edit_description`, then the first edit saves. The first save answered success and wrote over the other call's description.
- **Severity:** wrong result, data loss (an edit reported saved is not in the file).
- **Cause:** `OpenedStoryMap` read, edited and wrote the file with no lock and no check that the file still held the text the map was shown from. A show running while another call wrote read a half-written map, which gave the torn map and the false "markdown does not read it back" refusal.
- **Fix:** one lock for each map file (`MAP_FILE_EDITS`), held across `shown()` and `save()`, so shows and saves of one file take turns. `shown()` keeps the file's text, and `save()` refuses with "another edit changed <file> since it was shown: show the map again and repeat the edit" when the file no longer holds it.
- **Test:** `cdd_guidance/practices/stories/model/story_map_edits_spec.py`, context "edited by a call shown before another call's edit saved" (unit tier). The two concurrent-threads example the report asks for at the heavy tier was not written, since this round runs the unit tier only. The deterministic interleaving covers the lost edit.
