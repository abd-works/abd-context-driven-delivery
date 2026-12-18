## Story: Add Edit Delete And Move Practice Graph Node

### Domain terms

- ++story map++ — the Stories model the knowledge graph read from `.context/story-map.md`, each epic, sub-epic and story a node.
- ++node edit++ — one base edit on `ModelNode` (add under a parent, rename, move before a sibling, remove), which changes the node in the graph and its own lines in its file, and keeps the file as read.

> Evidence: every scenario here is Intended (`.sessions/graph-fixes/model-editing-strategy.md`, section 1). `epic.new_story`, `story.rename`, `story.move_before` and `story.remove` exist on the Stories node toolsets.

## Examples

### checkout map

| node | type | parent |
| --- | --- | --- |
| ++Sell Books++ | Epic | |
| ++Fill Cart++ | Sub-epic | Sell Books |
| ++Add Book To Cart++ | Story | Fill Cart |
| ++Remove Book From Cart++ | Story | Fill Cart |

### Behaviors

#### Scenario: A story is added under its sub-epic

*Given* the ++story map++ holds the epic ++Sell Books++ with the sub-epic ++Fill Cart++  
  *And* ++Fill Cart++ holds the story ++Add Book To Cart++  
*When* the Agent adds the story Empty Cart under ++Fill Cart++ through epic.new_story  
*Then* the ++story map++ holds Empty Cart after ++Add Book To Cart++ under ++Fill Cart++  
  *And* `.context/story-map.md` holds Empty Cart's heading under ++Fill Cart++'s heading, its other lines as they were

#### Scenario: A story is renamed

*Given* ++Fill Cart++ holds the story ++Add Book To Cart++  
*When* the Agent renames ++Add Book To Cart++ to Put Book In Cart through story.rename  
*Then* the ++story map++ holds Put Book In Cart under ++Fill Cart++  
  *And* `.context/story-map.md` holds Put Book In Cart on the line that held ++Add Book To Cart++

#### Scenario: A story is moved before its sibling

*Given* ++Fill Cart++ holds ++Add Book To Cart++ and then ++Remove Book From Cart++  
*When* the Agent moves ++Remove Book From Cart++ before ++Add Book To Cart++ through story.move_before  
*Then* ++Fill Cart++ holds ++Remove Book From Cart++ and then ++Add Book To Cart++  
  *And* `.context/story-map.md` holds the two stories' headings in that order

#### Scenario: A sub-epic is removed with the nodes under it

*Given* ++Fill Cart++ holds ++Add Book To Cart++ and ++Remove Book From Cart++  
*When* the Agent removes ++Fill Cart++ through epic.remove  
*Then* the ++story map++ holds ++Sell Books++ with no ++Fill Cart++  
  *And* the ++story map++ holds neither ++Add Book To Cart++ nor ++Remove Book From Cart++  
  *And* `.context/story-map.md` holds none of their lines

#### Scenario: A node of a type its parent cannot hold is refused

*Given* the ++story map++ holds the story ++Add Book To Cart++  
*When* the Agent adds an epic under ++Add Book To Cart++  
*Then* the Agent receives a refusal saying a story holds no epic  
  *And* `.context/story-map.md` holds the same lines it held before

#### Scenario: A node named as its sibling is refused

*Given* ++Fill Cart++ holds the story ++Add Book To Cart++  
*When* the Agent adds a second story named Add Book To Cart under ++Fill Cart++ through epic.new_story  
*Then* the Agent receives a refusal saying ++Fill Cart++ already holds Add Book To Cart  
  *And* `.context/story-map.md` holds the same lines it held before

#### Scenario Outline: A node given the path another node holds is refused

*Given* <held> stands at the path <edit> would give <node>  
*When* the Agent makes <edit> through <tool>  
*Then* the Agent receives a refusal naming <held>, before any line is written  
  *And* the change log is given no change for <edit>, so nothing waits on it or replays it

##### Examples

