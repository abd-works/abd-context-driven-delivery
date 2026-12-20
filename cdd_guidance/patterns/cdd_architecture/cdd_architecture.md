## Overview

A draft for the person to correct.

### The chain, top to bottom

```
schema.yaml  →  Python domain class  →  MCP tool  →  generated TypeScript  →  base components  →  practice presentation  →  app
```

| Layer | Example for a story | Written | What it holds |
|---|---|---|---|
| 1. Node schema (YAML) | `cdd_guidance/practices/stories/model/schema.yaml` | By hand | Each node type (epic, story, scenario, step), its fields, what it can hold, what it belongs to, and the rules it carries. |
| 2. Python domain | `class Story` in `model/story_map.py` | By hand | Everything real: the node's data, its operations (`rename`, `new_scenario`, `remove`), and reading and writing each format. |
| 3. MCP tool | `story.rename` | Published by the installer from the Python class | The only way in. Every edit goes through it, alone or in `graph.batch`. |
| 4. Generated TypeScript | `story.ts` (data, client, adapter, routes), `story-views.tsx` | By the installer, every install | A typed copy of the Python class for the browser and the app's server. No decisions. |
| 5. Base components | `node-view.tsx`, `root-shown-whole.ts` (templates the installer writes); `story-map-client.ts` (the Stories sub-type) | The templates by hand in `harness/installation/templates/typescript/`, installed as `@cdd/...`; a practice's sub-type by hand in its `web/` | Everything a node does on screen: loading, reading again, expanding, collapsing, edits drawn at once, saving state. The same for every app. When a practice's nodes need logic the generator cannot produce, one hand-written class sits in the practice's `web/` package, and every presentation builds on it. It may sub-type the practice's generated client or wrap it, as `StoryMapClient` sub-types the base's `RootShownWhole` and wraps `StoryMapClientGenerated`. |
| 6. Practice presentation | `cdd_guidance/practices/stories/web/<app>/` | By hand, minimal, present even when empty | Only how one app shows this practice's nodes: a card, a tree line, an icon, the order of children. |
| 7. App | `panel/apps/<app>/` | By hand | Only the page and where its panes sit. No node loading, no node state, no story logic. |

The knowledge graph sits beside layers 2 and 3. There is one for each repository checkout. A practice reads its files into it, a session narrows it by paths, and every app reads nodes from it.

### Domain-oriented packaging: every package's TypeScript sits beside its Python

Every Python package with TypeScript of its own keeps it in one web package beside it, `<package>/web/`, a practice's (`cdd_guidance/practices/stories/web/`) or a domain package's (`space/session/web/`) alike, so the person, the Files app and the knowledge graph find a class's code where its Python is:

| Folder | Holds |
|---|---|
| `<package>/web/generated/` | What the install generates from the package's Python: each object's data, model, client, adapter, edits, routes and views. Each install writes it, and git ignores it. |
| `<package>/web/` | What is kept by hand: the one sub-type of each generated class that needs logic, which imports it as `./generated/<object>`. |
| `<package>/web/<app>/` | Each app's presentation of the package's objects. |

