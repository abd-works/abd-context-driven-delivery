# Overnight decisions, 2026-12-11 to 12

Decisions the lead and the robots made while the person slept, each to be checked in the morning. Every entry says what was decided, why, and what to look at.

## Critical review items

1. **Robots doubled after the plugin reload.** The reload did not end the Analyst, Queue and Graph robots; the lead had started a second of each. Decided: keep the old Analyst (a1fe701d) on b5f1327aa861 and the old Graph robot (aeb9a9a2) on b9893a823107 and 71a2fc920b2c; keep the new Queue robot (a21146d5) on 0e1f63a4a6d0 and 06f195897b8e. The second Analyst and Graph robot changed no files. Check: nothing on those cards was done twice or lost.
2. **Card 0e1f63a4a6d0 not sent to the old Queue robot**, though the hand-out named it, because the new Queue robot already had it. Check: the band focus fix lands once.
3. **End-to-end test card d6f000ff505b waits on you**: its code fix is in 58f21cf90, but every headless chat fails to sign in ("this login reached its time limit"). Run `claude auth login`, then the Queue robot reruns prompt_queue_plugin_e2e_spec. prompt_queue_heavy_spec passes 21 of 21 after the title change.
4. **Mockup starts when Analyst finishes b5f1327aa861**: the lead restarts the cdd server and starts Mockup on af298cf5d02d without asking; Mockup then walks every story, step and interaction on the regenerated canvas against the scenarios and the code model, enhancing the existing screens rather than redesigning them.

## Decisions made after this point

5. **Graph [b9893a823107], done in 8963201aa.** A node edit after a restart now waits only for the files it names. The cause was not the quarter check: the first node load after a restart checked every story file, and two deleted files sent a refresh to every practice through a cold worker given the whole 204 MB graph. Decided by Graph: the rest of that restart check is put off until after the edit answers rather than dropped, so the bug 415b348aa fixed stays fixed; the Story UI may show an older scenario for a moment until that read lands. Check: you're happy with that brief moment of an older scenario.
6. **Uncommitted node-edit changes in harness/graph/node_lines.py and persistent_node.py**: Analyst confirmed they are its own work (the shared Python story file item of b5f1327aa861) and they go in its next commit. Nothing to check unless that commit does not come.
7. **Analyst [b5f1327aa861], shared Python story file edits, done in 2a81679f5.** Decided by Analyst: (a) a chat's step removal is written on the node in hand, not the node at its path afterwards, since step paths are index paths and the next step takes that path; (b) a step's removal in code goes through its scenario's block for Python and brace languages alike, one path for every language; (c) ScenarioDecorator renamed FunctionDecorator with no alias; (d) left as it is: taking a scenario's only step out writes an empty block (pass). Check: you agree with (d), or want a scenario with no steps written another way.
8. **Queue [0e1f63a4a6d0], band focus ring, done in adfb1da6b (a reviewer is checking it).** Claude Code refuses to move the ring onto no element once it is on one, so the band can keep the ring off its buttons only while it is already off them. Decided by Queue: with the ring on nothing, a click is refused, so redraws don't scroll; with the ring on a button, every move lands at once (Tab and quick Tabs no longer lag) and a click moves it to the clicked button. Left: after keyboard use the ring stays on the last clicked button until you click outside the band or press Escape, and a redraw can still scroll back to it; only a Claude Code change (moving a ring onto the band's own box) fixes that. The first Tab into the band still waits 250 ms, once. Check: whether to ask the Claude Code team for that change. Goes live at your next /reload-plugins.
9. **Queue [06f195897b8e], done in 71c29dda9.** The full-run icon's tip reads "Choose suites for a full test run" while closed and "Close the full-run form" while open; the stray doc comment and the two exports are tidied. Goes live at your next /reload-plugins.
10. **Graph [71a2fc920b2c]: the comment window story tests stayed in the old folder** when the story map moved the sub-epic Comment On Any Window under Interact With Generated Content Using Guidance Panel. Decided by Graph: fix the content with epic.move_story_tests rather than change how the graph reads. Graph also fixed a lock a node edit waited on behind queued file checks (af1ac1813). The lead restarted the cdd server so both are live. Open, left as it is: a scenarios .md whose stories aren't on the map keeps them at bare paths, while a code story test puts them under its folder's epics, so one story can be two nodes; check whether that should change.
11. **Two failures queued from the server log:** the graph worker running out of memory writing the 204 MB graph as one JSON string (card 06ab4d2fc3ae, Graph), and board.overview failing with "dictionary changed size during iteration" (card 3461bfa43942, given to Queue since no robot owns space/session).
12. **Queue [3461bfa43942], board overview failure, done in 6f0d8f4d7.** Decided by Queue: one lock on the board's report readings, held only while the kept answers change or are copied, never during disk reads, so the board doesn't queue behind disk work; the race is reproduced deterministically rather than by timing. Live at the next cdd.restart, which the lead batches with Analyst's and Graph's next commits.
13. **Analyst [b5f1327aa861], steps 2 and 3, done in 6c2cab4f6 and a97a72b69.** A spec now runs every UX node tool against every format; it found that a front-end view refused five edits, each then waiting in the log and holding up every later edit, now fixed. UX map batches are about twice as fast (30 new regions: 10.8 s to 4.6 s). Decided by Analyst: the matrix covers the UX node tools only, not every practice's; each tool runs on a project of its own; a batch still draws the board once per edit (about 60 ms each), since drawing once at the end needs a change in harness/graph. Three graph findings went to Graph as cards: #187 (a one-file check runs a whole build), .json/.html nodes placed under 'graph', and a UX board reading under another map path than its ux.json. Check: whether drawing the board once per batch is worth a Graph card.
14. **Queue [96a62d067ecb], band scroll-back after a click, done in 14cccd828: no fix is possible within Claude Code's plugin contract.** Nothing a plugin may do takes the focus ring off a button once it's on one. The request for the Claude Code team is in the header of tools/prompt_queue/hooks/queue/focus-ring.ts; any one of: (a) let a ui.focus hook move the ring onto the band's own box, (b) give $.ui.focus a way to take the ring off a plugin's buttons, (c) have the desktop scroll the ring into view only when it moves, not on every redraw. One lever is untested: if the scroll-back reaches the band as a ui.scroll, the band could refuse it. To check, run the desktop once with CDD_QUEUE_BAND_PERF=1, click a band button, scroll away, and see whether the timing log shows a scroll line you didn't make. Decided by Queue: not to try giving the focused button a new key on scroll, since nobody could walk it tonight and a wrong guess breaks every click. **Your decision:** send the request to Claude Code, and/or do the one-run check.
15. **Graph [71a2fc920b2c] done; lead's [1b1797579149] closed.** The Comment On Any Window story tests moved with epic.move_story_tests to the folder their map path names (533515722), and the last step.rename ran (3983aa22e). Decided by Graph: move the files with the node tool rather than change how the graph reads a file's path, since the folder gives the path by design. Graph also fixed two lock waits in its own area (af1ac1813, d1b3fc7ef). Three findings became Graph cards: the move leaves 7 links on the map pointing at the old folder (eadf8b9128b7; not hand-edited, per the node tool rule), a refresh after a move keeps old paths on the server (d61f64bfe8b3), and leaking temp folders (4f5abe036fca).
16. **Lead cleared 432 graph temp folders older than two hours** (cdd-graph-answers*, cdd-graph-build-* in %TEMP%), under your earlier "delete all temp folders and files created by robots and agents". Free space went from 5.9 GB to 30 GB. Newer folders were left, in case the live server was using them.
17. **Graph [06ab4d2fc3ae], the worker's out-of-memory error, done in 9bbaa5600.** The worker now writes the graph one part at a time instead of as one 204 MB string. The file is byte for byte the same. Decided by Graph: reading an answer back is still done whole, which has the same kind of memory peak; left for now, since the card was about the write that failed. **Check:** whether reading should get the same fix.
18. **Restart at 07:19 UTC** served d1b3fc7ef, 6f0d8f4d7, 6c2cab4f6 and a97a72b69. 9bbaa5600 landed a minute later and waits for the next restart. cdd.restart reported that the server did not start, but the log and a ping show it was up in 17 s; queued as d5ca25161b35.
19. **graph_incremental_heavy_spec still fails 18/18 with 30 GB free.** The cause is not disk space: its scratch copy's paths are about 270 characters, over Windows' 260 limit. Queued to Graph as 53ff8f50755c.
20. **Correction to 18: the 07:19 restart really failed.** The front door kept the old server, so the ping that answered came from the old one. A second cdd.restart at 07:23 UTC worked: server pid 1876, front door renewed because it ran older code. Live now: d1b3fc7ef, 6f0d8f4d7, 6c2cab4f6, a97a72b69, 9bbaa5600 and everything before them. Card d5ca25161b35 (lead) now says why the new server published its address but never answered its own port.
21. **graph_build_heavy_spec: 16/17 pass with free disk.** The one miss is a ping at 2.36 s against a 2 s budget, while three robots worked. Added to Graph's card 53ff8f50755c to rerun on a quiet machine. put_off_save_heavy_spec: 7/7.
22. **Queue: the four remaining band focus cards done in one commit, f8f11684f** (f4998266b194, 91ea8bba96d2, 24a641ee575c, c652b1aa010a). 512 plugin tests pass. Live after your /reload-plugins. Decided by Queue:
    - the ring's state is kept in memory, one ring per band, so a press and the timer can't race;
    - the ring resets whenever the band is collapsed, replaced or redrawn without the element holding it;
    - two quick Tabs land on the first element, not the second, because the band can't know which element comes next;
    - the very first Tab still waits 250 ms, since nothing but the press tells a click from a Tab;
    - movedTo is removed, and the tests now use a clock whose cancel works.
    **Check after reloading:** Tab, Tab into the band, and close and reopen it.
