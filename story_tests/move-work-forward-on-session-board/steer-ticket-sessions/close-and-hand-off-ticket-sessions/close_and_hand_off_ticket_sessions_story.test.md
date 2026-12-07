---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Close And Hand Off Ticket Sessions <!-- id:ep-27v6aa -->

### Domain terms

- ++ticket chat++ — the Claude Code chat a ticket's session ran in.

## Story: Close Active Session <!-- id:st-c4bybx -->

#### Scenario: Close the active session from its card <!-- id:sc-1c4et4 -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card), In progress in Discovery, with a chat connected <!-- id:st-onh0g4 -->
*When* the Person closes checkout-flow's session from its card <!-- id:st-6ujzr9 -->
*Then* the chat is sent /space:session:close-session <!-- id:st-paukbs -->
*And* checkout-flow stays In progress in Discovery <!-- id:st-eivk46 -->

#### Scenario: Complete the active ticket with its work committed <!-- id:sc-w68lyr -->

*Given* checkout-flow is open in its own worktree <!-- id:st-tztl14 -->
*When* the Person moves checkout-flow into Complete <!-- id:st-ws3v92 -->
*Then* a dialog headed Close session Checkout flow offers commit and push, none chosen <!-- id:st-0ymw09 -->
*When* the Person confirms <!-- id:st-knr08g -->
*Then* checkout-flow shows in Complete and is selected <!-- id:st-ul7i1g -->
*And* a toast says Checkout flow: committed, pushed · Session Checkout flow closed <!-- id:st-t5q9kn -->
*And* main is the active ticket <!-- id:st-n9jqb0 -->

#### Scenario: Complete a ticket that has no branch of its own <!-- id:sc-wqvnm8 -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-mb1n14 -->
*But* it has no branch of its own <!-- id:st-iu8p9k -->
*When* the Person moves checkout-flow into Complete and confirms <!-- id:st-lhmzb9 -->
*Then* checkout-flow shows in Complete <!-- id:st-oxapfv -->
*And* its folder is in .sessions/_complete/checkout-flow <!-- id:st-uxgjhn -->
*But* checkout-flow's work is not committed <!-- id:st-44a1u7 -->

#### Scenario: Commit the closed session's folder and return to main <!-- id:sc-2rte5b -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is open in its own worktree <!-- id:st-099rfo -->  
*When* the Person closes checkout-flow, committing and pushing <!-- id:st-9s2c0j -->  
*Then* nothing is left uncommitted <!-- id:st-18z2uk -->  
  *And* the checkout is back on main <!-- id:st-nke7t3 -->

#### Scenario: Close a session whose work is on main <!-- id:sc-720tj2 -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is the active ticket, its work on main <!-- id:st-7f1u5u -->  
*When* the Person closes checkout-flow <!-- id:st-ea8kcn -->  
*Then* the close dialog offers to commit and push main <!-- id:st-l1iwsf -->  
*When* the Person confirms <!-- id:st-gktmj8 -->  
*Then* main on origin holds the commit checkout-flow: leave session <!-- id:st-kljh3g -->  
  *And* the checkout is still on main <!-- id:st-lrfpmd -->  
  *And* checkout-flow shows in Complete <!-- id:st-5cnukf -->

#### Scenario: Write a handoff for the session being closed <!-- id:sc-iiv0gn -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is the active ticket, its story map held on violations <!-- id:st-y0qf5u -->  
*When* the Person closes checkout-flow with Create handoff chosen <!-- id:st-mlzck4 -->  
*Then* checkout-flow's folder in .sessions/_complete holds a handoff <!-- id:st-4pqj0q -->  
  *And* the handoff names stories-story-map as what comes next <!-- id:st-ujaq0c -->

#### Scenario: Return to main whatever is chosen <!-- id:sc-zq7p9r -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is open in its own worktree <!-- id:st-w3yytv -->  
*When* the Person closes checkout-flow with nothing chosen <!-- id:st-dg3rei -->  
*Then* the checkout is back on main <!-- id:st-vhtnyd -->  
  *And* main is the active ticket <!-- id:st-vyvg7u -->

#### Scenario: Close the session with its work committed <!-- id:sc-lxhhgn -->

