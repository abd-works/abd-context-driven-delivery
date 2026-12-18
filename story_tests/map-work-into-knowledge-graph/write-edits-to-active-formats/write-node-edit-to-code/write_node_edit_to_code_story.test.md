## Story: Write Node Edit To Code

### Domain terms

- ++[Persistent Node](../../../../harness/graph/.context/change-log-persistence-model.md#persistentnode--modelnode)++ — the base node every practice's node class extends; each base edit keeps its change in the log, saves the node in the graph's JSON, and writes its own lines in every active format
- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite)++ — a change a node could not write in one format: the change, the format, the file and the error

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario Outline: Each practice writes its node's edit on the node's own lines in its code file

*Given* the code format is active for the {practice} practice  
  *And* `{file}` holds the {node} on its own lines

```realization
// the code format is active
graph.active_formats = ["code"]
```

*When* the **Agent** renames the {node} through its node tool

```realization
node.persist(change)
  -> node.write_in("code", change)
    -> NodeLines.write_over(lines)
    -> log.passed("code", change.position)
```

*Then* `{file}` holds the new name on the {node}'s own lines  
  *And* every other line of `{file}` is as it was  
  *And* the code format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | file |
|----------|------|------|
| Stories | story *Add Book* | `story_tests/sell-books/fill-cart/add-book/add_book_story.test.py` |
| Clean Engineering | class *ChangeLog* | `harness/graph/change_log.py` |
| UX | screen *Story Map* | `cdd_guidance/practices/stories/client/story_editor/story-map/story-map-views.tsx` |
| BDD | spec *change log* | `harness/graph/change_log_spec.py` |

#### Scenario Outline: A story test in TypeScript writes its node's edit by rendering the block that holds it through the TypeScript adapter

*Given* the typescript format is active for the story tests of the Stories practice  
  *And* `story_tests/sell-books/fill-cart/add-book/add_book_story.test.ts` holds the story *Add Book* and its scenarios *Add one book* and *Add two books*, a blank line between them, beside the scenarios file that names them

```realization
node.persist(change)
  -> StoryNode.code_edit_written("typescript", change)
    -> StoryNode.rendered_in_code(path, "typescript", operation, arguments)
      -> OpenedStoryMap.code_places_of(path, "typescript")
      -> PersistentNode._span_rendered("typescript", place, operation, arguments)
        -> BraceStory.span_edited(read, operation, arguments)
        -> StoryTestBlock.rendered_over(before, after)
```

*When* the **Agent** {edit} the {node} through its node tool  
*Then* the story test holds {result}  
  *And* every other line of the story test is as it was  
  *And* the typescript format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| edit | node | result |
|------|------|--------|
| renames to *Add Title* | story *Add Book* | `Story: Add Title` on its doc comment and `story('Add Title', () => {` in place of its call |
| changes to the actor *Buyer* | story *Add Book* | `Actor: Buyer` on its doc comment |
| renames to *Add a book* | scenario *Add one book* | `scenario('Add a book', ({ when, then }) => {` in place of its call, its callback kept |
| adds the scenario *Add no book* to | story *Add Book* | `scenario('Add no book', ({ given, when, then }) => {` and its closing after its last scenario, a blank line above |
| moves before the scenario *Add one book* | scenario *Add two books* | the block of *Add two books* above the block of *Add one book*, every line of each as it was and the blank line between them kept |

#### Scenario Outline: A class's member edit is written into its code by rendering the class through the code format's adapter

*Given* the markdown format is active for the Clean Engineering practice's model, and {language} for its code  
  *And* `{code}` declares the class *ChangeLog* with its {member} `{declaration}`, and `harness/graph/.context/change-log-persistence-model.md` holds its card

*When* the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool, naming it by its card

```realization
node.persist(change)
  -> node.rendered(operation, member)  // the card, markdown
  -> node.write_in("{language}", change)
    -> CodeClass.span_lines(texts, place) -> CodeClass.span_read(lines, adapter) -> CodeClass.span_render(read)
    -> OoadClass.span_edited(read, operation, arguments)
    -> NodeLines.rendered_over(before, after)
    -> log.passed("{language}", change.position)
```

