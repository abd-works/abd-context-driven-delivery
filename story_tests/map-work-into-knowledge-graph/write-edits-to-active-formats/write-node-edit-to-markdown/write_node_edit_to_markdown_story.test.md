## Story: Write Node Edit To Markdown

### Domain terms

- ++[Persistent Node](../../../../harness/graph/.context/change-log-persistence-model.md#persistentnode--modelnode)++ — the base node every practice's node class extends; each base edit keeps its change in the log, saves the node in the graph's JSON, and writes its own lines in every active format
- ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ — the session's JSONL record of every edit not yet held by the saved graph and every active format, `change-log.jsonl` in the session folder, never committed
- ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ — a change a node could not write in one format: the change, the format, the file and the error

### Evidence

| Source | Note |
|--------|------|
| `.sessions/main/plan-change-log-persistence.md` | the plan, its decisions of 2026-12-08 and its increments |
| `harness/graph/.context/change-log-persistence-model.md` | the approved object model: *PersistentNode*, *ChangeLog*, *NodeChange*, `Graph.active_formats`, `graph.synch` |
| commits `4d85fa9fb`, `9a45ce037`, `d2f166d87` | Observed for Stories markdown and the Story UI; every other practice and format is Intended |

---

## Behaviors

#### Scenario Outline: Each practice writes its node's edit on the node's own lines in its markdown file

*Given* the markdown format is active for the {practice} practice  
  *And* `{file}` holds the {node} on its own lines

```realization
// the markdown format is active
graph.active_formats = ["markdown"]
```

*When* the **Agent** renames the {node} through its node tool

```realization
node.persist(change)
  -> node.write_in("markdown", change)
    -> NodeLines.write_over(lines)
    -> log.passed("markdown", change.position)
```

*Then* `{file}` holds the new name on the {node}'s own lines  
  *And* every other line of `{file}` is as it was  
  *And* the markdown format has passed the rename in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | file |
|----------|------|------|
| Stories | story *Add Book* | `.context/story-map.md` |
| Clean Engineering | class *ChangeLog* | `harness/graph/.context/change-log-persistence-model.md` |
| DDD | aggregate *Order* | `.context/domain-model.md` |
| DDD | bounded context *Ordering* | `.context/domain-model.md` |
| DDD | bounded context *Ordering* | `.context/bounded-context-map.md` |
| DDD | aggregate *Order* | `.context/bounded-context-map.md` |
| DDD | value object *OrderLine* | `.context/domain-model.md` |
| BDD | spec *change log* | `.context/change-log-bdd-realization.md` |

#### Scenario Outline: Each practice moves or removes its node on the node's own heading lines in its markdown file

*Given* the markdown format is active for the {practice} practice  
  *And* `{file}` holds the {node} under its heading, beside the {other} under the same parent

```realization
// the markdown format is active
graph.active_formats = ["markdown"]
```

*When* the **Agent** {edit} the {node} through its node tool

```realization
node.persist(change)
  -> node.moved_before(other) | node.removed()
    -> HeadingNodeLines.moved_before(other) | HeadingNodeLines.taken_out_with_under()
    -> MovedInGraph.made(path, other_path) | MovedInGraph.removed(path)
  -> log.passed("markdown", change.position)
```

*Then* `{file}` holds {result}, every other line as it was  
  *And* the knowledge graph holds the nodes of `{file}` as a read of the file does now  
  *And* the markdown format has passed the {edit} in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | edit | node | other | file | result |
|----------|------|------|-------|------|--------|
| Clean Engineering | moves before | class *NodeChange* | class *ChangeLog* | `harness/graph/.context/change-log-persistence-model.md` | the card of *NodeChange* just before the card of *ChangeLog* |
| Clean Engineering | removes | class *NodeChange* | class *ChangeLog* | `harness/graph/.context/change-log-persistence-model.md` | no card of *NodeChange* |
| DDD | moves before | aggregate *Payment* | aggregate *Order* | `.context/domain-model.md` | *Payment* and the classes headed under it just before *Order* |
| DDD | removes | aggregate *Order* | aggregate *Payment* | `.context/domain-model.md` | no *Order*, nor any class headed under it |
| DDD | moves before | value object *OrderLine* | repository *OrderRepository* | `.context/domain-model.md` | the card of *OrderLine* just before the card of *OrderRepository* |
| DDD | removes | value object *OrderLine* | repository *OrderRepository* | `.context/domain-model.md` | no card of *OrderLine* |
| BDD | moves before | context *that an edit is withdrawn* | context *that an edit is appended* | `.context/change-log-bdd-realization.md` | the context *that an edit is withdrawn* just before the context *that an edit is appended* |
| BDD | removes | context *that an edit is withdrawn* | context *that an edit is appended* | `.context/change-log-bdd-realization.md` | no context *that an edit is withdrawn* |

#### Scenario Outline: Each practice writes its node's description under the node's heading in its markdown file

*Given* the markdown format is active for the {practice} practice  
  *And* `{file}` holds the {node} under its heading, its description just under it

*When* the **Agent** edits the description of the {node} through its node tool

```realization
node.persist(change)
  -> node.described(description)
    -> HeadingNodeLines.described(description)
    -> the practice reads {file} again
  -> log.passed("markdown", change.position)
```

*Then* `{file}` holds the new description under the {node}'s heading, every other line as it was  
  *And* the knowledge graph holds the nodes of `{file}` as a read of the file does now  
  *And* the markdown format has passed the description edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | node | file |
|----------|------|------|
| Clean Engineering | class *ChangeLog* | `harness/graph/.context/change-log-persistence-model.md` |
| DDD | aggregate *Order* | `.context/domain-model.md` |
| DDD | aggregate *Order* | `.context/bounded-context-map.md` |
| DDD | value object *OrderLine* | `.context/domain-model.md` |

#### Scenario Outline: A node code declares too is edited on its card's heading lines in its markdown file

*Given* the markdown format is active for the {practice} practice  
  *And* `{code}` declares the {node}, and `{file}` holds its card under its heading

*When* the **Agent** {edit} the {node} through its node tool, naming it by `{named}`

```realization
node.persist(change)
  -> node.moved_before(other) | node.described(description) | node.removed()
    -> HeadingNodeLines(node, place in {file}).moved_before(other) | .described(description) | .taken_out_with_under()
  -> log.passed("markdown", change.position)
```

*Then* `{file}` holds {result}, every other line as it was  
  *And* the knowledge graph places each node of `{file}` at the lines a read of the files does now  
  *And* the markdown format has passed the {edit} in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | edit | node | code | named | file | result |
|----------|------|------|------|-------|------|--------|
| Clean Engineering | moves before | class *NodeChange* | `harness/graph/change_log.py` | `harness/graph/.context/change-log-persistence-model.md` | `harness/graph/.context/change-log-persistence-model.md` | the card of *NodeChange* just before the card of *ChangeLog* |
| Clean Engineering | moves before | class *NodeChange* | `harness/graph/change_log.py` | `harness/graph/change_log.py` | `harness/graph/.context/change-log-persistence-model.md` | the card of *NodeChange* just before the card of *ChangeLog* |
| Clean Engineering | edits the description of | class *ChangeLog* | `harness/graph/change_log.py` | `harness/graph/.context/change-log-persistence-model.md` | `harness/graph/.context/change-log-persistence-model.md` | the new description under the heading of *ChangeLog* |
| Clean Engineering | edits the description of | class *ChangeLog* | `harness/graph/change_log.py` | `harness/graph/change_log.py` | `harness/graph/.context/change-log-persistence-model.md` | the new description under the heading of *ChangeLog* |
| Clean Engineering | removes | class *NodeChange* | `harness/graph/change_log.py` | `harness/graph/change_log.py` | `harness/graph/.context/change-log-persistence-model.md` | no card of *NodeChange* |

#### Scenario: A removal the markdown missed is taken off its card by a later synch, the node already off the graph

*Given* the markdown format is switched off for the Clean Engineering practice's model  
  *And* the **Agent** removed the class *NodeChange* its code declares, naming it by `harness/graph/change_log.py`, while `harness/graph/.context/change-log-persistence-model.md` still holds its card

*When* the markdown format is switched on and the graph synchs it

```realization
graph.synch()
  -> graph.node_changed_by(change)  // no node at graph/node-change
  -> PersistentNode.removal_written_at_path(change, "markdown", call)
    -> graph.reads.refresh(card file)  // the card read again, at the node's path
    -> PersistentNode.load(card file, change.node_path).removed()
  -> log.passed("markdown", change.position)
```

*Then* `harness/graph/.context/change-log-persistence-model.md` holds no card of *NodeChange*, every other line as it was  
  *And* the knowledge graph places each node of the file at the lines a read of the files does now  
  *And* the markdown format has passed the removal in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Scenario: A removal code cannot write fails for the code alone, and every other format writes it

*Given* the markdown format is active for the Clean Engineering practice's model, and python for its code  
*When* the **Agent** removes the class *NodeChange* its code declares, naming it by `harness/graph/change_log.py`  
*Then* the chat is sent a ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ naming the removal, the python format and the code file  
  *And* `harness/graph/.context/change-log-persistence-model.md` holds no card of *NodeChange*  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps the removal for python while markdown has passed it

#### Scenario Outline: Each practice adds a node with its own lines in its markdown file

*Given* the markdown format is active for the {practice} practice  
  *And* `{file}` holds the {holder}

```realization
// the markdown format is active
graph.active_formats = ["markdown"]
```

*When* the **Agent** adds the {node} {where} through the {holder}'s node tool

```realization
node.persist(change)
  -> node.put_under(lines, path) | node.put_after(lines, path)
    -> HeadingNodeLines.put_after_with_under(lines) | HeadingNodeLines.put_after(lines)
    -> MovedInGraph.added(path, parent)
      -> PracticeReading.parts_as_read(file).part_at(path)
      -> PracticeReading.parts_as_read(file).recorded(part, parent)
  -> log.passed("markdown", change.position)
```

*Then* `{file}` holds {result}, every other line as it was  
  *And* the knowledge graph holds the nodes of `{file}` as a read of the file does now  
  *And* the markdown format has passed the addition in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | holder | node | where | file | result |
|----------|--------|------|-------|------|--------|
| Clean Engineering | class *ChangeLog* | class *ChangeJournal* | just after it | `harness/graph/.context/change-log-persistence-model.md` | the card of *ChangeJournal*, its description under it, between the cards of *ChangeLog* and *NodeChange* |
| Clean Engineering | class *NodeChange* | class *FailedWrite* | just after it, the last card of the file | `harness/graph/.context/change-log-persistence-model.md` | the card of *FailedWrite* at the end of the file |
| DDD | bounded context *Ordering* | aggregate *Payment* | after its aggregates | `.context/domain-model.md` | the heading of *Payment*, its description under it, after *Order* and before *Catalog* |
| DDD | bounded context *Catalog* | aggregate *Shelf* | after its aggregates, at the end of the file | `.context/domain-model.md` | the heading of *Shelf* at the end of the file, *Catalog* holding it |
| DDD | root *Order* | value object *Discount* | just after it, its stereotypes `Value Object` | `.context/domain-model.md` | the card of *Discount*, its description under it, between the cards of *Order* and *OrderRepository* |
| DDD | repository *OrderRepository* | entity *Shipment* | just after it, its stereotypes `Entity` | `.context/domain-model.md` | the card of *Shipment* between the cards of *OrderRepository* and *OrderLine* |
| BDD | describe *the change log a graph keeps its edits in* | context *that an edit is replayed* | after its contexts, at the end of the file | `.context/change-log-bdd-realization.md` | the heading of *that an edit is replayed* at the end of the file |
| BDD | context *that an edit is appended* | `it` *should flush the change* | after its own `it`, before the next context | `.context/change-log-bdd-realization.md` | a fence holding `it should flush the change` after the context's fence, before *that an edit is withdrawn* |
| BDD | context *that an edit is appended* | context *that the log is full* | under it, after its `it` | `.context/change-log-bdd-realization.md` | the heading of *that the log is full* one level below the context's, after its fence |

#### Scenario Outline: A class takes a new member on its card in its markdown file

*Given* the markdown format is active for the Clean Engineering practice  
  *And* `harness/graph/.context/change-log-persistence-model.md` holds the card of the {node}

```realization
// the markdown format is active
graph.active_formats = ["markdown"]
```

*When* the **Agent** adds the {member} `{declaration}` to the {node} through its node tool

```realization
node.persist(change)
  -> MarkdownOoadClass.member_put(card, declaration)
    -> ClassCard.member_put(declaration)
  -> node.put_in(at, lines, path)
    -> HeadingNodeLines.put_in(at, lines)
    -> MovedInGraph.added(path, parent)
      -> ClassModelAsRead.part_at(path, parent)
      -> ClassModelAsRead.recorded(member, class)
  -> log.passed("markdown", change.position)
```

*Then* the card of the {node} holds {result}, every other line as it was  
  *And* the knowledge graph holds the nodes of `harness/graph/.context/change-log-persistence-model.md` as a read of the file does now  
  *And* the markdown format has passed the addition in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| member | declaration | node | result |
|--------|-------------|------|--------|
| property | `first_position: int` | class *ChangeLog* | `+ first_position: int` just after `+ last_position: int`, before `----` |
| operation | `after(position: int): list[NodeChange]` | class *ChangeLog* | `+ after(position: int): list[NodeChange]` just after `+ append(change: NodeChange): NodeChange` |
| property | `position: int` | class *NodeChange* | `------` and `+ position: int` under its description, at the end of the file |
| operation | `replay_on(graph: Graph): None` | class *NodeChange* | `------`, `----` and `+ replay_on(graph: Graph): None` under its description, at the end of the file |

#### Scenario Outline: A class's member is renamed or taken off by rendering its card again in its markdown file

*Given* the markdown format is active for the Clean Engineering practice  
  *And* `harness/graph/.context/change-log-persistence-model.md` holds the card of the class *ChangeLog*, its {member} `{declaration}` on it

```realization
// the markdown format is active
graph.active_formats = ["markdown"]
```

*When* the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool

```realization
node.persist(change)
  -> node.rendered(operation, member)
    -> MarkdownOoadClass.span_read(card) -> MarkdownOoadClass.span_render(read)
    -> OoadClass.span_edited(read, operation, arguments)
    -> NodeLines.rendered_over(before, after)
    -> MovedInGraph.read_again(path, parent)
  -> log.passed("markdown", change.position)
```

*Then* the card of the class *ChangeLog* holds {result}, every other line as it was, as the markdown format's adapter renders the edited class  
  *And* the knowledge graph holds the nodes of `harness/graph/.context/change-log-persistence-model.md` as a read of the file does now  
  *And* the markdown format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| edit | member | declaration | result |
|------|--------|-------------|--------|
| takes off | property | `last_position: int` | no `+ last_position: int` between `------` and `----` |
| takes off | operation | `append(change: NodeChange): NodeChange` | no `+ append(change: NodeChange): NodeChange` after `----` |
| renames to `add` | operation | `append(change: NodeChange): NodeChange` | `+ add(change: NodeChange): NodeChange` in place of `+ append(change: NodeChange): NodeChange` |
| renames to `first_position` | property | `last_position: int` | `+ first_position: int` in place of `+ last_position: int` |

#### Scenario Outline: A building block's members are added, renamed or taken off by rendering its card again in the domain model

*Given* the markdown format is active for the DDD practice's model  
  *And* `.context/domain-model.md` holds the card of the value object *OrderLine*, its property `price: Money` on it

*When* the **Agent** {edit} the value object *OrderLine* through its node tool

```realization
node.persist(change)
  -> node.rendered(operation, arguments)
    -> DomainClass.span_read(card) -> DomainClass.span_render(read)
    -> DomainClass.span_edited(read, operation, arguments)
    -> NodeLines.rendered_over(before, after)
    -> MovedInGraph.read_again(path, parent)
  -> log.passed("markdown", change.position)
```

*Then* the card of the value object *OrderLine* holds {result}, every other line as it was, as the markdown format's adapter renders the edited block  
  *And* the knowledge graph holds the nodes of `.context/domain-model.md` as a read of the file does now  
  *And* the markdown format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| edit | result |
|------|--------|
| adds the property `quantity: int` to | `+ quantity: int` just after `+ price: Money`, before `----` |
| renames to `cost` the property `price: Money` of | `+ cost: Money` in place of `+ price: Money` |
| takes off the property `price: Money` of | no `+ price: Money` |

#### Scenario: A building block renamed on its card is renamed in each card that types a member by it, as the graph links them

*Given* the markdown format is active for the DDD practice  
  *And* the root *Order*'s card types its property *lines* by the value object *OrderLine*, which the knowledge graph links to *OrderLine*  
*When* the **Agent** renames the value object *OrderLine* to *Line* through its node tool  
*Then* *Order*'s card types its property *lines* by *Line*  
  *And* the knowledge graph types the property *lines* by *Line*, as a read of the file does now

#### Scenario Outline: Each practice writes a fact of its node on the node's heading in its markdown file

*Given* the markdown format is active for the {practice} practice  
*When* the **Agent** {edit} the {node} through its node tool  
*Then* `{file}` writes {heading} as the {node}'s heading, every other line as it was  
  *And* the knowledge graph holds the fact as a read of the file does now  
  *And* the markdown format has passed the edit in the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++

#### Examples

| practice | edit | node | value | file | heading |
|----------|------|------|-------|------|---------|
| Clean Engineering | marks with stereotypes | class *ChangeLog* | Repository | `harness/graph/.context/change-log-persistence-model.md` | `## ChangeLog <<Repository>>` |
| Clean Engineering | gives base classes to | class *NodeChange* | ChangeLog | `harness/graph/.context/change-log-persistence-model.md` | `## NodeChange <<Value Object>> : ChangeLog` |
| DDD | makes an entity of | value object *OrderLine* | Entity | `.context/domain-model.md` | `#### OrderLine <<Entity>>` |
| DDD | makes the aggregate's root | value object *OrderLine* | Aggregate Root, Entity | `.context/domain-model.md` | `#### OrderLine <<Aggregate Root>> <<Entity>>` |
| DDD | makes a value object of | root *Order* | Value Object | `.context/domain-model.md` | `#### Order <<Value Object>>` |

#### Scenario: A rename markdown cannot write yet fails for markdown alone and keeps the change

*Given* the markdown format is active for the DDD practice's model, and python for its tactics, and `.context/domain-model.md` writes the repository *OrderRepository* as a block inside the card of its root *Order*, which markdown cannot rename yet  
*When* the **Agent** renames the repository *OrderRepository* its code declares, naming it by `ordering/order/order.py`  
*Then* the chat is sent a ++[Failed Write](../../../../harness/graph/.context/change-log-persistence-model.md#failedwrite-value-object)++ naming the rename, the markdown format and the code file  
  *And* `.context/domain-model.md` is as it was  
  *And* the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps the rename for the model's markdown while python has passed it

#### Scenario: A story renamed on the story map warns on every read while the folder of its old path keeps its story files

*Given* the **Agent** renamed the story *Open Story UI Side Panel From Chat Bar* to *Open Story UI Beside The Chat* on the story map, and its scenarios file and its story test in code still sit in the folder of its old path under `story_tests`
*When* the knowledge graph is built again from the files, as a full rebuild reads them
*Then* the story at its new path warns that the scenarios and the acceptance tests fidelities still keep it in the folder of its old path, found from the rename the ++[Change Log](../../../../harness/graph/.context/change-log-persistence-model.md#changelog)++ keeps by its paths alone  
  *And* once generating the scenarios has moved the story's files to the folder of its new path, the next read warns of the old folder no more
