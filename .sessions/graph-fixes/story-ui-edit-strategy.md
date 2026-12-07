# Story UI edit and load strategy

Card [d18804959547]. The person's rule: rules and violations are read once; each edit reads and writes only the exact
text it changes, never whole files and never the files related to them. The Story UI shows no violations, so it
never needs rules run; a person who wants them run again asks (validate).

## Load: once

- **Opening the map** holds the saved graph (`graph.json`) as it is, with the rule results it was saved with. No rule runs.
- **A story file changed outside the Story UI** (by hand, by an agent) is read alone, as text into its own nodes. The
  files related to it, such as every story test beside the map, are not read with it, and no rule runs on it.
- **Code** is never read for the Story UI (done: 95cabf376, 72124ed0c).

## Edit: the exact text out, the exact node in

Every edit kind is one pair:

1. **Text:** the lines of the one node it changes, written in its one file (a heading renamed, a description's lines,
   a node's lines moved, a heading added, a node's lines removed, a line in the thin slice). Nothing else is read or
   rendered.
2. **Graph:** the same change made on that node in the graph (its name, description, place, a node added, a node
   removed). Nothing is read back from the file.

Then the edit answers. Nothing else runs before the answer:

- no rules;
- no file read back;
- no related file read;
- no whole render;
- no `graph.json` write.

## After the answer

- **`graph.json`** is written once the edit has answered, not as part of it, and only once if several edits come
  close together.
- **The drawio** and any other chosen format are drawn after the answer, from the graph.
- **Rules** run again only when the person asks: validate, or a re-check button.

## Where today's code breaks this

