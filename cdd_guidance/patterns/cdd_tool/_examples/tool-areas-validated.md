# The panel's tool areas validated with the cdd_tool overlay

What the cdd_tool rules and the schema check find on each tool area the guidance panel uses, one list for each area.
Card 70268cfcb72f, step 5, 2026-12-19, at commit fee32fa5c with the constructor fix of the next commit.

**How it was read.** Each area was read on its own by Clean Engineering at the code fidelity with the cdd_tool overlay
applied (`graph.load_files` on the repository, Rules switched on only in that scratch graph), with the same 13 shared
files each time: the installer's classes (`harness/installation/{installer,destination,files,language_adapter,data_class}.py`,
`harness/mcp/{mcp_server,mcp_annotations}.py`, `harness/hooks/hooks.py`), `harness/annotations/annotation.py`,
`harness/agent_tools/{agent_tools,__init__,progress}.py`, and the guidance panel app, `panel/apps/guidance_panel`. A
load of named files skips the schema check, so the scratch script ran it as over a whole working copy. Stories was not
read, so the two rules on story tests are not in these lists: a read of the whole repository lists 25 heavy stories
and their e2e stories for a judge (step 3).

**How to read the lists.** A **checked** rule's finding is a violation. A **judged** rule's finding is a place a judge
or the person reads. A schema gap is counted once for each node.

## Gaps every area shares

These come from what a read of one area cannot hold, not from the area's code. Each area below lists only its own.

- **Generated TypeScript has no `refines`** (every `CddGeneratedModel`, `Adapter`, `Client`, `Edits`, `ViewState`,
  `View`): the installer writes it into the install folder, which no graph reads, so there is no Clean Engineering node
  to refine. Known since step 1 (session-as-loaded.md, difference "Generated TypeScript").
- **`CddGeneratedAdapter` has no `through`, `CddGeneratedView` no `composes`**: both lead to base components, which
  are templates in `harness/installation/templates/typescript/`, and the scan skips `templates/` folders.
- **The panel's server `answer` has no `instantiates` and no `through`**: the generated routes make the adapter and
  use the connection, not the server function. A schema question: the schema puts both on the app's server.
- **`report-progress-on-long-calls` follows calls only into files the load read**: a long call whose progress is
  reported in another area's module is listed until that module is read too.

## Graph (`harness/graph`): 30 s to read

- Typed: 1 domain class (`Graph`), 1 shared base, 19 agentic operations, 19 MCP tools.
- calls-answer-in-ten-seconds (judged), 9: `discard`, `explorer_branch`, `load_files`, `load_practice_roots`,
  `refresh`, `set_overlays`, `source`, `source_at`, `synch` are allowed ten minutes. `explorer_branch`, `source` and
  `source_at` are reads a person waits on, so a judge reads first whether they need it.
- report-progress-on-long-calls (checked): none; each reaches `report_progress`.
- tool-stays-thin (judged), 9: `overlay_of`, `source`, `editable_facts`, `explorer_trees`, `explorer_branch`, `synch`,
  `discard`, `load_files`, `save_json` call other classes and branch as well.

## Windows (`harness/windows`): 9 s

- Typed: 1 domain class (`Windows`), 6 agentic operations, 3 data fields.
- tool-stays-thin (judged), 2: `join`, `choose_sync` (each calls `OpenWindow` and branches).

## Panes (`harness/panes`): 9 s

- Typed: 2 domain classes (`Pane`, `PaneLayout`), 3 agentic operations, 8 data fields.
- domain-lives-in-python (judged), 3: `PanelPanes.makeParent`, `open`, `turnOn` branch in TypeScript
  (`panel/apps/guidance_panel/panel-panes.ts`).
- state-lives-behind-the-tool (judged), 4: `PanelPanes.shown` holds `PaneData[] | null`, a copy of the panes' data;
  `api`, `calls`, `layout` hold the api, the calls and a client (see the note on clients below).
- tool-stays-thin (judged), 1: `turn_on`.

## Chat (`harness/chat`): 10 s

- Typed: 2 domain classes (`Chat`, `Chats`), 10 agentic operations.
- domain-lives-in-python (judged), 27, and state-lives-behind-the-tool (judged), 44: all in `FilesPage`
  (`panel/apps/guidance_panel/shared/files/files-page.ts`), typed an app root because it makes the generated client of
  `FixSending`. It holds 44 fields of its own, such as `areas`, `callouts`, `changes`, `shownFiles`, `heading`, and 27
  of its operations branch, such as `chosenFileOf`, `drawFiles`, `followFilters`. The same file is listed under Kanban.
- tool-stays-thin (judged), 1: `check_in`.

## Kanban board (`space/kanban`): 17 s

- Typed: 5 domain classes (`BacklogItem`, `Board`, `FidelityProgress`, `Stage`, `Ticket`), 7 shared bases, 50 agentic
  operations, 68 data fields, 3 hand-written clients.
- Schema, 4: `BacklogItem`, `FidelityProgress`, `Stage`, `Ticket` each have a base class that is no shared base.
- Schema, 3: the hand-written clients `BacklogItemClient`, `BoardClient`, `FidelityProgressClient` are used by no app
  root the load typed.
- Schema, 2: `move_previous` and `move_to` each return two kinds of node.
- report-progress-on-long-calls (checked), 7: `Ticket.activate`, `archive`, `close`, `delete`,
  `BacklogItem.start`, `start_under`, `TicketChoices.files_under_workpath` are long calls with no `report_progress` in
  the files read.
- calls-answer-in-ten-seconds (judged), 7: the same seven.
- tool-stays-thin (judged), 7: `BacklogItem.create`, `start`, `nest_under`, `leave_parent`, `Ticket.create`,
  `pull_out`, `reassign_parent`.
- `FilesPage`, as under Chat.

## Repo (`space/repo`): 11 s

- Typed: 2 domain classes (`Repo`, `Repos`), 9 agentic operations, 4 commands.
- report-progress-on-long-calls (checked), 7: `push_commit`, `push_work`, `merge_to_main`, `push_to_main`,
  `make_repository`, `clear_worktrees`, `Repos.open`: git work of minutes, with no step reported.
- calls-answer-in-ten-seconds (judged), 7: the same seven.
- tool-stays-thin (judged), 2: `Repos.set_folder`, `siblings`.

## Format alignment (`cdd_guidance/align`): 9 s

- Typed: 1 domain class (`FormatAlignment`), 2 agentic operations.
- report-progress-on-long-calls (checked), 2: `align_formats`, `diagnose_alignment`.
- calls-answer-in-ten-seconds (judged), 2: the same two.

## Error display (`tools/error_display`): 11 s

- Typed: 2 domain classes (`Failure`, `FailureFix`), 3 agentic operations, 9 data fields.
- Nothing beyond the shared gaps.

## What the lists show of the rules themselves

- **A field typed with a generated client is listed by state-lives-behind-the-tool** (`PanelPanes.layout`,
  `FilesPage.fixSending`): the rule asks the field's `hasType` to lead to a client, and a generated client has no
  Clean Engineering node to lead to. The app typing joins a client by its `@cdd` import; the rule should use that join.
- **No app page was typed** in any area: no function component of the guidance panel draws the generated view of
  these domain classes, so fail-loud-on-mcp found nothing to check, and one-class-per-object found no tool or route
  named by hand in the roots and the server it did check.
- **No hand-written view is typed yet**, so views-start-from-the-generated-view and edits-go-through-operations list
  nothing on one.