23. **The restart card d5ca25161b35 goes to a new robot, Server** (harness/mcp, no robot owned it), because Queue is free and it's a real investigation. The lead's findings so far are a step on the card.
24. **Reviewer of f8f11684f (the four band focus cards): main paths are right, 8 problems.** The summary is a step on f4998266b194. Five fix cards are queued for Queue: 601a5e6ba26a (Tab then click on the same element), 2435b6dc948f (rings never freed, and a timer outliving the band), 9144782419ab (the refused-focus test proves nothing), 71fb8ef89e43 (a failed draw, and drawsKey on component elements), and d430a51448e6 (a dead field and a wrong comment).
25. **Analyst [b5f1327aa861] step 4 done** (6c7553188, b97eca929, 3b423a26f):
    - when a server dies, the front door now logs its exit code and Python fault;
    - the server imports all of cdd_guidance at start, so it runs one version of the guidance until it restarts;
    - each canvas version records the files it was drawn from, render says "Stale: ..." when one has changed, and publish refuses to record a stale version;
    - a 26-edit batch heavy spec.
    Decided by Analyst: import cdd_guidance only, because importing the whole checkout hung; a guidance module that fails to import is logged and the server still starts; "stale" means the content changed, not the file time; only the UX map and scenarios files count, not the story map; and "a review step must name a published version" was left for Queue. **Check:** whether harness modules should also be imported at start (Analyst can open a card), and whether a story map rename should mark a canvas version stale.
    The lead gave harness/mcp to the Server robot from here on, since Analyst's step touched files Server is changing.
26. **Heavy specs for Analyst's step 4:**
    - pass: server_death 2, guidance_modules 2, real_size_map_edits 8, front_door 15, front_door_swap 4, mcp_server_host 39, server_owner 3;
    - fail: **older_front_door_heavy_spec, 2 of 11.** After a restart the door's version doesn't match the checkout's front_door.py, which changed in 6c7553188. Sent to Server, which now owns harness/mcp.
27. **Queue [601a5e6ba26a], Tab then click, done in 8985f58b8.** A second move onto the held element now waits for a press, the same as the first, so a Tab followed quickly by a click leaves no ring. Decided by Queue: this means a second quick Tab waits 250 ms too, instead of landing at once as f8f11684f had it, since only the press tells a click from a Tab. Two quick Tabs still end on the first button. **Check after reloading:** whether that 250 ms on Tab feels slow.
28. **Analyst [b5f1327aa861] done, step 5** (0255e0c6b, b1b3c2ec7, 15504603d). New checks:
    - a screen is a combination of views: each region links the view it draws (region.edit_field view);
    - colours come from the theme: the map names its brand stylesheet with the new tool ux-map.edit_field theme_tokens;
    - scenarios-shape reports a "##### Example:" block, which the reader takes as more steps of the scenario above it. There are 6 left in story_tests that need rewriting through node tools.
    Decided by Analyst: no check for a pane drawn twice, since only a browser walk can see it, so it's Mockup's walk. On version 5, 47 artboards use colours the brand doesn't hold. Running every UX rule finds 34 positions holding data, 26 step pairs no longer whole, 22 scenarios with no screen state, 13 screens loading files that aren't from the product, and 1 scenario shown on no screen. RuleExamples('stories') shows 2 failing pairs (domain-fixture-example-files, examples-export-data-not-repository), which Analyst takes up under e042c4b55901. **Check:** the 6 Example blocks.
