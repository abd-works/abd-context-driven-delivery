---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Edit Nodes In Practice Windows

Map: [story-map.md](../../../../.context/story-map.md#e-edit-nodes-in-practice-windows). Model: [graph-model.md](../../../../harness/graph/.context/graph-model.md).

The generic node editor: any pane adds, renames, removes and edits a node only as its practice's schema allows, through the practice's own operations, so every edit is a node edit the graph records and every format shows.

### Domain terms

- node schema: what a practice's `model/schema.yaml` allows a node of a type: its child types and its properties.
- [model node](../../../../harness/graph/.context/graph-model.md#modelnode): a node of a practice's model on the knowledge graph, with the base edits every practice shares; `add_child` and `set_property` go through the practice's own type-safe operations.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "KG needs to be extended to include adding/editing etc with allowed sub nodes with allowed properties, a generic node editor if you will"; "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| The person, 2026-12-09 | "Add menu belongs on the node hierarchy, eg Add Child To, not the detail view" |
| `.context/main-sketch.md`, Edit Any Node In The Knowledge Graph | the scenarios below, sketched and accepted |

---

## Story: Edit Node In Practice Explorer

The base edits every node of every practice shares, made from the node's entry in a pane's hierarchy: rename in the Node Editor, which the ✎ on the entry opens (the person, 2026-12-16: "why is the word edit at the end of every title? we have an edit image"), move before a sibling, move under another parent, and remove.

### Domain terms

- [model node](../../../../harness/graph/.context/graph-model.md#modelnode--node): the base edits every practice node shares: rename, change a field, delete, move before, add under.
- [pane](../../../../harness/panes/.context/panes-model.md#pane): one UI under the guidance panel, such as the Knowledge Graph Explorer or the Story Editor; every pane reads its trees again when the session changes.
- change log: the record each base edit is appended to before the node changes and writes its own lines in every format the session keeps active ([change-log-persistence-model.md](../../../../harness/graph/.context/change-log-persistence-model.md)).
- hand edit: a change made to a format's file outside the node tools, found when the node's write is refused because the file changed since its text was kept.

### Evidence

| Source | Note |
|--------|------|
| `.context/main-sketch.md`, NodeGraphView | the tree's structural edits on each entry: rename in place, remove (`node.delete`), drag (`node.moveBefore`), drop (`parent.addUnder`); the domain operation only, nothing kept in the page; every pane reads again on `Session.after` |
| `.context/main-sketch.md`, ModelNode (generic node editor) | the base edits stay: rename, change field, delete, move before, add under; every UI edit goes through these and the practice's tools, never a file write |
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| The person, 2026-12-09 (single node edit) | one node edit is appended to the change log and shows in the view the person used within one second; every other format is written after the answer |
| `harness/graph/.context/change-log-persistence-model.md`, HandEdit, FailedWrite | a write refused because the file changed by hand is sent to the chat as a hand edit; a write that fails in one format is told to the chat with the change, format, file and error |
| `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |

#### Scenario: A node renamed in the Node Editor is renamed in every pane and format

*Given* the Knowledge Graph Explorer and the Story Editor show the epic *Sell Books* of a story map the size of this repository's
*When* the Person opens *Sell Books* in the Node Editor with the ✎ on its entry in the Knowledge Graph Explorer, and renames it to *Sell Books Online* there

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
epic.rename("Sell Books Online")
  -> changeLog.append(rename)
```

*Then* the Knowledge Graph Explorer shows the epic *Sell Books Online* within one second of the rename
*And* the Story Editor shows *Sell Books Online*
*And* the story map and its drawing hold *Sell Books Online* in place of *Sell Books* once they are written after the answer  
*Then* no read of every tree comes after the rename: only the entries it changed are read again, and *Sell Books Online* stays shown over a read of them begun before the rename answered  
*Then* a read of the trees that fails, or is dropped because the filter or the files changed while it was out, keeps *Sell Books Online* shown and holds the rename no longer once it is over, so the trees do not keep drawing it again on every later read

#### Scenario: A node dragged before a sibling moves there

*Given* the sub-epic *Fill Cart* holds the stories *Add Book To Cart* then *Change Quantity*
*When* the Person drags *Change Quantity* before *Add Book To Cart* in the Knowledge Graph Explorer

```realization
story = graph.node(SelectionPath(stories, Sell Books, Fill Cart, Change Quantity))
sibling = graph.node(SelectionPath(stories, Sell Books, Fill Cart, Add Book To Cart))
story.move_before(sibling)
```

*Then* every pane lists *Change Quantity* first under *Fill Cart*
*And* the story map holds *Change Quantity* before *Add Book To Cart*

#### Scenario: A node dropped on another parent moves under it

*Given* the sub-epics *Fill Cart* and *Check Out*, with *Change Quantity* under *Fill Cart*
*When* the Person drops *Change Quantity* on *Check Out* in the Knowledge Graph Explorer

```realization
story = graph.node(SelectionPath(stories, Sell Books, Fill Cart, Change Quantity))
parent = graph.node(SelectionPath(stories, Sell Books, Check Out))
story.add_under(parent)
```

*Then* every pane shows *Change Quantity* under *Check Out*
*But* not under *Fill Cart*  
*When* the Person then renames *Change Quantity* to *Adjust Quantity* in the Node Editor  
*Then* the Knowledge Graph Explorer shows *Adjust Quantity* under *Check Out* within one second of the rename  
  *And* the story map holds *Adjust Quantity* under *Check Out*, with no *Change Quantity* left anywhere

#### Scenario: A node removed goes with every node under it

*Given* the story *Add Book To Cart* holds the scenario *Add one book* with its steps, in its scenarios file and in its story tests in Python, TypeScript and JavaScript, the languages the session keeps them in
*When* the Person removes *Add one book* from its entry in the Knowledge Graph Explorer

```realization
scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
scenario.delete()
```

*Then* no pane shows *Add one book* or its steps
*And* the scenarios file of *Add Book To Cart* no longer holds them

#### Scenario: An edit to a file changed by hand since it was read goes to the chat as a hand edit

*Given* the story map was changed by hand since the graph kept its text
*When* the Person renames the epic *Sell Books* to *Sell Books Online* in the Knowledge Graph Explorer

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
epic.rename("Sell Books Online")
  -> NodeLines.write refused: FileChangedOutside -> WriteFailuresTold.hand_edit(HandEdit(story-map.md, markdown, difference))
```

*Then* the chat that opened the session is told of the hand edit to the story map, with its difference from the kept text
*But* the story map keeps the hand edit, not overwritten by the rename

#### Scenario: A write that fails in one format is told to the chat

*Given* the session keeps the story map active in markdown and drawio
  *But* the story map's drawio file cannot be written
*When* the Person renames the epic *Sell Books* to *Sell Books Online* in the Knowledge Graph Explorer

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
epic.rename("Sell Books Online")
  -> drawio write fails -> WriteFailuresTold.failed(FailedWrite(rename, drawio, story-map.drawio, error))
```

*Then* the chat is told the rename, the drawio format, the file and the error
*And* the panes and the story map's markdown show *Sell Books Online*

#### Scenario: A node a chat removes leaves an open Knowledge Graph at once

*Given* the Knowledge Graph Explorer shows the story *Add Book To Cart* open, with its scenario *Add one book*  
*When* a chat removes *Add one book* with its node tool  
*Then* the Knowledge Graph Explorer no longer shows *Add one book* within one second, and *Add Book To Cart* stays open

#### Scenario: A node removed that a story test still holds says why it stays

*Given* the story *Add Book To Cart* holds the scenario *Add one book* in its scenarios file and in its story tests in Python, TypeScript and JavaScript  
  *But* the session keeps its story tests in Python alone  
*When* the Person removes *Add one book* from its entry in the Knowledge Graph Explorer

```realization
scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
graph.batch([scenario.remove])
  -> EditAnswered.told(code_left)
```

*Then* the scenarios file and the Python story test of *Add Book To Cart* no longer hold *Add one book*  
  *And* the Knowledge Graph Explorer says Saved with the TypeScript and JavaScript story tests that still hold *Add one book* under it

#### Scenario: A node removed leaves the Node Editor and the marks of every pane

*Given* the Knowledge Graph Explorer shows the scenario *Add one book* of the story *Add Book To Cart*, with its steps  
  *And* the Node Editor edits the first step of *Add one book*  
  *And* the File Explorer's graph list marks *Add one book* and its first step, which the Content Viewer is still reading  
*When* the Person removes *Add one book* from its entry in the Knowledge Graph Explorer  

```realization
scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
graph.batch([scenario.remove])
  -> ChosenNodes.nodeRemoved(scenario)
```

*Then* the Node Editor edits no node and asks for one to be chosen  
  *And* no pane marks or shows *Add one book* or any of its steps

#### Scenario: A remove the graph refuses leaves the node in the Node Editor

*Given* the domain model holds the aggregate *Cart*, whose only root, the class *Cart*, holds other classes  
  *And* the Node Editor edits the class *Cart*  
*When* the Person removes the class *Cart* from its entry in the Knowledge Graph Explorer  

```realization
cart = graph.node(SelectionPath(ddd, Ordering, Cart, Cart))
graph.batch([cart.remove])
  -> AggregateParts.let_go refused: AggregateRuleBroken
```

*Then* the Knowledge Graph Explorer shows *Cart* where it was and says why the graph refused to remove it  
  *And* the Node Editor still edits the class *Cart*

#### Scenario Outline: A node of any practice is renamed in the Node Editor through its practice's client

*Given* the Knowledge Graph Explorer shows the <kind> *<node>* of the <practice> practice  
*When* the Person opens *<node>* in the Node Editor and renames it to *<renamed>*  
*Then* the Node Editor draws *<node>* with the <practice> practice's generated view and renames it through its generated client, which calls <tool>.rename

##### Examples

| example | practice | kind | node | renamed | tool |
| --- | --- | --- | --- | --- | --- |
| screen | UX | screen | Cart | Shopping Cart | screen |
| aggregate | DDD | aggregate | Cart | Basket | aggregate |
| class | Clean Engineering | class | Shelf | Bookshelf | ooad-class |
| context | BDD | context | with an empty cart | with no books in the cart | context |
| background | Stories | background | A full cart | A cart of two books | background |
| step | Stories | Then step | the cart holds one book | the cart holds a single book | step |

#### Scenario Outline: A node's name double-clicked in a pane is renamed there

*Given* the <pane> shows the epic *Sell Books*  
*When* the Person double-clicks the name *Sell Books* in the <pane>  
*Then* an edit box holding *Sell Books* takes the name's place in the <pane>  
*When* the Person types *Sell Books Online* in it and presses Enter  
*Then* the <pane> shows *Sell Books Online* at once, saying Saving until the graph answers and Saved once it has  
  *And* the story map holds *Sell Books Online* in place of *Sell Books*

##### Examples

| example | pane |
| --- | --- |
| knowledge graph | Knowledge Graph Explorer |
| file explorer | File Explorer |
| content viewer | Content Viewer |

#### Scenario: Escape in a name's edit box leaves the name as it was

*Given* the Knowledge Graph Explorer shows the epic *Sell Books* with an edit box open on its name  
*When* the Person types *Sell Books Online* in it and presses Escape  
*Then* the Knowledge Graph Explorer shows the name *Sell Books* again, with no edit box  
  *And* no rename reaches the graph, so the story map still holds *Sell Books*

#### Scenario: A rename made in a name's edit box that the graph refuses says why beside the name

*Given* the story map holds the stories *Add Book To Cart* and *Gift Wrap A Book*, and the Knowledge Graph Explorer shows an edit box open on the name *Gift Wrap A Book*  
*When* the Person types *Add Book To Cart* in it and presses Enter  
*Then* the Knowledge Graph Explorer shows *Gift Wrap A Book* again and says beside it that the rename is refused because another story on the map is called *Add Book To Cart*  
  *And* the story map keeps *Gift Wrap A Book*

#### Scenario: An epic a chat adds at the top of the story map keeps an open Knowledge Graph as it was

*Given* the Knowledge Graph Explorer shows the epic *Sell Books* open, with its story *Add Book To Cart* open, scrolled down to *Add one book*  
*When* a chat adds the epic *Return Books* at the top of the story map with its node tool  
*Then* *Return Books* shows under the story map within a second, read again from the story map's root alone, while *Sell Books* and *Add Book To Cart* stay open and the tree stays where it was scrolled

#### Scenario: An entry the graph no longer holds is read again from the entry above it

*Given* the Knowledge Graph Explorer shows the epic *Sell Books* open, with its story *Add Book To Cart* open  
*When* a chat edits *Add Book To Cart*, and another chat removes it before the Knowledge Graph reads it again  
*Then* *Sell Books* is read again in its place, without *Add Book To Cart*, and stays open, and no other entry of the tree closes

#### Scenario: A change log that went back keeps an open Knowledge Graph as it was

*Given* the Knowledge Graph Explorer shows the epic *Sell Books* open, with its story *Add Book To Cart* open  
*When* the session's change log answers a position before the one the Knowledge Graph followed, as after the cdd server started again, or a position past it that names no node  
*Then* the root of each practice the tree shows is read again in its place, while *Sell Books* and *Add Book To Cart* stay open and the tree stays where it was scrolled  
  *But* the trees are not read whole, which closed every open entry

#### Scenario: An entry whose read again fails is read again at the next edit

*Given* the Knowledge Graph Explorer shows the story *Add Book To Cart* open, with its scenario *Add one book*  
*When* a chat renames *Add one book* to *Add a single book*, and the Knowledge Graph's read of *Add Book To Cart* again fails  
*Then* the guidance panel's error icon turns red, its hover card saying why the read failed, and the tree still shows *Add Book To Cart* as it was, without reading the trees whole  
  *And* at the next edit any chat makes, *Add Book To Cart* is read again with the entries that edit names, and shows *Add a single book*

#### Scenario: Two entries the graph no longer holds read the entry above them once

*Given* the Knowledge Graph Explorer shows the sub-epic *Fill Cart* open, with its stories *Add Book To Cart* and *Change Quantity* open  
*When* a chat edits both stories, and another chat removes both before the Knowledge Graph reads them again  
*Then* *Fill Cart* is read again once, in their place, without either story, and stays open

## Story: Edit Stories Graph In Practice Explorer

The Story Explorer's edits of a story's scenarios, steps and examples, each through the Stories node tool for that node.

### Domain terms

- Story Explorer: the Stories pane that shows the story hierarchy, story, scenario, step and example (`stories/client/story_explorer/`, `.context/main-sketch.md`).
- [model node](../../../../harness/graph/.context/graph-model.md#modelnode--node): the base edits the Story Explorer's entries share with every pane.
- Stories node tools: `scenario.rename`, `scenario.new_step`, `step.rename`, `step.edit_keyword`, `step.new_continuation`, `example.edit_field` (`cdd_guidance/practices/stories/model/story_map.py`).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| `.context/main-sketch.md`, NodeEditorView | the Story Editor and Story Explorer offer the same add, remove, rename and move on their own views of Stories nodes, through the same operations |
| `cdd_guidance/practices/stories/model/story_map.py` | the Stories node tools of scenarios, steps and examples |
| `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |

#### Scenario: A scenario renamed in the Story Explorer is renamed in its scenarios file

*Given* the Story Explorer shows the story *Add Book To Cart* with the scenario *Add One Book*
*When* the Person renames *Add One Book* to *Add A Single Book*

```realization
scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
scenario.rename("Add A Single Book")
```

*Then* the Story Explorer shows *Add A Single Book* under *Add Book To Cart*
*And* the scenarios file of *Add Book To Cart* heads the scenario *Add A Single Book*

#### Scenario: A step added to a scenario is written after its last step

*Given* the scenario *Add One Book* ends with the Then *the cart holds one book*
*When* the Person adds the step *And the cart total is the book's price* to *Add One Book*

```realization
scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
scenario.new_step("And", "the cart total is the book's price")
```

*Then* the Story Explorer shows the new step after *the cart holds one book*
*And* the scenarios file holds it as the scenario's last step

#### Scenario: A step's keyword changed in the Story Explorer is changed in its file

*Given* the scenario *Add One Book* holds the step *And the cart total is the book's price*
*When* the Person changes that step's keyword to *But*

```realization
step = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart total is the book's price))
step.edit_keyword("But")
```

*Then* the Story Explorer and the scenarios file show the step as *But the cart total is the book's price*

#### Scenario: An example's field edited in the Story Explorer is changed in its table

*Given* the story *Add Book To Cart* has the example *one paperback* with the price *12.99*
*When* the Person changes the price of *one paperback* to *14.99*

```realization
example = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, one paperback))
example.edit_field("price", "14.99")
```

*Then* the Story Explorer shows *one paperback* at *14.99*
*And* the examples table of *Add Book To Cart* holds *14.99* for it

#### Scenario: A keyword of the other kind is refused

`Step.edit_keyword` (`story_map.py`): a step of a scenario takes Given, When or Then, a line chained onto a step takes And or But, and a keyword of the other kind is refused, since it would take the step into or out of its chain.

*Given* the scenario *Add One Book* holds the chained line *And the cart total is the book's price*
*When* the Person changes that line's keyword to *When*

```realization
step = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart total is the book's price))
step.edit_keyword("When")
  -> StoryMapEditRefused
```

*Then* the Story Explorer says the edit is refused because that line takes And or But, not When
*But* the scenarios file still holds *And the cart total is the book's price*

#### Scenario: An edit of a scenario gone since the Story Explorer read it is refused

`StoryNode.load` and `StoryMap.part_with` (`story_map.py`): a node no longer at the path the knowledge graph held it at is refused with StoryNodeNotFound.

*Given* the Story Explorer shows the scenario *Add One Book*
  *But* *Add One Book* was removed from the scenarios file since the Story Explorer read it
*When* the Person renames *Add One Book* to *Add A Single Book*

```realization
scenario = StoryNode.load(file, "sell-books/add-book-to-cart/add-one-book")
  -> StoryNodeNotFound
```

*Then* the Story Explorer says no scenario is at the path of *Add One Book*
*But* no scenario *Add A Single Book* is written

## Story: Edit Story Map In Practice Explorer

The Story Editor's edits of the story map's epics and stories, each through the Stories node tool behind the card's generated control, with no model of the map kept in the page.

### Domain terms

- Story Editor: the Story UI, which shows the story map down the epic tree as lanes and cards (`panel/apps/story_ui/`).
- story card: a story drawn on the Story Editor, its controls built from the story's generated field and control parts.
- Stories node tools: `story.rename`, `story.change_actor`, `story.move_before`, `epic.new_story`, `epic.move_under`, `epic.rename` (`cdd_guidance/practices/stories/model/story_map.py`).

### Evidence

| Source | Note |
|--------|------|
| `.context/main-sketch.md`, Edit A Story Card Through Its Node Tool | a rename goes through the story's generated client; the card shows the new name; the story map and its scenarios file hold it; the page holds no StoryOnPage or StoryMapClient of its own |
| `.context/main-sketch.md`, StoryEditorView | a card's edits go to its generated controls (rename, change actor) and the node's tool; shownEdits goes: the page draws what the call answers |
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |

#### Scenario: A story card renamed is renamed in the story map and its scenarios file

*Given* the Story Editor shows the story card *Add Book To Cart* under the epic *Sell Books*
*When* the Person renames the card *Add A Book To The Cart*

```realization
story = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart))
story.rename("Add A Book To The Cart")
```

*Then* the card shows *Add A Book To The Cart* as the rename answers
*And* the story map and the story's scenarios file hold the new name

#### Scenario: A story card's actor changed is changed on the map

*Given* the story card *Add Book To Cart* has the actor *Person*
*When* the Person changes the card's actor to *Customer*

```realization
story = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart))
story.change_actor("Customer")
```

*Then* the card shows the actor *Customer*
*And* the story map writes *Add Book To Cart* with the actor *Customer*  
*Then* the card shows the actor *Customer* the moment it is entered, before the change answers

#### Scenario: A story added to an epic's lane is added to the map

*Given* the Story Editor shows the epic *Sell Books* with the story *Add Book To Cart*
*When* the Person adds the story *Gift Wrap A Book* with the actor *Customer* to the lane of *Sell Books*

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
epic.new_story("Gift Wrap A Book", "Customer")
```

