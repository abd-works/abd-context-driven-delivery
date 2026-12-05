# Scout-8: On a story map with a scenarios file beside it, renaming a story alternately is refused ("markdown does not read it back") and saved with the story moved below its sibling

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain, scenario "A story map laid out by hand is saved with every line an edit does not touch" ("changes only that story's heading").
- **Module and class:** `cdd_guidance/practices/stories/model/opened_story_map.py` `OpenedStoryMap._write_own` / `_reads_back` with `NodeLineEdits` (`node_line_edits.py`) and `StoryMapAsRead`; the shown map's story order from `GraphStoryMap` (`graph_story_map.py`, `_with_unplaced` / `_line_written` sorting by lines written in either file is a suspect).
- **Severity:** wrong result (an edit moves a story the person did not touch) and blocks work (the same call refused every other time)

## Steps

Server 48101, build 834b670f4. A snapshot of the project state is kept at `C:\dev\_hardening\every-view\story-map-edits\small-reorder-snapshot` (own git repo, session `scout-map`; HEAD 9a0fd20). It holds `.context/story-map.md` (title and intro line, epic and story descriptions, sub-epics Take Orders and Pay For Orders, one story heading that is a link), `.context/thin-slice.md`, story-map.drawio (drawio chosen), and `story_tests/manage-orders/take-orders/take_orders_story.test.md` holding Submit Order 1 (st-aaaa03) and Withdraw Order (st-aaaa04) with scenarios. Start a server with `chat_folder` set to that folder (or copy it), then repeat:

```
git checkout -- .context
story.rename {"file":".context/story-map.md","identity":"st-aaaa03","name":"Submit Order"}
git diff -- .context/story-map.md
```

## Expected

Each time: only st-aaaa03's heading changes ("changes only that story's heading").

## Actual

The calls alternate, with the graph.json kept or deleted first:

- odd call: `StoryMapEditRefused: save on StoryMap refused: .context/story-map.md would not keep the edit: markdown does not read it back`, nothing written;
- even call: answers success and writes

```
-### (S) Customer --> Submit Order 1 <!-- id:st-aaaa03 -->
+### (S) Customer --> Withdraw Order <!-- id:st-aaaa04 -->
-Place order description.
+### (S) Customer --> Submit Order <!-- id:st-aaaa03 -->
-### (S) Customer --> Withdraw Order <!-- id:st-aaaa04 -->
+Place order description.
```

so Withdraw Order moves above the renamed story. Earlier, in the same project, an unrelated rename (`st-aaaa04` -> Withdraw Placed Order) moved Refund Card Payment above Pay By Card Now in the other sub-epic and dropped the blank line between them; and show once listed that sub-epic's stories in the reverse of the file's order while `graph.return_nodes` gave the right child order.

Not reduced: fresh projects with the same map and a two-story scenarios file (`small4`), with a description added, renamed cleanly every time. The snapshot reproduces it.

## Tier that should catch it

Heavy (`story_map_edits_spec.py`): repeat the same edit after resetting the file and check the diff each time; an edit whose diff touches another node's lines should fail the example. The spec runs each edit once on a clean project.

## Triage and fix (Dash, card e605f0e0bcc3: story map edits go through the knowledge graph)

- **Status:** not reproduced from the snapshot's files (orders map, thin slice and Take Orders scenarios file): three renames back and forth each change only the story's heading. Kept as regression examples, since the save now writes the scenarios file too.
- **Test:** `story_map_edits_spec.py`, context "whose story is renamed again and again, a scenarios file beside its map".
