# cdd server failures, 2026-12-15 00:11 UTC to 2026-12-16 22:39 UTC, grouped by cause

Read only: no code, guidance, queue or Backlog was changed. Sources: `~/.cdd/server.log` from its first line of 2026-12-15 (line 33731) to its end, `server-faults.log` (no Python faults, only the "writes its Python faults below" headers of 51 server starts), `failure-fixes.json`, `stops-told.json`, every prompt queue (the graph-fixes session queues, every chat's queue under `~/.claude/cdd-chats`, every session queue of the main checkout: 1,198 cards on 114 queues) and the 147 Backlog files of `abd-context-driven-delivery/.sessions/_backlog`. This follows the earlier reading `.sessions/graph-fixes/defect-themes-2026-12-16.md` (card f292a6f1cc2e) and names its themes where a group is one of them.

**2,870 failures**: 1,997 failed tool calls, 28 refused calls, 775 calls over their speed or memory target, 21 slow-call notices nobody received, 49 tracebacks with no failed call above them.

**Times are "at or after".** Most log lines carry no time; each failure takes the time of the last stamped line above it (a server start). A burst therefore shows one time, such as the 1,460 `fix-sending` failures all at "17:16:32".

**Fixed later?** The server runs e7e7f79dcb12. The 17 commits on main after it, up to 0e510904c, only add Backlog items, so **nothing below is fixed on the code the server runs**. Where a card on graph-fixes fixed a group, it says so; that fix reaches the person only when graph-fixes is merged and the server repinned.

Kinds of cause: **(a)** a defect in CDD's code; **(b)** a tool whose arguments or answers make agents call it wrong; **(c)** an agent calling it wrong where the refusal already said what to do; **(d)** expected and harmless; **(e)** slowness.

Priority, by the Work Priority rule: **1** loses work, shows wrong content or blocks other work; **2** broken in common use with no way around; **3** a wait of 10 seconds or more in common use; **5** rare, an easy way around, or cosmetic.

## Summary, ranked by priority then count

| Group | Cause | Kind | Count | Priority | Covered by | New and real? |
|---|---|---|---|---|---|---|
| G02 | A caller built on one commit reaches a server serving another (Theme 1) | a | 1,481 | 2 | done card db0845b49eb4 (graph-fixes only); open d016e32f384c | no |
| G01 | Windows refuses to replace a chat's `prompt-queue.json` while another process holds it | a | 122 | 2 | none | **yes** |
| G14 | An edit waits behind a change no format wrote, or a change the log cannot find | a | 33 | 2 | open 16bdb756ecda; Backlog `a-relink-outside-a-call-waits-in-the-change-log` | partly: the RunNotFound part is new |
| G06 | A slow-call notice is sent to chat `''` and reaches nobody | a | 22 | 2 | none | **yes** |
| G08 | pml-web's domain model keeps the template's unfilled heading as its top context | b (and taxonomy theme 2) | 9 | 2 | done bcdb56d26ba1 and 293cde878978 (graph-fixes only); open f013c2eae339 waits on it | no |
| G17 | `sessions.switch` does not find a worktree's session | a (suspected) | 8 | 2 | none | **yes, needs a look** |
| G09 | DDD class tools fail `KeyError: ('path', 'customer', 'credentials')` on pml-web | a | 3 | 2 | done bcdb56d26ba1 (graph-fixes only) | no |
| G18 | A call waits behind other work on the server's one interpreter, or behind the forwarding hop | e | 502 (213 of 10 s or more) | 3 | open c4001bd3ab73, 4a59321f0013, 33c0429ed024, d81405192281; Backlog `the-watch-names-a-forwarded-call-s-wait-as-send-lane-call` | no |
| G19 | A call's own work is slow (graph.batch, validate, refresh, check_changed_artifact) | e | 161 (57 of 10 s or more) | 3 | open c4001bd3ab73, 9f6106634f1a | no |
| G20 | `chat.check_in` waits up to 81 s "with nothing else running" | e | 86 (82 of 10 s or more) | 3 | open 33c0429ed024 (in part) | partly |
| G07 | Node and member paths are hard to know, so agents guess or probe | b | 161 | 5 (see note) | open 0ff7ff30995a, 001b9bb77fdc, 19075971dc24 (member paths only); done 5f53780cfed7 | **yes for the path scheme** |
| G03 | A call cut off or not started by a server restart | d | 97 | 5 | none needed | no |
| G11 | Enumerated values (format, fidelity, practice, stage, rule) guessed wrong | b | 41 | 5 | open c460f653434d (`cdd_architecture` only) | yes, small |
| G05 | A chat still in the desktop app's spare folder calls board tools | d | 28 | 5 | none needed | no |
| G04 | A client dropped its connection; the server then answers twice | d (one small a) | 27 | 5 | none | no |
| G21 | The server holds over 500 MB per repository (up to 1,133 MB) | e | 26 | 5 | open 8b800c87c21c, 10ae6ae70c0a | no |
| G13 | Stale queue, card, step, robot or chat ids | c | 23 | 5 | none needed | no |
| G15 | Single code defects | a | 17 | 5 (one is 2) | done 1d714c1b67d9 (two of them) | yes, three small ones |
| G12 | Backlog titles: 64-character limit, items named by title only | b | 11 | 5 | none | yes, small |
| G16 | Other refusals that said what to do | c | 7 | 5 | none needed | no |
| G10 | Tool arguments the code does not take (schema and code out of step) | b | 5 | 5 | Backlog `an-unknown-tool-argument-fails-as-a-typeerror` | no |

## Groups

### G02 — A caller built on one commit reaches a server serving another (Theme 1) · (a) · priority 2

- **Count** 1,481: `fix-sending.show` 730, `fix-sending.tell_failure` 730, `app.open` 10 (`AppNotRegistered` for "Files" 7, "guidance-panel" 2, plus one `ServedCodeLacks` for "story-ui"), `ChangeLogUnreadable` 9 (ticket.fidelity_files 4, ticket.files_under_workpath 2, session.check_changed_artifact, scenario.remove), `ticket.files_under_workpath` `ToolNotEnrolled` 1, `cdd.restart` `ToolsetsDoNotImport` 2.
- **First / last** 2026-12-15 01:45 / 2026-12-16 17:16.
- **Word for word** `MCP tool fix-sending.show failed: ToolNotEnrolled: fix-sending.show is not a tool the cdd server publishes`
- **Reproduce** Open the Graph app built from graph-fixes while the stable lane serves the main checkout from before `FixSending.tell_failure` was merged; its fix-sending calls fail on every poll. For `ChangeLogUnreadable`: read `C:\dev\abd-cdd-graph-ui\.sessions\graph-ui\change-log.jsonl` line 131 with the served code ("too many values to unpack (expected 4)").
- **Covered** Theme 1 of defect-themes-2026-12-16.md; card db0845b49eb4 is done on graph-fixes, not on the served commit; d016e32f384c (dev lane runs old code) is open.
- **Note** The 1,460 fix-sending failures are one page polling, not 1,460 people; but every poll writes a full traceback, which is most of the log's size.

### G01 — Windows refuses to replace a chat's queue file while another process holds it · (a) · priority 2 · NEW

- **Count** 122: every queue write of chat `b57d8a77-1faf-4cb8-a368-b471ff745129` failed for about an hour: item.set_steps 33, item-step.done 23, item-step.edit 21, item.done 11, item.answer 5, bot.new 4, bot.start 3, bot.pause 2, and others; `chat.json` of the same chat refused 16 more times (chat.check_in, board.overview). One each on `.sessions/main/session.log` (queue.show_segment) and a pml story test file (board.show).
- **First / last** 2026-12-15 00:33 / 13:19; 110 of them in the hour after 01:00.
- **Word for word** `MCP tool item.set_steps failed: PermissionError: [WinError 5] Access is denied: 'C:\\Users\\jeffa\\.claude\\cdd-chats\\b57d8a77-1faf-4cb8-a368-b471ff745129\\prompt-queue.json.54548.55644.tmp' -> 'C:\\Users\\jeffa\\.claude\\cdd-chats\\b57d8a77-1faf-4cb8-a368-b471ff745129\\prompt-queue.json'`
- **Cause** The queue is saved by writing a temporary file and renaming it over `prompt-queue.json`. On Windows that rename is refused while any other process has the file open (a reader such as the chat bar mod or a robot's read, or a virus scanner). `chat.json` already has a short retry (`ChatStateFileHeld`, done card b11a00a8e062); the queue file has none, so the call fails and the robot's step change is not saved.
- **Reproduce** Open `prompt-queue.json` of a chat in another process without share-delete (for example hold it open in Python with `open(path)` on Windows) and call `item.set_steps` on one of its cards.
- **Covered** No card or Backlog idea names it. Open d81405192281 is about the cost of reading the queue, not this.
- **Why 2** Every robot of that chat was blocked from recording its steps for an hour, with no way around but waiting.

### G14 — An edit waits behind a change no format wrote, or one the log cannot find · (a) · priority 2

- **Count** 33: `EditWaitsInChangeLog` 12 (ooad-class.new_member 8, new_class_after, set_bases, scenario.rename), `RunNotFound` 11 and `LookupError` 1 on the markdown and code story tests of *Write Node Edit To Markdown* / *To Code*, `graph.discard` `ChangeNotDiscarded` 5, `StoryMapEditRefused` 3, `OwnLinesNotWritten` 1, `FileChangedSinceReadError` 1.
- **First / last** 2026-12-15 01:18 / 2026-12-16 22:39.
- **Word for word** `python has not written an earlier change of cdd_guidance/practices/ddd/rules/tactical.py, which waits in the change log, so change 2433 (new_class_after on practices/ddd/rules/exactly-one-root) waits behind it`; and `no scenario of story_tests/.../write_node_edit_to_markdown_story.test.py is called 'Each practice writes a fact of its node on the node's heading in its markdown file | DDD | m...` (graph.synch, repeated at each synch).
- **Cause** One change a format cannot write stays at the head of the file's queue in the change log, so every later edit of that file waits; and a change to an outline example's run, named `scenario | example | ...`, is looked for by a run name the story test does not use, so synch fails on it every time.
- **Reproduce** The set_bases case is written up on card 16bdb756ecda; for RunNotFound, rename an example of the outline in write_node_edit_to_markdown_story.test.md and run graph.synch.
- **Covered** 16bdb756ecda (open), Backlog `a-relink-outside-a-call-waits-in-the-change-log`. RunNotFound is on no card.

### G06 — A slow-call notice is sent to chat `''` and reaches nobody · (a) · priority 2 · NEW

- **Count** 22 (chat.check_in 6, session.check_changed_artifact 4, graph.batch 2, failure-fix.of 2, spec.new_description at 105 s, and others).
- **First / last** 2026-12-15 00:33 / 16:51.
- **Word for word** `ERROR:harness.metrics.watch:could not tell anybody of a limit passed: spec.new_description of graph-catch-up-spec: 105.391 s and still running, past its limit of 1 s ...` then `harness.chat.chat.ChatNotConnectedError: chat '' is not connected: it has never checked in` (cdd_guidance/practices/performance/breaks_told.py:49 and :78).
- **Cause** A call whose chat the server could not name (a robot, a page, or a call after a restart) is watched like any other; when it passes its limit, `breaks_told.tell` is handed an empty chat id and raises. The slow call is then told to nobody, so the mcp-fail-loud rule never sees it.
- **Reproduce** Make a call with no chat id (no X-CDD chat header) that runs past its limit, for example a `graph.batch` of several edits from a page.
- **Covered** No card or Backlog idea.

### G08 — pml-web's domain model keeps the template's unfilled heading · (b) · priority 2

- **Count** 9 (domain-class.edit_member 5, edit_invariant 2, set_bases, new_member).
- **First / last** 2026-12-16 16:37 / 17:16.
- **Word for word** `no DomainClass at '{boundedContext}/{sub-boundedContext}?/{aggregate}/' in src/.context/domain-model.md ... the DomainClass nodes written in src/.context/domain-model.md are at: "{boundedContext}/{sub-boundedContext}?/{aggregate}/"/billing/amount-due, ...`
- **Cause** The DDD template's heading placeholder was left in pml-web's `src/.context/domain-model.md`, and the reader takes it as a bounded context's name, so every class path in that project starts with the placeholder text and agents cannot guess one. A model written from a template without filling it in, and a reader that does not refuse an unfilled placeholder.
- **Reproduce** Read pml-web's `src/.context/domain-model.md` into the graph and call `domain-class.edit_member` on `CartDiscount`.
- **Covered** Done cards bcdb56d26ba1 and 293cde878978 on graph-fixes; pml-web's open card f013c2eae339 waits on it.

### G17 — `sessions.switch` does not find a worktree's session · (a, suspected) · priority 2 · NEW

- **Count** 8: sessions.switch 7 (`graph-fixes` 6, `graph-ui` 1), session.guidance_selection_after 1 (`no session at '.sessions/main/session.json'`).
- **First / last** 2026-12-15 19:01 / 2026-12-16 00:09.
- **Word for word** `sessions.switch failed on the dev lane: UnknownSessionError: no session is called graph-fixes; the sessions there are: main. Switch to one of them, or pass create to make a session called graph-fixes`
- **Cause, not confirmed** The graph-fixes session lives in the worktree `C:\dev\abd-cdd-graph-fixes`, but the call was answered for a project whose `.sessions` holds only `main`, so the chat's project was taken as the main checkout. Opening the session is the first step of every chat, so if confirmed it is broken in common use; the refusal's suggestion, `create`, would make a second session of the same name in the wrong checkout.
- **Reproduce** From a chat opened in `C:\dev\abd-cdd-graph-fixes`, call `sessions.switch(name="graph-fixes")` and check which project the server names.
- **Covered** No card or Backlog idea.

### G09 — DDD class tools fail `KeyError: ('path', 'customer', 'credentials')` · (a) · priority 2

- **Count** 3 (domain-class.set_bases, new_member, edit_invariant), 2026-12-16 16:37 to 17:16, on pml-web.
- **Word for word** `KeyError: ('path', 'customer', 'credentials')`
- **Covered** Fixed by done card bcdb56d26ba1 on graph-fixes; not on the served commit, so pml-web still meets it.

### G18 — Waiting behind other work on the one interpreter, or behind the forwarding hop · (e) · priority 3

- **Count** 502 over their target, **213 of 10 s or more**: session.check_changed_artifact 108, graph.batch 97, board.overview 55 (up to 102 s), chat.check_in 53, ooad-class.new_member 40. Causes as logged: `it waited in McpAddress.send_lane_call` 299 (83 of 10 s or more, the forwarded call's wait), the work of put-off reads 39, of graph.synch 29, of graph.batch 41, of session.check_changed_artifact 35, of validate.validate 11.
- **First / last** 2026-12-15 05:47 / 2026-12-16 22:39.
- **Word for word** `graph.batch of 3 edits: 21.315 s, past its limit of 1 s on dataset cdd-stories-250-node-scenarios-file; cause: it waited beside graph.refresh`
- **Covered** Slow-calls cards c4001bd3ab73 and 33c0429ed024, 4a59321f0013 (decision required), d81405192281 (queue reads hold the interpreter), Theme 3; Backlog item on send_lane_call naming the hop instead of the work.

### G19 — A call's own work is slow · (e) · priority 3

- **Count** 161, **57 of 10 s or more**: graph.batch 91 (up to 56 s), session.check_changed_artifact 15, validate.validate 15 (whole checks up to 796 s against 600 s), graph.refresh 12 (up to 29 s), render.render 3 (22 s).
- **Covered** c4001bd3ab73, 9f6106634f1a; Theme 3 for Clean Engineering reads.

### G20 — `chat.check_in` waits "with nothing else running" · (e) · priority 3

- **Count** 86, 82 of 10 s or more, up to 81.6 s, all between 2026-12-15 13:59 and 16:53.
- **Word for word** `chat.check_in: 46.254 s and still running, past its limit of 30 s on dataset one-chat-call; broken 2 times, at worst 46.254 s; cause: chat.check_in waited, with nothing else running`
- **Cause, not confirmed** A wait with no Python running points at a file or a lock, not work; the same window follows G01's held `chat.json`. Each check-in is the chat bar's heartbeat, so a chat silent for 15 s is shown as gone.
- **Covered** 33c0429ed024 names it among other slow calls; no card for its cause.

### G07 — Node and member paths are hard to know, so agents guess or probe · (b) · priority 5 by the rule; the largest group agents meet

- **Count** 161: `PersistentNodeNotFound` and `StoryNodeNotFound` 135, `MemberNotOnClass` 26. By the shape of the path given: a slug for a node that is elsewhere 74, a member path in another spelling 26, the probe `'x'` sent only to get the list of paths 21, a path starting `cdd_guidance/` 21, a title or bare class name instead of a path 19.
- **First / last** 2026-12-15 00:20 / 2026-12-16 22:39.
- **Word for word** `no OoadClass at 'cdd_guidance/practices/clean_engineering/reading/graph-reading' in cdd_guidance/practices/clean_engineering/reading/graph_reading.py, as the knowledge graph reads it; the OoadClass nodes written in ... are at: practices/clean-engineering/reading/class-model-as-read, ..., practices/clean-engineering/reading/graph-reading, ...`
- **Why (b), not (c)** Each refusal does list the right paths, so one retry gets through. But the path scheme differs from the file path an agent holds: files under `cdd_guidance/` are named without it while `harness/` and `space/` keep theirs, spec nodes drop their folder (`graph-reads-spec/...`), members are named by kebab case, and model headings that carry a file name become paths such as `harness/graph/graph-build-graph-build-py`. Agents probing with `'x'` 21 times shows no tool gives a node's path from the file and name they hold.
- **Reproduce** `ooad-class.new_member(file="cdd_guidance/practices/clean_engineering/reading/graph_reading.py", read_path="cdd_guidance/practices/clean_engineering/reading/graph-reading", ...)`.
- **Covered** Member spellings: open 0ff7ff30995a, 001b9bb77fdc, 19075971dc24, done 5f53780cfed7 (Theme 4, still refused afterwards). The `cdd_guidance/` prefix and the probing: no card or Backlog idea. Open 33c0429ed024 has a not-found refusal that took 20 s.
- **What it needs** Accept the path an agent holds (a file path with or without `cdd_guidance/`, a class name within the named file) or answer the node's path from file and name, in one change, rather than another refusal message.

### G03 — Calls cut off or not started by a restart · (d) · priority 5

97 (session.guidance_selection_after 75 from the chat bar's poll, queue.show_segment 10, cdd.restart 9). `session.guidance_selection_after was cut off before it finished, because the cdd server restarted for a repin or an install. Nothing of it was kept: call it again once the server is back, in a minute.` Harmless; server-faults.log records 51 server starts in all.

### G11 — Enumerated values guessed wrong · (b) · priority 5

41: item.set_steps 25 (format `markdown` for code fidelities 10, fidelity `code` 10, `development` 2, `acceptance_tests` 1, `yaml`, `json`, `python` for front-end code), validate.validate 3 (`cdd_architecture`, rule `every-scenario-has-a-state`), ticket.move_to `implementation` 3, queue.new_item 2, bot.new 2, failure-fix.report `fixing now` 2, graph.load_files `BDD`. `No format 'markdown' in ddd-tactics; ddd-tactics has: python, typescript, javascript.` Each refusal lists the values, but the tool schemas do not, and short names (`code`, `BDD`, `implementation`) are what the person and the guidance say. Covered only for `cdd_architecture` (c460f653434d); the stage name case is fixed by 730983673 on graph-fixes (card 65f1510b86a4).

### G05 — A chat still in a spare folder calls board tools · (d) · priority 5

28 refusals of board.overview, queue.show_segment, chat.check_in from 12 chats in `C:\Users\jeffa\.claude\spares\spare-*`, two at a time as each chat's board mod starts. `board.overview was called from the chat ..., which sent C:\Users\jeffa\.claude\spares\spare-PQjLgR, a spare folder the desktop app keeps a chat in before it opens in a project ...` Expected; the mod could wait for a project instead.

### G04 — A client dropped its connection · (d, with one small a) · priority 5

27 tracebacks (`anyio.BrokenResourceError` 18; `RuntimeError: Unexpected ASGI message 'http.response.start' sent, after response already completed.` 9). Harmless to the person; the second is the server trying to answer a request it has already answered, worth a Backlog line.

### G21 — Server memory per repository over 500 MB · (e) · priority 5

26, from 620 MB up to 1,133 MB with pml-web and the main checkout open. Covered by open 8b800c87c21c and 10ae6ae70c0a.

### G13 — Stale ids · (c) · priority 5

23: PromptNotQueued 8 (card already taken off), StepNotPlanned 5, ticket.move_to of a parent with children 3, DecisionNotWaiting 2, ChatNotKnown 2 (a session name `graph-fixes` or `main` given as a chat), ChatIdNotAnId 1, RobotNotFound 1, HumanStepIsThePersons 1. Each refusal says what to do.

### G15 — Single code defects · (a) · priority 5, one 2

- `KeyError: 'node_type'` in the graph build worker, so `graph.load_practice_roots` failed `GraphBuildFailed` 4 times on 2026-12-15 13:59 (10 log entries for 4 calls). Blocks board.show while it lasts: priority 2 if it recurs; builds now run inside the server (4759b6a34, graph-fixes), which may have removed it.
- `IndexError: list index out of range` (member_lines.py:251 `_span`) and `'Property' object has no attribute 'note_lines'`: done card 1d714c1b67d9.
- `'dict' object is not callable` from graph.return_nodes and graph.batch, 2026-12-16 10:55: no card.
- `render.render` worker `SyntaxError: invalid decimal literal`, 2026-12-15 09:58: no card.
- `ooad-class.new_class_after` `FileNotFoundError` for `space/guidance_panel/app/knowledge-graph/graph/FailureToasts.tsx` (a class added to a file not yet made): open 7dad85186164 names FileNotFoundError.
- `NoMemberWritten` for a `{static}` member line: no card.

### G12 — Backlog titles · (b) · priority 5

11: `backlog-item.create` `TitleTooLongError` 9 (`the title 'A Knowledge Graph ahead of a replaced change log waits up to 25 s to read whole' makes a name of 79 characters; shorten it to 64 or fewer`), `backlog-item.edit_text` given a file path or a slug instead of the title 2. The 64-character limit is not in the tool's description, and the items are files whose names agents see, so they reach for the name. No card.

### G16 — Other refusals that said what to do · (c) · priority 5

7: MemberNotRedeclarable, ClassPartNotEditable (a concept of that name exists), NodeNotAddable, LinkNotWritable, StoryLinkWithoutTarget, E2eReviewRefused, SavedGraphOutdated.

### G10 — Arguments the code does not take · (b) · priority 5

5: `Item.wait_on_person() got an unexpected keyword argument 'text'` (and `'question'`), `Item.add_step() ... 'state'`, `Queue.show_whole() ... 'item'`, `GraphExplorer.return_nodes() ... 'practice'`. The tool passes unknown arguments through to Python, so the agent gets a raw TypeError naming no argument it may use. Backlog `an-unknown-tool-argument-fails-as-a-typeerror` covers it.

## What is new and real

1. **G01** queue file replace refused on Windows: 122 failures, one chat's robots blocked for an hour. No card.
2. **G06** slow-call notices to chat `''`: 22 calls of up to 105 s told to nobody. No card.
3. **G17** sessions.switch on a worktree session: 8, cause to confirm first. No card.
4. **G14**'s RunNotFound on outline examples in story tests: 11. No card.
5. **G07**'s path scheme: the `cdd_guidance/` prefix and the missing way to get a node's path, behind 161 refusals and 21 probes. No card.
6. Small: G11 value lists in schemas, G12 title limit in the description, G15's `'dict' object is not callable`, render SyntaxError and `{static}` member.

Fixed on graph-fixes but still met on the served commit: G02 (db0845b49eb4), G08 and G09 (bcdb56d26ba1, 293cde878978), part of G11 (730983673). Merging graph-fixes and repinning is what ends them for the person and for pml-web.

## Evidence for the build-process themes of `.context/failure-taxonomy.md`

- **Theme 2, ignored the guidance, the pattern and the rules:** G08, a domain model written from the DDD template with its heading never filled in; G10, tools whose published arguments and Python signatures differ, which the CDD architecture's one-way generation of tools from annotated operations should rule out; G07's `cdd_guidance/` prefix, two path schemes for one kind of node.
- **Theme 5, the same area patched again and again:** G07's member refusals came back after card 5f53780cfed7 closed Theme 4 (three new open cards); G18 and G19's slow calls span several slow-calls cards, each fixing the newest hot spot.
- **Theme 1, said done without the real outcome:** G08 and G09 are done cards whose fix the person's pml-web project still meets, because the fix lives on a branch the server does not serve.
- **Theme 3, parallel work not coordinated:** G02, lanes serving different commits while pages and chats are built from the newest branch.

## Files

- `failures.jsonl`: one failure a line, with `at_or_after`, `line` (in server.log, counting only line feeds), `kind`, `tool`, `error`, `message` (first 300 characters), `file` and `group`.
- `extract_failures.py`: streams server.log from 2026-12-15 and writes failures.jsonl.
- `classify.py`: gives each failure its group and prints each group's counts.
- `coverage.py`: searches every queue and the Backlog for given words.
- `show_line.py`: prints given lines of server.log, counted the same way.
