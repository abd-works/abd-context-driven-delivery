## Card ddf152e82905: Put the band timing log behind a switch
Signals: robot run stopped not done

**Text:** Review of 464bc569a503, problem 7: band-perf.ts and the state.set hook time every state write, walk every draw's whole tree, and rewrite ~/.cdd/queue-band-perf.log about once a second on every desktop. Make it opt-in (an env var or a setting), off by default, so the shipped band does no timing work.
**Steps:**
- [done] Failing test: with the switch off, no timing work runs and no file is written
- [done] Add the switch
- [pending] Run the plugin tests and commit
**Run** robot Queue 2026-12-11T05:17 1014 s working, stopped: waiting_on_decision, tool errors 1, commits 6, compactions 1
  - error: StepNotPlanned: item '9167b573e506' has 2 steps, so it has no step 3
  - report: I've fixed all eight review cards of [36afeab51f4f]. Each has its failing test written first, and each is committed and pushed to main. The card now ends with a `[human review]` step for the person. None of it is in their chat until they reload plugins, which I did not do. | Card | Commit | What changed | |---|---|---| | 5fa2adb6af51 | 02550c269 | When asking the engine for its sub-agents fails, the band asks again 5 s later, so a robot whose sub-agent ended no longer stays orange. | | 2d69b7282 …

## Card 2944b1d6112c: Two stories' examples of one name in one scenarios file stay apart
Signals: 2 robot runs, robot run stopped not done

**Text:** Found on card d929f8c5fa3a. Two stories in one scenarios file whose own Examples tables each hold an example of the same name (Place Order's 'Tiny Tales' and Cancel Order's 'Tiny Tales') share one graph node: an example a story shares is recorded as stories:Example:{file}:{name}, naming neither story, so the second story's row joins the first story's node, keeps the first story's cells, and its story test is written the first story's row. Same kind of clash as the scenarios of card d18279df00df: name the story in the example's id when another story of the file holds an example of that name (as StoryRecording.scenario_owner does), keep every other id, and keep the ids a fresh read gives after a rename. Failing example first in story_map_edits_spec: the shelf fixture (SHELF_EXAMPLES) with story.new_example on Cancel Order of cells book Tiny Tales.
**Steps:**
- [pending] Failing examples first in story_map_edits_spec and graph_reading_spec: two stories of one file each with an example called Tiny Tales hold two nodes, each with its own row
- [pending] Name the story in a shared example's id when another story of its file holds an example of that name (Example.record, StoryRecording), and on a story rename (ScenarioNames)
- [pending] Run the touched specs; commit --only, push; report
**Run** robot Stories 2026-12-15T03:12 832 s working, stopped: done, tool errors 4, commits 1, compactions 0
  - error: PersistentNodeNotFound: no Description at 'a-story-map-edited-through-its-tools' in cdd_guidance/practices/stories/model/story_map_edits_spec.py, as the knowledge graph reads it; the Description nodes
  - report: Card: [d929f8c5fa3a] Robot: Stories Done: you can now add an example to a story through a node tool. `story.new_example(cells, name, table)` writes it into the story's scenarios file and into each story test that writes the story, and the graph shows it straight away without reading any file again. The second question needs no fix: after a rename ends a clash between two stories' scenarios of the same name, the ids already match what a fresh read gives. Commit a34b10f0b fixed that, and its three …
