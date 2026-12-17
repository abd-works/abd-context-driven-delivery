---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Read Saved Story Map From Current Graph

### Behaviors

#### Scenario: The story map shown after an edit holds what the edit saved

*Given* the session's story map holds the stories Add Book and Remove Book under Fill Cart  
  *And* the story map has been shown once, so the session's graph holds it  
*When* the Agent renames the story Add Book to Add One Book  
*Then* the story map shown next holds the stories Add One Book and Remove Book  
  *And* the story map file names the story Add One Book

#### Scenario: A story map changed by hand since it was last shown is shown as it is now

*Given* the session's story map was shown holding the stories Add Book and Remove Book  
  *And* a person has since renamed Remove Book to Return Book in the story map file by hand  
*When* the story map is shown again  
*Then* the story map shown holds the stories Add Book and Return Book

#### Scenario: A story map changed since the graph was saved is shown as it is now after a restart

*Given* the session's graph was saved holding the stories Add Book and Remove Book  
  *And* the story map file was changed to name Add One Book in place of Add Book while no cdd server ran  
*When* a cdd server started on the checkout shows the story map  
*Then* the story map shown holds the stories Add One Book and Remove Book

#### Scenario: With no graph saved the story map is read from its file

*Given* the session's story map holds the stories Add Book and Remove Book  
  *And* no graph is saved for the checkout  
*When* a cdd server started on the checkout shows the story map  
*Then* the story map shown holds the stories Add Book and Remove Book  
  *And* the session's log says nothing of the graph being opened again, since no save was dropped

#### Scenario Outline: A saved graph that cannot be used is read again from the files and the session's log says why

*Given* the session's graph was saved holding the stories Add Book and Remove Book  
  *And* the saved graph file is {saved graph}  
*When* a cdd server started on the checkout shows the story map  
*Then* the story map shown holds the stories Add Book and Remove Book  
  *And* the session's log says the graph was opened again because the saved graph {reason}

##### Examples

| example | rationale | saved graph | reason |
| --- | --- | --- | --- |
| cut short | A save cut off part way, which no JSON reader parses | cut short part way through | cannot be read |
| older shape | A save older code wrote, which this code no longer reads | in shape 3, written by older code | is in shape 3 |
