# Charters: every-view-reads-the-knowledge-graph

Confirmed by the person on 2026-12-04: run all six themes of `coverage-themes.md`.

## The build and the environment every tester shares

- **Build:** commit 834b670f4 of branch `every-view-reads-the-knowledge-graph`, the checkout `C:\dev\abd-cdd-every-view-reads-the-kno`. Read code there; change nothing there.
- **Interpreter:** `C:\dev\abd-context-driven-delivery\.venv\Scripts\python.exe`, run with the working folder set to the build checkout and `PYTHONPATH` set to it, so the code that runs is 834b670f4 and not main.
- **Environment for every command:** `CDD_HOME=<your cdd-home>`, `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`, and `CLAUDE_CODE_SESSION_ID` unset. Without them the product reads and writes the person's real sessions and queue.
- **A cdd server of your own:** `python -m harness.mcp --port <your server port>` from the build checkout, with your `CDD_HOME`. Never call the person's servers on ports 47800 (stable lane, used by the pml-web chats) or 47801 (dev lane, this chat). Never touch `C:\dev\paradise-mobile\pml-web`.
- **Sandboxes:** `C:\dev\_hardening\every-view\<theme>\`, each holding `project\` (your test data, its own git repository), `cdd-home\` (your throwaway CDD_HOME) and `notes.md`. Make the project with `git clone --local C:\dev\abd-cdd-every-view-reads-the-kno <sandbox>\project` and `git -C <sandbox>\project checkout 834b670f4` unless your profile says otherwise. That clone is yours to commit in; the real repository is not. Right after cloning, point the clone's `origin` at a bare repository in your sandbox (`git init --bare <sandbox>\origin.git`, `git -C <sandbox>\project remote set-url origin <sandbox>\origin.git`, then push the checked-out branch there): session saves commit, merge origin and push, and with the clone's default origin they push to the real repository (Ripple-1).
- **Defect area:** `C:\dev\abd-cdd-every-view-reads-the-kno\.sessions\every-view-reads-the-knowledge-graph\exploratory-testing\defects\`. One file per defect, as the tester agent definition says, then a `[defect]` card on chat `c02a64d3-e05b-4eb1-831b-3fa764ac3137`.
- **Out of bounds for all:** the person's real sessions and board, the stable lane, pml-web, pushing anything, and fixing anything.

| # | Theme | Tester | Sandbox | Server port | App ports |
|---|---|---|---|---|---|
| 1 | Story map edits | Scout | `C:\dev\_hardening\every-view\story-map-edits` | 48101 | 9101-9109 |
| 2 | Renders keep file content | Prism | `C:\dev\_hardening\every-view\renders` | 48102 | 9201-9209 |
| 3 | Graph under file changes | Ripple | `C:\dev\_hardening\every-view\graph-refresh` | 48103 | 9301-9309 |
| 4 | Files and Graph apps | Flick | `C:\dev\_hardening\every-view\files-graph-apps` | 48104 | 9401-9409 |
| 5 | Board from the graph | Ledger | `C:\dev\_hardening\every-view\board` | 48105 | 9501-9509 |
| 6 | Install | Crate | `C:\dev\_hardening\every-view\install` | 48106 | 9601-9609 |

## Defect-fixing robots

Each fixing robot owns one area of the code and works in its own worktree under `C:\dev\abd-cdd-every-view-reads-the-kno-hardening\`, on a branch `hardening/<area>` cut from `every-view-reads-the-knowledge-graph` at 834b670f4. A defect that crosses two areas goes to one robot; the other leaves those files alone until it is committed.

| Robot | Area | Worktree and branch | Themes it mostly takes |
|---|---|---|---|
| Bolt | `harness/graph` (Python), `harness/guidance`, `cdd_guidance` except `practices/stories` | `...-hardening\graph-and-renders`, `hardening/graph-and-renders` | 2, 3 |
| Sparky | the TypeScript apps (`harness/graph/app`, the Files and Graph apps, `harness/chat/app`) and `space/kanban` | `...-hardening\apps-and-board`, `hardening/apps-and-board` | 4, 5 |
| Dash | the story map's markdown save path and scenarios files in `cdd_guidance/practices/stories` (not its draw.io model), and `space/session` | `...-hardening\story-map-and-install`, `hardening/story-map-and-install` | 1 |
| Quill | the story map's draw.io read, render and layout in `cdd_guidance/practices/stories` (its drawio model and the round trip back to markdown) | `...-hardening\story-map-drawio`, `hardening/story-map-drawio` | 1, 2 |
| Wrench | `harness/installation`, `scripts/`, `harness/diagnostics` | `...-hardening\install`, `hardening/install` | 6 |
| Gauge | the session graph at repository scale and under file changes: reads, refresh, the after-edit check, `harness/graph/node_filter.py`, the explorer trees (not `PracticeNodes.add`, which Bolt is changing) | `...-hardening\graph-at-scale`, `hardening/graph-at-scale` | 3, 4 |

Bolt owns Prism-1 and Scout-10 together: both show the graph reading two of the story map's sub-epics from the board's `*.story.ui.spec.ts` files.

## 1. Story map edits (Scout)

Explore the story map edits (Story UI save, the `story-map`, `epic`, `story`, `scenario`, `step` and `increment` operations) as a product owner reshaping a map, with the clone's own `.context/story-map.md`, `story-map.drawio`, scenario files and story tests, to discover edits that miss a format, lose or duplicate an identity, or overwrite another edit.

Press on: two saves at once; a save after files changed under the graph; a rename made in one format only and then read from the others; a line copied with its identity mark; a drawing edited by hand, then saved over by the Story UI; a heading carrying an identity mark and links to it.

Out of bounds: rendering to whiteboard or publishing anything to claude.ai.

## 2. Renders keep what files hold (Prism)

Explore render to markdown, draw.io and code as a modeller round-tripping models, with the clone's story map, a Clean Engineering class model with operation bodies, and a DDD model drawing, to discover renders that drop front matter, prose, unmodelled sections, hand-made layout, operation bodies or identities.

Press on: markdown to draw.io, hand-edit the drawing, back to markdown; code to class model and back; a render over a file the graph has not read yet; a render with no session open; the `migrate` list a render returns, checked against what really changed.

Out of bounds: whiteboard publishing and the design canvas.

## 3. The graph under file changes (Ripple)

Explore the session graph's refresh and the after-edit check (`session.check_changed_artifact`, `validate edited_only`, `graph.refresh`) as an agent editing fast, with the clone opened as a session, to discover a stale graph, stale edges, a check that blocks other calls, or wrong placement of a new file.

Press on: many edits in quick succession; deleting or renaming a file other nodes point at; an edit while a whole read runs; two clients checking at once against your one server (time each call; anything holding the server more than a few seconds is a defect); files outside the session's root; the first file listing of a new session.

Out of bounds: the person's servers. Two callers means two clients of your server, not a second lane.

## 4. Files and Graph apps under fast use (Flick)

Explore the Files app and the Graph app in a real browser (Playwright, from the build's app folders, on your app ports) as a reviewer clicking fast, with the clone opened as a session, to discover selections lost or reordered, filters that break, folds and link callouts that do not match the graph, and rules or metrics missing from a node.

Press on: Control clicks before lines arrive; switching between the apps mid-load; a filter naming a deleted node; a very large file; a node with no source file.

Out of bounds: the board and the Story UI.

## 5. The board reads the graph (Ledger)

Explore the board's fidelity files, violations, Complete summaries, format chips, stage report links and validate (`board.overview`, `ticket.fidelity_files`, `ticket.violations_of`, `validate`) as a lead moving a ticket through stages, with tickets made in the clone, to discover files placed in the wrong fidelity, violations that point at nothing, and reports that do not match the files.

Press on: a file renamed or moved between fidelities; a ticket moved to Complete and reopened; validate while the graph refreshes; judged findings on a node then deleted; validate with no paths.

Out of bounds: the person's board and tickets; make every ticket inside your clone with your CDD_HOME.

## 6. Install publishes what changed (Crate)

Explore `scripts/install.py` as a person upgrading, with two projects: a clone at main (`bed8e8e59`) installed first with that commit's installer, then upgraded with the build's installer; and an empty folder with no git repository. Use your CDD_HOME for every install and never `--pin-runtime` against `~/.cdd`. Discover old skills left behind (`builders-create-practice-guidance`, `patterns-cdd-web-domain-access`), Agent BDD's fidelity tools clashing with BDD's, a config naming the old pattern, a missing plugin not reported, and a leftover `CDD_HOME` breaking an install.

Press on: `--ide Claude` and `--ide Cursor`; installing twice; an install interrupted halfway and run again.

Out of bounds: `~/.claude.json`, `~/.cdd`, and the real repository's `.claude/`. The installer writes a `cdd` entry into the user's `~/.claude.json`: before any install, read the installer to find every file it writes outside the project, and run each install with `USERPROFILE` and `HOME` set to `<sandbox>\home`, so those writes land in your sandbox. If anything still reaches the real home folder, stop and report it as a defect.