| example | edit | tool | node | held |
| --- | --- | --- | --- | --- |
| scenario renamed | a rename to Open a board | scenario.rename | the scenario Shut a board | the scenario Open a board of the same story |
| sub-epic moved | a move under the epic Show Boards | epic.move_under | the sub-epic Keep Boards > List Boards | the story Show Boards > List Boards |
| column renamed | a rename to total | scenario.rename_column | the column copies of an Examples table | the column total of the same table |
| concept renamed | a rename to Holding the Lines | ooad-class.rename_concept | the concept Emptying of the class Tray | the concept Holding the Lines of the same class |
| class moved | a move to the module desk | ooad-class.move_to | the class shop > Shelf | the class desk > Shelf another file of desk declares |
| UX map renamed | a rename to Shipping | ux-map.rename | the UX map ordering | the UX map shipping |
| spec renamed | a rename to Cart | spec.rename | the spec shelf spec | the spec cart |
| spec moved | a move to the file shop/ui/basket_spec.py | spec.move_to | the spec shelf spec | the spec basket spec of shop/basket.spec.ts |
| scenarios moved | a move into the scenarios file of Open Boards | story.move_scenarios_to | the story Close Any Board in its own scenarios file | the story Close Any Board the scenarios file of Open Boards heads already |
| story tests moved | a move of the story tests left under keep-boards to the epic's folder | epic.move_story_tests | the story test of Close Any Board left under keep-boards | the story test of Close Any Board under show-boards, with other text |

#### Scenario Outline: An edit answers its node at the path the graph holds it at

*Given* <node> stands at <path> in the knowledge graph  
*When* the Agent makes <edit> through <tool>  
*Then* the Agent's answer names <node> at <path>, as the next tool names it  
  *And* the answer names each node it holds under <node> at the path the graph holds that node at

##### Examples

| example | edit | tool | node | path |
| --- | --- | --- | --- | --- |
| member added | an operation close added to Ledger | ooad-class.new_member | the class Ledger of the module shop | shop/ledger |
| step added | a When step added to Open a board | scenario.new_step | the scenario Open a board of the story Open Any Board | show-boards/open-boards/open-any-board/open-a-board |

#### Scenario: Each node a batch made is answered at the path the graph holds it at once the batch is done

*Given* the first step of the scenario Open a board stands at show-boards/open-boards/open-any-board/open-a-board/step-1  
*When* the Agent chains two And lines onto that step in one graph.batch through step.new_continuation  
*Then* the batch answers the first line it made at show-boards/open-boards/open-any-board/open-a-board/step-1/step-1  
  *And* the batch answers the second line it made at show-boards/open-boards/open-any-board/open-a-board/step-1/step-2  
  *And* the batch's answer, the step the lines were chained onto, names each line under it by the id and the path the graph holds that line at

#### Scenario: Each node under a node a batch made is answered at the path the graph holds it at once the batch is done

*Given* the story Close Any Board holds the scenario Close a board, with the steps the Person closes the board and the list of boards shows, in a scenarios file of its own  
*When* the Agent moves the scenarios of Close Any Board into the scenarios file of Open Boards and renames the first step of Close a board, in one graph.batch through story.move_scenarios_to and step.rename  
*Then* the batch answers the scenario it made, Close a board, at show-boards/open-boards/close-any-board/close-a-board  
  *And* it answers the two steps under Close a board at show-boards/open-boards/close-any-board/close-a-board/step-1 and show-boards/open-boards/close-any-board/close-a-board/step-2, the renamed one among them

#### Scenario: A node moved under the top of the map is refused, saying where to drop it

*Given* the ++story map++ holds the epic ++Sell Books++ with the sub-epic ++Fill Cart++  
*When* the Agent moves ++Fill Cart++ under the Story Map, the top of the map, through epic.move_under  
*Then* the Agent receives a refusal saying the Story Map is the top of the map, not an epic, and to drop ++Fill Cart++ on an epic  
  *And* `.context/story-map.md` holds the same lines it held before

#### Scenario: A batch of ten edits answers the Agent each node without the rules it runs

*Given* the scenario Open a board of the story Open Any Board holds three steps, each running every rule of its kind  
*When* the Agent renames those steps ten times in one graph.batch through step.rename  
*Then* the Agent's answer names, for each of the ten edits, the step it made or changed by its id, path and file, and the scenario it sits under  
  *And* the answer names no rule a step runs that found nothing on it, the Agent asking graph.return_nodes for them  
  *And* the whole answer holds fewer than 10,000 characters, where each edit took about 3,000 before  
  *And* the Knowledge Graph, sending the same batch, is answered each step's tree entry with the rules it runs, as its tree draws it

#### Scenario: A scenario added on its own is given its steps once its files are read again

*Given* the Agent added the scenario Close the board to the story Open Any Board through story.new_scenario, so its scenarios file holds its heading with no steps and its story test holds it with nothing in it  
*When* the graph reads the scenarios file and the story test again  
  *And* the Agent adds a Given to Close the board through scenario.new_step, naming it by its scenarios file  
