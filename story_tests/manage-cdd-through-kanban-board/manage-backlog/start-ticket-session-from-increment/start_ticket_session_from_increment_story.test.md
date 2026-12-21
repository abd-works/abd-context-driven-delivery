---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Start Ticket Session From Increment

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "increment view of story ui → create a ticket on board on demand in backlog with proper naming reference to story map increment" |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario Outline: Creating a ticket from an increment adds a backlog ticket named after it

*Given* ++checkout-flow++'s story map shows Story UI's Increment View  
  *But* ${increment} has no ticket  
*When* the Person creates a ticket for ${increment}  
*Then* a ticket named "${ticket name}" appears in the board's BACKLOG  
  *And* it has its own session for ${stories}

##### Examples

| increment | ticket name | stories |
| --- | --- | --- |
| Increment 1: Start Ticket Work | checkout-flow story map · Increment 1: Start Ticket Work | Open Ticket Session, Activate Ticket, Add Backlog Item |
| Increment 2: Maintain Tickets | checkout-flow story map · Increment 2: Maintain Tickets | Move Ticket, Ticket Archive, Delete Ticket |
