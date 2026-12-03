# Graph rule validation

**Generated:** 2026-12-02 23:36:24 UTC
**Project:** abd-cdd-group-members-by-concept
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-group-members-by-concept\.sessions\group-members-by-concept-in-the-knowledge-graph\.context\checked-graphs\stories-story-map-20261202T231745\graph.json`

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
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `scripts`
- `scripts/names_exist`
- `scripts/unit_guard`
- `space`
- `space/.context`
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
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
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

**Total graph violations:** 49
**Rules with graph hits:** 3
**Candidates for the judge to read:** 3. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 12

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `verb-noun-format`

Rule text: [stories/stories.md:83](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L83)

### `story-name-captures-system-mechanic`

Rule text: [stories/stories.md:84](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L84)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L750): Story `Run Chosen Formats`: Story 'Run Chosen Formats' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2978): Story `Run Test Tier`: Story 'Run Test Tier' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').

### `child-count-fits-layer`

Rule text: [stories/stories.md:85](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L85)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L328): Epic `Move Work Forward On Session Board`: epic 'Move Work Forward On Session Board': 10 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L492): SubEpic `Maintain Tickets`: sub-epic 'Maintain Tickets': 10 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L744): SubEpic `Generate Fidelity Outputs On Board`: sub-epic 'Generate Fidelity Outputs On Board': 10 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L782): SubEpic `Validate Fidelity Outputs On Board`: sub-epic 'Validate Fidelity Outputs On Board': 10 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1122): Epic `Review Generated Work In File Viewer`: epic 'Review Generated Work In File Viewer': 11 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1484): SubEpic `Filter Files In Files App`: sub-epic 'Filter Files In Files App': 10 stories (target 2-9)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:86](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L86)

**Graph violations:** 26

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L202): Story `Take Artifact To Another Format And Back`: story 'Take Artifact To Another Format And Back': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L206): Story `Take Class Model To Another Format And Back`: story 'Take Class Model To Another Format And Back': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L334): Story `Display Board Server Health`: story 'Display Board Server Health': 12 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L378): Story `Display Ticket Card`: story 'Display Ticket Card': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L390): Story `Arrange Board And Details`: story 'Arrange Board And Details': 11 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L394): Story `Display Ticket Details`: story 'Display Ticket Details': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L402): Story `Arrange Side Panel`: story 'Arrange Side Panel': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L420): Story `Open Ticket Session`: story 'Open Ticket Session': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L444): Story `Activate Ticket`: story 'Activate Ticket': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L456): Story `Restrict Actions To Active Session`: story 'Restrict Actions To Active Session': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L460): Story `Move Ticket`: story 'Move Ticket': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L468): Story `Close Active Session`: story 'Close Active Session': 14 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L484): Story `Write Ticket Handoff`: story 'Write Ticket Handoff': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L494): Story `Add Backlog Item`: story 'Add Backlog Item': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L498): Story `Start Backlog Item`: story 'Start Backlog Item': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L544): Story `Split Ticket Into Child Tickets`: story 'Split Ticket Into Child Tickets': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L596): Story `Open Practice Tile`: story 'Open Practice Tile': 14 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L604): Story `Send Next Fidelity Action`: story 'Send Next Fidelity Action': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L746): Story `Choose Action And Formats`: story 'Choose Action And Formats': 12 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L792): Story `Open Validation Report`: story 'Open Validation Report': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L796): Story `Fix Report Violations`: story 'Fix Report Violations': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1004): Story `Debug A Failure From Chat Bar`: story 'Debug A Failure From Chat Bar': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1350): Story `Edit Prompt Steps`: story 'Edit Prompt Steps': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1496): Story `List Every File In Session Folders`: story 'List Every File In Session Folders': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1634): Story `Read Story Map Into Stories Tree`: story 'Read Story Map Into Stories Tree': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2762): Story `Create Whiteboard Artifact For Fidelity File`: story 'Create Whiteboard Artifact For Fidelity File': 9 scenarios — story is huge (target 1-7)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:87](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L87)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L152): SubEpic `Take UX Artifacts To Other Formats And Back`: Stories under 'Take UX Artifacts To Other Formats And Back' share the same verb 'take'; split by distinct mechanics or merge.

### `right-size-story-nodes`

Rule text: [stories/stories.md:88](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L88)

### `behaviours-not-build-tasks`

Rule text: [stories/stories.md:89](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L89)

### `kebab-case-paths`

Rule text: [stories/stories.md:90](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L90)

### `story-map-links-to-markdown`

Rule text: [stories/stories.md:91](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L91)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:189](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L189)

**Graph violations:** 17

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L382): Story `Place Ticket In Column`: Scenario 'Follow work into a later stage' runs the same When as 'Place a ticket with no move in the stage of its latest work' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L382): Story `Place Ticket In Column`: Scenario 'Follow work back into an earlier stage' runs the same When as 'Place a ticket with no move in the stage of its latest work' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L382): Story `Place Ticket In Column`: Scenario 'Place a ticket with no move in the earliest stage it has work in' runs the same When as 'Place a ticket with no move in the stage of its latest work' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L382): Story `Place Ticket In Column`: Scenario 'Follow work back into an earlier stage' runs the same When as 'Follow work into a later stage' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L382): Story `Place Ticket In Column`: Scenario 'Place a ticket with no move in the earliest stage it has work in' runs the same When as 'Follow work into a later stage' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L382): Story `Place Ticket In Column`: Scenario 'Place a ticket with no move in the earliest stage it has work in' runs the same When as 'Follow work back into an earlier stage' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L444): Story `Activate Ticket`: Scenario 'Reopen a closed ticket by activating it' runs the same When as 'Open a ticket again after its worktree folder was deleted' in story 'Activate Ticket' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L448): Story `Find Ticket Branch And Worktree`: Scenario 'Correct a branch the session records wrongly' runs the same When as 'Find a branch and worktree made outside CDD' in story 'Find Ticket Branch And Worktree' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L494): Story `Add Backlog Item`: Scenario 'Add an idea to the Backlog' runs the same When as 'Add an idea to the Backlog' in story 'Add Backlog Item' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L498): Story `Start Backlog Item`: Scenario 'Start a backlog item in a chosen folder' runs the same When as 'Start a backlog item in a chosen folder' in story 'Start Backlog Item' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L832): Story `View Fidelity Files`: Scenario 'Open one tab per format, generated or not' runs the same When as 'Open one tab per format, colored by its practice, generated or not' in story 'View Fidelity Files' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L1314): Story `Play Prompt Queue`: Scenario 'Pass over done prompts' runs the same When as 'Ask for the next prompt when a turn ends' in story 'Play Prompt Queue' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2609): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Pass a node no read measured' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2609): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2609): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node no read measured' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2637): Story `Report Runtime Dependency That Should Be Owned`: Scenario 'Pass a class built on each call from a formatted message' runs the same When as 'Pass a dependency that is owned or handed in' in story 'Report Runtime Dependency That Should Be Owned' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-group-members-by-concept\.context\story-map.md#L2645): Story `Report One-Class Package`: Scenario 'Pass a one-class package that keeps a document beside its class' runs the same When as 'Pass a package that holds several classes' in story 'Report One-Class Package' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
