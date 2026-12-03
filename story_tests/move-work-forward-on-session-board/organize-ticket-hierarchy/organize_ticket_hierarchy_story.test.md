---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Organize Ticket Hierarchy <!-- id:ep-xl82qe -->

### Domain terms

- ++parent ticket++ — a ticket other tickets name as their parent in their session.json.
- ++child ticket++ — a ticket whose session.json names a parent.
- ++pulled-out child++ — a child that moves on the board as a card of its own and still has its parent; its parent keeps a dashed row for it.

## Examples

Seed state from `space/kanban/session_board_examples.py`, which the shared stories and the screen specs seed from.

### ticket

| ticket | title | parent | text |
| --- | --- | --- | --- |
| ++checkout-flow++ | Checkout flow |  | Pay for the basket. |
| ++enter-card-details++ | Enter card details | checkout-flow |  |
| ++confirm-order++ | Confirm order | checkout-flow | Show the order and take the payment. |
| ++pet-visits++ | Pet visits |  |  |
| ++billing-report++ | Billing report |  |  |
| ++gift-cards++ | Gift cards | checkout-flow, once started under it | Sell gift cards. |

### backlog item

| backlog item | text |
| --- | --- |
| ++Gift cards++ | Sell gift cards. |

## Story: Split Ticket Into Child Tickets <!-- id:st-q799sy -->

#### Scenario: Ask the chat to split a ticket into child tickets <!-- id:sc-kvwk39 -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) and a chat is connected <!-- id:st-ldyhtx -->
*When* the Person splits checkout-flow into child tickets <!-- id:st-fxcsu0 -->
*Then* the chat's prompt holds Split ticket checkout-flow into child tickets, one per story on its story map: call ticket.create with parent checkout-flow for each story. <!-- id:st-i8j59t -->
*When* the chat opens a child ticket Enter card details with parent checkout-flow <!-- id:st-w0v20a -->
*Then* enter-card-details is In progress in Discovery <!-- id:st-13ntn9 -->
*And* its details read enter-card-details · story of checkout-flow <!-- id:st-txx7iz -->

#### Scenario: Keep Split off where nothing can take the prompt <!-- id:sc-6i94ox -->

*Given* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-ye543g -->
*But* no chat is connected <!-- id:st-qkbpqf -->
*When* the session board draws checkout-flow's card <!-- id:st-yy1oui -->
*Then* Split is off <!-- id:st-wqsda2 -->

#### Scenario: Keep Split off on a closed ticket <!-- id:sc-bgg6ux -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) browse-pets is closed in Complete <!-- id:st-hpmxs4 -->
*When* the session board draws browse-pets' card <!-- id:st-h13pzh -->
*Then* Split is off <!-- id:st-upn6yz -->

#### Scenario: Keep Split off on a locked ticket <!-- id:sc-mofr2h -->

*Given* Active session only is on <!-- id:st-thmyf0 -->
*And* billing-report is not the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) <!-- id:st-9ahdm0 -->
*When* the session board draws billing-report's card <!-- id:st-iwesvk -->
*Then* Split is off <!-- id:st-e5xqsr -->

## Story: Add Child Ticket <!-- id:st-jcqiem -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Create children: a person can also add children to a ticket by hand" |
| `harness/.context/ux/ticket-ui.drawio` | "add and remove a child" |
| `space/kanban/ticket.py:97-100`, `space/session/sessions.py:269-276` | Observed: `Ticket.create` with a parent records the parent in `session.json` and opens the ticket in Discovery |
| the person, 2026-11-11 | "user needs to drag the card outside the parent"; "alt drag … create an orphaned ticket … no longer a child"; "drag to adds to parent and removes from board" |

The realizations name the operations these scenarios need. Built (2026-11-11): the plus on a ticket card opens a title field, and Enter calls `ticket.add_child`; dropping a ticket on another card calls `ticket.reassign_parent`.

#### Scenario: Add a child ticket by hand <!-- id:sc-d97h2v -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is In progress in Discovery <!-- id:st-ua0a3c -->
*But* checkout-flow has no child tickets <!-- id:st-bsfbxr -->
*When* the Person adds the child ticket Enter card details to checkout-flow <!-- id:st-mo5na4 -->

```realization
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
checkout-flow.add_child("Enter card details")
  -> self.session.hierarchy.open_child("enter-card-details", "Enter card details", scope="story")
  <- enter-card-details In progress in Discovery, its parent checkout-flow
```