*Then* `{code}` holds {result}, every other line as it was, as the {language} format's adapter renders the edited class  
  *And* the knowledge graph holds the class's members as a read of the files does now  
  *And* the {language} format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| language | code | edit | member | declaration | result |
|----------|------|------|--------|-------------|--------|
| python | `harness/graph/change_log.py` | takes off | operation | `append(change: NodeChange): NodeChange` | no method `append` |
| python | `harness/graph/change_log.py` | renames to `add` | operation | `append(change: NodeChange): NodeChange` | `def add(self, change: NodeChange) -> NodeChange:` in place of `def append(...)` |
| typescript | `harness/graph/change-log.ts` | takes off | operation | `append(change: NodeChange): NodeChange` | no method `append` |
| typescript | `harness/graph/change-log.ts` | renames to `add` | operation | `append(change: NodeChange): NodeChange` | `add(change: NodeChange): NodeChange {` in place of `append(...) {` |

#### Scenario Outline: A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter

*Given* the python format is active for the BDD practice's behavior  
  *And* `harness/graph/change_log_spec.py` holds the describe *the change log a graph keeps its edits in* with its contexts *that an edit is appended* and *that an edit is withdrawn*

*When* the **Agent** {edit} the {block} through its node tool

```realization
node.persist(change)
  -> node.rendered(operation, arguments)  // the block itself, or for a move or a removal the block holding it
    -> BehaviorNode.span_lines(texts, place) -> PythonBddModel.block_read(lines) -> PythonBddModel.block_rendered(read)
    -> HoldsBlocks.span_edited(read, operation, arguments)
    -> NodeLines.rendered_over(before, after)
    -> HoldsBlocks.span_taken(moved, operation, arguments)
  -> log.passed("python", change.position)
```

*Then* `harness/graph/change_log_spec.py` holds {result}, every other line as it was, as the python format's adapter renders the edited block  
  *And* the knowledge graph holds the nodes of `harness/graph/change_log_spec.py` as a read of the file does now  
  *And* the python format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| edit | block | result |
|------|-------|--------|
| renames to *that an edit is added* | context *that an edit is appended* | `with describe("that an edit is added"):` in place of its heading |
| renames to *should number the change* | it *should give the change the next position* | `with it("should number the change"):` in place of its heading, its body as it was |
| moves before the context *that an edit is appended* | context *that an edit is withdrawn* | the context *that an edit is withdrawn* first, the blank line between the two kept between them |
| removes | context *that an edit is withdrawn* | no context *that an edit is withdrawn* |
| adds the context *that the log is full* to | context *that an edit is appended* | `with context("that the log is full"):` and `pass` after its it, a blank line above |
| adds the it *should flush the change* to | context *that an edit is appended* | `with it("should flush the change"):` and its signature marker after its it, a blank line above |

#### Scenario Outline: A DDD class's stereotypes are written into its code as decorators by rendering the class through the code format's adapter

*Given* the markdown format is active for the DDD practice's model, and python for its tactics  
  *And* `ordering/order/order.py` declares the {node} under the decorators `{was}`, and `.context/domain-model.md` holds its card

*When* the **Agent** {edit} the {node} through its node tool, naming it by `{named}`

```realization
node.persist(change)
  -> node.rendered("set_stereotypes", stereotypes)
    -> DomainClass.span_read(card) | PythonClass.span_read(declaration)
    -> OoadClass.span_edited(read, "set_stereotypes", arguments)
    -> NodeLines.rendered_over(before, after)
  -> log.passed("python", change.position)
```

*Then* `ordering/order/order.py` declares the {node} under {decorators}, every other line as it was, as the python format's adapter renders the edited class  
  *And* `.context/domain-model.md` writes the {node}'s card with {heading}  
  *And* the python format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++  
  *And* the knowledge graph holds the class, and the building block it is, as a fresh read of `ordering/order/order.py` does

#### Examples

