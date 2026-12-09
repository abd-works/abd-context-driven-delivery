---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Edit Nodes In Practice Windows

Map: [story-map.md](../../../.context/story-map.md#e-edit-nodes-in-practice-windows). Model: [graph-model.md](../../../harness/graph/.context/graph-model.md).

The generic node editor: any pane adds, renames, removes and edits a node only as its practice's schema allows, through the practice's own operations, so every edit is a node edit the graph records and every format shows.

### Domain terms

- node schema: what a practice's `model/schema.yaml` allows a node of a type: its child types and its properties.
- [model node](../../../harness/graph/.context/graph-model.md#modelnode): a node of a practice's model on the knowledge graph, with the base edits every practice shares; `add_child` and `set_property` go through the practice's own type-safe operations.

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-12-09 | "KG needs to be extended to include adding/editing etc with allowed sub nodes with allowed properties, a generic node editor if you will"; "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
| The person, 2026-12-09 | "Add menu belongs on the node hierarchy, eg Add Child To, not the detail view" |
| `.context/main-sketch.md`, Edit Any Node In The Knowledge Graph | the scenarios below, sketched and accepted |

---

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
