## Overview

A draft for the person to correct (card d897d6120891). It replaces nothing yet: `cdd_guidance/patterns/cdd_architecture/` stays as it is until the three patterns that split it are accepted.

**CDD tool** is plain CDD. In the person's words (2026-12-18), it is "python with agentic methods -> mcp -> generated type script files". A Python domain class holds every rule and decision of one object. Its operations are annotated as agentic, which means an agent or an app may run them. The installer reads those annotations, publishes each operation as an MCP tool (with a skill, command, rules file or hook where the operation asks for one), and writes the typed TypeScript that another language reaches the tool through. Two patterns build on this one and take every rule here: **CDD guidance** and **CDD practice guidance** (see What CDD tool leaves to the patterns built on it).

### The chain

```
Python domain class  →  agentic operation  →  MCP tool (the installer publishes it)  →  generated TypeScript  →  the app that uses it
```

| Link | Example for a story | Written | What it holds |
|---|---|---|---|
| Python domain class | `class Story` in `cdd_guidance/practices/stories/model/story_map.py` | By hand | The object's state, every rule about it, and every decision. |
| Agentic operation | `Story.rename`, annotated `@mcp @agent_tool` | By hand | One thing an agent or an app may do to the object. |
| MCP tool | `story.rename` | By the installer, from the annotations | The only way in, the same for a chat, a skill, a Claude Code mod and an app. |
| Generated TypeScript | `story.ts` and `story-views.tsx` | By the installer, at every install | A typed copy of the class for the browser and the app's server, with no decisions. |
| Base components | `cdd-connection.ts`, `cdd-shared.ts`, `cdd-views.tsx`, `cdd-files.tsx` | Templates, copied by the installer | What every generated file shares: the one connection to the cdd server, its routes and failures, and the fields and forms a generated view draws with. |

### Participants

- **Domain module**: a Python package holding domain classes, with its `.context/module-context.md`, such as `space/kanban` or `cdd_guidance/practices/stories`.
- **Domain class**: a Python class annotated `@agent_toolset`, holding the state, rules and decisions of one object, such as `Ticket`, `Session` or `Story`.
- **Toolset**: the domain class as it is published. Its name is the class's name in kebab case, such as `story` or `domain-class`, and every tool of the class starts with it. It is not a class of its own.
- **Shared base**: a base class annotated `@hosted_only`, whose published operations each subclass publishes under its own name, such as `Grounded`, which gives a story and a scenario their column tools.
- **Agentic operation**: an operation annotated `@agent_tool` (and `@mcp`, to be served) that an agent or an app runs, such as `Story.rename`.
- **Agentic instructions**: an operation annotated `@agent_instructions` that answers text the agent is handed to follow, rather than an object.
- **Data field**: a property annotated `@data_field` that another language reads as part of the object's data, such as `Story.actor`.
- **Annotation**: a annotation the installer reads. The kinds are:
  - Python: `@agent_toolset`, `@agent_tool`, `@agent_instructions` (`harness/agent_tools/agent_tools.py`)
  - MCP: `@mcp`, `@long_call` (`harness/mcp/mcp_annotations.py`)
  - IDE files: `@skill`, `@command`, `@rules` (`harness/installation/files.py`)
  - hooks: `@hook` (`harness/hooks/hooks.py`)
  - what is not published: `@noDeploy`, `@hosted_only` (`harness/annotations/annotation.py`)
  - TypeScript: `@language_adapter`, `@data_field`, `@identity`, `@edits` (`harness/installation/data_class.py`)