Only what every package shares (the connection, the shared views and the node views every practice's are built on) stays in the install folder's `language-adapters/typescript/`, reached as `@cdd/...`. The apps themselves are in `panel/apps/<app>/`, and a node package with a `package.json` of its own, such as the board's `space/kanban/app/`, keeps its own layout. The rule `typescript-in-its-web-package` reports hand-written TypeScript elsewhere in a package and a generated file outside a `web/generated/` folder.

### Every practice follows this

The chain and the folders below are the same for every practice that has nodes in the knowledge graph: Stories, DDD, UX, BDD and Clean Engineering. Stories is only the example. Each has its own `model/schema.yaml`, its Python node classes, its node tools, its generated files in `cdd_guidance/practices/<practice>/web/`, and one presentation folder for each app, present even when empty:

| Practice | Web package | Presentation folders |
|---|---|---|
| Stories | `cdd_guidance/practices/stories/web/` | `story_ui/`, `knowledge_graph/`, `content_viewer/`, `file_explorer/`, `story_explorer/` |
| DDD | `cdd_guidance/practices/ddd/web/` | `knowledge_graph/`, `content_viewer/`, `file_explorer/`, and one for each app that shows its nodes |
| UX | `cdd_guidance/practices/ux/web/` | the same |
| BDD | `cdd_guidance/practices/bdd/web/` | the same |
| Clean Engineering | `cdd_guidance/practices/clean_engineering/web/` | the same |

An app that shows several practices, as the Knowledge Graph, the File Explorer and the Content Viewer do, takes each practice's nodes from that practice's own presentation folder for it. A practice added later gets the same folders from its first install.

The story explorer is drawn by Python on the UX practice's design canvas today (`ux.render_story_canvas`, `cdd_guidance/practices/ux/model/claude_design/`) and reads no practice's `web/` package. Its presentation folder, `web/story_explorer/`, is there in every practice, empty, for when it draws through node views.

### Folders of a practice's web package (Stories as the example)

| Folder | Holds |
|---|---|
| `cdd_guidance/practices/stories/web/generated/` | The generated files for Stories nodes, in a sub-package of their own so they are easy to see. Each install writes them and git ignores them. |
| `web/story_ui/` | The Story UI's presentation of Stories nodes. |
| `web/knowledge_graph/` | The Knowledge Graph's presentation of Stories nodes, possibly only the order of children or the icon. |
| `web/content_viewer/` | The Content Viewer's presentation, when it needs its own. |
| `web/file_explorer/` | The File Explorer's presentation, when it needs its own. |

The apps themselves go in `panel/apps/<app>/`, such as `panel/apps/story_ui/` or `panel/apps/knowledge_graph/`, never in a practice.

Every presentation is built from the start, even when empty, so adding bespoke rendering later changes one file and no app's imports.

### Rules

- A decision is made once, in Python. TypeScript never decides.
- Loading, reading again, expanding, collapsing and a node's state belong to the base components, never to an app. The person, 2026-12-17: "ALL LOADING ETC is the repsonsiblity of the NODES".
- Nodes are joined by path and identity, never by name.
- Each format (markdown, drawio, whiteboard, code) is its own editable source; an edit is one event in the change log and reaches every format.
- An app's file may import a generated client or view to instantiate or place it; it holds no logic of a node, and imports a practice's nodes through that practice's presentation, never from its `web/generated/` folder.
- If managing a practice's nodes needs logic the generator cannot produce, the generated views and clients stay private and one hand-written sub-type of each wraps it, at layer 5; every presentation uses the sub-type.
- Logic never sits in a practice presentation (layer 6). Logic two presentations would both need, such as the Story UI's and the Knowledge Graph's, goes in the layer 5 sub-type, because logic written in two presentations is fixed in one and left broken in the other. A presentation holds drawing and layout only.
- Layers 4 and 5 are never edited by hand.
- A package's TypeScript sits in its web package: generated in `web/generated/`, kept by hand in `web/`, each app's presentation in `web/<app>/`.

### Where today's code differs

- A practice's layer 4 files and its generated base view are in its web package's `generated/` folder, `cdd_guidance/practices/stories/web/generated/`, which git ignores; the practice's web package imports them as `./generated/...`, never an app, and they reach what every practice shares (the base node view, the connection, the shared views) in `.claude/language-adapters/typescript/` as `@cdd/...`. Every practice has a presentation folder for each app: the Stories practice's `story_ui/` holds the Story UI's presentation, each other folder an `index.ts`, and the Knowledge Graph, the File Explorer, the Content Viewer and the Node Editor take each practice's node views from its folder for them (`practice-node-views.ts` in each app's folder). An app's server takes each practice's node routes from the practice's `web/served.ts` (`STORIES_NODE_ROUTES` and the like, which the installer lists in `generated/{practice}-node-routes.ts`), and every page follows the windows hub through the base's `@cdd/harness/windows/window-sync`. `apps_hold_only_their_page_spec.py`, beside this document, fails when an app's file imports from a practice's `web/generated/` folder, reads a node of the session's graph or names a cdd tool, and when an app's test imports from `web/generated/` or imports no file of an app (an app's file may import a generated client or view through `@cdd/` to instantiate or place it): a test of a base component sits beside its template in `harness/installation/templates/typescript/` (run by the guidance panel's vitest), and a test of a practice's generated or hand-written classes in that practice's `web/` (run by the Story UI's).
- The apps in `panel/apps/` so far: the Story UI (`panel/apps/story_ui/`), whose presentation of Stories nodes is in `cdd_guidance/practices/stories/web/story_ui/`; the guidance page (`panel/apps/guidance_panel/`), one served page with its server and what its panes share; and its panes, the Knowledge Graph (`panel/apps/knowledge_graph/`), the File Explorer (`panel/apps/file_explorer/`), the Content Viewer (`panel/apps/content_viewer/`) and the Node Editor (`panel/apps/node_editor/`), each in a folder of its own, built, served and tested with that page: its `vite.config.ts` and `tsconfig.json` take them in, and they reach what the page shares by `@guidance-panel/`.
- The architecture overlay makes a node of each TypeScript file's layer outside Python, declared in `practices/clean_engineering/model/schema.yaml` beside this document: `archGeneratedFile` (layer 4), `archBaseComponent` (layer 5, every hand-written file of a practice's `web/`, in any sub-folder, that is neither generated nor a presentation; the templates every practice shares are not scanned), `archPracticePresentation` (layer 6) and `archApp` (layer 7), and `archMisplacedScript`, a TypeScript file outside the apps that sits outside its package's web package (`typescript-in-its-web-package`; on 2026-12-20 it reports one file, the fixture `cdd_guidance/patterns/lern_domain_driven/practices/stories/model/claude_design/canvas-fixtures.ts`). A file in any package's `web/generated/` is an `archGeneratedFile`. `model/rules.yaml` gives each the Shared rules of its layer, and the checked ones (`generated-is-never-edited`, `base-components-own-node-behaviour`, `presentation-holds-no-logic`, `app-holds-page-and-layout-only`, `app-imports-the-presentation`) report a file holding what belongs to another layer when validate runs with the overlay, and `logic-is-sub-typed-once` reports a second sub-type of one generated class in a practice; `presentations-built-even-when-empty` is named there for a judge. In an app's file, `app-holds-page-and-layout-only` reports a node read or a tool named, a call of a node's generated client, a store of nodes, a read on a timer or on the window's return, and a route posted by hand; it knows every node toolset from the node classes, and which data types carry nodes and which operations read them from the generated models: a read is an operation of a generated client that is no node's, such as the session's, whose answer carries a node or where nodes are (their practice and path). No such read is an app's to make, since loading belongs to the base components; an operation that answers neither, such as the session's show or the graph filter's choices, is the panel's own. With no generated model, as on a fresh checkout before an install, it says so once and names the install, in place of checking with fewer types. A test file becomes no node.
- Node logic left in an app, as the overlay reports it, 11 lines in 6 files: the File Explorer's graph sends an edit through the graph's generated client itself (`panel/apps/guidance_panel/shared/files/files-graph.ts` 218); the Content Viewer posts the page-files route by hand (`shared/files/page-frames.ts` 45); the source view keeps the nodes it reached in a store of its own (`shared/source/reached-members.ts` 15); and the Files store keeps nodes the session read, in five members of its state: a linked file, the graph view's trees, the open file, the files open beside it and the members each file reaches (`shared/files/files-state.ts` 18, 25, 66, 86 and 90); the open file is read through the session's client (`shared/files/file-callouts.ts` 28 and 34); and a file is added to an area through it, whose answer names the nodes added (`shared/files/session-areas.ts` 33). An open file holds nodes because each step's callout carries the node it calls. The overlay knows which data types carry nodes from the generated models the apps compile against. `.context/cdd-architecture-exceptions.md` lists every exception found in the apps.
- The base's override points (`NodeViewParts`) cover only the saving view, the read view and what the person entered.
- Each node's own generated view (`StoryViewGenerated`) is used by no app.

