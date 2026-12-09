# Graph rule validation

**Generated:** 2026-12-09 20:13:24 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-story-map-20261209T201203\graph.json`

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

**Total graph violations:** 57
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

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L670): Story `Run Chosen Formats`: Story 'Run Chosen Formats' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L3369): Story `Run Test Tier`: Story 'Run Test Tier' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').

### `child-count-fits-layer`

Rule text: [stories/stories.md:99](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L99)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L786): SubEpic `Keep CDD Version Current In Chat Bar`: sub-epic 'Keep CDD Version Current In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L913): SubEpic `Integrate Practice Content Editor Apps In Chat Bar`: sub-epic 'Integrate Practice Content Editor Apps In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1254): Epic `Interact With Generated Content Using Guidance Panel`: epic 'Interact With Generated Content Using Guidance Panel': 13 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1708): Epic `Map Work Into Knowledge Graph`: epic 'Map Work Into Knowledge Graph': 12 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2170): SubEpic `Count And Fix Violations From Chat Bar And Board`: sub-epic 'Count And Fix Violations From Chat Bar And Board': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2944): SubEpic `Build Prompt Queue`: sub-epic 'Build Prompt Queue': 10 stories (target 2-9)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:100](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L100)

**Graph violations:** 17

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1126): Story `Take Artifact To Another Format And Back`: story 'Take Artifact To Another Format And Back': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1130): Story `Take Class Model To Another Format And Back`: story 'Take Class Model To Another Format And Back': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1324): Story `Show Only Chosen Stages And Fidelities In Every Open UI`: story 'Show Only Chosen Stages And Fidelities In Every Open UI': 22 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1484): Story `Open Any UI`: story 'Open Any UI': 12 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1580): Story `Render Practice Graph In Practice Explorer`: story 'Render Practice Graph In Practice Explorer': 17 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1584): Story `Link To Other Nodes In Open Practice Explorer`: story 'Link To Other Nodes In Open Practice Explorer': 12 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1618): Story `Open Validation Report`: story 'Open Validation Report': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1907): Story `Link Examples To Classes And Steps`: story 'Link Examples To Classes And Steps': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: story 'Write Node Edit To Markdown': 51 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2091): Story `Write Node Edit To Drawio`: story 'Write Node Edit To Drawio': 25 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2093): Story `Write Node Edit To Whiteboard`: story 'Write Node Edit To Whiteboard': 23 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2095): Story `Write Node Edit To Code`: story 'Write Node Edit To Code': 15 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2162): Story `List Every File In Session Folders`: story 'List Every File In Session Folders': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2276): Story `View File In Source View`: story 'View File In Source View': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2428): Story `Add, Remove And Rename Map Nodes`: story 'Add, Remove And Rename Map Nodes': 15 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L3060): Story `Edit Prompt Steps`: story 'Edit Prompt Steps': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L3236): Story `Create Whiteboard Artifact For Fidelity File`: story 'Create Whiteboard Artifact For Fidelity File': 9 scenarios — story is huge (target 1-7)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:101](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L101)

**Candidates for the judge to read:** 8

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L42): SubEpic `Convert Practices To New Guideline Structure`: Stories under 'Convert Practices To New Guideline Structure' share the same verb 'convert'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L54): SubEpic `Write Guideline Code`: Stories under 'Write Guideline Code' share the same verb 'write'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L70): SubEpic `Generate UI Components`: Stories under 'Generate UI Components' share the same verb 'generate'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1150): SubEpic `Take UX Artifacts To Other Formats And Back`: Stories under 'Take UX Artifacts To Other Formats And Back' share the same verb 'take'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1236): SubEpic `Track Changes In Git`: Stories under 'Track Changes In Git' share the same verb 'record'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1690): SubEpic `Decouple UIs`: Stories under 'Decouple UIs' share the same verb 'refactor'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1771): SubEpic `Edit Each Practice Graph Using Agentic Operations`: Stories under 'Edit Each Practice Graph Using Agentic Operations' share the same verb 'edit'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2723): SubEpic `Browse The Story Map Artboard`: Stories under 'Browse The Story Map Artboard' share the same verb 'draw'; split by distinct mechanics or merge.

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

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L184): Epic `Start Session`: Epic 'Start Session' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L742): Epic `Customize Board`: Epic 'Customize Board' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L1292): SubEpic `Choose And Hand Off Session`: SubEpic 'Choose And Hand Off Session' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2101): SubEpic `Keep Every Edit In Change Log`: SubEpic 'Keep Every Edit In Change Log' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

**Graph violations:** 30

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2011): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Pass a node no read measured' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2011): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2011): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node no read measured' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2039): Story `Report Runtime Dependency That Should Be Owned`: Scenario 'Pass a class built on each call from a formatted message' runs the same When as 'Pass a dependency that is owned or handed in' in story 'Report Runtime Dependency That Should Be Owned' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2047): Story `Report One-Class Package`: Scenario 'Pass a one-class package that keeps a document beside its class' runs the same When as 'Pass a package that holds several classes' in story 'Report One-Class Package' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A node code declares too is edited on its card's heading lines in its markdown file" runs the same When as "Each practice moves or removes its node on the node's own heading lines in its markdown file" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'Each practice adds a node with its own lines in its markdown file' runs the same When as "Each practice moves or removes its node on the node's own heading lines in its markdown file" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog" runs the same When as "Each practice moves or removes its node on the node's own heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | class ChangeLog | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | harness/graph/change_log.py | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog" runs the same When as "Each practice moves or removes its node on the node's own heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | class ChangeLog | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | harness/graph/change_log.py | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog" runs the same When as "A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | edits the description of | class ChangeLog | harness/graph/change_log.py | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | the new description under the heading of ChangeLog" runs the same When as "A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | edits the description of | class ChangeLog | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | harness/graph/.context/change-log-persistence-model.md | the new description under the heading of ChangeLog" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'Each practice adds a node with its own lines in its markdown file | Clean Engineering | class NodeChange | class FailedWrite | just after it, the last card of the file | harness/graph/.context/change-log-persistence-model.md | the card of FailedWrite at the end of the file' runs the same When as 'Each practice adds a node with its own lines in its markdown file | Clean Engineering | class ChangeLog | class ChangeJournal | just after it | harness/graph/.context/change-log-persistence-model.md | the card of ChangeJournal, its description under it, between the cards of ChangeLog and NodeChange' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'Each practice adds a node with its own lines in its markdown file | DDD | bounded context Catalog | aggregate Shelf | after its aggregates, at the end of the file | .context/domain-model.md | the heading of Shelf at the end of the file, Catalog holding it' runs the same When as 'Each practice adds a node with its own lines in its markdown file | DDD | bounded context Ordering | aggregate Payment | after its aggregates | .context/domain-model.md | the heading of Payment, its description under it, after Order and before Catalog' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'A class takes a new member on its card in its markdown file | operation | after(position: int): list[NodeChange] | class ChangeLog | + after(position: int): list[NodeChange] just after + append(change: NodeChange): NodeChange' runs the same When as 'A class takes a new member on its card in its markdown file | property | first_position: int | class ChangeLog | + first_position: int just after + last_position: int, before ----' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'A class takes a new member on its card in its markdown file | property | position: int | class NodeChange | ------ and + position: int under its description, at the end of the file' runs the same When as 'A class takes a new member on its card in its markdown file | property | first_position: int | class ChangeLog | + first_position: int just after + last_position: int, before ----' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'A class takes a new member on its card in its markdown file | operation | replay_on(graph: Graph): None | class NodeChange | ------, ---- and + replay_on(graph: Graph): None under its description, at the end of the file' runs the same When as 'A class takes a new member on its card in its markdown file | property | first_position: int | class ChangeLog | + first_position: int just after + last_position: int, before ----' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'A class takes a new member on its card in its markdown file | property | position: int | class NodeChange | ------ and + position: int under its description, at the end of the file' runs the same When as 'A class takes a new member on its card in its markdown file | operation | after(position: int): list[NodeChange] | class ChangeLog | + after(position: int): list[NodeChange] just after + append(change: NodeChange): NodeChange' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'A class takes a new member on its card in its markdown file | operation | replay_on(graph: Graph): None | class NodeChange | ------, ---- and + replay_on(graph: Graph): None under its description, at the end of the file' runs the same When as 'A class takes a new member on its card in its markdown file | operation | after(position: int): list[NodeChange] | class ChangeLog | + after(position: int): list[NodeChange] just after + append(change: NodeChange): NodeChange' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario 'A class takes a new member on its card in its markdown file | operation | replay_on(graph: Graph): None | class NodeChange | ------, ---- and + replay_on(graph: Graph): None under its description, at the end of the file' runs the same When as 'A class takes a new member on its card in its markdown file | property | position: int | class NodeChange | ------ and + position: int under its description, at the end of the file' in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A class's member is renamed or taken off by rendering its card again in its markdown file | takes off | operation | append(change: NodeChange): NodeChange | no + append(change: NodeChange): NodeChange after ----" runs the same When as "A class's member is renamed or taken off by rendering its card again in its markdown file | takes off | property | last_position: int | no + last_position: int between ------ and ----" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "A class's member is renamed or taken off by rendering its card again in its markdown file | renames to first_position | property | last_position: int | + first_position: int in place of + last_position: int" runs the same When as "A class's member is renamed or taken off by rendering its card again in its markdown file | renames to add | operation | append(change: NodeChange): NodeChange | + add(change: NodeChange): NodeChange in place of + append(change: NodeChange): NodeChange" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes the aggregate's root | value object OrderLine | Aggregate Root, Entity | .context/domain-model.md | #### OrderLine <<Aggregate Root>> <<Entity>>" runs the same When as "Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes an entity of | value object OrderLine | Entity | .context/domain-model.md | #### OrderLine <<Entity>>" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes a value object of | root Order | Value Object | .context/domain-model.md | #### Order <<Value Object>>" runs the same When as "Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes an entity of | value object OrderLine | Entity | .context/domain-model.md | #### OrderLine <<Entity>>" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2085): Story `Write Node Edit To Markdown`: Scenario "Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes a value object of | root Order | Value Object | .context/domain-model.md | #### Order <<Value Object>>" runs the same When as "Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes the aggregate's root | value object OrderLine | Aggregate Root, Entity | .context/domain-model.md | #### OrderLine <<Aggregate Root>> <<Entity>>" in story 'Write Node Edit To Markdown' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2091): Story `Write Node Edit To Drawio`: Scenario 'A node read from its code is drawn in the drawing of the model that holds it' runs the same When as "Each practice writes its node's edit on the node's own lines in its drawio file" in story 'Write Node Edit To Drawio' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2091): Story `Write Node Edit To Drawio`: Scenario 'A node read from its code is drawn in the drawing of the model that holds it | Clean Engineering | class ChangeLog | code | harness/graph/.context/change-log-persistence-model.drawio' runs the same When as "Each practice writes its node's edit on the node's own lines in its drawio file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.drawio" in story 'Write Node Edit To Drawio' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2091): Story `Write Node Edit To Drawio`: Scenario 'A node read from its code is drawn in the drawing of the model that holds it | DDD | aggregate Order | tactics | .context/domain-model.drawio' runs the same When as "Each practice writes its node's edit on the node's own lines in its drawio file | DDD | aggregate Order | .context/domain-model.drawio" in story 'Write Node Edit To Drawio' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2093): Story `Write Node Edit To Whiteboard`: Scenario 'A node read from its code is drawn on the board of the model that holds it' runs the same When as "Each practice writes its node's edit on the node's own lines in its whiteboard file" in story 'Write Node Edit To Whiteboard' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L2093): Story `Write Node Edit To Whiteboard`: Scenario 'A node read from its code is drawn on the board of the model that holds it | Clean Engineering | class ChangeLog | code | harness/graph/.context/change-log-persistence-model.whiteboard' runs the same When as "Each practice writes its node's edit on the node's own lines in its whiteboard file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.whiteboard" in story 'Write Node Edit To Whiteboard' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery\.context\story-map.md#L3024): Story `Play Prompt Queue`: Scenario 'Pass over done prompts' runs the same When as 'Ask for the next prompt when a turn ends' in story 'Play Prompt Queue' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