- **MCP tool**: an operation served by the cdd server as `{toolset}.{operation}`, such as `story.rename`.
- **Skill, command, rules file and hook**: an operation or its instructions installed into the IDE's folder: a skill as `<ide>/skills/<name>/SKILL.md`, a slash command as `<ide>/commands/<name>.md` (such as `/current-session` from `Sessions.current`), an always-on rules file under `<ide>/rules/`, and a hook the IDE runs on an event.
- **Generated model**: `{Object}` with its data type `{Object}Data`, the class's data fields typed for TypeScript.
- **Generated client**: `{Object}ClientGenerated`, in the browser. It posts each operation to its route.
- **Generated routes**: `{object}Paths` and `{object}Routes`, one route for each operation, `/{toolset}/<identity>/<verb>`, run on the app's server.
- **Generated adapter**: `{Object}Adapter`, on the app's server. It calls the MCP tool through the one connection.
- **Generated edits**: `{Object}Edits`, which gives each operation as one entry of `graph.batch`, so several edits are sent in one call.
- **Generated hook and view**: `use{Object}` keeps a view drawn from the client's state, and `{Object}ViewGenerated` is a starting view of each field and operation, which an application composes or copies.
- **Base component**: a template in `harness/installation/templates/typescript/`, installed as `@cdd/...`, which every generated file builds on: `cdd-connection`, `cdd-shared`, `cdd-views`, `cdd-files`, `cdd-browser-api`, `cdd-page-failures`.
- **Installer**: the classes that walk the annotations and write every channel. `Installer` (`harness/installation/installer.py`) drives them. They are `SkillInstallation`, `CommandInstallation` and `RulesInstallation` (`harness/installation/files.py`), `McpInstallation` (`harness/mcp/mcp_server.py`), and `LanguageAdapters`, `TypeScriptToolset`, `TypeScriptViews` and `GeneratedPlaces` (`harness/installation/language_adapter.py`).

### Worked example: Story

One class of the Stories practice, followed from Python to the app. Each path is from the repository's root. Every file was checked to be there on 2026-12-18. The generated files are ignored by git and are written again by each install.

| Participant | Story's |
|---|---|
| Domain module | `cdd_guidance/practices/stories`, with `.context/module-context.md` |
| Domain class | `Story`, `cdd_guidance/practices/stories/model/story_map.py` line 3853, annotated `@language_adapter(language="typescript")` and `@agent_toolset` |
| Toolset | `story` |
| Shared base | `Grounded` (line 2599, `@hosted_only`), which gives it `new_column`, `rename_column`, `move_column` and `remove_column`. Above that are `StoryNode` (line 320, `@hosted_only`, `@identity("file", "read_path")`), which gives it `edit_description`, and `PersistentNode`, which gives it `show`. |
| Agentic operations | `rename` (line 4180, `@mcp @agent_tool @persisted`), `change_actor` (line 4194, with `@edits("actor")`), `change_kind` (line 4204), and the other operations of Story |
| Data fields | `scenarios`, `kind` (sent as `story_type`), `actor`, `acceptance_tests`, `scenarios_files` (lines 3941 to 3983) |
| MCP tools | `story.rename`, `story.change_actor`, `story.change_kind`, and the rest of `story.*` |
| Skill, command | none. Story's operations are tools only. The Stories skills come from the practice class `stories.py`, which is CDD guidance's. |
| Generated model | `Story` and `StoryData`, `cdd_guidance/practices/stories/web/generated/model/story.ts` |
| Generated client | `StoryClientGenerated` in the same file. `rename(name)` posts to `/story/:file/:read_path/rename`. |
| Generated routes | `storyPaths` and `storyRoutes` in the same file |
| Generated adapter | `StoryAdapter` in the same file. `rename(name)` calls `story.rename`. |
| Generated edits | `StoryEdits` in the same file. `rename(name)` gives `{ tool: 'story.rename', arguments: { file, read_path, name } }`. |
| Generated hook and view | `useStory` and `StoryViewGenerated`, in `story-views.tsx` beside it |
| Base components | `@cdd/cdd-connection`, `@cdd/cdd-shared`, `@cdd/cdd-views` (`EditableField`, `OperationForm`), `@cdd/cdd-files` (`SourceField`) |
| Installer | `TypeScriptToolset` writes `story.ts`, `TypeScriptViews` writes `story-views.tsx`, `GeneratedPlaces` puts them in the practice's `web/generated/`, and `McpInstallation` serves the tools |

Because `change_actor` names the field it changes with `@edits("actor")`, the generated view lets the person edit the actor in place. `change_kind` names none, so the view offers it as a form that runs the operation, and shows the kind read-only.

A plain object goes the same way. `Ticket` (`space/kanban/ticket.py`) is published as `ticket.*`, and its generated files are written into the install's folder, `<ide>/language-adapters/typescript/space/kanban/ticket.ts` and `ticket-views.tsx`.

### What CDD tool leaves to the patterns built on it

Each pattern builds on the one before it and takes every rule of it, as a subclass does:

- **CDD guidance** builds on CDD tool. Its domain classes are guidance: actions, patterns and practices, each with its document (Overview, Guidance, Shared rules), and agentic instructions composed from that document. It adds the practice and action catalogues, the guidance actions (generate, validate, render, and the rest), the stages, and the session's folders that the file manager allows.
- **CDD practice guidance** builds on CDD guidance. It adds what only a practice and its nodes have: fidelities and formats, the node schema (`model/schema.yaml`), each format's reading and writing, the graph reading, node classes named by file and path, the node tools a node class declares rather than writes (`edit_field`, `new_<type>`, `move_before`), the change log, node kinds, the base node view and the shared sending of edits, each practice's presentations, and the apps that draw practice nodes.

Story is a node class, so it takes part in all three. This pattern holds only what every published class has, a plain object such as `Ticket` as much as `Story`.

---

## Guidance

### How the installer publishes an operation

Nothing that a chat or an app calls is written by hand. On the class, an operation is written once and annotated for each channel it goes out on. The installer then walks the annotations and writes every channel from them:

| Annotate | What the installer writes |
|---|---|
| `@agent_toolset` on a class | The class as a set of tools named after the object it acts on, such as `story`. |
| `@agent_tool` | The operation as something an agent may run. |
| `@mcp` | The operation as a tool the cdd server serves. Without it, the server never serves the tool, and unit specs still pass. |
| `@agent_instructions` | Text the agent is handed to follow, served as a tool and installed as a skill when `@skill` is given too. |
| `@skill`, `@command`, `@rules` | A skill, a slash command, or an always-on rules file in the IDE's folder. |
| `@hook` | A hook the IDE runs on an event, such as before a file is edited. |
| `@noDeploy` | Nothing: the operation stays inside Python. |
| `@hosted_only` | Nothing for the class itself: each subclass publishes its operations under its own toolset. |
| `@language_adapter`, `@data_field`, `@identity`, `@edits` | The typed TypeScript: the model, client, adapter, edits, routes, hook and view. |
| `@long_call` | Permission for the operation to take up to ten minutes. |

The installed files (`.claude/`, `.cursor/`, `.mcp.json`, and every generated TypeScript file) are never edited by hand. Change the Python, then install again.

### One operation, followed from the app to Python

Renaming a story uses the same verb at every link, so anyone can follow it by searching one word:

| Link | Name in the code | File |
|---|---|---|
| Browser | `StoryClientGenerated.rename(name)` | `story.ts` (generated) |
| Route | `POST /story/:file/:read_path/rename` | `storyRoutes`, same file |
| App's server | `StoryAdapter.rename(name)` | same file |
| MCP tool | `story.rename` | published from the Python class |
| Python | `Story.rename(name)` | `cdd_guidance/practices/stories/model/story_map.py` |

Every MCP call is made on the app's server, never in the browser. The browser asks the app's server, and the server calls the cdd server through the one connection.

### Python states what other languages read

The Python class says what the generated TypeScript holds:

- `@language_adapter` on a class an app needs as data.
- `@data_field` under `@property` on each value that belongs in the object's data, with `key=` where the data names it differently, as `kind` is sent as `story_type`.
- `@identity` on what names one object, such as a story's file and path.
- `@edits("field")` on an operation whose argument changes a field of another name.
- The return type of each operation names the domain class it answers, so the generated client is typed. A plain `dict[str, Any]` gives a type the compiler cannot check.

A field is editable in a generated view only where an operation changes it. A field no operation changes is shown read-only, because only Python decides it.

### Long calls, progress and failure

- **A call is answered within 10 seconds.** The cdd server waits 10 seconds for a call (`CALL_SECONDS`, `harness/mcp/mcp_server.py`). After that it answers `still_running`, and the call goes on running on the server, so asking again with the same arguments gets its answer.
- **Only an operation annotated `@long_call` may take longer**, up to 600 seconds (`LONG_CALL_SECONDS`, `harness/mcp/mcp_address.py`), for work that takes minutes by its nature, such as a check of the whole repository.
- **The generated connection asks again by itself.** `cdd-connection.ts` asks up to 60 times for a call the server says is still running, then raises `CddToolError`.
- **A long operation says what it is doing.** Python calls `report_progress` (`harness/agent_tools/progress.py`), and an app shows each step with `ProgressViewGenerated`.
- **A failed call is told, never hidden.** The connection raises `CddToolError` for a failed tool and `CddNotConnectedError` when the cdd server cannot be reached.