| Step of a save today | Where | Breaks |
|---|---|---|
| Every edit first makes the graph current, reading changed story files and running rules on them | `OpenedStoryMap.shown` → `SessionGraph.current_of` → `GraphReads._refresh` (a build runs the practice's rules) | rules on load |
| A file read is read with every story file related to it | `StoriesReading.read_with` | related files |
| The edit renders the whole map, and every format chosen, over the file | `OpenedStoryMap._written` (Render action) | whole file |
| Other files holding a changed node are rendered whole too, such as a scenarios file | `OpenedStoryMap._others_holding` | related files |
| Only rename, description and move change the graph in place; every other edit reads its files back, with their related files, and runs rules | `_read_saved` → `SessionGraph.read_again` | read back, rules |
| The map is compared with what the graph read back | `_refuse_unless_read_back` | read back |
| The map is shown again, making the graph current again | `save` → `shown` | rules on load |
| The whole 41 MB graph is written before the next call can use it | `GraphReads._save_after_answer` | whole graph write |

Move already works close to the rule (`save_moved`: `MovedLines` for the text, `changed_in_place` for the graph). The
plan is to make every edit kind take that path, then take away the reads, renders and rule runs listed above.

## Design: each node holds its own change

This design is the cdd-architecture pattern (`cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`) applied to
story edits. Its rules it follows: `model-wraps-the-graph`, `edits-live-on-the-base-node`, `file-text-kept-once`,
`writes-go-through-render-or-node-lines`, `model-comes-from-the-reading`, `views-read-the-session-graph`,
`render-draws-from-the-graph`, `domain-lives-in-python`, `one-line-to-the-domain`, `tool-stays-thin` and
`same-verb-across-layers`.

Generate and validate the code with:

- **Clean Engineering model** (`clean-engineering-model`): the classes and operations of the three layers below, with
  their invariants and interactions, before any code.
- **Stories acceptance tests** (`stories-acceptance-tests`): each edit kind as a story test, red before the code, in
  `story_tests/` beside the Story UI's other story tests, and in `story_map_edits_spec` for the unit tier.
- **Clean Engineering code** (`clean-engineering-code`): the code itself, then validate with these three and with
  cdd-architecture, on the files written.

The person's design (2026-12-07): the knowledge graph's story nodes are responsible for their own edits. Today one
class, `OpenedStoryMap`, decides for every kind of edit how to save it, and two helpers it drives, `MovedLines` (the
text) and `MovedInGraph` (the graph), each know every kind. That puts every edit kind's logic in three places, none of
them the node. It moves onto the nodes, in three layers:

| Layer | Class | Holds |
|---|---|---|
| Knowledge graph node | `Node` (`harness/graph`), with a file's text kept once per graph (`FileText`) | Its own lines in its file: read them from the kept text, write them over, take them out, put lines in after them; and every other node of that file moved by as many lines as the write added or took out. Nothing about stories. |
| Story node | `StoryNode`, `Epic`, `Story`, `Scenario`, `Step`, `Increment` (`story_map.py`) | Each edit as one operation on the node: `rename`, `edit_description`, `move_before`, `move_under`, `remove`, `new_epic`, `new_story`, `new_scenario`, `new_step`, `add_story` / `remove_story` on an increment. Each checks what it may do, changes itself in the model and in the graph (its name and graph id, its description fact, its edges under its parent, its parent's child count), then asks its format to write it. |
| Format node | `MarkdownEpic`, `MarkdownStory`, `MarkdownScenario` (`markdown/nodes.py`), and later the other formats' nodes | How the node is written in its format: its heading line for a rename, the lines under its heading for a description, its block of lines for a move or a removal (headings raised or lowered), the heading line a new child is written on. It writes them through its graph node's lines, never by rendering the whole file. |

The graph holds the nodes; the typed model is a wrapper over them. Given the graph, the root model object (`StoryMap`)
is created or loaded on it, as `UxMap.create(graph)` already is, and each model object stands on the graph's own node:
a story's name, description, place and parts are the graph node's, and an operation on the model changes that node.
The graph itself does not change: restore keeps its plain nodes, since the wrapper is what types them.

Today `GraphStoryMap` (`_epic`, `_story`) builds a detached copy of each epic and story from the graph's nodes for a
tool to edit, and `OpenedStoryMap` saves the copy by rendering whole files. The story map a tool loads becomes the
wrapper instead, so `story.rename` on a markdown map runs `MarkdownStory.rename` on the graph's node.

The general edit operations sit on the base `ModelNode`, since every practice's model shares them: rename, edit a
field, delete, move before a sibling, add under a parent, and its own lines in its file. The story nodes add the
type-safe operations the story map allows, each built on those base edits, such as `Epic.add_sub_epic(sub_epic)` and
`Story.add_scenario(scenario)`, so a caller can only make changes a story map permits; checking the nodes and returning
violations from them comes later. The markdown node adds only how markdown writes the lines.

A format with no node classes of its own yet keeps today's whole save, so nothing breaks while the formats move over
one by one.

The generated typed adapters and clients (`StoryAdapter`, `StoryClientGenerated`, ...) stay one line to the domain, as
cdd-architecture's `one-line-to-the-domain` asks: one adapter operation, one MCP tool, one node operation.

What goes away once every kind has moved: `OpenedStoryMap.save` and its `save_*` variants, `_written`, `_read_saved`,
`_refuse_unless_read_back`, `_others_holding`, `NodeChanges`, `MovedInGraph` and `MovedLines` (their logic lives on the
nodes), and the graph read back and rule run after each edit.

Order of work, one edit kind at a time, each test first (Flow B: `story_map_edits_spec` and the heavy
`story_map_edits_through_graph_heavy_spec` already run every edit through the graph):

0. Restore makes the typed story nodes; a tool edits the graph's own node, with no `GraphStoryMap` copy.
1. `FileText` and the line edits on the knowledge graph node.
2. Rename (heading line), then description (lines under the heading).
3. Move before and move under (block of lines).
4. Remove, then add (epic, sub-epic, story, scenario, step).
5. Increments (thin slice lines).

Nova's in-place add through `OpenedStoryMap` (uncommitted, 23 examples red) is set aside as a patch, since the add
moves onto the nodes in step 4.
