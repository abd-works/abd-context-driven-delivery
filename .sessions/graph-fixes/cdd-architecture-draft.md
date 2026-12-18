# CDD architecture (draft, 2026-12-18)

A draft for the person to correct. It does not replace `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` until they say so.

## The chain, top to bottom

```
schema.yaml  →  Python domain class  →  MCP tool  →  generated TypeScript  →  base components  →  practice presentation  →  app
```

| Layer | Example for a story | Written | What it holds |
|---|---|---|---|
| 1. Node schema (YAML) | `cdd_guidance/practices/stories/model/schema.yaml` | By hand | Each node type (epic, story, scenario, step), its fields, what it can hold, what it belongs to, and the rules it carries. |
| 2. Python domain | `class Story` in `model/story_map.py` | By hand | Everything real: the node's data, its operations (`rename`, `new_scenario`, `remove`), and reading and writing each format. |
| 3. MCP tool | `story.rename` | Published by the installer from the Python class | The only way in. Every edit goes through it, alone or in `graph.batch`. |
| 4. Generated TypeScript | `story.ts` (data, client, adapter, routes), `story-views.tsx` | By the installer, every install | A typed copy of the Python class for the browser and the app's server. No decisions. |
| 5. Base components | `node-view.tsx`, `stories-node-view.tsx` | By the installer | Everything a node does on screen: loading, reading again, expanding, collapsing, edits drawn at once, saving state. The same for every app. When a practice's nodes need logic the generator cannot produce, the generated base is sub-typed once, by hand, in the practice's `web/` package, and every presentation builds on that sub-type. |
| 6. Practice presentation | `cdd_guidance/practices/stories/web/<app>/` | By hand, minimal, present even when empty | Only how one app shows this practice's nodes: a card, a tree line, an icon, the order of children. |
| 7. App | `panel/apps/<app>/` | By hand | Only the page and where its panes sit. No node loading, no node state, no story logic. |

The knowledge graph sits beside layers 2 and 3. There is one for each repository checkout. A practice reads its files into it, a session narrows it by paths, and every app reads nodes from it.

## Every practice follows this

The chain and the folders below are the same for every practice that has nodes in the knowledge graph: Stories, DDD, UX, BDD and Clean Engineering. Stories is only the example. Each has its own `model/schema.yaml`, its Python node classes, its node tools, its generated files in `cdd_guidance/practices/<practice>/web/`, and one presentation folder for each app, present even when empty:

| Practice | Web package | Presentation folders |
|---|---|---|
| Stories | `cdd_guidance/practices/stories/web/` | `story_ui/`, `knowledge_graph/`, `story_explorer/`, `content_viewer/`, `file_explorer/` |
| DDD | `cdd_guidance/practices/ddd/web/` | `knowledge_graph/`, `content_viewer/`, `file_explorer/`, and one for each app that shows its nodes |
| UX | `cdd_guidance/practices/ux/web/` | the same |
| BDD | `cdd_guidance/practices/bdd/web/` | the same |
| Clean Engineering | `cdd_guidance/practices/clean_engineering/web/` | the same |

An app that shows several practices, as the Knowledge Graph, the File Explorer and the Content Viewer do, takes each practice's nodes from that practice's own presentation folder for it. A practice added later gets the same folders from its first install.

## Folders of a practice's web package (Stories as the example)

| Folder | Holds |
|---|---|
| `cdd_guidance/practices/stories/web/` | The generated files for Stories nodes, in a sub-package of their own so they are easy to see. |
| `web/story_ui/` | The Story UI's presentation of Stories nodes. |
| `web/knowledge_graph/` | The Knowledge Graph's presentation of Stories nodes, possibly only the order of children or the icon. |
| `web/story_explorer/` | The UX mockup story explorer's presentation. |
| `web/content_viewer/` | The Content Viewer's presentation, when it needs its own. |
| `web/file_explorer/` | The File Explorer's presentation, when it needs its own. |

The apps themselves go in `panel/apps/<app>/`, such as `panel/apps/story_explorer/`, never in a practice.

Every presentation is built from the start, even when empty, so adding bespoke rendering later changes one file and no app's imports.

## Rules

