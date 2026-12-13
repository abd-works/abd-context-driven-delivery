# Invented terms: list for the person's review (card ed11efa3ccc5)


**How the counts were made (recounted on card 39e84df693bc).** Each count is lines / files from one `git grep -I -n [-i] -E "<pattern>" -- <area> ":!harness/graph" ":!*.html" ":!*.js" ":!*.json" ":!*.drawio" ":!*.whiteboard" ":!**/walk*.md" ":!.retired" ":!test-area" ":!sandbox" ":!.sessions"`, the pattern written in its row. A count taken without those exclusions is larger (`bucket` in harness 13 / 9, `withdraw` 56 / 26, `Kept[A-Z]` in cdd_guidance 222 / 47). Per-file counts in brackets in a row, where kept, come from the first search and were not recounted.

Nothing is renamed. Each rename is queued only after you say which word to use. "Equivalent" is this repository's own term where the module's `.context`, the story map, the model documents or the tool names already give one; otherwise it is a phrase I propose, marked **proposed**. Each term called this repository's own carries the file and line that says it, as `Source: file:line`; a term with no such line is marked **proposed**.

## What the search found

- Searched with `git grep` across harness (without `harness/graph`), space, tools, cdd_guidance, story_tests, every `.context` folder, `scripts`, `.cdd/robot-brief.md`, the last 400 commit messages and the queue's item titles and steps. Left out: `harness/graph` (its owed/paid names are queued as card 2cfa978669ca), generated files (`.html`, `.js`, `.json`, `.drawio`, `.whiteboard`, canvas `walk*.md`), `.sessions`, `test-area`, `sandbox`, `.retired`.
- **The money and debt words are almost all in `harness/graph`.** Outside it: "owed" appears nowhere in code, specs or `.context`; "debt" nowhere; "paid" is the sample domain's own word (an order "is paid", `cdd_guidance/practices/bdd/model/graph_reading_spec.py:70`: `cdd_guidance` 65 files, `story_tests` 4 files, `harness/guidance/schema_spec.py`), which is the example's own domain, not an invented word; "pays" appears once as a money metaphor in a comment (`scripts/test.ps1:226`, "Each batch pays a process start").
- **Where the invented words are also used outside `harness/graph`:** the graph's background reads (`warm`, `let go`, `put off`, `catch-up`, `gives way`) as used in `space/session`, `harness/mcp`, `harness/agent_tools`; "kept" in class names; "tick" for marking a step done or accepting a review; "settle" in three unrelated senses; "withdraw" and "retire" in `harness/mcp`; "bucket" and "slots" in a few places; and defect "Ledger-N" labels in spec comments.
- **Commit and queue text:** in the last 400 commits at d06637062 (command in the docs table) "owed" is in 8, "pays" in 8, "paid" in 9, "warm" in 80 and "catch-up" in 13, nearly all about the graph's reads. In the queue, card c62eddea46ce's steps name `pay_owed_batch`, `OwedPayment`, `RulesOwed.paid_for` and `BuildTask.pays` (graph; covered by card 2cfa978669ca). No queue item title uses owed or paid; titles are already plain.
- **Already this repository's own terms, so left alone** (each defined in a module's `.context` or by the tool names): lane, pin and repin (`harness/mcp`: lane `harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md:10`, pin `harness/mcp/.context/cdr/0001-one-server-project-per-request.md:17`, repin `0003-two-lanes-main-stable-features-dev.md:17`), front door / *FrontDoor* (`harness/mcp/.context/module-context.md:4`), hand-out (`tools/.context/tools-model.md:352`), check-in (*ChatCommand*, `harness/chat/.context/chat-model.md:3`), class card (`cdd_guidance/practices/clean_engineering/clean_engineering.md:30`), card (`tools/.context/tools-model.md:352`, "its card"), budget (`cdd_guidance/practices/tdd/tdd.md:84`, "an example over budget"), hand edit (`.context/story-map-hand-edits.md:1`), throwaway project (`cdd_guidance/actions/fidelity_text_spec.py:65`). `hydrate` (9 lines in `cdd_guidance`) is DDD's own repository term in code examples (`cdd_guidance/practices/ddd/rules/ddd_rules_spec.py:333`).