| edit | node | named | was | decorators | heading |
|------|------|-------|-----|------------|---------|
| makes an entity of | value object *OrderLine* | `.context/domain-model.md` | `@value_object` | the decorator `@entity`, its identity `orderLineId: OrderLineId` first among its properties | `#### OrderLine <<Entity>>` as its heading and `+ orderLineId: OrderLineId` as its first property |
| makes a domain service of | repository *OrderRepository* | `.context/domain-model.md` | `@repository` | the decorator `@domain_service` | `#### OrderRepository <<Domain Service>>` as its heading |
| makes an entity of | value object *OrderLine* | `ordering/order/order.py` | `@value_object` | the decorator `@entity`, its identity `orderLineId: OrderLineId` first among its properties | `#### OrderLine <<Entity>>` as its heading and `+ orderLineId: OrderLineId` as its first property |

#### Scenario Outline: A tactical building block code declares is edited by rendering its declaration through the code format's adapter

*Given* the markdown format is active for the DDD practice's model, and python for its tactics  
  *And* `ordering/order/order.py` declares the factory *OrderFactory* under `@factory`, and `.context/domain-model.md` holds no card of it

*When* the **Agent** {edit} the factory *OrderFactory* through its node tool, naming it by `ordering/order/order.py`

```realization
node.persist(change)
  -> node.rendered(edit, arguments) | node.rename(name)
    -> PythonClass.span_read(declaration)
    -> DomainClass.span_edited(read, edit, arguments)
    -> NodeLines.rendered_over(before, after)
  -> DomainClass.span_taken(moved, edit, arguments)
  -> log.passed("python", change.position)
```

*Then* `ordering/order/order.py` declares {declares}, every other line as it was, as the python format's adapter renders the edited class  
  *And* the python format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++  
  *And* the knowledge graph holds the class, and the building block it is, as a fresh read of `ordering/order/order.py` does

#### Examples

| edit | declares |
|------|----------|
| renames to *OrderMaker* | `class OrderMaker:` in place of `class OrderFactory:` |
| sets the base *Maker* of | `class OrderFactory(Maker):` |
| makes a domain service of | `@domain_service` in place of `@factory` |

#### Scenario Outline: A building block code declares refuses an edit its files cannot hold

*Given* the markdown format is active for the DDD practice's model, and python for its tactics  
  *And* `ordering/order/order.py` declares the {node}{card}

*When* the **Agent** {edit} the {node} through its node tool, naming it by `ordering/order/order.py`

*Then* the node tool refuses the edit, naming the {node} and the edit  
  *And* `ordering/order/order.py` and `.context/domain-model.md` are as they were

#### Examples

| edit | node | card |
|------|------|------|
| writes a description of | factory *OrderFactory* | , and `.context/domain-model.md` holds no card of it, so no file holds its description |
| adds the member `quantity: int` to | value object *OrderLine* | , which the graph reads from its code and cannot read again from its card |

#### Scenario Outline: A block edit of a realization is written into the code spec it draws by rendering the block that holds the change through the code format's adapter

*Given* the markdown format is active for the BDD practice's realization, and python for its development  
  *And* `.context/change-log-bdd-realization.md` draws the spec of `harness/graph/change_log_spec.py`, both holding the contexts *that an edit is appended* and *that an edit is withdrawn*

*When* the **Agent** {edit} the {block} through its node tool, naming it by the realization

```realization
node.persist(change)
  -> node.rendered(operation, arguments)  // the realization, markdown
  -> node.write_in("python", change)
    -> BehaviorNode.lines_written_in(format, change) -> HoldsBlocks.written_in(format, edit, arguments)
    -> PersistentNode._span_rendered(format, place, edit, arguments) -> HoldsBlocks.lines_read_again(place)
  -> log.passed("python", change.position)
```

*Then* `harness/graph/change_log_spec.py` holds {result}, every other line as it was, as the python format's adapter renders the edited block  
  *And* the knowledge graph places each node of both files as a read of both files does now  
  *And* the python format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| edit | block | result |
|------|-------|--------|
| renames to *that an edit is added* | context *that an edit is appended* | `with describe("that an edit is added"):` in place of its heading |
| moves before the context *that an edit is appended* | context *that an edit is withdrawn* | the context *that an edit is withdrawn* first |
| removes | context *that an edit is withdrawn* | no context *that an edit is withdrawn* |
| adds the context *that the log is full* to | context *that an edit is appended* | `with context("that the log is full"):` and `pass` after its it |
| adds the it *should flush the change* to | context *that an edit is appended* | `with it("should flush the change"):` and its signature marker after its it |

