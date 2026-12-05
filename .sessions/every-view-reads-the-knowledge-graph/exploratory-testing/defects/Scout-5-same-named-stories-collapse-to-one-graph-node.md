# Scout-5: Two stories with the same name under different epics collapse into one graph node: the second vanishes from show and the Story UI, and its identity can no longer be edited

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain; module context: "the map the page is sent is read from the knowledge graph ... so an edit ... finds the node the page shows". No scenario covers a rename to a name another story already has.
- **Module and class:** the Stories graph reading names a story node by file and name (`node_id` `stories:Story:.context/story-map.md:Submit Order 1`), not by its epic path or identity (`cdd_guidance/practices/stories/model/graph_reading.py` / `story_tree.py`, recorded by `Story.record`); `GraphStoryMap` then builds the shown map from that one node. `OpenedStoryMap._reads_back` compares only (kind, name) lists, so the rename that causes it passes the check.
- **Severity:** wrong result (a story disappears from the editor and from the graph; tools refuse it as not on the map)

## Steps

Server 48101, build 834b670f4, project `C:\dev\_hardening\every-view\story-map-edits\small`, session `scout-map`. Map: sub-epic Take Orders holds `Submit Order 1 <!-- id:st-aaaa03 -->`; sub-epic Pay For Orders holds `Refund Card Payment <!-- id:st-aaaa08 -->`.

1. `story.rename {"file":".context/story-map.md","identity":"st-aaaa08","name":"Submit Order 1"}` - answers success. story-map.md line 25 now reads `### (S) Customer --> Submit Order 1 <!-- id:st-aaaa08 -->`; the drawio has two cells, cdd_id st-aaaa03 and st-aaaa08.
2. `story-map.show {"file":".context/story-map.md"}`
3. `graph.return_nodes {"filter":{"name":"Submit Order 1"}}`
4. `increment.add_story {"file":".context/story-map.md","identity":"in-j1t13o","story":{"file":".context/story-map.md","identity":"st-aaaa08"}}`

## Expected

Both stories are shown, each with its own identity (they sit under different sub-epics and carry different marks); or the rename is refused because the name is taken. Either way no story silently leaves the map.

## Actual

- Step 2: Pay For Orders lists `Pay By Card Now` and `Submit Order 1` with `"identity": "st-aaaa03"` - the second story is shown carrying the first one's identity; st-aaaa08 appears nowhere.
- Step 3: one node, `stories:Story:.context/story-map.md:Submit Order 1`, identity st-aaaa03.
- Step 4: `StoryNodeNotFound: no StoryNode 'st-aaaa08' on its story map` - the story is in the file but cannot be edited, renamed back, moved or added to an increment through the tools or the Story UI. An edit made in the Story UI on the second card would go to st-aaaa03 (the first story) instead.
- The thin slice, which names stories by name, now cannot tell the two apart either.

## Tier that should catch it

Unit: graph reading of a small map with two same-named stories in two sub-epics (`graph_story_map_spec.py`), checking both nodes and both identities survive. No example repeats a story name across epics.

## Triage (Dash, card f2d7165f7677)

- **Confirmed.** Reproduced from the report in `story_map_edits_spec.py`: renaming the Pay By Card story to the name of a story under another epic answered success, and the shown map then gave both cards one identity. **Severity: wrong result**, as reported.
- **Cause:** the Stories graph reading names a story node by its file and its name (`stories:Story:<file>:<name>`), so two stories of one name in one map file are one node.
- **Fix (hardening/story-map-and-install):** the expected outcome's second branch. `story.rename` and `epic.new_story` now refuse a name another story on the map already has, with `StoryMapEditRefused` saying "another story on <file> is called <name>: the knowledge graph names a story by its file and its name, so two stories of one name would be read as one", and the file is left as it was (`StoryMap.refuse_story_named`, `Story.rename`, `Epic.new_story` in `story_map.py`). Examples: "whose story is renamed to the name of another story on the map" and "given a new story named as another story on the map".
- **Not covered:** two stories of one name that a person writes by hand into the markdown are still read as one node. Giving the story node an id from its identity mark or epic path would close that; it is a change to the graph reading (node ids), left as a follow-up for the coordinator to decide.
