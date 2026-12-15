# Brief: the guidance panel and the KG app refactor (Increment 1)

Run `/actions-generate stories-acceptance-tests clean-engineering-code session=.sessions/main/session.json format=python overlays=cdd_architecture`, for these stories only.

## What the increment is for

Build one guidance panel out of reusable views, for every UI and every practice. Then refactor the Knowledge Graph app to mount that panel instead of its own head. Each view sits beside the domain object it shows.

Read these first:
- `.context/thin-slice.md` (Increment 1)
- `space/guidance_panel/.context/guidance-panel-model.md`
- `harness/panes/.context/panes-model.md`
- the design canvas `harness/.context/ux/design-canvas/version-7/` (a prototype, and fine as one)

## Stories (only these)

- Toggle Fidelities
- Show Only Chosen Stages And Fidelities In Every Open UI
- Toggle Formats
- Keep Chosen Formats Across Actions
- Show Only Chosen Formats In Every Open UI
- Toggle Rules And Violations
- Count Violations
- Open Violations Window
- Choose Chat For Messages
- Show KG App As Pane
- Show Guidance Panel Across The Top
- Refactor KG App To Be Independent And Synchronized
- Edit Node In Practice Explorer

Left out on purpose: Refactor Every Window Head Onto The Guidance Panel, and Refactor Error Display And Fixes Into One Errors Package. Ignore validation errors for now.

## File structure (agreed)

```
harness/guidance/
  + selection.py        GuidanceSelection, StageSelection, PracticeSelection, FormatGroup,
                        moved as is from space/session/practices/guidance_selection.py
  ~ guidance.py         FidelityGuidance: is_selected, select
  ~ rule.py             RulesCollection / Rule: is_on, turn_on, violation_count
  app/
    guidance-selection-view.tsx
    stage-selection-view.tsx
    practice-selection-view.tsx
    fidelity-selection-view.tsx
    format-group-view.tsx
    rules-collection-view.tsx
space/session/
  ~ session.py          holds its GuidanceSelection; version, after, select
  ~ fix_sending.py      chat, choose_chat
  - practices/guidance_selection.py   (every caller updated, no alias left behind)
  app/fix-sending-view.tsx
harness/panes/
  + panes.py
  app/pane-toggles-view.tsx
space/guidance_panel/app/
  guidance-panel-view.tsx   composes the views above; every UI mounts it
harness/graph/
  ~ graph.py            set_filter, toggle_show_rules
  ~ model_node.py       adapter for rename, move, remove
  app/
    ~ App.tsx           mounts GuidancePanelView, drops its own head
    ~ graph/GraphView.tsx
    + graph/node-editor-view.tsx
    - FilterView's practice filter, FolderBar's session choice, sync/
```

Story test files go in each story's existing folder under `story_tests/`.

## Mistakes already made here: do not repeat them

1. **Read before naming anything.** Name only the classes and views that the models, the canvas or the code already name. Don't invent views, such as "fidelity-toggles-view" or "violation-count-view", and don't invent requirements, such as a separate page app with its own server or a right panel.
2. **Put views as close to their domain as they can be.** Each view goes in the `app/` folder beside the Python class it shows. Don't gather all the views into one app folder.
3. **Practices belong with guidance, not with space.** The selection of stages, practices, fidelities and formats lives in `harness/guidance`, beside the practices and the rules.
4. **`harness` may import from `space`.** The old rule against it is removed from AGENTS.md. Don't bring it back or design around it.
5. **Reuse what exists before writing anything new.** The Files app already has stage, practice and format toggle views in `harness/files_app/app/files/files-page-view.tsx`. Move them into the panel. The installer already generates session, practice and fidelity views, so start the panel's views from those.
6. **Keep the person's answers short.** Show a file tree or a list, not an essay, and don't explain a class's purpose when the person asked only for structure.

## How to work

Open the CDD session and branch first. Record each module's test tiers with `session.record_test_tier`. The first time the panel mounts in the KG app is a boundary crossed for the first time: run it for real and have the person verify it before writing the stubbed specs. Run only the touched specs through `scripts/test.ps1 -Path`, and commit with `git commit --only`, because other chats share this checkout.
