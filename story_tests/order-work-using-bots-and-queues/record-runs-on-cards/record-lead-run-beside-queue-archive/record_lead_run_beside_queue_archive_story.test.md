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

#### Scenario: A lead turn that worked its card without a queue call is recorded on that card

*Given* the lead has card ++Add the pause button++ under way, and its turn changed files without calling a queue tool  
*When* the lead's turn ends and the queue mod records it  
*Then* the session's queue archive holds one run of kind lead on ++Add the pause button++

#### Scenario: A lead turn recorded before its last lines were written is recorded again whole at the next turn end

*Given* the lead's turn on ++Add the pause button++ was recorded before its last answer was written to its transcript  
*When* the lead's next turn on the card ends and the queue mod records it  
*Then* the turn before is kept once, with its last answer as its final report and stopped as its turn ended, and the next turn is kept after it

#### Scenario: A lead run is numbered as the converter numbers it

*Given* the lead's transcript holds a turn the person asked, then a turn on ++Add the pause button++ started by the person's message whose entry names a tool answer it does not carry  
*When* the lead's turn ends and the queue mod records it  
*Then* the run's id is the one the converter gives the same run, reading the whole transcript

#### Scenario: Only one recording at a time reads the lead's transcript

*Given* recording a lead turn on ++Add the pause button++ is reading the lead's transcript for the first time in the session  
*When* another lead turn ends and the queue mod records it  
*Then* the second recording reads nothing and records nothing, and the next turn end records the turn it left

#### Scenario: A run is recorded while the session's run file is being read

*Given* a reader of the session's queue archive is reading its runs, with Bolt's run on ++Add the pause button++ among them  
*When* Bolt's run is recorded again  
*Then* the recording is kept without waiting for the reader, and the reader reads the runs as they were when it began
