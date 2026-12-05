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