- A decision is made once, in Python. TypeScript never decides.
- Loading, reading again, expanding, collapsing and a node's state belong to the base components, never to an app. The person, 2026-12-17: "ALL LOADING ETC is the repsonsiblity of the NODES".
- Nodes are joined by path and identity, never by name.
- Each format (markdown, drawio, whiteboard, code) is its own editable source; an edit is one event in the change log and reaches every format.
- An app imports the practice presentation, never the generated files.
- If managing a practice's nodes needs logic the generator cannot produce, the generated views and clients stay private and one hand-written sub-type of each wraps it, at layer 5; every presentation uses the sub-type.
- Logic never sits in a practice presentation (layer 6). Logic two presentations would both need, such as the Story UI's and the Knowledge Graph's, goes in the layer 5 sub-type, because logic written in two presentations is fixed in one and left broken in the other. A presentation holds drawing and layout only.
- Layers 4 and 5 are never edited by hand.

## Where today's code differs

- Layer 4 and 5 files are in `.claude/language-adapters/typescript/`, which git ignores, not in `practices/stories/web/`.
- Layer 6 does not exist as folders; the Story UI's is inside `cdd_guidance/practices/stories/client/story_editor/`, with the whole app.
- Loading, expanding and collapsing are written in each app (`graph-load.ts` and the explorer classes in the Knowledge Graph; `story-map-client.ts` and `story-map-node-reading.ts` in the Story UI), not in the base.
- The base's override points (`NodeViewParts`) cover only the saving view, the read view and what the person entered.
- Each node's own generated view (`StoryViewGenerated`) is used by no app.
- The architecture document says `model/rules.yaml` names each node's rules; in Stories the rules are in `schema.yaml` and there is no `rules.yaml`.

## Open

- Whether story management needs bespoke logic in the generated views or clients: not checked. It needs a read of `story-map-views.tsx` (about 2,600 lines) and the files beside it, sorted into presentation, could be generated, and logic that belongs in Python.

---

# More detail

Everything above is the part to read first. The sections below are taken from the original `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`, and each was checked against the code on 2026-12-18 before it was kept.

## The YAML node schema: what it is for

`model/schema.yaml` is where a practice says what its part of the knowledge graph is allowed to hold. Everything after it in the chain works on the node types it declares. For a story it says:

```yaml
story:
  fidelity: story_map
  belongsTo: [subEpic | epic]
  story_type: "user" | "system" | "technical"
  scenarios: [scenario]
  invokes?: [operation | property]
  shownOn?: [screen]
  where:
    - scenarios count 0..7
  rules:
    - verb-noun-format
    - story-name-captures-system-mechanic
```

| What the schema declares | What reads it | What it gives |
|---|---|---|
| Each node type and its fields | `harness/graph/kind_schema.py`, `harness/guidance/schema.py` | The kinds of node the practice's reading may put in the graph. A node type the schema does not declare carries no rules, so its problems are never reported. |
| What a node holds and belongs to, and its links to other practices' nodes (`invokes`, `shownOn`) | `harness/graph/schema_edges.py`, `declared_links.py` | The edges of the graph: a story under a sub-epic, a step calling an operation, a story shown on a screen. |
| `rules:` under each type | `harness/graph/schema_rules.py` | Which rules validate runs on each node, and so every violation count a page shows. |
| `where:` | the same | The limits a node is held to, such as how many scenarios a story may have. |
| `written:` | `harness/guidance/written_blocks.py` | Which relations the practice's files write as links. |
| `fidelity:` | the graph's filters | Which fidelity, and so which stage, a node counts under. |

So the schema is the one statement of a practice's model that the graph, the rules and the filters all read. The Python node classes then say what may be done to each node: its operations, and which fields and children are editable (`editable_fields`, `child_kinds`, `movable_under`). The node tools together must cover every edit of what the schema holds.

**What is made from the YAML, checked in the code on 2026-12-18.** Almost nothing, and the installer never reads it (no file of `harness/installation`, `harness/mcp` or `harness/agent_tools` names the schema). The one exception is a node's link tools: `link`, `unlink` and `relink` are made on a node class from the `written:` blocks of its types in the schema (`DeclaredTools` in `harness/graph/declared_tools.py`, reading through `KindSchema` and `WrittenBlocks`), which is why a step, an example and an increment have them and a story does not. Every other node tool is made from what the Python class declares: `edit_field` from `editable_fields`, `new_<type>` from `child_kinds`, `move_under` from `movable_under`, `move_before` and `remove` from `ordered_under`. The TypeScript is generated from the Python classes and their tools, never from the YAML.