**Run** lead lead 2026-12-15T03:36 70 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: PermissionError: [WinError 5] Access is denied: 'C:\\Users\\jeffa\\.claude\\cdd-chats\\b57d8a77-1faf-4cb8-a368-b471ff745129\\prompt-queue.json.19336.48240.tmp' -> 'C:\\Users\\jeffa\\.claude\\cdd-chats
**Run** robot the 2026-12-15T05:00 19413 s working, stopped: unknown, tool errors 34, commits 37, compactions 12
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: **Card 9b99bbcde8f2 is built and on main, and ready for the judge. Its repaired faults have passing examples. Validate still reports violations in the changed files, and one spec fails on main without my change; both are below.** **Card:** 9b99bbcde8f2, step 5 (the judge's verdict at 2f7c348ec) **Robot:** Stories (my last report; I end here) **Commits, all on main** - 05f307479: the card's work. - 193732d79 and one more for the guidance model: model documents. - 5f04f2f7d: two validate findings  …
**Run** lead lead 2026-12-15T05:32 167 s working, stopped: done, tool errors 0, commits 3, compactions 0

## Card f1085a819f66: Letting go of a session's graph asks for no whole clean-up
Signals: robot run stopped not done

**Text:** From card 31d5f328a751 (2f170995a): a graph let go of now cuts each node's ties, so reference counting frees it at once (106,307 nodes alive to 0 with the collector off). SessionGraph._settled_once_let_go in space/session/session_graph.py still asks SettledHeap for a whole settle each time a session lets go of its graph; that walk now finds almost nothing (0.0 s against 0.7 s) but on a busy server it leaves a whole walk waiting to run. Stop asking for it there; keep settle() for the frozen objects only if they still need freezing, else drop the call. Test first: letting go of a session's graph asks no whole walk of the settled heap (fake SettledHeap records the ask).
**Steps:**
- [pending] Failing example: let go of a session graph asks no whole walk
- [pending] Drop the whole-settle ask in _settled_once_let_go
- [pending] Run session_graph_spec and settled_heap_spec; commit --only and push; verify on origin/main
**Run** robot Board 2026-12-14T05:52 55 s working, stopped: stopped_not_done, tool errors 0, commits 2, compactions 0
  - report: Card: [f1085a819f66] Robot: Board robot (fresh one, started after the robot that wrote 1d9616674) Commits: 35eb07039 "A session letting go of its graph asks no whole walk of the settled heap: letting go cuts the ties, so counting frees it (card f1085a819f66)". It is on origin/main (count 2). The earlier card 234a32e5619a commit is also pushed; I did not copy its hash. Files, all committed: - [session_graph.py](C:\dev\abd-context-driven-delivery\space\session\session_graph.py): `_settled_once_let …
**Run** lead lead 2026-12-14T05:53 13 s working, stopped: done, tool errors 0, commits 1, compactions 0

## Card 3c1f8a1a79d6: The canvas's graph.js is too big to publish, so published explorers lose their class cards
Signals: 2 robot runs, robot run stopped not done

**Text:** Found by Mockup publishing design canvas version-6 (https://claude.ai/artifact/T3j6wJv5Jo5q1F75roVN7E). The canvas's graph.js is 75 MB, but an artifact allows 32 MiB a file and 64 MiB a call. So version-6 and version-5 were both published without it, and the story explorer's term-to-class cards cannot open on the published canvas. CanvasGraph writes the whole knowledge graph; it should write only the nodes and links the canvas's pages use (the story map's stories, scenarios and steps, the screens and interactions that show them, and the classes their terms link to). Test-first: a spec that a rendered canvas's graph.js holds only those, and stays under the publish limit for this repository's canvas. Then render and publish the next version with graph.js.
**Steps:**
- [done] Failing specs first: a canvas's graph.js holds only the story map drawn in the UX map's scope, the UX map and the carded classes, with only the facts the pages and comments read (canvas_graph_spec, project_story_canvas_s …
- [done] CanvasGraph keeps only those nodes and facts; class cards read from the drawn steps; story_canvas.md rule canvas-carries-its-graph says so; commit and push
- [done] Render this repository's canvas into version-7 with the new code (in-process, from a copy of the main session's graph): graph.js 7.5 MB, down from 75 MB; ready to publish, not published
- [in_progress] Report
**Run** lead lead 2026-12-11T22:22 48 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T23:07 1003 s working, stopped: stopped_not_done, tool errors 0, commits 1, compactions 0
  - report: Card: [3c1f8a1a79d6] Robot: Mockup Version-7 now carries its graph.js, and it is ready to publish. The file is 7.5 MB, down from 75 MB, against an artifact's limit of 32 MiB a file. I have not published it. Commits: - 61076e2a6 A design canvas carries in its graph.js only what its pages read, so it fits an artifact's 32 MiB a file (card 3c1f8a1a79d6). Pushed to main. Files (committed): - [canvas_graph.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\canvas_gra …
**Run** lead lead 2026-12-11T23:24 13 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
**Run** robot the 2026-12-13T03:44 13 s working, stopped: unknown, tool errors 0, commits 0, compactions 0
  - report: Card: [3c1f8a1a79d6] Robot: Mockup The card was already finished and reported when your stop arrived, so there was nothing left to stop. Nothing changed after that report. The chat taking the handoff starts from this. Commits: - 61076e2a6 A design canvas carries in its graph.js only what its pages read, so it fits an artifact's 32 MiB a file (card 3c1f8a1a79d6). Pushed to main. What changed: - graph.js now carries only what the canvas pages and comments on them read: - the UX map's nodes; - the  …

## Card 370801940f61: A cdd server starts without the chat's messaging token or account ids in its environment
Signals: robot run stopped not done

**Text:** From the Cleanup robot on card 05890ed7136a (79217292f): McpDaemon.server_environment (harness/mcp) passes the whole of os.environ to the cdd server, so every running server holds the starting chat's CLAUDE_CODE_MESSAGING_TOKEN and its account and organisation ids. Find which variables the server and what it starts actually need; leave out the chat's token, keys and account, organisation and session ids, test first in the daemon's spec that a server's start environment holds none of them, then fix. Never restart the live server; say in the report when a restart is needed.
**Steps:**
- [done] Find which variables the server and what it starts need: found no server code reads a CLAUDE_CODE_* or ANTHROPIC_* variable (it reads CDD_*, PYTHONPATH, PYTHONPYCACHEPREFIX, APPDATA, LOCALAPPDATA, USERPROFILE, HOME, CLAU …
- [done] Model it: ChatEnvironment in harness/process (claude_chat_process.py) names the variables Claude Code gives one chat (every CLAUDE* and ANTHROPIC_* name but CLAUDE_CONFIG_DIR) and leaves them out; CddHome.front_door_envi …
- [done] Test first in mcp_daemon_spec.py that the front door and a server behind it start with none of the starting chat's token, key or ids, keep the computer's variables and CLAUDE_CONFIG_DIR, then fix. Done, commit 4d3922ca2; …
- [done] Commit, push, and report to the lead; the running front door and server keep the chat's variables until the lead restarts them (the front door only when it is started again). Pushed 4d3922ca2 to main.
**Run** robot Cleanup 2026-12-13T19:08 311 s working, stopped: stopped_not_done, tool errors 1, commits 1, compactions 0
  - error: Exit code 1 Traceback (most recent call last): File "<string>", line 5, in <module> File "C:\dev\abd-context-driven-delivery\harness\mcp\cdd_home.py", line 125, in source raise RuntimeNotIn
  - report: Card: [370801940f61] Robot: strategic robot (pid file environment) New cdd servers, and their front doors, now start without the starting chat's token, key or ids. The servers running now still hold them until they are started again. The change is pushed to main. **Why a chat's variables can go:** nothing the server runs reads a `CLAUDE_CODE_*` or `ANTHROPIC_*` variable. What the server reads is its own `CDD_*` variables, `PYTHONPATH`, `PYTHONPYCACHEPREFIX`, the user folders (`APPDATA`, `LOCALAP …
**Run** lead lead 2026-12-13T19:13 14 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 502210db03b1: The reading spec takes the field relationship kinds from FIELD_RELATIONSHIPS
Signals: none

**Text:** Review of 1f9a67ec31b2 (4853d48ac), problem 4: graph_reading_spec.py:72-77, the helper _relationships_of_till types composition, aggregation and association again instead of importing FIELD_RELATIONSHIPS, which the commit made public so there would be one copy. Import it. Run graph_reading_spec, commit with --only and push.
**Steps:**
- [done] Import FIELD_RELATIONSHIPS in the helper, run graph_reading_spec, commit with --only, push. Done in c100b6151 (with card 2d981fb8cda1, same file): _relationships_of_till and the new _relationship_facts_of_till take the k …
**Run** robot the 2026-12-11T17:05 567 s working, stopped: done, tool errors 1, commits 3, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: All four review cards on 1f9a67ec31b2 are done, committed with --only and pushed. Each is reported below in the brief's form. Card: [bea349e7e47c] Robot: Reading Commits: 1fa99190f graph_reading_spec proves the read mark is what keeps a written relationship through a refresh (card bea349e7e47c, review of 1f9a67ec31b2 problem 1). Files: [graph_reading_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\graph_reading_spec.py), committed. - I found a case wh …

## Card 1007893c108e: CDD relies on the Windows long-path setting instead of its own switch
Signals: none

**Text:** The person's decision (2026-12-14): turn on Windows' LongPathsEnabled and drop LongPathReach (harness/graph/file_lines.py, 11bb16d6c), which sets the undocumented PEB IsLongPathAwareProcess flag on import. Remove LongPathReach and every caller and spec of it (no alias left). In its place, when a read of a path over 260 characters fails on Windows because LongPathsEnabled is 0, raise a named failure that names the path and gives the command that turns the setting on (Set-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" -Name LongPathsEnabled -Value 1, then restart Windows), so a machine without it is told how to fix it rather than missing files silently. Starts only once the person says the setting is on and Windows has restarted: check with (Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem).LongPathsEnabled first.
**Steps:**
- [done] [human review] The person turns on LongPathsEnabled and restarts Windows — answered 2026-12-14: "Accepted"
- [done] Confirm the setting reads 1 and a 262-character story file reads without the switch: LongPathsEnabled 1, RtlAreLongPathsEnabled 1, the 262-character show_only_chosen_stages... story test exists and reads in python -I wit …
- [done] Remove LongPathReach and its specs; add the named failure with the command: LongPathReach, LONG_PATH_REACH, LongPathsNotReached gone; FileLines reads the plain path and raises LongPathsSwitchedOff (LongPathsSetting, LONG …
- [done] Ran file_lines_spec, violation_spec, node_source_spec, graph_reads_spec, file_texts_spec, test_ps1_heavy_spec, scenario_file_long_path_heavy_spec: all passed; committed 3e24edfd6, on origin/main
**Run** robot Graph 2026-12-14T18:06 823 s working, stopped: done, tool errors 5, commits 2, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Graph robot: both cards are finished and pushed. Each commit is on origin/main (`git branch -r --contains` gives 2 for each). **Card [589cbdc36d95] — unit specs remove the projects they make** Card: [589cbdc36d95] Robot: Graph Commits: d45a6d8e9 Unit specs remove the projects they make: SPEC_FOLDERS.since() lets a describe remove every folder its example made in one after.each line, and ShownStoryMap keeps Far Screen's file in a folder of its own (card 589cbdc36d95) Files: - [spec_folders.py](C: …

## Card b0242b16771f: Paying owed rules keeps 95 MB of rule objects for good, and the first edit after a catch-up pays them all
Signals: none

**Text:** Found by Graph robot 24 bisecting hand_edit_memory_heavy_spec (3 of 9 over budget: first edit keeps 192 MB against 160, rises 207 against 200, rounds keep 44.8 against 40): no commit is the cause; today's .sessions/main/graph.json owes rules (RulesOwed: Clean Engineering 18 checks over 21,127 nodes, BDD 2 over 5,008, Stories 196, DDD 14), left by refreshes that run no rules (the restart catch-up since 8fbd88579, and views' read_changed_by_hand). The first edit read with its rules pays all of it, and Node.rules caches a GraphRulesCollection on every node it checks (graph.py:2026 _check_each_node -> 2050 _check_node -> 684 Node.rules -> graph_rules_collection.py:41,163), so about 95 MB of rule objects stay for good (trace: scratchpad\r24\trace-owed.txt). The lead's decision, all three: (1) a check keeps no GraphRulesCollection on a node once checked, or keeps it shared per node type, so pa …
**Steps:**
- [done] Failing example then fix: a node checked with nothing found keeps no rule objects. Done in 7adf26e8e: PracticeRuleRun._check_node calls Node.let_rules_go_unless_found, PracticeNodes.rules_let_go drops it from _ruled; pra …
- [done] Failing example then fix: the restart catch-up pays the owed rules in the kept worker, in the background. Done in c5c7de4a5: PutOffReads._caught_up saves, gives way, calls GraphReads.pay_owed_rules (a refresh of no files …
- [done] hand_edit_memory_heavy_spec measures a graph kept for itself. Done in a8823b0dc: reads the copy whole in a worker (current(True)) into its own kept folder, checks it owes nothing before the first edit, and a separate des …
- [done] Ran practice_rule_run, practice_nodes_order, rules, rule_reach, schema_conformance, judged_rule, practice_supplement_checks, rule_category, rule_scope, saved_graph, schema_rules, violation_correction, violation, explorer …
**Run** lead lead 2026-12-13T13:58 26 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Graph 2026-12-13T13:59 957 s working, stopped: done, tool errors 2, commits 4, compactions 0
  - error: CddGuidanceUnknown: No fidelity 'tdd' in CDD; CDD has: stories-story-map, stories-scenarios, stories-acceptance-tests, stories-hardening, ddd-bounded-context, ddd-model, ddd-tactics, ux-ia, ux-mockup,
  - report: Graph robot 25: both cards are done and pushed to main. Card: [b0242b16771f] Robot: Graph 25 Commits: - 7adf26e8e A check keeps no rule objects on a node it found nothing on. After a node's rules run and find nothing, `PracticeRuleRun._check_node` lets that node's GraphRulesCollection go (`Node.let_rules_go_unless_found`), and `PracticeNodes.rules_let_go` takes the node out of the ruled nodes. The rules are made again the next time someone asks for them. A node that holds a violation keeps its r …
**Run** lead lead 2026-12-13T14:14 53 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 0306b7f9302d: Opening a session works out the three areas from the graph and confirms them
Signals: none

**Text:** [decision required] From card d1966d5d81a2 step 4. When a session starts, it reads the repository's knowledge graph to work out the three areas before assuming any: the primary area from what the work adds and changes, areas impacted from nodes that link to it, areas depended on from nodes it links to. It sets them and asks the person to confirm. New work is added to the existing models, never new empty ones. The areas narrow the explorer, instructions, generate's context and validate's default reach; rules and links still run on the whole graph, and validate reaches the whole repository with one switch. Write the guidance of sessions.switch and session.set_up_roots' replacement to say so. Review for the person: opening a real session shows its three areas worked out from the graph, for a yes.
**Steps:**
- [done] Failing spec first: 6 unit examples (work out the areas from a primary area, refuse a name, the published tool) failed on GraphNodePaths having no reach, then passed
- [done] Built: SessionFilter.work_out and session.work_out_areas; GraphNodePaths.reach walks each practice's edge index (tree edges direct/gathered are no link; containers of the primary area left out; a node under another reach …
- [done] Guidance: session.set_up_areas (read the graph first, find each named or changed node by path, work_out_areas, confirm with the person, add to existing models); switch note 'Areas to set' (SwitchedSession.areas_unset) in …
- [done] set_up_areas_spec, session_log_spec, set_up_roots_spec, session_filter_spec, kanban_spec passed; commit 58d0efabe on origin/main. Not run: ticket-client.spec.ts (vitest) needs the reinstalled adapter (prompts.set_up_area …
- [pending] [human review] Opening a session now works out its three areas from the graph and asks you to confirm: is that the conversation you want at the start of a session?
**Run** robot Session 2026-12-14T19:10 687 s working, stopped: done, tool errors 1, commits 3, compactions 0
  - error: CddGuidanceUnknown: No format 'markdown' in clean-engineering-code; clean-engineering-code has: python, typescript, javascript.
  - report: Robot: Session. Two cards are shipped. The third is planned and handed back to you, because my context is past half full. Shipped: - A session keeps three areas of node paths and can edit them. - Opening a session works the areas out from the knowledge graph and asks the person to confirm them. Before the person can try either, the lead needs to run `python scripts/install.py --ide Claude`, then a cdd restart. Install publishes the new tools and the board's generated adapter (`prompts.set_up_are …

## Card 73e32fe5b805: An example proves a deleted unparseable file drops off its folder
Signals: none

**Text:** Review of 29abf656bc6d, problem 1: graph_reading_spec.py ~350-385. No example deletes an unparseable file. Removing the 'or not (self._root / relative).is_file()' clause of _decided_or_gone in code_read.py:677-690 leaves every example passing. Add an example like 'with a sibling deleted and refreshed' (line ~422) where an unparseable file is unlinked, and check that it fails with that clause removed.
**Steps:**
- [done] Added 'with a file that did not parse deleted and refreshed': the folder no longer lists it
- [done] Fails with the is_file clause removed (the only failure); restored; graph_reading_spec 78 pass; committed and pushed
- [done] Report the card to the lead in the brief's form
**Run** robot Reading 2026-12-11T09:41 337 s working, stopped: done, tool errors 0, commits 2, compactions 0
  - report: I finished both review cards. Each is committed, pushed to main, marked done on the queue and reported to the lead. - **73e32fe5b805** (e48f1c3c5): a new example deletes a file that does not parse, refreshes it, and checks its folder no longer lists it. With the "or the file is gone" check in `_decided_or_gone` removed, it is the only example that fails. I restored the file afterwards. - **886337061b2a** (dc77e2a4b): each file that does not parse is now kept as a path and a reason, apart, instea …

## Card 6c9326c23bcb: A drawing still rendering when its session lets go of the graph stops cleanly
Signals: none

**Text:** From the Memory robot on card ef3fb5c98c36 (23cc35cee): GraphReads.let_go now refuses every read of a let-go graph with GraphLetGo, but WritesAfterAnswer's drawing thread lets go of the graph's reads while it renders and takes them back after. If an edit's drawing is still rendering when SessionGraph.forget lets go of the graph (a root or work folder moves), the thread takes the reads back after the let-go and can still fail on in_graph being None. Test first in writes_after_answer_spec, with the drawing thread held mid-render while the graph is let go of. Then have the drawing stop with GraphLetGo, logged and named, or be dropped by forget before the let-go.
**Steps:**
- [done] Red example in writes_after_answer_spec (real GraphReads over a small graph): drawing held mid-render, GraphReads.let_go, then rendered. Red: drawing written, nothing logged
- [done] graph_let_go asks GraphReads.refused_once_let_go (made public) after taking the graph back; _drawn logs GraphLetGo naming the graph; _written_unchanging passes GraphLetGo on untold; EditedGraphOfModel reads a GraphReads; …
**Run** robot Graph 2026-12-13T20:46 378 s working, stopped: done, tool errors 0, commits 3, compactions 0
  - report: Robot Graph: all three cards are done, committed and on origin/main. Each fix had a failing example first. ``` Card: [f2a3244065d2] Robot: Graph Commits: 79e811ecf EditTurn refuses a thread that does not hold the turn before it lowers its count, as WaitedLock does Files: [change_log.py](C:\dev\abd-context-driven-delivery\harness\graph\change_log.py), [change_log_spec.py](C:\dev\abd-context-driven-delivery\harness\graph\change_log_spec.py) (both committed) Specs run: harness/graph/change_log_spec …

## Card fb00165f8da3: Act on "yo only care about unique names in te s me pare wtf is ithis io dont te it": Mostly safe to keep; one fault to f …
Signals: none

**Text:** [sent back] The person sent back step 6 of card [2f4fec2c8a7b]: "yo only care about unique names in te s me pare wtf is ithis io dont te it". It asked: Mostly safe to keep, with one real fault to fix first. Problems: 1. A rename can give two interactions one name. Renaming an interaction to the name another interaction on the same control already has is accepted, though adding or moving one beside a namesake is refused. Seen on the shop fixture: after "the Customer picks Dune" was renamed to "the Customer goes back", removing the original "goes back" took the renamed one, with its Dune When/Then pair, out of ux.json, while the graph kept it. The map file and the graph then disagree, and the person loses a step pair without being told. The shared rename never checks whether the new name is taken, so screens, regions and controls probably have the same gap (not confirmed). 2. Suspected, no …
**Steps:**
- [done] Read: PersistentNode.rename (harness/graph/persistent_node.py ~448) checks no name; NodeAdd.named_apart (harness/graph/node_add.py ~61) already refuses a name the parent's direct children hold (NodeNotAddable), through e …
- [pending] Failing example: renaming an interaction, a screen and a control to a sibling's name is refused, the file untouched (one table line each in ux/model/json/map_edits_fixture.py REFUSED)
- [pending] rename refuses a name a sibling under the same parent holds, through the check NodeAdd uses, for every kind
- [pending] Run the touched specs, commit, push
- [pending] [human review] Is a rename to a name its neighbour already has now refused?
**Run** robot the 2026-12-14T23:55 344 s working, stopped: done, tool errors 3, commits 1, compactions 0
  - error: Exit code 1 .retired/harness/transformers/fixtures/mm3e/actual/bdd/tests/equipment_on_a_hero_spec.py .retired/harness/transformers/fixtures/mm3e/actual/ce/src/advantage/__init__.py .retired/harness/tr
  - report: Card 400e2767a734 is done and pushed. A refresh no longer follows links that cannot lead anywhere new, and a refresh of a UX map is a little faster. Per your order I stopped there: I have not started fb00165f8da3 or ca75d1acdb0a. **Times before and after**, on a slice of this repository (its story map, its markdown scenarios files and its own UX map; no code), a refresh of the UX map, run twice each way: | What was timed | Before | After | |---|---|---| | Links between documents followed | 886 | …
**Run** lead lead 2026-12-14T23:59 37 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 7fd634e383a4: session_graph_spec: an example went over its 100 ms budget, and a warm thread raises unhandled from a mock
Signals: none

**Text:** Found by the lead after 41926542f: space/session/session_graph_spec.py failed its file once through test.ps1 -Path with "Examples over the unit budget of 100 ms, run alone", then passed 54/54 on three reruns. Every run prints "Exception in thread warm-worker-checkout-flow" with a traceback from space/session/session_graph.py:311 (_worker_warmed -> self.graph.reads.warm_worker(), a unittest.mock call raising) in the context "warmed as a start warms it, while a live chat working in its checkout has it open / it should place them while its kept worker warms". Per the slow-test rule: find the example that goes over (run with the per-example timings), fake the boundary it crosses so it answers at once, and move any real crossing to a heavy example. Make the warm thread in that context end cleanly (the mock's side effect should not raise out of a thread, or the thread should be joined and its  …
**Steps:**
- [done] Find the over-budget example and the raising mock warm: no single slow example; the top-level before.each made an ExampleHome and a session (Sessions.switch create) for every example, 40-50 ms each, most never read; the  …
- [done] Done: _session_of_its_own in the before.all of the seven contexts that read self.session; _read_once collects; threading.excepthook patched in _logged_once_the_worker_warm_raised and the raise asserted (two new examples)
- [done] Ten runs passed with no traceback; slowest example 26-32 ms; committed 1955e0e45 and pushed
**Run** lead lead 2026-12-13T13:58 26 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Graph 2026-12-13T13:59 957 s working, stopped: done, tool errors 2, commits 4, compactions 0
  - error: CddGuidanceUnknown: No fidelity 'tdd' in CDD; CDD has: stories-story-map, stories-scenarios, stories-acceptance-tests, stories-hardening, ddd-bounded-context, ddd-model, ddd-tactics, ux-ia, ux-mockup,
  - report: Graph robot 25: both cards are done and pushed to main. Card: [b0242b16771f] Robot: Graph 25 Commits: - 7adf26e8e A check keeps no rule objects on a node it found nothing on. After a node's rules run and find nothing, `PracticeRuleRun._check_node` lets that node's GraphRulesCollection go (`Node.let_rules_go_unless_found`), and `PracticeNodes.rules_let_go` takes the node out of the ruled nodes. The rules are made again the next time someone asks for them. A node that holds a violation keeps its r …
**Run** lead lead 2026-12-13T14:14 53 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card e48b9d7f40ab: A node with no line is never edited at the first line of its file
Signals: none

**Text:** Found by the Writes robot on card b79f8c85c203 (b11dc5b4d): harness/graph/saved_graph.py:197 (`self.line = int(record.get("line") or 1)`) and harness/graph/records_restored.py:79 (`int(record.get("line") or 1)`) read a saved line of 0, a node that has no line, as line 1. Any such node then looks as if it sits on the first line of its file, so a rename, description, move or removal of it lands there and changes the wrong lines. b11dc5b4d removed the cause for model cards; this keeps any other line-less node from being edited at line 1. Keep 0 as 'no line' through save and restore, and refuse an edit of a node with no line, naming it (as _own_heading_lines now does). Failing spec first: a node saved with line 0 is restored with no line, and an edit of it refuses and leaves the file as it was.
**Steps:**
- [done] Read where a saved line of 0 becomes 1: found saved_graph.py SavedNode (line, end_line `or 1`) and records_restored.py node() (`or 1`); Source.from_root already keeps 0 as no line. Edits: description, move, remove and ad …
- [done] Failing specs first: saved_graph_spec, a node saved at line 0 is read back at no line, both from the saved text (SavedNode) and from the file (RecordsRestored), red (1, 1); new harness/graph/edit_at_no_line_spec.py, a cl …
- [done] Keep 0 as no line in SavedNode and RecordsRestored.node, and refuse an own-lines edit of a node at no line in PersistentNode, naming it: done, one check PersistentNode._has_lines used by _own_heading_lines, _lines_in_cha …
- [done] Run the touched specs with scripts/test.ps1 -Path, commit only my paths, push and verify on origin/main: 6/6 files passed (saved_graph, edit_at_no_line, persistent_node, node_lines, heading_node_lines, class_named_by_its …
- [done] [review summary] 831dd4bd4 is correct: a line of 0 stays 0 through save and restore, and rename, add, description, move, removal and rendered span edits refuse a node at no line with OwnLinesNotWritten; a node on line 1  …
**Run** robot Writes 2026-12-14T04:03 341 s working, stopped: done, tool errors 5, commits 1, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Card: [e48b9d7f40ab] Robot: Writes Commits: 831dd4bd4 A node saved at line 0 is read back at no line, and an edit of a node at no line is refused, naming it (pushed; `git branch -r --contains` | grep -c origin/main gives 2) What changed: a saved line of 0 now stays 0, meaning "no line". This holds both when the graph is read back from its saved text (SavedNode) and when the file is read a record at a time (RecordsRestored.node). PersistentNode now has a single check, `_has_lines`, which three pl …
**Run** lead lead 2026-12-14T04:10 12 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

## Card 43badf4aa4c8: Low, seen by the lead: the chat bar keeps offering Fix for a failure whose fix is already reported as fixing (failure-fi …
Signals: none

**Text:** Low, seen by the lead: the chat bar keeps offering Fix for a failure whose fix is already reported as fixing (failure-fix.of answers state fixing with its root cause, for python change 117 and html change 115), so the person presses Fix again and again and each press starts a whole debug turn. A failure being fixed should show that it is being fixed, with its cause and card, and offer no second Fix until its state is fixed, reload or reinstall, or it fails again after a fix.
**Steps:**
- [done] Found it: showFailure drew a failure red with Fix without asking failure-fix.of, fixFailure sent the debug command whatever the reported stage, and the queue's failure read only final stages
- [done] failure-client.ts: a failure shown asks failure-fix.of (3 s at most) and adopts a fixing stage (yellow, cause, watched, no Fix); Fix asks again before sending; queue failure shows fixing; a done fix offers Fix again on t …
- [done] plugin test 124 pass (3 new red on old code), validate passed; committed 506eae565, pushed
- [done] Report to the lead: each chat reloads plugins to get it
**Run** lead lead 2026-12-11T01:20 20 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T01:21 169 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: **Card:** 43badf4aa4c8, the chat bar offered Fix on failures a chat already reports fixing (low) **Robot:** Dash **Commits:** 506eae565 (pushed) While a chat reports a failure as fixing, the bar now shows it yellow with its root cause and offers no Fix. Pressing Fix on such a failure no longer starts a debug turn. Each chat gets this after a plugin reload. **Cause:** the bar never asked `failure-fix.of` before drawing a failure. - A failure the bar shows itself, including one a page sends, alway …
**Run** lead lead 2026-12-11T01:24 8 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 055a899e26f5: Refresh caches drop or re-read changed, renamed and deleted files, are kept once, and are tested for staleness
Signals: none

**Text:** Review of 9a4a99728aad (1d0234e0f, 6a9f11df7, 799698a11, eed782022), problems 1 to 7. (1) cdd_guidance/practices/clean_engineering/reading/graph_reading.py:349: the _imports_read cache key leaves out the nearest tsconfig.json aliases (script_imports.py:220). Add the aliases to the key, or drop the entry when the tsconfig changes. (2) graph_reading.py:277-285 and source_code/code_reach.py:92: CodeIndex.kept_files and KeptCodeFiles.of(graph, root), also used at tdd/graph_overlay.py:63, keep the same texts twice. Share one instance. (3) code_reach.py:377-396: KeptCodeFiles keeps a renamed or deleted file's text forever and has no limit. Drop the paths a refresh reports gone or renamed, and bound the cache. (4) clean_engineering/reading/graph_reading_spec.py (eed782022): add examples that a changed file, a deleted file and a renamed file are re-read or dropped between refreshes, and check th …
**Steps:**
- [done] (1) imports kept by text also keyed by the tsconfig aliases, and the tsconfig read again when it changes; (2) one KeptCodeFiles per graph shared by the code index, CodeReach and the TDD overlay. Done, b11802f6b
- [done] (3) KeptCodeFiles drops gone and renamed files (forget_gone, called from Clean Engineering's read) and keeps at most 32768; (4) changed, deleted and renamed file examples, checked by whole path. Done, b11802f6b
- [done] (5) Stories: a scenario a story test writes names the story test among the files read, for a refresh of its markdown and of the story map alone, each failing when its branch is broken; (6) names_any counted with a fake,  …
- [done] Run the touched specs, commit with --only, push and report. Done
**Run** robot Reading 2026-12-11T11:06 620 s working, stopped: done, tool errors 0, commits 2, compactions 0
  - report: I've finished card 055a899e26f5 and reported it to the lead. All seven review problems are fixed and pushed, in commits b11802f6b and b83b6028c. **The import break the lead flagged:** for a moment, `code_reach.py` used `KEPT_FILES` before the line defining it had been written, because one edit went in as two saves. It imports cleanly again; the lead's check prints "imports ok", and I told the lead. **What changed:** 1. **tsconfig aliases:** the imports kept for each spec are now keyed by the pat …
**Run** lead lead 2026-12-11T11:16 11 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T11:17 11 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card dd03e081ec4c: The unit tier's re-run pass charges Python's full garbage collections to whichever example is running
Signals: none

**Text:** Found by Speed robot 1 on card ee63444a10da (bbe6c4e82, 3a49aed9f). Examples that take 30-53 ms alone go over the 100 ms budget at random in a whole-tier run (DDD graph_reading_spec 209 ms, class_model_trip_spec 111 ms, code_measures_spec 104 ms this time). The runner's "run again alone" pass puts up to 27 spec files in one mamba process; measured on 166 clean_engineering, ddd and ux spec files in one process, Python ran 21 full collections over 15 ms each, up to 881 ms, 4.6 s in all, each charged to the example that happened to be running. Fix it in the runner (scripts/unit_guard/budget_formatter.py or scripts/test.ps1), outside the timed part: for example gc.collect() then gc.freeze() at the start of each spec file or top-level describe, as the cdd server settles its heap once a graph is built; or fewer files per batch in the re-run pass. The budget stays 100 ms and still catches an ex …
**Steps:**
- [done] Read how budget_formatter times examples and how test.ps1 batches the re-run pass: example time starts at example._start, after the group's example_group_started and before.all, so a settle there is charged to no example
- [done] Settle the heap outside the timed part: SettledBetweenSubjects in budget_formatter (gc.collect then gc.freeze as each top-level describe starts), budget_formatter_spec red then green. 166-file process: collections over 1 …
- [done] Run the whole unit tier: run 1 found session_saves_spec leaving spinning save threads (session_spec 35 examples over), fixed; runs 2 and 3: over budget only examples that take 76-101 ms alone (cdd_home, practice_rules, n …
- [done] Commit --only, push, report: ce4dc3feb pushed
- [done] [review summary] One commit, ce4dc3feb; no correctness bug. The settle runs before each top-level describe's before.all and is charged to no example; nested describes are not settled; no spec that checks garbage collecti …
**Run** lead lead 2026-12-13T15:44 52 s working, stopped: done, tool errors 2, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
**Run** robot Speed 2026-12-13T15:44 1188 s working, stopped: done, tool errors 4, commits 1, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Card: [dd03e081ec4c] Robot: Speed robot 1 Commits: ce4dc3feb The unit tier's format settles the spec process's heap as each top-level subject starts, outside every example's time (SettledBetweenSubjects: gc.collect then gc.freeze), so a full collection is charged to no example (card dd03e081ec4c). Pushed to main. Files: - [scripts/unit_guard/budget_formatter.py](C:\dev\abd-context-driven-delivery\scripts\unit_guard\budget_formatter.py): new `SettledBetweenSubjects`. `BudgetTiming.example_group_s …
**Run** lead lead 2026-12-13T16:04 32 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
**Run** lead lead 2026-12-13T16:07 26 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

## Card 292b6f12de2b: Server log failure, low (reported by Dash): PermissionError [Errno 13] Permission denied on C:\dev\abd-context-driven-de …
Signals: none

**Text:** Server log failure, low (reported by Dash): PermissionError [Errno 13] Permission denied on C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate (2 times since 18:18 UTC on 2026-12-10). Probably a folder with the Windows ReadOnly attribute that a copy or a remove meets. Find which call raises it and fix it, or clear the attribute where it is set.
**Steps:**
- [done] Find the call: both PermissionErrors (server.log lines 14358, 14435) come from MCP graph.refresh, not a copy or removal: Graph.refresh -> GraphReads._refresh (graph_reads.py:684) -> _read_again -> GraphManifest.read_with …
- [done] Whose area: harness/graph/graph_manifest.py and graph_reads.py, Bolt's: reported to the lead, not changed. Fix to suggest: graph.refresh given a folder either reads the files under it or refuses naming the folder; FileKe …
- [done] No fix here: the code is in Bolt's area
- [done] Report to the lead
**Run** lead lead 2026-12-11T00:00 723 s working, stopped: done, tool errors 2, commits 12, compactions 0
  - error: <tool_use_error>Blocked: sleep 45 followed by: tail -5 ~/.cdd/server.log cut -c1-220 grep -c "the Person turns the Knowledge Graph app pane on in the guidance panel, its app starting\"," /c/dev/abd-co
**Run** robot the 2026-12-11T00:12 31 s working, stopped: done, tool errors 0, commits 0, compactions 0
  - report: Card [292b6f12de2b] is done without a change, because the cause is in Bolt's code (harness/graph). It is not a copy or removal, and the ReadOnly attribute plays no part. **Cause.** Both PermissionErrors (`~/.cdd/server.log` lines 14358 and 14435) come from the MCP tool `graph.refresh`. The call goes: `Graph.refresh` → `GraphReads._refresh` ([graph_reads.py:684](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L684)) → `_read_again` → `GraphManifest.read_with_added` → `FileKey._has …
**Run** lead lead 2026-12-11T00:13 155 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: InteractionNotFound: 'Guidance page · panes on and off' has no interaction 'the Person turns the Knowledge Graph app pane on in the guidance panel, its app starting'; its interactions are the Person t

## Card 109d678065c5: The kept-scans spec fails every example on main
Signals: none

**Text:** Found by Graph robot 15 and confirmed by the lead at 9fd7bb7bd: harness/graph/kept_scans_spec.py fails on main, with or without 5a09b3886. Each failure: 'Failure/Error: harness/graph/kept_scans_spec.py self.scanned.leave()' then "AttributeError: 'ExecutionContext' object has no attribute 'scanned'". The spec came with 411076401 (2026-12-12, the TDD overlay and the project's ways of reaching code take a scan's files from the last scan). Reproduce: run the spec alone with PYTHONUTF8=1 and a throwaway CDD_HOME. Find whether a before hook that sets self.scanned fails or never runs, fix the spec or the code it shows to be wrong, and make every example pass.
**Steps:**
- [done] Reproduce: done, 7 of 7 fail alone with the AttributeError in after.each
- [done] Found: before.each raised PracticesNotRegistered: Graph() makes every practice, and a run of the spec alone never imports cdd_guidance.practices; the after.each's AttributeError hid it. The code was right.
- [done] Fixed the spec in c889c3325: Graph([]), a graph of no practice; 7 of 7 pass alone and through test.ps1
**Run** lead lead 2026-12-13T10:45 66 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Workers 2026-12-13T10:46 647 s working, stopped: done, tool errors 3, commits 2, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Workers robot: both cards are done, committed and pushed to main. I made one small change outside my area, in space/session/session_graph.py (see Notes). ``` Card: [8cb4fcca706d] Robot: Workers Commits: 9f6106f8a A session let go of ends its graph's kept workers: a run of write_node_edit_to_markdown kept one for each of its 53 examples' projects at once, about 2.6 GB; the story test closes each example's project, now at most one worker at a time, held by kept_worker_lifetime_heavy_spec (card 8cb …
**Run** lead lead 2026-12-13T10:57 46 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long

## Card 4c407557d90e: Unreadable closed records never withhold an open ticket's branch; clash log matches the real owner
Signals: none

**Text:** From the review of card 98ac5f06c515 (commit 3653e79c0). (1) space/session/branch_owners.py _held_most_fully: SessionClaims.names includes folders whose record could not be read, so 'fullest' counts the unreadable name itself and the >= test holds on an exact tie. An open alpha-2 that reads fine beside a closed alpha-2 whose session.json is half written loses claude/alpha-2-cef4bc (owner_of None, logged as given to no one). The unreadable dict is keyed by name only, so the log can't say which record is broken: key it by folder. (2) An unreadable closed checkout-flow beside a readable open checkout withholds claude/checkout-flow-cef4bc, though a readable closed checkout-flow would lose it to checkout under this commit's open-before-closed step. An unreadable closed name withholds only when no open name matches the branch. (3) BranchOwners.clashes() drops a closed clash only when an open r …
**Steps:**
- [done] Failing examples, then fixes for points 1-4 and the minor point in branch_owners.py and sessions.py (committed 9cda48ce9)
- [done] Run the kanban specs and board_overview heavy spec, measure board.overview, update space/session module context (with 9bbf662b8), report
**Run** robot Board 2026-12-12T02:42 977 s working, stopped: done, tool errors 0, commits 2, compactions 1
  - report: Card: [d927cce23fca] (taken first, as asked), then [4c407557d90e] Robot: Board robot Commits: 9cda48ce9 (card 4c407557d90e, step 1), 9bbf662b8 (card d927cce23fca, plus the module-context wording for both cards). Both are pushed to main, and both cards are marked done. **Card d927cce23fca.** For each point: was 2ae588e4c already right, and what changed now. - **(0) walk-stuck heavy examples.** Not fixed at 2ae588e4c; 2ae588e4c caused it, and it is fixed now. Two things combined: - Since 2ae588e4c …

## Card e9d774c7718a: FileTexts says its future-time limit, and its spec needs no timing luck
Signals: none

**Text:** Review of cards b751eb8d5e51 and b65b792649cc (7c2818c23): (1) harness/graph/file_texts.py:199, _kept_stamp's docstring: say that a file dated in the future is trusted, so a same-size save that sets its time back to the same future value goes unseen. (2) harness/graph/file_texts_spec.py:189: the comment 'cannot share a time with a save made since' is too strong; say an ordinary save is dated by the clock. (3) file_texts_spec.py:179: the clock-tick example still assumes under 100 ms passes between os.utime and self.texts.of; make it independent of timing, for example by giving FileTexts the clock it reads (a parameter its spec can fix) instead of patching, which also removes (4) the patch of the private _read at :192 if the read can be counted another way. (5) :6 import order: from pathlib before from unittest.
**Steps:**
- [pending] Docstring and comment say the future-time limit plainly
- [pending] The clock-tick example passes whatever the machine's load (a fixed clock), and no private name is patched
- [pending] Run file_texts_spec and drawn_again_spec five times; commit --only and push; verify on origin/main
- [done] [review summary] 5b87a3a37 does what the card asked: FileTexts takes a clock (default time.time_ns) that _kept_stamp reads; its docstring states the future-time limit; the spec uses fixed clocks, patches no private name, …
**Run** robot Drawings 2026-12-14T04:08 33 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: Card e9d774c7718a is done and pushed as 5b87a3a37960c0ac4397cb78a484d74732a66563. `git branch -r --contains` for that sha gives 2 origin/main matches, as asked. I did not set steps on the card; I marked the card done directly. Changes, in `harness/graph/file_texts.py` and `harness/graph/file_texts_spec.py`: - **(1) Docstring:** `_kept_stamp` now says a file dated in the future is trusted, so a same-size save that sets its time back to that same future value goes unseen. - **Clock parameter:** `F …
**Run** lead lead 2026-12-14T04:09 6 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

## Card de9193decd78: Views answer from names until they open what they show
Signals: none

**Text:** Part 3 of card 300fb6bcbc31. Views that answer from names alone until they open what they show: ux.render_story_canvas, render.answer_board_comment, the e2e review story tree, a code format's model (practice_formats.py:853). Story tests takes session.area_nodes and a file's cross-file violations.
**Steps:**
- [done] Checked each view against the code: already done by earlier commits. ux.render_story_canvas opens the files toward each story in scope and the documents they link (StoryCanvasGraph, 441e28aa3, d693ac0fe); render.answer_b …
**Run** robot Graph 2026-12-16T03:40 375 s working, stopped: done, tool errors 2, commits 1, compactions 0
  - error: Exit code 1 Out-File : Could not find a part of the path 'C:\Users\jeffa\AppData\Local\Temp\claude\s\131114921506\scratchpad\graph-300fb\run1.txt'. At line:1 char:779 + ... t.py 2>&1 | Out-File -E
  - report: Graph robot, handing off at about half context. Cards 300fb6bcbc31 and its parts 3 to 6 are done. Part 2 (fc5bca368981) is blocked on a node tool. Card a8a4d9d9dfb9 is started: its first step holds what I read. A fresh robot should start a8a4d9d9dfb9 at step 1, then take 40cea6d3398b, 33c0429ed024, 255fd06e2b10, 8407562ace23 and 171c6d1d8bae. I split 300fb6bcbc31 into one card per part and queued them for Graph right after it: fc5bca368981, de9193decd78, b0c15d7f849f and 4a865abfa95a. Part 6, 9f …

## Card f7bd13ba6cb7: [decision required] Medium, issue #184 (report .sessions/main/debug/debug-20261211T014500.md): every non-JSON format of  …
Signals: none

**Text:** [decision required] Medium, issue #184 (report .sessions/main/debug/debug-20261211T014500.md): every non-JSON format of the UX map (drawio, whiteboard, html) refuses every UX node edit. Change 115 (set_interaction_pair on guidance-page/guidance-page-check-cdd-server-health-in-chat-bar, harness/.context/ux/ux.json) fails for all three: "<format> cannot write one JsonScreen's own lines yet" (persistent_node.py:1025). Fix once, for every format: (1) an edit of a fact a format leaves out (each fidelity's leaves_out, or no writer and nothing of it held) passes that format, decided in one place, not per format; (2) the UX formats write the edits they hold (screen, region, control names, order, add, remove) on the node's own lines, or redraw that one screen. Commit message ends "Fixes #184".
**Steps:**
- [done] (1) One decision for every format: PersistentNode.write_in passes a change whose one fact (fact_edited: an edit_field's field, description, order; UX interaction tools name 'interactions') the format's adapter lists in f …
- [done] (2) Each UX format that holds the edited fact: html (another fidelity's mockup page) passes an interaction edit on a node it does not place; drawio draws a move again (heavy example written, not run); whiteboard leaves o …
- [done] Unit specs: left_out_edits_spec (13), whiteboard/json/html node edits, interaction_tools, drawio_ux_map, ux_map, graph_reading, render_onto_existing, persistent_node, drawn_again all pass. Still to run: drawio_node_edits …
- [pending] [human review] After cdd.restart and graph.synch, change 115 (set_interaction_pair on guidance-page/guidance-page-check-cdd-server-health-in-chat-bar) leaves the chat bar and later UX node edits write in drawio, whiteboa …
**Run** lead lead 2026-12-11T01:17 60 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T01:18 843 s working, stopped: done, tool errors 0, commits 1, compactions 1
  - report: **Card:** f7bd13ba6cb7 (issue #184) **Robot:** Scout **Commits:** 31c956233 is pushed to main, and its message ends "Fixes #184". Change 115 will stay in the chat bar until the server is restarted with `cdd.restart` and `graph.synch` is run. The fix is on main, but that change is still waiting in the log. **What changed:** - **(1) One decision for every format:** - `PersistentNode.write_in` now skips a format when that format leaves out the one fact the change edits. - Each node says which fact  …
**Run** lead lead 2026-12-11T01:18 16 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T01:28 15 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card c65adca59432: A ticket never pushes or closes a branch it doesn't own; keeps its worktree through renames, switches and rebases
Signals: none

**Text:** From the review of card b89ac7419536 (commit d0a3ba743). (1) space/session/session_checkout.py:55-59: `return candidates[0] if len(candidates) == 1 else named` falls back to the branch named as the ticket even when another ticket owns it (gamma recorded 'alpha') or two records clash over it, so ticket.branch, TicketCheckout.branch and work_branch (space/kanban/ticket_checkout.py:99-113) give alpha that branch and alpha's push or close commits, merges or pushes gamma's or the clashed branch. TicketCheckout.worktree (ticket_checkout.py:119) looks up board.worktrees.get(self.branch), not own_worktree, so the board still shows the worktree on alpha's card while own_worktree says none. In a clash, push/close act on a new empty branch while the work stays on claude/alpha-…, and nothing tells the person. Fall back to the named branch only when no one else owns it; route TicketCheckout.worktree  …
**Steps:**
- [done] Check each review point against 3653e79c0 and write the failing examples: ticket card worktree and refused close/activate, renamed, switched and detached worktrees, chat in a detached worktree
- [done] branch_refused on SessionCheckout and the ticket card; TicketBranchNotOwnedError on activate and close; card worktree through own_worktree
- [done] Keep a recorded worktree whose branch is nobody's or none; list detached worktrees; chat in one finds its ticket by record
- [done] Run the changed specs and story tests, compare board.overview with HEAD, update module-contexts; commit --only and push (2ae588e4c)
- [done] [review summary] Reviewed 2ae588e4c. Fine: folder matching, empty branch names break no caller, speed about 5% slower (acceptable). Problems: (1) session_checkout.py:82-84: a ticket whose own branch is fine but whose rec …
**Run** robot Board 2026-12-12T02:32 542 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: Card: [c65adca59432] Robot: Board robot Commits: 2ae588e4c on main, pushed. I re-read the robot brief first; it has not changed. What changed: a ticket now refuses to open or close when the branch it would work on is not its own, its card shows no worktree and says why. Points (1) to (3) were not fixed by 3653e79c0 and are fixed now; (4) was already fixed. The board app does not yet show the reason on the card (see open questions). (1) A ticket fell back to a branch it does not own. - In a clash …
**Run** lead lead 2026-12-12T02:41 44 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
**Run** lead lead 2026-12-12T02:42 138 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: Input validation error: 'session' is a required property This tool's input schema was not in your prompt when you called it. The input schema is: {"type":"object","properties":{"session":{"type":"str

## Card f7f29db9fedf: Open design canvas links at their step in play mode
Signals: none

**Text:** Medium, from the person via chat 95015c6b ("they don't open in play mode so it doesn't help"): a design canvas link in a queue decision should open the canvas in play mode on the story explorer path the step names. Scout made the canvas explorer read #story~<path> from its address (4f969204d) and the band build such links (f54bcf760); the lead renders and publishes the canvas and checks the link live.
**Steps:**
- [done] Find whether a canvas address can open play mode itself. Found live: launch {view: focused, file: screens/explorer.dc.html} opens play mode for any address the host does not recognise, and the canvas page keeps that addr …
- [done] Story canvas launches focused on the explorer (DesignCanvas.launch_in_play), spec first. 2268bd996
- [done] Explorer reads #node~<key> (NodeLink, nodeKey); #story~<path> taken out; rule and heavy spec updated: story_canvas_spec 93 pass, story_explorer_heavy_spec 83 pass. 2268bd996
- [done] Band builds <canvas>#node~<key> and drops the switch-to-play-mode note: sent to chat 95015c6b, which owns the band
- [in_progress] Render and publish the canvas, open a node link live in play mode at its step
**Run** lead lead 2026-12-11T00:49 100 s working, stopped: turn_ended, tool errors 3, commits 4, compactions 0
  - error: ChatNotConnectedError: chat '95015c6b-888e-4799-97a9-8ae0278642ef' is not connected: is the cdd-board mod loaded in it? This tool's input schema was not in your prompt when you called it. The input s
**Run** lead lead 2026-12-11T00:54 27 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T00:55 591 s working, stopped: done, tool errors 4, commits 3, compactions 0
  - error: javascript_tool failed: TypeError: Failed to fetch at It (https://assets-proxy.anthropic.com/claude-ai/v2/assets/v1/frame-shell-CaA57_uV.js:1:66928) at Object.apply (https://assets-proxy.anthr
  - report: Card f7f29db9fedf is done in code, but nobody has yet confirmed a link actually reaches the story explorer on the live canvas. The claude.ai artifact page does pass part of its address through, but the canvas writes over it as it opens. The explorer page can't turn on play mode itself, so the person still has to. What I found in the browser, on canvas `WTkg8JehaEQkTV1PXQYrGc`: - **What passes through:** only a plain `#name` made of letters, digits and `. _ : ~ -` reaches the canvas frame's addre …
**Run** lead lead 2026-12-11T01:49 13 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T02:48 37 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T02:51 90 s working, stopped: turn_ended, tool errors 0, commits 1, compactions 0
**Run** lead lead 2026-12-11T04:21 1011 s working, stopped: waiting_on_chat, tool errors 7, commits 1, compactions 0
  - error: Input validation error: 'Run story_explorer_heavy_spec' is not of type 'object' This tool's input schema was not in your prompt when you called it. The input schema is: {"type":"object","properties":

## Card f4784aebb24b: Two chats refreshing the same files both get Refreshed
Signals: none

**Text:** Found by the lead running harness/graph/graph_build_heavy_spec.py after Bolt's cards 1e2693a5c20b and dfe7152b635a: 1 of 17 failed in 299 s. 'the cdd server while several chats refresh the one graph their session holds it should finish every refresh' (graph_build_heavy_spec.py:431): of the two refreshes of ddd/model/nodes.py ddd/reading/graph_reading.py, one answered {"message": "The 2 files are held as they are now, so nothing was refreshed."} where the spec expects "Refreshed 2 files." for both. All other pairs answered Refreshed 2 files. Not yet known whether it fails before ce6cee72f too.
**Steps:**
- [done] Find whether it fails at ce6cee72f's parent and read the refresh path: the answer comes from RefreshedFiles.hold in GraphReads._refreshed_once (ae7ed543c, 2026-12-05, Ripple-3), long before ce6cee72f; none of Bolt's card …
- [done] Held is the right answer: the heavy spec's expectation (written 2026-11-08, before RefreshedFiles) is wrong; graph_spec.py:1468 already covers the held answer as a unit example, so no new unit example
- [done] Fix the heavy spec: _counted_as_refreshed counts a chat's later held answer as refreshed and still fails a held first answer; helper checked by itself, heavy spec not run (lead's); committed afb15791b, pushed
**Run** robot the 2026-12-11T05:13 104 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: Card: [f4784aebb24b] Robot: Bolt Commits: afb15791b The several-chats refresh heavy spec expects what RefreshedFiles answers (card f4784aebb24b) Files: [harness/graph/graph_build_heavy_spec.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_build_heavy_spec.py#L72) (committed) Specs run: - I did not run graph_build_heavy_spec (yours to run). - Since the module cannot be imported outside mamba, I checked the new helper `_counted_as_refreshed` on its own: it counts a held second answer as  …

## Card 5a3e470bceeb: A queue step's direction naming tdd is refused, though TDD is a practice supplement robots work under
Signals: none

**Text:** Found by the lead in ~/.cdd/server.log before 12:25Z: a queue call with a step direction practices ["tdd"] was refused: "tools.prompt_queue.cdd_direction.CddGuidanceUnknown: No practice 'tdd' in CDD; CDD has: stories, ddd, ux, clean-engineering, bdd." (tools/prompt_queue/cdd_direction.py:59, practice_named). The TDD supplement (cdd_guidance/practices/tdd/tdd.md) supplements every implementation fidelity and robots name it on their steps. Decide from the practice catalogue whether a supplement belongs in a direction: either accept supplements such as tdd in a step's direction, or make the refusal say that tdd is a supplement and which practice's fidelity to name instead. Test-first in cdd_direction's spec.
**Steps:**
- [done] Failing examples in cdd_direction_spec: a step naming tdd keeps it, marks it, reads 'TDD'; tdd beside Clean Engineering code; a refusal lists supplements
- [done] Decided from the catalogue and robot-cdd-tools.md (a step about tests alone names tdd): accept supplements. _HeldPractices reads PRACTICE_CATALOGUE.supplement_classes beside the practices for practice_named and practice_ …
- [done] Ran cdd_direction_spec and tdd_spec: pass. Committed d1a66cf7f and pushed
**Run** lead lead 2026-12-13T13:37 141 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Fixes 2026-12-13T13:40 611 s working, stopped: done, tool errors 9, commits 3, compactions 0
  - error: Exit code 1 with an earlier call still running when a later call saves its report âœ— it should keep the earlier call's checked graph for it to read expected: False to be true
  - report: Fixes robot: all three cards are done and pushed. Each fix had its failing spec written first, and every spec I ran passes. ``` Card: [2b40b87b69e9] Robot: Fixes Commits: 5b69a8bcd A validate's checked graph stays while the validate still reads it Files: [report_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\actions\validate\report_files.py), [report_files_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\actions\validate\report_files_spec.py) (new), [checked_graph.py](C:\dev\a …
**Run** lead lead 2026-12-13T13:50 148 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 0d9abe774e6d: High, found by Bolt (data loss, on HEAD too): a live story.move_before of the story on a file's last line deletes its ep …
Signals: none

**Text:** High, found by Bolt (data loss, on HEAD too): a live story.move_before of the story on a file's last line deletes its epic's heading. On "# (E) Sell Books / ## (E) Pay / ### (S) Shopper --> Pay By Card / ## (E) Fill Cart / ### (S) Shopper --> Add Book / ## (E) Gift Wrap / ### (S) Shopper --> Wrap Book", story.move_before(read_path sell-books/gift-wrap/wrap-book, other sell-books/fill-cart/add-book) leaves Wrap Book under Pay after a blank line and "## (E) Gift Wrap" gone; a following epic.remove of sell-books/gift-wrap raises AttributeError: 'NoneType' object has no attribute 'group' at outline_node_lines.py:97 (via heading_node_lines.py:190 _span_with_under). With another epic after Gift Wrap it comes out right. Likely the move's own-line write (moved_before / HeadingNodeLines) at the end of a file.
**Steps:**
- [done] Spec: Bolt's repro in outline_node_lines_spec and story_map_edits_spec (story.move_before then epic.remove), the file keeps every heading and the story lands before Add Book
- [done] Fix: HeadingNodeLines.moved_before takes the line above a file's last lines as a blank only when it is blank, so a listed story moves alone
- [done] Unit specs; commit a9183e99b
**Run** lead lead 2026-12-11T01:29 164 s working, stopped: done, tool errors 1, commits 1, compactions 0
  - error: CellDrawnWithoutPath: the drawio adapter drew the cell 'interact-with-generated-content-using-guidance-panel/track-changes-in-git' without saying which node it draws (DrawnPaths.drawn), so a rename ca
**Run** robot the 2026-12-11T01:30 1892 s working, stopped: done, tool errors 0, commits 3, compactions 0
  - report: Waiting for your go-ahead on the restart before re-applying the patch. Nothing on card c2d6d17c39bf (#183) is committed yet. **Where things stand:** - My work on c2d6d17c39bf is saved as a patch and reversed. My three files are back at HEAD: `story_folder_moved.py`, `story_files_moved_in_graph.py` and `opened_story_map.py`. When you say go, I apply it again with `git apply`. - I wrote a new spec, `story_folder_moved_spec.py`, while waiting. Without the patch it fails, so I'll run it only after r …

## Card ca36be47d139: Tidy the kept report and runtime reads after review
Signals: none

**Text:** From the review of Dash's card 8c8d2903264e (commit 661cfb32d): (1) HeldJsonFile (harness/mcp/cdd_home.py:68, harness/installation/json_file.py:126) keys only on modification time and size, with no re-read of a file written in the last 2 seconds as ReportReadings has, so a runtime.json rewritten within one file-time tick at the same size keeps the old answer; (2) ReportReadings._kept (space/session/validation/validation_report.py:190-211) never drops an entry whose report file is gone; (3) two new examples pass without the fix (server_lanes_spec 'withdrawn since it was read', validation_reports_spec 'newest report has since been given its result'); add one that rewrites a held runtime.json with different content of the same size and sees the new value.
**Steps:**
- [done] Failing examples first, replacing the two that passed without the fix: a runtime.json written again in the moment it was read with as many bytes is answered from the second write (server_lanes_spec); a report removed and …
- [done] One settle rule in harness/process/file_settling.py (is_settled, 2 s): HeldJsonFile reads a file that recent again on every read, or once per answer; ReportReadings forgets a report its folder no longer lists or that is  …
- [done] Touched unit specs pass (110), kanban_tools_spec + session_spec together 506; committed b67c5734f and pushed
- [pending] [review summary] No correctness bugs or rule breaks; harness imports nothing from space; the new examples fail without the fix. Minor: (1) a file written constantly is never settled, so HeldJsonFile reads it every time d …
**Run** robot the 2026-12-11T05:04 430 s working, stopped: done, tool errors 0, commits 2, compactions 0
  - report: Both cards are done and pushed. Neither needs a restart, and I restarted nothing. ``` Card: [e5301884d7eb] Robot: Dash Commits: 06423c597 session_spec: the guidance selection with every practice switched off switches its stages off too, rather than leaving them unchosen Files: [space/session/session_spec.py](C:\dev\abd-context-driven-delivery\space\session\session_spec.py#L1839) Specs run: kanban_tools_spec.py and session_spec.py in one process: 506 pass (2 failed before the fix); session_spec.p …
**Run** lead lead 2026-12-11T05:12 61 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

## Card e349fff8331d: From chat 95015c6b, medium: its chat bar showed "Following the other windows failed: Failed to fetch" (context "Keeping  …
Signals: none

**Text:** From chat 95015c6b, medium: its chat bar showed "Following the other windows failed: Failed to fetch" (context "Keeping the Files app in step with the other windows"), probably during the 00:06Z or 00:22Z cdd.restart. The Files app page polls windows.since / windows.join (harness/windows); a fetch refused while the server restarts is reported as a failure at once. Expected: a refused fetch during a restart is retried quietly until the server answers again, and the bar reports a failure only when the server stays unreachable (follow how the chat bar's check-ins wait out a restart). Fix, spec (Flow A: reproduce with a real restart, then a unit spec with a fake fetch), then answer chat 95015c6b.
**Steps:**
- [done] Find the follow loop: WindowSync in harness/graph/app/sync/window-sync.ts (used by the Files app page and the graph app) reported every failed join/follow at once, one a second
- [done] Reproduced over real HTTP: WindowSync against a local server stopped 4 s reported 4 failures ('fetch failed'; Chromium says 'Failed to fetch'). Script dash-894/follow-repro.mts in the scratchpad
- [done] Fix (7a1990101): keepFollowing counts failed asks in a row like the chat bar's check-ins, shows the tenth once with its reason, resets once one answers; person actions still show at once. After: 4 s outage no failure, 13 …
- [done] Specs: window-sync.test.ts 11 pass (5 new, seen red on the old code). No heavy spec for the real crossing: TS app has no heavy tier; repro script kept in scratch
- [done] Report to the lead: rebuild the Files app and graph app pages
**Run** lead lead 2026-12-11T00:20 15 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T00:20 402 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: Card [e349fff8331d] is done (robot Dash). A window that loses the server during a restart now keeps asking quietly, and shows a failure only once ten asks in a row have failed. **Cause.** The loop is `WindowSync` in [harness/graph/app/sync/window-sync.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\sync\window-sync.ts), which the Files app page, the knowledge graph page and the practice explorer all use. Every join and follow it made by itself (one a second) went through a helper that s …
**Run** lead lead 2026-12-11T00:25 195 s working, stopped: done, tool errors 0, commits 1, compactions 0

## Card 01154169fdf0: Change which entity is the root
Signals: none

**Text:** Split from 2fb590f8163a. One tool changes which entity is an aggregate's root, the old one staying an entity, in every format. Settle with graph_reading_spec's 'should hold two roots, the code's and the card's'. Failing spec first; each edit under its time target (5 s). After the install.
**Steps:**
- [done] Read what is there: aggregate.change_root exists since a5b7b1964 and already writes the card and the code (proven by a scratch run of the new example: both files, no drift, 0.13 s). Gap found: an aggregate holding two ro …
- [done] Failing examples first: domain_edits_heavy_spec 'of an aggregate that holds two roots' (keeps the root named, the other an entity; repository keeps it and is called after it), and block_in_code_and_card_heavy_spec 'shoul …
- [done] change_root settles two roots: unmarks every other root, marks the root named again so the graph reads the aggregate's events onto it, relinks and renames the repository. Pushed 7660a9736; nodes_spec passes
- [done] The exactly-one-root finding and ddd.md name aggregate.change_root as the way to settle two roots; ddd_rules_spec and DDD graph_reading_spec pass; pushed 5039179c0. Heavy specs for the lead: domain_edits_heavy_spec, bloc …
- [done] [review summary] Probably safe to keep: aggregate.change_root now settles an aggregate holding two roots, keeps the named one, makes the other an entity, and renames the repository after the new root. Only read, not run. …
**Run** lead lead 2026-12-15T00:03 237 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
**Run** robot  2026-12-15T00:20 909 s working, stopped: done, tool errors 6, commits 4, compactions 0
  - error: CddGuidanceUnknown: No format 'markdown' in ddd-tactics; ddd-tactics has: python, typescript, javascript.
  - report: I'm handing back three finished cards. My context is near half full, so the next robot should take your other DDD cards from d01e04fa8975. All three cards are pushed. I ran only the unit specs they touched, and I ran none of the heavy specs. Card: [d000db861057] Robot: Domain design Commits: 1ba5e69b0 The one-root rule's untested cases have examples (card d000db861057): ... Files: [ddd_rules_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\rules\ddd_rules_spec.py), [ddd.md] …
**Run** lead lead 2026-12-15T00:36 124 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long

## Card ae8177b9ed81: From chat 95015c6b, high: the Files app's plain listings wait on the graph load. session.all_files, ticket.root_files an …
Signals: none

**Text:** From chat 95015c6b, high: the Files app's plain listings wait on the graph load. session.all_files, ticket.root_files and session.file each gave no answer for 10 minutes ("The cdd server is not connected: no answer within 10 minutes (The operation was aborted due to timeout)") while the first graph load after a restart was reading changed files, and while every load failed with NoStepPair (fixed in b4e2136a8). Expected: listing and opening files never waits on the graph load, or each call reports its progress every 10 s; a failed load fails the call at once with its reason. Check after the b4e2136a8 restart whether they still hang.
**Steps:**
- [done] Checked live now (graph loaded): session.file 0.6 s; session.all_files still over 115 s (75 s earlier). Cause: every listing decides each file's fidelities, which reads the graph: SessionFiles._placed -> _held_by_fidelit …
- [done] Fixed in space/session (20647deff): session.all_files names no fidelity, so All files never touches the graph; the Files app reads none from it. ticket.root_files and session.file still wait on the graph: harness/graph's …
- [done] session_files_spec 74 pass: All files lists every file with SessionGraph.graph raising, names no fidelity (2 new examples, red on the old code)
- [done] Report to the lead: Bolt needs a wait on the graph's reads lock (not only the warm thread) to report progress every 10 s, and a failed first load to fail waiting calls at once; restart needed for the fix to go live
**Run** robot the 2026-12-11T00:31 1386 s working, stopped: done, tool errors 1, commits 3, compactions 1
  - error: <tool_use_error>Blocked: sleep 45 followed by: cat "C:\Users\jeffa\AppData\Local\Temp\claude\d1ee648ce3660209\e0e3aa50-5972-4cdb-9d00-9426acc44a9c\tasks\b8d9jgyn1.output". To wait for a condition, use
  - report: I finished all three remaining cards: ae8177b9ed81 and ce34a8e0f9ae with code changes, and 6f27fca2d8c6 as a consequence of the first. All three are marked done. Unit specs pass; I ran no heavy or e2e specs. --- **Card:** ae8177b9ed81, file listings hung while the graph made its first read (high) **Robot:** Dash **Commits:** 20647deff **What I found, checked live after b4e2136a8:** - `session.file` answered in 0.6 s, so it no longer hangs. - `session.all_files` still took over 115 s, against 75  …
**Run** lead lead 2026-12-11T00:36 389 s working, stopped: done, tool errors 1, commits 2, compactions 0
  - error: Exit code 1 (Bash returned no output)
**Run** lead lead 2026-12-11T00:54 27 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card c13e024f9ee0: Finish story moves for TypeScript, JavaScript and the spec fixture
Signals: none

**Text:** Low, found by Quill (c2d6d17c39bf): (a) TypeScript and JavaScript story test blocks move through the same code as Python but no example ran them; (b) the shared spec project's put_back deleted files while the graph's kept text still remembered them; (c) a moved story's new own file got no whole-file node until the graph next read it.
**Steps:**
- [done] A move example for TypeScript and for JavaScript story test blocks; relative imports rewritten for a move to another depth (block and whole folder)
- [done] put_back clears the graph's kept text of the files it deletes
- [done] The new own file of a moved story gets its File node at the move (markdown already did; story test gets its BDD Spec)
- [done] Unit specs; commit
**Run** lead lead 2026-12-11T02:39 29 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T02:39 472 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: Card c13e024f9ee0 is done, committed and pushed to main as 9c2ce05c3. My first report to the lead gave the wrong commit id (5c1c1d0a4), and I've sent a correction. **(a) TypeScript and JavaScript move examples.** Both now run in `story_map_edits_spec.py`. The TypeScript story moves one level deeper and the JavaScript one stays at the same depth. - Writing them found a real bug. A TypeScript or JavaScript story test imports its step library by a relative path such as `"../../../story-test"`, and  …
**Run** lead lead 2026-12-11T02:47 18 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T02:48 37 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T02:51 90 s working, stopped: turn_ended, tool errors 0, commits 1, compactions 0

## Card 9cf32dcf8ae7: A rule cleared of its findings finds again on lists and sets of its own
Signals: none

**Text:** From the review of card 1e44d8314d0e (1615e4d54): harness/graph/judged_rule_spec.py has no example for GraphRule.forget_found followed by a new finding or a restored violation, the one path the change newly touches, and its 600-byte measure covers only a rule just made. Add examples: after forget_found a rule holds the shared empty values again (and measures under the same budget); a finding recorded after it is kept on its own list and sets and is not seen by another rule that found nothing. Red first where it can be.
**Steps:**
- [done] Examples in harness/graph/judged_rule_spec.py ('a graph rule cleared of what it found on its node'): holds no violation, no list or sets of its own (under 600 bytes), keeps the same finding again, once, a fresh rule stil …
- [done] Ran judged_rule_spec (22 pass), commit 75543bddf pushed, report
**Run** robot Reading 2026-12-13T20:17 497 s working, stopped: done, tool errors 4, commits 4, compactions 0
  - error: CddGuidanceUnknown: No format 'code' in bdd-development; bdd-development has: python, typescript, javascript.
  - report: All three Reading cards are done, committed and pushed to main. I made no scratch folders, and none of the test runs reported anything left behind. ``` Card: [a5deafdcd419] Robot: Reading Commits: 4bdede7da graph_catch_up_spec holds GraphReads._whole_checks_opened's wiring into pay_owed_batch: a rule owed by its name that checks no whole practice, such as a node rule, is paid with the practice's next batch and takes no batch of its own ... 16bfbde30 What a catch-up batch carries is written down: …

## Card b88d468e3b24: A saved graph written with spaces restores as fast as one without
Signals: none

**Text:** From the Analysis robot on card bc66e38cdd21: JsonPartsRead restores a saved graph written with spaces after its separators in 13-73 s instead of 0.04-2.1 s, because each of thousands of decode errors scans the text before it (str.count, str.rfind). CDD writes none itself, so it blocks nothing today. Test first with a timed unit example on a small spaced file, then skip whitespace without raising or without the scan.
**Steps:**
- [done] Reproduce: found. JsonPartsRead._parts_until_closed broke at white space, so each item of a spaced array went the slow way through a JSONDecodeError, whose line and column count the text before it: quadratic. 8,000 nodes …
- [done] Timed examples in harness/graph/json_parts_spec.py ('written with spaces, read from its text in one piece'), red first at about 60 times the compact read
- [done] Fixed: _parts_until_closed steps over white space around each item in its loop (8,000 nodes now 12 and 14 ms; 50,000 nodes 0.11/0.12 s against 0.08 s compact). Module context names no compact-only read, left as is
- [done] Ran json_parts_spec (23 pass), commit 9807f372d pushed, report
**Run** robot Reading 2026-12-13T20:17 497 s working, stopped: done, tool errors 4, commits 4, compactions 0
  - error: CddGuidanceUnknown: No format 'code' in bdd-development; bdd-development has: python, typescript, javascript.
  - report: All three Reading cards are done, committed and pushed to main. I made no scratch folders, and none of the test runs reported anything left behind. ``` Card: [a5deafdcd419] Robot: Reading Commits: 4bdede7da graph_catch_up_spec holds GraphReads._whole_checks_opened's wiring into pay_owed_batch: a rule owed by its name that checks no whole practice, such as a node rule, is paid with the practice's next batch and takes no batch of its own ... 16bfbde30 What a catch-up batch carries is written down: …

## Card 74623e2c9bba: Stories relinks only the steps a refreshed file reaches
Signals: none

**Text:** Found by Graph on card e0f2a0c3ad2f (#187): in a one-file refresh of the real graph, Stories' StoryLinks relinks every step, about 12 s, because Stories reads again after Clean Engineering reads. Make StoryLinks relink only the steps whose links reach the refreshed file's nodes, with a failing unit spec first, and measure the refresh again.
**Steps:**
- [done] Find why a one-file refresh relinks so many steps. Found: RelinkedSteps._code_names took every class and member name Clean Engineering read now, and a step's code includes the story test's imports above it, so any step n …
- [done] Failing unit spec in stories/model/relinked_steps_spec.py: a body edit in order.py keeping every name relinks only steps of story tests whose steps reached that file's code (failed: 36 extra steps)
- [done] Done 63f52805a: RelinkedSteps uses names_declared_differently (clean_engineering/reading/relinked_files.py, the counting part of changed_names, which RelinkedFiles keeps): class and member names declared a different numb …
- [done] Measured in the kept worker: StoryLinks.link 10 s -> 0.02 s; whole check of json_parts.py 60 s -> 51 s
**Run** robot Reading 2026-12-11T08:05 3070 s working, stopped: done, tool errors 1, commits 7, compactions 1
  - error: <tool_use_error>Blocked: sleep 120 followed by: cat /c/Users/jeffa/AppData/Local/Temp/claude/s/839203476700/scratchpad/prof1.txt head -5. To wait for a condition, use Monitor with an until-loop (e.g.
  - report: All three cards are done, but the one-file check (`json_parts.py`, after a warm refresh) still takes about 25 s of worker time, so it misses the 10 s budget. Most of what is left is outside my code area, so robot Graph has to cut its part before the budget can be met. Before card 1 the check took 67 s. Measured with py-spy on the kept worker, card 3 cut: | Part | Before | Now | |---|---|---| | ComparedFacts | 4.5 s | 1.9 s | | CodeRead | 3.9 s | 1.0 s | | Code-use rules | about 5 s | 1.2 s | Wha …

## Card 81a03d844366: Rule reach misses facts on a practice's root, and a folder load leaves .context nodes unlinked
Signals: none

**Text:** Found by Reading robot 4 (95bfd8aff, 6c8006f55). (1) RuleReach.setting_fact (harness/graph/rule_reach.py) ignores facts set on a practice's root node, because PlacesHeld leaves the root out, so a root fact such as imported_classes_outside never reaches a rule's EarlierReads; the code_use rules read that fact and can skip a re-check when only a root script's imports changed and the module's public_classes did not (95bfd8aff covers ModuleExposure through ComparedFacts only). Reproduce: practice_from_files with left/graph.py plus run.py importing Node, rewrite run.py, refresh ["run.py"], and setting_fact on clean_engineering:Practice:.:clean_engineering reports not held before. (2) On a load of a folder, nodes_read_now (harness/graph/graph.py about line 1432, through PracticeLoading.from_root) leaves out the nodes read from .context documents (the File node and members only the document dec …
**Steps:**
- [done] Failing examples in rule_reach_spec: a fact set on the practice's root counts as changed (ChangeSoFar.facts), and a root script that now imports another class runs delete-unused-classes again and equals a fresh build: 3  …
- [done] Fixed in 5edb217dc: RuleReach keeps each open practice's root by id and setting_fact notes a fact set on it in facts_set_of; 95bfd8aff's changed_on_root workaround (CodeRead.read answer to ComparedFacts) removed, cdr 000 …
- [done] Fixed in 466727fa5: nodes_read_now answers every node on a load (GraphBuild.refreshing false), since a load opens the practice from its root alone; document_links_spec 'two model documents in the .context of a folder the …
- [done] graph_incremental_heavy_spec passed 18/18 (124 s); both commits pushed
**Run** lead lead 2026-12-13T14:31 61 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Agent: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no lon
**Run** robot Graph 2026-12-13T14:32 1061 s working, stopped: done, tool errors 6, commits 3, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Graph robot 27: both cards are done and pushed to main. Card: [81a03d844366] Robot: Graph 27 Commits: - 5edb217dc A fact set on a practice's root counts among the facts a refresh changed in that practice (RuleReach.setting_fact notes it in facts_set_of), so a check over the whole practice that reads it runs again. - 466727fa5 A load of named files counts every node it reads as read now (PracticeNodes.nodes_read_now asks GraphBuild.refreshing), so DocumentLinks links the File nodes of the .contex …
**Run** lead lead 2026-12-13T14:50 72 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 4f01d4c31b2c: A catch-up keeps its progress across a restart, and a swapped-out server saves its graph
Signals: none

**Text:** Found by Graph robot 22 on card 01e03b756548 (8fbd88579). (1) A server swapped out by cdd.restart saves nothing: mcp_server._answer_stop_when_idle calls WORKER_PROCESSES.stop_every(), which kills any build still running, GraphReads._build_or_mark_stale then marks the graph stale, and the save at process end writes nothing (server.log: only a swap with no calls running saved graph.json). Make the stop let a running build finish or save what the graph holds as current before stopping its workers, so a swap never throws away caught-up reads. (2) A full catch-up of about 300 files takes about 23 min and saves only at its end, so a restart before then (restarts are frequent while robots ship fixes) loses all of it and the next start begins again. Save between batches every few minutes (about 4 s a save), on a thread that does not hold calls. (3) One slow file in a batch holds a waiting call u …
**Steps:**
- [done] Read the stop and save path. Found (Graph 23): cdd.restart retires the asking server through _retire_this_process (POST /stop-when-idle to itself, then PROCESS_ENDING.end -> save_all); a swap_in from a repin/install reti …
- [done] A swap mid-build saves what the graph holds: /stop-when-idle runs PROCESS_ENDING.stopping (new when_stopping steps) before stop_every; UnsavedGraphs.save_all_before_stop halts every PutOffReads (PUT_OFF_READINGS), stops  …
- [done] A long catch-up saves every CATCH_UP_SAVE_SECONDS (180 s) while files are left (PutOffReads._saved_now_and_then -> GraphReads.save_caught_up, which gives way first and no longer waits for other builds, manifest_held keep …
- [done] A waiting call goes ahead between files: PUT_OFF_BATCH = 1. Measured on main's 313-file catch-up (scratchpad g22/batches.py): 10 one-file refreshes avg 2.2 s, four 5-file refreshes avg 16 s (3.2 s/file, one 37 s), so one …
- [done] Unit specs pass (worker_process, process_ending, reads_ahead, put_off_reads, graph_catch_up, unsaved_graphs, graph_reads, graph_manifest, saved_graph, graph_build, graph_current, session_graph, mcp_host_calls, stop_gate, …
**Run** lead lead 2026-12-13T13:10 74 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** robot Graph 2026-12-13T13:11 1562 s working, stopped: done, tool errors 1, commits 2, compactions 1
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Both cards are done, committed and pushed to main. A restart no longer throws away a catch-up, and a story map drawing written over with text that is no drawing is reported as "cannot be read" again. Card: [4f01d4c31b2c] Robot: Graph robot 23 Commits: f05acfa61 A catch-up keeps its progress across a restart, and a swapped-out server saves its graph (card 4f01d4c31b2c) Files (all committed): [harness/mcp/mcp_server.py](C:\dev\abd-context-driven-delivery\harness\mcp\mcp_server.py) [harness/process …
**Run** lead lead 2026-12-13T13:37 141 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

## Card 90b9ab83915e: High, from Scribe (chat 95015c6b, card bacde9b97e2e): a replayed story.move_before fails for ever on its old path when a …
Signals: none

**Text:** High, from Scribe (chat 95015c6b, card bacde9b97e2e): a replayed story.move_before fails for ever on its old path when an earlier change already moved the story, in every format. "python could not write change 117 (move_before on interact-with-generated-content-using-guidance-panel/sync-session-branch-with-git/push-work) to .context/story-map.md: no StoryNode '…/sync-session-branch-with-git/push-work' on its story map" and "drawio could not write change 118 (move_before on …/sync-session-branch-with-git/push-session-to-main) …: no StoryNode". The story map already holds Push Work under Track Changes In Git (changes 117-122 move three stories, remove Sync Session Branch With Git, rename and move the epic). Give every node move replayed (move_before, move_under of stories and epics, and any other move) what 60832a11c gave move_under: find the node where the change put it, after later renam …
**Steps:**
- [done] Read changes 117-122 and the replay code in harness/graph/graph.py (_synched, _moved_already, _path_after_renames)
- [done] One lookup for every replayed move (Graph._path_now, _path_after, _head_after, _found_for): follow later renames, moves and removals to where the node stands; pass in its own format, write from there in the others; pass  …
- [done] Spec in story_map_replay_spec.py: a story moved into another epic, the old epic removed, the new one renamed and moved, replayed at start (markdown and drawio); fails 3 on HEAD, passes now
- [done] Ran the specs beside the change, committed cc61aeaf7 with --only, pushed, told the lead and Quill where the lookup lives
**Run** lead lead 2026-12-11T01:16 29 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T01:16 726 s working, stopped: done, tool errors 0, commits 1, compactions 1
  - report: Card 90b9ab83915e is done and pushed as cc61aeaf7, ready for your restart and synch. Every replayed move of a story or an epic, `move_before` or `move_under`, now goes through one lookup, and the specs beside the change pass. I found a separate data-loss bug in a live `story.move_before`; it's below and it's in Quill's area. **Card:** 90b9ab83915e, one lookup for every replayed move (urgent) **Robot:** Bolt **What changed:** - **Where the lookup lives (for Quill):** `Graph._path_now(change)` in  …
**Run** lead lead 2026-12-11T01:29 164 s working, stopped: done, tool errors 1, commits 1, compactions 0
  - error: CellDrawnWithoutPath: the drawio adapter drew the cell 'interact-with-generated-content-using-guidance-panel/track-changes-in-git' without saying which node it draws (DrawnPaths.drawn), so a rename ca

## Card f9404bdee491: High, from Scribe (chat 95015c6b): the graph warm-up deadlocks on itself (seen on pid 49772; gone after a restart, but a …
Signals: none

**Text:** High, from Scribe (chat 95015c6b): the graph warm-up deadlocks on itself (seen on pid 49772; gone after a restart, but any start that replays the log can hit it). warm-graph-main: SessionGraph._warmed (session_graph.py:241) → _made_current (269) → Graph.load_json (graph.py:2178) → GraphReads.load_saved (187) → current (301) → _replayed_once (331) → Graph.replayed_from_log (1934) → _synched_all (1891) → _synched (1959) → node_changed_by (2030) → StoryNode.replayed_at (story_map.py:350) → StoryMap.load (2283) → OpenedStoryMap.shown (969) → _shown_as_held (995), waiting for the graph the warm-up is making; every graph tool waits in SessionGraph._waited_for_warming (259). The replay inside the warm-up must reach the story map from the graph being made, never through SessionGraph.current_of / OpenedStoryMap.shown.
**Steps:**
- [done] Read the chain: the warm thread's replay waits in _shown_as_held for the Change Log's turn (taking_turns), held by an edit whose after-answer writes load the story map and wait for the warm read in _waited_for_warming
- [done] A call holding the Change Log's turn no longer waits for the warm read (SessionGraph._takes_the_log_turn); it waits only for the graph's reads, which the warm read lets go of before replaying. No change to Quill's files
- [done] session_graph_spec context red on HEAD, green now (38); committed 2107e2642, pushed
**Run** lead lead 2026-12-11T01:32 52 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-11T01:41 2270 s working, stopped: done, tool errors 0, commits 7, compactions 1
  - report: All my cards on the queue are done and pushed; no Bolt card is left. Since the last report, 2fc3793687e8, f2883036dc62 and 39a63bad59b9 are done, b1069f11a6e8 is closed, and 2fc3793687e8 also closed #186. **Card:** 7c70d527716e, a UX screen's interactions missing across a restart **Robot:** Bolt **Commits:** 085f1fd8f **Files (all committed):** - [harness/graph/persistent_node.py](C:\dev\abd-context-driven-delivery\harness\graph\persistent_node.py) - [harness/graph/persistent_node_spec.py](C:\de …
**Run** lead lead 2026-12-11T01:52 422 s working, stopped: done, tool errors 0, commits 0, compactions 0

## Card 9fcfd8d8bd27: The invented-terms list's tick count for .context says which .context folders it counts
Signals: none

**Text:** Review of 1c78f8a1b39a: the .context 'tick' row of .sessions/main/invented-terms.md gives 26 lines / 4 files, which is the root .context only; across every .context folder the same pattern gives 44 / 7. Say root .context in the row and its pattern's path, and add a row for every module's .context with its own count. Commit only that file and push.
**Steps:**
- [pending] Name the root .context in the row and add the all-.context count; commit --only and push
**Run** robot Language 2026-12-13T19:15 33 s working, stopped: done, tool errors 1, commits 1, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Card: [07e14e3e0eb6], [9fcfd8d8bd27], [2022ab9b94ec] Robot: tactical robot Commits: a19128b2c Invented-terms list: commit counts name their commit in the command, tick counts name their .context folders, settle counted in space and scripts. This is one commit for all three cards, and it is pushed to origin main. Files: [invented-terms.md](C:\dev\abd-context-driven-delivery\.sessions\main\invented-terms.md), force-added and committed with `--only`. - **07e14e3e0eb6:** every commit-message command …
**Run** lead lead 2026-12-13T19:16 23 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long

## Card bfa5d8cd4ddd: The worktree listing is fresh for each board answer without listing on every call, never mislabels a listing, and the re …
Signals: none

**Text:** From the review of card 6ac9a3e1a6f4 (commits e171a3759, b04aef108). (1) space/session/checkout_worktrees.py:89-90: _is_serving is set once and never cleared, so in the server the 2 s limit never applies. ANSWER_READS.current is one counter for the process and every call, hook event and session write begins an answer, so under load the worktrees are listed on almost every call (likely most of board.overview's rise from 78-84 to 91-95 ms, near its 100 ms budget), and when idle a background reader keeps the last answer's listing for minutes. List again when a new answer begins AND the listing is older than a short limit (e.g. 250 ms), or when .git/worktrees changed (its mtime); a reader outside any answer keeps the 2 s limit. (2) checkout_worktrees.py:88-90,99: _listing and _listed_in are read and written apart with no lock, so an old listing can be returned as answer N's; keep (answer, li …
**Steps:**
- [done] Failing examples: no relisting within 250 ms of a new answer, relisting after it and after 2 s with no new answer, one listing kept while another call begins an answer; the reason selectable on the card
- [done] Fix CheckoutWorktrees (one _Listing value, 250 ms or .git/worktrees change for a new answer, 2 s cap, begun_here) and the card CSS; keep Open Ticket Chat passing; measure board.overview
- [done] Commit --only, push (f0ed03a03, c6db0fa46), report
**Run** robot Board 2026-12-12T03:12 564 s working, stopped: done, tool errors 1, commits 2, compactions 0
  - error: Remove-Item on system path 'C:\cbs-board' is blocked. This path is protected from removal.
  - report: Card: [bfa5d8cd4ddd] Robot: Board robot Commits: f0ed03a03 (the worktree listing, points 1 to 3), c6db0fa46 (the reason can be selected on the card, point 4). Both pushed to main; card done. I re-read the brief first; it is unchanged (md5 a6dd5bc4...). I fixed all four points test-first; none was fixed before. The four new `checkout_worktrees_spec` examples are: no new listing within 250 ms of a new answer, a new listing once 250 ms have passed, a new listing after 2 s when no new answer begins, …

## Card 2c0a315e9575: Recording a story map takes time in proportion to its size, not its square
Signals: none

**Text:** From the Stories robot on card 36153fc81736: StoryMap.record through the stories practice grows with the square of the map's size, in harness/graph/schema_edges.py links_from (22.7 million calls) reached from practice_node_types._join and is_child_list: one story with 100 scenarios took 3.6 s, 60 stories with 5 scenarios each took 33.7 s. Find whether the server's whole read of the repository goes the same way, index the links so each lookup costs the same, test first with a counted example.
**Steps:**
- [done] Find where links_from is called: found. StoryMap.record holds schema syncs on the map itself (batch_schema_sync), which is detached, so nothing is held; graph.place sets each node's source, a schema-edge field, so every  …
- [done] Write counted examples first in story_recording_spec (each schema field asked of each node at most once; a node asked only its own type's fields), seen red
- [done] StoryMap.record holds the practice's graph's schema edges; SchemaFields indexes fields and inverses by owner type; counted examples green: done, 1 story x 100 scenarios 3.6 s -> 0.02 s
- [done] Run the touched unit specs through scripts/test.ps1 -Path, commit --only, push, report: 7 spec files green, committed cda40a907 and pushed
**Run** lead lead 2026-12-13T19:18 55 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-13T19:30 12 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Reading 2026-12-13T19:31 1013 s working, stopped: done, tool errors 12, commits 4, compactions 0
  - error: CddGuidanceUnknown: No format 'code' in clean-engineering-code; clean-engineering-code has: python, typescript, javascript.
  - report: Reading robot: cards 2c0a315e9575, 07bd591e640d, 3014eca50504 and 8df196c59ccd are fixed, committed and pushed. Card adc8c4b4d5ee needed no change, since the cause was fixed earlier. I am handing off 0a45fcb26c4c before starting it, because my context is past half full. Each of the first four reports was also sent to you by SendMessage as its card finished. Card: [2c0a315e9575] Robot: Reading Commits: cda40a907 Recording a story map onto a graph takes time in proportion to its size, not its squa …

## Card db076cdd44df: Overlays tell their user to use the node tools first
Signals: none

**Text:** Follow-on of card 89dfd44e949c (taken off the queue, so the step could not be added there). The person accepted it: "yes as well as ovelays". Extend node-tools-first to the overlays: the TDD supplement's and every pattern's instructions (CDD architecture, Claude Code mod, LERN, MERN, OSS portal) name the node tools of each practice the overlay works on, say to use them first, write by hand only what no tool writes, and report a missing or failing tool. Failing example where the guidance is generated, then the code.
**Steps:**
- [done] Read: TDD (PracticeSupplement) builds its instructions from its overview, guidance and fidelity sections; a pattern from PracticeGuidance.instructions. TDD works on the practices its front matter's supplements: names; a  …
- [done] Failing examples written and seen failing: tdd_spec 'whose own instructions an agent reads' (names ooad-class, story, description and domain-class tools; says first and mcp-fail-loud) and cdd_architecture_spec 'whose ins …
- [done] Built: NodeToolsSection (node_tools.py) writes the Node tools section for a fidelity and an overlay alike; PracticeGuidance.worked_practice_keys (none for a practice), PracticeSupplement's from supplements:, Pattern's fr …
- [done] Specs pass: tdd_spec, cdd_architecture_spec, cdd_claude_mod_spec, lern, mern, oss_portal specs, guidance_spec, practice_supplement_spec, guidance_instructions_spec, model_files_spec. Commit 2bbad8ff0 pushed, on origin/ma …
**Run** robot Guidance 2026-12-14T20:14 655 s working, stopped: done, tool errors 2, commits 2, compactions 0
  - error: PromptNotQueued: no prompt '89dfd44e949c' is on the queue of chat 675abeb0-44f6-4741-a14b-1c2fc4eb4354, which holds f872a04f3ef5, 1249f42c1626, e36146ae87e4, 96705a014845, 2c8f831bb29d, ffdec16231a1,
  - report: Guidance robot. Two cards are finished and pushed. I am handing off now because my context is past half full. The next card, 64f2e3cf61c3, has not been started: a fresh robot begins it at step 1, then takes 19075971dc24 and the rest in the order you gave. **Card db076cdd44df: done.** This is the person's "yes as well as overlays" answer on 89dfd44e949c. That card had already left the queue and refused a new step, so I queued this one in front of e79cde695769. TDD's own instructions, and those of …

## Card 38c6fe1265d7: ooad-class.new_member puts a new operation with the class's other operations
Signals: none

**Text:** Found by the Formats robot on card adabfcda6346 (91acb581f): ooad-class.new_member(read_path="harness/graph/node-lines", new member taken_back()) on harness/graph/.context/graph-populate-model.md appended the member after the private operation _moved and its interaction line "-> texts.write", so the new member sat under another operation's interaction. The robot moved it beside take_out by hand. A new public operation should go after the class's last operation of its own kind (public before private), never between an operation and its interaction lines. Reproduce on a scratch copy of the NodeLines card from before 91acb581f; failing spec first.
**Steps:**
- [done] Find where new_member places an operation: found OoadClass._member_put_on (base_class_model.py) appends the member at the end of read.operations, so the card renders it after the last operation, private _moved and its in …
- [done] Failing spec first in markdown_class_card_edits_spec.py on the NodeLines card from before 91acb581f: a public operation added is written after move_before and its note, before the private _moved (red); a private one goes …
- [done] Put a new member after the last member of its own kind (public before private) in _member_put_on: done with _after_its_kind; the real ooad-class.new_member run on a scratch copy of that card writes + taken_back(): None a …
- [done] Run the touched specs, commit only my paths, push and verify on origin/main: 5/5 files passed (markdown_class_card_edits, base_class_model, card_member_edits, code_class_edits, class_named_by_its_card); 1c98b2c99 on orig …
- [done] [review summary] 1c98b2c99's _after_its_kind (base_class_model.py:70-81) is correct: a new member goes after the last of its kind, notes and interaction lines stay with their member; 106 examples pass; the new example fa …
**Run** robot Writes 2026-12-14T04:09 151 s working, stopped: done, tool errors 2, commits 1, compactions 0
  - error: Exit code 1 expected: ['+ move_before(other: NodeLines): None', "\t// its block of lines put just before other's"] to equal ['+ move_before(other: NodeLines): None', "\t// its block of lines p
  - report: Card: [38c6fe1265d7] Robot: Writes Commits: 1c98b2c99 ooad-class.new_member puts a member after the last member of its own kind, public before private (pushed; `git branch -r --contains` | grep -c origin/main gives 2) ooad-class.new_member now puts a new member after the last member of its own kind, public before private. The real tool, run on a scratch copy of the NodeLines card from before 91acb581f, now writes `+ taken_back(): None` straight after `move_before` and its note, ahead of `- _move …
**Run** lead lead 2026-12-14T04:12 11 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-14T04:13 23 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