*Then* the lane of *Sell Books* shows the card *Gift Wrap A Book* after *Add Book To Cart*
*And* the story map holds *Gift Wrap A Book* under *Sell Books*

#### Scenario: An epic moved under another epic is moved on the map

*Given* the Story Editor shows the epics *Sell Books* and *Wrap Gifts*
*When* the Person moves *Wrap Gifts* under *Sell Books*

```realization
epic = graph.node(SelectionPath(stories, Wrap Gifts))
parent = graph.node(SelectionPath(stories, Sell Books))
epic.move_under(parent)
```

*Then* the Story Editor shows *Wrap Gifts* as a sub-epic of *Sell Books*, with its stories
*And* the story map holds *Wrap Gifts* under *Sell Books*

#### Scenario: A story renamed to the name of another story on the map is refused

`StoryMap.refuse_story_named` (`story_map.py`): the knowledge graph names a story by its file and its name, so two stories of one name in one file would be read as one.

*Given* the story map holds the stories *Add Book To Cart* and *Gift Wrap A Book*
*When* the Person renames the card *Gift Wrap A Book* to *Add Book To Cart*

```realization
story = graph.node(SelectionPath(stories, Sell Books, Gift Wrap A Book))
story.rename("Add Book To Cart")
  -> StoryMapEditRefused
```