## harness (without `harness/graph`)

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| `Kept*` names (KeptDocument, KeptReads, KeptCodeFiles, KeptOperations, KeptEdits, KeptScans, KeptLines, KeptAnswers, KeptMark, KeptWorkers) | **proposed:** `Cached*` (Source for "cached": `harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md:45`; the class name is **proposed**); for what a worker holds, `Held*` | Something read once and held in memory or on disk between calls | 78 lines / 14 files, pattern `Kept[A-Z]`: `harness/agent_tools/worker_process.py`, `harness/agent_tools/.context/module-context.md`. The plain verb "kept" (743 lines in harness) is ordinary English and stays; the class names are the concern |
| "settle" (UI tests) | **proposed:** "wait until the screen stops changing" | a UI test waits for the screen to stop updating | 56 lines / 9 files in `harness/chat-ui`, pattern `settle` (-i): `harness/chat-ui/pane/hooks/chat-bar/folded-reads.test.ts`, `server-health-client.test.ts` |
| "settle" (harness outside the chat UI) | **proposed:** "wait until the screen stops changing" for tests, `has_stopped_changing` for the file check | waiting in harness code and specs outside `harness/chat-ui` | 114 lines / 16 files, pattern `settle` (-i) in `harness` with `:!harness/chat-ui` added to the exclusions (170 / 25 for all of harness) |
| "retire" (`_retire`, `_retire_this_process`) | the module's own "replaced" (Source: `harness/mcp/.context/mcp-model.md:319`, "the server it replaced"); **proposed:** `stop_replaced_server` | stop the previous server after a restart | 39 lines / 17 files in harness, 8 / 5 in space, pattern `retire` (-i): `harness/mcp/servers_behind.py`, `servers_behind_spec.py` |
| "let go" (`let_go`, `let_go_when_idle`) | **proposed:** `release_from_memory` | drop what is held in memory | 16 lines / 4 files in harness, pattern `let_go` (36 / 6 in space, 16 / 3 in cdd_guidance, none in tools): `harness/agent_tools/thread_waits.py:350` |
| "withdraw" | **proposed:** "unpublish" (no file says it; the module context says the address is "published", `harness/mcp/.context/module-context.md`) | a server removes the address it published | 38 lines / 14 files, pattern `withdraw` (-i): `harness/mcp/mcp_daemon.py:315`, `harness/mcp/cdd_home.py:143`, `mcp_daemon_spec.py` |
| "warm", `warm_open_sessions`, `warm_open_in`, `_worker_warmed`, "warm-up" | "restores" (Source: `harness/agent_tools/thread_waits.py:96`, "the warm-up that restores the open sessions'", and `thread_waits_spec.py:445`, "restores a saved graph"); the name `restore_open_sessions` is **proposed** | read and restore the open sessions' saved graphs after a start | 45 lines / 9 files, pattern `warm` (-i): `harness/mcp/mcp_server.py:833`, `harness/agent_tools/tool_call.py:53,180`, `thread_waits.py` |
| "tick", "ticks", "ticked" | marks done (Source: `tools/prompt_queue/hooks/queue/queue-instructions.md:36`, "Mark each step done with item-step.done"); a review is **accepted** (Source: `tools/.context/tools-model.md:258`, `accept_reviews()`) | a step marked done, or a person's yes on a review | 15 lines / 7 files, pattern `\b(tick\|ticks\|ticked)\b` (-i): `harness/chat-ui/pane/hooks/chat-bar/session-card-view.tsx` (a ticked box: **proposed** "checked box"), `check-in-client.ts` (clock "ticks": **proposed** "each second") |
| "gives way" | **proposed:** "pauses between batches for the calls beside it" | a background run steps aside for calls | 14 lines / 7 files, pattern `gives? way` (-i): `harness/agent_tools/thread_waits.py:113`, `harness/mcp/mcp_server.py:837` |
| "catch-up" (the graph's) | **proposed:** "the read after a restart" | the background read of changed files after a restart | 10 lines / 4 files, pattern `catch-up` (-i): `harness/agent_tools/thread_waits.py:231`, `harness/mcp/mcp_server.py:1026` (git's `catch_up` with origin is a real git term: leave) |
| "settle" (file) `is_settled`, `SETTLE_SECONDS` | **proposed:** `has_stopped_changing`, `QUIET_SECONDS` | a file not written for 2 seconds | 12 lines / 4 files, pattern `is_settled\|SETTLE_SECONDS`: `harness/process/file_settling.py`, `file_settling_spec.py` |
| "binding" | **proposed:** "listening on the port" / "attached to" | claiming a port; a session attached to a chat | 22 lines / 5 files, pattern `binding` (-i), 1 / 1 as the word `\bbinding\b`: `harness/process/process.py:123`, `harness/agent_tools/agent_tools.py` |
| "slot(s)" | **proposed:** "placeholders" | named fill-in places in a template, and CSS grid areas | 12 lines / 5 files, pattern `\bslots?\b` (-i), 7 / 2 for `\bslots\b`: `harness/e2e_review/report/report.ts:435-480`, `harness/catalog_generator/AGENTS.md` |
| "bucket" | **proposed:** `hooks_of_event` | the list of hooks for one event | 3 lines / 1 file, pattern `bucket` (-i; 13 / 9 when `harness/graph` and generated files are counted): `harness/hooks/hook_installation.py:119` |
| `Ledger` (example toolset with a clerk) | **proposed:** `Accounts` | sample toolset in spec examples: an accounting ledger | 9 lines / 5 files, pattern `Ledger`: `harness/mcp/_examples/call_outcomes/call_outcomes.py`, `harness/installation/repository_toolsets_spec.py`; the example's own domain, low priority |