---

## Guidance


### The YAML node schema: what it is for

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

### Agentic operations and agentic instructions: how the installer makes tools, skills and commands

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

### One edit, followed from the page to Python

Renaming a story reads the same at every layer, so anyone can follow it by searching one word.

| Layer | Name in the code | File |
|---|---|---|
| Browser | `StoryClientGenerated.rename(name)` | `practices/stories/model/story.ts` (generated) |
| Route | `POST /story/:file/:read_path/rename` | `storyRoutes` in the same file |
| App's server | `StoryAdapter.rename(name)` | the same file |
| MCP tool | `story.rename` | published from the Python class |
| Python | `rename(name)` on the story's node class | `cdd_guidance/practices/stories/model/story_map.py` |

A node edit sent from a page goes as one entry of `graph.batch`, built by `StoryEdits.rename(name)`, which gives `{ tool: 'story.rename', arguments: { file, read_path, name } }`. A node is named by its file and its path, never by its name.

### What a practice is made of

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

### The knowledge graph

- **One for each repository checkout, never one for each session.** A session holds that same graph and only narrows what it shows by paths, areas, practices and node types (the person, 2026-12-18).
- **Load:** the graph reads each practice's files through that practice's reading. A view, an action or a render asks for the model the graph holds and never parses a file itself.
- **Save:** a change is a node edit, kept in the change log and written to the node's own lines in each format. A file's text is never written by hand in its place.
- **Render:** the Render action draws from the model the graph holds and keeps every line a file already held.

