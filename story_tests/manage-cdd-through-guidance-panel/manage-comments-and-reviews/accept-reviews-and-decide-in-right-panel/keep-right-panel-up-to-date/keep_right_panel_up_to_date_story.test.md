---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Keep Right Panel Up To Date

### Domain terms

- ++right panel++ — the one column at the right of the page where the queued cards open (Open Reports In One Right Panel).
- ++stage counts++ — the number of cards about a node in each queue stage, in the node's top left corner (See Queue Stage Counts On Node).
- ++waiting decision++ — a question, a [human review] step or a [review summary] on a card that waits on the person (*WaitingDecision*).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "just stays up to date as the UIs" |
| Notify Panes Of Change | Observed: each open pane is told once when the Session's version moves, and reads again what it shows from CDD (`Session.after`) |
| Reconnect And Restart CDD | the guidance page reconnects when the cdd server restarts |
| `fail-loud-on-mcp` (cdd architecture) | a page whose call fails shows what failed rather than drawing old state as current |

In every scenario the ++right panel++ lists lens-chat's queued cards, and the Knowledge Graph app shows the story *Add Book To Cart*, whose one card *Name whose cart it is* is Scribe's with no step started, so its stage counts are (0) (1) (0) (0).

#### Scenario: Show a robot's step as it starts

*When* Scribe starts the step *Write the scenarios* of *Name whose cart it is*  
*Then* the right panel shows that step under way, without a reload  
  *And* *Add Book To Cart*'s ++stage counts++ become (0) (0) (1) (0)

#### Scenario: Take off a decision answered in the queue band

*Given* *Name whose cart it is* waits on its [human review] step *Do the scenarios read right?*  
*When* the Person accepts that review in the queue band  
*Then* the review leaves the right panel's ++waiting decisions++, without a reload

#### Scenario: Show a new comment card as it is queued

*When* the Person sends the comment *show the cart's total* on *Add Book To Cart* while lens-chat's queue is on  
*Then* the right panel lists the new card *Show the cart's total*, without a reload  
  *And* *Add Book To Cart*'s ++stage counts++ become (1) (1) (0) (0)

#### Scenario: Say the cdd server is not answering, and catch up when it is back

*Given* the cdd server has stopped answering  
*When* the right panel next reads the queue  
*Then* it says the cdd server is not answering, rather than showing the cards as current  
  *And* once the server answers again, it shows the queue as it stands then