*Given* checkout-flow is the active session, on its own branch <!-- id:st-by8d0e -->  
*When* the Person closes checkout-flow <!-- id:st-vtws0k -->  
*Then* a dialog headed Close session Checkout flow offers Create handoff, commit and push on checkout-flow, all chosen <!-- id:st-3vwngy -->  
*When* the Person confirms <!-- id:st-32g12k -->  
*Then* a toast says Checkout flow: handoff written, committed, pushed · Session Checkout flow closed <!-- id:st-wqq5el -->  
  *And* no session is active <!-- id:st-jukxs7 -->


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

## Story: Protect Work When Closing Session <!-- id:st-bo1g2k -->

#### Scenario: Offer to commit a branch open in its worktree <!-- id:sc-1ko6k7 -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is the active ticket, its branch open in its own worktree <!-- id:st-dkd88q -->  
*When* the Person closes checkout-flow <!-- id:st-91bwp6 -->  
*Then* the close dialog offers a handoff, and to commit and push checkout-flow <!-- id:st-tw29h7 -->

#### Scenario: Leave what the repository's own folder holds uncommitted out of the close <!-- id:sc-3bvxdw -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket is closed with its branch merged while the clone's own folder holds an edit nobody committed'.

> Evidence: exploratory-testing defect gizmo-17. space/kanban module-context: the repository's own folder stays on main, and a ticket's worktree's branch carries only the work.

*Given* checkout-flow is open in its own worktree, with work in it <!-- id:st-hzq0qs -->
*And* the repository's own folder holds an edit to README.md that nobody committed <!-- id:st-s1bu7v -->
*When* the Person closes checkout-flow, committing, pushing, merging, and deleting its branch and worktree <!-- id:st-wm1bbw -->
*Then* main on origin holds checkout-flow's work <!-- id:st-mbkzg2 -->
*But* main on origin does not hold the edit to README.md <!-- id:st-v1lm8x -->
*And* that edit is still uncommitted in the repository's own folder <!-- id:st-afjph5 -->

#### Scenario: Warn that deleting a worktree without a commit loses its work <!-- id:sc-42y85c -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket is closed with only its worktree deleted while that worktree holds work nobody committed'.

> Evidence: exploratory-testing question gizmo-12, answered 2026-11-23: a close does only what was picked, and warns that uncommitted work will be lost.

*Given* checkout-flow is open in its own worktree <!-- id:st-fkft36 -->
*And* that worktree holds a change to README.md and a new file notes.txt that nobody committed <!-- id:st-12cz31 -->
*When* the Person asks what closing checkout-flow can do <!-- id:st-0zciw2 -->
*Then* closing warns that deleting the worktree without a commit loses the work in README.md and notes.txt <!-- id:st-nn4umv -->
*When* the Person closes checkout-flow, deleting only its worktree <!-- id:st-ehxny7 -->
*Then* nothing is committed on the checkout-flow branch <!-- id:st-jvk5yg -->
*And* nothing of checkout-flow is pushed to origin <!-- id:st-lnh1qe -->
*And* the worktree folder is gone <!-- id:st-0gsw6e -->
*And* the close's answer names README.md and notes.txt as the work that went with it <!-- id:st-6hyoz5 -->

#### Scenario: Keep the ticket open when its branch does not merge into main <!-- id:sc-98i3hm -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket is closed with its branch merged into a main it conflicts with'.

> Evidence: exploratory-testing defect gizmo-14. `Ticket.close` promises its branch is merged before anything moves.

*Given* checkout-flow is open in its own worktree <!-- id:st-i4kify -->
*And* its branch and main on origin each changed the same line <!-- id:st-d6kxd4 -->
*When* the Person closes checkout-flow, committing, pushing, merging, and deleting its branch and worktree <!-- id:st-4e5501 -->
*Then* the board says checkout-flow does not merge into main <!-- id:st-o4xuil -->
*And* main has no merge half done <!-- id:st-o3oh5w -->
*And* checkout-flow still has its worktree <!-- id:st-84nvnp -->
*And* checkout-flow stays In progress in Discovery <!-- id:st-ifoysd -->

#### Scenario: Refuse to call a ticket closed while a program holds its worktree open <!-- id:sc-p9sjiy -->

> Test: heavy, Windows: space/repo/worktree_heavy_spec.py 'whose folder a running program holds open'.

> Evidence: exploratory-testing defect gizmo-15. `Worktrees.remove` promises `WorktreeNotRemovedError` for a folder still there.

