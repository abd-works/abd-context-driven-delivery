---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: List Queued Cards Of Node On Hover

### Domain terms

- ++card about a node++ — a card on the chat's prompt queue whose text names the node's path, such as a comment card.
- ++stage counts++ — the number of cards about a node in each queue stage, in the node's top left corner (See Queue Stage Counts On Node).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "hover tool tip list of items queued" |

#### Scenario: List the cards about a node in a tooltip

*Given* the Knowledge Graph app shows the story *Add Book To Cart* with the ++stage counts++ (1) (1) (0) (0)  
  *And* the cards about it are *Name whose cart it is*, given to no robot, and *Show the cart's total*, given to Scribe  
*When* the Person asks what the counts stand for, by pointing at them  
*Then* a tooltip lists the cards *Name whose cart it is* and *Show the cart's total*, each by its title

#### Scenario: List no cards on a node no card is about

*Given* the Knowledge Graph app shows the story *Remove Book From Cart*  
  *But* no card on the queue names it  
*When* the Person points at the story's top left corner  
*Then* no tooltip of cards shows
