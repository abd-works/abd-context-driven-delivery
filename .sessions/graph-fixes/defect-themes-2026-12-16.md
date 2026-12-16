# Every open CDD defect, grouped into themes — 2026-12-16

Card f292a6f1cc2e, robot Sieve, bug-fix strategy steps 1 to 4. Checked against graph-fixes at b595cdc67. No code changed.

## In short

- **41 of the 46 open "CDD defect" issues no longer happen.** Each is fixed by a commit already on graph-fixes, listed below for the lead to close. Most of the slowness issues of 5 to 11 December ended when the knowledge graph began opening by names (1935bd539) and building inside the cdd server with no worker process (4759b6a34).
- **8 themes still happen.** Two of them break common use today: pages and the chat bar calling a cdd server that runs other code (770 failed calls today alone), and the Graph app's server being killed with the cdd server that started it, so the page says only "Failed to fetch".
- **Fix order under the Work Priority rule:** Theme 2, Theme 1, Theme 3, Theme 4, then Theme 5 as a design change; Themes 6 to 8 go to the Backlog.

## What was gathered

| Source | What it held |
|---|---|
| GitHub issues titled "CDD defect", open | 46 (#109 to #259) |
| Open cards about slow calls | c4001bd3ab73 (chat b9c72539, 6 slow calls), 33c0429ed024 (chat be040016, robot Graph, about 25 entries) |
| The lead's queue card 936101e89270 | 5 slow calls named for the slow-calls card |
| Backlog (`.sessions/_backlog/`) | 85 items; about 35 name a failure, the rest are features, near misses of a speed target, or tidy-ups |
| `~/.cdd/server.log` (stable lane, from 2026-12-14) and `~/.cdd/dev/server.log` | 143 kinds of failed tool call; most are callers passing a wrong path or format, which the tool refuses correctly (see the end) |
| Lead's additions on the card | the EXECUTIVE / ENGINEERING toggle on the Graph app; the Graph app server stopped with no notice; GraphBuildFailed, AppNotRegistered "Files", the whole-check saved graph refused for its overlay; card 65f1510b86a4 (with Keel) |

## Issues already fixed — for the lead to close

Every commit below is on graph-fixes (checked with `git merge-base --is-ancestor`).

| Issue | What went wrong | Fixed by |
|---|---|---|
| #112 | chat bar showed the host's raw "{} is not iterable" | 0c4a33b17 (`namedFailure` names cdd not answering) |
| #114 | heavy run could not remove its old worktree | c97196e4e |
| #116 | ticket.root_files resolved every path for every fidelity | c3d2176d2 |
| #132, #133, #134 | story-map.give_identities lost content, answered wrongly, skipped Sub-epic headings | the tool and every `<!-- id: -->` mark are gone: 2dc6c8626, 6e52e928f; nodes are joined by path |
| #138 | board.overview held behind after-edit checks queued on one whole build | bf61a93f3, then 4759b6a34 (no worker, no whole build per check) |
| #139 | board.overview quoted every violation to count it | 661cfb32d, 3fc85734d, ba5c5225e |
| #141 | a refresh diffed the whole graph in the worker | 315580b35 (GraphChanges gone), 4759b6a34; `GraphReads.refresh` reads exactly the named files |
| #146 | a format group press refused by switched-off practices | 5a3313a68 (`_format_fields` keeps a fidelity's formats instead of refusing) |
| #149 | front door swap did not reopen a chat's session | 448648f56; not seen in the logs since 2026-12-14 |
| #151 | a story map edit refused when the drawing lagged | fa48d539a (edits write their own lines) |
| #152, #163, #176 | open_in_session read the whole map on the server | 83cb84d99, 84fb98a79, 1935bd539 |
| #157 | a restart rebuilt the whole graph | 4f87f4aa7, 107852800 |
| #165, #170 | an edit after an outside change read every story file | b1d5d8f51, 35045d342, 995597a8c |
| #173, #174 | story map edits held behind whole builds | da725f321, 995597a8c, 4759b6a34 |
| #175 | StoryNodeNotFound after the build worker died | 4759b6a34: there is no worker to die; a build failure now fails in the call that asked for it |
| #187 | each changed-file check rebuilt the whole graph | 9288c2ce8, 85839206e, 3454616cc, fe4e172f3, then 1935bd539 |
| #188 | python could not write a Scenario's own lines | 26a3658b6 |
| #189 | every call read every ticket's reports and runtime.json | 661cfb32d |
| #191 | the server mixed old and new modules | 6c7553188 (all of cdd_guidance imported at start) |
| #197 | whole-graph sends to the worker | d3f38ce4b, 5e8e980f2, 4759b6a34 |
| #198 | a refused edit re-read the whole graph | `OpenedModel._put_back` now reads only the files it put back (`GraphReads.refresh` reads exactly those, 4759b6a34). Its Theme 2, why that description edit was refused, was not checked again |
| #200 | a screen removal could not be written to ux.json | 5dec55f58, 457c553f8 |
| #201 | graph.synch flushed the change log once per change | 1623ba6aa |
| #204 | a write over a hand edit rebuilt the whole graph | 3d4f9391b, 4759b6a34 (`_after_hand_edit` refreshes the one file) |
| #206, #209, #222 | board.overview checked the disk for every named file | 3fc85734d, ba5c5225e |
| #223 | /queue answered nothing-to-fork | 659072877 (both callers of `$.model.fork` fall back to a completion) |
| #224 | a new worktree built its graph from nothing | 107852800 |
| #235 | the first edit after a restart drew every drawing behind | 715e18cac |
| #242 | a one-file check walked every class per model call | 966fd8f27 |
| #253 | the background redraw dropped the drawing's kept document | 43e41fc94 |
| #256 | story.rename refused as a hand edit of a file it never touches | d1acd0e8d, at that call site; the general case is in Theme 7 |
| #258, #259 | the Graph app reported one dropped request as a failure | 1134820f6, b595cdc67. A stopped Graph app server shows the same "Failed to fetch": that is Theme 2, a different cause |

Server-log failures that no issue names, also fixed already:

- **item.set_steps, item-step.*, item.done, bot.new and others failed with PermissionError (WinError 5) on prompt-queue.json, about 95 calls, 2026-12-15 00:43 to 01:45 UTC.** Fixed by 60c6d24db (02:39 UTC the same night): `FileSwap` renames with POSIX semantics on Windows, so a reader holding the file no longer refuses the save.
- **GraphBuildFailed "the graph build's worker process exited with 1"** (dev log, 2026-12-07 and 08, also failing validate at validate.py:83) and the same on the stable lane 2026-12-15 13:59: the worker and `GraphBuildFailed` no longer exist (4759b6a34, 315580b35).

## Themes that still happen

### Theme 1 — A page, the chat bar or a saved file built from one commit meets a cdd server serving another

**What goes wrong.** A call reaches a server that does not have the tool, the app or the file shape the caller was built for, and fails with a name that says nothing about versions.

**Failures it explains**
1. `fix-sending.show` and `fix-sending.tell_failure` failed `ToolNotEnrolled` 386 and 385 times on the stable lane, 2026-12-16 17:16 UTC.
2. `app.open` failed `AppNotRegistered` for "guidance-panel" 4 times (2026-12-16 01:29 to 17:16) and for "Files" 14 times.
3. `ticket.files_under_workpath`, `ticket.fidelity_files`, `session.check_changed_artifact` and `scenario.remove` failed `ChangeLogUnreadable` ("too many values to unpack (expected 4)") on graph-ui's change log, 2026-12-15 17:17: a line written by newer code, read by an older server.
4. #250: the dev lane kept answering with old code after a pin. Fixed for a lane's own code by 1b989a81f (a lane restarts onto the code its runtime.json names), but not across lanes.
5. `cdd.restart` failed `ToolsetsDoNotImport` twice (2026-12-15) because the stable lane serves the main checkout as it stands while commits land in it.

**Root cause.** The stable lane serves the main checkout's working folder directly (`~/.cdd/runtime.json`: `"mode": "checkout"`, `C:\dev\abd-context-driven-delivery`), the dev lane serves a pinned copy of graph-fixes, and a call goes to a lane by the checkout of the project it names, not by the code the caller was built from: `ServerLanes.for_project`, harness/mcp/server_lanes.py:164-167. The pages and the chat bar mod are built from the newest branch, so a page opened without `?chat=` on the main checkout calls the stable lane for tools only graph-fixes has. Nothing compares what a caller expects with what the answering server publishes; the server's refusal (`ToolNotEnrolled`) names neither commit.

**Evidence the cause is right.** `FixSending.tell_failure` was added by f3353c10f (06:20 UTC). The main checkout's reflog shows it merged origin/main only at 19:39 UTC, so at 17:16 the stable server lacked the tool while the Graph app, running from the dev lane's runtime-e0fc9303e, called it. All 771 failures fall in that window, at 17:16.

**Predicted next failure, not yet tried.** The next tool added or renamed on graph-fixes that the chat bar or a page calls will fail `ToolNotEnrolled` from every chat in the main checkout until main is merged and the stable server restarts. Watch for it after the next rename; no scratch reproduction was made, since it needs two lanes.

**Also in this theme, level 5.** #109: the chat bar's `openApp` uses `app.server` without checking it (harness/chat-ui/pane/hooks/health/app-client.ts:31-37, `installedApp` at 46-50 trusts any JSON). Today's `App.open` always answers its server (harness/apps/app.py:686-689), so only an answer from another version could miss it; seen once, 2026-11-27.

**Level 2, broken in common use:** every rename on a feature branch fails the person's pages on main until the merge.

### Theme 2 — An app's server lives and dies with the cdd server that happened to start it

**What goes wrong.** The Graph app's server stops whenever the dev lane's cdd server is replaced, and the page then says only "Failed to fetch", "Reading the stages and practices failed: Failed to fetch" and "The chat was not told: Failed to fetch"; no file opens until someone runs `app.open`. The opposite also happens: app servers that specs started keep running after their spec's CDD home is deleted.

**Failures it explains**
1. The person's "why isn't file opening" (2026-12-16): nothing listened on 6173 until `app.open(app="Graph")` restarted it at 19:55:20 UTC.
2. 16 Graph app servers (`node --import tsx start.ts --cdd-home ...\Temp\cdd-run-*\b1\...` and `cdd-s-home-*`) started between 06:51 and 11:52 local by spec runs are still running; their CDD homes are gone.

**Root cause.** `AppServer._start_detached` (harness/apps/app.py:237-238) starts the app server with a bare `subprocess.Popen`, detached from the console but still a child of the cdd server by parent process; no owner records it and nothing ends it on purpose. When the front door replaces a server through `ServersBehind._retire` (harness/mcp/servers_behind.py:272-276), `_stopped` and `_forget` (288-304) call `LaunchedProcess.stop`, which runs `taskkill /T /F` on the old server's whole process tree (harness/process/launcher.py:334-341 and 353-362), so the app server goes with it. When a server ends itself instead (`_retire_this_process`, servers_behind.py:278-286), or a spec's server ends normally, its app servers are left running with nobody to stop them.

**Evidence the cause is right (the prediction, tried).** If the cause is the tree kill, an app server survives exactly when its cdd server ended itself, and dies when it was stopped from outside. Both seen today:
- The Files app server on 8783 (pid 61224) was started by stable server 61844, which ended itself at 17:16:01 UTC ("ending the cdd server ... ended"). It is still running.
- Dev server 51700 was stopped from outside at 19:47:27 UTC ("stopping the cdd server ... stopped"). The Graph app on 6173 was not running until the new server 60000 started it again at 19:55:20 UTC; its parent now is 60000.
- Predicted next: the Kanban and Story UI server on 8778 (pid 5304, child of stable server 13744) stops at the next stable swap that goes through `_retire`.

**#258 and #259** show the same words but a different cause: there the Graph app's server (pid 70372) ran without a stop and dropped idle connections, fixed by 1134820f6. A page whose server is gone should say so, not "Failed to fetch" three times; that belongs to this theme's fix.

**Level 2, broken in common use:** every repin or install that restarts the dev lane stops the Graph app, the person's main window.

### Theme 3 — Clean Engineering reads the same operation's code again for every question about a field, on the server's one interpreter

**What goes wrong.** Since builds run inside the cdd server (4759b6a34), a read that repeats work holds the interpreter every chat shares.

**Failures it explains** (slow-calls card c4001bd3ab73)
1. `ooad-class.new_class_after` of practices/clean-engineering/model/class-references: 10 s, 9.8 s of it Python, limit 1 s.
2. `graph.return_nodes`: 10.01 s, 9.4 s of it Python, limit 10 s.
3. `session.check_changed_artifact` of domain-model.md: 10 s, waiting on a `validate.validate` that ran 4.5 s of Python beside it.

**Root cause.** Both slow stacks stand in `MemberAnswers._assigned_in_operations` (cdd_guidance/practices/clean_engineering/reading/code_file.py:851-866). For each question "what type does field F of class C hold", it walks every operation that may assign it and calls `CodeIndex.span_of` (cdd_guidance/practices/clean_engineering/reading/graph_reading.py:761-768), which strips the operation's comments again with `CodeSpan.code_of` and scans the graph's parameter edges again, keeping nothing; each match then parses the span again (`_SpanCalls`). `AnswerGroups._read` (cdd_guidance/practices/clean_engineering/reading/answer_groups.py:63-84) repeats every read of a group of fields that depend on one another, up to `MOST_ROUNDS = 10` times. So the work grows as fields times assigning operations times rounds, all in Python on the request thread.

**Predicted next failure, not yet tried.** `graph.return_nodes` or any class edit on a class with many fields assigned outside its constructor, such as `GraphReads` in harness/graph/graph_reads.py, spends most of its time in `span_of` and `code_of`. To try: one `py-spy record` of `graph.return_nodes` named `GraphReads` on the dev lane after a restart (the lead's call, since it needs the live server).

**Also on the slow-calls cards, smaller or outside this theme:**
- `ticket.fidelity_files` 16.3 s, 10.5 s Python in `SharedStoryFile._names_read`: `ProjectStoryFiles._code_map` (cdd_guidance/practices/stories/model/project_story_files.py:225-231) parses every story test file on each call instead of reading the graph, against the `model-comes-from-the-reading` rule. Same family: work on the request thread that the graph already holds.
- `validate.validate` 30 s in `ChangedUses._texts_at` (git per file): harness/graph/changed_uses.py is no longer on graph-fixes (left out at merge 9d804e3c9), so this one cannot happen on today's code.
- Calls the stable lane forwards show only `McpAddress.send_lane_call`, 0.0 s of Python: the watch names the hop, not the work. Already on the Backlog ("The watch names a forwarded call's wait as send_lane_call", main checkout, 2026-12-16).
- `chat.check_in` 12 to 16 s waiting in `LaneFrontDoor.status` and `JsonFile._read_letting_swaps` while the dev lane restarted: every forwarded call runs `McpDaemon.ensure` first (harness/mcp/server_lanes.py:104-116). Only during a restart, so Backlog.

**Level 3, a wait of 10 seconds or more in common use.**

### Theme 4 — A member edit is refused when the code holds the member somewhere the class's own declaration does not

**What goes wrong.** The python write of a member edit looks for the member only on the class's own declaration and by the graph's kebab-case path, so an inherited member, a member the code already renamed, or a path spelled with underscores is refused and the edit waits in the change log.

**Failures it explains**
1. #255: `ooad-class.rename_member` of `story-keys` on `Screen`, inherited from `ServesStories` and already renamed in code: `MemberNotOnClass`, change waited, let go with graph.discard.
2. `ooad-class.remove_member` `MemberNotOnClass` 10 times through 2026-12-15 19:01 (`Screen` ... `shows_scenarios`), `rename_member` twice (`story_keys`).
3. `domain-class.edit_invariant` `MemberNotOnClass` 5 times on 2026-12-16 (pml-web's `CartDiscount`).

**Root cause.** `BaseClassModel._member_edited` (cdd_guidance/practices/clean_engineering/model/base_class_model.py:1065-1077) refuses whenever `members_called(read, named)` finds no member of that name on the class's own declaration; it never asks whether the code already holds the edit's result, whether in a base class or under the new name. `_member_at` (same file, 939-945) matches only the exact path the graph gives, so `story_keys` for `story-keys` is refused, and the refusal lists the paths without saying which spelling it wants.

**Predicted next failure, not yet tried.** `ooad-class.remove_member` of any member a class inherits waits for python the same way. Not reproduced: it needs a spec run in a scratch folder, which the fix card should start with.

**Not explained by this cause:** `ooad-class.edit_member` refused 7 times for `BoundedContextMap` ... `wire-events` (2026-12-15), though `BoundedContextMap` declares `wire_events` itself (cdd_guidance/practices/ddd/model/nodes.py:1789). It goes to its own look when the fix card reproduces it.

**Level 2:** a refused class tool leaves the model behind the code and robots are told never to make the edit by hand.

### Theme 5 — The board works out every ticket's counts on every read

**What goes wrong.** `board.overview` held a server thread over 10 s again and again. Four fixes each made the newest hot spot cheap; the next read found another.

**Failures and fixes.** #139 (quoting each violation, 661cfb32d), #189 (opening report files, 661cfb32d), #206, #209, #222 (a disk check per named file, 3fc85734d), and today `SessionGraph.violations_held` resolving every path 27 times a read (ba5c5225e). On the slow-calls card: `board.overview` 11.81 s on 2026-12-15 with 0.1 s of its own Python, so that one waited behind other work.

**Root cause.** `Ticket.column`, `Ticket.progress` and `FidelityProgress` (space/kanban/ticket.py, `_counted` at 1549-1556) work each count out on each read, cached only against a key that itself needs the disk or the graph to compute (`_gone_named_files`, 1558-1563). The bug-fix strategy's rule applies: a fourth fix in one place that did not hold means the design is the cause. Keep the counts as the graph's violations change, so a read only reads them; `.sessions/_backlog/stability-fixes/replace-cdd-polling-with-events.md` asks for the same.

**Not verified as still slow after ba5c5225e**, which the dev lane serves only since 19:46 UTC today. Level 3 if it comes back; the design card is worth cutting only then.

### Theme 6 — Controls of the whole page were left on panes when the windows became panes of one app

**What goes wrong.** The person, 2026-12-16: "belongs on panel not kg". The EXECUTIVE / ENGINEERING toggle sits in the Knowledge Graph pane, not on the guidance panel.

**Root cause.** The toggle is in `SiteNav` (space/guidance_panel/app/knowledge-graph/SiteNav.tsx:13-41), the standalone Knowledge Graph app's page header from harness/graph/app (04e302692, 2026-11-16), with the brand, the "Knowledge graph" label and Force reload. 5b02c79bf (2026-12-15) moved the app in as a pane under the guidance panel and kept that header whole (`KnowledgeGraphPane.tsx:38`). The guidance panel's own view (`guidance-panel-view.tsx`) draws no theme control, and the UX mockup still draws the toggle on the Knowledge Graph app (harness/.context/ux/KnowledgeGraph.dc.html:24); the panel's mockup carries the look only as a design setting (harness/.context/ux/Main.dc.html:913). The `moved-functions-leave-the-old-views` rule of the CDD architecture asks for the opposite.

**Prediction, tried and confirmed.** Every pane that was a page of its own should carry the same leftover. The File Explorer pane has its own theme button (space/guidance_panel/app/file-explorer/files-head-view.tsx:9-11), so the page has two theme controls and the panel none.

**Fix in one Panel card:** one theme toggle on the guidance panel, taken off `SiteNav` and `files-head-view`, and the mockups changed with it. Level 5 (looks wrong, stops nobody), but the person asked for it.

### Theme 7 — Hand edits and the text the graph keeps (Backlog)

- #256's general case: `FileTexts.of` (harness/graph/file_texts.py:157-169) raises `FileChangedOutside` with empty kept text when a file the graph never kept differs from disk and is not read as current, so a file nobody touched can read as a hand edit. d1acd0e8d reads such files again for story renames only. 8 hand-edit refusals in the stable log in three days, most of them real hand edits.
- #257: the leftover check reads a line number kept from before a hand edit. Rare (a hand edit between two calls).
- Backlog: "a whole-card rewrite drops notes under a skipped member line" (78 lines in 47 cards). Loses content only if a card is rewritten whole and Render's `render-keeps-every-line` keeps does not catch it; check that first, because a confirmed loss is level 1.
- Backlog: "a UX map with fields out of order refuses a relink", "batch ... a hand edit inside one batch", "a relink outside a call waits".

The robot brief says hand edits are the exception and rare cases are Backlog (the person, 2026-12-15). Level 5.

### Theme 8 — The first read after a start or a pin (Backlog)

- The repository's saved whole-check graph was refused once: "applied cdd_architecture, not no overlay" (dev log 2026-12-15 17:40; harness/graph/saved_graph.py:590), so the next check read the repository again.
- The saved graph of a worktree "in shape 8, not 12" (dev log), read again whole.
- Backlog items: first check after a load 21.5 s, first `return_nodes` after a restart 18 s, a repin waits minutes to retire the old server, three graph openings 0.6 to 0.9 s.

The person, 2026-12-15: a wait only just after a restart is Backlog. Level 5.

### #239 — not confirmed either way

A `graph.batch` of 3 edits took 17.93 s once, cause never profiled; suspected the same as #238, closed by 850063cc8 and 4a081014e. The slow-calls card measures a batch of 5 story edits at 1.9 s since. Close it once the heavy `node_batch_heavy_spec` passes, which card 936101e89270 already lists to run.

### Kanban — card 65f1510b86a4, already with Keel

`ticket.move_to` refused a parent with children and matched a stage's name with its case; both are fixed, moving a parent with its open children by 730983673 and matching a stage in any capitals by 730983673 and 9c0264fcb (card 65f1510b86a4). Its own theme (Kanban moves); no new card.

## Backlog items that name a failure

Placed by theme or left where they are. None of them is above level 4 on today's evidence, so none is cut as a card here.

| Backlog item | Theme or level |
|---|---|
| a-whole-card-rewrite-drops-notes-under-a-skipped-member-line | Theme 7; check for content loss first |
| a-class-with-no-code-carded-in-two-documents-is-two-nodes | own: one node per path for code-less cards; 3 classes; level 4 |
| a-link-holder-on-another-graph-is-loaded-by-its-source-file | own: StoryNodeNotFound for a thin-slice increment; level 4 |
| a-second-session-s-change-log-is-left-not-synched | Theme 1 family (session data across checkouts); level 4 |
| applying-overlays-after-a-refresh-drops-other-files-nodes | own: `GraphReads.apply_overlays` reads the narrowed scope (harness/graph/graph_reads.py); only on load_files graphs; level 4 |
| a-project-s-own-overlay-did-not-apply-in-a-load-files-read | same as the line above, likely |
| an-unknown-tool-argument-fails-as-a-typeerror | own: the MCP layer passes unknown arguments through; level 5 |
| rename-concept-refuses-a-change-of-capitals-only | Theme 4 family (member and concept matching); level 5 |
| renaming-a-class-to-a-name-another-language-uses-splits-it | Theme 4 family; level 4 |
| story-rename-answers-with-the-story-s-old-folder | own: wrong answer, files right; level 4 |
| story-make-story-test-writes-the-old-single-file-story-test | own: Story tests area; level 4 |
| story-tests-that-depend-on-which-toolsets-ran-before | own: test order; level 4 |
| panel-and-file-viewer-keep-different-findings | Theme 5 family (counts worked out two ways); level 4 |
| practice-chips-fade-when-a-practice-is-switched-off | Theme 6 family (panes drawn apart); level 5 |
| install-leaves-a-stale-copy-of-the-release-command | Theme 1 family (an install aimed at the wrong folder); level 4 |
| no-node-tool-removes-notes-under-a-story-s-evidence, no-node-tool-writes-a-scenario-s-realization-block | missing node tools, not failures of a tool; level 4 |
| a-failing-heap-walk..., the-heap-walk-thread-starts-inside-the-lock, controls-may-inherit..., the-kanban-s-chat-choice-can-flicker... | never seen to fail; stay on the Backlog |
| every near miss of a speed or memory target | Backlog, as the person said on 2026-12-15 |

## Server-log failures that are callers' mistakes, not defects

`CddGuidanceUnknown` (19 `item.set_steps`, such as "No format 'code' in stories-acceptance-tests"), `PersistentNodeNotFound` and `StoryNodeNotFound` with paths that were never on the graph (`.../x`, `zz-missing`, `nonexistent-check`), `PromptNotQueued` for cards already taken off, `TitleTooLongError`, `StepNotPlanned`: each tool refused a wrong argument and named what it holds. One real defect among them is on slow-calls card 33c0429ed024: a not-found refusal took 10 to 30 s on an older server because it read files again before refusing ("A refusal must answer before any read again"); not checked on today's server.

## Fix order under the Work Priority rule

No theme is level 1: nothing found loses work or shows wrong content without saying so, unless the Theme 7 card-rewrite item turns out to lose notes.

1. **Theme 2, app servers killed with the cdd server** (level 2). It blocks the person's main window after every repin, and the fix is small and in one place. Start the app servers outside the cdd server's process tree, as harness/process starts detached processes, record who owns them, and have the page say its server stopped.
2. **Theme 1, callers and servers on different commits** (level 2). The most failures by count (about 800 calls in two days). Give a ToolNotEnrolled from a lane the commit it serves and the caller's, and route a page's calls to the lane its own code came from; merging graph-fixes to main often shortens the window meanwhile.
3. **Theme 3, field reading repeated on the interpreter** (level 3). Profile first, as the Performance overlay asks, then keep each operation's span once per read.
4. **Theme 4, member edits refused** (level 2 by kind, but fewer calls than Themes 1 and 2, and the class tools are one robot's area). Count a write whose result the code already holds as written; accept either spelling of a member's path.
5. **Theme 5, board counts** (level 3 when it recurs). A design change, only if a slow board read comes back after ba5c5225e.
6. **Themes 6, 7, 8 and #239**: Backlog, except Theme 6, which the person asked for and is one small Panel card.

## Leftovers found that are not mine to clean

- 16 Graph app servers (`node --import tsx start.ts --cdd-home C:\Users\jeffa\AppData\Local\Temp\cdd-run-*\b1\...`, and two with `cdd-s-home-*`) left by spec runs this morning, pids 36200, 61752, 71048, 53600, 63196, 66076, 72860, 18424, 71788, 65168, 31112, 69580, 17988, 28100, 16336, 44096; their CDD homes are deleted. They come from Theme 2's cause: the spec that started them never ends its app server.