*Given* checkout-flow is open in its own worktree <!-- id:st-ieqob9 -->
*And* a running program works in that worktree's folder <!-- id:st-lz0vwt -->
*When* the Person closes checkout-flow, committing, pushing, and deleting its worktree <!-- id:st-9a1xnf -->
*Then* the board says the worktree could not be removed, naming its folder <!-- id:st-h9rdx8 -->
*And* checkout-flow's work is committed on its branch on origin <!-- id:st-6ctv87 -->
*When* that program has ended and the Person activates checkout-flow <!-- id:st-evcagg -->
*Then* checkout-flow has its own worktree again <!-- id:st-uqkzwd -->

#### Scenario: Refuse to close main <!-- id:sc-1ojc0g -->

> Test: unit: space/session/session_spec.py 'that is main and is closed'.

> Evidence: exploratory-testing question gizmo-11, answered 2026-11-23: session.close on main is refused as ticket.close is.

*Given* main is the active session <!-- id:st-id8hg7 -->
*When* the Person closes main's session <!-- id:st-f9vnkq -->
*Then* the close is refused, saying main is the default session and stays open <!-- id:st-5ph8i0 -->
*And* main is still the active session <!-- id:st-geox46 -->

#### Scenario: Warn on the board before a close deletes work nobody committed <!-- id:sc-yiuxgn -->

*Given* checkout-flow is open in its own worktree, which holds a change to app/checkout/order.py and a new file notes.txt that nobody committed <!-- id:st-9rc2c7 -->
*When* the Person closes checkout-flow, choosing to delete its worktree <!-- id:st-1kfv29 -->
*Then* the close dialog warns that deleting the worktree without a commit loses the work in app/checkout/order.py and notes.txt <!-- id:st-a2frql -->
*When* the Person also chooses to commit checkout-flow <!-- id:st-5ps0d2 -->
*Then* the close dialog no longer warns of lost work <!-- id:st-o0l0cu -->

## Story: Delete Ticket Branch <!-- id:st-0g6a5e -->

#### Scenario: Delete the branch on closing without merging it <!-- id:sc-hwzo2z -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is open in its own worktree, with work in it <!-- id:st-wdnpua -->  
*When* the Person closes checkout-flow, committing, pushing, and deleting its branch <!-- id:st-ln5f6q -->  
*Then* the checkout-flow branch is gone, here and on origin <!-- id:st-989pni -->  
  *But* main on origin does not hold checkout-flow's work <!-- id:st-g73zik -->  
  *And* checkout-flow shows in Complete <!-- id:st-vhgdfr -->

#### Scenario: Delete the branch and the worktree that has it <!-- id:sc-db64el -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow is open in its own worktree <!-- id:st-gmk646 -->  
*When* the Person closes checkout-flow, deleting its branch <!-- id:st-2dxdyh -->  
*Then* the worktree folder is gone <!-- id:st-i04xrd -->  
  *And* the checkout-flow branch is gone <!-- id:st-ysfy3z -->  
  *And* checkout-flow shows in Complete <!-- id:st-6o8svd -->

#### Scenario: Delete a branch checked out nowhere <!-- id:sc-i32ftn -->

> From `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.shared.py`, generated 2026-11-16 from the story test's code.

*Given* checkout-flow has a branch <!-- id:st-m9x9ab -->  
  *But* that branch is not checked out <!-- id:st-bfrcvh -->  
*When* the Person asks what closing checkout-flow can do <!-- id:st-yox989 -->  
*Then* closing offers to delete checkout-flow's branch <!-- id:st-kfc596 -->  
  *But* closing offers no commit or push of main <!-- id:st-j4mgu5 -->  
*When* the Person closes checkout-flow, deleting its branch <!-- id:st-n3z7dq -->  
*Then* the checkout-flow branch is gone <!-- id:st-oy3yw5 -->  
  *And* checkout-flow shows in Complete <!-- id:st-76zsbe -->

## Story: Clear Done Worktrees <!-- id:st-ypgwqd -->

#### Scenario: Remove the worktrees whose work is on main and keep the rest <!-- id:sc-yghim0 -->

> Test: `space/repo/worktree_clearing_heavy_spec.py`.