## space

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| "warm", `warm`, `warm_open_in`, `_warm_waited_for` | "restores" (Source: `harness/agent_tools/thread_waits.py:96`); the name `restore_graph` is **proposed** | read and restore the session graph after a start | 243 lines / 8 files, pattern `warm` (-i): `space/session/session_graph.py` (52), `session_graph_spec.py` (110), `restart_warms_several_sessions_heavy_spec.py` (31), `space/kanban/board_overview_*_heavy_spec.py` |
| "put off" (`PutOffReads`, `put_off_reads`) | **proposed:** `ReadsNotYetRun` (in step with the name `RulesNotRun` proposed on card 2cfa978669ca) | reads the graph has not yet run | 31 lines / 9 files, pattern `PutOff\|put_off`: `space/session/validation/changed_artifact.py` (15), `space/kanban/board_tools_examples.py` (9), `changed_artifact_spec.py` (7); the class itself is `harness/graph/put_off_reads.py` |
| "let go" (`let_go`, `let_go_when_idle`) | **proposed:** `release_from_memory`, `release_from_memory_when_idle` | drop a session graph or cache from memory | 36 lines / 6 files, pattern `let_go`: `space/session/session_graph.py:168,181`, `sessions.py:409`, `space/kanban/progress_cache.py:81` |
| "catch-up" | **proposed:** "the read after a restart" | the background graph read after a start | 9 lines / 3 files, pattern `catch-up` (-i): `space/session/restart_warms_several_sessions_heavy_spec.py` (`space/repo/worktree.py`'s is git's catch up: leave) |
| `worktree_astray`, `refuse_worktree_astray`, `TicketWorktreeAstrayError` | **proposed:** `worktree_on_another_branch` | a ticket's worktree sits on a branch other than its own | 5 lines / 4 files, pattern `worktree_astray` (-i `worktree_?astray` for the class names adds only the error class): `space/session/session_checkout.py:86` |
| "Ledger-N" in comments ("Ledger-1, card b3baca601096") | "Defect N" (Source: `harness/files_app/app/files/file-menu.spec.ts:162`, "Defect #121"; the list is `.sessions/_backlog/chat-ui-defects.md`) | a numbered defect label | 5 lines / 4 files, pattern `Ledger-[0-9]`: `space/kanban/kanban_tools_spec.py:1029,1380`, `space/session/session_spec.py:462`, `practices/file_listing_spec.py:99` (and `harness/graph/node_filter_spec.py:3`) |
| "gives way" | **proposed:** "pauses for the calls beside it" | graph reads step aside for calls | 3 lines / 3 files, pattern `gives? way` (-i): `space/session/session_graph.py:263,267` |
| `dropped_work` | **proposed:** `work_not_merged` | work a closed ticket left unmerged | 7 lines / 5 files, pattern `dropped_work`: `space/kanban/ticket.py:706` |
| "tick", "ticks" | marks done / accepts (Source: as for tools: `queue-instructions.md:36`, `tools-model.md:258`) | UI checked boxes, clock beats | 10 lines / 7 files, pattern `\b(tick\|ticks\|ticked)\b` (-i): `space/kanban/app/src/kanban/board/board-page.spec.ts` |
| "binding" | **proposed:** "attached" | a session tied to the MCP host | 1 line / 1 file, pattern `binding` (-i): `space/session/session_spec.py:1195` |
| "settle" | **proposed:** "wait until the screen stops changing" for tests | waiting in `space` code and specs | 37 lines / 8 files, pattern `settle` (-i) in `space`: `space/session/validation/validation_reports_spec.py` (13), `space/kanban/app/tests/step-capture.ts` (7) |

