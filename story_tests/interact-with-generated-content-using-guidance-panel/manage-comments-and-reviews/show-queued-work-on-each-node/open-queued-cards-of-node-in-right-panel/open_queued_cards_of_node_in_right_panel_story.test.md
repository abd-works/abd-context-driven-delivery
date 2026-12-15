---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Open Queued Cards Of Node In Right Panel

### Domain terms

- ++card about a node++ — a card on the chat's prompt queue whose text names the node's path, such as a comment card.
- ++stage counts++ — the number of cards about a node in each queue stage, in the node's top left corner (See Queue Stage Counts On Node).
- ++right panel++ — the one column at the right of the page, the whole height under the guidance panel, where reports and the queued cards open (Open Reports In One Right Panel).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "click to get a right panel" |

In every scenario lens-chat is in sub-agent mode with the robots Scribe and Pixel.

#### Scenario: Open the right panel on the cards about a node

*Given* the Knowledge Graph app shows the story *Add Book To Cart* with the ++stage counts++ (1) (1) (0) (0)  
  *And* the cards about it are *Name whose cart it is*, given to no robot, and *Show the cart's total*, given to Scribe  
  *But* the ++right panel++ is closed  
*When* the Person opens the cards about *Add Book To Cart*  
*Then* the right panel opens, listing *Show the cart's total* under Scribe and *Name whose cart it is* under no robot  
  *But* it lists no card that is not about *Add Book To Cart*

#### Scenario: Show another node's cards in the open right panel

*Given* the ++right panel++ lists the cards about the story *Add Book To Cart*  
  *And* the Story UI shows the story *Remove Book From Cart* with the ++stage counts++ (0) (1) (0) (0), its one card *Ask before removing the last book* given to Pixel  
*When* the Person opens the cards about *Remove Book From Cart*  
*Then* the right panel lists *Ask before removing the last book* under Pixel in place of the cards about *Add Book To Cart*