*Given* the main clone has worktrees beside it for checkout-flow, merged into main; browse-pets, with 1 commit not on main; pet-visits, whose session is closed but whose branch has 1 commit not on main; and pet-photos, merged into main but holding a file nobody committed <!-- id:st-m6mjw5 -->  
*When* the Person clears the worktrees from a chat in the main clone <!-- id:st-9qxn0j -->  
*Then* checkout-flow's worktree folder is gone, said to be removed because its branch is merged into main <!-- id:st-1p4w01 -->  
  *But* the checkout-flow branch is still there <!-- id:st-yxh1sp -->  
  *And* browse-pets' worktree is kept, said to have 1 commit not on main <!-- id:st-11cr3s -->  
  *And* pet-visits' worktree is kept, said to have its session closed but 1 commit not on main <!-- id:st-6kn2bw -->  
  *And* pet-photos' worktree is kept, said to hold work not committed <!-- id:st-x64q9s -->  
  *And* the main clone is kept <!-- id:st-vtzvya -->

#### Scenario: Keep the worktree the call works in <!-- id:sc-cusmvc -->

> Test: `space/repo/worktree_clearing_heavy_spec.py`.

*Given* checkout-flow is merged into main and open in its own worktree <!-- id:st-zxh8s0 -->  
*When* the Person clears the worktrees from a chat in checkout-flow's worktree <!-- id:st-377vm4 -->  
*Then* checkout-flow's worktree is kept, said to be the worktree the call works in <!-- id:st-sby4ti -->

#### Scenario: Delete what removed worktrees left behind <!-- id:sc-49xeka -->

> Test: `space/repo/worktree_clearing_heavy_spec.py`.

*Given* git still keeps a record of a worktree whose folder was deleted by hand <!-- id:st-m584wi -->  
  *And* a folder beside the main clone, named as its worktrees are, is no longer a worktree and holds a read-only file <!-- id:st-otjw0f -->  
  *And* a repository of its own sits beside the main clone, named as its worktrees are <!-- id:st-a8yoj6 -->  
*When* the Person clears the worktrees <!-- id:st-9sufkt -->  
*Then* git's record of the deleted worktree is gone, said to be removed because its folder is gone <!-- id:st-d5wsed -->  
  *And* the leftover folder is gone, said to be no longer a worktree <!-- id:st-azmwfe -->  
  *But* the repository of its own is kept <!-- id:st-bl7exc -->

## Story: Write Ticket Handoff <!-- id:st-egqdrw -->

#### Scenario: Ask the chat to write a handoff <!-- id:sc-glb7kf -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) and a chat is connected <!-- id:st-plk1lj -->
*When* the Person asks for a handoff on checkout-flow <!-- id:st-8ch90p -->
*Then* the chat's prompt holds Write a handoff for ticket checkout-flow with /space-session-handoff-session. <!-- id:st-vg0za8 -->
*And* a toast says Queued for the prompt, for you to review <!-- id:st-q42f7j -->

#### Scenario: Hold the handoff until the chat's turn ends <!-- id:sc-k1yfzt -->

*Given* the connected chat is running a turn <!-- id:st-strco7 -->
*When* the Person asks for a handoff on checkout-flow <!-- id:st-jp0gga -->
*Then* a toast says the fill goes in when this turn ends <!-- id:st-lgpngt -->
*And* the prompt receives the text once the turn has ended <!-- id:st-nh0hjp -->

#### Scenario: Keep Handoff off with no chat <!-- id:sc-nd6j8p -->

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-bm8q5i -->
*But* no chat is connected <!-- id:st-xno34s -->
*When* the session board draws checkout-flow's card <!-- id:st-i21iik -->
*Then* Handoff is off <!-- id:st-2es89o -->
*And* the header says No chat connected: load the cdd-board mod in a chat to send commands <!-- id:st-spvfwv -->

## Story: Display Latest Handoff <!-- id:st-oxjw2f -->

#### Scenario: Show the latest handoff <!-- id:sc-13a42i -->

*Given* checkout-flow's [session](../../../../space/kanban/.context/kanban-model.md#session) folder holds handoff-20261101T120000.md and an earlier handoff <!-- id:st-ihld7k -->
*When* the Person selects checkout-flow <!-- id:st-hr8ajd -->
*Then* the details read Latest handoff: .sessions/checkout-flow/handoff-20261101T120000.md <!-- id:st-bxeet9 -->
*When* the Person opens the handoff <!-- id:st-8loq4d -->
*Then* the Files app opens on the handoff, its text # Handoff <!-- id:st-3teuss -->

#### Scenario: Say a ticket has no handoff <!-- id:sc-za88vx -->

*Given* billing-report's [session](../../../../space/kanban/.context/kanban-model.md#session) folder holds no handoff <!-- id:st-o1jx1a -->
*When* the Person selects billing-report <!-- id:st-7vs1ax -->
*Then* the details say No handoff yet <!-- id:st-ucz924 -->