*Then* the scenarios file holds that Given under the heading of Close the board

#### Scenario: A scenario added again under a name its story holds is refused before anything is written

*Given* the scenarios file of the story Open Any Board holds the scenario Close the board with no steps, its story test holds it with nothing in it, and the graph has read both again  
*When* the Agent adds a scenario named Close the board to Open Any Board through story.new_scenario  
*Then* the Agent receives a refusal saying Open Any Board already holds Close the board  
  *And* the scenarios file holds the heading of Close the board once

#### Scenario: A class added after a card whose class code declares is declared in that code too

*Given* the model card of the module shop holds the class Ledger, which shop/ledger.py declares, its model written in markdown and python  
*When* the Agent adds the class Receipt after Ledger on that card through ooad-class.new_class_after  
*Then* the model card holds Receipt's card just after Ledger's  
  *And* shop/receipt.py, a file of its own in the folder of shop/ledger.py, declares Receipt, its description as its doc comment, and shop/ledger.py stays as it was  
  *And* the Agent is answered Receipt at shop/receipt, the one path the graph holds it at

#### Scenario: A step added after a step of its own type is written as an And of that step

*Given* the scenario Open a board of the story Open Any Board ends with the Then saying the board opens  
*When* the Agent adds a Then saying the board shows its tickets to Open a board through scenario.new_step  
*Then* the scenarios file holds the board shows its tickets as an And line under the board opens  
  *And* the story test of Open Any Board writes it as an And after the board opens  
  *And* the knowledge graph holds it at show-boards/open-boards/open-any-board/open-a-board/step-3/step-1, chained onto the board opens, as step.new_continuation places it

#### Scenario: A parameter a batch adds to an operation it made is answered at the path the graph holds it at

*Given* the class Ledger of the module shop stands at shop/ledger, declared in shop/ledger.py with its card in the model of shop  
*When* the Agent adds the operation close to Ledger, the parameter at to close, then edits Ledger's description in shop/ledger.py, in one graph.batch through ooad-class.new_member, ooad-class.new_parameter and ooad-class.edit_description  
*Then* the batch answers the parameter at by the id the graph holds it at once the batch is done and at shop/ledger/close/at, its operation's path then its name, though the last edit read shop/ledger.py again

#### Scenario: A node an edit added that the graph holds at no path is told with its path and file, never answered with an empty id

*Given* the first step of the scenario Open a board stands at show-boards/open-boards/open-any-board/open-a-board/step-1  
*When* the Agent chains an And line onto that step through step.new_continuation, and the graph holds no node at the path the line is given under the step  
*Then* the Agent's answer, which is no failure, tells that the line was kept at its change-log position, and that the graph holds no node at show-boards/open-boards/open-any-board/open-a-board/step-1/step-1 in the scenarios file of Open Boards

#### Scenario: A batch whose last kept edit added a node the graph holds at no path answers every edit it made

*Given* the first step of the scenario Open a board stands at show-boards/open-boards/open-any-board/open-a-board/step-1  
*When* the Agent, in one graph.batch, renames that step through step.rename, chains an And line onto it through step.new_continuation, which the graph holds at no path under the step, then renames a step no scenario holds  
*Then* the batch answers the rename and the And line by the change-log positions they were kept at, and the third edit by its failure  
  *And* its answer tells that the graph holds no node at show-boards/open-boards/open-any-board/open-a-board/step-1/step-1 in the scenarios file of Open Boards

#### Scenario: A scenario moved to another story whose story test already holds it there waits for nothing

*Given* the Agent moved the scenario Open a board of the story Open Any Board under the story Close Any Board through scenario.move_under, and the shared story test of Open Boards waits for that move  
  *And* someone moved it there by hand, so the shared story test names Close Any Board in the call that declares Open a board  
*When* the Agent synchs the formats through graph.synch  
*Then* the shared story test waits for nothing, as the hand left it, and no format is told it could not write the move

#### Scenario: A scenario moved to another story of its sub-epic moves in its shared and browser story tests

*Given* the shared story test of Open Boards declares Open a board under Open Any Board and Close a board under Close Any Board, and its browser story test describes each scenario inside its story's describe  
*When* the Agent moves Open a board under Close Any Board through scenario.move_under  
*Then* the shared story test names Close Any Board in the call that declares Open a board, its block after Close a board's  
  *And* the browser story test holds Open a board's describe inside Close Any Board's, after Close a board's  
  *And* no format waits for the move

