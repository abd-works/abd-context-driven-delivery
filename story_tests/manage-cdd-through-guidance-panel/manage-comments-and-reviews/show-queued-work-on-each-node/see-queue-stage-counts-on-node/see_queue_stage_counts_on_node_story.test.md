---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: See Queue Stage Counts On Node

### Domain terms

- ++card about a node++ — a card on the chat's prompt queue whose text names the node's path, such as a comment card.
- ++queue stage++ — how far a card has got: *triage*, a card given to no robot yet; *backlog*, given to a robot or kept by the lead, no step started; *in progress*, a step under way; *done*, marked done.
- ++stage counts++ — the number of cards about a node in each queue stage, drawn in the top left corner of the node as (triage) (backlog) (in progress) (done).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "progress of triage, backlog, in progress, done shows up as (number of items in stage) (#) (#) beside the node in the UI top left hand corner of the representation" |
| `tools/prompt_queue/prompt_queue.py` | Observed: a card has a robot (`Item.robot`), steps with a pointer (`Item.step_pointer`) and is done or not (`Item.is_done`), from which the four stages are read |

In every scenario the Knowledge Graph app shows the story *Add Book To Cart* (*sell-books/fill-cart/add-book-to-cart*) and lens-chat's prompt queue is on.

#### Scenario Outline: Show how many cards about a node stand in each stage

*Given* lens-chat's queue holds {triage} cards about *Add Book To Cart* given to no robot  
  *And* {backlog} given to Scribe with no step started  
  *And* {in progress} given to Scribe with a step under way  
  *And* {done} marked done  
*When* the Person looks at *Add Book To Cart*  
*Then* its top left corner shows the ++stage counts++ {counts}

#### Examples

| example | rationale | triage | backlog | in progress | done | counts |
| --- | --- | --- | --- | --- | --- | --- |
| work in every stage | A node with cards in each of the four stages | 1 | 2 | 1 | 3 | (1) (2) (1) (3) |
| only done work | A node whose cards are all done | 0 | 0 | 0 | 2 | (0) (0) (0) (2) |

#### Scenario: Show no counts on a node no card is about

*Given* no card on lens-chat's queue names *Add Book To Cart*  
*When* the Person looks at *Add Book To Cart*  
*Then* its top left corner shows no ++stage counts++

#### Scenario: Count a card about a node only on that node

*Given* lens-chat's queue holds one ++card about a node++ about the scenario *Add one book*, under *Add Book To Cart*, given to no robot  
*When* the Person looks at *Add Book To Cart* and at *Add one book*  
*Then* *Add one book* shows the stage counts (1) (0) (0) (0)  
  *But* *Add Book To Cart* shows no stage counts