*Then* the ticket enter-card-details is In progress in Discovery with the parent checkout-flow <!-- id:st-26dd8b -->
*And* checkout-flow's card holds enter-card-details (Display Child Tickets In Parent) <!-- id:st-ieasuf -->

#### Scenario: Drag a ticket onto a parent <!-- id:sc-lxo86b -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits is In progress in Discovery with no parent <!-- id:st-qgbnme -->
*And* the ticket checkout-flow is In progress in Discovery <!-- id:st-diklao -->
*When* the Person makes pet-visits a child of checkout-flow <!-- id:st-vva57p -->

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
pet-visits.reassign_parent(checkout-flow)
  -> self.session.hierarchy.set_parent(checkout-flow.session)
  <- pet-visits inside checkout-flow
```

*Then* checkout-flow's card holds pet-visits <!-- id:st-md0ejl -->
*And* no column shows pet-visits as a card of its own <!-- id:st-c02a2r -->

#### Scenario: Refuse a child whose title makes the name of a ticket already there <!-- id:sc-s62ams -->

> Test: organize-ticket-hierarchy.story.shared.py, replayed by the domain spec.

> Evidence: found while closing exploratory-testing defect gizmo-05: a child titled as its parent opened the parent's own session again and made it its own parent. A child's name is checked as any new ticket's (`CardPlacement.free_name_for`).

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is on the [board](../../../space/kanban/.context/kanban-model.md#board) <!-- id:st-yjmzjc -->
*When* the Person adds the child ticket CHECKOUT FLOW to checkout-flow <!-- id:st-t55mwn -->
*Then* the board says a ticket named checkout-flow already exists <!-- id:st-ps6ee6 -->
*And* checkout-flow has no parent <!-- id:st-keb01c -->

## Story: Display Child Tickets In Parent <!-- id:st-euqvw8 -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "a parent ticket holds its child tickets stacked inside it. The parent's title sits small, above the children." |
| `harness/.context/ux/ticket-ui.drawio` | a pulled-out child keeps a dashed row in its parent |
| `space/kanban/app/src/kanban/ticket/ticket-client.tsx:97-98` | Observed: a child's card names its scope and parent, such as story of checkout-flow, and sits in its column like any other ticket |
| the person, 2026-11-11 | a stacked child names no stage: "its state is state of parent"; "hover tooltip should show ticket text" |

#### Scenario: Stack a parent's children inside its card <!-- id:sc-s9neuw -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is in Discovery <!-- id:st-qs2d2a -->
*And* its child tickets enter-card-details and confirm-order are in Discovery <!-- id:st-gk3l3a -->
*When* the [board](../../../space/kanban/.context/kanban-model.md#board) shows Discovery <!-- id:st-byg7gc -->
*Then* checkout-flow's card holds enter-card-details and confirm-order stacked inside it <!-- id:st-sln9tl -->
*And* checkout-flow's title sits small above them <!-- id:st-tkmu4t -->
*And* neither enter-card-details nor confirm-order shows as a card of its own in Discovery <!-- id:st-rqynjj -->
*And* neither enter-card-details' row nor confirm-order's names a stage of its own <!-- id:st-ol7t6s -->

#### Scenario: Keep a dashed row for a child pulled out of its parent <!-- id:sc-yd7ikl -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is in Discovery <!-- id:st-xvvyrk -->
*And* its child ticket enter-card-details was pulled out of it and is in Specification <!-- id:st-1kdo5n -->
*When* the [board](../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow <!-- id:st-wbnhwv -->
*Then* checkout-flow's card holds a dashed row for enter-card-details <!-- id:st-pphqca -->

#### Scenario: Show a child's text when the pointer rests on it <!-- id:sc-e7hhyh -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow holds its child ticket confirm-order <!-- id:st-hswzql -->
*And* confirm-order's text is Show the order and take the payment. <!-- id:st-wrxo8r -->
*When* the Person rests the pointer on confirm-order in checkout-flow's card <!-- id:st-9qhele -->
*Then* confirm-order's tooltip shows Show the order and take the payment. <!-- id:st-z6kixb -->

## Story: Expand Parent Ticket <!-- id:st-5w5xmn -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "expand and collapse a parent to see its children" |
| `harness/.context/ux/ticket-ui.drawio` | collapsed: + N children; expanded: - N children above the child rows |

#### Scenario: Expand a parent to show its children <!-- id:sc-7ut6ua -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is collapsed with the child tickets enter-card-details and confirm-order <!-- id:st-fvvkiv -->
*And* checkout-flow's card reads + 2 children <!-- id:st-btde0a -->
*When* the Person expands checkout-flow <!-- id:st-a4pwvn -->
*Then* checkout-flow's card shows enter-card-details and confirm-order <!-- id:st-tifruo -->
*And* checkout-flow's card reads - 2 children <!-- id:st-9o60s9 -->

#### Scenario: Collapse a parent to its own card <!-- id:sc-b9xat1 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is expanded to show enter-card-details and confirm-order <!-- id:st-va3ja6 -->
*When* the Person collapses checkout-flow <!-- id:st-hr9d2f -->
*Then* checkout-flow's card shows no child rows <!-- id:st-muya81 -->
*And* checkout-flow's card reads + 2 children <!-- id:st-qjwq65 -->

## Story: Detach Child Ticket <!-- id:st-t3gk3f -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "pull a child out of its parent so it moves on its own"; "a child pulled out of its parent becomes a ticket of its own beside it" |
| `harness/.context/ux/ticket-ui.drawio` | "pull out of parent; and then drag and then move like regular ticket; remembers parent"; the pulled-out card reads parent.Child |
| the person, 2026-11-11 | "user needs to drag the card outside the parent"; "alt drag … create an orphaned ticket … no longer a child"; "drag to adds to parent and removes from board" |

The realizations name the operations these scenarios need. `Ticket.pull_out` is built in Python (2026-11-11); the board's drag of a child out of its parent's card is built with its screen story (2026-11-12).

#### Scenario: Pull a child out of its parent <!-- id:sc-62qsan -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow holds its child ticket enter-card-details in Discovery <!-- id:st-4cml7l -->
*When* the Person pulls enter-card-details out of checkout-flow <!-- id:st-uw2hq8 -->

```realization
CardPlacement.ticket("enter-card-details")
  <- enter-card-details