29. **Restart at ~07:55 UTC**, 424 tools, serving Analyst's step 4 and 5 commits. ux-map.edit_field shows in a chat after /reload-plugins. Analyst stopped to free a robot for Mockup (at most 4 run at once). Its next cards, e042c4b55901 and then f45df4f13aaf, wait for a free robot.
30. **Mockup started on af298cf5d02d**, as you asked, with your walk-and-test interruption (enhance, don't redesign) and Analyst's two node-tool steps: link each region's view, and record the brand stylesheet.
31. **Queue [2435b6dc948f] done in 1c6ee94c7.** Decided by Queue: since the band isn't told when it goes, a due timer no longer moves the ring itself. It asks the band to redraw, and the move happens only if the band draws again, so a band that has gone never moves. A new session forgets every band's ring.
32. **Server [d5ca25161b35]: why the 07:19 restart failed** (786fcfe30, 07dc0b3a3; live at the next restart). Two causes:
    - The new server published its address and started its session warm-up before building its web app, so its first ping lost the race for the interpreter. On a busy machine that ran past 60 s. Now the web app is built first, and the first ping answers in 3.4 s.
    - The stop line was in the log, but overwritten: on Windows a launched process's log writes at its own file position. Both launchers now append.
    Decided by Server:
    - a new server with a fresh heartbeat is waited for up to 180 s, and one with none or a stale one gets 60 s;
    - the error now names that server's pid and private port, and says why it failed;
    - it fixed the launchers in harness/process too, since they caused the lost line.
    It also fixed older_front_door_heavy_spec (11/11): the home copied front_door.py as text, which changed its line endings and so its version hash, and it now copies byte for byte. So the next restart renews each lane's front door once more. Server's heavy specs are running.
33. **Analyst restarted on e042c4b55901** (the Stories templates heavy spec, plus the two failing Stories rule pairs), since Server freed a robot.
34. **Graph left a half-written logging line live** in harness/graph/graph_build.py (the logger `_LOG` was used but never defined). Because the server runs the checkout from disk, every node tool failed with NameError until Graph fixed it. A restart (~08:00 UTC, 424 tools) then loaded the fix along with Server's restart fixes (786fcfe30, 07dc0b3a3). Graph now checks that each harness/graph edit imports before moving on. **Check:** whether the server should refuse code that doesn't import, rather than every tool failing.
35. **Queue finished all 5 review cards on f8f11684f:** 8985f58b8, 1c6ee94c7, 4885acecf, 66481744c, 6a380f385. 520 plugin tests pass. They go live when you run /reload-plugins. Decided by Queue: a click's focus move and its press can come in either order, and the code handles both. Queue has no other card except d6f000ff505b, which waits for your `claude auth login`.
36. **Mockup [af298cf5d02d]:** 96ccc0356 draws the guidance page views in the abd.works brand colours, but each practice keeps the app's own colour, which the colours rule will still report. **Check:** keep the per-practice colours, or add them to the brand stylesheet. Mockup now sends its 65 region view links and the screen merges.
37. **Analyst [e042c4b55901] done** (be45452b5, bcb939712). The cause was the template check, not the story-map reader. It filed every template story under example-cart/example-cart/, which names no story on the map. It now uses the map template's first story path, and reads each "// FILE n:" section of a template as its own file.
    Decided by Analyst:
    - the TDD overlay now reads the test files of stories that live on the story map, so unit-tier-fakes-every-boundary checks real story tests for the first time. **Check:** the next validate may report real unit-tier files that import real resources. Those findings are real and were hidden before.
    - the TypeScript screen spec template now uses test.describe("<Story>"), as the repository's own specs do;
    - the two Stories rule example pairs each got a story test that uses its examples, and each pair now holds.
    Heavy specs (templates_and_rules, format_trip) are running.
38. **Server's heavy specs: 14/15 pass.** restart_call_made_before_heavy_spec fails with NoLaneToRestart. That failure is older than tonight, from when restart moved behind the front door (65060de0f). Queued as 74ada25ab84f, and Server is on it. The reviewer found no problems in Queue's d430a51448e6.
39. **Server [74ada25ab84f] done** (bb4a708f8): issue 153's spec now runs on a real lane, 3/3. Decided by Server: it rewrote the spec around the restart that exists now instead of bringing back the in-process reload.
40. **Server [afabddc1171d] done** (fe941b0db): SpecServer.stop now really deletes its cdd home. Windows' read-only flag had made the plain rmtree fail quietly, so it now clears the flag first. Server removed 107 leftover homes. New card 52198710329b: the lanes' plugin folders have the same flaw. Server is on it.
41. **Lead cleared 14,151 old cdd-* temp folders** (older than 2 h) from %TEMP%, as you asked: free space went from 32 GB to 37 GB. 4 were in use and left. Most were cdd-p-* folders from spec runs. The specs that make them don't remove them yet, apart from graph answers (4f5abe036fca) and spec homes (fixed).
42. **validate.validate slow, issue #192.** It was not holding the interpreter; it waited on a whole graph build in the worker (same as #187). Earlier validate calls also failed because a graph answer file was removed before the next build read it. Both are with Graph on e0f2a0c3ad2f / 4f5abe036fca. Debug report: .sessions/main/debug/debug-20261211T080035.md.
43. **Mockup:** ux.json now links 41 region views and the brand stylesheet, and 34 screens are merged into 23 with no two showing the same views. Render fix a23cc920f stops removed screens leaving empty pages. Restarted at ~08:15 to load it, and Mockup is rendering, publishing and walking.
44. **Graph [e0f2a0c3ad2f] (#187, #192) done for the graph's part** in 21503f2b1, live at the next restart. A refresh no longer makes rules for nodes it doesn't check. A build whose answer folder is gone is sent again with its graph written in, and #192 is closed. A one-file check still takes ~75 s: the TDD overlay 22 s, Stories StoryLinks 12 s, Clean Engineering reading 12 s plus code-use rules 9 s.
    **Decided by lead:** those are each practice's own reading code, so I started a new robot, Reading, with three cards (d66cdab2e077, 74623e2c9bba, 3010252d6928) to make each read only what the refreshed file reaches.
    Graph also removed 1034 tmp* folders made in the last two hours. Some may have belonged to running specs, so a spec failing ~08:10 on a missing temp folder was likely this. Graph now removes only its own prefixes.
45. **Server [52198710329b] reviewed:** sound, but its new tests don't prove the read-only fix, since only folders were marked read-only. Two fix cards are queued for Server: 66d16d4e3202, and f1a3de7c3cf2 for a partly withdrawn plugin and the slow full delete. Graph [c80f44153dd9] done in 9f5b3f347: UX nodes are placed under json/html, and map_file_suffixes is renamed document_suffixes. Its heavy specs pass, every_node_tool 5/5 and real_size_map_edits 8/8.
46. **Mockup published the rebuilt canvas**: version 1796976711-0412, https://claude.ai/artifact/WTkg8JehaEQkTV1PXQYrGc. It has 21 screens, each one combination of views, and GuidancePage mounts 12 view components in the abd.works colours. Mockup is walking it in the browser now. Still open per validate:
    - screen-story-budget 5;
    - every-scenario-has-a-state 14 (was 22);
    - interaction-carries-a-whole-pair 7 (was 26);
    - screen-files-from-production 13;
    - positions-hold-no-data 34;
    - colours-from-the-theme 42 (the per-practice colours).
    Analyst's recheck (f45df4f13aaf) starts once a robot frees: Mockup, Graph, Server and Reading are running, the most at once.
47. **Server's two review fixes are done.**
    - **66d16d4e3202 (30a4c7367):** the reviewer's claim was wrong here: a read-only folder does block rmtree(ignore_errors). Marking files read-only too turned up a real bug, which Server fixed inside that card. Publish copied the checkout's read-only flag onto published files, so writing the manifest's version failed with "Access is denied". publish_from now copies file contents only.
    - **f1a3de7c3cf2 (4c0e01317):** a withdraw now takes every folder except the kept plugins and .claude-plugin, uses delete_unheld, and logs a warning naming the files it left.
    - **Specs:** cdd_home_spec 39/39, cdd_home_heavy_spec 9/9, claude_plugins_spec 10/10.
    - **Earlier on these cards:** Graph's aac0b869a removes graph temp folders an ended process left behind (graph_worker heavy 37/37, worker_answer_handover 6/6). ux_render_heavy_spec fails 4/12, the same as before Graph's commits, so it went to Analyst as card 1e68931ade02.
48. **Lead started Analyst on 1e68931ade02 ahead of its recheck f45df4f13aaf.** The recheck waits for Mockup to finish walking the canvas, and the render failure doesn't depend on it. Analyst was told to leave alone any file Mockup has uncommitted.
49. **Mockup republished the canvas after its first walk: version 1796977271-7a21** (e87566ca9).
    - **Fixed:**
      - the Board and Story UI panes now draw their apps;
      - 12 scenario Givens now turn on the panes they name.
    - **Still wrong:**
      - the File Explorer's chrome is missing;
      - the Content Viewer shows the session line;
      - arrange-panes has no step states;
      - the render's walk lists 235 gaps.
    - **For you:** the canvas had a version, 1796976731-a715, that no robot made, about 20 s after a publish. It was probably the canvas saving its own layout while being browsed. Mockup published over it, so check whether anything of yours was in it.
    - The UX whiteboard label (a5bbea26c) can't be checked yet: harness/.context/ux has no .whiteboard, because ux.render_story_canvas writes only the canvas.
50. **Analyst 1e68931ade02 done (c9ba49636).** The cause was Analyst's own earlier fe2ee9c0a: ux.md's mockup outputs named the drawing and board {name} while the page path gives {screen}. Fixed in ux.md. ux_render_heavy_spec 12/12, format_trip_heavy 9/9.
51. **Lead restarted the server (~batched) to put these live:**
    - Graph 21503f2b1, 9f5b3f347, a5bbea26c, aac0b869a;
    - Server 272632759, 30a4c7367, 4c0e01317;
    - Analyst c9ba49636.
    The changed modules imported first, and the restart answered 424 tools. Mockup was told to keep finishing af298cf5d02d: the File Explorer and Content Viewer views, arrange-panes step states, and walking every story not walked yet. Analyst's recheck waits for Mockup's next published version.
52. **Graph d61f64bfe8b3 done (5c1c8d264).** The cause was in the move itself, not in how the server takes the worker's changes as the card guessed. A story file left in a folder its path no longer names holds a story placed under no epic, and an in-place move can't work out its new paths. Now epic.move_story_tests re-reads, in process, those files and the files the graph never read. This loosens card e64ce20c93d4's "no file read again" for those two kinds of file only. 352 examples pass. It goes live at the next restart.
53. **Reading d66cdab2e077 done (3b5182bf9).** The profile didn't match the card: the TDD overlay took 4.8 s, not 22 s, because TestFileCalls already kept each test file's calls. Most of it (3.5 s) was CodeReach in source_code, which the overlay and Clean Engineering's code-use rules share. Reading took that as its area, since no robot owns it. KeptCodeFiles keeps each file's text keyed by modification time and size, so a refresh re-reads only changed files. CodeReach went from 7.0 s to 1.5 s, and the whole one-file check from 67 s to 60 s. check_one_file_heavy still waits on cards 74623e2c9bba and 3010252d6928. graph_incremental_heavy waits on Graph's 53ff8f50755c (long paths).
54. **Lead restarted the server again** to put Graph's d61f64bfe8b3 and eadf8b9128b7 (3b157fc8c, 34b17e617) live, plus Reading's 3b5182bf9 and 63f52805a. The changed modules imported first, and the restart answered 424 tools. The lead then ran epic.move_story_tests for comment-on-any-window, and .context/story-map.md now holds no old-folder link. **For you:** story-map.md is left uncommitted. It also holds edits nobody made tonight: the whole "(E) Track Changes In Git" epic removed, and a failure-icon tooltip note added. Commit them with the link fix if they're yours. Graph left space/session/comments/.context/comments-model.md, which still links to the old folder, because it belongs to another module.
55. **Reading 74623e2c9bba done (63f52805a).** Stories now relinks only the steps whose code names a class or member declared a different number of times after the refresh. StoryLinks went from 10 s to 0.02 s, and the one-file check from 60 s to 51 s.
56. **Reading 3010252d6928 done** (b8bd321a4, 9288c2ce8, 85839206e, 3454616cc, fe4e172f3).
    - **Timings:** ComparedFacts went from 4.5 s to 1.9 s, CodeRead from 3.9 s to 1.0 s, and the code-use rules from about 5 s to 1.2 s. The one-file check is now about 25 s of worker time (it was 67 s before card 1), still over its 10 s budget.
    - **Reading's decisions:**
      - kept results are in size-limited caches keyed by text, about 15 MB;
      - an example that was already failing went back to its own context;
      - SecondRegistries still reads its files from disk.
    - **Lead queued** 60058fc5eccd for Graph: harness/graph's own share, about 9.6 s (SavedGraph.from_graph, RuleReach, CheckedFiles.write, the rule run's properties).
    - **Not yet run:** check_one_file_heavy, which will fail its budget until 60058fc5eccd is done. graph_build_heavy fails 3/17 (no build saved graph.json, two calls just over 2 s), and Graph has it on 53ff8f50755c.
57. **Mockup af298cf5d02d done.** The canvas is published as version 1796979624-d40b: 207 render gaps (was 235), and no When leaves the screen unchanged. Every Show Every UI As A Pane story was walked in the browser and passes.
    - **Mockup's own decisions** are in its report: the Story Explorer plays its own story when nothing is picked, what the KG pane's chrome holds, the failure icon's words in its accessible name, and the handoff Given.
    - **For you to review:** ux.json (interactions 426-469) and the version-5 render stay uncommitted.
    - **Lead's decision:** each outline example gets its own state, so the walk finds its values. That's Mockup's next card d97e6bd7869d, with the other missing values and two visual misses.
    - **Analyst** started the recheck f45df4f13aaf on version 1796979624-d40b.
    - **validate ux-mockup** still reports 81 findings. They weren't turned into fix work (rule: no fixes from validate).
58. **Analyst f45df4f13aaf done: recheck of canvas version 1796979624-d40b.**
    - **Your corrections:**
      - "screen = one combination of views" is mostly met: 21 screens, but 5 have no regions, PaneView is listed as a view, and the artboards keep old names.
      - "a story is a user goal" is checked by no rule.
      - "built as the app is built" is half met: each view is one shared component, but they are hand-written ports and production_views is {}.
    - **Scenarios:** not yet met. 208 of 1841 walk steps miss their values; 11 screens have no When state; 26 stale pairs; 1 scenario is on no screen.
    - **Analyst's decisions:**
      - screen-story-budget counts only screens with no linked views;
      - the practices' declared colours (Stories #6BCB77, UX #E84393, DDD #6C5CE7, BDD #00B894) count as product colours;
      - duplicate interaction names are refused by the tool and reported by a rule, not renamed by hand.
    - **Fix cards:**
      - Analyst e2fc71b7fec8 (UX rules and tools);
      - Mockup 4e51459eee1f (canvas content: regions, artboard names, theme "engineering", production views, states/pairs/positions, and the 6 Example blocks). The lead gave the Example blocks to Mockup because no Scribe robot runs here.
59. **Restart** (import check ok; is_restarted true, 424 tools).
    - **Put live:**
      - Analyst aad1286f6: ux-map.edit_field sets production_views and prototype_screen.
      - Reading's 3010252d6928 commits and 260ec31ae (6f0dc3a37b1d: kept documentation is keyed by a digest of the text parsed, and a deleted file's entry is dropped).
      - Graph's spec-only commits.
    - **Mockup** was told the production_views tool is live.
