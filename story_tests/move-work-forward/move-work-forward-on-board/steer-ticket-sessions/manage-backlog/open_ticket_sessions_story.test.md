---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Manage Backlog

### Domain terms

- ++ticket chat++ — the Claude Code chat a ticket's session ran in.

## Story: Start Backlog Item

#### Scenario: Open a new ticket

*Given* checkout-flow is the active [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card)
*When* the Person opens a new ticket titled Pet visits
*Then* pet-visits is In progress in Discovery, titled Pet visits
*And* its next step is Generate on stories-story-map
*And* checkout-flow is still the active ticket

#### Scenario: Keep the idea file with the new ticket

*Given* the [backlog item](../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Returns and refunds is the file .sessions/_backlog/returns-and-refunds.md
*When* the Person starts Returns and refunds on the whole repository
*Then* the [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) returns-and-refunds is In progress in Discovery
*And* its session folder holds returns-and-refunds.md, text and all
*And* its session log names the item's file
*But* the Backlog no longer shows Returns and refunds

#### Scenario: Ask a chat to open a ticket

*Given* a chat is connected to the session board
*When* the Person asks for a new ticket from the board's header
*Then* the chat's prompt holds Open a new ticket with ticket.create, titled: for the Person to finish

#### Scenario: Keep + Ticket off with no chat

*Given* no chat is connected to the session board
*When* the session board draws its header
*Then* + Ticket is off

#### Scenario: Open a ticket on a folder of the repository

*Given* the [repository](../../../../../space/kanban/.context/kanban-model.md#repo) has the folder src/billing
*When* the Person opens a ticket titled Billing report on src/billing
*Then* billing-report's [session](../../../../../space/kanban/.context/kanban-model.md#session) works in src/billing
*And* the details show its workpath as src/billing

#### Scenario: Start a backlog item in a chosen folder

*Given* the [backlog item](../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards is in the Backlog
*And* the [repository](../../../../../space/kanban/.context/kanban-model.md#repo) has the folders src/billing and src/visits
*When* the Person starts Gift cards
*Then* the dialog lists the top folders of the repository
*And* Gift cards is still in the Backlog
*When* the Person chooses src/visits as its workpath
*Then* the [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) gift-cards is In progress in Discovery with workpath src/visits
*And* the dialog stays open on gift-cards so its areas can be set
*And* a toast says Gift cards started in Discovery

#### Scenario: A press on a card only selects it

*Given* checkout-flow has no worktree and no chat
*When* the Person presses checkout-flow's card
*Then* checkout-flow is selected
*But* no worktree is created and no chat is opened; its card's chat button opens them

#### Scenario: Ask for a chat rather than send to an unrelated one

*Given* no chat works on checkout-flow and none is picked
*When* the Person writes checkout-flow's handoff from its card
*Then* nothing is sent
*And* a toast asks to open checkout-flow's chat or pick one in the chat list

#### Scenario: Open a ticket in its own worktree

*Given* the git [repository](../../../../../space/kanban/.context/kanban-model.md#repo) has no branch billing-report
*When* the Person activates billing-report
*Then* billing-report has its own worktree, on the branch billing-report
*And* the repository's own folder stays on main
*And* main is still the session of the chat that activated it

#### Scenario: Save the session folders on main before opening

*Given* billing-report's session folder is not yet committed
*When* the Person activates billing-report
*Then* main on origin holds billing-report's session folder

#### Scenario: Open a ticket again in the worktree it has

*Given* billing-report is open in its own worktree
*When* the Person activates billing-report again
*Then* billing-report keeps that worktree

#### Scenario: Open a ticket again after its worktree folder was deleted

> Test: heavy: space/repo/worktree_heavy_spec.py 'whose folder was deleted outside CDD'; unit: space/repo/worktree_spec.py.

> Evidence: exploratory-testing defect gizmo-01. space/kanban module-context: a ticket's own worktree is the only way it opens.

*Given* billing-report is open in its own worktree
*But* that worktree's folder is no longer on disk
*When* the Person activates billing-report
*Then* billing-report has its own worktree again, on the branch billing-report

#### Scenario: Reopen a closed ticket by activating it

> Test: heavy: space/kanban/ticket_work_heavy_spec.py 'that a closed ticket is activated'.

> Evidence: exploratory-testing question gizmo-02, answered 2026-11-23: activating a closed ticket reopens it, as moving it back out of Complete does.

*Given* the closed [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) billing-report is in Complete, its worktree deleted and its branch kept
*When* the Person activates billing-report
*Then* billing-report has its own worktree again, on the branch billing-report
*And* its folder is back in .sessions/billing-report
*And* billing-report is back on the stage it was closed from
*And* a chat in its worktree works on billing-report's session

#### Scenario: Give tickets whose names start alike their own worktrees

> Test: heavy: space/repo/worktree_heavy_spec.py 'with another branch whose name starts with the same 24 characters open in its worktree'; unit: space/repo/worktree_spec.py.

> Evidence: exploratory-testing defect gizmo-03. A worktree folder is named for the branch's first 24 characters (`Worktrees.sibling_folder`).

*Given* customer-order-history-export-monthly is open in its own worktree
*When* the Person activates customer-order-history-export-weekly
*Then* customer-order-history-export-weekly has a worktree of its own, in another folder

#### Scenario: Answer every chat that activates a ticket at the same moment

> Test: heavy: space/repo/worktree_heavy_spec.py 'that two callers open for one branch at the same moment'.

> Evidence: exploratory-testing defect gizmo-08, for chats on one cdd server.

*Given* billing-report has no worktree yet
*When* three chats activate billing-report at the same moment
*Then* each is answered billing-report, in the one worktree

#### Scenario: Bring a ticket back from the Backlog with its work

*Given* the [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) sign-up was moved back out of Discovery and waits in the Backlog as the [backlog item](../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Sign up
*And* its folder .sessions/_backlog/sign-up/ keeps its session log
*When* the Person starts Sign up
*Then* sign-up is back on the board with its session log and session.json
*But* no new ticket is opened

#### Scenario: Refuse to start an idea whose name a ticket already has

> Test: maintain-tickets.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-13.

*Given* the [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is on the board
*And* the Backlog keeps an idea titled Pet visits
*When* the Person starts that idea
*Then* the board says a ticket named pet-visits already exists
*And* the idea stays in the Backlog

## Story: Choose Ticket Workpath And Areas

#### Scenario: Choose a ticket's workpath

*Given* checkout-flow works on the whole [repository](../../../../../space/kanban/.context/kanban-model.md#repo)
*And* the repository has src/billing and src/visits under src
*When* the Person browses src for checkout-flow's workpath
*Then* the areas dialog lists src/billing and src/visits
*When* the Person chooses src/visits as checkout-flow's workpath
*Then* checkout-flow's workpath reads src/visits

#### Scenario: Show a ticket's three areas

Test: `space/kanban/app/src/kanban/ticket/areas-client.spec.ts`.

*Given* checkout-flow's [session](../../../../../space/kanban/.context/kanban-model.md#session) holds the sub-epic Fill Cart as its primary area of change, the story Pay as an area impacted and the payment package as an area depended on  
*When* the Person opens checkout-flow's [areas](../../../../../space/session/.context/session-model.md#sessionfilter)  
*Then* the areas dialog shows checkout-flow's workpath, then its primary area of change, its areas impacted and its areas depended on, in that order  
  *And* the primary area of change shows Fill Cart at sell-books/fill-cart  
  *And* the areas impacted show Pay at sell-books/pay  
  *And* the areas depended on show payment at shop/payment

> Requested 2026-12-14, not built yet: the dialog today shows only the workpath and Set up with the chat (`space/kanban/app/src/kanban/ticket/root-choice-view.tsx`).

#### Scenario: Ask the ticket's chat to work out its areas

Test: `space/kanban/app/src/kanban/ticket/areas-client.spec.ts`.

*Given* checkout-flow's session has no primary area of change  
  *And* a chat works on checkout-flow  
*When* the Person asks checkout-flow's chat to set up its areas  
*Then* the chat's prompt holds Set up the areas of ticket checkout-flow's session with session.set_up_areas, for the Person to send  
  *And* the areas dialog closes

#### Scenario: Add a node to an area

Test: `space/kanban/app/src/kanban/ticket/areas-client.spec.ts`.

*Given* checkout-flow's areas impacted hold the story Pay  
*When* the Person adds the story Show Receipt, at sell-books/show-receipt, to checkout-flow's areas impacted  
*Then* the areas impacted show Pay, then Show Receipt at sell-books/show-receipt

> Requested 2026-12-14, not built yet on the board: `session.add_to_area` does this for an agent today.

#### Scenario: Take a node out of an area

Test: `space/kanban/app/src/kanban/ticket/areas-client.spec.ts`.

*Given* checkout-flow's areas impacted hold the stories Pay and Show Receipt  
*When* the Person takes Show Receipt out of checkout-flow's areas impacted  
*Then* the areas impacted show only Pay

> Requested 2026-12-14, not built yet on the board: `session.remove_from_area` does this for an agent today.

## Story: Refuse Unusable Ticket Title

#### Scenario: Refuse a title that gives a ticket no name

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-04. A ticket's name is its title's letters a to z and digits, joined by hyphens (`Name.title_slug`); the page already keeps Add off with no title.

*Given* the [board](../../../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow
*When* the Person opens a new ticket whose title is empty, or 日本語
*Then* the board says the title gives no name, naming the title
*And* no session file is written in .sessions itself

#### Scenario: Refuse a title whose name a ticket already has

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-05. The second ticket was answered as made while the first one's title was written over.

*Given* the [ticket](../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is titled Pet visits
*When* the Person opens a new ticket titled PET VISITS
*Then* the board says a ticket named pet-visits already exists
*And* pet-visits is still titled Pet visits
*When* the Person opens a new ticket titled main
*Then* the board says a ticket named main already exists

#### Scenario: Refuse a title too long for a name

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-06. Evidence gap: no source gives the limit; 64 characters is `NAME_LENGTH_LIMIT`, awaiting the person's decision.

*Given* the [board](../../../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow
*When* the Person opens a new ticket whose title makes a name longer than 64 characters
*Then* the board says the title makes too long a name, naming the limit
*And* no session folder is made for it

## Story: Open Ticket Chat On Session Open

### Evidence

| Source | Note |
|--------|------|
| `.sessions/_backlog/suggest-the-next-step.md` | "open associated chat on session open / manually" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: Making a ticket active opens its chat

*Given* checkout-flow is the active ticket  
  *And* billing-report has a ticket chat  
*When* the Person makes billing-report the active ticket on the board  
*Then* billing-report's chat opens in the chat panel with the session  
  *And* the chat panel shows billing-report's last messages
