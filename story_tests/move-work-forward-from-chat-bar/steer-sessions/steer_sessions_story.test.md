---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Steer Sessions <!-- id:ep-6l46bc -->

### Domain terms

- ++handoff++ — a note in the session folder saying what was done and what to do next.

## Story: Display Latest Session Handoff <!-- id:st-zwt4jb -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md` | Requested 2026-11-06: the chat bar shows the active session's latest handoff, as the CDD Kanban does |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Opening a session shows its latest handoff in the chat panel <!-- id:sc-18i3gz -->

*Given* checkout-flow's session folder holds handoffs from 5 and 6 November <!-- id:st-rknmzy -->  
*When* the Person opens the checkout-flow session <!-- id:st-kb5q0n -->  
*Then* the chat panel shows the 6 November handoff's next step and open violations <!-- id:st-ezqf32 -->  
  *And* it offers Open handoff <!-- id:st-luftn5 -->

#### Scenario: A session with no handoff shows none <!-- id:sc-6cv67e -->

*Given* billing-report's session folder holds no handoff <!-- id:st-1vxjjr -->  
*When* the Person opens the billing-report session <!-- id:st-3go0qi -->  
*Then* the chat panel shows no handoff card <!-- id:st-lrm8u6 -->

## Story: Close Active Session <!-- id:st-c4bybx -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/chat-ui-defects/chat-ui-defects.md` | Observed 2026-11-07: closing a session on main should commit and push main, as switching a branch does, and not try to delete a worktree; the close and switch dialogs need a Create handoff checkbox, on by default; their checkboxes could not be clicked |
| `harness/chat-ui/pane/test/move-work-forward-from-chat-bar/steer-sessions/close-active-session/close_active_session_story.test.ts` (removed in 8c56ab052) | the stubbed story test these scenarios were written for; no test plays them now |

#### Scenario: Close the session with its work committed <!-- id:sc-lxhhgn -->

*Given* checkout-flow is the active session, on its own branch <!-- id:st-by8d0e -->  
*When* the Person closes checkout-flow <!-- id:st-vtws0k -->  
*Then* a dialog headed Close session Checkout flow offers Create handoff, commit and push on checkout-flow, all chosen <!-- id:st-3vwngy -->  
*When* the Person confirms <!-- id:st-32g12k -->  
*Then* a toast says Checkout flow: handoff written, committed, pushed · Session Checkout flow closed <!-- id:st-wqq5el -->  
  *And* no session is active <!-- id:st-jukxs7 -->

#### Scenario: Close a session whose work is on main <!-- id:sc-ip3mi9 -->

*Given* checkout-flow is the active session, its work on main <!-- id:st-iw2fwf -->  
*When* the Person closes checkout-flow and confirms <!-- id:st-xepzyq -->  
*Then* the dialog offered to commit and push main <!-- id:st-1v2po5 -->  
  *And* ticket.close was asked to commit and push, and to merge nothing <!-- id:st-5r9ko3 -->

#### Scenario: Choose what closing does <!-- id:sc-ria6q0 -->

*Given* the close dialog for checkout-flow, on its own branch, is open <!-- id:st-xjxr4s -->  
*When* the Person unchooses Create handoff and push, and confirms <!-- id:st-hi7ojp -->  
*Then* the dialog showed only commit chosen, and ticket.close was asked only to commit <!-- id:st-a9w3bs -->

#### Scenario: Warn in the chat bar before a close deletes work nobody committed <!-- id:sc-zy9rfv -->

*Given* the chat works in checkout-flow's own worktree, which holds a change to app/order.py and a new file notes.txt that nobody committed <!-- id:st-xiy7yb -->
*When* the Person closes the session from the chat bar, choosing to delete its worktree <!-- id:st-ksj7zf -->
*Then* the close dialog shows the warning that deleting the worktree without a commit loses the work, and lists app/order.py and notes.txt <!-- id:st-tbxw5j -->
*When* the Person also chooses to commit <!-- id:st-x9dpcy -->
*Then* the warning is gone <!-- id:st-gzek94 -->
*When* the Person closes the session with only the worktree deleted <!-- id:st-23v7m7 -->
*Then* a toast names app/order.py and notes.txt as the uncommitted work lost <!-- id:st-q7z5i9 -->

