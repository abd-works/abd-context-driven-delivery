# Graph rule validation

**Generated:** 2026-12-08 16:31:07 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-story-map-20261208T162959\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/context_setup`
- `cdd_guidance/diagnostics`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `demos/spider-man-shopping`
- `harness`
- `harness/.context`
- `harness/agent_tools`
- `harness/annotations`
- `harness/apps`
- `harness/catalog_generator`
- `harness/chat`
- `harness/chat-ui`
- `harness/design_canvas`
- `harness/diagnostics`
- `harness/drawio`
- `harness/e2e_review`
- `harness/files_app`
- `harness/git`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/hooks`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `harness/windows`
- `sandbox/mm3e`
- `sandbox/space-battle`
- `scripts`
- `scripts/names_exist`
- `scripts/unit_guard`
- `space`
- `space/.context`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
- `space/session`
- `story_tests`
- `story_tests/author-story-maps`
- `story_tests/build-design-canvas-screens`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools`
- `tools/.context`
- `tools/drawio_viewer`
- `tools/echo`
- `tools/error_display`
- `tools/granola`
- `tools/prompt_log`
- `tools/prompt_notify`
- `tools/prompt_queue`
- `tools/sub_agent`

## Summary

**Total graph violations:** 27
**Rules with graph hits:** 4
**Candidates for the judge to read:** 10. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 12

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `verb-noun-format`

Rule text: [stories/stories.md:97](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L97)

### `story-name-captures-system-mechanic`

Rule text: [stories/stories.md:98](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L98)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L668): Story `Run Chosen Formats`: Story 'Run Chosen Formats' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L3225): Story `Run Test Tier`: Story 'Run Test Tier' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').

### `child-count-fits-layer`

Rule text: [stories/stories.md:99](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L99)

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L776): SubEpic `Keep CDD Version Current In Chat Bar`: sub-epic 'Keep CDD Version Current In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L903): SubEpic `Integrate Practice Content Editor Apps In Chat Bar`: sub-epic 'Integrate Practice Content Editor Apps In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1226): Epic `Interact With Generated Content Using Guidance Panel`: epic 'Interact With Generated Content Using Guidance Panel': 13 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1648): Epic `Map Work Into Knowledge Graph`: epic 'Map Work Into Knowledge Graph': 10 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2080): SubEpic `Count And Fix Violations From Chat Bar And Board`: sub-epic 'Count And Fix Violations From Chat Bar And Board': 1 stories (target 2-9)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:100](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L100)

**Graph violations:** 13

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1116): Story `Take Artifact To Another Format And Back`: story 'Take Artifact To Another Format And Back': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1120): Story `Take Class Model To Another Format And Back`: story 'Take Class Model To Another Format And Back': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1298): Story `Show Only Chosen Stages And Fidelities In Every Open UI`: story 'Show Only Chosen Stages And Fidelities In Every Open UI': 22 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1444): Story `Open Any UI`: story 'Open Any UI': 12 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1536): Story `Render Practice Graph In Practice Explorer`: story 'Render Practice Graph In Practice Explorer': 17 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1540): Story `Link To Other Nodes In Open Practice Explorer`: story 'Link To Other Nodes In Open Practice Explorer': 12 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1566): Story `Open Validation Report`: story 'Open Validation Report': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1839): Story `Link Examples To Classes And Steps`: story 'Link Examples To Classes And Steps': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2072): Story `List Every File In Session Folders`: story 'List Every File In Session Folders': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2186): Story `View File In Source View`: story 'View File In Source View': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2328): Story `Add, Remove And Rename Map Nodes`: story 'Add, Remove And Rename Map Nodes': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2952): Story `Edit Prompt Steps`: story 'Edit Prompt Steps': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L3092): Story `Create Whiteboard Artifact For Fidelity File`: story 'Create Whiteboard Artifact For Fidelity File': 9 scenarios — story is huge (target 1-7)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:101](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L101)

**Candidates for the judge to read:** 8

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L42): SubEpic `Convert Practices To New Guideline Structure`: Stories under 'Convert Practices To New Guideline Structure' share the same verb 'convert'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L54): SubEpic `Write Guideline Code`: Stories under 'Write Guideline Code' share the same verb 'write'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L70): SubEpic `Generate UI Components`: Stories under 'Generate UI Components' share the same verb 'generate'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1140): SubEpic `Take UX Artifacts To Other Formats And Back`: Stories under 'Take UX Artifacts To Other Formats And Back' share the same verb 'take'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1614): SubEpic `Edit Nodes In Practice Windows`: Stories under 'Edit Nodes In Practice Windows' share the same verb 'edit'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1630): SubEpic `Decouple UIs`: Stories under 'Decouple UIs' share the same verb 'refactor'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1711): SubEpic `Edit Each Practice Graph Using Agentic Operations`: Stories under 'Edit Each Practice Graph Using Agentic Operations' share the same verb 'edit'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2623): SubEpic `Browse The Story Map Artboard`: Stories under 'Browse The Story Map Artboard' share the same verb 'draw'; split by distinct mechanics or merge.

### `right-size-story-nodes`

Rule text: [stories/stories.md:102](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L102)

### `behaviours-not-build-tasks`

Rule text: [stories/stories.md:103](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L103)

### `kebab-case-paths`

Rule text: [stories/stories.md:104](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L104)

### `story-map-links-to-markdown`

Rule text: [stories/stories.md:105](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L105)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L182): Epic `Start Session`: Epic 'Start Session' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L740): Epic `Customize Board`: Epic 'Customize Board' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1266): SubEpic `Choose And Hand Off Session`: SubEpic 'Choose And Hand Off Session' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:212](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L212)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1943): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Pass a node no read measured' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1943): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1943): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node no read measured' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1971): Story `Report Runtime Dependency That Should Be Owned`: Scenario 'Pass a class built on each call from a formatted message' runs the same When as 'Pass a dependency that is owned or handed in' in story 'Report Runtime Dependency That Should Be Owned' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1979): Story `Report One-Class Package`: Scenario 'Pass a one-class package that keeps a document beside its class' runs the same When as 'Pass a package that holds several classes' in story 'Report One-Class Package' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2916): Story `Play Prompt Queue`: Scenario 'Pass over done prompts' runs the same When as 'Ask for the next prompt when a turn ends' in story 'Play Prompt Queue' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.

## Judgment — `.context/story-map.md`

Scope: the 19 new stories under Work In Session (Select Repo, Work In Session, Isolate Session in Branch, Isolate Session Using Work Trees). The other graph hits are on parts of the map this change did not touch.

### `conforms-to-schema` — Fail
- story-map.md:182 `Start Session`: the epic has no sub-epics or stories. It was on the map before this change, which left it as it was.

### `branch-on-mechanical-uniqueness` — Fail
- story-map.md:239 `Push Session Branch`: runs the same `repo.push_work` as Push Work under Sync Session Branch With Git. That story is the chat bar's button and this one is the command, so the two could be merged into one story.
- story-map.md:247 `Publish Session Branch To Origin Main`: runs the same `repo.push_to_main` as Push Session To Main under Sync Session Branch With Git.
- story-map.md:253 `Open Ticket In Its Own Worktree`: runs the same `ticket.activate` as Activate Ticket on the board.
- story-map.md:265 `Clear Merged Worktrees`: runs the same `repo.clear_worktrees` as Clear Done Worktrees on the board.

Passes: verb-noun-format, story-name-captures-system-mechanic, child-count-fits-layer (4, 7, 4 and 4 stories), read-all-source-context-in-full and do-not-invent-requirements (each description names the method and the slash command or MCP tool it was read from), behaviours-not-build-tasks, story-map-links-to-markdown (plain text, since no story files exist).
