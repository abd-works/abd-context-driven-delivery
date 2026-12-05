# Scout-4: A story heading copied with its identity mark leaves two stories with one identity: show and give_identities keep it, the drawio gets two cells with that identity, and every edit of either is refused as "markdown does not read it back"

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain; `StoryMap.show` docstring: "every tool names the part it edits by its identity". No scenario covers a duplicated identity.
- **Module and class:** `cdd_guidance/practices/stories/model/story_map.py` `StoryMap.show` / `give_identities` (only parts with no identity are given one), `StoryNode.load` -> `part_with(identity)` (finds one of the two), `OpenedStoryMap._reads_back` (`opened_story_map.py`), which raises the misleading reason.
- **Severity:** blocks work (the copied story and its original can no longer be renamed, described or moved through the tools or the Story UI) with a misleading message

## Steps

Server 48101, build 834b670f4, project `C:\dev\_hardening\every-view\story-map-edits\small`, session `scout-map`, markdown and drawio chosen.

1. By hand, in `.context/story-map.md`, copy the line `### (S) Customer --> Follow Order <!-- id:st-aaaa05 -->` and paste it below as `### (S) Customer --> Follow Order Copy <!-- id:st-aaaa05 -->` (a person duplicating a story to split it).
2. `story-map.show {"file":".context/story-map.md"}` - both stories are answered with `"identity": "st-aaaa05"`.
3. `story.rename {"file":".context/story-map.md","identity":"st-aaaa05","name":"Renamed Five"}`
4. `story-map.give_identities {"file":".context/story-map.md"}`
5. `story.rename {"file":".context/story-map.md","identity":"st-aaaa07","name":"Pay By Card"}` (another story) and read story-map.drawio.

## Expected

Show (which gives identities before answering) or give_identities mints a new identity for the copy, as for any part with none, so the original keeps st-aaaa05 and the copy is editable; or the duplicate is reported plainly ("st-aaaa05 is on two headings: lines 17 and 19"). Every format carries one cell per identity.

## Actual

- Step 3: `StoryMapEditRefused: save on StoryMap refused: .context/story-map.md would not keep the edit: markdown does not read it back` - nothing changes, and the reason does not name the duplicate.
- Step 4 answers success and leaves both marks as they are.
- Step 5 saves, and story-map.drawio now holds two cells with `cdd_id="st-aaaa05"` (`follow-order` and `follow-order-copy`), spreading the duplicate into the drawing.

## Tier that should catch it

Unit: the story map's identity spec (`story_links_by_identity_spec.py` / `story_map_spec.py`) can parse a map with a repeated mark and check show/give_identities re-mints it. No example writes the same mark twice.