## Story: Open Session <!-- id:st-oc0fxw -->

#### Scenario: Choose what switching does <!-- id:sc-cvo39a -->

*Given* the activation dialog for payment-retry is open, leaving checkout-flow <!-- id:st-rwn6d5 -->  
*When* the Person chooses merge, unchooses the worktree, and confirms <!-- id:st-rord7r -->  
*Then* the dialog first offered Create handoff, commit and push chosen, merge not, and a branch and worktree chosen <!-- id:st-sbvlfo -->  
  *And* each press changed its own choice <!-- id:st-f5hbow -->  
  *And* ticket.activate was asked for those choices <!-- id:st-iepraf -->

## Story: Close Active Session (round 2) <!-- id:st-tt93y6 -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/chat-ui-defects/e2e/e2e-report.md` §6 B3, B4 | the close dialog said "branch none yet" for a branch open in its worktree; closing left the session folder's move uncommitted and the closed branch checked out |

#### Scenario: Commit the closed session's folder and return to main <!-- id:sc-bqxapw -->

*Given* checkout-flow is the active ticket, on its own branch, with its session folder tracked <!-- id:st-mk4hoq -->  
*When* the Person closes checkout-flow, committing and pushing <!-- id:st-49h8sk -->  
*Then* nothing is left uncommitted <!-- id:st-yker7z -->  
  *And* the checkout is back on main <!-- id:st-0gz5wq -->

#### Scenario: Offer to commit a branch open in its worktree <!-- id:sc-ikirgd -->

*Given* checkout-flow is the active ticket, its branch open in its own worktree <!-- id:st-l84a9t -->  
*When* the Person closes checkout-flow <!-- id:st-7o2tmi -->  
*Then* the close dialog offers a handoff, and to commit and push checkout-flow <!-- id:st-wlk90f -->

## Story: Show Backlog Items In Session List <!-- id:st-e6mc5a -->

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-11-25 | "Add a section to the session choices for backlog items ... A parent and child can be opened to reveal the child items" |
| The person, 2026-11-26 | on the build: "is there a possibility to use scrolling when list is too long?", then "kill the extra nested child functionality, too cluttered" |
| `harness/chat-ui/pane/hooks/chat-bar/session-dialogs-view.tsx` `SessionListView` | observed 2026-11-25: the session list holds main, the open tickets, and the field that names a new session with its folder button |
| `space/kanban/backlog_item.py` `BacklogItem.children`, `Backlog.items` | a parent keeps its children in its folder; the Backlog lists its items in the order the board keeps |

### Domain terms

- ++[backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card)++ — an idea in the Backlog, not yet started; a parent keeps its child items with it.

#### Scenario: Show the Backlog closed when the session list opens <!-- id:sc-miaij9 -->

The person, 2026-11-25, on the first build: "it needs to be collapsed on open, it's a collapsed section that opens beside the current list, because it's spilling off the max chat height".

