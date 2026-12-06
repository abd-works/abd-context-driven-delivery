# quill-02: A copied story's new identity is written to the file by show, but every later call keeps answering the old one: the copy cannot be edited, and the refusal says to show the map, which changes nothing until the server restarts

- **Charter:** 2, every view agrees with the graph after the first round's fixes (card 5c39ace87301)
- **Tester:** Quill
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain; `StoryMap.show` "every tool names the part it edits by its identity". First-round Scout-4 (copied identity mark blocks edits) returns: its fix gives the copy an identity in the file, but the server's map does not follow.
- **Module and class:** `cdd_guidance/practices/stories/model/story_map.py` `StoryMap.show` / `give_identities` and the story map the toolset keeps between calls (`StoryMap.load`, `OpenedStoryMap`); `graph.json` on disk does hold the new identity, so the stale copy is in the server's process, not the saved graph.
- **Severity:** blocks work (the copy and its original can no longer be renamed, described or moved; the message sends the person round a loop)

## Steps

Build 16e09201d, own server on 9021 started from the build checkout, `CDD_HOME=C:\dev\_et\release-2\quill\cdd_home`, MCP client `C:\dev\_et\release-2\quill\work\call.py`, project `C:\dev\_et\release-2\quill\work\small` (own git repo, session main, markdown and drawio chosen; story map of 6 stories with identities).

1. By hand, below `### (S) Customer --> Cancel Order By Hand <!-- id:st-aaaa04 -->` add `### (S) Customer --> Cancel Order Copy <!-- id:st-aaaa04 -->`.
2. `story-map.show {"file":".context/story-map.md"}`. The file now reads `Cancel Order Copy <!-- id:st-cmr2wh -->` (good). The answer lists Cancel Order Copy with `"identity": "st-aaaa04"`.
3. `story-map.show` again: still `st-aaaa04` for the copy.
4. `story.rename {"file":".context/story-map.md","identity":"st-cmr2wh","name":"Cancel Part Two"}` -> `StoryNodeNotFound: no StoryNode 'st-cmr2wh' on its story map`.
5. `story.rename {"identity":"st-aaaa04","name":"Cancel Order Again"}` -> `StoryMapEditRefused: st-aaaa04 is on two parts of .context/story-map.md, Cancel Order Again and Cancel Order Copy: show the map, which gives the copy an identity of its own, and repeat the edit`.
6. `graph.refresh {"paths":[".context/story-map.md"]}` -> "The 1 files are held as they are now, so nothing was refreshed."; step 4 fails the same way.
7. `cdd.restart {}`, then `story-map.show`: now the copy is `st-cmr2wh`.

`.sessions/main/graph.json` holds `"identity":"st-cmr2wh"` for Cancel Order Copy from step 2 on.

## Expected

After step 2, show answers the identity it wrote, and an edit by `st-cmr2wh` renames the copy (Scout-4's fix: "show and give_identities give the copy an identity of its own").

## Actual

The file and the saved graph say `st-cmr2wh`; show's answer and every edit go on seeing two `st-aaaa04` until the server restarts. The Story UI, which sends the identity show answered, would edit through `st-aaaa04` and be refused each time with advice that does not help.

## Tier that should catch it

Heavy (`story_map_edits_through_graph_heavy_spec.py`): its Scout-4 example checks the file after show, not a second call on the same server. An example that shows a map with a copied identity, then renames the copy by the identity in the file on the same toolsets, would catch it. Unit tests that build a fresh *StoryMap* per call cannot see state kept between calls.
