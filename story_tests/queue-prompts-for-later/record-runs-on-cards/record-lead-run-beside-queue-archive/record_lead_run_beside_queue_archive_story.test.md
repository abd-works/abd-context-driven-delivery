---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Record Lead Run Beside Queue Archive

### Behaviors

#### Scenario: A lead turn that worked a card is recorded

*Given* the lead's transcript holds a turn, started by the person's message, that marked a step of card ++Add the pause button++ done  
*When* the lead's turn ends and the queue mod records it  
*Then* the session's queue archive holds one run of kind lead on ++Add the pause button++, stopped as its turn ended, with its digest

#### Scenario: A lead turn the person interrupted is recorded as interrupted

*Given* the lead's turn worked card ++Add the pause button++ and the person interrupted it  
*When* the lead's turn ends and the queue mod records it  
*Then* the run is kept stopped interrupted, with an interrupted score the person gave

#### Scenario: A lead turn that worked no card records nothing

*Given* the lead's turn only answered the person's question and named no card  
*When* the lead's turn ends and the queue mod records it  
*Then* no run is added to the session's queue archive