#### Scenario: A practice that cannot write code yet fails loudly and keeps the change

*Given* the code format is active for a practice whose nodes cannot yet write their code lines  
*When* the **Agent** moves one of its nodes  
*Then* the chat is sent a ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite)++ naming the move, the code format and the file  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps the move until the code format passes it

#### Scenario: A format on only for another fidelity passes a node none of its files shows

*Given* the code format is active for the UX practice, and html is on for its mockups, none of which shows the screen *Catalog*  
*When* the **Agent** renames the screen *Catalog* through its node tool  
*Then* the html format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++, with nothing to write

#### Scenario: An aggregate renamed takes the folder of its code along

*Given* the markdown format is active for the DDD practice's model, and python for its tactics, and `ordering/order/order.py` declares the classes of the aggregate *Order* that `.context/domain-model.md` heads  
*When* the **Agent** renames the aggregate *Order* to *Purchase* through its node tool  
*Then* `ordering/purchase/order.py` holds the code with *Purchase* on each line that names the aggregate, every other line as it was, and the folder `ordering/order` is gone  
  *And* `.context/domain-model.md` heads the aggregate `### Purchase`, every other line as it was  
  *And* the code format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Scenario: A screen renamed with no pattern overlay in play changes no code file

*Given* the code format is active for the UX practice, and no pattern overlay is in play  
*When* the Agent renames the screen Catalog through its node tool  
*Then* no code file changes, since UX writes no code of its own  
  *And* the code format has passed the rename in the Change Log, with nothing to write

#### Scenario: A scenario added to a story whose story test holds scenarios no scenarios file names

*Given* the code format is active for the Stories practice  
  *And* the story test of Add Book holds its scenario Add one book, which no scenarios file names  
*When* the Agent adds the scenario Add two books to the story Add Book through its node tool

```realization
Agent -> story.new_scenario -> PersistentNode.persist(change) -> PersistentNode.write_in("python", change)
  -> Story.code_edit_written -> StoryTestBlock.scenario_put_inside(scenario) -> ChangeLog.passed(python)
```

*Then* the story test holds the new scenario's block as the last of the story's block  
  *And* every line the story test held is as it was  
  *And* the code format has passed the scenario in the Change Log

#### Scenario Outline: A page-tier story test writes a node edit on its describe and it lines

*Given* the typescript format is active for the story tests of the Stories practice  
  *And* place-order.story.ui.test.tsx in the folder of the story Place Order holds its describe Place Order, the describe Order one book inside it and an it for each of that scenario's steps, beside the scenarios file that names them  
*When* the Agent {edit} the {node} through its node tool  
*Then* the page-tier story test holds {result}  
  *And* every other line of the page-tier story test is as it was

##### Examples

