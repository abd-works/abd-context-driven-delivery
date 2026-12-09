# Project robot instructions

What every robot working in this repository (abd-context-driven-delivery, the CDD framework itself) follows: where to read before you change anything, how a feature is built here, the architecture every change must keep, and the constraints that are checked.

CDD is built with CDD (the *bootstrap* principle in `.context/principles.md`): a new feature goes through the same practices, patterns and tests it ships, so the framework's own story map, models and story tests stay a true account of the code.

## The architecture is mandatory

The CDD architecture is a model of its own, kept in the knowledge graph: the `cdd_architecture` pattern overlay reads every practice, its parts and every door into the domain as nodes, and its rules judge them. Read it before any change, and keep every change inside it; a change that does not fit it is a design question for the lead, never a shortcut.

- **The whole architecture:** `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` and its drawing, [cdd_architecture.drawio](http://127.0.0.1:8791/edit?f=cdd_guidance%2Fpatterns%2Fcdd_architecture%2Fcdd_architecture.drawio). Its mandatory parts:
  - **Components and Edges** (Overview): practice class, practice document, node schema, model, practice formats, graph reading, knowledge graph, MCP tool, language adapter, and how they link (`describedBy`, `formats`, `reading`, `declares`, `buildsOn`). Every practice has every part, each part has one job.
  - **One way to load, save, and render:** a model comes only from its practice's reading of the graph, changes only as node edits, and is written only through its format adapters.
  - **Reaching the domain from outside Python:** every caller, a skill, an agent, a mod or a web page, goes through the same `@mcp @agent_tool` operation, through the generated language adapter.
  - **Its Shared rules** (practice folder layout, a practice owns its formats, the knowledge graph and the practice's formats, domain and state, one object one set of generated classes): these are the rules `validate` checks on the graph.
- **A Claude Code mod** (the queue band, the chat bar, the Files app): `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md`, a view of the CDD domain: its Shared rules on domain and layout, client and contract, one line from view to domain, and state and drawing.
- **See the architecture as nodes:** turn the `cdd_architecture` overlay on for the session (`ticket.choose_overlays`, `graph.set_overlays`) and ask the graph for a practice's parts and the files that break its rules, rather than reading the code by name.

## Read before you change anything

- **`AGENTS.md`** at the root: the repository's layout, which module imports which, where context and tests live, and the test tiers.
- **`.context/module-context.md`**, then the module's own **`<module>/.context/module-context.md`**: each module's purpose, its public seam, its one-way dependencies and its constraints. A change that crosses a seam not listed there is a design change: ask the lead first.
- **The module's domain model, `<module>/.context/*-model.md`** (such as `harness/graph/.context/graph-model.md`, `tools/.context/tools-model.md`): the classes and terms the code uses. Use its terms in code, specs and reports, and change the model in the same commit when you add, rename or remove a class or a public operation, so the model never describes code that is gone.
- **The module's decisions, `<module>/.context/cdr/`**: why the code is shaped the way it is. Do not undo a decision recorded there; raise it with the lead.
- **`.context/principles.md`**: bootstrap, singular focus (one capability does one thing), domain locality (everything about a concept in its own folder, never split by layer), and context as code verified by tests.
- **`.context/story-map.md`** and **`.context/thin-slice.md`**: where the feature's story sits and which increment it belongs to; **`catalog/workflow.md`** and **`.context/cdd-approach.md`** for how practices, actions and fidelities compose.
- **The pattern for the code you touch:** `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md` for a practice, the knowledge graph, a format, or anything reaching the domain from outside Python; `cdd_guidance/patterns/cdd_claude_mod/cdd_claude_mod.md` for a Claude Code mod (the queue band, the chat bar, the Files app). Their rules are checked, and most review findings here come from them.
- **The coding and testing rules:** `.claude/rules/practices/clean-engineering/clean-engineering-code.md` and the TDD supplement, `cdd_guidance/practices/tdd/tdd.md`.

## How a feature is built here

- **Story first, then scenarios, then tests, then code.** Find or add the feature's story on the story map through the story map's node tools; write its scenarios in its story's `*_story.test.md` under `story_tests/<epic>/<sub-epic>/`; then the story test beside it, failing; then the code. The scenarios and story tests are how the person checks the feature, and a feature with no story is invisible on the map.
- **Say which flow each boundary is in before writing code** (the TDD rule `flow-chosen-before-code`). *Flow A*, a boundary crossed for the first time (a new seam, process, server, tier or external system): run it for real end to end, error cases included, then capture it in a heavy or e2e spec, and only then write the stubbed unit specs. *Flow B*, a known area a heavy or e2e spec already covers: write the unit spec, see it fail for the right reason, then the code. Stubs written before a real run fake a boundary nobody has seen work.
- **Plain specs (`*_spec.py`, `*.spec.ts`) live beside the code they test; story tests live in `story_tests/`, at their story's path.**
- **Keep the context true in the same commit:** the module's `module-context.md` when a seam or dependency changes, its model document when a class changes, a `cdr/` record when you make a decision the next robot must not undo.

## The architecture every change keeps

- **The layers run one way.** Inside `harness/`, each module depends only on those listed before it in `.context/module-context.md`. `harness/`, `space/` and `tools/` form the lower layer; `cdd_guidance/` sits on top and nothing below imports it. Code above reaches the framework by registering with it (`PRACTICE_CATALOGUE.register`, `ACTION_CATALOGUE.register`, `REGISTERED_PATTERNS.register`, `SESSION_OPENING.open_with`, `HOOK_TOASTS.show_with`), never by the framework importing it, so the framework changes and is tested on its own.
- **A practice is one folder:** `{practice}.md` (Overview, Guidance, Shared rules, Fidelities), a thin `{practice}.py` subclassing `PracticeGuidance`, `model/schema.yaml`, its *PracticeReading* in `model/graph_reading.py`, and an adapter per format under `model/{format}/` that parses and renders it. An action runs on a practice by being passed the practice (`generate` with `guidance: stories`), never by living on it.
- **The model wraps the knowledge graph.** A practice's model stands on the graph's own nodes; every change is a node edit, the shared edits on the base `ModelNode` and the practice's type-safe ones on its node classes; and a node writes only its own lines, rendered through its format's adapter (`PersistentNode.rendered`). Never parse a practice's file a second time outside its reading, and never write a model file's text directly, or the graph and the other formats fall out of step.
- **Views read the session's graph,** through the practices' readings; a view that opens files itself shows an old copy after an edit.
- **The domain lives in Python.** Every rule and decision is on a Python domain class and published as a tool: `@agent_tool` and `@mcp` on an `@agent_toolset` class. A mod, client or page only draws what the tool answers and calls the operation; it keeps no copy of the state and decides nothing, because a rule written there cannot be tested by the Python specs or reached by another chat.
- **Generated code is never written by hand.** The installer writes the IDE installs, each object's adapter and generated client, and the base views; change the Python and reinstall.
- **Each format is a separate editable source** (markdown, drawio, whiteboard, code) sharing each node's path identity. Render one onto another by that identity; a render onto an existing file keeps every line it does not own.

## Constraints that are checked

- **No legacy after a refactor, and no fallback.** A rename or reshape deletes the old name and changes every caller in one commit, specs and generated files included; never "the new way, else the old one while it exists".
- **Unused code is deleted,** once every way it can be reached is checked: imports, MCP tool names, strings, the installer and the mods.
- **One node edit shows and writes every format within one second,** and a graph refresh reads only the files whose modification time changed. Work on node edits carries a performance spec, because a whole-file read or render for one node has cost a hundred seconds.
- **Test speed budgets are never raised:** a unit example under 100 ms, a unit file under 2 s; a heavy file under 30 s; an e2e file under 60 s. A slow example is split: the real crossing moves to a heavy spec, and the unit example fakes that boundary.
- **Errors are never swallowed:** a domain exception carries what failed and on what, and unreadable input is refused by name.
- **The clean engineering code limits** (small operations, few parameters, classes that share their data, intention-revealing names) are checked by `validate` on code; read their names in the code rules file above before writing a class.
- **Write in plain English, naming the real thing,** in code, guidance, docstrings, commit messages and reports; the banned words in `.claude/rules/writing-guidelines.md` stay out, and every metric is spelled out in full.

## How the tests run

- Specs are Mamba: `describe` a domain subject, nest `with` states (never `when`), one outcome per `it`, ordered as a usage story.
- Run a spec with a throwaway CDD home and UTF-8: `PYTHONUTF8=1 CDD_HOME=$(mktemp -d) .venv/Scripts/python.exe -m mamba.cli <spec>`. Without UTF-8 the spec's own text reads wrongly on Windows; without its own CDD home it reads the running server's.
- Run a story test through `story_test` (`PYTHONPATH=cdd_guidance/practices/stories/templates/py ... -m story_test <file>`), never plain Mamba, which stops on its `from __future__` import.
- Test a Claude Code mod with `claude.exe plugin test <folder>` and `plugin validate`; claude.exe is not on PATH, find it under the Claude app's `claude-code` folder.
- `scripts/test.ps1 -Suite unit | heavy | e2e` runs a whole tier; that is the lead's to run, once every robot is done.

## Serving and hands off

- The cdd server serves this checkout from disk: a Python change goes live with `cdd.restart`, a mod change with a plugin reload, both the lead's. Never repin a lane.
- Leave `C:\dev\paradise-mobile\pml-web` alone, and leave the MERN and oss_portal patterns out of your work.
