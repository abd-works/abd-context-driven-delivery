# Invented terms: list for the person's review (card ed11efa3ccc5)

Nothing is renamed. Each rename is queued only after you say which word to use. "Equivalent" is the solution's own term where the module's `.context`, the story map, the model documents or the tool names already give one; otherwise it is a phrase I propose, marked **proposed**.

## What the search found

- Searched with `git grep` across harness (graph aside), space, tools, cdd_guidance, story_tests, every `.context` folder, `scripts`, `.cdd/robot-brief.md`, the last 400 commit messages and the queue's item titles and steps. Left out: `harness/graph` (its owed/paid names are queued as card 2cfa978669ca), generated files (`.html`, `.js`, `.json`, `.drawio`, `.whiteboard`, canvas `walk*.md`), `.sessions`, `test-area`, `sandbox`, `.retired`.
- **The money and debt words are almost only in `harness/graph`.** Outside it: "owed" appears nowhere in code, specs or `.context`; "debt" nowhere; "paid" is the bookstore sample domain (an order "is paid": `cdd_guidance` 65 files, `story_tests` 4 files, `harness/guidance/schema_spec.py`), which is the example's own domain, not an invented word; "pays" appears once as a money metaphor in a comment (`scripts/test.ps1:226`, "Each batch pays a process start").
- **Where the invented words do spread beyond graph:** the graph's background reads (`warm`, `let go`, `put off`, `catch-up`, `gives way`) as used in `space/session`, `harness/mcp`, `harness/agent_tools`; "kept" in class names; "tick" for marking a step done or accepting a review; "settle" in three unrelated senses; "withdraw" and "retire" in `harness/mcp`; "bucket" and "slots" in a few places; and defect "Ledger-N" labels in spec comments.
- **Commit and queue text:** in the last 400 commit messages "owed" is in 45, "pays" in 10, "paid" in 8, "warm" in 71 and "catch-up" in 12, nearly all about the graph's reads. In the queue, card c62eddea46ce's steps name `pay_owed_batch`, `OwedPayment`, `RulesOwed.paid_for` and `BuildTask.pays` (graph; covered by card 2cfa978669ca). No queue item title uses owed or paid; titles are already plain.
- **Already the solution's own terms, so left alone** (each defined in a module's `.context` or by the tool names): lane, pin and repin (`harness/mcp`), front door / *FrontDoor* (`harness/mcp/.context/module-context.md`), hand-out (`tools/.context/tools-model.md`), check-in (*ChatCommand*, `harness/chat/.context/chat-model.md`), class card (`cdd_guidance/practices/clean_engineering/clean_engineering.md`), card (the queue's and board's item), budget (the TDD supplement's speed budgets), hand edit, throwaway project (the test fixture name). `hydrate` (9 lines in `cdd_guidance`) is DDD's own repository term in code examples.

## harness (graph aside)

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| `Kept*` names (KeptDocument, KeptReads, KeptCodeFiles, KeptOperations, KeptEdits, KeptScans, KeptLines, KeptAnswers, KeptMark, KeptWorkers) | **proposed:** `Cached*` (CDR 0005 already says the session graph "is cached"); for what a worker holds, `Held*` | Something read once and held in memory or on disk between calls | 78 / 14: `harness/agent_tools/worker_process.py`, `harness/agent_tools/.context/module-context.md`. The plain verb "kept" (743 lines in harness) is ordinary English and stays; the class names are the concern |
| "settle" (UI tests) | **proposed:** "wait until the screen stops changing" | a UI test waits for the screen to stop updating | 163 / 24: `harness/chat-ui/pane/hooks/chat-bar/folded-reads.test.ts` (14), `server-health-client.test.ts` (10) |
| "retire" (`_retire`, `_retire_this_process`) | the module's own "replaced" ("the server it replaced", `mcp-model.md`); **proposed:** `stop_replaced_server` | stop the previous server after a restart | 170 / 62 across harness and space: `harness/mcp/servers_behind.py` (10), `servers_behind_spec.py` (10) |
| "let go" (`let_go`, `let_go_when_idle`) | **proposed:** `release_from_memory` | drop what is held in memory | 34 / 15 in harness (126 / 46 in all): `harness/agent_tools/thread_waits.py:350` |
| "withdraw" | "unpublish" (the module context says the address is "published") | a server removes the address it published | 38 / 14: `harness/mcp/mcp_daemon.py:315`, `harness/mcp/cdd_home.py:143`, `mcp_daemon_spec.py` |
| "warm", `warm_open_sessions`, `warm_open_in`, `_worker_warmed`, "warm-up" | the code's own "restores" ("a saved graph it restores"): **proposed:** `restore_open_sessions` | read and restore the open sessions' saved graphs after a start | 45 / 9: `harness/mcp/mcp_server.py:833`, `harness/agent_tools/tool_call.py:53,180`, `thread_waits.py` |
| "tick", "ticks", "ticked" | marks done (`item-step.done`); a review is **accepted** (`item.accept_reviews`) | a step marked done, or a person's yes on a review | 12 / 6: `harness/chat-ui/pane/hooks/chat-bar/session-card-view.tsx` (a ticked box: **proposed** "checked box"), `check-in-client.ts` (clock "ticks": **proposed** "each second") |
| "gives way" | **proposed:** "pauses between batches for the calls beside it" | a background run steps aside for calls | 14 / 7: `harness/agent_tools/thread_waits.py:113`, `harness/mcp/mcp_server.py:837` |
| "catch-up" (the graph's) | **proposed:** "the read after a restart" | the background read of changed files after a restart | 10 / 4: `harness/agent_tools/thread_waits.py:231`, `harness/mcp/mcp_server.py:1026` (git's `catch_up` with origin is a real git term: leave) |
| "settle" (file) `is_settled`, `SETTLE_SECONDS` | **proposed:** `has_stopped_changing`, `QUIET_SECONDS` | a file not written for 2 seconds | `harness/process/file_settling.py`, `file_settling_spec.py` |
| "binding" | **proposed:** "listening on the port" / "attached to" | claiming a port; a session attached to a chat | 6 / 5: `harness/process/process.py:123`, `harness/agent_tools/agent_tools.py` |
| "slot(s)" | **proposed:** "placeholders" | named fill-in places in a template, and CSS grid areas | 5 / 2: `harness/e2e_review/report/report.ts:435-480`, `harness/catalog_generator/AGENTS.md` |
| "bucket" | **proposed:** `hooks_of_event` | the list of hooks for one event | 3 / 1: `harness/hooks/hook_installation.py:119` |
| `Ledger` (example toolset with a clerk) | **proposed:** `Accounts` | sample toolset in spec examples: an accounting ledger | 5 / 5: `harness/mcp/_examples/call_outcomes/call_outcomes.py`, `harness/installation/repository_toolsets_spec.py`; the example's own domain, low priority |

## space

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| "warm", `warm`, `warm_open_in`, `_warm_waited_for` | the code's own "restores": **proposed:** `restore_graph` | read and restore the session graph after a start | 207 / 8: `space/session/session_graph.py` (52), `session_graph_spec.py` (110), `restart_warms_several_sessions_heavy_spec.py` (31), `space/kanban/board_overview_*_heavy_spec.py` |
| "put off" (`PutOffReads`, `put_off_reads`) | **proposed:** `ReadsNotYetRun` (matches your RulesNotRun) | reads the graph has not yet run | 47 / 10: `space/session/validation/changed_artifact.py` (15), `space/kanban/board_tools_examples.py` (9), `changed_artifact_spec.py` (7); the class itself is `harness/graph/put_off_reads.py` |
| "let go" (`let_go`, `let_go_when_idle`) | **proposed:** `release_from_memory`, `release_from_memory_when_idle` | drop a session graph or cache from memory | 66 / 18: `space/session/session_graph.py:168,181`, `sessions.py:409`, `space/kanban/progress_cache.py:81` |
| "catch-up" | **proposed:** "the read after a restart" | the background graph read after a start | 29 / 9: `space/session/restart_warms_several_sessions_heavy_spec.py` (`space/repo/worktree.py`'s is git's catch up: leave) |
| `worktree_astray`, `refuse_worktree_astray`, `TicketWorktreeAstrayError` | **proposed:** `worktree_on_another_branch` | a ticket's worktree sits on a branch other than its own | 16 / 6: `space/session/session_checkout.py:86` |
| "Ledger-N" in comments ("Ledger-1, card b3baca601096") | "Defect N" (`file-menu.spec.ts` writes "Defect #121"; the list is `.sessions/_backlog/chat-ui-defects.md`) | a numbered defect label | 5 / 4: `space/kanban/kanban_tools_spec.py:1029,1380`, `space/session/session_spec.py:462`, `practices/file_listing_spec.py:99` (and `harness/graph/node_filter_spec.py:3`) |
| "gives way" | **proposed:** "pauses for the calls beside it" | graph reads step aside for calls | 5 / 3: `space/session/session_graph.py:263,267` |
| `dropped_work` | **proposed:** `work_not_merged` | work a closed ticket left unmerged | `space/kanban/ticket.py:706` |
| "tick", "ticks" | marks done / accepts | UI checked boxes, clock beats | 10 / 7: `space/kanban/app/src/kanban/board/board-page.spec.ts` |
| "binding" | **proposed:** "attached" | a session tied to the MCP host | 1 / 1: `space/session/session_spec.py:1195` |

## tools

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| "tick", "ticks", "ticked" | marks done (`item-step.done`); a review is **accepted** (`item.accept_reviews`) | marking a step done or accepting a review | 117 / 13: `tools/.context/tools-model.md` (about a dozen: "the person's tick", "[review summary] step not ticked"), `tools/prompt_queue/prompt_queue.py` (42), `prompt_queue_spec.py` (19), `hooks/register.test.tsx` (20) |
| "settle" | **proposed:** "wait until the screen stops changing" | UI test helper that waits | 73 / 1: `tools/prompt_queue/hooks/register.test.tsx` |
| `Kept*` names | **proposed:** `Held*` / `Cached*` | | 7 / 3: `tools/.context/tools-model.md`, `tools/prompt_queue/robot_brief.py` |
| "slots" | **proposed:** "positions" (button positions in a width) | | 2 / 1: `register.test.tsx:2605` |
| "bookkeeping" | **proposed:** name what is kept, such as "the queue's saved state" | | 1 / 1: `register.test.tsx` |

## cdd_guidance

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| `Kept*` names (KeptDocument, KeptReads, KeptCodeFiles, KeptOperations, KeptEdits) | **proposed:** `Cached*` / `Held*` | | 208 / 45: `cdd_guidance/actions/render/kept_document.py`, `cdd_guidance/actions/.context/module-context.md`, `clean_engineering/reading/kept_reads.py` |
| "binding" | the language's own "catch binding" in TypeScript guidance stays; elsewhere **proposed:** "attached to" | | 71 / 29: fixtures, `ooad-model.md` (language term) |
| "warm" | **proposed:** `restore` | | 29 / 11: `clean_engineering/reading/compared_facts_spec.py` (8) |
| "put off" | **proposed:** `ReadsNotYetRun` | | 10 / 3: practice readings that call `PutOffReads` |
| "hosts" | "MCP host" or "toolset" where that is meant; **proposed:** "list elements" in the catalogue prose | | 10 / 7: `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py`, `lern_domain_driven.md` |
| "bucket" | **proposed:** name what is grouped | | 9 / 3 |
| "slot(s)" | **proposed:** "placeholder" | | 8 / 3: `cdd_guidance/practices/stories/app/story-map/story-map-views.tsx`, `stories/model/drawio/nodes.py` |
| "plumbing" | **proposed:** name the code: "host start-up, browser launch and construction code" | construction and start-up code | 3 / 3: `cdd_guidance/practices/bdd/bdd.md:117`, `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` (catalogue HTML repeats it) |
| "tick" | marks done | | 3 / 3: `cdd_guidance/agents/robots/strategic-robot.md`, `tactical-robot.md` |
| "ledger" | the bookstore/accounts sample domain | example domain | 159 / 25 (examples): leave |

## docs and queue (root `.context`, `.cdd`, `scripts`, story_tests, queue titles and steps)

| Term | Plain-English equivalent | What it means | Where (lines / files, examples) |
|---|---|---|---|
| "tick", "ticks" | marks done / accepts | | `.context` 24 / 3: `.context/story-map-hand-edits.md`; story_tests 19 / 8 (`accept_review_in_right_panel_story.test.md`); `scripts/install.py` |
| "owed", "paid", "pays" in queue steps and commit messages | `RulesNotRun`, `RulesBatchNotYetRun` | the graph's rules not yet run, run in batches | queue card c62eddea46ce (steps), card 2cfa978669ca; commit messages: "owed" in 45 of the last 400 |
| "settles" in the unit guard (`SettledBetweenSubjects`) | **proposed:** `HeapCollectedBetweenSubjects` | runs `gc.collect()` and `gc.freeze()` as each subject starts | `scripts/unit_guard/.context/module-context.md:4,7`, `budget_formatter.py` (15), `budget_formatter_spec.py` (6); commit messages call it "the heap settle" |
| "pays" (comment) | "costs", or name the time | | `scripts/test.ps1:226` |
| "warm" in commit messages | "restore" | | 71 of the last 400 |
| "Ledger-N" | "Defect N" | | see space |
| "kept" (`KeptWorkers`) | **proposed:** `Cached*` | | `.context` 69 / 8 |

## Other banned-list words, counted for the rename pass

- **rows**: 1477 lines in `cdd_guidance` (232 files), 302 in `story_tests`, 263 in `harness`, 98 in `tools`, 84 in `space`. Mostly the sense the explorer and tables already use (a story explorer row, a table row, `StepRow`, `maxRows`); a rename needs your word on whether the UI's own "row" stays.
- **ticks**: 117 in `tools`, 24 in `.context`, 19 in `story_tests`, 12 in `harness`, 10 in `space`.
- **slots**: 15 lines in 6 files. **binding**: 81 lines, mostly TypeScript "catch binding". **hydrate**: 9 lines, all DDD repository examples. **hosts**: 11 lines in 8 files.

## Questions for you

- Kept: rename the `Kept*` class names (about 300 uses; `Cached*` or `Held*`), or is the plain verb enough?
- Warm: is "restore" the word, since the module text says a saved graph "restores"?
- Tick: `marks done` for steps and `accepts` for reviews?
- Withdraw and retire: `unpublish` and `stop_replaced_server`?
