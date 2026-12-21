---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: List Queued Cards By Robot In Right Panel

### Domain terms

- ++right panel++ — the one column at the right of the page where reports and the queued cards open (Open Reports In One Right Panel).
- ++card++ — one item on the chat's prompt queue, with its title, its steps and its robot (`tools/prompt_queue/prompt_queue.py` *Item*).
- ++robot++ — a sub-agent the lead chat starts on its own cards (*Bot*).
- ++waiting decision++ — a question, a [human review] step or a [review summary] on a card that waits on the person (*WaitingDecision*).
- ++queue page++ — the chat's queue drawn as one HTML page (`/display-queue`, *QueuePage*).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "shows list of items queued by bot if bots, similar / identical to the html report, but it's a real UI; limited to accepting reviews and making decisions, no bot management or items management" |
| `tools/prompt_queue/queue_page.py`, `queue_page.html` | Observed: the queue page draws each robot with its cards, each card with its steps, and the decisions waiting on the person; its buttons copy the tool call they stand for |

#### Scenario: List the queued cards under their robots

*Given* lens-chat is in sub-agent mode  
  *And* its ++robot++ Scribe has the card *Name whose cart it is*, its step *Write the scenarios* under way and its step *[human review] Do the scenarios read right?* waiting on the person  
  *And* its robot Pixel has the card *Ask before removing the last book*, no step started  
*When* the Person opens lens-chat's queued cards in the ++right panel++  
*Then* the right panel lists *Name whose cart it is* under Scribe, with its two steps and the ++waiting decision++ *Do the scenarios read right?*  
  *And* it lists *Ask before removing the last book* under Pixel  
  *But* it offers no way to add, move, remove or reassign a card, or to change a robot

#### Scenario: List the queued cards as one list while sub-agent mode is off

*Given* lens-chat is not in sub-agent mode  
  *And* its queue holds the cards *Name whose cart it is* and *Show the cart's total*, in that order  
*When* the Person opens lens-chat's queued cards in the ++right panel++  
*Then* the right panel lists *Name whose cart it is* then *Show the cart's total* as one list, under no robot

#### Scenario: Say the queue is empty

*Given* lens-chat's queue holds no card that is not done  
*When* the Person opens lens-chat's queued cards in the ++right panel++  
*Then* the right panel says lens-chat has no cards waiting
