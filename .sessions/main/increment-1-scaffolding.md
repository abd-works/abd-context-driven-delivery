# Increment 1, Decoupled And Synchronized UIs: file scaffolding for the 13 stories

Proposed before any code is written. It follows the models already written for this increment:
- `space/guidance_panel/.context/guidance-panel-model.md`
- `harness/panes/.context/panes-model.md`
- `space/session/.context/session-model.md`
- `harness/graph/.context/graph-model.md`

It also follows the design canvas `ux-mockup.version-7` and the `cdd_architecture` pattern:
- every toggle, filter, selection and open node a view shows is a field and an operation on a Python object;
- each view holds that object's generated client;
- one line runs from view, to client, to MCP tool, to the one Python operation of that name.

## The stories

These are the 13 stories of the slice, each with what is already in the code.

| # | Story | Scenarios file | Already in the code |
|---|---|---|---|
| 1 | Toggle Fidelities | `filter-all-uis-by-stage-and-fidelity/filter_all_uis_by_stage_and_fidelity_story.test.md` | Fidelities only follow from stages × practices; none can be selected alone |
| 2 | Show Only Chosen Stages And Fidelities In Every Open UI | `…/show-only-chosen-stages-and-fidelities-in-every-open-ui/` | Files app and chat bar follow the selection; the KG app keeps its own practice filter |
| 3 | Toggle Formats | `filter-all-uis-by-format/toggle-formats/` | `FormatGroup.choose` exists, but is no tool; each app copies its chips |
| 4 | Keep Chosen Formats Across Actions | `filter-all-uis-by-format/filter_all_uis_by_format_story.test.md` | Mostly built (session.json, `commands_on`); no story test |
| 5 | Show Only Chosen Formats In Every Open UI | same file | Files app only; the KG app ignores formats |
| 6 | Toggle Rules And Violations | `filter-all-uis-by-rules-and-violations/toggle-rules-and-violations/` | The KG page's own rules list and Violations switch; `Rule` has no `is_on` |
| 7 | Count Violations | `…/count-violations/` | `FidelityProgress.violation_count` (board, chat bar); no panel view |
| 8 | Open Violations Window | `…/open-violations-window/` | Built in the Files app menu; the panel's count does not open a report |
| 9 | Choose Chat For Messages | `send-work-to-chat/send_work_to_chat_story.test.md` | The chosen chat is page state in the board; `FixSending` holds only `sends_directly` |
| 10 | Show KG App As Pane | `arrange-panes/show-every-ui-as-a-pane/` | Nothing: no panes |
| 11 | Show Guidance Panel Across The Top | `arrange-panes/lay-out-panes-under-guidance-panel/` | Nothing: mockups only |
| 12 | Refactor KG App To Be Independent And Synchronized | none (a technical story) | `harness/windows` hub + `WindowSync`; to be replaced by `Session.after` / `select` and `Pane` |
| 13 | Edit Node In Practice Explorer (the KG app) | `interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/` | `persistent_node.rename`, `moved_before`, `Graph.batch`; no adapter on `ModelNode`, no editing in `GraphView` |

All scenarios files above are under `story_tests/interact-with-generated-content-using-guidance-panel/` unless they name another epic.

## Python domain: new and changed files

`+` marks a new file and `~` a changed one. Every operation listed is `@agent_tool`, and every class listed gets `@language_adapter` and `@identity`, so the installer generates its adapter, client and routes.

```
space/session/
  ~ session.py                 Session.version, after(version), selection, select(path)        (stories 2, 5, 10, 12)
  + selection_path.py          SelectionPath value: the node path a pane selected, nodes_of_practice()
  ~ fix_sending.py             FixSending: chat, choose_chat(chat), sends_directly, send_directly(on)  (story 9)
  practices/
    ~ guidance_selection.py    GuidanceSelection (adapter, load); StageSelection.toggle;
                               FormatGroup identity + choose (refuses a format no chip stands for)   (stories 1, 3, 4)
    ~ practice_session_output.py
                               FidelitySessionOutput.is_selected, select(is_selected) (selecting one chooses its stage), rules;
                               PracticeSessionOutput.rules                                           (stories 1, 6)
harness/guidance/
  ~ rule.py                    RulesCollection / Rule: is_on, turn_on(is_on), violation_count, adapter  (stories 6, 7)
harness/graph/
  ~ graph.py                   Graph.filter, set_filter(node_types, relationships, overlays),
                               show_rules, toggle_show_rules; explorer_trees reads the session's
                               practices and formats, not a filter the page sends                (stories 2, 5, 6, 12)
  ~ model_node.py              ModelNode adapter: rename, change_field, delete, move_before, add_under  (story 13)
harness/panes/                 (new module; replaces harness/windows)
  + panes.py                   PaneLayout (load, sync_all, changed → Session.changed)
                               Pane (turn_on, move_before, resize, stack_on, make_parent, sync,
                               select, follow, open_node, close_node, trees)                     (stories 10, 11, 12)
  + .context/patterns.md       - cdd_architecture: Domain, Tool, Contract
harness/windows/               - deleted with harness/graph/app/sync/* once the KG and Files apps follow Session (story 12)
```

## Views: TypeScript, written by hand and kept

