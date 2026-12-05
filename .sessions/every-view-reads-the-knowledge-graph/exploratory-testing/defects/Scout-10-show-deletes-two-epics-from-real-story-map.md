# Scout-10: story-map.show on this repository's own .context/story-map.md deletes two whole epics (33 headings, 134 lines) from the file

- **Charter:** 1, Story map edits (card 3791cf4f28ab)
- **Tester:** Scout
- **Story:** Move Work Forward From Chat Bar > Edit Story Map Files In Story UI > Save Story Map Edit Through Domain, scenario "A story map laid out by hand is saved with every line an edit does not touch"; and Deploy Story UI App With Board State (the Story UI opens a map with `story-map.show` / `open_in_session` and reads it every two seconds). Likely the same root as Prism-1 (the graph places the sub-epics See Work On Session Board and Steer Ticket Sessions with their source in `story_tests/.../*.story.ui.spec.ts`, not in story-map.md).
- **Module and class:** `cdd_guidance/practices/stories/model/story_map.py` `StoryMap.show` -> `give_identities` (a written part with no identity makes show save) -> `OpenedStoryMap.save` / `_write_own` (`opened_story_map.py`), writing the map `GraphStoryMap` built from the graph, which lacks those two epics. The read-back check (`_reads_back`) compares the graph-drawn map with the graph read again, both without the epics, so it passes.
- **Severity:** blocks work - data loss: opening the Story UI on this repository's story map (the page shows it with this call) deletes two epics, their sub-epics, 31 stories and every description under them, silently.

## Steps

Server 48101, build 834b670f4 run from the clone; clone `C:\dev\_hardening\every-view\story-map-edits\project` at 834b670f4, clean working tree, session `main` (as cloned), CDD_HOME the sandbox's.

1. `story-map.show {"file":".context/story-map.md"}` with `chat_folder` = the clone. It answers "still running after 10 seconds" for 20+ minutes (first whole-graph read: `graph rebuilt the whole graph: no graph is saved yet` logged 11.5 minutes after the call).
2. `git -C <clone> diff --stat` while it is still running.

## Expected

A show is a read: at most it adds identity marks to headings that have none, every other line staying as written; certainly no epic leaves the file.

## Actual

```
 .context/story-map.md | 134 --------------------------------------------------
@@ -355,140 +355,6 @@
-## (E) See Work On Session Board <!-- id:ep-my6vxg -->
-### (E) [Show Tickets On Board](...) <!-- id:ep-p8mhur -->
-#### (S) Person --> [Open Board](...) <!-- id:st-tq270i -->
 ...
-## (E) Steer Ticket Sessions <!-- id:ep-2bulr7 -->
 ...
-#### (S) Board App --> [Display Latest Handoff](...) <!-- id:st-oxjw2f -->
```

33 headings and their descriptions removed, nothing added. The full diff is kept at `C:\dev\_hardening\every-view\story-map-edits\real-map-show-deletion.diff`. Nothing in an answer says the file was written.

## Tier that should catch it

Heavy: `story_map_edits_spec.py` shows a snapshot of this repository's story map, but the snapshot (`fixtures/repository-story-map`) was taken before these epics' sub-epics got story UI spec files, and the fixture project holds no `*.story.ui.spec.ts`; an example that shows the map with such a spec file beside it and checks the text is unchanged (apart from identity marks) would catch it. Also worth a guard in `_write_own`: refuse a save whose diff removes nodes the edit did not remove.

## Triage and fix (Bolt, cards 6b4bfbcece20 and 2fda74a151b7)

- **Status:** confirmed. **Severity:** blocks work (silent data loss). Same root as Prism-1.
- **Reproduced** at unit tier on this repository's own `.context/story-map.md` with only `story_tests/move-work-forward-on-session-board/see-work-on-session-board/see-work-on-session-board.story.ui.spec.ts` beside it: the SubEpic node See Work On Session Board was placed in the spec file, and `GraphStoryMap` drew the map without it.
- **Root cause, two parts, both in the Stories reading** (not `PracticeNodes.add`, as first guessed: the node is added once, already placed in the spec):
  1. `ScreenSpecFile._stories` read every `test.describe` as a story, the nested ones too. The board's screen specs write describe(story) > describe(scenario) > test(step), so each scenario became a story the map does not hold. `ProjectStoryFiles._take_stories_only_code_holds` put those stories directly under the sub-epic whose folder holds the spec.
  2. `Epic.record` places an epic on the line that names it in the first file of any story under it (`_first_story_file`), and a story only code holds comes first when it sits directly under an epic with sub-epics. So the epic moved into the spec or story test, and every view of the map, which keeps only what the map writes, dropped it and all under it. Steer Ticket Sessions moved by part 2 alone (a story of its ui spec the map does not hold).
- **Fix:** `cdd_guidance/practices/stories/model/screen_spec_file.py`: only a top-level describe is a story; a describe nested in it is one of its scenarios, a step for each of its tests (keyword from the test name's first word). `cdd_guidance/practices/stories/model/story_map.py` `Epic._first_story_file`: a story the story map holds is taken before one marked `NOT_ON_STORY_MAP`.
- **Test:** `cdd_guidance/practices/stories/model/graph_story_map_spec.py`, "a story map shown from the knowledge graph, with a screen spec in a sub-epic's folder" (red before: Sell Books and Take Orders dropped from the drawn map, the scenarios read as stories, both epics placed in the code files).
- **Checked on the real repository:** the map with all 185 story files beside it now draws all 135 epics and sub-epics the map holds (four were missing before: Steer Ticket Sessions and its three sub-epics; See Work On Session Board too with its spec alone).
- **Not done here, left to Dash (opened_story_map.py, his file):** the two guards, "a show never writes the map" and "a save never drops headings the graph did not read" (`_write_own` / `_reads_back`).
- **Seen, not part of this defect:** a story only code holds whose folders name an epic path the map lacks still gets a separate epic object of the map epic's name (`_epic_along`), e.g. Browse Ticket Folder under Move Work Forward On Session Board; the map's own node stays on the map, nothing is dropped.

## Save-path guards (Dash, card 6b4bfbcece20; the graph's placement fix is Bolt's)

- **Show writes identity marks only.** Showing a map gives its parts identities through `OpenedStoryMap.save_identities`. A save that would change any other line of the file is refused, and show then shows the map as it is.
- **A save never drops unread headings.** A save that would drop epic, sub-epic or story headings the file holds, beyond those the edit removed, is refused as "saving would drop N epic and story headings <file> holds that the knowledge graph did not read".
- **Found on the way, the same kind of loss:** showing a scenarios file deleted every row of its named-example tables (`## Examples`). The graph keeps those rows under the scenarios that use them, so the shown map held none. `StoryMapAsRead` now keeps the rows a map or epic declares when the edited map holds none. The old example missed it because it took the file's text after the first show.
- **Tests:** `cdd_guidance/practices/stories/model/story_map_edits_spec.py`, contexts "holding an epic the knowledge graph did not read" (shown, and edited) and "whose scenario file declares named example tables, shown for the first time".