## tools

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| "tick", "ticks", "ticked" | marks done (Source: `tools/prompt_queue/hooks/queue/queue-instructions.md:36`); a review is **accepted** (Source: `tools/.context/tools-model.md:258`) | marking a step done or accepting a review | 117 lines / 13 files, pattern `\b(tick\|ticks\|ticked)\b` (-i): `tools/.context/tools-model.md` (about a dozen: "the person's tick", "[review summary] step not ticked"), `tools/prompt_queue/prompt_queue.py` (42), `prompt_queue_spec.py` (19), `hooks/register.test.tsx` (20) |
| "settle" | **proposed:** "wait until the screen stops changing" | UI test helper that waits | 76 lines / 2 files, pattern `settle` (-i): `tools/prompt_queue/hooks/register.test.tsx` |
| `Kept*` names | **proposed:** `Held*` / `Cached*` | | 7 lines / 3 files, pattern `Kept[A-Z]`: `tools/.context/tools-model.md`, `tools/prompt_queue/robot_brief.py` |
| "slots" | **proposed:** "positions" (button positions in a width) | | 3 lines / 2 files, pattern `\bslots?\b` (-i), 2 / 1 for `\bslots\b`: `register.test.tsx:2605` |
| "bookkeeping" | **proposed:** name what is kept, such as "the queue's saved state" | | 1 line / 1 file, pattern `bookkeeping` (-i): `register.test.tsx` |

## cdd_guidance

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| `Kept*` names (KeptDocument, KeptReads, KeptCodeFiles, KeptOperations, KeptEdits) | **proposed:** `Cached*` / `Held*` | | 208 lines / 45 files, pattern `Kept[A-Z]` (222 / 47 when generated files are counted): `cdd_guidance/actions/render/kept_document.py`, `cdd_guidance/actions/.context/module-context.md`, `clean_engineering/reading/kept_reads.py` |
| "binding" | the language's own "catch binding" in TypeScript guidance stays (Source: `cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md:364`); elsewhere **proposed:** "attached to" | | 89 lines / 26 files, pattern `binding` (-i), 11 / 9 for `\bbinding\b`: fixtures, `ooad-model.md` (language term) |
| "warm" | **proposed:** `restore` | | 30 lines / 11 files, pattern `warm` (-i): `clean_engineering/reading/compared_facts_spec.py` (8) |
| "put off" | **proposed:** `ReadsNotYetRun` | | 6 lines / 2 files, pattern `PutOff\|put_off`: practice readings that call `PutOffReads` |
| "hosts" | "MCP host" (Source: `harness/mcp/.context/module-context.md:3`, *McpHost*) or "toolset" (Source: `harness/mcp/_examples/hosting_demo/hosting_demo.py:1`) where that is meant; **proposed:** "list elements" in the catalogue prose | | 10 lines / 7 files, pattern `\bhosts\b` (-i): `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py`, `lern_domain_driven.md` |
| "bucket" | **proposed:** name what is grouped | | 43 lines / 6 files, pattern `bucket` (-i) |
| "slot(s)" | **proposed:** "placeholder" | | 14 lines / 5 files, pattern `\bslots?\b` (-i), 4 / 2 for `\bslots\b`: `cdd_guidance/practices/stories/app/story-map/story-map-views.tsx`, `stories/model/drawio/nodes.py` |
| "plumbing" | **proposed:** name the code: "host start-up, browser launch and construction code" | construction and start-up code | 3 lines / 3 files, pattern `plumbing` (-i): `cdd_guidance/practices/bdd/bdd.md:117`, `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` (catalogue HTML repeats it) |
| "tick" | marks done (Source: `tools/prompt_queue/hooks/queue/queue-instructions.md:36`) | | 6 lines / 4 files, pattern `\b(tick\|ticks\|ticked)\b` (-i): `cdd_guidance/agents/robots/strategic-robot.md`, `tactical-robot.md` |
| "ledger" | the sample domain's own class (Source: `cdd_guidance/practices/bdd/model/graph_bdd_model_spec.py:53`, `story_tests/map-work-into-knowledge-graph/build-practice-trees-from-source/read-practice-trees-from-source/read_practice_trees_from_source_story.test.md:97`) | example domain | 184 lines / 25 files, pattern `ledger` (-i) (examples): leave |