---

## Shared rules

```yaml
alwaysApply: false
globs: "**/*.py,**/*-views.tsx,**/*-adapter.ts,**/*-routes.ts,**/cdd-connection*.ts,panel/**"
```

Whenever you create, alter, or delete a Python domain class, an operation an agent or an app calls, or code outside Python that reaches the CDD domain through its MCP tools. Follow these rules.

### The domain class

- **`domain-lives-in-python`** — Put every rule and decision in the Python domain class: what a state means, whether an action is allowed, what comes next. A rule written in another language is lost to the agent's tools and to every other way in.
- **`tool-matches-the-object`** — Name the toolset after the Python object it acts on, so the tool reads `story.rename` or `ticket.move_next`. A toolset named after a screen or a component gathers several objects' operations into one class.
- **`share-operations-through-a-hosted-only-base`** — Put an operation two domain classes share on a base annotated `@hosted_only`, so each subclass publishes it under its own toolset. A base the server is given as a toolset of its own stops the server from starting, and a copy of the operation in each subclass is fixed in one and left broken in the other.

### Publishing

- **`publish-what-is-called`** — Annotate every operation that an app, a mod or another chat calls with `@mcp` as well as `@agent_tool`. Without `@mcp` the server never serves the tool, and the unit specs still pass.
- **`tool-stays-thin`** — A tool finds the domain object, calls one operation, and returns the object it answers with. Logic in a tool cannot be reached by anything that calls the domain directly.
- **`one-line-to-the-domain`** — One adapter operation reaches one MCP tool, which calls one domain operation. Work spanning several calls belongs in one domain operation, so an agent and a person get the same result.
- **`same-verb-across-layers`** — Use the same verb and noun from app to Python: `rename`, `/story/:file/:read_path/rename`, `story.rename`, `Story.rename`. A reader can then follow an action by searching one word.

### The generated TypeScript

- **`annotate-what-typescript-reads`** — Annotate each property another language reads with `@data_field`, and give each published operation the domain class it returns as its return type. A plain `dict[str, Any]` generates an open record, which the compiler cannot check.
- **`generated-is-never-edited`** — Never edit a generated file or an installed one. Change the Python and install again, because the next install writes over the edit.
- **`adapter-is-generated`** — Let the installer write the connection and each object's model, client, adapter, edits and routes, and never write one by hand. A hand-kept copy drifts from the Python, and the compiler then checks the wrong thing.
- **`one-class-per-object`** — Reach each object only through its own generated client and adapter, which call only that object's tools. Code that calls a tool by its name, or posts to a route by hand, skips the object's typed operation and hides which object owns it.
- **`compose-the-generated-client`** — Hold a generated client and compose it into what the app needs, and never subclass it. What an app would add belongs on the Python object, where the next install generates it into the client.
- **`views-start-from-the-generated-view`** — Compose a generated view into the app, or copy it into the app's source and change it, and never ship one as the app itself. It knows the object's fields and operations but nothing about the app it sits on.

### State and edits

- **`state-lives-behind-the-tool`** — Get every fact about a CDD object from its client, and keep no store or cache of it beside what the last call answered. The agent changes that state without telling the app, so a copy goes stale.
- **`edits-go-through-operations`** — A view changes a field only by calling the Python operation that changes it, and shows a field no operation changes as read-only. A view that writes a field itself decides in the browser what only Python may decide.

### Calls and failure

- **`calls-answer-in-ten-seconds`** — Answer every call within 10 seconds, and fix one that takes longer in Python rather than waiting longer. Only an operation annotated `@long_call` may take up to ten minutes, because a call that stops somebody's work is a failure even when it ends well.
- **`report-progress-on-long-calls`** — Call `report_progress` at each step of an operation that takes more than a few seconds. An app with no news looks the same as one that has stopped.
- **`fail-loud-on-mcp`** — When a call fails or the cdd server is missing, show the person what failed and how to fix it. Drawing old state as if it were current misleads them into acting on it.

### Testing

- **`test-the-adapter-against-real-cdd`** — Run the tests that call a generated adapter against a real cdd server on a throwaway project. A stubbed tool still passes after the Python changed.
- **`act-on-a-throwaway-project`** — Run any test that moves, closes or commits on a throwaway project with no real remote, because these tools really commit and push.