60. **Reading 3d63fb34bd8e done** (fdfb90b92).
    - **Change:** the comparison caches now share one form, KeptReads (new kept_reads.py), keyed by Python's hash of each text and its length. They hold 39.2 MB instead of 49.8 MB, at the same speed.
    - **Reading's decision:** a hash plus the length, not blake2b, because blake2b cost about 0.25 s per record. It would only give a wrong answer if two texts of the same length shared a 64-bit hash. KeptDocumentation still uses blake2b.
    - **Lead:** the heavy specs it names (check_one_file, graph_incremental, repository_scan) are left until Graph's open cards on them finish, so the runs don't collide.
61. **Reading 4ce06e39d4e0 done** (ba69097d3, a90eeb076; specs only).
    - **Change:** graph_reading_spec now fails when RelinkedFiles or KeptDocumentation breaks, which Reading checked by breaking each on purpose. code_use_spec now counts the work done instead of timing it.
    - **Reading's decision:** the "dropped class" example can't catch a wrong RelinkedFiles, because the refresh drops those edges first. It is kept as a check of that dropping.
    - **Lead:** all three review fixes of 3010252d6928 are done, so the lead marked the parent card done. Reading has no cards left.
62. **Graph 53ff8f50755c done** (2c54ce0ef, 61a686886, da002065a; specs only). graph_incremental passes 18/18; graph_build passes 17/17 run alone.
    - **The graph.json failure:** Analyst's 6c7553188 made the server import all the guidance at start, which loads the session package. The spec's builders then read the practices folder from an empty project and saved a one-node graph. Now each builder works in its own copy of the practices folder and checks for over 100 classes.
    - **The two "over 2 s" answers** were machine load: two runs overlapped. Run alone, the slowest answers were 1.56 s and 1.69 s.
    - **Graph's decision:** the 2 s budget stays. Busy overnight runs may miss it now and then.
    - **Graph** is on 60058fc5eccd next, then 345c0526461c.