*Then* the Story Editor says the rename is refused because another story on the map is called *Add Book To Cart*
*But* the card and the story map keep *Gift Wrap A Book*

#### Scenario: An epic moved under its own sub-epic is refused

`Epic.move_under` (`story_map.py`): an epic cannot go under a node that is under it.

*Given* the epic *Sell Books* holds the sub-epic *Wrap Gifts*
*When* the Person moves *Sell Books* under *Wrap Gifts*

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
holder = graph.node(SelectionPath(stories, Sell Books, Wrap Gifts))
epic.move_under(holder)
  -> StoryMapEditRefused
```

*Then* the Story Editor says the move is refused because *Wrap Gifts* is under *Sell Books*
*But* the story map keeps *Wrap Gifts* under *Sell Books*

#### Scenario: An edit entered on a story card reaches the page's catch as a Stories node

*Given* the Story Editor is drawn inside a page that catches what the person enters in every node view  
*When* the Person picks *Then* as the keyword of a step of *Add Book To Cart*, or changes a cell of one of its examples  
*Then* the page catches the entry on the step or the example, a node of the Stories practice, as it catches one entered in any node view  
  *And* an edit of the card the story map's tools refuse shows why it was not saved, with Retry, and the field keeps what the Person typed until Retry saves it or the Person dismisses the failure

#### Scenario: A name or Delete entered on an epic lane or an increment reaches the page's catch as a Stories node

*Given* the Story Editor shows the epic lane *Sell Books* and the increment *First Sales*, drawn inside a page that catches what the person enters in every node view  
*When* the Person renames the lane *Sell Books* or the increment *First Sales*, or deletes either  
*Then* the page catches the entry on the epic or the increment, a node of the Stories practice, as it catches one entered in any node view, and the Story Editor shows the new name the moment it is entered, before the rename answers  
  *And* a rename the story map's tools refuse shows why it was not saved, with Retry, and the name field keeps the name the Person typed until Retry saves it or the Person dismisses the failure

#### Scenario: An edit on the story map stays shown and is let go after a read of the map fails

*Given* the Story Editor shows the story card *Add Book To Cart* under the epic *Sell Books* and reads the story map again every two seconds  
*When* the Person renames the card *Add A Book To The Cart* and a read of the map begun before the rename answers fails  
*Then* the card shows *Add A Book To The Cart* while the rename saves, and the Story Editor holds the rename no longer once it answers, since its answer is a read of the map of its own, so no later read draws it again

## Story: Edit DDD Node In Practice Explorer

A DDD node's edits in a practice explorer, each through the DDD node tool for that node, written in the domain model.

### Domain terms

- DDD node tools: `bounded-context.new_aggregate`, `bounded-context.rename`, `aggregate.edit_description`, `aggregate.move_before`, `aggregate.remove`, `domain-class.new_member`, `domain-class.rename_member` (`cdd_guidance/practices/ddd/model/nodes.py`, `building_blocks.py`).
- [node schema](../../../../harness/graph/.context/graph-model.md#nodeschema): a bounded context holds bounded contexts and aggregates (`cdd_guidance/practices/ddd/model/schema.yaml`).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| `.context/main-sketch.md`, scope | the Knowledge Graph Explorer is the base explorer: it handles every node the same way |
| `cdd_guidance/practices/ddd/model/nodes.py`, `building_blocks.py` | the DDD node tools |
| `.context/thin-slice.md`, Increment 3 | the story is in Graph And Model Shaped UI Components |

#### Scenario: An aggregate added to a bounded context is written in the domain model

*Given* the Knowledge Graph Explorer shows the bounded context *Sales* with the aggregate *Order*
*When* the Person adds the aggregate *Cart* to *Sales*

```realization
context = graph.node(SelectionPath(ddd, Sales))
aggregate = context.new_aggregate("Cart")
```

*Then* the Knowledge Graph Explorer shows *Cart* under *Sales*
*And* the domain model holds *Cart* in *Sales*

#### Scenario: An aggregate's description edited is written in the domain model

*Given* the aggregate *Cart* in *Sales* has no description
*When* the Person describes *Cart* as *the books a customer means to buy*

```realization
aggregate = graph.node(SelectionPath(ddd, Sales, Cart))
aggregate.edit_description("the books a customer means to buy")
```

*Then* the Knowledge Graph Explorer and the domain model show *Cart* described as *the books a customer means to buy*

#### Scenario: A member added to a domain class is written in its class

*Given* the aggregate *Cart* has the root entity *Cart* with no operation
*When* the Person adds the member *add book(book: Book): Cart* to the entity *Cart*

```realization
entity = graph.node(SelectionPath(ddd, Sales, Cart, Cart))
entity.new_member("add book(book: Book): Cart")
```

*Then* the Knowledge Graph Explorer shows *add book* under the entity *Cart*
*And* the domain model lists *add book(book: Book): Cart* among the entity's members

## Story: Edit UX Node In Practice Explorer

A UX node's edits in a practice explorer, each through the UX node tool for that node, written in the UX map.

### Domain terms

- UX node tools: `ux-map.new_screen`, `screen.rename`, `screen.new_region`, `screen.edit_description`, `region.new_control`, `control.edit_field`, `control.remove` (`cdd_guidance/practices/ux/model/nodes.py`, `ux_map.py`).
- UX map: the practice's screens, their regions and the controls in each region.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| `.context/main-sketch.md`, scope | the Knowledge Graph Explorer is the base explorer: it handles every node the same way; the UX mockup stays the design canvas |
| `cdd_guidance/practices/ux/model/nodes.py`, `ux_map.py` | the UX node tools |
| `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |

#### Scenario: A region added to a screen is written in the UX map

*Given* the Knowledge Graph Explorer shows the screen *Cart* with no region
*When* the Person adds the region *Cart Lines* to *Cart*

```realization
screen = graph.node(SelectionPath(ux, Cart))
screen.new_region("Cart Lines")
```

*Then* the Knowledge Graph Explorer shows *Cart Lines* under *Cart*
*And* the UX map holds *Cart Lines* in the screen *Cart*

#### Scenario: A control added to a region is written in the UX map

*Given* the screen *Cart* holds the region *Cart Lines* with no control
*When* the Person adds the button *Remove Line* to *Cart Lines*

```realization
region = graph.node(SelectionPath(ux, Cart, Cart Lines))
region.new_control("Remove Line", "button")
```

*Then* the Knowledge Graph Explorer shows the button *Remove Line* under *Cart Lines*
*And* the UX map holds *Remove Line* as a button of *Cart Lines*

#### Scenario: A screen renamed is renamed in the UX map

*Given* the UX map holds the screen *Cart*
*When* the Person renames *Cart* to *Shopping Cart*

```realization
screen = graph.node(SelectionPath(ux, Cart))
screen.rename("Shopping Cart")
```

*Then* the Knowledge Graph Explorer and the UX map show the screen *Shopping Cart* with its regions

