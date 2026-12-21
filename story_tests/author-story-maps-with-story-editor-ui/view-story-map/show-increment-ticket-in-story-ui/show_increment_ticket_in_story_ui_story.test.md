---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Show Increment Ticket In Story UI

### Evidence

| Source | Note |
|--------|------|
| artifact comment, 2026-11-06 | "add" on Show Increment Ticket In Story UI |
| https://claude.ai/artifact/HCCiMNSTMhwB9zQT8tVV8p | the story explorer plays the first scenario on the integrated journey screen |

#### Scenario: An increment with a ticket shows it and offers no second one

*Given* ++Increment 2: Maintain Tickets++ has the ticket "checkout-flow story map · Increment 2: Maintain Tickets" in BACKLOG  
*When* the Person switches the story map to Story UI's Increment View  
*Then* ++Increment 2: Maintain Tickets++ shows its ticket in BACKLOG  
  *And* creating a ticket is disabled for it

#### Scenario: An increment without a ticket still offers one

*Given* ++Increment 2: Maintain Tickets++ has a ticket  
  *But* ++Increment 1: Start Ticket Work++ has none  
*When* the Person switches the story map to Story UI's Increment View  
*Then* ++Increment 1: Start Ticket Work++ offers Create ticket
