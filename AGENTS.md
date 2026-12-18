# ABD Context Driven Delivery

Agentic tools that bring agile product, delivery, and engineering practices to AI work. Practices are lenses on the work; actions are what you do with a lens; fidelities are how deep you go.

## Layout

- `cdd_guidance/practices/` — Stories, DDD, UX, Clean Engineering, BDD. Each practice is one `{practice}.md` (Overview, shared rules, a section per fidelity with its Rules) plus a thin `{practice}.py` (whose class names the practice's part in the knowledge graph, a *PracticeReading* kept in `model/graph_reading.py`), templates, `_examples/`, and `rules/rule_examples.py`, the spec support that checks a failing and a repaired example against one rule.
- `cdd_guidance/actions/` — the shared verbs: partition, document, sketch, grill, generate, validate, satisfy, render, iterate, repair.
- `cdd_guidance/patterns/`, `cdd_guidance/builders/` — stack patterns (LERN, MERN) and builders for new toolsets and practices.
- `cdd_guidance/rules/` — always-on rules, installed into every IDE. `cdd_guidance/references/` — reference docs installed to `<ide>/references/`.
- `cdd_guidance/agents/` — Discoverer, Specification, Implementation, Context agents. The robots the prompt queue starts (`strategic-robot`, `tactical-robot`) are defined beside the queue, in `tools/prompt_queue/robots/`.
- `harness/` — the framework. From the bottom up, as the imports run: `annotations` (the decorator annotations, and *Name*, the one case conversion every published name goes through), `markdown`, `agent_tools` (toolsets and the per-call `ToolCall`), `installation` (the Installer and what it publishes with; `mcp` and `hooks` register their installations with it), `process` (beside them, importing nothing), `hooks`, `mcp`, `guidance` (practice and action catalogues, and the stages in `stages.py`), `guidance_actions`, `graph`, `metrics` (every node's targets and its measured facts across commits, beside `graph` and depending on none of it; `mcp` holds the cdd server to its targets with it), `windows` (the hub every open UI window of a project syncs through); then `diagnostics` (server health and the install probes), `chat` (reaching a live Claude Code chat), `catalog_generator`, `design_canvas`, and the `chat-ui` plugin.
- `space/session` registers with `SESSION_OPENING.open_with`, the prompt notifier with `HOOK_TOASTS.show_with`, and the practices, actions, and patterns from their package `__init__.py` with `PRACTICE_CATALOGUE.register`, `ACTION_CATALOGUE.register`, and `REGISTERED_PATTERNS.register`, each an instance of one *ClassRegistry* mechanism the process holds once; a session makes the practices' instances once and gives its knowledge graph.
- `space/` — the work: `session` (sessions, their log, their files and the file manager that reads them, handoffs, and decision records), `repo` (branches, commits, worktrees), and the CDD Kanban (`space/kanban`). `tools/` — one module of independent toolsets, one package each (sub-agent hand-off, echo, Granola, prompt log, prompt notify), sharing the card `tools/.context/module-context.md`.

| Practice | Discovery | Specification | Implementation | Hardening |
|---|---|---|---|---|
| Stories | story_map | scenarios | acceptance_tests | hardening |
| DDD | bounded_context | model | tactics | |
| UX | ia | mockup | front_end_code | |
| Clean Engineering | modules | model | code | |
| BDD | behavior | realization | development | hardening |

Supplements add to those fidelities without a stage of their own: TDD (`cdd_guidance/practices/tdd/`, on in every session) and the Performance overlay (`cdd_guidance/practices/performance/`, chosen as an overlay), which holds scenarios, stories and operations to speed and memory targets through `harness/metrics`.

## Where context lives

- Root `.context/` — `cdd-approach.md` (stages and practices), `module-context.md` (every module's purpose, seams, constraints), `principles/`.
- The story map, its thin slice and increments, and scenario realizations live in the root `.context/` (`story-map.md`, `story-map.drawio`, `thin-slice.md`). Every scenario file and story test — Python domain and server tiers, `*_story.test.py`, the board's browser story tests (`*.story.ui.spec.ts`, Playwright) and the pages' page-tier story tests (`*.story.ui.test.tsx`, unit tier, run by the vitest of the app that draws the page, such as `npx vitest run <path>` in `panel/apps/guidance_panel`, not by `scripts/test.ps1`) — lives in `story_tests/<epic>/<sub-epic>/`, mirroring the map. Plain specs (`*_spec.py`, `*.spec.ts`) stay beside the code they test.
- Every module folder has its own `.context/` (`module-context.md`, `domain-context.md`, `cdr/` decisions) and some have an `AGENTS.md`. Read them before changing that module.
- `catalog/workflow.md` — how practices, actions, and fidelities compose.

## Failures and robots

- **Never ignore a failure.** A failure from the chat bar's Fix or debug button, the cdd server's log (`~/.cdd/server.log`), a tool call or a spec run is weighed against the work in hand: is it real, is someone already fixing it or is it already on the queue or backlog, and what does it block. Each real one goes on the prompt queue at the priority that gives, ahead of the current card when it blocks the person or another chat, with its text word for word and what reproduces it. A failure nobody looks at stays broken for every later call, and the person sees it again and again.
- **Change how robots behave in the robot instruction files**, not here and not in `cdd_guidance/rules/`: `.cdd/global-robot-brief.md` for every robot, `.cdd/robot-brief.md` for this repository's robots, and `.sessions/<session>/robot-brief.md` for one session's run (`robot-brief.show_whole` lists them). A robot reads only its brief, so a rule kept elsewhere never reaches it.

## Generated, never edited

`.claude/`, `.cursor/`, `.github/` installs, `.mcp.json`, and the `cdd` entry in `~/.claude.json` are written by the installer from annotated operations (`@agent_toolset`, `@agent_tool`, `@agent_instructions`, `@skill`, `@command`, `@rules`, `@mcp`, `@hook`, `@noDeploy`). Change the source in `cdd_guidance/` or `harness/`, then reinstall:

```
python scripts/install.py --ide Claude     # or Cursor, "VS Code", Kilo
```

## Setup and tests

```
python -m venv .venv && .venv/bin/pip install -e .     # Windows: .venv\Scripts\pip
powershell -NoProfile -File scripts/test.ps1 -Path path/to/thing_spec.py,path/to/thing_story.test.py
```

Run the spec files and story tests of a change with `scripts/test.ps1 -Path`, which runs each file in its tier the way the whole tier does:

- **A temporary folder it removes.** Every folder the specs make goes in one run folder under %TEMP%, removed when the run ends, and the run names under each batch what its specs left there. Specs run by hand left over 70,000 folders in %TEMP% and filled the disk.
- **A CDD home of its own**, so a spec never reads or writes the running cdd server's.
- **`PYTHONUTF8=1`.** Mamba reads each spec file with the system's encoding, so on Windows without it the spec's own text, such as a `—` or a byte-order mark, reads as Windows-1252 and examples fail that pass in the suite.
- **Story tests through `story_test`.** `story_test` turns each story and scenario into Mamba examples and keeps the file's `from __future__` import first, so plain `mamba` stops on that import with a `SyntaxError`.

`scripts/test.ps1` runs one of three tiers. Cloud sessions run `scripts/cloud-setup.sh`.

| Tier | Files | What belongs there |
|---|---|---|
| `-Suite unit` (default) | `*_spec.py`, `*_story.test.py`, story tiers | Fast: an example runs in microseconds to milliseconds, so hundreds run in seconds. An example over `-ExampleBudgetMs` (100 ms) fails its file; the run lists each one. Use fakes (`MockGit`) and shared fixtures. |
| `-Suite heavy` | `*_heavy_spec.py` | Real resources: git, the cdd server, the hook daemon, the installer, worker graph builds, big loads. One file at a time. |
| `-Suite e2e` | `*_e2e_spec.py`, `*_agent_spec.py` | The beasts: a real browser through Playwright, and agentic BDD that drives a real agent. The only tier that may start an agent. |

Which tier a test belongs in, the speed budgets, and how often each tier runs are the TDD supplement's rules (`cdd_guidance/practices/tdd/tdd.md`), which supplement Clean Engineering code, Stories acceptance tests, BDD development, and DDD tactics.

Specs are Mamba: `describe` a domain subject, nest `with` / `that` states (never `when`), one outcome per `it`, ordered as a usage story. Practice rules under `.claude/rules/` apply by path.