### Every way in reaches the same tool

A person typing a slash command, an agent calling a tool, and a person pressing a button in an app all reach one MCP tool, and the tool calls one Python operation. Because they share the tool, what a page shows and what the agent does cannot disagree.

Every MCP call is made on the app's server, never in the browser: the browser asks the app's server, and the server calls the cdd server.

### Two kinds of generated view

One fact says which kind a class gets: whether it is a practice node class, one whose nodes the knowledge graph holds.

- **A practice node's view** has the whole chain behind it: the YAML schema, the base model node, the practice's model, the generated client, and the view, built on the practice's generated base view, which builds on the base node view.
- **A plain object's view**, such as a session's, a ticket's or the prompt queue's, has none of that chain: only the object's generated client and a view over it.

The person, 2026-12-16: "just stop confusing a node object model with a vanilla obj etc model one has yaml, base node model, practice specific base etc. the others don't".

### Node edits are drawn at once

Every view that edits a node sends the edit through the one shared sending (`EditSending`, implemented by `DrawnEdits`, in the generated `harness/graph/drawn-edits.ts`). The edit is drawn the moment it is sent, then kept or taken back by the graph's answer, and the view says Saving, Saved, or why it was not saved.

The graph's answer says where the node now is. `graph.batch` answers each node an edit made and each node a rename or move changed, with the path and file its tools name it by, and the view takes the node from that answer, so the next edit names the node where it is.

### Python states what other languages read

The Python class itself says what the generated TypeScript holds, with decorators from `harness/installation`:

- `@language_adapter` on a class an app needs as data.
- `@data_field` under `@property` on each value that belongs in the object's data.
- `@identity` on what names one object.
- `@edits("field")` on an operation whose argument changes a field of another name.

A field is editable in a view only where a Python operation changes it. A field no operation changes is shown read-only, because only Python decides it.

### File access, for the agent and for an app, is controlled by the session

Two things decide which files the agent or an app may read and write, and both belong to the session.