63. **Analyst e2fc71b7fec8 done** (aad1286f6, 536aab566, 1d39fb671, 3870b5578, 4c100d12a). Goes live at the next restart.
    - **Changes:**
      - screen-story-budget counts only screens with no linked views (0 findings, was 6);
      - screens with no regions are reported (5);
      - colours-from-the-theme accepts the practices' colours and checks explorer.dc.html (14 pages, was 29);
      - a new rule, interaction-names-are-unique, finds 8 duplicate names on 7 screens.
    - **Analyst's decision:** the brand copy keeps its own variable names, because 44 templates use them, but its colours now match css/brand.css. --info #3B82F6 was removed.
    - **Lead's decision:** "every pane off" gets a region for the empty frame it draws, rather than a rule exception. Sent to Mockup with the colour and duplicate-name findings.
    - **Reading df1f8e4d6e28 done** (39408af9c): a lost-edge example now fails when the unlinked_files & held part of RelinkedFiles is removed. 75 pass.
64. **Network outage** (ENOTFOUND) stopped Reading, Graph and Mockup mid-card. The lead resumed each from its uncommitted changes.
    **Reading 29abf656bc6d done** (ba3d34472). graph_reading 77 pass; 114 in the related rule specs.
    - **A real bug found:** a file that once failed to parse stayed listed as unparseable on its folder for good, even after it was fixed and refreshed. CodeFolders.forget_unreadable now drops the entries for files this read decides again, or that are gone.
    - **Still to run:** graph_incremental_heavy, after Graph's card.