## Story: Edit Clean Engineering Graph In Practice Explorer

A Clean Engineering module's and class's edits in the Class Explorer, each through the Clean Engineering node tool for that node, written in the class model.

### Domain terms

- Class Explorer: the Clean Engineering pane that shows the model's modules and classes as boxes with their operations and properties (`clean_engineering/client/class_explorer/`, `.context/main-sketch.md`).
- Clean Engineering node tools: `ooad-class.new_member`, `ooad-class.rename_member`, `ooad-class.remove_member`, `ooad-class.new_class_after`, `module.set_dependencies` (`cdd_guidance/practices/clean_engineering/model/base_class_model.py`).

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| `.context/main-sketch.md`, ClassExplorerView, ClassBoxView | the class boxes the story explorer drew move to the Class Explorer: one class as a box with its operations and properties |
| `cdd_guidance/practices/clean_engineering/model/base_class_model.py` | the Clean Engineering node tools |
| `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |

#### Scenario: An operation added to a class box is written in the class model

*Given* the Class Explorer shows the class *Cart* with the operation *total(): Money*
*When* the Person adds the operation *add book(book: Book): Cart* to *Cart*

```realization
cart = graph.node(SelectionPath(clean_engineering, checkout, Cart))
cart.new_member("add book(book: Book): Cart")
```

*Then* the box of *Cart* lists *add book(book: Book): Cart* after *total(): Money*
*And* the class model lists it among the members of *Cart*

#### Scenario: A member renamed in a class box is renamed in the class model

*Given* the class *Cart* holds the operation *total(): Money*
*When* the Person renames *total* to *sum*

```realization
cart = graph.node(SelectionPath(clean_engineering, checkout, Cart))
cart.rename_member("total", "sum")
```

*Then* the box of *Cart* and the class model show *sum(): Money*
*But* no *total*

#### Scenario: A class added after another is written after it in its module

*Given* the module *checkout* holds the class *Cart*
*When* the Person adds the class *Till* after *Cart*

```realization
cart = graph.node(SelectionPath(clean_engineering, checkout, Cart))
cart.new_class_after("Till")
```

*Then* the Class Explorer shows the box of *Till* after *Cart* in *checkout*
*And* the class model holds *Till* after *Cart*

#### Scenario: A module's dependencies set are written in the class model

*Given* the module *checkout* depends on no module
*When* the Person sets *checkout* to depend on *catalogue*

```realization
module = graph.node(SelectionPath(clean_engineering, checkout))
module.set_dependencies(["catalogue"])
```

*Then* the Class Explorer and the class model show *checkout* depending on *catalogue*

#### Scenario: A member renamed after it left its class is refused

`OoadClass._member_at` and *MemberNotOnClass* (`base_class_model.py`): a member edit that names a property or operation the class no longer holds is refused, and nothing is written.

*Given* the Class Explorer shows the operation *total(): Money* in the box of *Cart*
  *But* *total* was removed from *Cart* since the Class Explorer read it
*When* the Person renames *total* to *sum*

```realization
cart = graph.node(SelectionPath(clean_engineering, checkout, Cart))
cart.rename_member("total", "sum")
  -> MemberNotOnClass