#### Scenario: A scenario moved to a story named with an apostrophe goes into the describe of that story in the browser story test

*Given* the shared story test of Open Boards declares Open a board under Open Any Board and Close a board under Close Someone's Board, and its browser story test describes Close Someone's Board with the apostrophe escaped  
*When* the Agent moves Open a board under Close Someone's Board through scenario.move_under  
*Then* the browser story test holds one describe of Close Someone's Board, with Open a board's describe inside it after Close a board's  
  *And* no format waits for the move

#### Scenario: A scenario moved before one its browser story test does not write goes before the next one it writes

*Given* the story Close Any Board holds the scenarios Close a board, Shut a board and Lock a board, and the browser story test of Open Boards describes Close a board and Lock a board inside Close Any Board's describe, but not Shut a board  
*When* the Agent moves Open a board just before Shut a board through scenario.move_before  
*Then* the browser story test holds Open a board's describe inside Close Any Board's, after Close a board's and before Lock a board's

#### Scenario: A constructor added on the card of a class whose code reads its fields through read-only properties sets the field behind each property

*Given* the model card of the module shop holds the class Ledger, whose code in shop/ledger.py reads owner and note through read-only properties, each answering its private field  
*When* the Agent adds the constructor Ledger(owner: str, note: str = "") on Ledger's card through ooad-class.new_member  
*Then* shop/ledger.py declares the constructor with note's default as the card writes it, setting the private fields _owner and _note  
  *And* a Ledger made from that code with the owner Pat alone answers Pat as its owner and an empty note

#### Scenario: A constructor added on the card of a class whose read-only property answers a field of another name sets that field

*Given* the model card of the module shop holds the class Ledger, whose code in shop/ledger.py reads owner through a read-only property answering the private field _held_by  
*When* the Agent adds the constructor Ledger(owner: str) on Ledger's card through ooad-class.new_member  
*Then* the constructor in shop/ledger.py sets the private field _held_by to owner  
  *And* a Ledger made from that code with the owner Pat answers Pat as its owner

#### Scenario: A constructor added on the card of a class whose read-only property answers no one field is refused, naming the property

*Given* the model card of the module shop holds the class Ledger, whose code in shop/ledger.py reads label through a read-only property that joins the private fields _owner and _note  
*When* the Agent adds the constructor Ledger(label: str) on Ledger's card through ooad-class.new_member  
*Then* the Agent receives a refusal naming Ledger's read-only property label, which answers no one field the constructor could set  
  *And* shop/ledger.py holds the same lines it held before

#### Scenario: A constructor added on the card of a class sets the field behind a read-only property the class it extends declares

*Given* the model card of the module shop holds the classes Record and Ledger, and Ledger's code in shop/ledger.py extends Record, whose owner is a read-only property answering the private field _owner  
*When* the Agent adds the constructor Ledger(owner: str) on Ledger's card through ooad-class.new_member  
*Then* Ledger's constructor in shop/ledger.py sets the private field _owner to owner  
  *And* a Ledger made from that code with the owner Pat answers Pat as its owner

#### Scenario: A constructor added on the card of a TypeScript class writes each parameter's default

*Given* the model card of the module shop holds the class Ledger, whose code in shop/ledger.ts declares the fields owner and note  
*When* the Agent adds the constructor Ledger(owner: string, note: string = "") on Ledger's card through ooad-class.new_member  
*Then* shop/ledger.ts declares the constructor with note's default as the card writes it

#### Scenario: A constructor added on the card of a JavaScript class writes each parameter's default

*Given* the model card of the module shop holds the class Ledger, whose code in shop/ledger.js declares the fields owner and note  
*When* the Agent adds the constructor Ledger(owner, note = "") on Ledger's card through ooad-class.new_member  
*Then* shop/ledger.js declares the constructor with note's default as the card writes it

#### Scenario: A sub-epic is added under the epic chosen when another epic holds an empty sub-epic of its name

*Given* the ++story map++ holds the epic ++Sell Books++ with the sub-epic ++Fill Cart++, and the epic Ship Books below it  
  *And* the Agent added the sub-epic Pack Books under ++Sell Books++ through epic.new_epic, holding no story yet  
*When* the Agent adds the sub-epic Pack Books under Ship Books through epic.new_epic  
*Then* the ++story map++ holds a sub-epic Pack Books under Ship Books and one under ++Sell Books++, each at its own path  
  *And* `.context/story-map.md` holds the new Pack Books heading under Ship Books's heading, its other lines as they were
