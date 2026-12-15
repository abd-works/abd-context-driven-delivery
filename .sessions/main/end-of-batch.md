# Runs once, after the batch of Guidance cards is on main

The person, 2026-12-14: reinstall only after a batch of changes. Nothing here runs after a single card.

Heavy and e2e specs (2933d5dda, the person, 2026-12-14): when a robot has finished ALL its cards, ask the person in one question, naming the specs and about how long they take, and run only those of the code that robot changed, only on their yes. On a no they stay listed. A whole tier only when the person asks.

## 1. Install and restart, once
- Wait until no robot has uncommitted code under harness/ or cdd_guidance/: the server loads this checkout from disk.
- `python scripts/install.py --ide Claude`, then `cdd.restart`; check that the `harness.mcp` process has a new pid (8128 is only the front door).
- Also needs the person's /reload-plugins, once no robot runs: the panel in this chat is older than aceeca44e, so its queue is stale, and the limit of six robots needs both the reload and the restart.
- Needed by: 3feb0a769 (the Files app's filesUnderWorkpath), 9e844d964 (graph.ts), bc3e42e2f, ac24bffab, 1384fab46 (the rule file) and every Guidance card.

## 2. Figures to take on the server, by calling the tool
- graph.refresh of story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/browse-ticket-folder/browse_ticket_folder_story.test.py (card 277f7e1f10eb; 4.98 s before, target 5 s)
- validate.validate of the five files in debug-20261214T230500.md (#237; over 40 s before, limit 9 s)
- The first real edit after the restart (#235)

## 3. Heavy and e2e specs
- space/kanban/kanban_tools_heavy_spec.py
- send-error-to-chat-to-fix.story.ui_e2e_spec.py
- The Files app's browser specs
- cdd_guidance/practices/stories/model/map_read_alone_heavy_spec.py, and the budget spec card 277f7e1f10eb adds
- performance_graph_heavy_spec.py, story_map_budgets_heavy_spec.py, and the keep-node-edit-in-change-log, refresh-graph-after-generate and edit-and-validate-stories-nodes `.story.server_heavy_spec.py` files (once the person accepts the limits)

## Added from the Graph robot's report (715e18cac for #235, 91b89ccb1 for #237)
- The running server has the defect 91b89ccb1 fixes: an edit made beside a rendering drawing can wait 7 to 8 s.
- Time the five-file check of #237 while the worker is still filling, so right after the restart (limit 9 s).
- Time the first real edit, and the first edits beside a drawing (limit 1 s each). Still slow beside a drawing: move the class diagram's render to a worker process.
- Heavy, in harness/graph, each `_heavy_spec.py`: graph_build, graph_worker, idle_worker, graph_replay, graph_replay_restart, check_one_file, edited_check_behind_catch_up, worker_answer_handover, put_off_read_beside_call.
- Then comment on #235 and #237 with the figures, #235's second cause included, and close them if they hold.

## Added from the Stories robot's report (card 277f7e1f10eb: ac24bffab, e4b6dddab)
- Unit, not run on this change: story_recording_spec, story_map_files_spec, story_headings_spec.
- Heavy: cdd_guidance/practices/stories/model/map_read_alone_heavy_spec.py (its 5 s budget has never run), story_map_edits_through_graph_heavy_spec.py, harness/graph/graph_incremental_heavy_spec.py, harness/graph/few_files_refresh_budgets_heavy_spec.py.
- .context/performance/combinations.md still needs the line story-off-the-map/change-code/hand-edit/cdd-story-map-and-story-tests.

## Added from the Story tests robot's report (card d9d60c085bdd: 9e844d964, 0844b0d8a)
- harness/metrics/watch_budget_heavy_spec.py (new, never run), cdd_guidance/practices/performance/performance_graph_heavy_spec.py.
- Run the clean-engineering-code check of harness/metrics again: not run since its fixes, judged pass not done.
- Before the three d05b37f5f4df story specs run: story_tests/repository_sized_stories.py copies the repository's story files, which the person has banned. Change them to the small fixture plus the server's recorded times first.
- Over the limit on the server as it stands, both probably #237: graph.refresh of harness/metrics/watch.py, 23:08:14Z, over 50 s; validate.validate of three Python files, edited_only, 23:10:35Z, over 20 s.

## Added 2026-12-14, 18:25
- Guidance (beaf0683a530), heavy: cdd_guidance/practices/ux/model/json/every_node_tool_heavy_spec.py, real_size_map_edits_heavy_spec.py, edit_budgets_heavy_spec.py; cdd_guidance/practices/ux/model/drawio/drawio_node_edits_heavy_spec.py; cdd_guidance/practices/ux/ux_render_heavy_spec.py. It still has cards: ask the person once its last one is done.
- Graph (9eb5fa46b8a1, 4bf3be2eb), heavy in harness/graph: graph_incremental, node_batch, hand_edit_memory.
- After the restart, time: graph.refresh of one scenarios file and its Python test following an ooad-class.rename_member, limit 6 s. If the timings hold, tick steps 6, 7 and 9 of 9eb5fa46b8a1, and start a fresh Graph robot for the rest.

## Pass 3 of the node tools (cards beaf0683a530 and c3e6fcc7646b, closed by the person 2026-12-14)

- Once node_tools_cover_the_schema_spec lists nothing missing (99 edits at 18:25: Stories 32, DDD 27, Clean Engineering 23, UX 17), run Guidance's pass 3 heavy spec: every node tool called once on a throwaway project, the graph compared with a fresh read. Each difference goes to that practice's robot. Guidance's last report names the spec's path. It is a heavy spec, so ask the person first.

## From the Guidance robot's closing report (card beaf0683a530, closed)

- The pass 3 spec is NOT WRITTEN. Someone writes it before it can run: tools from each practice's `node_tools.toolset_classes()`; the shop project in `ux/model/json/every_node_tool_fixture.py` (its list of toolsets has to become changeable); `FileOnGraph` in `harness/graph/declared_kinds_spec_support.py` compares with a fresh read.
- Overlay nodes are not covered by the coverage check. Four types are no practice's: jsonStore, service, proxy, migration. Nobody has checked whether they need tools.
- Heavy specs to ask the person about: in `cdd_guidance/practices/ux/`: `model/json/every_node_tool_heavy_spec.py`, `model/json/real_size_map_edits_heavy_spec.py`, `model/json/edit_budgets_heavy_spec.py`, `model/drawio/drawio_node_edits_heavy_spec.py`, `ux_render_heavy_spec.py`.
- Unit spec with no result yet: `cdd_architecture_spec`.
- After the restart, once Class tools has fixed the constructor fault: call `ooad-class.new_member` for NodeAdd's constructor again (change log position 2215; file `harness/graph/.context/change-log-persistence-model.md`, read path `harness/graph/node-add`).
- List in `.context/performance/combinations.md`: ux-region/new-control-before, ux-control/move-under, ux-screen/new-region.

## Before the restart

- The server part of card 5adae06dedd0 is whole (d865a19bd, b451ee9e1), so it no longer holds the restart. After the restart, pass a limit once and look at it in the chat bar: that was never seen on the running server.
- Memory: the chats' server held 3,970 MB soon after its 18:21 start, 5,852 MB at most before. Measure again once the helper is gone (card baf9af6cecfc), then settle the limit. The rest of the cause is not known.

## Story tests' heavy specs (card 60b1473f6c4c, commit 51902738f)

Ask the person when Story tests has finished all its cards: keep-node-edit-in-change-log, refresh-graph-after-generate, edit-and-validate-stories-nodes, each `.story.server_heavy_spec.py`.

## Screens and specs' heavy spec (commit a27347334)

Ask the person when Screens and specs has finished all its cards: cdd_guidance/practices/ux/model/json/edit_budgets_heavy_spec.py. Fifty `control.move_under` on the nested map took 1.7 s by its own timing on 40 stories, not the 800 the spec uses.

## Story tests' heavy specs (card 5adae06dedd0, commits d865a19bd and b451ee9e1)

Ask the person when Story tests has finished all its cards: harness/mcp/tool_calls_heavy_spec.py, harness/graph/graph_worker_heavy_spec.py, harness/metrics/watch_budget_heavy_spec.py, and in cdd_guidance/practices/performance: watched_work_heavy_spec.py, performance_graph_heavy_spec.py. All 17 targets in combinations.md are unmeasured until these run.

## Class tools (card fae320c8d7ad done, commits 6f4588876, 5a374b1e7; 30b57945c is part of d0fcc70b5ec0)

- Ask the person when Class tools has finished all its cards, heavy, in cdd_guidance/practices/clean_engineering: model/class_edit_budgets_heavy_spec.py, model/class_edit_behind_drawing_heavy_spec.py, class_model_render_heavy_spec.py, reading/read_again_budgets_heavy_spec.py.
- After the restart, run again: the ooad-class.new_member call of change log position 2215, and the graph.batch of 12 edits on story-model.md refused at position 2228.
- story-model.md lacks the blank line before "## StoriesReadAgain", "## StoryPartFiles" and "## MapReadAlone". No tool puts it back, and the robot's script to add it was denied by the permission check.

## Memory limit (card b99ef23d9448)

Aim for 250 MB for this repository and never pass 500 MB, with a measured reason for every MB above 250: the person refused 1 GB ("2x is limit"). Replaces what "Before the restart" says about settling the limit.

## Order decided by the person, 2026-12-14: "Yes, speed first"

Every robot stops after its performance cards; then test, install and restart once. The other cards wait until after that and are cut smaller first.

- Graph: baf9af6cecfc. Class tools: 4cf85933af2c, 5dcbb392c0a9, code_reach.py of ec42c64558ac. Stories: 55f0218e9885, b1c079246c8a. Screens and specs: 400e2767a734 (UX part). Domain design: 6dc97e6de838, then part 10 of ec42c64558ac. Story tests: b99ef23d9448.
- Before the install: no half-written code left in the checkout (unfinished work is kept as patches under .sessions/main/*-unfinished/), and `git status` read for harness/ and cdd_guidance/.
- Heavy specs: one question to the person, with names and rough time, before any is run.
- After the restart: time opening the graph and one node on the running server, and its memory with several sessions open.

### Story tests' specs to run (card b99ef23d9448, 14a00833e)

Heavy: cdd_guidance/practices/performance/watched_work_heavy_spec.py, performance_graph_heavy_spec.py; harness/metrics/watch_budget_heavy_spec.py; harness/mcp/tool_calls_heavy_spec.py; harness/graph/graph_worker_heavy_spec.py (goes with the helper process); space/session/session_graph_heavy_spec.py, session_graph_memory_heavy_spec.py, restart_warms_several_sessions_heavy_spec.py; and the .story.server_heavy_spec.py of keep-node-edit-in-change-log, refresh-graph-after-generate, edit-and-validate-stories-nodes.
Its nine unit specs pass, but the nine were not run together again after an import was added to session_graph_spec.py.
Memory before: 4,340 MB, then 4,832 MB. After the restart, let the server run an hour with the chats open, then read it and put the figures in step 5 of b99ef23d9448.

### Screens and specs' specs to run (cards 400e2767a734, 2f4fec2c8a7b, ff6523779b82)

Heavy: cdd_guidance/practices/bdd/model/describe_edit_heavy_spec.py; cdd_guidance/practices/ux/model/json/edit_budgets_heavy_spec.py, every_node_tool_heavy_spec.py, real_size_map_edits_heavy_spec.py; cdd_guidance/practices/ux/model/drawio/drawio_node_edits_heavy_spec.py; harness/graph/earlier_reads_heavy_spec.py, few_files_refresh_budgets_heavy_spec.py.
Left for after the install: the heavy budget specs of 400e2767a734 (not written), harness/graph/document_links.py (Graph's, 0.17 s of a ux.json refresh), the UX model documents.

## Domain design's specs to run (card 6dc97e6de838, a5b7b1964)
Heavy: cdd_guidance/practices/ddd/model/domain_edits_heavy_spec.py (passed once), cdd_guidance/practices/ddd/model/block_in_code_and_card_heavy_spec.py (passed once), cdd_guidance/practices/ddd/context_links_alignment_heavy_spec.py, cdd_guidance/practices/ddd/domain_model_render_heavy_spec.py, story_tests/map-work-into-knowledge-graph/record-graph-changes/keep-node-edit-in-change-log/keep-node-edit-in-change-log.story.server_heavy_spec.py.
Failing, sent to Class tools: harness/graph/link_edits_spec.py (23 of 28, WrittenLinks.by_name in uncommitted base_class_model.py); write_node_edit_to_markdown_story.test.py, 3 Clean Engineering examples.

## Screens and specs, card 400e2767a734 done (3df392c75, 877cbd022)
Heavy, not run: cdd_guidance/practices/ux/model/ux_refresh_budgets_heavy_spec.py (new, 0.7 s budgets), harness/graph/few_files_refresh_budgets_heavy_spec.py, harness/graph/story_map_budgets_heavy_spec.py, harness/graph/earlier_reads_heavy_spec.py. Robot stopped; next ca75d1acdb0a after the install, cut to one kind per card.

## Graph, card baf9af6cecfc steps 1-2 (1935bd539)
Heavy, not run: harness/graph/few_files_refresh_budgets_heavy_spec.py, harness/graph/graph_incremental_heavy_spec.py, cdd_guidance/practices/clean_engineering/reading/read_again_budgets_heavy_spec.py, harness/graph/graph_worker_heavy_spec.py, space/session/session_graph_heavy_spec.py, space/session/session_graph_memory_heavy_spec.py, harness/graph/settled_heap_heavy_spec.py.
Unit to check: harness/graph/graph_build_spec.py (3 failing before last change); stories graph_reading_spec "Background where its steps begin" (sent to Stories).
After install: steps 3 (validate), 4 (delete worker, CDR 0008), 54 stories held only by story tests missing from names, letting go of unused files, sessions sharing one graph per checkout.
- cdd_guidance/practices/clean_engineering/measures/code_measures_heavy_spec.py (card e2a4ea8ed09c, 7497833bb: limit-copied-code-blocks pair)
- cdd_guidance/practices/ddd/model/domain_edits_heavy_spec.py and block_in_code_and_card_heavy_spec.py (card 01154169fdf0, 7660a9736 / 5039179c0)
- cdd_guidance/practices/stories/model/story_placed_again_heavy_spec.py and map_read_alone_heavy_spec.py (card 55f0218e9885, 41bd8e23c)
