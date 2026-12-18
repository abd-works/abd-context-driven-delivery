---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Incorporate Node Edit Into Every Format

### Behaviors

#### Scenario: A scenario moved to a story of another sub-epic takes its story test code with it

*Given* a scenario of *Open Any Board* is written in its sub-epic's shared story file  
*When* the **Person** moves the scenario under *Close Any Board*, a story of another sub-epic  
*Then* the shared story file of *Close Any Board* holds the scenario's code  
  *And* that of *Open Any Board* holds it no more, and no format waits on the move

#### Scenario: A scenario moved to a story of another sub-epic takes its browser story test code with it

*Given* a scenario of *Activate Ticket* is written in its sub-epic's browser story test, and *Open Ticket* of another sub-epic has none  
*When* the **Person** moves the scenario under *Open Ticket*  
*Then* a browser story test of *Open Ticket* in its own folder holds the scenario's test, with the imports of the one it came from  
  *And* the browser story test of *Activate Ticket*'s sub-epic holds it no more, and no format waits on the move

#### Scenario: A format that holds no place of the node writes nothing and says so

*Given* the story *Open Any Board* has a Python story test and no TypeScript one, with both formats chosen  
*When* the **Person** moves its scenario *Open a board* under *Close Any Board*  
*Then* the Python story test of *Close Any Board* writes the scenario  
  *And* nothing was written in TypeScript, and no failure is told

#### Scenario: A class moved to another module is drawn again in each drawing that shows it

*Given* the drawing of the module *shop* shows the class *Ledger*  
*When* the **Agent** moves *Ledger* to the module *desk*  
*Then* the drawing of *shop* no longer shows *Ledger*, and the drawing of *desk* shows it

#### Scenario: A line a move cannot make right is left to fix

*Given* a spec imports *Ledger* from `shop.ledger` and patches `shop.ledger.Ledger.record`  
*When* the **Agent** moves *Ledger* to the module *desk*  
*Then* the spec imports *Ledger* from `desk.ledger`  
  *And* the patch line is left to fix in the change log, naming the spec and its line

#### Scenario: A story test block that joins no story on the map draws nothing and is left to fix

*Given* the story map holds *Nest Backlog Items* under *Manage Backlog*, and the browser story test of *Maintain Tickets* still writes it  
*When* the **Knowledge Graph** reads that browser story test  
*Then* *Maintain Tickets* shows no story *Nest Backlog Items*  
  *And* the block is left to fix, naming the file and its line, on the guidance panel's error icon

#### Scenario: An agent's synch fixes each line left to fix and runs the touched specs

*Given* the change log keeps the patch line of a spec left to fix after *Ledger* moved to *desk*  
*When* the **Agent** follows the synch instruction  
*Then* the spec patches `desk.ledger.Ledger.record`, its specs are run and reported, and nothing is left to fix
