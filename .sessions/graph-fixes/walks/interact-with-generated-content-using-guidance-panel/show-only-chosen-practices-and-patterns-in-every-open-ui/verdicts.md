# Filter All UIs By Practice And Pattern > Show Only Chosen Practices And Patterns In Every Open UI

Walked by the AI, 2026-12-19, live app at 6173 (checkout C:\dev\abd-cdd-graph-fixes-live), session graph-fixes, in a tab of its own, starting from the person's choices (Implementation only; Stories, UX and CE on, DDD and BDD off; All files; Rules and Cross-file off; Knowledge Graph Parent, File Explorer and Content Viewer Child, File Explorer on Folders; Cdd tool pattern on). Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-practice-and-pattern/show-only-chosen-practices-and-patterns-in-every-open-ui/show_only_chosen_practices_and_patterns_in_every_open_ui_story.test.md.

A ticket's graph widget and the board header open the guidance page (EditorAppClient.openOn): the widget on the ticket's worktree, where its session is the open one, the header on the board's project. The Kanban board was not running (its app server, port 9778 in ~/.cdd/dev/app-servers.json, answered nothing; the old page on 5173 fails to start the cdd server because C:\Users\jeffa\AppData\Local\Programs\Python\Python312\python.exe is gone, the lead's card 906bb5ffd1b2), so no widget could be pressed: the walk opened the page on the session as the widget opens it, graph-fixes standing for checkout-flow (both work on Stories, UX and Clean Engineering).

