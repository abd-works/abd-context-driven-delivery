---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Ticket Sessions

### Domain terms

- ++ticket chat++ — the Claude Code chat a ticket's session ran in.

## Story: Open Ticket Session

#### Scenario: Open a new ticket

*Given* checkout-flow is the active [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card)
*When* the Person opens a new ticket titled Pet visits
*Then* pet-visits is In progress in Discovery, titled Pet visits
*And* its next step is Generate on stories-story-map
*And* checkout-flow is still the active ticket

#### Scenario: Ask a chat to open a ticket

*Given* a chat is connected to the session board
*When* the Person asks for a new ticket from the board's header
*Then* the chat's prompt holds Open a new ticket with ticket.create, titled: for the Person to finish

#### Scenario: Keep + Ticket off with no chat

*Given* no chat is connected to the session board
*When* the session board draws its header
*Then* + Ticket is off

#### Scenario: Open a ticket on a folder of the repository

*Given* the [repository](../../../../space/kanban/.context/kanban-model.md#repo) has the folder src/billing
*When* the Person opens a ticket titled Billing report on src/billing
*Then* billing-report's [session](../../../../space/kanban/.context/kanban-model.md#session) works in src/billing
*And* the details show its workpath as src/billing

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

## Story: Choose Ticket Workpath And Areas

#### Scenario: Choose a ticket's workpath

*Given* checkout-flow works on the whole [repository](../../../../space/kanban/.context/kanban-model.md#repo)
*And* the repository has src/billing and src/visits under src
*When* the Person browses src for checkout-flow's workpath
*Then* the areas dialog lists src/billing and src/visits
*When* the Person chooses src/visits as checkout-flow's workpath
*Then* checkout-flow's workpath reads src/visits

#### Scenario: Show a ticket's three areas

Test: `space/kanban/app/src/kanban/ticket/areas-client.spec.ts`.

*Given* checkout-flow's [session](../../../../space/kanban/.context/kanban-model.md#session) holds the sub-epic Fill Cart as its primary area of change, the story Pay as an area impacted and the payment package as an area depended on  
*When* the Person opens checkout-flow's [areas](../../../../space/session/.context/session-model.md#sessionfilter)  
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

*Given* the [board](../../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow
*When* the Person opens a new ticket whose title is empty, or 日本語
*Then* the board says the title gives no name, naming the title
*And* no session file is written in .sessions itself

#### Scenario: Refuse a title whose name a ticket already has

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-05. The second ticket was answered as made while the first one's title was written over.

*Given* the [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is titled Pet visits
*When* the Person opens a new ticket titled PET VISITS
*Then* the board says a ticket named pet-visits already exists
*And* pet-visits is still titled Pet visits
*When* the Person opens a new ticket titled main
*Then* the board says a ticket named main already exists

#### Scenario: Refuse a title too long for a name

> Test: steer-ticket-sessions.story.shared.py, replayed by the domain spec.

> Evidence: exploratory-testing defect gizmo-06. Evidence gap: no source gives the limit; 64 characters is `NAME_LENGTH_LIMIT`, awaiting the person's decision.

*Given* the [board](../../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow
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