```

*Then* the Class Explorer says the rename is refused because *Cart* holds no member *total*
*But* the class model holds no *sum*

## Story: Edit BDD Node In Practice Explorer

A BDD spec's describes, contexts and observations edited in a practice explorer, each through the BDD node tool for that node, written in the spec's file.

### Domain terms

- BDD node tools: `description.new_context`, `description.new_observation`, `context.new_context`, `context.new_observation`, `observation.rename`, `observation.move_before`, `observation.remove` (`cdd_guidance/practices/bdd/model/nodes.py`).
- describe, context, observation: a spec's subject, a state it is in, and an `it should` the spec checks.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| `.context/main-sketch.md`, scope | the Knowledge Graph Explorer is the base explorer: it handles every node the same way |
| `cdd_guidance/practices/bdd/model/nodes.py` | the BDD node tools: each edit renders its own lines again through its format's adapter |
| `.context/thin-slice.md`, Increment 3 | the story is in Graph And Model Shaped UI Components |

#### Scenario: A context added to a describe is written in the spec

*Given* the Knowledge Graph Explorer shows the describe *Cart* of the spec *cart_spec.py*, with no context
*When* the Person adds the context *with one book* to *Cart*

```realization
describe = graph.node(SelectionPath(bdd, cart_spec.py, Cart))
describe.new_context("with one book")
```

*Then* the Knowledge Graph Explorer shows *with one book* under *Cart*
*And* *cart_spec.py* holds the context *with one book* inside the describe *Cart*

#### Scenario: An observation added to a context is written in the spec

*Given* the describe *Cart* holds the context *with one book* with no observation
*When* the Person adds the observation *should total the book's price* to *with one book*

```realization
context = graph.node(SelectionPath(bdd, cart_spec.py, Cart, with one book))
context.new_observation("should total the book's price")
```

*Then* the Knowledge Graph Explorer shows *should total the book's price* under *with one book*
*And* *cart_spec.py* holds that `it` inside the context

#### Scenario: An observation renamed keeps its body

*Given* the context *with one book* holds the observation *should total the book's price*, whose body checks the total
*When* the Person renames it *should total the price of the book*

```realization
observation = graph.node(SelectionPath(bdd, cart_spec.py, Cart, with one book, should total the book's price))
observation.rename("should total the price of the book")
```

*Then* *cart_spec.py* names the `it` *should total the price of the book*
*And* its body is as it was

## Story: Add An Allowed Child To A Node

#### Scenario: Add Child To offers only the child types the schema allows

*Given* the Knowledge Graph shows the epic *Sell Books*
*When* the Person opens Add Child To on the epic's entry in the hierarchy

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
childTypes = epic.schema.child_types
```

*Then* it offers Sub Epic and Story
*But* nothing else

#### Scenario: A child added goes through the practice's own operation

*Given* the Knowledge Graph shows the epic *Sell Books*
*When* the Person adds the story *Gift Wrap A Book* under it

```realization
epic = graph.node(SelectionPath(stories, Sell Books))
story = epic.add_child("story", "Gift Wrap A Book")
  -> epic.new_story("Gift Wrap A Book")
```

*Then* the epic holds *Gift Wrap A Book*, in the graph and in the story map
*And* every pane shows it

#### Scenario: A type the schema does not allow is refused

*Given* the step *the cart holds one book*
*When* an add of a story under the step is asked for

```realization
step = graph.node(SelectionPath(stories, Add Book To Cart, Add One Book, the cart holds one book))
step.add_child("story", "Gift Wrap A Book")
```

*Then* the add is refused, naming the step, the story type and the types a step allows
*But* nothing is added

#### Scenario: The Story Explorer adds and removes through the same operations

*Given* the Story Explorer shows the story *Add Book To Cart* with the scenario *Add One Book*
*When* the Person adds the scenario *Add Two Books* and removes the scenario *Add One Book*

```realization
story = graph.node(SelectionPath(stories, Add Book To Cart))
scenario = story.add_child("scenario", "Add Two Books")
oldScenario = graph.node(SelectionPath(stories, Add Book To Cart, Add One Book))
oldScenario.delete()
```

*Then* the story holds *Add Two Books* and not *Add One Book*, in every pane and in its scenarios file

#### Scenario: Add Child To offers no child whose add needs more than its name

*Given* the Knowledge Graph shows the story *Add Book To Cart*, whose background can be added only with its givens  
*When* the Person opens Add Child To on the story's entry in the hierarchy  
*Then* it offers Scenario, which a name alone adds  
  *But* not Background, whose add is refused without its givens, which the New background form of the Node Editor asks for

#### Scenario: Add Child To on a scenario offers each step type, added through the scenario's own step tool

*Given* the Knowledge Graph shows the scenario *Add One Book*, whose steps scenario.new_step adds, a step type at a time  
*When* the Person opens Add Child To on the scenario's entry and adds a Then saying *the cart total is the book's price*  
*Then* Add Child To offers Given, When and Then, as the scenario's class declares them  
  *And* the Then is added through scenario.new_step with the step type then, after the scenario's last step  
*Then* a step type the scenario's class declares whose step tool would not be sent the name typed, is given an argument the tool does not take, or would go without an argument it needs stops the install, naming the class, the step type and that argument, so Add Child To never leaves a step type out or adds it short without a word

## Story: Edit A Node's Allowed Properties

#### Scenario: A property the schema allows is saved through the practice's operation

*Given* the Knowledge Graph shows the story *Add Book To Cart*
*When* the Person changes its actor to *Customer* in the detail view

```realization
story = graph.node(SelectionPath(stories, Add Book To Cart))
story.set_property("actor", "Customer")
  -> story.change_actor("Customer")
```

*Then* the story's actor is *Customer* in the graph, the story map and its scenarios file

#### Scenario: A property no operation changes shows read-only

*Given* the Knowledge Graph shows the story *Add Book To Cart*, whose kind no operation changes
*When* the Person opens the story's detail view

```realization
properties = story.schema.properties
```

*Then* the kind shows read-only
*And* the actor shows editable

#### Scenario: The Node Editor shows every value the node holds

*Given* the story *Add Book To Cart*, whose actor is *Customer* and whose description on the story map says *A Customer puts a book in the cart*  
*When* the Person opens the story in the Node Editor  
*Then* the Node Editor shows its actor *Customer* and its description, as the story map holds them

#### Scenario: A value saved in the Node Editor shows there at once

*Given* the Node Editor shows the story *Add Book To Cart*, whose actor is *Customer*  
*When* the Person changes its actor to *Shopper* and saves it  
*Then* the Node Editor shows the actor *Shopper*, read again from the story

#### Scenario: A read of the node that fails is told in the Node Editor

*Given* the Node Editor is handed the story *Add Book To Cart* by name alone, and the cdd server fails its read  
*When* the Node Editor reads the story before drawing it  
*Then* the Node Editor says the story could not be read, with the reason the server gave, instead of reading it for ever  
  *And* the failed read reaches the page as nothing else, so no failure goes unhandled

#### Scenario: A read of the node that failed is tried again

*Given* the Node Editor says the story *Add Book To Cart* could not be read, because the cdd server was restarting  
*When* the Person tries the read of the story again, once the cdd server answers  
*Then* the Node Editor shows the story's actor *Customer*, read from the story, and no longer says it could not be read

#### Scenario: A late answer of an earlier read leaves the node shown as it is

*Given* the Node Editor was handed the story *Add Book To Cart*, then handed it again before the first read was answered  
*When* the second read is answered, and then the first read fails  
*Then* the Node Editor shows the story as the second read answered it, and says nothing of the first read's failure