## docs and queue (root `.context`, `.cdd`, `scripts`, story_tests, queue titles and steps)

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| "tick", "ticks" | marks done / accepts (Source: as for tools: `queue-instructions.md:36`, `tools-model.md:258`) | | 26 lines / 4 files in the root `.context` only (pathspec `.context`), pattern `\b(tick\|ticks\|ticked)\b` (-i): `.context/story-map-hand-edits.md` |
| "tick", "ticks" | marks done / accepts (Source: as for tools) | | 44 lines / 7 files in every `.context` folder of the repository (pathspec `:(glob)**/.context/**`, so `tools/.context` and the others as well as the root), pattern `\b(tick\|ticks\|ticked)\b` (-i) |
| "tick", "ticks" | marks done / accepts (Source: as for tools) | | 23 lines / 8 files in `story_tests`, pattern `\b(tick\|ticks\|ticked)\b` (-i): `accept_review_in_right_panel_story.test.md` |
| "owed", "paid", "pays" in queue steps and commit messages | **proposed:** `RulesNotRun`, `RulesBatchNotYetRun` (names on card 2cfa978669ca; in no code or `.context` yet) | the graph's rules not yet run, run in batches | queue card c62eddea46ce (steps), card 2cfa978669ca: read from `queue.show`, no `git grep` reaches the queue (its steps name `pay_owed_batch`, `RulesOwed.paid_for`, `BuildTask.pays`) |
| "owed" in commit messages | `RulesNotRun` | | 8 of the last 400 commits at d06637062, `git log -400 d06637062 --oneline -i -E --grep='\bowed\b' \| wc -l` |
| "settle" in `scripts` (all of it) | **proposed:** `HeapCollectedBetweenSubjects` for the unit guard; elsewhere name what is waited for | the unit guard's heap collection and other waiting in `scripts` | 23 lines / 3 files, pattern `settle` (-i) in `scripts`: `scripts/unit_guard/budget_formatter.py` (15), `budget_formatter_spec.py` (6) |
| "settles" in the unit guard (`SettledBetweenSubjects`) | **proposed:** `HeapCollectedBetweenSubjects` | runs `gc.collect()` and `gc.freeze()` as each subject starts | `scripts/unit_guard/.context/module-context.md:4,7`, pattern `SettledBetweenSubjects` in `scripts`: 5 lines / 2 files; commit messages call it "the heap settle" |
| "pays" (comment) | "costs", or name the time | | `scripts/test.ps1:226`, pattern `pays\b` in `scripts` |
| "pays" in commit messages | "costs" | | 8 of the last 400 commits at d06637062, `git log -400 d06637062 --oneline -i -E --grep='\bpays\b' \| wc -l` |
| "paid" in commit messages | "run" | | 9 of the last 400 commits at d06637062, same command (with `d06637062` after `-400`) with `\bpaid\b` |
| "catch-up" in commit messages | "the read after a restart" | | 13 of the last 400 commits at d06637062, same command (with `d06637062` after `-400`) with `catch-up` |
| "warm" in commit messages | "restore" | | 80 of the last 400 commits at d06637062, same command (with `d06637062` after `-400`) with `\bwarm` |
| "Ledger-N" | "Defect N" | | see space |
| "kept" (`KeptWorkers`) | **proposed:** `Cached*` | | `.context` markdown, pattern `Kept[A-Z]`: 15 lines / 10 files |

## Other banned-list words, counted for renaming

- **rows**: 547 lines in `cdd_guidance` (154 files), 33 in `story_tests` (20), 105 in `harness` (23), 7 in `tools` (4), 20 in `space` (12), 4 in `.context` (3), pattern `\brows\b` (-i); the earlier larger figures also counted words that contain "rows", such as "arrows". Mostly the sense the explorer and tables already use (a story explorer row, a table row, `StepRow`, `maxRows`); a rename needs your word on whether the UI's own "row" stays.
- **ticks**: 117 in `tools`, 6 in `.context`, 8 in `story_tests`, 6 in `harness`, 4 in `space`, 1 in `cdd_guidance`, pattern `\bticks\b` (-i).
- **slots**: 13 lines in 5 files (`\bslots\b`). **binding**: 13 lines in 11 files (`\bbinding\b`), mostly TypeScript "catch binding". **hydrate**: 9 lines in 7 files, all DDD repository examples. **hosts**: 11 lines in 8 files (`\bhosts\b`).

## Questions for you

- Kept: rename the `Kept*` class names (about 300 uses; `Cached*` or `Held*`), or is the plain verb enough?
- Warm: is "restore" the word, since the module text says a saved graph "restores"?
- Tick: `marks done` for steps and `accepts` for reviews?
- Withdraw and retire: `unpublish` and `stop_replaced_server`?