A practice's schema is not strict YAML: it opens with a bare line such as `[epic | increment]` naming its top collection, and a value may be a `[a | b]` list. `harness/guidance/schema.py` is the one reader of that format. A `rules.yaml` is an overlay pattern's file, not a practice's.

## Agentic operations and agentic instructions: how the installer makes tools, skills and commands

Nothing a chat or an app calls is written by hand. A Python class is marked as a set of tools, each operation on it is marked for how it is published, and the installer walks those marks and writes every channel from them.

| Mark on the Python | Where it is defined | What the installer publishes |
|---|---|---|
| `@agent_toolset` on a class | `harness/agent_tools/agent_tools.py` | The class as a set of tools, named after the object it acts on, such as `story`. |
| `@agent_tool` on an operation | the same | An agentic operation: something the agent runs, such as `story.rename`. |
| `@agent_instructions` on an operation | the same | Agentic instructions: text the agent is handed to follow, such as a fidelity's guidance and rules. |
| `@mcp` | `harness/mcp/mcp_annotations.py` | The operation as an MCP tool on the cdd server. |
| `@skill`, `@command`, `@rules` | `harness/installation/files.py` | A skill, a slash command, or an always-on rules file in the IDE's install folder. |
| `@hook` | `harness/hooks/hooks.py` | A hook the IDE runs on an event, such as before a file is edited. |
| `@noDeploy` | `harness/annotations/annotation.py` | Nothing: the operation stays inside Python. |
| `@language_adapter`, `@data_field`, `@identity`, `@edits` | `harness/installation` | The typed TypeScript: data, client, adapter, routes and views. |

On the story's node class each edit is written once and marked `@mcp @agent_tool`, and from that one operation the installer makes the MCP tool `story.rename`, its entry in `graph.batch`, and the generated `StoryClientGenerated.rename`, `StoryAdapter.rename`, `StoryEdits.rename` and route. The installed files (`.claude/`, `.cursor/`, `.mcp.json`) are never edited: change the Python, then install again.

## One edit, followed from the page to Python

Renaming a story reads the same at every layer, so anyone can follow it by searching one word.

| Layer | Name in the code | File |
|---|---|---|
| Browser | `StoryClientGenerated.rename(name)` | `practices/stories/model/story.ts` (generated) |
| Route | `POST /story/:file/:read_path/rename` | `storyRoutes` in the same file |
| App's server | `StoryAdapter.rename(name)` | the same file |
| MCP tool | `story.rename` | published from the Python class |
| Python | `rename(name)` on the story's node class | `cdd_guidance/practices/stories/model/story_map.py` |

A node edit sent from a page goes as one entry of `graph.batch`, built by `StoryEdits.rename(name)`, which gives `{ tool: 'story.rename', arguments: { file, read_path, name } }`. A node is named by its file and its path, never by its name.

## What a practice is made of

| Part | File | What it is |
|---|---|---|
| Practice class | `cdd_guidance/practices/{practice}/{practice}.py` | A thin class that names the practice, its formats (`format_adapters`) and its reading. It holds no prose. |
| Practice document | `{practice}.md` beside the class | All the practice's prose: Overview, Guidance, Shared rules, and each fidelity with its rules. |
| Node schema | `model/schema.yaml` | The node types, their fields, what each holds and belongs to, and the rules each carries. All five practices have one. |
| Model | `model/*.py` | The practice's domain model in code, built on the base model node (`ModelNode`, `harness/graph/model_node.py`). |
| Graph reading | `model/graph_reading.py` or `reading/graph_reading.py` | The practice's `PracticeReading`: how the practice's files become nodes of the knowledge graph. All five practices have one. |
| Knowledge graph | `harness/graph/` | One graph for each repository checkout (`CheckoutGraph`, `space/session/checkout_graph.py`). |
| MCP tool | operations on the domain classes | The one way in for a skill, an agent, a Claude Code mod and a web page. |
| Language adapter | generated by the installer | The typed classes another language reaches the tools through. TypeScript is the first. |

## The knowledge graph

- **One for each repository checkout, never one for each session.** A session holds that same graph and only narrows what it shows by paths, areas, practices and node types (the person, 2026-12-18).
- **Load:** the graph reads each practice's files through that practice's reading. A view, an action or a render asks for the model the graph holds and never parses a file itself.
- **Save:** a change is a node edit, kept in the change log and written to the node's own lines in each format. A file's text is never written by hand in its place.
- **Render:** the Render action draws from the model the graph holds and keeps every line a file already held.

