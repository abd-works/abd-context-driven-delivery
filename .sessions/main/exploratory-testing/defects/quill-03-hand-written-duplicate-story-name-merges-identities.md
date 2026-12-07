# quill-03: Two stories given one name by hand in the markdown are shown with one identity, the second story's identity is lost, and neither story can be edited; the refusal says to show the map, which does not help

- **Charter:** 2, every view agrees with the graph after the first round's fixes (card 5c39ace87301)
- **Tester:** Quill
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain. First-round Scout-5 (same-named stories collapse to one graph node) returns by another route: its fix refuses a *rename* to a name another story has, but a name written by hand in the file still collapses.
- **Module and class:** the Stories graph reading still names a story node by file and name (`stories:Story:.context/story-map.md:Place Order`), so two stories of one name are one node; `GraphStoryMap` (`graph_story_map.py`) then draws both with the first one's identity; `OpenedStoryMap._reads_back` / the duplicate-identity refusal in `opened_story_map.py` gives the copied-identity advice.
- **Severity:** blocks work (both stories are stuck until the person finds and renames one by hand; the identity `st-aaaa08` disappears from what every view shows)

## Steps

Build 16e09201d, own server on 9021 from the build checkout, `CDD_HOME=C:\dev\_et\release-2\quill\cdd_home`, client `C:\dev\_et\release-2\quill\work\call.py`, project `C:\dev\_et\release-2\quill\work\small` (session main, markdown and drawio chosen).

1. The map holds `### (S) Customer --> Place Order <!-- id:st-aaaa03 -->` under sub-epic Place Orders and `### (S) Clerk --> Refund Again <!-- id:st-aaaa08 -->` under sub-epic Pay For Orders.
2. By hand, change the second heading to `### (S) Clerk --> Place Order <!-- id:st-aaaa08 -->` (a person typing a name another sub-epic already uses).
3. `story-map.show {"file":".context/story-map.md"}`.
4. `story.rename {"identity":"st-aaaa08","name":"Refund Card"}`.
5. `story.edit_description {"identity":"st-aaaa03","description":"Desc for place."}`.

## Expected

Each story keeps its own identity in every view, as `StoryMap.show` promises ("every tool names the part it edits by its identity"); or, if two stories of one name in a file cannot be read, show says so by naming the two headings, as the rename refusal does ("another story on .context/story-map.md is called Place Order").

## Actual

- Step 3 answers both stories as `"name": "Place Order", "identity": "st-aaaa03"`, under both sub-epics; no refusal, no warning. `st-aaaa08` is on no part.
- Step 4: `StoryNodeNotFound: no StoryNode 'st-aaaa08' on its story map`.
- Step 5: `StoryMapEditRefused: ... st-aaaa03 is on two parts of .context/story-map.md, Place Order and Place Order: show the map, which gives the copy an identity of its own, and repeat the edit`. Showing the map changes nothing, since the file holds two different identities.

## Tier that should catch it

Unit: `story_map_edits_spec.py` holds Scout-5's example for a rename to a taken name; an example that reads a map whose file already has two stories of one name under different sub-epics, and shows it, would catch it. The graph's node naming (`graph_reading.py` / `story_tree.py`) has no example of two same-named stories in one file.
