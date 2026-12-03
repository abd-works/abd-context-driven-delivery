---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Activate And Move Ticket Sessions <!-- id:ep-o29pa4 -->

### Domain terms

- ++ticket chat++ — the Claude Code chat a ticket's session ran in.

## Story: Activate Ticket <!-- id:st-utf848 -->

#### Scenario: Open a ticket in its own worktree <!-- id:sc-rmt3ug -->

*Given* the git [repository](../../../../space/kanban/.context/kanban-model.md#repo) has no branch billing-report <!-- id:st-j3bkuj -->
*When* the Person activates billing-report <!-- id:st-qxn8up -->
*Then* billing-report has its own worktree, on the branch billing-report <!-- id:st-g3o9un -->
*And* the repository's own folder stays on main <!-- id:st-8csrnn -->
*And* main is still the session of the chat that activated it <!-- id:st-ciq8rx -->

#### Scenario: Save the session folders on main before opening <!-- id:sc-40ba3u -->

*Given* billing-report's session folder is not yet committed <!-- id:st-h3adid -->
*When* the Person activates billing-report <!-- id:st-kiy3yw -->
*Then* main on origin holds billing-report's session folder <!-- id:st-uy63p3 -->

#### Scenario: Open a ticket again in the worktree it has <!-- id:sc-imwlug -->

*Given* billing-report is open in its own worktree <!-- id:st-p1t90j -->
*When* the Person activates billing-report again <!-- id:st-vwrsmu -->
*Then* billing-report keeps that worktree <!-- id:st-ye2upb -->

#### Scenario: Open a ticket again after its worktree folder was deleted <!-- id:sc-4xy6m4 -->

> Test: heavy: space/repo/worktree_heavy_spec.py 'whose folder was deleted outside CDD'; unit: space/repo/worktree_spec.py.

> Evidence: exploratory-testing defect gizmo-01. space/kanban module-context: a ticket's own worktree is the only way it opens.

*Given* billing-report is open in its own worktree <!-- id:st-qlzj4o -->
*But* that worktree's folder is no longer on disk <!-- id:st-fej088 -->
*When* the Person activates billing-report <!-- id:st-ewgn0v -->
*Then* billing-report has its own worktree again, on the branch billing-report <!-- id:st-sc17mo -->

#### Scenario: Reopen a closed ticket by activating it <!-- id:sc-9e9k9x -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a closed ticket is activated'.

> Evidence: exploratory-testing question gizmo-02, answered 2026-11-23: activating a closed ticket reopens it, as moving it back out of Complete does.

*Given* the closed [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report is in Complete, its worktree deleted and its branch kept <!-- id:st-qe8nbu -->
*When* the Person activates billing-report <!-- id:st-fe03a9 -->
*Then* billing-report has its own worktree again, on the branch billing-report <!-- id:st-wivgmg -->
*And* its folder is back in .sessions/billing-report <!-- id:st-t60qyr -->
*And* billing-report is back on the stage it was closed from <!-- id:st-55kvtg -->
*And* a chat in its worktree works on billing-report's session <!-- id:st-btku4x -->

#### Scenario: Give tickets whose names start alike their own worktrees <!-- id:sc-r25xdo -->

> Test: heavy: space/repo/worktree_heavy_spec.py 'with another branch whose name starts with the same 24 characters open in its worktree'; unit: space/repo/worktree_spec.py.

> Evidence: exploratory-testing defect gizmo-03. A worktree folder is named for the branch's first 24 characters (`Worktrees.sibling_folder`).

*Given* customer-order-history-export-monthly is open in its own worktree <!-- id:st-oouz49 -->
*When* the Person activates customer-order-history-export-weekly <!-- id:st-hifug6 -->
*Then* customer-order-history-export-weekly has a worktree of its own, in another folder <!-- id:st-9d2n75 -->

#### Scenario: Answer every chat that activates a ticket at the same moment <!-- id:sc-s1hsbn -->

> Test: heavy: space/repo/worktree_heavy_spec.py 'that two callers open for one branch at the same moment'.

> Evidence: exploratory-testing defect gizmo-08, for chats on one cdd server.

*Given* billing-report has no worktree yet <!-- id:st-cb18i9 -->
*When* three chats activate billing-report at the same moment <!-- id:st-rfswgk -->
*Then* each is answered billing-report, in the one worktree <!-- id:st-7afznn -->

## Story: Find Ticket Branch And Worktree <!-- id:st-8je3gv -->

#### Scenario: Find a branch and worktree made outside CDD <!-- id:sc-5yy9bw -->

*Given* checkout-flow's work is on claude/checkout-flow-cef4bc, open in its own worktree <!-- id:st-82lga3 -->
*But* checkout-flow's session records no branch or worktree <!-- id:st-vhr7iv -->
*When* the Person activates checkout-flow <!-- id:st-stiis9 -->
*Then* checkout-flow opens in that worktree, creating nothing <!-- id:st-sp2xmr -->
*And* checkout-flow's session records claude/checkout-flow-cef4bc and its worktree <!-- id:st-uajedu -->

#### Scenario: Correct a branch the session records wrongly <!-- id:sc-lr96yt -->

*Given* checkout-flow's work is on claude/checkout-flow-cef4bc, open in its own worktree <!-- id:st-9nf8il -->
*But* checkout-flow's session records a branch the repository no longer has <!-- id:st-vj2d6u -->
*When* the Person activates checkout-flow <!-- id:st-bddh15 -->
*Then* checkout-flow's session records claude/checkout-flow-cef4bc and its worktree <!-- id:st-outns3 -->

#### Scenario: Say which branches could be the session's rather than guess <!-- id:sc-pyt56s -->

*Given* the repository has the branches claude/checkout-flow-cef4bc and claude/checkout-flow-9a1b2c <!-- id:st-99n9dr -->
*When* the Person activates checkout-flow <!-- id:st-s55yx7 -->
*Then* the Person is told both branches could be checkout-flow's <!-- id:st-cs8gft -->
*And* checkout-flow's session records no branch <!-- id:st-i7r9ds -->

#### Scenario: Leave a branch named as another ticket to that ticket <!-- id:sc-agxpfs -->

*Given* checkout-flow-retry is a ticket whose work is on the branch checkout-flow-retry <!-- id:st-e7c8yp -->
*When* the Person activates checkout-flow <!-- id:st-8m6xgu -->
*Then* checkout-flow's session records its own branch checkout-flow <!-- id:st-cg7btu -->

#### Scenario: Refuse to open a ticket onto a folder that is not its checkout <!-- id:sc-i2raij -->

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a ticket is activated while a folder left on no branch is where its worktree goes'.

> Evidence: exploratory-testing defect gizmo-07.

*Given* billing-report's worktree folder is still there, left on no branch <!-- id:st-o0l2dg -->
*And* the git [repository](../../../../space/kanban/.context/kanban-model.md#repo) no longer has the branch billing-report <!-- id:st-738zu8 -->
*When* the Person activates billing-report <!-- id:st-6op513 -->
*Then* the board says billing-report cannot open in a worktree, naming that folder <!-- id:st-78aitd -->
*And* the folder's files are as they were <!-- id:st-nzxejk -->

## Story: Switch Session <!-- id:st-vpdxzc -->

#### Scenario: Work on the ticket from a chat in its worktree <!-- id:sc-cx7a61 -->

*Given* billing-report is open in its own worktree <!-- id:st-m75ky1 -->
*When* a chat in that worktree asks which session it works on <!-- id:st-fz3v0r -->
*Then* the answer is billing-report <!-- id:st-6d7ioi -->

#### Scenario: Start the ticket's new chat on the ticket's session <!-- id:sc-kt7w4f -->

*Given* billing-report is open in its own worktree and no chat works on it <!-- id:st-5nzv1i -->
*When* the main chat starts a new chat for billing-report in that worktree <!-- id:st-tvdp2p -->
*Then* the new chat's first step is to switch to the session billing-report <!-- id:st-di5hz6 -->
*And* its chat bar shows billing-report, not main <!-- id:st-t8kmkz -->

#### Scenario: Switching a chat in a ticket's worktree always opens that ticket's session <!-- id:sc-95cq0h -->

*Given* billing-report is open in its own worktree <!-- id:st-7g9f65 -->
*When* a chat in that worktree switches session, naming no session, main, or another ticket <!-- id:st-2m2tm9 -->
*Then* the session it opens is billing-report <!-- id:st-thnato -->
*And* when it named another session, it is told that its worktree belongs to billing-report <!-- id:st-a8ro9u -->

#### Scenario: Refuse to switch a chat to a session nobody has <!-- id:sc-c3ztl5 -->

> Test: unit: space/session/current_session_spec.py 'that a chat switches to a name no session has'.

> Evidence: exploratory-testing question gizmo-10, answered 2026-11-23: a switch to an unknown name is refused unless the person asked for a new session.

*Given* the repository has the sessions main and billing-report <!-- id:st-bzf3xb -->
*When* a chat switches to billng-report <!-- id:st-cbg52n -->
*Then* the switch is refused, naming main and billing-report as the sessions there are <!-- id:st-er0j0k -->
*And* no session folder or card is made for billng-report <!-- id:st-15qb6b -->
*And* the chat keeps the session it had open <!-- id:st-f4zth1 -->
*When* the chat switches to billng-report, asking for a new session <!-- id:st-x12bol -->
*Then* billng-report is made and is the chat's open session <!-- id:st-4kn0e2 -->

#### Scenario: Make a session asked for by a name nobody has <!-- id:sc-1ns94z -->

> Test: unit: space/session/current_session_spec.py 'that asks for it to be made'.

> Evidence: `OpenSessions.switch` (space/session/open_sessions.py): with create, a name no session has is made by `Sessions.create`, which writes its session.json, and opened for the chat; the board shows every work session as a ticket (Display Ticket Card).

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo) has the [sessions](../../../../space/kanban/.context/kanban-model.md#session) main and billing-report <!-- id:st-6el5p8 -->
*When* a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true) <!-- id:st-u8qwou -->
*Then* .sessions/pet-visits holds pet-visits' session.json <!-- id:st-mkig0t -->
*And* the board shows pet-visits as a [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-8rk9wa -->
*And* pet-visits is the chat's open session <!-- id:st-jn7kom -->

## Story: Restrict Actions To Active Session <!-- id:st-vgt4y8 -->

#### Scenario: Lock tickets that are not the active session <!-- id:sc-08fsgc -->

*Given* Active session only is on <!-- id:st-qdaxyd -->
*And* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-80zz7z -->
*When* the session board draws billing-report's card and tiles <!-- id:st-ethi38 -->
*Then* billing-report's Run next, Run, practice switches, Split, and Handoff are off <!-- id:st-c7w3a1 -->
*And* billing-report's Run next says Activate this session to run its next step <!-- id:st-9du3i1 -->
*And* checkout-flow's actions stay on <!-- id:st-bvmz4t -->

#### Scenario: Keep information and moves open on a locked ticket <!-- id:sc-iiiejg -->

*Given* Active session only is on <!-- id:st-d28t7e -->
*And* billing-report is not the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-oo70mx -->
*When* the Person opens billing-report's files <!-- id:st-fobzfu -->
*Then* the Files app opens on billing-report's files <!-- id:st-4dpqeq -->
*When* the Person moves billing-report to Specification <!-- id:st-igdede -->
*Then* billing-report moves to Specification <!-- id:st-s0gtp9 -->
*And* Activate stays on for billing-report <!-- id:st-rw4jrl -->

#### Scenario: Unlock every ticket <!-- id:sc-roaldv -->

*Given* Active session only is on <!-- id:st-492kx6 -->
*When* the Person turns Active session only off <!-- id:st-ek1sva -->
*Then* billing-report's actions are on like the active ticket's <!-- id:st-l4b4md -->

## Story: Move Ticket <!-- id:st-gouvj8 -->

#### Scenario: Move a ticket on to the next column <!-- id:sc-pi9yao -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) ready-to-move is in Discovery's Done <!-- id:st-6fwzuo -->
*When* the Person moves ready-to-move on <!-- id:st-4ssjrh -->
*Then* ready-to-move is In progress in Specification and selected <!-- id:st-ds1yw3 -->
*And* its session log ends with move Specification <!-- id:st-pyrdbe -->

#### Scenario: Drag a ticket into a stage's Done whatever its work <!-- id:sc-pck16b -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) move-me is In progress in Discovery with nothing done <!-- id:st-ra0xhv -->
*When* the Person moves move-me into Implementation's Done <!-- id:st-egjk9k -->
*Then* move-me shows in Implementation's Done and is selected <!-- id:st-erfdm5 -->

#### Scenario: Move a ticket back to the previous column <!-- id:sc-j6c2mh -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) second-spec is In progress in Specification <!-- id:st-6pjfkd -->
*When* the Person moves second-spec back <!-- id:st-r6yfea -->
*Then* second-spec shows in Discovery's Done <!-- id:st-1wk8c1 -->

#### Scenario: Move a ticket into the Backlog with its work <!-- id:sc-l5zsij -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) back-to-backlog is In progress in Discovery with its story map generated <!-- id:st-j7o7de -->
*When* the Person moves back-to-backlog into the Backlog <!-- id:st-4e0a3x -->
*Then* the Backlog shows the [backlog item](../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Back to backlog and it is selected <!-- id:st-d3wbj2 -->
*And* a toast says Back to backlog moved to Backlog <!-- id:st-t8voxy -->
*But* no stage shows back-to-backlog <!-- id:st-050bvz -->

#### Scenario: Close a ticket moved on past Hardening <!-- id:sc-i8xjbe -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) almost-shipped is in Hardening's Done <!-- id:st-2gsgbp -->
*And* almost-shipped is not the active ticket <!-- id:st-56q7e9 -->
*When* the Person moves almost-shipped on into Complete <!-- id:st-nib61w -->
*Then* almost-shipped shows in Complete <!-- id:st-s7b48l -->
*And* its folder is in .sessions/_complete/almost-shipped <!-- id:st-5vvd66 -->

#### Scenario: Reopen a ticket moved back out of Complete <!-- id:sc-q8rzbd -->

*Given* the closed [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) shipped-work is in Complete <!-- id:st-9n68h1 -->
*When* the Person moves shipped-work back <!-- id:st-ie1pcf -->
*Then* shipped-work shows in Hardening's Done <!-- id:st-d3pm04 -->
*And* its folder is back in .sessions/shipped-work <!-- id:st-yfbdr7 -->

#### Scenario: Refuse a move into a column that is not a stage <!-- id:sc-1njmji -->

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report is In progress in Discovery <!-- id:st-gt4w2h -->
*And* billing-report is not the active ticket <!-- id:st-a7hvi6 -->
*When* the Person tries to move billing-report into Complete <!-- id:st-txvjnp -->
*Then* Complete does not take billing-report <!-- id:st-28xk8i -->
*And* billing-report stays In progress in Discovery <!-- id:st-g469er -->
