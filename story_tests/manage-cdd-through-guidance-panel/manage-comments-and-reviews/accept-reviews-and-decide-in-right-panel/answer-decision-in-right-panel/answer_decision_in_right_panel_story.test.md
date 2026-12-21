---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Answer Decision In Right Panel

### Domain terms

- ++right panel++ — the one column at the right of the page where the queued cards open (Open Reports In One Right Panel).
- ++waiting decision++ — a question, a [human review] step or a [review summary] on a card that waits on the person (*WaitingDecision*).
- ++answer++ — the person's words to a waiting decision, kept on the card with its date (*PersonsAnswer*).
- ++sent back card++ — the card an answer to a review opens when it is not an approval, starting [sent back], for the robot to do the further work (`Item.sent_back`).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "limited to accepting reviews and making decisions" |
| `tools/prompt_queue/hooks/queue/prompt-queue.ts`, `sendAnswer` | Observed: the band keeps the answer on the card with its date and takes it off the waiting decisions; an approval ticks the review step and any other answer sends the card back; the answer goes straight to the sub-agent of the card's robot, or to the lead when the robot has none |
| `tools/prompt_queue/prompt_queue.py` | Observed: an answer of only spaces is refused (*AnswerEmpty*) |

In every scenario the ++right panel++ lists lens-chat's queued cards, Scribe's card *Name whose cart it is* among them.

#### Scenario: Answer a question waiting on the person

*Given* *Name whose cart it is* asks the person *Is the cart's owner the signed-in customer or a guest?*  
  *And* Scribe's sub-agent is running  
*When* the Person answers *the signed-in customer; a guest has no cart*  
*Then* the card keeps that ++answer++ with today's date  
  *And* the question leaves the ++waiting decisions++ in the right panel and in the queue band  
  *And* Scribe's sub-agent is sent the answer

#### Scenario: Send a review back for further work

*Given* *Name whose cart it is* waits on its [human review] step *Do the scenarios read right?*  
*When* the Person answers *add a scenario for a guest's cart*  
*Then* the review leaves the ++waiting decisions++  
  *And* the queue holds a ++sent back card++ for Scribe, holding *add a scenario for a guest's cart*  
  *But* the review step is not marked done

#### Scenario: Send the answer to the lead when the card's robot has no sub-agent

*Given* *Name whose cart it is* asks the person *Is the cart's owner the signed-in customer or a guest?*  
  *But* Scribe has no sub-agent running  
*When* the Person answers *the signed-in customer; a guest has no cart*  
*Then* the card keeps that ++answer++ with today's date  
  *And* lens-chat, the lead, is sent the answer to act on

#### Scenario: Refuse an empty answer

*Given* *Name whose cart it is* asks the person *Is the cart's owner the signed-in customer or a guest?*  
*When* the Person answers with nothing but spaces  
*Then* the right panel says an answer needs words  
  *And* the question stays among the ++waiting decisions++  
  *But* nothing is sent to Scribe or the lead
