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

#### Scenario: A lead run and a robot run recorded at the same moment are both kept

*Given* the session's queue archive holds runs, and Bolt's run and the lead's turn on ++Add the pause button++ end at the same moment  
*When* the queue mod records Bolt's run and the lead's turn at once  
*Then* the session's queue archive holds Bolt's run, the lead's run and every run it held before, each line whole

#### Scenario: A lead turn after a cdd server restart reads on from the last recording

*Given* the lead's turn on ++Add the pause button++ was recorded, and the cdd server then restarted  
*When* the lead's next turn on the card ends and the queue mod records it  
*Then* the run is read from where the last recording stopped, kept in the session's folder, and numbered after the run before it

#### Scenario: A lead turn ends without waiting for its run to be recorded

*Given* recording the lead's turn on ++Add the pause button++ is still reading its transcript  
*When* the lead's turn ends  
*Then* the queue band reads the queue again at once, before the recording ends