| edit | node | result |
| --- | --- | --- |
| renames to Place An Order | story Place Order | describe('Place An Order', () => { in place of its top describe |
| renames to Order a book | scenario Order one book | describe('Order a book', () => { in place of the scenario's describe |
| says anew as the basket holds a book | step Then the basket holds one book | it('Then the basket holds a book', () => { in place of its it, its body kept |
| adds the step Then the basket shows its total to | scenario Order one book | an it called And the basket shows its total after the scenario's last it, the step chained onto its last Then, throwing until it is written |

#### Scenario: A class's bases given in its TypeScript code are written on its declaration line alone

*Given* the typescript format is active for the Clean Engineering practice's model, and `space/kanban/app/src/kanban/board/board-client.tsx` declares the class *BoardClient* `extends BoardClientGenerated`, with a field given a value and a getter, which TypeScript's adapter does not render as the file writes them  
*When* the **Agent** gives the class *BoardClient* no bases through its node tool, naming it by its code  
*Then* `board-client.tsx` declares `export class BoardClient {`, every other line as it was  
*Then* the typescript format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++, so no later edit of the file waits behind it

#### Scenario: An edit the code file its tool names cannot take is refused and undone

*Given* the typescript format is active for the Clean Engineering practice's model, and `board-client.tsx` declares the class *BoardClient* with `extends BoardClientGenerated {` on the line after its name  
*When* the **Agent** gives the class *BoardClient* no bases through its node tool, naming it by its code  
*Then* the edit is refused, naming typescript, the class and the file, and never answered as made  
*Then* `board-client.tsx` is as it was, and the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps no change of it waiting

#### Scenario: A member a class it extends was given by hand since the graph read it is refused

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the class *ChangeLog* extending *Ledger*, declared in the same file, and `harness/graph/.context/change-log-persistence-model.md` holds the card of *ChangeLog*  
*Given* someone then wrote the operation `flush(self) -> None` on *Ledger* by hand in `harness/graph/change_log.py`, a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit)++  
*When* the **Agent** adds the operation `flush(): None` to the class *ChangeLog* through its node tool, naming it by its card  
*Then* the edit is refused, naming *Ledger* as the class *ChangeLog* inherits `flush` from and the line of `harness/graph/change_log.py` that declares it  
*Then* `harness/graph/change_log.py` holds the hand edit and no `flush` on *ChangeLog*, and the card of *ChangeLog* is as it was

#### Scenario: A member renamed to a name a class it extends was given by hand since the graph read it is refused

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the class *ChangeLog* extending *Ledger*, declared in the same file, and `harness/graph/.context/change-log-persistence-model.md` holds the card of *ChangeLog* with its operation `append`  
*Given* someone then wrote the operation `flush(self) -> None` on *Ledger* by hand in `harness/graph/change_log.py`, a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit)++  
*When* the **Agent** renames the operation `append` of the class *ChangeLog* to `flush` through its node tool, naming it by its card  
*Then* the edit is refused, naming *Ledger* as the class that holds `flush` already and the line of `harness/graph/change_log.py` that declares it  
*Then* `harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was

#### Scenario: A member moved to a class given a member of its name by hand since the graph read it is refused

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the classes *NodeChange* and *ChangeLog*, and `harness/graph/.context/change-log-persistence-model.md` holds the card of each  
*Given* someone then wrote the operation `append(self) -> None` on *NodeChange* by hand in `harness/graph/change_log.py`, a ++[Hand Edit](../../../../harness/graph/.context/change-log-persistence-model.md#handedit)++  
*When* the **Agent** moves the operation `append` of the class *ChangeLog* to the class *NodeChange* through its node tool, naming it by its card  
*Then* the edit is refused, saying *NodeChange* holds a member of that name already  
*Then* `harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was

#### Scenario: A member renamed to a name a class two levels below it was given by hand since the graph read it is refused

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the class *ChangeLog*, *Ledger* extending it and *Journal* extending *Ledger*, and `harness/graph/.context/change-log-persistence-model.md` holds the card of *ChangeLog* with its operation `append`  
  *And* someone then wrote the operation `flush(self) -> None` on *Journal* by hand in `harness/graph/change_log.py`  
*When* the **Agent** renames the operation `append` of the class *ChangeLog* to `flush` through its node tool, naming it by its card  
*Then* the edit is refused, naming *Journal* as a class that extends *ChangeLog* and holds `flush` already, and the line of `harness/graph/change_log.py` that declares it  
  *And* `harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was

#### Scenario: A member moved to a class whose subclass was given a member of its name by hand since the graph read it is refused

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the classes *NodeChange* and *ChangeLog*, and `harness/graph/.context/change-log-persistence-model.md` holds the card of each  
  *And* someone then wrote the class *KeptChange* extending *NodeChange*, with the operation `append(self) -> None`, by hand in `harness/graph/change_log.py`  
*When* the **Agent** moves the operation `append` of the class *ChangeLog* to the class *NodeChange* through its node tool, naming it by its card  
*Then* the edit is refused, naming *KeptChange* as a class that extends *NodeChange* and holds `append` already  
  *And* `harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was

#### Scenario Outline: A Python class edit writes the imports its code needs to load, joined to those it has, and wraps its doc comment

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code, and `{file}` declares the class *{class}*, beside a spec of the project that imports `before` from mamba  
*When* the **Agent** {edit} the class *{class}* through its node tool, naming it by its code  
*Then* `{file}` holds {result}, every other line as it was, and Python loads it  
  *And* the python format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

##### Examples

| edit | class | file | result |
| --- | --- | --- | --- |
| gives the base `TypedDict`, which no file of the project declares, to | ChangeLog | harness/graph/change_log.py | `from typing import TypedDict` after its doc comment, and `class ChangeLog(TypedDict):` |
| gives `edited(change: NodeChange)`, whose type comes from the module it imports *ChangeLog* from, to the operation `edited` of | EditedGraph | harness/graph/edited_graph.py | `from harness.graph.change_log import ChangeLog, NodeChange` as its one import of that module |
| writes a description longer than a line of code, given on one line, of | ChangeLog | harness/graph/change_log.py | the doc comment of *ChangeLog* wrapped at 120 columns, its words as given |
| takes the parameter `before`, which the body still reads, off the operation `append` of | ChangeLog | harness/graph/change_log.py | `def append(self, change: NodeChange) -> NodeChange:` and no import of `before` |
| gives `edited(change: NodeChange)`, whose type comes from the module the file imports *ChangeLog* from under `if TYPE_CHECKING:`, to the operation `edited` of | EditedGraph | harness/graph/edited_graph.py | `from harness.graph.change_log import ChangeLog, NodeChange` under `if TYPE_CHECKING:` as its one import of that module |
| gives `edited(change: NodeChange)`, whose type comes from the module the file imports *ChangeLog* from as `.change_log`, to the operation `edited` of | EditedGraph | harness/graph/edited_graph.py | `from .change_log import ChangeLog, NodeChange` as its one import of that module |
| writes a description holding a list and a block of code of | ChangeLog | harness/graph/change_log.py | the doc comment of *ChangeLog* with each list item and each line of the block of code on a line of its own, as given, and the graph reads the same description back |
| gives `edited(change: NodeChange)`, whose type comes from the module the file imports five other names from on one line, to the operation `edited` of | EditedGraph | harness/graph/edited_graph.py | the import of that module written in parentheses, one name a line in the order isort gives them, since one line would pass 120 columns |

#### Scenario: A member's description edited on its card is written under the member there and as its doc comment

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code  
  *And* `harness/graph/change_log.py` declares the class *ChangeLog* with its operation `append(change: NodeChange): NodeChange`, and `harness/graph/.context/change-log-persistence-model.md` holds its card  
*When* the **Agent** declares the operation `append(change: NodeChange): NodeChange` of the class *ChangeLog* again with the description *Keep the change at the end of the log* through its node tool, naming the class by its card  
*Then* the card holds `// Keep the change at the end of the log` under `+ append(change: NodeChange): NodeChange`, in place of the notes it had there  
  *And* `harness/graph/change_log.py` holds *Keep the change at the end of the log* as the doc comment of `append`

#### Scenario: A tier spec file names each scenario it replays or leaves out by the scenario path

*Given* Open Boards' shared story file holds a scenario called *Open a board* under Open Any Board and another under Close Any Board  
  *And* the server tier's spec file runs *open-any-board/open-a-board* and leaves out *close-any-board/open-a-board*, because no tool closes a board  
*When* Open Any Board's scenario *Open a board* is renamed *Open every board*  
*Then* the server tier's spec file runs *open-any-board/open-every-board*  
  *And* it still leaves out *close-any-board/open-a-board*, the scenario of the same name under the other story

#### Scenario: A story renamed is written in the scenario paths each tier spec file names

*Given* the server tier's spec file runs *open-any-board/open-a-board*  
*When* the story Open Any Board is renamed Open Every Board  
*Then* the server tier's spec file runs *open-every-board/open-a-board*, and loads

#### Scenario: A scenario the page tier alone runs is left out of a Python tier through its node tool, its steps kept

*Given* Open Boards' domain tier spec file replays every scenario of the shared story file  
*When* the Person leaves Open Any Board's scenario *Open a board* out of the domain tier, because the page tier runs it  
*Then* the domain tier's spec file leaves out *open-any-board/open-a-board*, because the page tier runs it  
  *And* the shared story file still holds the scenario's steps, so no story test is told it lost them