enter-card-details.pull_out()
  -> self.session.hierarchy.mark_pulled_out()
  <- enter-card-details pulled out, its parent still checkout-flow
```

*Then* enter-card-details shows as a card of its own beside checkout-flow, titled Checkout flow.Enter card details <!-- id:st-g2134y -->
*And* enter-card-details still has the parent checkout-flow <!-- id:st-rpry38 -->
*And* checkout-flow's card holds a dashed row for enter-card-details <!-- id:st-7jjg39 -->

#### Scenario: Move a pulled-out child like any ticket <!-- id:sc-coy925 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) enter-card-details was pulled out of checkout-flow and is Done in Discovery <!-- id:st-uuicbi -->
*When* the Person moves enter-card-details to Specification <!-- id:st-wdm80i -->

```realization
CardPlacement.ticket("enter-card-details")
  <- enter-card-details
enter-card-details.move_next()
  <- enter-card-details in Specification, its parent still checkout-flow
```

*Then* the Specification [column](../../../space/kanban/.context/kanban-model.md#column) shows enter-card-details <!-- id:st-w3yylf -->
*And* enter-card-details still has the parent checkout-flow (Place Parent At Leftmost Child Stage) <!-- id:st-knkqwn -->

## Story: Reassign Ticket Parent <!-- id:st-ksg8wj -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Add a ticket as a child of a different parent"; "Make a child independent of its parent" |
| `harness/.context/ux/ticket-ui.drawio` | "add and remove a child" |
| `space/session/sessions.py:276` | Observed: a ticket's parent is the `parent` field of its `session.json` |
| the person, 2026-11-11 | "user needs to drag the card outside the parent"; "alt drag … create an orphaned ticket … no longer a child"; "drag to adds to parent and removes from board" |

The realizations name the operations these scenarios need. Built (2026-11-11): dropping a ticket on another card calls `ticket.reassign_parent`, and dropping a Backlog item on a ticket calls `backlog-item.start_under`; the board offers only the cards `Ticket.parent_choices` names, so a drop that would make a loop is never offered. The Alt-drag out of a parent, `ticket.reassign_parent` with no parent, is built with its screen story (2026-11-12).

#### Scenario: Move a child to another parent <!-- id:sc-83qdmm -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) enter-card-details is a child of checkout-flow <!-- id:st-2d3c6p -->
*And* the ticket billing-report is In progress in Discovery <!-- id:st-45kalr -->
*When* the Person makes billing-report the parent of enter-card-details <!-- id:st-5m81ad -->

```realization
CardPlacement.ticket("enter-card-details")
  <- enter-card-details