- **The session's file manager decides which folders.** `FileManager` (`space/session/files/file_manager.py`) lists, reads and saves files only under the session's folders: its workpath and the folder each of its practices works in. Any other path is refused with `PathOutsideRootsError`. The agent reaches it through the tools `file-manager.list`, `file-manager.read`, `file-manager.write`, `session.read_file` and `session.write_file`, and an app through the same tools, so the one check is written once.
- **The practice decides how a model file is changed.** A model file, such as `.context/story-map.md` or a scenarios file, is changed through its node tools. When the project sets `"refuse_hand_edits": true` in `.context/config.json`, the agent's Edit or Write of such a file is refused before it runs, by the hook `refuse_hand_edit` on `PracticeGuidance` (`harness/guidance/guidance.py`), and the refusal names the node tools to use. A person's own edits in their editor are never refused.

A Python field that holds a file is marked `Annotated[str, SourceFile]`, so every view opens it the same way.

### Long calls, progress and failure

- **A call is answered within 10 seconds.** The cdd server waits 10 seconds for a call (`CALL_SECONDS = 10`, `harness/mcp/mcp_server.py`, whose comment reads "How long a chat waits for a call before it hears that the call is still running"). After that it answers `still_running`, with the tool's name and the seconds so far, and the call goes on running on the server; asking again with the same arguments gets its answer.
- **A wait of 10 seconds or more is a failure**, even when the call ends well, because it stops somebody's work. It is fixed in Python, never by waiting longer.
- **Only an operation marked `@long_call` may take longer**, up to 600 seconds (`LONG_CALL_SECONDS = 600`, `harness/mcp/mcp_address.py`: "The wait for an operation annotated `@long_call`"). That is for work that takes minutes by its nature, such as a check of the whole repository.
- **The generated connection asks again by itself.** `cdd-connection.ts` asks up to 60 times for a call the server says is still running (`STILL_RUNNING_ASKS = 60`), then raises `CddToolError`. Its own longest wait for one request is 600,000 milliseconds (`LONGEST_TOOL_MILLISECONDS`), which is the limit for a long call, not what an ordinary call is given.
- **A call held open for news goes on the page's own socket.** A page holds each call of a `@waits_for_news` tool (the install lists their routes as `HELD_ROUTES`) on one WebSocket to its own server (`HeldCallsChannel`, `cdd-browser-api.ts`), which posts it to its own route and sends the answer back. A browser keeps six connections to a server for all its tabs together, and held calls kept on them left every other call waiting for one to end.
- **A long operation says what it is doing.** Python calls `report_progress` (`harness/agent_tools/progress.py`), and a page shows the steps with `ProgressViewGenerated`.
- **A failed call is told, never hidden.** The connection raises `CddToolError` for a failed tool and `CddNotConnectedError` when the cdd server cannot be reached.

## Shared rules

```yaml
alwaysApply: false
globs: "cdd_guidance/practices/**,cdd_guidance/patterns/**,space/**/*.py,panel/**,**/*-routes.ts,**/*-node.ts,**/*-client.tsx,**/*-view.tsx,**/*-views.tsx,**/*-adapter.ts,**/cdd-connection*.ts"
```

Whenever you create, alter, or delete a practice, a view of a practice's nodes, an app that shows them, or code outside Python that reaches the CDD domain. Follow these rules.

### The chain