Each view sits in the `app/` folder of the package of the Python class it shows, and starts from that class's generated `{Object}ViewGenerated`.

```
space/guidance_panel/app/       (the one page every UI opens in)
  + main.tsx, server.ts, vite.config.ts, ports.json
  + guidance-page.tsx           GuidancePage: panel on top, PanesView below, RightPanel at the right;
                                follows Session.after, then refreshes the panel and tells each pane   (story 11)
  + guidance-panel.ts           GuidancePanel: holds the clients handed in, refresh()
  + guidance-panel-view.tsx     lays out the views below
  + right-panel.ts, right-panel-view.tsx   openReport(violations)                                  (story 8)
space/session/practices/app/
  + guidance-selection-view.tsx, stage-selection-view.tsx,
    practice-session-output-view.tsx, fidelity-session-output-view.tsx,
    format-group-view.tsx                                                                         (stories 1–5)
harness/guidance/app/
  + rules-collection-view.tsx, rule-view.tsx    toggle, count, click count → RightPanel.openReport  (stories 6–8)
space/session/app/
  + fix-sending-view.tsx        chat chooser, marks a chat running a turn, "no chat connected"       (story 9)
  + session-view.tsx            the session the panel shows; a switch reloads the KG pane            (story 10)
harness/panes/app/
  + panes-view.tsx, pane-view.tsx, pane-toggles-view.tsx                                          (stories 10, 11)
harness/graph/app/              (becomes the knowledge-graph pane)
  ~ App.tsx, GraphView.tsx      draw Pane.trees(); select through Pane.select; open/close through Pane.open_node
  + node-editor-view.tsx        rename in place, drag before a sibling, drop on a parent, remove,
                                through ModelNodeClientGenerated                                  (story 13)
  - filter/FilterView practice filter + rules list, FolderBar session choice, FailureToasts,
    sync/WindowSyncBar, sync/window-sync.ts, explorer/window-following.ts                         (removed: the panel draws them)
```

## Tests

| Tier | Files |
|---|---|
| Story, domain + server (mamba) | `filter-all-uis-by-stage-and-fidelity`: add Toggle Fidelities to the existing `.story.shared.py`, `.story.domain.spec.py`, `.story.server.spec.py` |
| | `filter-all-uis-by-format/filter_all_uis_by_format.story.{shared,domain.spec,server.spec}.py` (new; stories 3–5) |
| | `filter-all-uis-by-rules-and-violations`: add Count Violations to `.story.shared.py`, `.story.domain.spec.py` |
| | `send-work-to-chat`: add Choose Chat For Messages to `.story.shared.py`, `.story.domain.spec.py`; new `.story.server.spec.py` |
| | `arrange-panes/arrange_panes.story.{shared,domain.spec,server.spec}.py` (new; stories 10, 11) |
| | `edit-nodes-in-practice-windows/edit_nodes_in_practice_windows.story.{shared,domain.spec,server.spec}.py` (new; story 13) |
| Story, browser (Playwright, e2e) | `arrange-panes/arrange_panes.story.ui.spec.ts`, `edit-nodes-in-practice-windows/…story.ui.spec.ts` |
| Module specs beside the code | `harness/panes/panes_spec.py`, `space/session/selection_path_spec.py`, and additions to `session_spec.py`, `guidance_selection_spec.py`, `practice_session_output_spec.py`, `harness/guidance/rule_spec.py`, `harness/graph/graph_filter_spec.py`, `model_node_spec.py`, `space/session/fix_sending_spec.py`; vitest beside each view |

Story 12 has no scenarios, so it gets module specs only. Stories 4 and 8 are mostly built; they gain story tests over the code that exists.

Test tiers to record (`session.record_test_tier`):

| Module | Tiers |
|---|---|
| `harness/panes` | unit, server, web |
| `space/guidance_panel` | web |
| `space/session`, `space/session/practices`, `harness/guidance` | unit, server |
| `harness/graph` | add web |

## Order: one slice at a time, each committed

1. **Session change notice and panes**, in Python.
   - `Session.version` / `after` / `select`, `SelectionPath`, `PaneLayout` / `Pane`, with their unit and server specs.
   - This is Flow B: a known area with server specs already.
2. **The page, the panel across the top, and the KG pane.**
   - The page is a boundary crossed for the first time (Flow A): run it for real, you walk it against the canvas, then the Playwright story test, then the stubbed specs.
3. **Fidelities and formats:** the selection objects' adapters and views.
4. **Rules, violations and their counts;** the count opens the right panel.
5. **The chat chooser:** `FixSending`.
6. **The KG app follows Session and Pane:** the filter moves to `Graph`, the page's copies come out, `harness/windows` is deleted.
7. **Node editing:** the `ModelNode` adapter and `node-editor-view.tsx`.

## Decisions for you

1. **`harness/windows`.** The rule against keeping a legacy API means deleting it in slice 6. The Files app uses `WindowSync` too, so slice 6 also moves the Files app onto `Session.after` / `select`, which is outside the 13 stories. The other choice is to keep the hub for the Files app until its own story.
2. **Errors.** You said to leave them for now, so the panel keeps each app's own failure display and no `FailureView` moves in.
3. **Open Violations Window.** The scenarios describe the Files app's menu, which is built. Should the panel's violation count opening the right panel be added as a scenario, or left out?
