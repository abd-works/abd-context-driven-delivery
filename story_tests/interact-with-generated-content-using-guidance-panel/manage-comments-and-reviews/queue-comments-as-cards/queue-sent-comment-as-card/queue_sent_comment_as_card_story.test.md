---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Queue Sent Comment As Card

### Domain terms

- ++comment++ — what a person writes for the chat about anything a pane shows, carrying its ++node's details++ (Resolve Comment To Its Node).
- ++prompt queue++ — the chat's queue of cards, on or off (`tools/prompt_queue/prompt_queue.py` *Queue*, `is_on`).
- ++card++ — one item on the prompt queue, with its title, its text and its steps (*Item*).
- ++draft++ — text waiting in the chat's prompt box for the person to edit and send.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "chat picks it up, goes into our queue system"; "the card and the draft are effectively the same thing: if the queue is on we want a card, if it's off it's a draft" |
| Send Comments To Chat As Draft | Observed (2026-11-14): a sent comment lands in the prompt box of the chat that opened the page, with its file, lines and session (`file-comments.send`) |
| The queue band | Observed: a card's text naming a node's path as `id:<path>` is drawn as a link that opens the story explorer at that node |

In every scenario the Person has written the ++comment++ *name whose cart it is* on the story *Add Book To Cart* (*sell-books/fill-cart/add-book-to-cart*, Stories, story, story map, markdown), not sent yet, and lens-chat is the chat comments go to.

#### Scenario: Queue a sent comment as a card while the queue is on

*Given* lens-chat's ++prompt queue++ is on  
*When* the Person sends the comment  
*Then* lens-chat's prompt queue holds a new ++card++ whose text is *name whose cart it is* with its node's details and the node's path *id:sell-books/fill-cart/add-book-to-cart*  
  *And* the card is titled by what the comment asks  
  *And* the comment shows as sent  
  *But* lens-chat's prompt box holds no ++draft++ of it

#### Scenario: Put a sent comment in the prompt box as a draft while the queue is off

*Given* lens-chat's ++prompt queue++ is off  
*When* the Person sends the comment  
*Then* lens-chat's prompt box holds a ++draft++ of *name whose cart it is* with its node's details, as it does today  
  *And* the comment shows as sent  
  *But* lens-chat's prompt queue holds no new ++card++