| Scenario | Step | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| The graph shows only the practices of what it was opened from (checkout-flow's graph widget) | When the Person opens the knowledge graph from the ticket's graph widget | | not walkable as written | The board is not running; the page was opened on the session as the widget opens it. |
| (same) | Then the graph shows the Stories, UX, Clean Engineering trees | then-graph-fixes-shows-stories-ux-ce-trees.jpg | meets | The Knowledge Graph's roots: stories, ux, clean_engineering. |
| (same) | And it shows no tree of a practice not listed | then-file-explorer-graph-shows-same-three.jpg | meets | No ddd or bdd root; the File Explorer's graph showed the same three. |
| (billing-report's graph widget) | Then Stories, DDD | | not walked | No session of the live project works on Stories and DDD alone; held by the e2e spec on a session of its own. |
| (the board header) | Then every practice's tree | | not walkable | No board running; the story test holds it on the board's own sessions. |
| In every open UI: DDD turned on in the panel | Then both panes show the DDD tree | then-ddd-on-shows-in-both-panes-tree-stays-open.jpg | meets | Knowledge Graph and File Explorer's graph: stories, ddd, ux, clean_engineering; the open tree stayed open. |
| In every open UI: DDD turned off in the panel | Then no pane shows the DDD tree | fails-ddd-off-stays-in-file-explorer-graph.jpg | FAILS, fixed | The Knowledge Graph dropped ddd at once; the File Explorer's graph still showed ddd 25 s later. Cause: the File Explorer's graph shows the page's shared tree whole (FilesGraph.showTrees), and the Knowledge Graph keeps its trees to the practices on in the page (TreesKept, ExplorerTrees.keptTo); turning a practice off reads nothing, so the list kept the tree it last read. Fix: FilesGraph.practicesShown keeps the list's trees to the practices on with the same TreesKept, set from the guidance page (session-files.ts); failing examples first in files-graph.spec.ts. Scenario added through the node tools: "A practice turned off leaves every open pane". Needs the hot deploy to be seen live. |
| Every practice turned off (known check) | What each pane shows | | discrepancy, raised | The File Explorer lists every file (All files: 9767 listed) and the Knowledge Graph says "The session's graph holds no node of the chosen stages, practices and formats in the 9767 files the page lists". Python says no practice chosen means every practice (GuidanceSelection.fidelities, space/session/practices/guidance_selection.py), and the files listed follow it; the pages keep their trees to none (KnowledgeGraphPane splits an empty practicesOn into no practice). The scenarios say nothing of it. Not changed. |

Put back after the walk: Stories, UX and CE on, DDD and BDD off (checked in the panel); File Explorer on Folders. Seen during the walk, not caused by a press of this walk: this tab's Knowledge Graph header turned from Parent to Child while the server's pane layout (pane-layout.show) still names the Knowledge Graph the parent, so another window of the project (the person's) holds the parent; nothing was pressed to change it back.

Also seen: in about two minutes the tab made over 750 calls, nearly all fix-sending/show and windows/since-each (read_network_requests); named for the lead, not this story's.

## E2E spec to match this walk

`show-only-chosen-practices-and-patterns.story.ui_e2e_spec.py` beside the story test opens the page on checkout-flow (FilterPageStack, which now also takes the practices the session works on) as each graph widget opens it, with every file shown, and reads the practice trees the Knowledge Graph and the File Explorer's graph draw; then turns DDD on and off in the panel, as this walk did. Run 2026-12-19: 5 pass, the board header pending (no board in the stack). With the fix taken out, "And the File Explorer's graph shows no DDD tree" fails with (True, True), as the live app did.

The story test `show_only_chosen_practices_and_patterns_in_every_open_ui_story.test.py` holds both scenarios of the .md in one file (6 examples pass, the new scenario pending, naming the page tests that prove it); the old shared and domain files are gone.

## Checked again on the deployed fix (live checkout at bb92180a9), 2026-12-19

| Step | Screenshot | Seen | Verdict |
|---|---|---|---|
| DDD turned on in the panel (Implementation only, Stories, UX and CE on, File Explorer on Graph) | deployed-ddd-on-both-panes.jpg | Both panes drew the ddd tree, about 30 s after the press, the server just restarted (first read after a repin; the Knowledge Graph read its trees whole again, the lead's card 9b39e3b56078) | meets |
| DDD turned off | deployed-ddd-off-leaves-both-panes.jpg | Within 3 s the Knowledge Graph and the File Explorer's graph both draw stories, ux, clean_engineering, no ddd | MEETS: the fix of 5ba5c4e8a works live |

Since then (0759d5474) both panes keep their trees to the practices on through one piece of the base, TreesKept, which reaches the live app at the next install.

## Every practice turned off, and diagram off, on Session files (live checkout at bafe5c964, holding 8ff7a7885), 2026-12-19

Walked by the AI (Refactor robot) on this repository's own files, in a tab of its own, File Explorer in its list view, Session files chosen, from Discovery and Implementation, Stories, UX and CE on, diagram Master, markdown On, code Off.

| Scenario | Step | Screenshot | Seen | Verdict |
|---|---|---|---|---|
| Every practice turned off lists no file of a practice | Given the File Explorer lists Session files, story-map.md among them | | 178 entries, `.context/story-map.md` and its drawing among them | meets |
| Every practice turned off lists no file of a practice | When the Person turns every practice off; Then no file of a practice, story-map.md gone | | Stories, UX and CE pressed off: after 79 s the list showed 4,928 entries, the story map gone and no scenarios file of `story_tests/`; what stayed is what no practice declares, such as `_examples/` and `sandbox/` scenarios files, `.sessions/` notes and 41 example or spec-support `.py` files | meets, very slow (79 s) |
| Every practice turned off lists no file of a practice | And it lists the files no practice declares | | Listed, as above. But `space/guidance_panel/.context/guidance-panel-model.md` is among them while `harness/panes/.context/panes-model.md` is not: the guidance panel's class model is read as a file no practice declares. The same cause keeps its callouts with CE off (Toggle Rules And Violations' walk) | fails in part: guidance-panel-model.md not declared by CE's model fidelity |
| (diagram off leaves a design canvas out, 8ff7a7885) | Given Specification on, Session files list the UX mockup's canvas.json | | Specification on: 505 entries after 249 s, 9 `canvas.json` (harness/.context/ux/design-canvas versions 1 to 6, three under `.sessions/_complete/`) and 42 drawings | meets, very slow (249 s) |
| (diagram off leaves a design canvas out) | When diagram is turned off; Then no canvas.json is listed | diagram-off-session-files-markdown-only.jpg | The first press on diagram made it the master of every stage (it was Master at Discovery and Specification); the second set it off. At 125 s: 408 entries, no `canvas.json`, no drawing, markdown only | meets, very slow |

Put back after the walk: practices on as found, Specification off, diagram Master, markdown On, code Off, All files, File Explorer on Folders, Rules off (checked). The Knowledge Graph tree was read again and scrolled to its top on the stage and practice presses (known, card 9b39e3b56078).

The e2e spec beside the story test now holds "Every practice turned off lists no file of a practice" on checkout-flow, with notes.md written as the file no practice declares; not run.