## Every way in reaches the same tool

A person typing a slash command, an agent calling a tool, and a person pressing a button in an app all reach one MCP tool, and the tool calls one Python operation. Because they share the tool, what a page shows and what the agent does cannot disagree.

Every MCP call is made on the app's server, never in the browser: the browser asks the app's server, and the server calls the cdd server.

## Two kinds of generated view

One fact says which kind a class gets: whether it is a practice node class, one whose nodes the knowledge graph holds.

- **A practice node's view** has the whole chain behind it: the YAML schema, the base model node, the practice's model, the generated client, and the view, built on the practice's generated base view, which builds on the base node view.
- **A plain object's view**, such as a session's, a ticket's or the prompt queue's, has none of that chain: only the object's generated client and a view over it.

The person, 2026-12-16: "just stop confusing a node object model with a vanilla obj etc model one has yaml, base node model, practice specific base etc. the others don't".

## Node edits are drawn at once

Every view that edits a node sends the edit through the one shared sending (`EditSending`, implemented by `DrawnEdits`, in the generated `harness/graph/drawn-edits.ts`). The edit is drawn the moment it is sent, then kept or taken back by the graph's answer, and the view says Saving, Saved, or why it was not saved.

The graph's answer says where the node now is. `graph.batch` answers each node an edit made and each node a rename or move changed, with the path and file its tools name it by, and the view takes the node from that answer, so the next edit names the node where it is.

## Python states what other languages read

The Python class itself says what the generated TypeScript holds, with decorators from `harness/installation`:

- `@language_adapter` on a class an app needs as data.
- `@data_field` under `@property` on each value that belongs in the object's data.
- `@identity` on what names one object.
- `@edits("field")` on an operation whose argument changes a field of another name.

A field is editable in a view only where a Python operation changes it. A field no operation changes is shown read-only, because only Python decides it.

## File access, for the agent and for an app, is controlled by the session

Two things decide which files the agent or an app may read and write, and both belong to the session.

- **The session's file manager decides which folders.** `FileManager` (`space/session/files/file_manager.py`) lists, reads and saves files only under the session's folders: its workpath and the folder each of its practices works in. Any other path is refused with `PathOutsideRootsError`. The agent reaches it through the tools `file-manager.list`, `file-manager.read`, `file-manager.write`, `session.read_file` and `session.write_file`, and an app through the same tools, so the one check is written once.
- **The practice decides how a model file is changed.** A model file, such as `.context/story-map.md` or a scenarios file, is changed through its node tools. When the project sets `"refuse_hand_edits": true` in `.context/config.json`, the agent's Edit or Write of such a file is refused before it runs, by the hook `refuse_hand_edit` on `PracticeGuidance` (`harness/guidance/guidance.py`), and the refusal names the node tools to use. A person's own edits in their editor are never refused.

A Python field that holds a file is marked `Annotated[str, SourceFile]`, so every view opens it the same way.

## Long calls, progress and failure

- **A call is answered within 10 seconds.** The cdd server waits 10 seconds for a call (`CALL_SECONDS = 10`, `harness/mcp/mcp_server.py`, whose comment reads "How long a chat waits for a call before it hears that the call is still running"). After that it answers `still_running`, with the tool's name and the seconds so far, and the call goes on running on the server; asking again with the same arguments gets its answer.
- **A wait of 10 seconds or more is a failure**, even when the call ends well, because it stops somebody's work. It is fixed in Python, never by waiting longer.
- **Only an operation marked `@long_call` may take longer**, up to 600 seconds (`LONG_CALL_SECONDS = 600`, `harness/mcp/mcp_address.py`: "The wait for an operation annotated `@long_call`"). That is for work that takes minutes by its nature, such as a check of the whole repository.
- **The generated connection asks again by itself.** `cdd-connection.ts` asks up to 60 times for a call the server says is still running (`STILL_RUNNING_ASKS = 60`), then raises `CddToolError`. Its own longest wait for one request is 600,000 milliseconds (`LONGEST_TOOL_MILLISECONDS`), which is the limit for a long call, not what an ordinary call is given.
- **A long operation says what it is doing.** Python calls `report_progress` (`harness/agent_tools/progress.py`), and a page shows the steps with `ProgressViewGenerated`.
- **A failed call is told, never hidden.** The connection raises `CddToolError` for a failed tool and `CddNotConnectedError` when the cdd server cannot be reached.
