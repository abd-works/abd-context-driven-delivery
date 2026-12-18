## Card 1e2693a5c20b: Graph worker survives losing its answers folder
Signals: none

**Text:** From lead 95015c6b. Validate fails with GraphBuildFailed: the kept graph worker lost its answers folder. FileNotFoundError: C:\Users\jeffa\AppData\Local\Temp\cdd-graph-answers-40ywje0y\answer-11.json, from saved_graph.py:434 from_file <- graph_build.py:301 state <- graph_worker.py:92 carry_out. ~/.cdd/server.log near line 20808. Reproduce: validate.validate guidance stories-scenarios, paths [render_practice_graph_in_practice_explorer_story.test.md], edited_only true, on main at 8d8c396d3; before that it answered still_running for minutes.
**Steps:**
- [done] Read server.log near 20808: no one removes the folder; answer-11.json is removed. The worker carried out an order from answer-11 (on disk), read it to build, then read it again for the changes it answers (BuildOrder.stat …
- [done] Failing specs first: an answer replaced while a worker may read it stays on disk until a build next takes the worker's turn; an order whose state file is gone after the worker read it still answers its changes; a kept wo …
- [done] Fix: HeldAnswer.drop_replaced, called once a build holds the worker's turn; BuildOrder reads its state file once; the worker makes its answers folder before writing (_answered_at)
- [done] Unit specs graph_build 37, graph_worker 3, graph_reads 33, stale_graph 18, session_graph 38; worker_answer_handover_heavy 6 as the real run; commit ce6cee72f, pushed
- [pending] [review summary] Fix logic is correct: replaced answers are deleted only after the next build takes the worker's turn, and the worker reads its starting file once; each new example fails without its fix. Small problems:  …
**Run** robot the 2026-12-11T04:58 213 s working, stopped: done, tool errors 0, commits 1, compactions 0
  - report: Card 1e2693a5c20b is fixed, committed and pushed as ce6cee72f; it reaches the server at your next restart. **Card:** 1e2693a5c20b, validate failing because the graph worker lost its answer **Robot:** Bolt **Commits:** ce6cee72f **Cause** (from ~/.cdd/server.log, from line 20700 on): the answers folder was never removed; the one file answer-11.json was. 1. The worker built from answer-11.json, which was on disk. 2. It then read the same file a second time to work out what its build changed (graph …
**Run** lead lead 2026-12-11T05:05 30 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T05:12 61 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

**Graph:** 31 nodes touched, 15 added, 4 torn out later, violations net +1 (prefer-class-operations +1)
- reworked 7 nodes in commits with no card id
- reworked 6 nodes by card dfe7152b635a: Tidy the worker answer fix after review | commit: The worker answer fix tidied after review (card dfe7152b635a): HeldAnswer.drop_replaced takes the list of replaced answe
- reworked 3 nodes by card 60058fc5eccd:  | commit: An edge keeps a fact's values by a set, and the rule reach tells edges apart by their facts as a tuple, not as JSON text
- reworked 3 nodes by card 0691998bc64e: Checking one changed file takes 16.7 s; the person wants it far faster than 10 s | commit: A check that joins a refresh another check took waits until that refresh has answered before it reads its checked graph

## Card 894aaa51aa95: Server log failure, medium: since 18:18 UTC on 2026-12-10, 484 calls of chat.check_in (368), board.overview (84), cdd-ve …
Signals: none

**Text:** Server log failure, medium: since 18:18 UTC on 2026-12-10, 484 calls of chat.check_in (368), board.overview (84), cdd-version.check (32) and others failed with harness.mcp.mcp_server.ProjectNotNamed: "called from a chat whose folder the server cannot find: the Claude Code process holding its connection records none, nor does its transcript, and no X-CDD-Project header names one". Some chat's chat bar keeps calling without a project. Find which chat or client it is (the call's chat id and connection in the log), why its folder cannot be found, and fix it so the bar names its project, or so the server answers once with a clear failure instead of hundreds of times.
**Steps:**
- [done] Find the sender: the log names no chat (the failure logs no chat id or folder). 488 failures sit between the 18:18 swap and ~19:08 UTC (lines 7410-12768), none since. Every bar/band call sends chat_folder=$.session.root( …
- [done] Reproduced for real: an MCP call to the live front door (47800) with chat_folder=~/.claude/spares/spare-DjZ0J7 and a fresh conversation_id answers the same ProjectNotNamed text (scratch script dash-894/repro.py)
- [done] Fix: server (7808a6730) names the chat and the sent folder, a spare said as such, and logs the refusal as one line; chat bar (a8dbda017) shared/cdd-tool.ts keeps the refused folder (atom projectRefusal) and calls cdd no  …
- [done] Specs: chat_request_spec 18 pass, mcp_host_calls_spec 17 pass, chat-ui pane plugin test 121 pass (project-refusal.test.ts seen red with the gate removed), plugin validate passes. Heavy written, not run: mcp_server_host_h …
- [done] Report to the lead: cause, fix, commits, specs, heavy specs still to run, restart and plugin reload needed
**Run** lead lead 2026-12-10T23:50 55 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot the 2026-12-10T23:58 667 s working, stopped: done, tool errors 0, commits 3, compactions 0
  - report: Card [894aaa51aa95] is done (robot Dash). The refused calls came from a desktop chat waiting in one of the app's spare folders. The server now says which chat and folder it was and logs it in one line. The chat bar stops calling cdd from that folder after the first refusal. **Cause.** The log could not name the sender, because the failure recorded no chat id or folder. I worked it out from the code and the log: - 488 refused calls sit between the 18:18 UTC server swap and about 19:08 UTC (log li …
**Run** lead lead 2026-12-10T23:58 62 s working, stopped: turn_ended, tool errors 0, commits 1, compactions 0
**Run** lead lead 2026-12-11T00:00 723 s working, stopped: done, tool errors 2, commits 12, compactions 0
  - error: <tool_use_error>Blocked: sleep 45 followed by: tail -5 ~/.cdd/server.log cut -c1-220 grep -c "the Person turns the Knowledge Graph app pane on in the guidance panel, its app starting\"," /c/dev/abd-co

**Graph:** 167 nodes touched, 27 added, 0 torn out later, violations net +15 (limit-class-coupling +2, limit-class-response +2, prefer-class-operations +2, keep-class-methods-sharing-data +1, keep-module-files-maintainable +1)
- reworked 2 nodes in commits with no card id
- reworked 1 nodes by card fe762bc7ebbd: Restart the front door when its code changes | commit: cdd.restart starts a front door running older code again: an install on a lane serving a checkout from disk copies the f
- reworked 1 nodes by card a917aab10e66: Prove the front door replacement for real, and copy it on restart | commit: cdd.restart on a lane serving a checkout from disk takes the checkout's front door code into the lane's home first (CddH
- reworked 1 nodes by card d5ca25161b35: cdd.restart says the server did not start when it did | commit: A slow-starting cdd server is waited for while it beats, and reported truthfully when it does not answer (card d5ca25161

## Card ce34a8e0f9ae: From chat 95015c6b, medium: the decisions waiting on the person in the CDD chat bar band (the queue's [human review] ste …
Signals: none

**Text:** From chat 95015c6b, medium: the decisions waiting on the person in the CDD chat bar band (the queue's [human review] steps, e.g. card 80c572657cdc step 4, card 828a84dc0555 step 4) draw their text as plain text: a URL such as https://claude.ai/artifact/WTkg8JehaEQkTV1PXQYrGc cannot be clicked, and the text cannot be selected or copied ("the links in the decisions are not clickable or even selectable"). Expected: every URL in a decision is a link that opens in the browser, and all its text can be selected. Also ("they don't open in play mode so it doesn't help"): a design canvas link should open the canvas in play mode on the story explorer path the step names; if the artifact page can't take a mode or story in its address (it drops #story=), the band says plainly how to get there.
**Steps:**
- [done] Found the decisions band: tools/prompt_queue/hooks/queue/queue-view.tsx WaitingDecisionsView drew the question as one plain Text string
- [done] Each http/https address in a question is a Link (decision-links.ts questionParts, QuestionView); a claude.ai/design link gets a dim line: switch the canvas to play mode, then open the step's story in its story explorer.  …
- [done] register.test.tsx 394 pass (2 new, red on the old view); plugin validate passed; committed e462cf0bc and pushed
- [done] Reported to the lead
**Run** robot the 2026-12-11T00:31 1386 s working, stopped: done, tool errors 1, commits 3, compactions 1
  - error: <tool_use_error>Blocked: sleep 45 followed by: cat "C:\Users\jeffa\AppData\Local\Temp\claude\d1ee648ce3660209\e0e3aa50-5972-4cdb-9d00-9426acc44a9c\tasks\b8d9jgyn1.output". To wait for a condition, use
  - report: I finished all three remaining cards: ae8177b9ed81 and ce34a8e0f9ae with code changes, and 6f27fca2d8c6 as a consequence of the first. All three are marked done. Unit specs pass; I ran no heavy or e2e specs. --- **Card:** ae8177b9ed81, file listings hung while the graph made its first read (high) **Robot:** Dash **Commits:** 20647deff **What I found, checked live after b4e2136a8:** - `session.file` answered in 0.6 s, so it no longer hangs. - `session.all_files` still took over 115 s, against 75  …
**Run** lead lead 2026-12-11T00:36 389 s working, stopped: done, tool errors 1, commits 2, compactions 0
  - error: Exit code 1 (Bash returned no output)
**Run** lead lead 2026-12-11T00:54 27 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 12 nodes touched, 11 added, 2 torn out later, violations net +4 (operation-has-a-proving-test +2, limit-operation-parameters +1, use-intention-revealing-names +1)
- reworked 16 nodes by card 464bc569a503: Make the queue band readable at a glance | commit: Queue: every card has a one-sentence title (queue.new_item, bot.new items and item.add_interruption take one; none given
- reworked 4 nodes by card f7f29db9fedf: Open design canvas links at their step in play mode | commit: Story explorer opens the step a link from outside the canvas names: a plain name #story~<node path, / as ~>, the only ki
- reworked 4 nodes in commits with no card id
- reworked 2 nodes by card 85154588e11a:  | commit: Queue band: no tip on a card's step count or on a robot. The person, 2026-12-11: remove the step count's tooltip ("0/2")

## Card 1fbf70c52d81: DDD tactics: node edits in Python
Signals: none

**Text:** DDD tactics: node edits in Python
**Steps:**
- [done] Probed each domain-class edit named by order.py on a factory only code declares and on OrderLine (card + code). Found: rename left the CE class's name in the graph; a card+code rename named by code failed (DomainClass.na …
- [done] Python: rename renders the card or declaration over its lines and calls the declared CE class by the new name; span_taken hands code-declared edits (OoadClass.rendered_edits) to the CE class by its isA link; description  …
- [done] Refactor the fidelity's own line code to the one-node render: no hand line code left in DDD's Python edits; _DECLARED_FACTS removed (derived from OoadClass.rendered_edits). Left for others: a member rename/removal in Pyt …
- [done] Ran DDD unit specs (399 pass), markdown story test (152 pass), code story test (98 pass); commit --only, pushed
**Run** lead lead 2026-12-09T21:15 20 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T21:16 27 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T21:22 47 s working, stopped: done, tool errors 0, commits 1, compactions 0
**Run** lead lead 2026-12-09T21:23 13 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 48 nodes touched, 41 added, 0 torn out later, violations net +23 (gwt-steps-trace-to-domain-operations +17, code-steps-invoke-code +5, make-module-only-operations-private +1, put-logic-on-the-owning-resource +1, declared-exception-raised-by-a-test -1)
- reworked 9 nodes by card 4d2334061071: Let a class kind say whether its span is read as a card, instead of naming markdown | commit: A class kind says whether its own span is its card (span_is_card), instead of a class edit naming markdown: MarkdownOoad
- reworked 8 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN
- reworked 4 nodes by card d9d1eb36ecbc: Rename a DDD class's references in other cards by the graph's links | commit: A DDD class renamed on its card is renamed in each card that types a member by it, found by the graph's hasType and retu
- reworked 4 nodes by card 0c2b5bc43600: Keep a DDD class's node tools on the base class, and let the adapter make each edit | commit: A DDD class's description is written through the base class's edit_description tool: DomainClass gives the described hoo

## Card 52198710329b: Lane plugin folders are deleted despite their read-only flag
Signals: 2 robot runs, robot run stopped not done

**Text:** Found by Server on card afabddc1171d: ClaudeMarketplace copies the mods into each lane's claude-plugins folder with the checkout's Windows read-only flag on their folders, and its own rmtree(ignore_errors=True) calls (harness claude_marketplace.py lines 136 and 254) then cannot delete those folders. So a republish keeps old folders, and a plugin the code no longer publishes keeps an empty folder in the lane. Delete through FolderDeletion (as SpecServer.stop now does), test that a republish leaves no old folder and a dropped plugin leaves none, and run the heavy specs that publish to a lane.
**Steps:**
- [done] cdd_home_spec: a checkout whose mod folders carry the read-only flag, losing a board folder and the prompt queue's manifest; both examples red first
- [done] Fix: publish_from deletes through the new FolderDeletion.delete_unheld (clears read-only flags, leaves what a running program holds, no takeover, since it runs on every restart); _withdraw_all_but through FolderDeletion. …
- [done] cdd_home_spec 37, claude_plugins_spec 10; heavy cdd_home 2, cdd_home_lanes 8, cdd_home_pin 25, spec_support 5 all pass; committed with --only and pushed (272632759). Live lanes untouched
- [done] [review summary] Mostly sound, no blockers. delete_unheld clears flags and retries; held files are left in place and the fresh copy writes over them. No rmtree(ignore_errors) is left, and nothing slows a normal restart.  …
**Run** robot Server 2026-12-11T08:03 392 s working, stopped: stopped_not_done, tool errors 1, commits 1, compactions 0
  - error: Exit code 2 12:from harness.git.folder_deletion import FolderDeletion 37 examples ran in 2.1177 seconds harness/mcp/claude_plugins_spec.py
  - report: A lane's published mods are now deleted even when their folders carry Windows' read-only flag. A republish leaves no old folder, and a dropped plugin leaves none. It's committed and pushed as 272632759. I didn't touch the live lanes' folders and didn't restart. **What changed:** - **Republishing a mod:** `PublishedPlugin.publish_from` now deletes the plugin's old folder through a new `FolderDeletion.delete_unheld()`. It clears read-only flags and retries, and leaves anything a running program ho …
**Run** lead lead 2026-12-11T08:09 19 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T08:10 25 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Server 2026-12-11T16:13 324 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Card [52198710329b], robot Server: done. All three review problems were already fixed on main by later commits, so I verified the fixes and changed no code. **What fixed each problem** - **(1) The read-only examples didn't prove the fix.** 9bc57b87b moved them from cdd_home_spec.py to cdd_home_heavy_spec.py, because two real publishes in one example run over the unit budget. 30a4c7367 (card 66d16d4e3202) then made them mark the checkout's files read-only, and the lane's published files too, and  …
**Run** lead lead 2026-12-11T16:19 39 s working, stopped: turn_ended, tool errors 2, commits 0, compactions 0
  - error: HumanStepIsThePersons: step "[review summary] Mostly sound, no blockers. delete_unheld clears flags and retries; held files are left in place and the fresh copy writes over them. No rmtree(ignore_erro

**Graph:** 50 nodes touched, 9 added, 8 torn out later, violations net +2 (deep-module +1, keep-class-methods-sharing-data +1)
- reworked 9 nodes by card 7bb576fd3128: cdd_home_spec examples stay under the unit budget | commit: The cdd home examples that publish a changed checkout's mods a second time run in the heavy spec: real file copies twice
- reworked 1 nodes by card 66d16d4e3202: Read-only plugin tests use read-only files and fail without the fix | commit: A lane's published mod files are copied without the checkout's flags, and the read-only examples mark the checkout's fil
- reworked 1 nodes by card f1a3de7c3cf2: A partly withdrawn plugin is logged and withdrawn again | commit: Withdrawing a plugin the code no longer publishes takes its folder even after it lost its manifest, leaves a held file w

## Card 4db0ea1b4caa: Delete the old model parsers: every parser outside the graph's own readings (MarkdownStoryMap().read_folder used by view …
Signals: robot run stopped not done

**Text:** Delete the old model parsers: every parser outside the graph's own readings (MarkdownStoryMap().read_folder used by views, JsonUxMap().parse outside the UX reading, DomainTermLinks, StoryMapLinks, ClassModelLinks, CallCatalog, heading and link regexes, any adapter parse a view or render calls) is deleted with every caller, so views and renders can only take their model from the graph
**Steps:**
- [done] Survey each named parser: CallCatalog gone (Nova); StoryMapLinks and ClassModelLinks only write the graph's NodeLinks/node_place; read_folder used only by the Stories reading (stays) and spec fixtures; JsonUxMap().parse  …
- [done] Story UI save takes the map as read from the Stories reading (kept per file, read again once written since); ProjectStoryFiles.opened deleted with every caller (spec first)
- [done] DomainTermLinks folded into the Stories reading (each story's term targets a fact the graph gives the part); deleted from the markdown writer with every caller (spec first)
- [done] PracticeFormats.read file text: fold or delete each use (kept document, sketches, Stories boards, UX pages beside, CE own-code check, worker order); examples and fixtures (graph_view_examples, pack_orders, story_channel) …
- [done] Unit tier, commit by path, pull --rebase, push; report heavy/e2e specs touched; no repin unless the lane check allows
**Run** lead lead 2026-12-04T08:46 29 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: Input validation error: 'to' is a required property This tool's input schema was not in your prompt when you called it. The input schema is: {"type":"object","properties":{"chat":{"type":"string"},"p
**Run** lead lead 2026-12-04T08:55 69 s working, stopped: turn_ended, tool errors 0, commits 2, compactions 0
**Run** robot Sparky 2026-12-04T08:56 137 s working, stopped: unknown, tool errors 0, commits 1, compactions 0
  - report: Card [9220a17e3d48], Sparky: here is the design for the CDD architecture pattern, ready to show the person. I have built nothing for card [2e47a285c1f7] and committed nothing on this card; I'll wait for your go. **Name and place** - One pattern, `cdd_guidance/patterns/cdd_architecture/` (class `CddArchitecture`). - It replaces both `patterns/cdd_web_domain_access` and `builders/create_practice_guidance`. - Its nodes are code structure, so they go on Clean Engineering. The four web-access node ty …
**Run** lead lead 2026-12-04T09:04 29 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-04T09:15 13 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-04T09:29 46 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

**Graph:** 65 nodes touched, 37 added, 1 torn out later, violations net -1 (check-use-the-graph-cannot-see -2, use-typed-signatures -2, hold-state-on-the-object-not-in-parameters +1, put-logic-on-the-owning-resource +1, make-module-only-operations-private +1)
- reworked 28 nodes in commits with no card id
- reworked 3 nodes by card a62150a77d65: Story map view shows each story's scenarios from their own scenarios file, and edits go to that file | commit: Story map: each story the map sends names its scenarios files (scenarios_files), read-only: the markdown scenarios files
- reworked 3 nodes by card 8f8fc9af9a16: Stories story map: refactor node edits to the architecture in markdown, drawio and whiteboard | commit: An epic or story of an outline story map is renamed, described and given an actor by rendering the one node through the
- reworked 3 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN

## Card 7bb576fd3128: cdd_home_spec examples stay under the unit budget
Signals: robot run stopped not done

**Text:** Found by Server on card 52198710329b: three examples in harness/mcp/cdd_home_spec.py run 0.10 to 0.16 s against the unit tier's 100 ms budget: 'should publish the changed mod' (slow before) and the two new read-only-folder examples. Each runs real git through serve_from. By the slow-test-split-by-tier rule, fake the git branch lookup at the class serve_from already sends through, so the unit examples answer at once, and keep the real git crossing in a heavy example under the same subject. Run cdd_home_spec to all examples under budget.
**Steps:**
- [done] Profile the three slow examples: serve_from runs no git here (the checkout has no .git, so Checkout.branch returns without running git); the time is the real file copying publish_mods does, about 25 ms a serve_from, plus …
- [done] Move the examples that publish twice (changed mod with its new-version sibling, the two read-only-folder examples) to cdd_home_heavy_spec under the same subject 'a cdd home's Claude Code plugins'; the heavy spec now tear …
- [done] cdd_home_spec 33/33, slowest 0.087 s over four runs; cdd_home_heavy_spec 6/6, no cdd-home folder left
- [done] Committed 9bc57b87b with --only and pushed; report sent
**Run** robot Server 2026-12-11T08:09 192 s working, stopped: stopped_not_done, tool errors 0, commits 1, compactions 1
  - report: Card 7bb576fd3128 is done: `cdd_home_spec` now has every example under the 100 ms budget. Git was not what made them slow, so I did not fake the branch lookup as the card asked. I moved the slow examples to the heavy spec instead. **Why git was not the cause:** I profiled `serve_from`, and the slow time was real file copying. The test checkout has no `.git`, so `Checkout(...).branch` returns without starting git, and there was nothing to fake. Each `serve_from` copies the mods' files for real, a …
**Run** lead lead 2026-12-11T08:12 11 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 27 nodes touched, 14 added, 4 torn out later, violations net +0 ()
- reworked 5 nodes by card 66d16d4e3202: Read-only plugin tests use read-only files and fail without the fix | commit: A lane's published mod files are copied without the checkout's flags, and the read-only examples mark the checkout's fil

## Card 9c869bb9404c: [decision required] Smarter robot creation in the prompt queue's instructions: group cards into robots by theme and shar …
Signals: none

**Text:** [decision required] Smarter robot creation in the prompt queue's instructions: group cards into robots by theme and shared code module, keep work that must run in order on one robot, and limit how many robots run at once so they don't contend for CPU, memory, files, the browser pane or the cdd server; base the rules on published best practice for running parallel agents
**Steps:**
- [done] Research best practice for parallel coding agents (file ownership per agent, ordered work on one agent, few agents at once)
- [done] Rewrite the robot rules in prompt-queue.ts: one code area per robot, ordered work on one robot, at most 4 at once, one user of each single resource, theme on every robot (robot list shows NO THEME)
- [done] Every open card on a robot: the note names each card on no robot as NO ROBOT; mod tests, 9899cbe54
- [done] /queue sends the robot rules by default: sub-agent mode on by default and on when the queue is switched on; robots run only unit specs, the lead runs every tier at the end (52aee0aa0, 237/237)
- [pending] Reload the plugin once no robot is running (a reload ends the robots), so the chat reads the new rules
**Run** lead lead 2026-12-08T18:07 200 s working, stopped: done, tool errors 2, commits 1, compactions 0
  - error: Exit code 2 (Bash returned no output)
**Run** lead lead 2026-12-08T18:11 35 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-08T18:12 334 s working, stopped: done, tool errors 5, commits 4, compactions 0
  - error: Exit code 1 (pass) a chat that starts again tells the lead not to wait on a robot it can no longer reach [42.90ms] (pass) a chat that starts again reads the uncommitted changes in the folder the gone
**Run** lead lead 2026-12-08T18:20 232 s working, stopped: done, tool errors 4, commits 3, compactions 0
  - error: Exit code 1 (pass) checking on a stopped robot offers to mark its card waiting on the person or on another chat [36.44ms] (pass) a robot whose card waits on another chat is not checked on [36.11ms]
**Run** robot the 2026-12-08T18:24 196 s working, stopped: done, tool errors 4, commits 1, compactions 0
  - error: Exit code 1 (pass) a prompt being edited is left out of the queue the agent sees [43.39ms] (fail) Enter on an edited card puts the changed text on the card, in its place, and sends nothing to the cha
  - report: Gears here: card [167b170c68e4] is fixed, committed as 0490e71b0 and pushed. Pressing Enter on a card you are editing now saves the new text to that card, and nothing goes to the chat. The card is marked done on the queue. **Cause:** pressing edit (✎) puts the card's text in the prompt box. Only Alt+Enter and the + button saved the changed text back with `prompt-queue.edit`. A plain Enter sent the text to the chat as a new message, so the card kept its old text. **Fix:** - A new `putBackEditedCa …
**Run** lead lead 2026-12-08T18:59 9 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-08T21:06 54 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

**Graph:** 13 nodes touched, 8 added, 0 torn out later, violations net +0 ()
- reworked 8 nodes in commits with no card id
- reworked 7 nodes by card 464bc569a503: Make the queue band readable at a glance | commit: Queue: every card has a one-sentence title (queue.new_item, bot.new items and item.add_interruption take one; none given
- reworked 6 nodes by card 992b9322cc8d: Moving a card up or down in the band works: its ↑ and ↓ move it one place among the cards you see, in the single queue and in a robot's queue | commit: Prompt queue band: a card's ↑ and ↓ move it on screen at once, then on the cdd server (only the last waiting move redraw
- reworked 5 nodes by card e5d640aea846: Queue instructions in a markdown file: the robot rules and the queue's other instructions live in an .md file beside the mod, read at run time, written with mar … | commit: The prompt queue mod's words live in hooks/queue/queue-instructions.md: the robot grouping rules, the hand-out, the note

## Card de864049c829: Impacted heavy and e2e after each robot: the lead runs the heavy and e2e specs of the areas a robot changed as soon as i …
Signals: 2 robot runs

**Text:** Impacted heavy and e2e after each robot: the lead runs the heavy and e2e specs of the areas a robot changed as soon as it finishes, and the full run waits for every robot to be done or for the person's request from a band button
**Steps:**
- [done] Decided by the person (2026-12-08): after each robot finishes, the lead runs the heavy and e2e specs of only the areas it changed; the full unit, heavy and e2e run is kept for when every robot is done, or when the person …
- [pending] Story map and scenarios: generate stories-story-map and stories-scenarios in markdown (validate runs with it); impacted run after each robot; full run when all are done; full run on request
- [pending] Model: generate clean-engineering-model in markdown (validate runs with it); what the queue and the band gain
- [pending] Acceptance tests and code: generate stories-acceptance-tests, then clean-engineering-code, in code, tests failing first (validate runs with it); queue-instructions.md and the test-timing rule source; a band button that a …
- [pending] Unit specs and mod tests, commit --only and push
**Run** lead lead 2026-12-09T04:06 379 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T04:32 26 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T04:33 101 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T04:37 51 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T05:50 148 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T08:06 266 s working, stopped: turn_ended, tool errors 0, commits 2, compactions 0
**Run** robot Gears 2026-12-09T08:08 685 s working, stopped: done, tool errors 0, commits 2, compactions 0
  - report: I finished the first two of my four cards and stopped before the third, because my context window was past half full. Cards [07f62a08d709] and [5a575eb58918] are not started. I put a `[handoff]` note as the first step of [07f62a08d709], and none of my changes are left uncommitted. ``` Card: [6758af70d351] Robot: Gears Commits: 0b791b6e0 One place for waiting decisions: the cdd server answers every decision waiting on the person with the whole queue (Queue.waiting_decisions ...) Files: tools/prom …
**Run** robot Gears 2026-12-09T08:20 539 s working, stopped: done, tool errors 5, commits 5, compactions 0
  - error: Exit code 1 Traceback (most recent call last): File "<string>", line 8, in <module> AttributeError: 'NoneType' object has no attribute 'key' create 0.04669475555419922 stories-scenarios Fidelity
  - report: Story first (scenarios), then spec.
**Run** lead lead 2026-12-09T20:58 54 s working, stopped: turn_ended, tool errors 11, commits 0, compactions 0
  - error: The user doesn't want to take this action right now. STOP what you are doing and wait for the user to tell you how to proceed. Note: The user's next message may contain a correction or preference. Pa
**Run** lead lead 2026-12-09T21:00 47 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

**Graph:** 52 nodes touched, 28 added, 0 torn out later, violations net +7 (operation-has-a-proving-test +5, keep-functions-readable +1, use-intention-revealing-names +1)
- reworked 32 nodes by card 464bc569a503: Make the queue band readable at a glance | commit: Queue: every card has a one-sentence title (queue.new_item, bot.new items and item.add_interruption take one; none given
- reworked 29 nodes by card 0429c9013bb6: Show a strategic robot with its own detailed icons in the queue band, keeping today's icons for tactical robots | commit: The queue keeps each robot's kind, strategic or tactical, beside its theme: bot.new takes it, bot.set_kind sets it, a re
- reworked 27 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN
- reworked 12 nodes in commits with no card id

## Card 9bf1c8620ee0: The queue sends the chat nothing once no card is left to work: with every open card done or waiting only on the person ( …
Signals: none

**Text:** The queue sends the chat nothing once no card is left to work: with every open card done or waiting only on the person (a review summary to tick, a decision), it stops handing out, playing and sending notes, so the chat is not filled with take-prompt and robot-stopped messages
**Steps:**
- [done] Find every message the band sends the chat on its own and when each fires with nothing left to work; overlay cdd_claude_mod. Found from the lead's transcript: (1) 'Take prompt [b2919188e4b0] now' is sendTasksToSubAgents' …
- [done] Scenarios: generate stories-scenarios in markdown, by hand in .context/story-map-hand-edits.md; story Agent --> Send Nothing When No Card Is Left To Work, four scenarios (eee37313d)
- [done] Tests failing first, then code: generate stories-acceptance-tests, then clean-engineering-code, in code. prompt_queue_spec (6 failed first) and register.test.tsx (3 failed first), then ItemSteps.waits_on_person / awaits_ …
- [done] Unit specs and plugin test, commit own hunks and push: prompt_queue_spec 321 pass, stop_at_human_step story 6 pass, plugin test 366 pass, validate passed (warnings); 1bdbdc0b1 pushed
**Run** robot Gizmo 2026-12-09T16:53 651 s working, stopped: done, tool errors 1, commits 2, compactions 0
  - error: Input validation error: Additional properties are not allowed ('tool' was unexpected)
  - report: Card [9bf1c8620ee0] is done (robot Gizmo). Once nothing is left to work, the queue now sends the chat nothing, and the person's tick on a question step starts it again. The new code is not live yet: the server needs a `cdd.restart` and the band a plugin reload. I did neither, as the brief says. **Why each message fired** (from the lead's transcript): - **"Take prompt [b2919188e4b0]", repeated:** - Forge set step 3, a `[human review]` question, as not ticked. The queue then marked the card `[deci …

**Graph:** 26 nodes touched, 15 added, 0 torn out later, violations net +0 ()
- reworked 17 nodes by card 464bc569a503: Make the queue band readable at a glance | commit: Queue: every card has a one-sentence title (queue.new_item, bot.new items and item.add_interruption take one; none given
- reworked 11 nodes by card 0429c9013bb6: Show a strategic robot with its own detailed icons in the queue band, keeping today's icons for tactical robots | commit: The queue keeps each robot's kind, strategic or tactical, beside its theme: bot.new takes it, bot.set_kind sets it, a re
- reworked 9 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN
- reworked 6 nodes in commits with no card id

## Card 16954ff0f043: Defect fixes (priority over exploratory work), from the graph-fixes chat, seen in a py-spy dump of the dev lane (pid 421 …
Signals: 2 robot runs, robot run stopped not done

**Text:** Defect fixes (priority over exploratory work), from the graph-fixes chat, seen in a py-spy dump of the dev lane (pid 42176) on graph-fixes 577b2b3cd: (1) render.render of a file no practice's graph reads (.context/increments/complete-graph-first-architecture.md, answered "Drawn without links") still waits on a whole graph refresh in a worker build: Render._render_files -> RenderRequest.from_files -> PracticeFormats.graph_drawn (guidance/practice_formats.py:511) -> Graph.refresh -> GraphReads._refresh -> KeptWorkerProcess.run, so a whiteboard render of an increment takes minutes. When the graph holds no node of the paths, skip the refresh (same shape as #140 for write_grill_answer). (2) session.all_files resolves a path for every node of a practice that is switched off: SessionFiles.every_one_by -> WrittenFiles.held_among (practice_session_output.py:591) -> Ddd.claims_among -> DddReading. …
**Steps:**
- [done] Find #140's skip-refresh shape: #140 is still open, not fixed; no existing check, so write one (GraphReads.holds_none_of)
- [done] Defect 1: failing render_spec example, then graph_drawn skips refresh when the whole graph holds no node of the paths and read them as they are (or no practice reads them)
- [done] Defect 2: failing spec, then held_among skips switched-off practices and resolves each file once
- [done] Run unit specs of touched modules
- [done] Commit naming card and Scout; report
**Run** lead lead 2026-12-05T21:34 56 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** robot Scout 2026-12-05T21:35 667 s working, stopped: unknown, tool errors 5, commits 0, compactions 0
  - error: This agent is isolated in the worktree C:\dev\abd-context-driven-delivery\.claude\worktrees\agent-a9452de08e4f4b8d3, but this command names git in a form too complex to verify that it stays inside the
  - report: Waiting for the run.
**Run** robot Scout 2026-12-05T21:47 118 s working, stopped: unknown, tool errors 1, commits 2, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: Scout, card [16954ff0f043]: both defects are fixed, each with a spec that failed first. Commit ac22e8425 is on branch worktree-agent-a9452de08e4f4b8d3, on top of origin/main a04eb4e06. I have not pushed, repinned or messaged any chat. All five card steps are ticked. **About #140.** The card said to follow how #140 skipped the refresh for write_grill_answer, but #140 has not been fixed: the issue is still open and only says the fix is queued. So there was no existing "graph holds no node of these …
**Run** lead lead 2026-12-05T21:49 65 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-05T21:51 27 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 29 nodes touched, 21 added, 1 torn out later, violations net +9 (operation-has-a-proving-test +3, check-use-the-graph-cannot-see +2, layer-isolation +2, limit-class-methods +1, stubbed-boundary-has-heavy-coverage +1)
- reworked 21 nodes in commits with no card id
- reworked 4 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN
- reworked 3 nodes by card 0e0b37790f77: Server deadlock, critical (hangs every graph call, found 00:20Z on 2026-12-11, py-spy dump of pid 58472 in C:\Users\jeffa\AppData\Local\Temp\claude\s\8023131136 … | commit: Change Log replay runs against the graph as loaded, and an edit stops waiting once the call holding the graph builds in
- reworked 2 nodes by card e5a31b3c0cc7: Open the Story UI after a repin from the saved graph, reading again only the story practice's own files that changed (story map, thin slice, story tests), never … | commit: graph-fixes [e5a31b3c0cc7]: the Story UI opens after a repin without reading the code again. Every story map tool made t

## Card dad31d39f135: Human steps: a step tagged [human review] is the person's; when it comes up, the agent or robot stops, asks the person t …
Signals: robot run stopped not done

**Text:** Human steps: a step tagged [human review] is the person's; when it comes up, the agent or robot stops, asks the person to look or decide, and waits for their answer before going on
**Steps:**
- [done] Domain (prompt_queue.py): a step whose text starts with [human review] is a human step; when the card's pointer reaches it the card waits on the person; the agent's item-step.done/on and set_steps marking it done are ref …
- [done] Specs first, same names in prompt_queue_spec and the story test Stop At Human Step (scenarios + test)
- [done] queue-instructions.md (and its test fixture): at a human step stop, tell the person what to look at or decide, wait
- [done] Band: a human step not done is drawn with its own mark and colour, with a check button, and the step pointer's down arrow on it calls review_done; mod tests with the same names
- [done] Run touched unit specs and mod tests, commit --only and push (7f7d64f27), report to main
**Run** robot the 2026-12-09T01:20 668 s working, stopped: unknown, tool errors 0, commits 2, compactions 0
  - report: Both of my cards are done and pushed to main, and I reported each to main. **Card [19bf0f3318de]: handoffs keep the queue (commit df04ab05b)** - Writing a handoff now saves the calling chat's whole prompt queue next to it as `handoff-<time>.prompt-queue.json`, without being asked. The session code tells the queue through a new hook and does not import it. - When a chat opens the session, it takes the latest handoff once: - If the saved queue has any card not done, it replaces the chat's queue ex …
**Run** lead lead 2026-12-09T01:21 23 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-09T01:31 73 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 87 nodes touched, 73 added, 23 torn out later, violations net +28 (conforms-to-schema +13, operation-has-a-proving-test +5, limit-paths-through-a-function +2, scenarios-name-a-story-on-the-map +2, then-observes-an-example +2)
- reworked 67 nodes in commits with no card id
- reworked 19 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN
- reworked 19 nodes by card 0429c9013bb6: Show a strategic robot with its own detailed icons in the queue band, keeping today's icons for tactical robots | commit: The queue keeps each robot's kind, strategic or tactical, beside its theme: bot.new takes it, bot.set_kind sets it, a re
- reworked 16 nodes by card 464bc569a503: Make the queue band readable at a glance | commit: Queue: every card has a one-sentence title (queue.new_item, bot.new items and item.add_interruption take one; none given

## Card a962304144bd: Keep the knowledge graph in a file, so a cdd server that restarts loads it from the file and reads again only the files  …
Signals: robot run stopped not done

**Text:** Keep the knowledge graph in a file, so a cdd server that restarts loads it from the file and reads again only the files changed since, instead of reading the whole working copy
**Steps:**
- [done] Time the first show after a restart (before): 8 s on unchanged code; 78 s whole read after a repin
- [done] Graph.load_json on the base graph: keep graph.json, read again only files changed since, save after each refresh and after an in-place move; refuse an unparseable file by name
- [done] Heavy spec graph_restart_heavy_spec: 11 of 11; graph_current, graph_manifest, saved_graph specs pass
- [done] After, a saved graph made by other code: 37.5 s (load 3 s, rules 9 s, 2 changed files 22.5 s) instead of 78 s
- [done] Committed 26520aea8 (Cog); shipped to the dev lane by the lead
**Run** lead lead 2026-12-07T04:49 32 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** robot Cog 2026-12-07T04:49 2321 s working, stopped: unknown, tool errors 2, commits 2, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long
  - report: ## Cog, card [a962304144bd]: the knowledge graph now stays in graph.json across restarts and repins After a restart or a repin, the cdd server now loads the graph from `graph.json` and reads again only the files changed since it was saved. Before, every repin threw the file away and read the whole working copy again. The file was never the problem on a plain restart: with the code unchanged, the dev lane already answered the first story map show in about 8 s. Every repin changes the code, so eac …
**Run** lead lead 2026-12-07T04:50 14 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for SendMessage: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review
**Run** lead lead 2026-12-07T05:00 50 s working, stopped: turn_ended, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for SendMessage: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review
**Run** lead lead 2026-12-07T05:13 177 s working, stopped: done, tool errors 1, commits 0, compactions 0
  - error: The server-side auto mode classifier gave no verdict for Bash: another call in this response was changed after auto mode reviewed it, or could not be confirmed unchanged, so this call's review no long

**Graph:** 89 nodes touched, 72 added, 21 torn out later, violations net +4 (check-use-the-graph-cannot-see +1, every-class-carries-ddd-stereotype +1, keep-operations-small-focused +1, limit-operation-parameters +1)
- reworked 56 nodes in commits with no card id
- reworked 22 nodes by card 5620658abf2e: Make the Story UI load in seconds after any cdd server restart, repin included: load the saved graph.json as it is, with its rule results, and read again only f … | commit: Dash [5620658abf2e]: a cdd server restarted for any reason, a repin onto other code included, holds the saved graph.json
- reworked 8 nodes by card 0e0b37790f77: Server deadlock, critical (hangs every graph call, found 00:20Z on 2026-12-11, py-spy dump of pid 58472 in C:\Users\jeffa\AppData\Local\Temp\claude\s\8023131136 … | commit: Change Log replay runs against the graph as loaded, and an edit stops waiting once the call holding the graph builds in
- reworked 7 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN

## Card 940480cf89a2: Let keyboard Tab move through the band again
Signals: robot run stopped not done

**Text:** Review of 464bc569a503, problem 4: register.tsx:148-158 ui.focus guard swallows every focus move except to EDIT_BOX on the desktop, including keyboard Tab, so the band cannot be walked by keyboard and the ring stays on a closed edit box. Keep the ring still only for pointer presses.
**Steps:**
- [done] Failing test: a keyboard focus move reaches the next band element
- [done] Limit the guard to pointer presses
- [done] Run the plugin tests and commit
**Run** robot Queue 2026-12-11T05:17 1014 s working, stopped: waiting_on_decision, tool errors 1, commits 6, compactions 1
  - error: StepNotPlanned: item '9167b573e506' has 2 steps, so it has no step 3
  - report: I've fixed all eight review cards of [36afeab51f4f]. Each has its failing test written first, and each is committed and pushed to main. The card now ends with a `[human review]` step for the person. None of it is in their chat until they reload plugins, which I did not do. | Card | Commit | What changed | |---|---|---| | 5fa2adb6af51 | 02550c269 | When asking the engine for its sub-agents fails, the band asks again 5 s later, so a robot whose sub-agent ended no longer stays orange. | | 2d69b7282 …

**Graph:** 22 nodes touched, 17 added, 12 torn out later, violations net +3 (operation-has-a-proving-test +3)
- reworked 16 nodes by card 0e1f63a4a6d0:  | commit: Queue band: Tab moves the focus ring at once, and a click never sends it back where Tab left it. The engine refuses to l
- reworked 5 nodes by card 85154588e11a:  | commit: Queue band: no tip on a card's step count or on a robot. The person, 2026-12-11: remove the step count's tooltip ("0/2")
- reworked 5 nodes by card 24a641ee575c:  | commit: Queue band: each band keeps its own focus ring in memory, its held move cancelled by a press, another move or the band c
- reworked 5 nodes by card 91ea8bba96d2:  | commit: Queue band: each band keeps its own focus ring in memory, its held move cancelled by a press, another move or the band c

## Card dd78942e3557: Give a story removal more room under one second
Signals: none

**Text:** Give a story removal more room under one second
**Steps:**
- [done] Whiteboard render onto no previous board skips the read-back (WhiteboardStoryMap.render); spec red before (165804a61)
- [done] Story tests looked up once a build, not twice (GraphStoryMap._story hands them to GraphStoryLinks.of; StoryTree.story_tests/scenarios_files deleted). Not cached across an edit's builds: a node's places in other formats c …
- [done] Measured with a probe of drawn_removal_budget's project: 1.03-1.25 s before, 0.86-1.01 s after on this loaded machine; unit specs beside the change pass but the 2 known thin-slice rename examples; committed 165804a61

**Graph:** 82 nodes touched, 5 added, 0 torn out later, violations net +5 (keep-class-methods-sharing-data +2, layer-isolation +1, limit-class-complexity +1, limit-class-coupling +1, limit-class-response +1)
- reworked 5 nodes in commits with no card id

## Card 684bf0955500: The story canvas render writes its pages safely on Windows, or fails naming the file
Signals: robot run stopped not done

**Text:** Review of 66498bcf5fec, problem 1: ~/.cdd/server.log line ~15191 (2026-12-10, between 18:18Z and 22:39Z) holds OSError [Errno 22] Invalid argument from ux.render_story_canvas, writing harness\.context\ux\design-canvas\version-5\project\screens\work-in-a-session-1.dc.html through pathlib write_text. graph.batch's writes were moved to FileSwap(long_path(...)) in 98250efaf and be54cd30c, but the render's page writes were not. Find the cause (a path over 260 characters, a file held open, or a refused name) and write the canvas pages the same safe way, or through FileTexts, so a refused write fails with a plain message naming the file, with a failing spec first. Run the UX render specs, commit and push.
**Steps:**
- [done] Find the cause of server.log 15191's OSError [Errno 22] from ux.render_story_canvas: Windows refuses to open a file for writing while git diff maps it into memory. d050d7792 had moved the screens, canvas files and ux.jso …
- [done] Failing specs first: canvas_file_spec (text, copy, long path, refusal named in plain words) and file_swap_spec (write_bytes)
- [done] CanvasFile writes every render page, copy and report through FileSwap(long_path(...)) and raises CanvasFileNotWritten naming the file; FileSwap.write_bytes
- [done] Run the touched specs, commit with --only (7c8db6b90), push, report
**Run** robot Analyst 2026-12-11T10:30 223 s working, stopped: stopped_not_done, tool errors 0, commits 1, compactions 0
  - report: I fixed the render error from the server log (card 684bf0955500) in commit 7c8db6b90, which is pushed. It goes live with a server restart; no plugin reload is needed. The card's specs pass, and I sent the lead the report in the brief's form. **Cause:** Windows will not open a file for writing while another program has it mapped into memory. `git diff` does that to each tracked file it reads, and the refusal shows up as `OSError [Errno 22] Invalid argument`. An earlier commit, d050d7792, had alre …
**Run** lead lead 2026-12-11T10:33 45 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 50 nodes touched, 35 added, 0 torn out later, violations net +10 (put-logic-on-the-owning-resource +3, use-typed-signatures +3, avoid-vague-parameter-names +2, check-use-the-graph-cannot-see +1, hold-state-on-the-object-not-in-parameters +1)
- reworked 2 nodes by card 1c5dc90f214d: The story canvas render drops the page of a screen taken off the map | commit: The story canvas render takes out each page of its screens and context folders it did not write, such as a screen taken
- reworked 2 nodes by card 4e51459eee1f: Canvas content fixes from Analyst's recheck of version 1796979624-d40b | commit: Each artboard and canvas page of a screen is named after the screen, not its prototype's file name (card 4e51459eee1f).
- reworked 1 nodes by card 57990e958372: The canvas views and story canvas take colours from named brand tokens, checked by a spec | commit: One named set of brand colours for the guidance page's views: each view's script draws through BRAND, written by BrandTo
- reworked 1 nodes by card d87e3172edec: GuidancePage finds a Given's pane data by story path, not by words | commit: GuidancePage keys its step actions by the path of the When each one carries out (STEP_ACTIONS), as it keys a scenario's

## Card 085b4d8e4068: Fix CDD defect https://github.com/abd-works/abd-context-driven-delivery/issues/121 on this ticket's branch (handed over  …
Signals: robot run stopped not done

**Text:** Fix CDD defect https://github.com/abd-works/abd-context-driven-delivery/issues/121 on this ticket's branch (handed over from the group-members-by-concept chat): each file edit's session.check_changed_artifact runs a validate whose CheckedGraph calls GraphReads.hold_whole, so with no usable saved graph the first edit's check builds the whole graph in a worker and every later edit's check waits on the graph's changing lock, each holding a server thread for ten minutes and more; any render, validate or board read of that session's graph waits behind them. Check first what your #129 change (after-edit checks join one refresh) already covers, and fix what is left: an edit's check reads only the edited file and never queues behind another build for minutes (answer at once that it will be checked after the build, or say why it was not checked). Failing spec first, then the fix, the unit tier, p …
**Steps:**
- [done] Read how an after-edit check reaches the graph (ChangedArtifact -> Validate -> CheckedGraph -> GraphReads.refreshed) and what #129's join covers
- [done] Failing spec: an after-edit check while a refresh holds the graph answers at once that it is put off, never waits on the lock
- [done] Fix: check put off answers at once and runs after the refresh in the background (PutOffChecks); Files app says validated later
- [done] Commit 455789536, push, repin dev lane after ancestry check
- [done] Report resolved, comment commit on #121, close it
**Run** robot Sparky 2026-12-03T17:10 6331 s working, stopped: ran_out, tool errors 7, commits 6, compactions 1
  - error: Exit code 127 whole build: 679.3 s
  - report: You've hit your org's monthly spend limit · manage it in admin settings on the web · your 5-hour limit resets 4:10pm (America/Toronto)
**Run** lead lead 2026-12-03T18:07 182 s working, stopped: done, tool errors 2, commits 0, compactions 1
  - error: Input validation error: 'to' is a required property This tool's input schema was not in your prompt when you called it. The input schema is: {"type":"object","properties":{"chat":{"type":"string"},"p
**Run** lead lead 2026-12-03T18:47 27 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 37 nodes touched, 31 added, 0 torn out later, violations net +4 (make-module-only-operations-private +2, check-use-the-graph-cannot-see +1, put-logic-on-the-owning-resource +1)
- reworked 12 nodes in commits with no card id
- reworked 8 nodes by card 8b28b633695a: The close warning leaves out every file CDD writes itself, in every repository, whatever its .gitignore | commit: Closing a ticket never warns it loses a file CDD writes as it works, whatever the repository's .gitignore holds (card 8b
- reworked 2 nodes by card 1b6bf73a77e7:  | commit: Merge origin/main into every-view-reads-the-knowledge-graph (card 1b6bf73a77e7, Bolt)
- reworked 2 nodes by card c68d1011c2f3: From chat 95015c6b: ux.render_story_canvas {"new_version": false} sent no answer or progress for 300 s after the server restart, and Claude Code aborted it (MCP … | commit: graph restart: a graph whose overlays change keeps no manifest, so a session laying its overlays on its saved graph neve

## Card 7d52fe62717c: Pair a drawing's old and new ids by the node's path, not by position
Signals: none

**Text:** Pair a drawing's old and new ids by the node's path, not by position
**Steps:**
- [done] Harness: a render reports each cell it draws with the path(s) of the node(s) it draws (DrawnPaths gathering, as UnjoinedNodes gathers), keyed (paths, role); DrawnIds.paired pairs before/after renders by key with the rena …
- [done] Rename keeps what each drawing drew before the graph takes it (DrawnBefore with keyed ids, as removals do) and pairs that with the render after
- [done] Clean Engineering drawio and whiteboard, and DDD's drawio and whiteboard (which use CE's writer), report each cell's node path; drawn classes carry their node path from GraphClassModel
- [done] UX drawio and whiteboard report each cell's path; Stories drawio and whiteboard (Bolt's area, asked the lead) report theirs
- [done] drawn_ids_spec examples: a rename that changes the cell count, a reordered render, an attribute equal to a key; run graph and adapter unit specs, commit --only
**Run** lead lead 2026-12-10T18:27 12 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-10T18:43 53 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-10T19:31 499 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0

**Graph:** 473 nodes touched, 103 added, 6 torn out later, violations net +61 (put-logic-on-the-owning-resource +16, keep-class-methods-sharing-data +14, use-typed-signatures +7, limit-paths-through-a-function +6, limit-operation-parameters +4)
- reworked 11 nodes by card de297ab137fd: High, seen by the lead after the restart onto cc61aeaf7/200f81f87/31c956233: graph.synch raises and writes nothing: "CellDrawnWithoutPath: the drawio adapter dr … | commit: A format whose write raises during graph.synch is that format's failed write, told and kept waiting at its change, and t
- reworked 5 nodes by card 6c070de9e1fc: Remove a drawn node within the one-second budget | commit: A removal keeps only the cells drawn for the removed node and the nodes under it, and renders nothing after it (card 6c0
- reworked 3 nodes by card 42e48c0882a1: UX drawio_node_edits_heavy_spec: 7 of 10 fail after the drawings pair cells by node path | commit: A node a drawing draws only inside another node's cell is removed by drawing the drawing again, ids paired by path: Draw
- reworked 3 nodes by card a9b751363a0e: An old steps_served_alone field survives every format and copy, and every UX reader treats it alike | commit: An old map's steps served alone survive every format and copy: show_what and keep_served_by carry steps_served_alone, th

## Card 87ad1a743657: Code edits land at code nodes' line ranges from the Clean Engineering language readers, and the regex CodeOutline in res …
Signals: 4 robot runs, robot run stopped not done

**Text:** Code edits land at code nodes' line ranges from the Clean Engineering language readers, and the regex CodeOutline in reshaped_code is retired
**Steps:**
- [done] Read reshaped_code.CodeOutline, its callers (ReshapedCode only, via RenderedCode) and the readers' line ranges; Flow B (known area, render heavy specs cross it)
- [done] Failing spec: Python docstring holding a def-like line, TypeScript string holding a brace (both misread by the regex outline)
- [done] CodeOutline built from the Clean Engineering readers (classes, operations, properties with their lines), rendered text included; JavaScript reader reads plain fields (customer_id;) as the JS render writes them, spec firs …
- [done] Regexes deleted; render heavy specs once (83 examples green); unit tier 567-568/570 with only budget overruns, the near-budget examples fixed to read once
- [done] Committed b909a7f23, pushed, dev lane repinned to b909a7f23 after ancestry check
**Run** lead lead 2026-12-03T22:05 34 s working, stopped: turn_ended, tool errors 0, commits 1, compactions 0
**Run** robot Bolt 2026-12-03T22:06 869 s working, stopped: unknown, tool errors 0, commits 3, compactions 0
  - report: Card [f8d2afb1682c] (Bolt), second pass: steps 1, 2 and 3 are done, and step 4 is partly done. `_code_of` is retired; `PracticeFormats.read` and `parse` cannot be retired yet, for the reasons below. Everything is pushed, and the dev lane is repinned at a99c5c883 after the ancestry check (the lane was at 17b1de026). **Commits in this pass** | Commit | Step | What changed | |---|---|---| | 63d938011 | 3 | One `DocumentsRead`, in `harness/graph/documents_read.py`, replaces the two `_written_at` cop …
**Run** robot Sparky 2026-12-03T22:06 1231 s working, stopped: unknown, tool errors 0, commits 4, compactions 1
  - report: Card [87ad1a743657], Sparky: done. Commit b909a7f23 is pushed to every-view-reads-the-knowledge-graph. The dev lane was on a99c5c883, which `merge-base --is-ancestor` confirmed is in this branch; it is now repinned to b909a7f23. All 5 steps on the card are ticked. **Overlap with Bolt:** none. I did not touch PracticeFormats.read/parse, _code_of or the Story UI save. Bolt has an uncommitted probe in harness/guidance/practice_formats.py (`raise AssertionError("BOLT-PROBE _model_of_code")`). I left …
**Run** robot Bolt 2026-12-03T22:22 1051 s working, stopped: unknown, tool errors 3, commits 3, compactions 1
  - error: Exit code 2 /usr/bin/bash: -c: line 126: unexpected EOF while looking for matching `''
  - report: Card [3205d50d09df], Bolt: done. Commit 2d8baac58 is pushed, and the dev lane is repinned to it (the lane's commit b909a7f23 is an ancestor of HEAD, checked first). All five steps are ticked on the card. **What changed** - **Load reads no file.** `StoryMap.load` now answers `OpenedStoryMap(path, session).shown()`, which is the map the knowledge graph built of the file (GraphStoryMap). The Story UI and agent tools edit that map. - `OpenedStoryMap` no longer takes a parsed map. It keeps the map it …
**Run** lead lead 2026-12-03T22:26 29 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** robot Sparky 2026-12-03T22:27 2301 s working, stopped: unknown, tool errors 3, commits 1, compactions 1
  - error: <tool_use_error>File has been modified since read, either by the user or by a linter. Read it again before attempting to write it.</tool_use_error>
  - report: Card [e74e14da7739], Sparky. Deviations phase 4: the graph's nodes now decide which files belong to a fidelity, with no folder globs for those files. Four of the card's five steps are done. Step 4 (judged findings saved as node violations) is not done and should be its own card. **Commit 0ce320769** - Pushed to origin `every-view-reads-the-knowledge-graph`. - The ancestry check passed: the dev lane's previous commit 2d8baac58 is an ancestor of HEAD. - The dev lane is repinned. `~/.cdd/dev/runtim …

**Graph:** 51 nodes touched, 22 added, 0 torn out later, violations net +6 (describe-is-plain-english +3, check-use-the-graph-cannot-see +2, one-way-deps +2, put-logic-on-the-owning-resource +1, depend-toward-stability -1)
- reworked 7 nodes in commits with no card id
- reworked 2 nodes by card 1b6bf73a77e7:  | commit: Merge origin/main into every-view-reads-the-knowledge-graph (card 1b6bf73a77e7, Bolt)
- reworked 1 nodes by card f2d570bfcb78: Clean Engineering code: node edits in Python and TypeScript | commit: A class renamed, described anew or given a member is written into its Python and TypeScript code by rendering its declar
- reworked 1 nodes by card cd4b097f280b: Draw the story map's renames and removals through DrawnAgain, deleting DrawnBoard and DrawnTakenOut | commit: A story map's renames and removals are drawn through DrawnAgain: a removal on the map's drawing goes through PersistentN

## Card efe516485ccf: Medium, follow-up of #180 (Bolt): put-off checks (ChangedArtifact._read_as_edited → GraphReads.refreshed) hold the graph …
Signals: 2 robot runs

**Text:** Medium, follow-up of #180 (Bolt): put-off checks (ChangedArtifact._read_as_edited → GraphReads.refreshed) hold the graph's reads through a whole worker graph build for each edited code file, so graph.refresh with rules and loads that must wait sit behind them for minutes (a ux.json refresh waited over 10 minutes at 00:35Z). Design what refreshed promises (today no other load or refresh comes between a check's refresh and writing what it read) so a check does not hold the reads through its build; spec and heavy spec. Also Bolt's finding: OpenedStoryMap.shown calls current_of without the tool's call, so a story map tool's first load after a restart reads in the server's process, not a worker; that part is Stories model code, coordinate with Quill.
**Steps:**
- [done] Design: a check's refresh lets go of the reads while its worker builds; one build has the worker at a time; changes made meanwhile read again after
- [done] Spec (graph_build_spec, thread_waits_spec) and heavy spec (graph_refresh_beside_check_heavy_spec)
- [done] Fix (aac8cbb75); OpenedStoryMap.shown passing the call goes to Quill through the lead
- [done] Unit specs, commit, lead ships
- [pending] From Dash (card ae8177b9ed81, 20647deff): ticket.root_files and session.file with folds or rules wait on the graph's reads lock during the first read with no news; only SessionGraph._waited_for_warming reports progress.  …
- [pending] From Quill (card 49f94b25d9f3 d): a graph.batch step edit was refused at its last edit (position 97) because the graph held no node of that scenario read from that file at that moment, and the same call alone succeeded r …
**Run** robot the 2026-12-11T00:07 3596 s working, stopped: done, tool errors 3, commits 11, compactions 2
  - error: Exit code 1 {'last': 80} 61 rename pps-in-chat-bar/open-failure-from-its-icon/open-the-failure-s-message-from-its-icon/step-2 | {'name': 'the Person opens the ++failure list++ from its ++failure ico
  - report: I finished all four cards and an extra fix the lead offered. Each change is committed and pushed, and the server picks it up at the lead's next `cdd.restart`. **728debd590c3 (commit 91accce24): graph.synch no longer stops at the IndexError.** - **Cause:** replaying change 105 into markdown asked for a step past the steps the scenario's lines hold, so the replay raised, and every format after markdown (Python among them) never got its turn. - **Fix:** markdown now refuses that edit by name. A rep …
**Run** lead lead 2026-12-11T00:25 195 s working, stopped: done, tool errors 0, commits 1, compactions 0
**Run** robot the 2026-12-11T00:34 1707 s working, stopped: done, tool errors 2, commits 4, compactions 1
  - error: Exit code 1 harness/graph/graph_reads.py:193:9: local variable 'graph' is assigned to but never used
  - report: The synch re-entry fix for beee8389496c is pushed in **49daee00b** and ready to ship with cdd.restart. Two other cards are done (efe516485ccf and ed516792316e). The rest of beee8389496c is still open (the slow worker build after a moved story, below), and f2883036dc62 is not started. ``` Card: [beee8389496c] (partly done), [ed516792316e] (done), [efe516485ccf] (done) Robot: Bolt Commits: aac8cbb75 (efe516485ccf), 82dbd1fa0 (ed516792316e, "Fixes #181"), 49daee00b (beee8389496c, synch part) Files: …
**Run** lead lead 2026-12-11T00:54 27 s working, stopped: done, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T00:57 31 s working, stopped: turn_ended, tool errors 0, commits 0, compactions 0
**Run** lead lead 2026-12-11T00:58 94 s working, stopped: done, tool errors 0, commits 0, compactions 0

**Graph:** 100 nodes touched, 84 added, 0 torn out later, violations net +7 (observable-behavior +3, limit-comments +2, every-class-carries-ddd-stereotype +1, limit-operation-parameters +1)
- reworked 9 nodes by card 6f44516a7acf:  | commit: A node's place reads only its own practice's explorer tree, and a build carried out apart places no tree still to place
- reworked 6 nodes by card 2f5349326f11: Make every graph, node, pattern and overlay tool blazing fast, by a measured plan carried out end to end | commit: The CDD architecture overlay keeps each file's parsed facts by path, modification time and size, so a refresh parses onl
- reworked 4 nodes by card b1069f11a6e8: High, from Scribe (chat 95015c6b): validate.validate builds the whole graph in the server's own process, holding the interpreter, so every other tool waits (gra … | commit: The files other calls changed while a refresh's worker built are read again in a refresh of their own after it, never on
- reworked 4 nodes by card 2fc3793687e8: Medium, from Scribe (chat 95015c6b): two worker graph builds share or clean up one answers folder. graph.refresh of show_failure_icon_in_status_row_story.test.m … | commit: A graph names a refresh's answer in its next worker order only while the kept worker still holds it (HeldAnswer.worker_g
