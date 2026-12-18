---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Incorporate Node Edit Into Every Format

### Behaviors

#### Scenario: A scenario moved to a story of another sub-epic takes its story test code with it

*Given* a scenario of *Open Any Board* is written in its sub-epic's shared story file and in its browser story test  
*When* the **Person** moves the scenario under *Close Any Board*, a story of another sub-epic  
*Then* the shared story file and the browser story test of *Close Any Board* hold the scenario's code  
  *And* those of *Open Any Board* hold it no more, and no format waits on the move

#### Scenario: A format that holds no place of the node writes nothing and says so

*Given* the story *Open Any Board* has a Python story test and no TypeScript one, with both formats chosen  
*When* the **Person** renames its scenario *Open a board* to *Open one board*  
*Then* the Python story test names *Open one board*  
  *And* the answer says nothing was written in TypeScript, and no failure is told

#### Scenario: A class moved to another module is drawn again in each drawing that shows it

*Given* the drawing of the module *shop* shows the class *Ledger*  
*When* the **Agent** moves *Ledger* to the module *desk*  
*Then* the drawing of *shop* no longer shows *Ledger*, and the drawing of *desk* shows it

#### Scenario: A line a move cannot make right is left to fix

*Given* a spec imports *Ledger* from `shop.ledger` and patches `shop.ledger.Ledger.record`  
*When* the **Agent** moves *Ledger* to the module *desk*  
*Then* the spec imports *Ledger* from `desk.ledger`  
  *And* the patch line is left to fix in the change log, naming the spec and its line, and the guidance panel's error icon shows it

#### Scenario: A story test block that joins no story on the map draws nothing and is left to fix

*Given* the story map holds *Nest Backlog Items* under *Manage Backlog*, and the browser story test of *Maintain Tickets* still writes it  
*When* the **Knowledge Graph** reads that browser story test  
*Then* *Maintain Tickets* shows no story *Nest Backlog Items*  
  *And* the block is left to fix, naming the file and its line, on the guidance panel's error icon

#### Scenario: An agent's synch fixes each line left to fix and runs the touched specs

*Given* the change log keeps the patch line of a spec left to fix after *Ledger* moved to *desk*  
*When* the **Agent** follows the synch instruction  
*Then* the spec patches `desk.ledger.Ledger.record`, its specs are run and reported, and nothing is left to fix