CardPlacement.ticket("billing-report")
  <- billing-report
enter-card-details.reassign_parent(billing-report)
  -> self.session.hierarchy.set_parent(billing-report.session)
  <- enter-card-details, its parent billing-report
```

*Then* billing-report's card holds enter-card-details <!-- id:st-6frnus -->
*And* checkout-flow's card no longer holds enter-card-details <!-- id:st-vhacca -->
*And* enter-card-details' session.json names billing-report as its parent <!-- id:st-4jtfyq -->

#### Scenario: Take a child off its parent <!-- id:sc-dkah3f -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) enter-card-details is a child of checkout-flow <!-- id:st-hiqhpf -->
*When* the Person takes enter-card-details off checkout-flow <!-- id:st-9qvwu9 -->

```realization
CardPlacement.ticket("enter-card-details")
  <- enter-card-details
enter-card-details.reassign_parent(None)
  -> self.session.hierarchy.set_parent(None)
  <- enter-card-details with no parent
```

*Then* enter-card-details shows as a card of its own with no parent <!-- id:st-64i9c1 -->
*And* checkout-flow's card holds no row for enter-card-details, dashed or not <!-- id:st-qt91np -->
*And* enter-card-details' session.json names no parent <!-- id:st-45n1zt -->

#### Scenario: Start a Backlog item under a ticket <!-- id:sc-m1bl4h -->

*Given* the [backlog item](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards is in the Backlog <!-- id:st-jxawz9 -->
*And* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow is In progress in Discovery <!-- id:st-0o1aex -->
*When* the Person starts Gift cards as a child of checkout-flow <!-- id:st-z5lei8 -->

```realization
BoardReads.backlog_item_called("Gift cards")
  <- Gift cards
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
Gift cards.start_under(checkout-flow)
  -> self.start()
  -> gift-cards.reassign_parent(checkout-flow)
  <- gift-cards In progress in Discovery, its parent checkout-flow
```

*Then* checkout-flow's card holds gift-cards <!-- id:st-8bs33x -->
*And* the Backlog no longer shows Gift cards <!-- id:st-60t1fr -->

#### Scenario: Refuse to make a ticket a child of its own child <!-- id:sc-s45fao -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow holds its child ticket enter-card-details <!-- id:st-rri0km -->
*When* the Person tries to make checkout-flow a child of enter-card-details <!-- id:st-02py6z -->

```realization
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
CardPlacement.ticket("enter-card-details")
  <- enter-card-details
checkout-flow.reassign_parent(enter-card-details)
  -> self._can_be_child_of(enter-card-details)
  <- refused: ParentLoopError, enter-card-details is one of checkout-flow's children
```

*Then* checkout-flow keeps no parent <!-- id:st-135sbv -->
*And* enter-card-details' card does not offer itself as a place to drop checkout-flow (`Ticket.parent_choices`) <!-- id:st-ex2t3q -->

## Story: Place Parent At Leftmost Child Stage <!-- id:st-j97a83 -->

### Evidence

| Source | Note |
|--------|------|
| `harness/.context/ux/ticket-ui.drawio` | "parents cant be dragged; they change stage by taking on the stage of the leftmost ticket" |

The realizations name the operations these scenarios need.

#### Scenario: Show a parent in its earliest child's stage <!-- id:sc-je63c2 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow has the child tickets enter-card-details in Specification and confirm-order in Discovery <!-- id:st-rlod0t -->
*When* the [board](../../../space/kanban/.context/kanban-model.md#board) shows checkout-flow <!-- id:st-yb2u2g -->

```realization
Board.show()
  -> checkout-flow.column
     -> self.children
  <- checkout-flow in Discovery, the stage of its leftmost child
```

*Then* checkout-flow shows in the Discovery [column](../../../space/kanban/.context/kanban-model.md#column) <!-- id:st-l9fntg -->

#### Scenario: Move a parent on when its last child moves on <!-- id:sc-y5808y -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow has the child tickets enter-card-details in Specification and confirm-order, pulled out of it, Done in Discovery <!-- id:st-87gika -->
*When* the Person moves confirm-order to Specification <!-- id:st-8hlxoq -->

```realization
CardPlacement.ticket("confirm-order")
  <- confirm-order