- **`domain-lives-in-python`** — Put every rule and decision in the Python domain class: what a state means, whether an action is allowed, what comes next. A rule written in another language is lost to the agent's tools and to every other way in.
- **`base-components-own-node-behaviour`** — Loading a node, reading it again, expanding, collapsing, drawing an edit at once and its saving state belong to the base components (layer 5), the same for every app. An app that does any of these itself behaves differently from every other app showing the same node.
- **`logic-is-sub-typed-once`** — When a practice's nodes need logic the generator cannot produce, sub-type the generated base once, by hand, in the practice's `web/` package, and build every presentation on that sub-type. The same logic written in two presentations drifts apart.
- **`presentation-holds-no-logic`** — A practice presentation (`web/<app>/`) holds only how that app draws the practice's nodes: order of children, an icon, layout. Logic there is hidden from every other app.
- **`presentations-built-even-when-empty`** — Give every practice a presentation folder for every app, even when it holds nothing yet, so bespoke drawing is added later without a refactor.
- **`app-holds-page-and-layout-only`** — An app (`panel/apps/<app>/`) holds only its page and where its panes sit. It loads no node and keeps no node state.
- **`app-imports-the-presentation`** — An app's file may import a generated client or view to instantiate or place it, and holds no logic of a node: it takes a practice's nodes from that practice's presentation, never from its `web/generated/` folder, so a change to the generated layer is made in one place. An app's test tests the app; a test of a generated class or a base component sits beside that class.
- **`generated-is-never-edited`** — Never edit a generated file (layers 4 and 5). Change the Python or the YAML schema and install again, or the next install undoes the edit.
- **`typescript-in-its-web-package`** — Keep a package's TypeScript in the web package beside its Python (domain-oriented packaging): what the install generates in `<package>/web/generated/`, the hand-written sub-type in `<package>/web/`, each app's presentation in `<package>/web/<app>/`. TypeScript anywhere else in the package, or a generated file outside a `web/generated/` folder, is code nobody finds beside the Python it belongs to.

### The knowledge graph

- **`practice-has-its-document`** — Give every practice class its `{practice}.md` beside it. A practice with no document has no fidelities and no rules to read.
- **`model-comes-from-the-reading`** — Get a practice's model from the knowledge graph, and parse a model's text only inside the practice's reading, model and formats. A second parse goes stale the moment the graph refreshes.
- **`join-nodes-by-identity`** — Join two nodes by their file and path, never by a shared name, because a rename then breaks the join without a sign.
- **`every-model-change-is-a-node-edit`** — Change a practice's model only as edits of its nodes, through node tools, several together in one `graph.batch`. A change written as a file's text makes the graph read that file again.
- **`each-format-its-own-source`** — Keep each format (markdown, drawio, whiteboard, code) a separate editable source, matched to the others by each node's identity.
- **`schema-matches-reading`** — Declare in `model/schema.yaml` every node type and edge the practice's reading adds. A node type the schema does not declare carries no rules, so its problems are never reported.

### Reaching the domain

- **`one-class-per-object`** — Each domain object has its own generated client and adapter that call only that object's tools. Code that calls a tool by name has skipped the object's typed operation.
- **`adapter-is-generated`** — The installer writes the connection, each object's data, client, adapter, edits and routes. Nobody writes one by hand, because a hand-kept copy drifts from the Python.
- **`state-lives-behind-the-tool`** — Keep no store or cache of a CDD object beside what its last call returned. The agent changes that state without telling the app, so a copy goes stale.
- **`annotate-what-typescript-reads`** — Mark each property another language reads with `@data_field`, and each operation with the class it returns. A plain dict generates a type the compiler cannot check.
- **`edits-go-through-operations`** — A view changes a field only by calling the Python operation that changes it, and shows a field no operation changes as read-only.
- **`node-edits-drawn-at-once`** — Send every edit of a node through the shared `EditSending`, so it is drawn at once and kept or taken back by the graph's answer. A view that waits for the tree to be read again shows a changed node nowhere for seconds.
- **`same-verb-across-layers`** — Use the same verb and noun from page to Python: `rename`, `/story/:file/:read_path/rename`, `story.rename`. A reader can then follow an edit by searching one word.
- **`tool-stays-thin`** — A tool finds the domain object, calls one operation and returns what it answers. Logic in a tool cannot be reached by anything that calls the domain directly.

### Calls, files and failure

- **`calls-answer-in-ten-seconds`** — A call that takes 10 seconds or more is a failure, fixed in Python. Only an operation marked `@long_call` may take longer.
- **`report-progress-on-long-calls`** — An operation that takes more than a few seconds calls `report_progress` at each step. A page with no news looks the same as one that has stopped.
- **`read-files-through-the-file-manager`** — Read and write files through the session's `FileManager`, which refuses any path outside the session's folders.
- **`fail-loud-on-mcp`** — When a call fails or the server is missing, tell the person what failed. Drawing old state as if it were current misleads them into acting on it.
