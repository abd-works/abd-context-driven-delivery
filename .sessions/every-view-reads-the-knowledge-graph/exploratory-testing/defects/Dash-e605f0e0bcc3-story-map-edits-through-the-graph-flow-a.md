# Card e605f0e0bcc3 (Dash): story map edits through the knowledge graph - Flow A

Step 1 of the card: a Story UI rename and remove run for real, and every file each call writes today.

## How it was run

- Through `ProjectToolsets.invoke`, the path the Story UI's server and the cdd server dispatch a tool call by, in a throwaway project (`tempfile.mkdtemp`) with a throwaway CDD_HOME (scratchpad `home`, deleted after). No cdd server was started and nothing was installed: the brief forbids `scripts/install.py` and the shared ports, and the save path under test runs in the server's process either way.
- Project: the fixture `cdd_guidance/practices/stories/model/fixtures/repository-story-map` (story-map.md, thin-slice.md, the chat bar's scenarios file), session `checkout-flow`, story_map fidelity with markdown and drawio chosen.
- Code: hardening/story-map-and-install at 187e7bce2 (Scout-3, -4, -5 and the show guards in). The same run on the base, 834b670f4, is noted where it differs.
- Script: `flow_a.py` in the scratchpad of chat c02a64d3 (not kept in the repository).

## What each call writes today

| Call | Files written | What is wrong |
| --- | --- | --- |
| `story-map.show` story-map.md, first | story-map.md (identity marks only), story-map.drawio (new), thin-slice.md (increment marks), graph.json, session.log | On 834b670f4 the same show rewrote 1128 lines of story-map.md (Scout-10); on the branch, 0 lines beyond marks. |
| `story-map.show` scenarios file, first | the scenarios file (identity marks only) | On 834b670f4 it rewrote 543 lines, dropping the named example tables; on the branch, 0 beyond marks. |
| `story.rename` on story-map.md (Trace Story Through Artifacts) | story-map.md (1 line), story-map.drawio, thin-slice.md (the increment's story line) | The scenarios file, which writes the same story, is not written: it stays `## Story: Trace Story Through Artifacts` (Scout-6). |
| `story-map.show` scenarios file after it | nothing | Shows the map's new name, which the file does not hold. |
| `story.rename` from the scenarios file (Open Kanban Side Panel From Chat Bar) | the scenarios file only | Writes the renamed heading as `# Story:`, one level too high, and also rewrites the stale Trace heading the same way; story-map.md, its drawing and thin-slice.md keep the old name (Scout-6). |
| `story.remove` on story-map.md (Deploy Story UI App With Board State) | story-map.md, story-map.drawio, thin-slice.md | thin-slice.md still lists the removed story, and another story line moves (Scout-7); the scenarios file keeps the removed story's section. |
| `epic.rename` on story-map.md (Integrate Practice Content Editor Apps In Chat Bar) | story-map.md, story-map.drawio | The scenarios file's `# Sub-epic:` heading keeps the old name. |

## What the card changes

Every edit above writes only the file it was opened on, plus the drawing and thin slice rendered from that one file, so a node written in two files (a story on the map and in its scenarios file, a story in an increment) changes in one file only. Under the card, an edit changes the nodes of the knowledge graph, and the save writes every file holding a changed node.

Open question for the person (answered by default unless told otherwise): when a story is removed from the map, its section in the scenarios file holds its scenarios. The default here is to leave a scenarios file's sections alone on a remove from the map and report the story as no longer on the map, since deleting scenarios is not undoable by a later edit.
