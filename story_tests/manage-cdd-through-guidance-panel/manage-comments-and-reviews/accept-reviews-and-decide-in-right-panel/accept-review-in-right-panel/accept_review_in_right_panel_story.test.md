---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Accept Review In Right Panel

### Domain terms

- ++right panel++ — the one column at the right of the page where the queued cards open (Open Reports In One Right Panel).
- ++human review step++ — a card's step whose text starts with [human review]: the person's, which only the person's tick marks done (Stop At Human Step).
- ++review summary++ — a reviewer's [review summary] step on a card that is done, waiting among the decisions for the person's tick.
- ++waiting decision++ — a question, a human review step or a review summary on a card that waits on the person (*WaitingDecision*).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-11, card 3cc47c7d0ff3 | "limited to accepting reviews and making decisions" |
| Stop At Human Step | Observed (2026-12-08): only the person's tick from the band marks a [human review] step done (`item-step.review_done`, *HumanStepIsThePersons*) |
| `tools/prompt_queue/prompt_queue.py` | Observed: a decision no longer waiting refuses an answer (*DecisionNotWaiting*) |

In every scenario the ++right panel++ lists lens-chat's queued cards, Scribe's card *Name whose cart it is* among them.

#### Scenario: Accept a human review step

*Given* *Name whose cart it is* waits on its ++human review step++ *Do the scenarios read right?*  
*When* the Person accepts that review  
*Then* the step is marked done on the card  
  *And* the review leaves the ++waiting decisions++ in the right panel and in the queue band  
  *And* Scribe goes on to the card's next step

#### Scenario: Accept a review summary

*Given* *Name whose cart it is* is done  
  *And* it has the ++review summary++ *The scenarios cover every story*, waiting on the person  
*When* the Person accepts that review summary  
*Then* it leaves the ++waiting decisions++ in the right panel and in the queue band  
  *But* the card stays done, and no robot is started

#### Scenario: Refuse a review already accepted in the queue band

*Given* the right panel shows the ++human review step++ *Do the scenarios read right?* of *Name whose cart it is* waiting  
  *But* the Person has since accepted it in the queue band  
*When* the Person accepts that review in the right panel  
*Then* the right panel says the review is no longer waiting  
  *And* it shows the step as done  
  *But* the step is not marked done a second time