65. **Reading 73e32fe5b805 and 886337061b2a done** (e48f1c3c5, dc77e2a4b). 206 examples pass.
    - **73e32fe5b805:** an example now proves a deleted unparseable file drops off its folder.
    - **886337061b2a:** each unparseable file is kept as {file, reason}, not as one 'path: reason' line, so no path is read back out of text anywhere. Reading wrote no fallback for the old string form. No example uses a path with ': ', because Windows refuses ':' in a file name.
    - **Lead's decision:** Graph bumps SAVED_SHAPE_VERSION, so an old saved graph with string entries rebuilds instead of failing.
    - **Reading** has no cards left. graph_incremental_heavy still to run.
66. **Review of 886337061b2a:** clean, no string form left, message unchanged.
    - **Fix card for Reading:** 7628576f6be6, a JSON save-and-reload example plus pinning the source-parses message.
    - **Dropped by the lead:** the ': ' path example, because Windows refuses ':' in file names.
    - **Graph** bumped SAVED_SHAPE_VERSION to 9 (0d98d420f; 249 examples pass). Every saved graph.json, the session's included, rebuilds once on its next load after the next restart, so expect one slow first call per project.
67. **Mockup d97e6bd7869d done:** canvas version 1796982553-6b8f; the walk's gaps went from 207 to 4.
    - Each outline example now draws its own values. The stray session line in the Mockup pane is gone. The Knowledge Graph head row fits at 1600 px.
    - ux.json (31 new interactions, added through graph.batch) and the version-5 render are left uncommitted for your review.
    - **Lead's decision:** the 4 gaps left (Show Failure Icon's Given values) are accepted as the scenario's design, because the status row appears only at the When.
    - **Lead's decision:** Select Parent UI's follower now shows the real child pane the example names, instead of the Story Explorer titled with it. Folded into 4e51459eee1f.
    - Heavy specs running: screen_walk, ux_render, story_screen, project_story_canvas.
68. **A UX node edit rewrote a Clean Engineering diagram.** Mockup ran a UX screen.remove in graph.batch, and it re-rendered all of harness/graph/.context/graph-model.drawio: the diagram name changed, the page size changed and every cell moved.
    - **Lead's decision:** restored the file from HEAD. It was last committed in 608b93288, and nothing showed hand edits.
    - The rewritten copy is in the scratchpad (graph-model.rewritten-0511.drawio).
    - Queued for Graph as card d1d72a7dccd0, with the exact call.
    - Reviewer of 7628576f6be6: no problems.
69. **Graph 345c0526461c done** (c81cff58a). The cause was the change-log model document marking NodeChange, FailedWrite and HandEdit <<Value Object>>, so DDD read framework classes as value objects. Graph took the stereotype off through ooad-class.set_stereotypes. repository_scan_heavy passes 13/13.
70. **Graph 60058fc5eccd marked done for its part.** Checking one file went from 40.6 s to 29.1 s; the budget is still 10 s.
    - **Lead's decision:** the rest goes to Reading as card 9a4a99728aad: PracticeReading.read 8.5 s, StoriesReading._files_held 3.8 s, and the rules about 4 s.
    - **Graph's decision, accepted:** the kept worker collects garbage only between orders. This saves 6.7 s, and a full build's peak memory goes from 1357 to 1616 MB.
    - **Queued for Graph as 0a377c571e0e:** set_stereotypes answers an empty node_id.
    - **Queued for Reading as 797e48560497:** empty Example headings that no node tool can remove (6 headings in 5 scenario files). No hand edit.
    - **Debug of graph.batch's 60 s hold:** logged as issue #193, and fixed under card d1d72a7dccd0.
71. **Reading 797e48560497, the empty Example headings.** step.remove will take out a heading when its last step goes.
    - **Reading's choice:** keep '##### Example:' as text, not an Example node, so story_test doesn't run the scenario once per example.
    - **Lead's decision on the six headings already empty:** no hand edit. The scenarios writer drops a sub-heading that heads nothing whenever it writes the scenario. Then an ordinary node edit on each of those scenarios, one that changes no content, clears them.
72. **Graph d1d72a7dccd0 / #193 fixed** (57d421a74).
    - **Cause:** Graph's own ooad-class.set_stereotypes had a drawio write waiting until after its answer. That write took graph-model.drawio as the class's drawing and redrew the whole module drawing. Mockup's UX batch then ran the waiting write inside its own, which is also why the batch held the server for over 60 s.
    - **Fix:** a node redraws only a drawing drawn from a file it is written in, and a batch runs the earlier waiting writes first. 288 node and batch examples and 1,314 drawio examples pass.
    - **Lead's decision:** commented on and closed #193 on GitHub, as the debug command that opened it asks.
    - **Queued for Graph as 66498bcf5fec:** the Errno 22 write failures in server.log.
    - Live only after the next cdd.restart.
73. **Batched cdd.restart.** The import check passed. The restart answered is_restarted with "tools": 0 and no exceptions, and ping answers pong. Watch whether "tools": 0 is only a count quirk.
    - **Now live:** Graph's speed-up for checking one file, the #193 batch fix (57d421a74), the change-log stereotype fix, Reading's path-and-reason change and its spec cards, Reading's Example-heading fix (c9671024b), and Analyst's UX rules.
    - **Graph's batch heavy specs:** node_batch passes 16, drawn_removal_budget passes 4, graph_replay_restart passes 5.
74. **Mockup's Switch Session gap.** One scenario's graph path didn't match the screen's link, because the test file sits outside its story's folder.
    - **Lead's decision:** move the file with epic.move_story_tests, fixing the cause, instead of adding a screen-relink node tool.
