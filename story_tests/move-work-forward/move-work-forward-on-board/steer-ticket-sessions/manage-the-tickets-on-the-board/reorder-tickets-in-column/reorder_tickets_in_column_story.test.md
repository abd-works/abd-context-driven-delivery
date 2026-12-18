---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Reorder Tickets In Column

### Evidence

| Source | Note |
|--------|------|
| `.sessions/session-board/ticket-enhancements.md` (commit b08bfe47e) | "Reorder tickets in a column" |
| `space/kanban/board.py:328` | Observed: the Backlog lists its items by file name; no column keeps a place a person chose |

The realizations name the operations these scenarios need; none of them exists yet, so each is Intended.

#### Scenario: Keep a ticket where it was moved in its column

*Given* the Discovery [column](../../../../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits above sign-up
*When* the Person moves sign-up above pet-visits in Discovery

```realization
CardPlacement.ticket("sign-up")
  <- sign-up
sign-up.move_before(pet-visits)
  <- Discovery with sign-up above pet-visits
```

*Then* Discovery shows sign-up above pet-visits
*And* Discovery still shows sign-up above pet-visits when the [board](../../../../../../space/kanban/.context/kanban-model.md#board) is read again

#### Scenario: Move a ticket above a ticket in another column

*Given* the Discovery [column](../../../../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits In progress
*And* Hardening shows the ticket almost-shipped in its Done
*When* the Person moves pet-visits above almost-shipped

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(almost-shipped)
  -> self.moves.move_before(almost-shipped, [])
     -> self.moves._beside(almost-shipped)
  <- Hardening's Done with pet-visits above almost-shipped
```

*Then* Hardening shows pet-visits above almost-shipped in its Done
*And* Discovery no longer shows pet-visits

#### Scenario: Close a ticket by moving it above a closed ticket

*Given* the Discovery [column](../../../../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits
*And* Complete shows the closed ticket sign-up
*When* the Person moves pet-visits above sign-up

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(sign-up)
  -> self.moves.move_before(sign-up, [])
     -> self.closing([])
     -> Card.move_before(pet-visits, sign-up)
     -> board.sessions.saves.now("sessions: close pet-visits")
  <- Complete with pet-visits above sign-up
```

*Then* Complete shows pet-visits above sign-up

#### Scenario: Keep a backlog item where it was moved

*Given* the Backlog shows the [backlog item](../../../../../../space/kanban/.context/kanban-model.md#backlogitem--card) Gift cards above Returns and refunds
*When* the Person moves Returns and refunds above Gift cards

```realization
BoardReads.backlog_item_called("Returns and refunds")
  <- Returns and refunds
Returns and refunds.move_before(Gift cards)
  <- the Backlog with Returns and refunds above Gift cards
```

*Then* the Backlog shows Returns and refunds above Gift cards
*And* the Backlog still shows Returns and refunds above Gift cards when the [board](../../../../../../space/kanban/.context/kanban-model.md#board) is read again

#### Scenario: Close a ticket above a closed ticket with what the person chose for its work, in one move

*Given* the Discovery [column](../../../../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits  
  *And* Complete shows the closed ticket shipped-work  
*When* the Person moves pet-visits above shipped-work with Create handoff chosen in its Close dialog  

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(shipped-work, leaving=["handoff"])
  -> self.moves.move_before(shipped-work, ["handoff"])
     -> self.closing(["handoff"])
     -> Card.move_before(pet-visits, shipped-work)
     -> board.sessions.saves.now("sessions: close pet-visits"), one commit for the close and the place
  <- Complete with pet-visits above shipped-work
```

*Then* Complete shows pet-visits above shipped-work  
  *And* pet-visits' folder in .sessions/_complete holds a handoff

#### Scenario: Move a ticket above an open ticket in another column, its work left as it is

*Given* the Discovery [column](../../../../../../space/kanban/.context/kanban-model.md#column) shows the [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits In progress  
  *And* Specification shows the ticket billing-report In progress  
*When* the Person moves pet-visits above billing-report, with Create handoff named for its work  

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(billing-report, leaving=["handoff"])
  -> self.moves.move_before(billing-report, ["handoff"])
     -> self.moves._beside(billing-report)
        -> self.moves._placed_with_children(Specification, False)
     -> Card.move_before(pet-visits, billing-report)
  <- Specification's In progress with pet-visits above billing-report, leaving unused
```

*Then* Specification shows pet-visits above billing-report in its In progress  
  *And* pet-visits is still open, with no handoff written

#### Scenario: Move a closed ticket above another closed ticket

*Given* Complete shows the closed [ticket](../../../../../../space/kanban/.context/kanban-model.md#ticket--card) pet-visits below the closed ticket sign-up  
*When* the Person moves pet-visits above sign-up  

```realization
CardPlacement.ticket("pet-visits")
  <- pet-visits
pet-visits.move_before(sign-up)
  -> self.moves.move_before(sign-up, [])
     -> self.moves._beside(sign-up): pet-visits is closed already
     -> Card.move_before(pet-visits, sign-up)
  <- Complete with pet-visits above sign-up
```

*Then* Complete shows pet-visits above sign-up  
  *And* pet-visits' folder stays in .sessions/_complete as it was closed