*Given* the [Backlog](../../../space/kanban/.context/kanban-model.md#backlog--column) holds the [backlog items](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Payment retry and Checkout flow <!-- id:st-bhbww0 -->
*When* the Person opens the session list in the main chat <!-- id:st-lzi03q -->
*Then* under the field that names a new session, a closed Backlog row says it holds 2 items <!-- id:st-dhkrlv -->
  *And* no Backlog item is shown <!-- id:st-04amwf -->

#### Scenario: Open the Backlog beside the session list <!-- id:sc-1m72xq -->

*Given* the session list shows the Backlog closed, holding Payment retry and Checkout flow, in that order <!-- id:st-msfgw8 -->
  *And* Checkout flow keeps the child items Address form and Card form <!-- id:st-63jz55 -->
*When* the Person opens the Backlog <!-- id:st-kbs3qd -->
*Then* a BACKLOG box opens beside the session list, listing Payment retry, then Checkout flow <!-- id:st-a5e1f1 -->
  *And* the session list stays as it was, its rows no taller <!-- id:st-rj14bd -->
  *And* Address form and Card form are not shown, and nothing beside Checkout flow opens them <!-- id:st-5mczi2 -->

#### Scenario: Close the Backlog again each time the session list opens <!-- id:sc-0tql6x -->

*Given* the Person opened the Backlog beside the session list <!-- id:st-na1lt6 -->
*When* the Person closes the session list and opens it again <!-- id:st-d25pe7 -->
*Then* the Backlog is closed <!-- id:st-hlzc64 -->

#### Scenario: Page through a Backlog taller than the chat <!-- id:sc-sgk7tv -->

*Given* the [Backlog](../../../space/kanban/.context/kanban-model.md#backlog--column) holds 12 items <!-- id:st-g6j13v -->
  *But* the chat bar has room for 7 rows of items above its line <!-- id:st-j6qfgn -->
*When* the Person opens the Backlog <!-- id:st-8twpa5 -->
*Then* the BACKLOG box shows the first 7 items, and its heading says 1–7 of 12 <!-- id:st-f0mu4y -->
*When* the Person pages down <!-- id:st-m3w531 -->
*Then* the BACKLOG box shows items 6 to 12, and its heading says 6–12 of 12 <!-- id:st-7svn5h -->
*When* the Person pages up <!-- id:st-v2he0l -->
*Then* the BACKLOG box shows the first 7 items again <!-- id:st-zspbxu -->

#### Scenario: Cut a long title short <!-- id:sc-jv3uen -->

*Given* the [Backlog](../../../space/kanban/.context/kanban-model.md#backlog--column) holds the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Chat bar shows the robots queue as clearly as a drawn card view <!-- id:st-2fuh3p -->
*When* the Person opens the Backlog <!-- id:st-6zh0mp -->
*Then* the BACKLOG box shows it as Chat bar shows the robots queu…, so the box stays inside the chat <!-- id:st-zyyjt4 -->

#### Scenario: Show no Backlog section while the Backlog is empty <!-- id:sc-4fgxjy -->

*Given* the [Backlog](../../../space/kanban/.context/kanban-model.md#backlog--column) holds no [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) <!-- id:st-pukp0p -->
*When* the Person opens the session list in the main chat <!-- id:st-vlhdje -->
*Then* the list shows main, the open tickets and the new session's field, and no Backlog row <!-- id:st-oen6c2 -->

#### Scenario: Offer no Backlog in a ticket's own chat <!-- id:sc-du1uui -->

*Given* the chat works in checkout-flow's own worktree <!-- id:st-1uwv22 -->
  *And* the [Backlog](../../../space/kanban/.context/kanban-model.md#backlog--column) holds Payment retry <!-- id:st-warr9b -->
*When* the Person looks for the session list <!-- id:st-xpyic7 -->
*Then* the chat bar offers no session list, so no Backlog item can be started from a ticket's chat <!-- id:st-q5wob5 -->

## Story: Start Backlog Item From Session List <!-- id:st-wtgm7j -->

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-11-25 | "If a backlog ticket is started, that is identical to moving a ticket out of the backlog ... the parent or the child can be started"; 2026-11-26: a child item is no longer listed, so it starts with its parent or from the board |
| `space/kanban/app/src/kanban/ticket/root-choice-client.ts` `start` | the board's way out of the Backlog: `backlog-item.start` on the folder chosen, then activation: `ticket.activate`, and a chat started in the ticket's worktree |
| `space/kanban/backlog_item.py` `BacklogItem.start` | a parent's children start with it as story tickets that are its children; an item kept with a ticket's work brings that ticket back |
| `harness/chat-ui/pane/hooks/chat-bar/session-client.ts` `createSession`, `activateTicket` | the session list's new session opens on the folder chosen beside its name, and opens as a ticket picked from the list does |

#### Scenario: Start a Backlog item as the board moves it out of the Backlog <!-- id:sc-6l5s2q -->

*Given* the session list shows the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Payment retry <!-- id:st-0rql12 -->
  *But* no folder is chosen beside the new session's name <!-- id:st-z27srz -->
*When* the Person starts Payment retry <!-- id:st-m8yllb -->
*Then* Payment retry is started on the whole repository, as backlog-item.start answers, and its ticket payment-retry is in Discovery <!-- id:st-6gq9qn -->
  *And* payment-retry opens in its own worktree, with its chat started there, as Open Session does <!-- id:st-qtjt6j -->
  *And* the session list is closed, and Payment retry is no longer in the Backlog <!-- id:st-3zf7is -->

#### Scenario: Start a Backlog item on the folder chosen beside the new session's name <!-- id:sc-1tht2w -->

*Given* the session list shows Payment retry <!-- id:st-nxd535 -->
  *And* the folder app/payments is chosen beside the new session's name <!-- id:st-mpqjil -->
*When* the Person starts Payment retry <!-- id:st-7izo65 -->
*Then* payment-retry's session works on app/payments <!-- id:st-qx6am9 -->
  *And* no folder is chosen beside the new session's name any more <!-- id:st-opjxwp -->

#### Scenario: Start a parent with its child items <!-- id:sc-b8k30t -->

*Given* the session list shows Checkout flow, which keeps the child items Address form and Card form <!-- id:st-d7wbo7 -->
*When* the Person starts Checkout flow <!-- id:st-f39jt3 -->
*Then* the ticket checkout-flow is in Discovery, with the child tickets address-form and card-form <!-- id:st-65abgw -->
  *And* checkout-flow opens in its own worktree <!-- id:st-ub5bug -->

#### Scenario: Show why a Backlog item did not start <!-- id:sc-ih6jua -->

*Given* the session list shows Payment retry <!-- id:st-rgouu9 -->
  *But* Payment retry was deleted from the Backlog on the board after the list was read <!-- id:st-4rj3jk -->
*When* the Person starts Payment retry <!-- id:st-nthjd9 -->
*Then* the failure line says Payment retry did not start, with backlog-item.start's reason <!-- id:st-exmfqa -->
  *And* no ticket is opened, and the Backlog no longer holds Payment retry <!-- id:st-jfqypg -->

#### Scenario: Keep a started item's ticket when it does not open <!-- id:sc-zq9h1r -->

*Given* the session list shows Payment retry <!-- id:st-ujzg0t -->
  *But* ticket.activate refuses to open payment-retry <!-- id:st-uh7riv -->
*When* the Person starts Payment retry <!-- id:st-o9s4u3 -->
*Then* the ticket payment-retry stays in Discovery, started <!-- id:st-i3xyk2 -->
  *And* the failure line says payment-retry did not open, with ticket.activate's reason <!-- id:st-n8oq8k -->

## Story: Debug A Failure From Chat Bar <!-- id:st-6a11df -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-client.ts` `runDebug`, `shared/debug-command.ts` `debugCommandOf` | observed in the code, 2026-11-23 |
| `harness/chat-ui/pane/hooks/error-display/failure-client.ts` `fixFailure`, `sentToChat` | observed in the code, 2026-11-23: a slash command runs with `$.command.run`, which the host allows, where `$.prompt.submit` refused it (reported 2026-11-16) |
| `harness/chat-ui/pane/hooks/error-display/failure.test.tsx` | the plugin tests that play Fix on the prompt queue's failure |
| `space/session/debug_spec.py` | the debug session's own spec: what the command writes and asks |

#### Scenario: Put the debug command in the prompt box <!-- id:sc-40os3f -->

*Given* checkout-flow is the active session <!-- id:st-jur1fo -->
*When* the Person asks to debug from the chat bar <!-- id:st-b85icj -->
*Then* the prompt box holds /space-session-debug-session session=.sessions/checkout-flow/session.json after what it held <!-- id:st-wt11j6 -->
  *And* nothing is sent until the Person sends it <!-- id:st-0u3orr -->

#### Scenario: Send a failure to the debug command to fix it <!-- id:sc-dd4009 -->

*Given* the failure line shows "The board did not load: connection closed" with Fix <!-- id:st-efzpsw -->
*When* the Person asks to fix the failure <!-- id:st-uhuvsc -->
*Then* the chat runs /space-session-debug-session choice=fix with the failure and its context as details <!-- id:st-2ww7o1 -->
  *And* the failure line no longer shows it <!-- id:st-qoj9go -->

#### Scenario: Show the fix on its way so it is sent once <!-- id:sc-w85qf9 -->

*Given* the failure line shows "The board did not load: connection closed" with Fix <!-- id:st-fwq24f -->
*When* the Person asks to fix the failure <!-- id:st-428j6d -->
*Then* until the command is in the chat the failure line shows Sending the fix to Claude in place of Fix <!-- id:st-8k0rht -->

#### Scenario: Say when the fix did not reach the chat <!-- id:sc-6rx51f -->

*Given* the failure line shows "The board did not load: connection closed" with Fix <!-- id:st-0a5i8l -->
  *But* the chat refuses the debug command <!-- id:st-vrn9h4 -->
*When* the Person asks to fix the failure <!-- id:st-8yiy5n -->
*Then* the failure line says "The fix did not reach the chat" with the chat's reason <!-- id:st-x2qf37 -->

#### Scenario: Log the defect with a suggested fix and its status <!-- id:sc-z2m66d -->

Requested 2026-11-24, the person: "suggested fix and status include - do on release-1-1-2 branch statsus == raised, resolved, ore to come later".

*Given* the failure line shows "The queue did not change: no connected MCP tool prompt-queue.flush" with Fix <!-- id:st-rp027k -->
*When* the Person asks to fix the failure <!-- id:st-ph6m7l -->
*Then* the debug report and the defect's issue hold a suggested fix and the status raised <!-- id:st-wo9tq8 -->

#### Scenario: Fix the defect on another branch <!-- id:sc-x8b48e -->

*Given* the defect's issue is raised <!-- id:st-b4heyo -->
  *And* the chat release-1-1-2 works the branch release-1-2-fixes <!-- id:st-s5t6eu -->
*When* the Person chooses to fix it on release-1-2-fixes <!-- id:st-ep86y3 -->
*Then* the fix is on release-1-1-2's prompt queue, with the report, the issue and the suggested fix <!-- id:st-x0f9lx -->
  *And* the issue says the fix is queued on release-1-2-fixes, its status still raised <!-- id:st-cl6fae -->

#### Scenario: Resolve the defect once its fix is served <!-- id:sc-gn5p60 -->

*Given* the defect's fix is pushed and served on its lane <!-- id:st-5phzz6 -->
*Then* the debug report and the issue say the status resolved <!-- id:st-jde7dk -->
  *And* the issue is closed <!-- id:st-26iauw -->

#### Scenario: Leave the defect to come later <!-- id:sc-usk7wn -->

*Given* the defect's issue is raised <!-- id:st-2ar7ph -->
*When* the Person chooses to fix it later <!-- id:st-gqoat1 -->
*Then* the debug report and the issue say the status to come later <!-- id:st-vv3dfu -->
  *And* the issue stays open <!-- id:st-hwfdy5 -->

## Story: Push Work From Chat Bar <!-- id:st-m1j73g -->

#### Scenario: Push a ticket's worktree part way through merging main <!-- id:sc-hrpjfq -->

*Given* the ticket checkout-flow's branch is checked out in a worktree of its own <!-- id:st-zcrllm -->
*And* a merge of main into that branch stopped on a conflict in `a.py`, which the Person has since resolved <!-- id:st-ay7ism -->
*When* the Person pushes the session's work <!-- id:st-5fuh65 -->
*Then* the commit on checkout-flow's branch concludes the merge, with main as its second parent <!-- id:st-a83kfi -->
*And* the branch is pushed with the merge in it <!-- id:st-ig1lhi -->