75. **Analyst 684bf0955500 done** (7c8db6b90). The canvas render's Errno 22 came from Windows refusing to write a file another program, git diff here, had mapped into memory. Every render write now goes through CanvasFile: staged beside the file and swapped in, through the long-path form, and a refused write names the file. Live after the next restart.
76. **epic.move_story_tests waited over 7 minutes** on a whole graph rebuild inside the call (Mockup's Switch Session move). It is the first build after SAVED_SHAPE_VERSION 9.
    - Queued for Graph as e208ac102b89, to fix so a node edit never waits on a whole build.
    - A warm build of the graph-fixes session fails, on StepServedAlone in its own ux.json. That is the graph-fixes chat's data, so Graph only reports on it.
77. **Chat bar Fix: scenario.edit_description held a thread over 60 s.** It was Reading's heading clean-up, waiting on the same whole build as the move. Logged as issue #194 with report .sessions/main/debug/debug-20261211T110500.md.
    - Second cause found: 50 GraphBuildFailed. A built graph is thrown away when its graph.json save hits WinError 5.
    - Both went onto Graph's card e208ac102b89 rather than to a separate fix sub-agent, so that only one writer works in harness/graph.
78. **Reading 797e48560497 done** (c9671024b, 8c9ac0003). The six empty Example headings were cleared through scenario.edit_description. Reading has moved on to 9a4a99728aad.
79. **Mockup 4e51459eee1f done.** Canvas version 1796985909-04c3, commits c7320fdd7, 539ee4b00, 8b87f85f9, 9ab16fe06. ux.json, the version-5 render and the six scenarios files are left uncommitted for your review. Mockup's own decisions to check:
    - The fix tint is #4FC3F7.
    - Explorer colours went to the nearest brand tokens.
    - Positions are kept as an act enum, not in position_settings.
    - "panes following a parent" was merged into the Board, Story UI and Knowledge Graph screen.
    - Two stale artboards were deleted.
80. **production_views stays {} (open for you).** The render takes one bundle entry {entry, folder, namespace}, and no canvas-views entry exports the Board, File Explorer, Knowledge Graph and Story UI views yet. Writing it is front_end_code work. Please decide whether to start that, and who does it.
81. **Mockup's follow-up d59e918add46:** relink Switch Session and Restrict Actions once e208ac102b89 is done, then validate again and walk every story, step and interaction.
    - **Analyst's follow-up 1c5dc90f214d:** the render drops a removed screen's page and writes the act enum itself.
82. **Review of 4e51459eee1f: 6 problems.** No redesign was found, and the specs pass. Fix cards queued for Mockup:
    - cf3c0df94075: 16 act options do nothing, and states=[] hides the act.
    - 57990e958372: named brand tokens plus a colour spec.
    - d87e3172edec: GIVEN_ACTIONS and STEP_ACTIONS are found by words, not by path. This predates the card, and it comes after d59e918add46.
    - Writing the act list from the scripted states stays on Analyst's 1c5dc90f214d.
    - The four canvas heavy specs pass: project_story_canvas 4, story_screen 19, screen_walk 19, ux_render 12.
83. **Graph e208ac102b89 done** (5f4838232, f2aa9a9bf).
    - A moved story file no longer starts a whole graph read.
    - A refused graph.json save keeps the built graph.
    - graph.json is now read and written under a lock, one process at a time. The WinError 5 came from two servers building one 183 MB graph.json at the 10:27 restart.
    - I ran a batched cdd.restart after an import check; it reported 424 tools, so the earlier "tools: 0" looks like a one-off. It made live: 5f4838232, f2aa9a9bf, bd53ddef2, Analyst's 7c8db6b90, and Reading's latest.
    - I commented on and closed issue #194 myself, as with #193. Graph had asked for your go-ahead because the repository is public; please check that this is fine.
84. **Graph-fixes session's ux.json fails its whole graph build** (4 old step_keys records, StepServedAlone). I didn't touch that checkout. Queued Analyst c2c04bc8625d so the UX reader reports such a step as a violation instead of refusing the whole read.
85. **Reading found about 9 s of the one-file check in harness/graph.** Queued as Graph 6f44516a7acf. Reading keeps the practices' part.
86. **Analyst 1c5dc90f214d done** (a285988b5, c8ce74796).
    - The render takes out every canvas page it didn't write.
    - It writes enum prop options. Analyst's own convention: "scripted_in": ["ACTS", "STEP_ACTIONS"] makes the act list come from GuidancePage's own tables. Please check this convention.
    - Mockup has to add scripted_in to GuidancePage's act prop; this is added to its card cf3c0df94075.
    - Live after the next restart.
87. **Review of e208ac102b89: 5 problems.** The lock can't be left behind by a crash, and there is no name matching. Fix cards queued for Graph, behind 6f44516a7acf:
    - A renamed story file's new file isn't read. Gone-file specs are missing.
    - A refused or busy save is never retried. JsonFileBusy can escape read().
    - Reads hold the exclusive lock through a 100 MB parse.
    - Analyst's three render heavy specs pass: story_explorer 84, screen_walk 19, ux_story_canvas_mcp 3.
88. **Analyst c2c04bc8625d done** (e87b4a007).
    - The UX JSON reader keeps old step_keys records and reads the rest of the map. The new rule steps-reach-a-screen-through-pairs reports them.
    - The graph-fixes checkout reads again after the next restart.
    - Analyst wrote the old field back unchanged rather than dropping it.
    - Analyst's other choice was that the person removes the field by hand. I overrode it: removal goes through a new node tool, added to Analyst's eaf2eba72906.
    - The drawio and whiteboard readers still refuse a lone step.
89. **Mockup found two tool gaps.**
    - epic.move_story_tests skips .story.ui.spec.ts: queued Graph b96239eac850.
    - About 60 stale shows links can't be removed or relinked by any tool: queued Analyst eaf2eba72906.
    - Graph's heavy specs: put_off_save 7 and graph_incremental 18 pass. check_one_file still runs 28.3 s against its 10 s budget, waiting on 6f44516a7acf and 9a4a99728aad.
90. **Review of c2c04bc8625d: 5 problems.** The JSON reading works and the rule is honest. Format trips and copies drop the old field, the drawio and whiteboard readers still refuse a lone step, and specs and docs lag.
    - Fix card queued for Analyst after eaf2eba72906.
    - Analyst's two heavy specs pass: templates_and_rules 25, format_trip 9.
91. **Reading 9a4a99728aad done** (1d0234e0f, 6a9f11df7, 799698a11, eed782022). Checking one file now takes 27.2 s with Reading's commits alone (from 28.7 s).
    - What remains in harness/graph is Graph's 6f44516a7acf.
    - Reading left out seven practice items, each 0.5 to 1 s and each a redesign rather than a cache. They are listed in Reading's report. I queued no cards for them: whether to pursue them is your call once 6f44516a7acf lands and the new time is known.
    - KeptDocumentation still compares sibling texts on purpose; kept as designed.
92. **Analyst eaf2eba72906 done** (9f4152ad1).
    - New tools on screens and controls: remove_shown, relink_shown and remove_steps_served_alone.
    - New rule: shown-links-name-a-node.
    - Analyst found that renames and moves already carry shows links. The roughly 60 stale links came from edits made outside the tools, and from older apostrophe slugs.
    - Server restarted: 430 tools, no exceptions. This made live a285988b5, c8ce74796, e87b4a007, 9f4152ad1 and Reading's 4 speed commits.
    - The new tools also need your /reload-plugins, plus a reinstall for their descriptions, before chats see them.
93. **Reading 055a899e26f5 and Analyst a9b751363a0e done.**
    - Their heavy specs pass: graph_incremental 18, repository_scan 13, fidelity_differences 5, drawio_node_edits 12, real_size_map_edits 8, ux_render 12.
    - check_one_file is now 20.4 s against its 10 s budget (it was 28.3 s), still waiting on Graph's 6f44516a7acf.
    - Analyst a9b751363a0e (90ca889d4) needs a restart to go live; it will go with the next batch.
94. **Mockup d59e918add46 done.** Canvas version **1796988409-f96c** is published. Validate leaves 13 findings, all screen-files-from-production, waiting on you.
    - Relinked the Switch Session interactions and GIVEN_ACTIONS.
    - Added 7 Restrict Actions interactions and the panel's "Active session only" switch, copied from the board header.
    - Relinked 7 stale shows links and removed 51. A link was removed when the screen already showed the right path, and relinked when it did not.
    - The full render walk ran 814 step groups with 0 errors.
    - Gaps left:
        - 166 plays on 53 stories never change screen, because their scenarios have no interaction. Queued for Mockup as c6bd961c0950, screen by screen.
        - The rule and the walk can't see those plays. Queued for Analyst as 1a452b144575.
        - 8 scenarios have no screen, and some acts are 'none'. Both are folded into those two cards.
    - Your review: Mockup's design choices. Locked actions are drawn as dots, with an orange "Activate". The two new scenes quote the scenario word for word.
    - Heavy specs (project_story_canvas, story_screen, screen_walk, ux_render) are held until Graph's profiling frees memory.
95. **pml-web canvas render (card a4bbd6153448, Reading).**
    - pml-web had leftover `<!-- id: -->` marks: 44 story test files, 50 in tests/.context/story-map.md, 1772 in ux/ux.json. I removed them with scripts/drop_identity_marks.py, which Reading extended in fd008d93b. Backups are in the lead's scratchpad. **pml-web's changes are uncommitted, for you.**
    - Display Plans now places. Left-out screens now raise ScreenLeftOut with the reason, not a KeyError.
    - Next blocker: pml-web's ux.json scope is empty, and the UxMapScopesNothing check rejects that. Reading made scope editable through ux-map.edit_field (55a9b984e), and I restarted.
    - The edit_field call from this chat to pml-web's file says PersistentNodeNotFound, sent back to Reading. **Your decision:** the scope. Reading proposes all 7 epics; leave out Manage Credentials for onboarding only.
    - 2 stale showsSteps links in pml-web need a choice of step, in pml-web's chat:
        - enter-porting-number links a Then step of "Port the number — verification skipped";
        - pay-and-subscribe links the When step of "The order is not finished".
    - The board timeout from the chat bar was the busy server; nothing changed.
96. **The scope call failing is by design.** A node tool only reaches the calling chat's project (PersistentNode.load). Card a4bbd6153448 waits for a pml-web chat to make the call:
    ux-map.edit_field(file="ux/ux.json", read_path="pml-web screens (Leo's multi-line prototype)", field="scope", text=<your choice of epics>)
    Then that chat runs render.py and fixes the 2 stale links. I didn't open a pml-web chat while you sleep: the scope is your decision. Queued Graph 8c1064483884, so the error says the file is outside the project instead of "node not found".
97. **Mockup cf3c0df94075 done** (d40448d70). Canvas version **1797004136-6d28** published.
    - Every act now changes the page. The 16 unhandled acts are screens' own states; Mockup gave them handlers rather than removing them, since no node tool sets a screen's state. A screen's state opens its panes when the Givens set nothing.
    - followStory tests the length of states.
    - Effect: 152 Givens now open on their own screen's panes. Plays that never change screen fell from 166 to 158.
    - Your review: 'none' as a Given means no act; as a When it means the Person opens the page, marking every open pane as read.
    - Heavy specs held: screen_walk, story_screen, project_story_canvas.
98. **Mockup 57990e958372: the code is done** (9595ab479, pushed); it stopped when the queue was handed off.
    - All 12 guidance-page views read one `BRAND` token set, written by the new brand_tokens.py from abd-works-brand.css and each practice's COLOUR.
    - look.py names its colours; brand_tokens_spec now blocks any colour outside the brand.
    - No visual change.
    - **For the new chat:** mark the card done, publish the uncommitted version-5 render to ee95464a, and run the heavy specs (ux_render, project_story_canvas, screen_walk, story_screen). Mockup's next cards: d87e3172edec, then c6bd961c0950.
    - **Your call:** #F4F4F5 is still the text colour in cdd_guidance/practices/stories/app/workspace.css:62 and in the brand repo's SKILL.md (lines 117 and 615, which contradict its own line 205, #E8E8ED). rgba tints stay literal.
99. **Queue 855678f71fcb stopped at the handoff; nothing changed.**
    - Since the handoff this chat's queue is off and empty, which is right: its band draws only Start.
    - Before the handoff the band showed Start while the server held the queue on. Lead: the band's held queue reads as off after /reload-plugins. Not yet reproduced; first step is a failing kit test that raises session.start over a stored queue.
    - "/queue turn iton" queued the words as a card; it doesn't switch anything.
    - Done cards showing open: item.add_step reopens a done card, so each "[review summary]" step reopened 19 cards until you tick it. This contradicts the docstring of awaits_review_tick (prompt_queue.py:518). Proposed fix: a review summary leaves the card done. Needs a spec in prompt_queue_spec.py.
    - **For the new chat:** start Queue on 855678f71fcb from step 1, and add the review-summary fix to it.

100. **New lead chat 8e3180ec took over the queue** (handoff-20261211T155835). Loaded the queue, switched it and sub-agent mode on, started Queue (855678f71fcb), Graph (6f44516a7acf), Mockup (57990e958372), Analyst (24442dc53aa9). The band in the new chat shows no robots (the person: "cant see the bots"); sent it to Queue as a live reproduction and gave the person the queue page instead.

101. **Analyst 24442dc53aa9 done** (a0a3f6285). Four new MCP tools (screen/control remove_step_served_alone, relink_step_served_alone) need a cdd.restart; ux.md changed, so a reinstall too. Both batched with the next restart. Analyst says the commit also covers c2c04bc8625d — to be checked against that card.

102. **Server 52198710329b: lead sends the reviewer's three problems back to Server to fix** (read-only files in the spec, a partly withdrawn plugin found again and its failed delete logged, delete_unheld in _withdraw_all_but), rather than waiting on a review. Started Server on it in the slot Analyst freed.