confirm-order.move_next()
  <- confirm-order in Specification
Board.show()
  -> checkout-flow.column
     -> self.children
  <- checkout-flow in Specification, the stage of its leftmost child
```

*Then* checkout-flow shows in the Specification [column](../../../space/kanban/.context/kanban-model.md#column) <!-- id:st-pkrzlc -->

#### Scenario: Refuse to move a parent by hand <!-- id:sc-zdgjy7 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow has the child ticket confirm-order in Discovery <!-- id:st-8hjne5 -->
*When* the Person tries to move checkout-flow to Specification <!-- id:st-wjnuqn -->

```realization
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
checkout-flow.move_next()
  -> self.children
  <- checkout-flow, still in Discovery: a parent moves only with its children
```

*Then* checkout-flow stays in the Discovery [column](../../../space/kanban/.context/kanban-model.md#column) <!-- id:st-agem2f -->

#### Scenario: Move a parent to the Backlog with its children <!-- id:sc-jg2ib6 -->

The person, 2026-11-26: "why can't I move Customize Board Workflow back into the Backlog, it keeps erroring out"; a parent moves only with its children, so into the Backlog its children go with it.

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow has the child ticket confirm-order in Discovery <!-- id:st-6oxm5q -->
*When* the Person moves checkout-flow to the Backlog <!-- id:st-fsayjk -->

```realization
CardPlacement.ticket("checkout-flow")
  <- checkout-flow
checkout-flow.move_to("Backlog")
  -> confirm-order.to_backlog()
  -> self.to_backlog()
  <- the backlog item Checkout flow
```

*Then* the Backlog shows the [backlog items](../../../space/kanban/.context/kanban-model.md#backlogitem--card) Checkout flow and Confirm order <!-- id:st-1izjek -->
*And* neither checkout-flow nor confirm-order shows in a stage <!-- id:st-q9g5b3 -->

#### Scenario: Start a parent kept in the Backlog with its children <!-- id:sc-ft5mab -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow was moved to the Backlog with its child ticket confirm-order <!-- id:st-1ay2u2 -->
*When* the Person starts Checkout flow <!-- id:st-4bgypw -->

```realization
Backlog.item("Checkout flow")
  <- Checkout flow
Checkout flow.start()
  -> the items kept with the tickets whose parent is checkout-flow
  -> Confirm order.start()
  <- checkout-flow in Discovery
```

*Then* checkout-flow is back in Discovery with the child ticket confirm-order <!-- id:st-2wndlj -->
*And* the Backlog shows neither Checkout flow nor Confirm order <!-- id:st-p4lxfy -->

## Story: Nest Child Branch And Session <!-- id:st-z3uafe -->

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Nest branches and sessions for tickets in a hierarchy" |
| `space/kanban/ticket.py:114-125` | Observed: a ticket's branch and work branch are named after the ticket |

The realizations name the operations these scenarios need.

Evidence gap: the source says to nest, not how. The folder and branch below are examples to agree. Git cannot hold a branch checkout-flow/enter-card-details beside a branch checkout-flow, so the child's branch joins the names with a dot, as the drawing's parent.Child does.

#### Scenario: Nest a child's session and branch under its parent's <!-- id:sc-eff632 -->

*Given* the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow's [session](../../../space/kanban/.context/kanban-model.md#session) is .sessions/checkout-flow on the branch checkout-flow <!-- id:st-hj0iht -->
*When* Claude Code opens the child ticket Enter card details of checkout-flow <!-- id:st-ehpoot -->

```realization
ticket.create("Enter card details", scope="story", parent="checkout-flow")
  -> CardPlacement.ticket("checkout-flow")
  <- checkout-flow
  -> checkout-flow.add_child("Enter card details")
     -> self.session.hierarchy.open_child("enter-card-details", "Enter card details", scope="story")
     <- the session .sessions/checkout-flow/enter-card-details
     -> enter-card-details.branch
        -> self.parent.branch
     <- checkout-flow.enter-card-details
```

*Then* enter-card-details' session folder is .sessions/checkout-flow/enter-card-details <!-- id:st-zmjnhw -->
*And* enter-card-details' branch is checkout-flow.enter-card-details <!-- id:st-d7bzmy -->
