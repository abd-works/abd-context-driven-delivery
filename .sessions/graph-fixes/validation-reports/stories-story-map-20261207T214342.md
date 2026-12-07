# Graph rule validation

**Generated:** 2026-12-07 21:45:46 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-story-map-20261207T214342\graph.json`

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

**Total graph violations:** 48
**Rules with graph hits:** 6
**Candidates for the judge to read:** 10. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 13

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L26)

### `formats-share-identity`

Rule text: [stories/stories.md:27](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L27)

**Graph violations:** 14

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L339): Story `Add Backlog Item`: identity st-zop5l9 is a Scenario in story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L343): Story `Start Backlog Item`: identity st-0wl58d is a Scenario in story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L389): Story `Split Ticket Into Child Tickets`: identity st-q799sy is a Scenario in story_tests/move-work-forward-on-session-board/steer-ticket-sessions/steer-ticket-sessions.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L441): Story `Open Practice Tile`: identity st-5xs6bh is a Scenario in story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/guide-work-through-practices.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L445): Story `Send Next Fidelity Action`: identity st-13qy4e is a Scenario in story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/guide-work-through-practices.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L449): Story `Send Action To Stage Practices`: identity st-wvoyaj is a Scenario in story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/guide-work-through-practices.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L453): Story `Mark Ticket Done In Stage`: identity st-5jv4jb is a Scenario in story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/guide-work-through-practices.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L587): Story `Run Chosen Formats`: identity st-ggz5fz is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L595): Story `Generate Fidelity Output`: identity st-i4mud4 is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L599): Story `Render Fidelity Format`: identity st-xl007a is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L617): Story `Validate Fidelity`: identity st-uspxr3 is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1615): Story `Open Validation Report`: identity st-opv2dr is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1639): Story `Fix Report Violations`: identity st-tu5l3v is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1647): Story `Comment On Report Violation`: identity st-8bx29q is a Scenario in story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate-fidelity-outputs.story.ui.spec.ts and a Story in .context/story-map.md; one identity is one node.

### `verb-noun-format`

Rule text: [stories/stories.md:98](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L98)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L3204): Epic `Custom`: Epic 'Custom': name should start with a verb (got single-word).

### `story-name-captures-system-mechanic`

Rule text: [stories/stories.md:99](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L99)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L587): Story `Run Chosen Formats`: Story 'Run Chosen Formats' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L3165): Story `Run Test Tier`: Story 'Run Test Tier' opens with a generic verb; judge from its context whether it hides the system mechanic (e.g. 'Submit Order').

### `child-count-fits-layer`

Rule text: [stories/stories.md:100](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L100)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L188): Epic `Move Work Forward On Session Board`: epic 'Move Work Forward On Session Board': 10 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L337): SubEpic `Maintain Tickets`: sub-epic 'Maintain Tickets': 10 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L695): SubEpic `Keep CDD Version Current In Chat Bar`: sub-epic 'Keep CDD Version Current In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L831): SubEpic `Integrate Practice Content Editor Apps In Chat Bar`: sub-epic 'Integrate Practice Content Editor Apps In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1154): Epic `Map Work Into Knowledge Graph`: epic 'Map Work Into Knowledge Graph': 10 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L2002): SubEpic `Count And Fix Violations From Chat Bar And Board`: sub-epic 'Count And Fix Violations From Chat Bar And Board': 1 stories (target 2-9)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:101](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L101)

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L317): Story `Close Active Session`: story 'Close Active Session': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1044): Story `Take Artifact To Another Format And Back`: story 'Take Artifact To Another Format And Back': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1048): Story `Take Class Model To Another Format And Back`: story 'Take Class Model To Another Format And Back': 10 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1341): Story `Link Examples To Classes And Steps`: story 'Link Examples To Classes And Steps': 9 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1615): Story `Open Validation Report`: story 'Open Validation Report': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1994): Story `List Every File In Session Folders`: story 'List Every File In Session Folders': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L2108): Story `View File In Source View`: story 'View File In Source View': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L2883): Story `Edit Prompt Steps`: story 'Edit Prompt Steps': 8 scenarios — story is huge (target 1-7)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L3032): Story `Create Whiteboard Artifact For Fidelity File`: story 'Create Whiteboard Artifact For Fidelity File': 9 scenarios — story is huge (target 1-7)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:102](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L102)

**Candidates for the judge to read:** 8

- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L42): SubEpic `Convert Practices To New Guideline Structure`: Stories under 'Convert Practices To New Guideline Structure' share the same verb 'convert'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L54): SubEpic `Write Guideline Code`: Stories under 'Write Guideline Code' share the same verb 'write'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L70): SubEpic `Generate UI Components`: Stories under 'Generate UI Components' share the same verb 'generate'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L269): SubEpic `Steer Ticket Sessions`: Stories under 'Steer Ticket Sessions' share the same verb 'with'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1068): SubEpic `Take UX Artifacts To Other Formats And Back`: Stories under 'Take UX Artifacts To Other Formats And Back' share the same verb 'take'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1213): SubEpic `Edit Each Practice Graph Using Agentic Operations`: Stories under 'Edit Each Practice Graph Using Agentic Operations' share the same verb 'edit'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1663): SubEpic `Edit Nodes In Practice Windows`: Stories under 'Edit Nodes In Practice Windows' share the same verb 'edit'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1679): SubEpic `Decouple UIs`: Stories under 'Decouple UIs' share the same verb 'refactor'; split by distinct mechanics or merge.

### `right-size-story-nodes`

Rule text: [stories/stories.md:103](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L103)

### `behaviours-not-build-tasks`

Rule text: [stories/stories.md:104](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L104)

### `kebab-case-paths`

Rule text: [stories/stories.md:105](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L105)

### `story-map-links-to-markdown`

Rule text: [stories/stories.md:106](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L106)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L659): Epic `Customize Board`: Epic 'Customize Board' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L3202): Epic `Customize Board Flow`: Epic 'Customize Board Flow' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L3204): Epic `Custom`: Epic 'Custom' has no decomposedInto relationship to Epic | SubEpic | Story, which the stories practice schema requires.

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:213](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L213)

**Graph violations:** 15

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L239): Story `Place Ticket In Column`: Scenario 'Follow work into a later stage' runs the same When as 'Place a ticket with no move in the stage of its latest work' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L239): Story `Place Ticket In Column`: Scenario 'Follow work back into an earlier stage' runs the same When as 'Place a ticket with no move in the stage of its latest work' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L239): Story `Place Ticket In Column`: Scenario 'Place a ticket with no move in the earliest stage it has work in' runs the same When as 'Place a ticket with no move in the stage of its latest work' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L239): Story `Place Ticket In Column`: Scenario 'Follow work back into an earlier stage' runs the same When as 'Follow work into a later stage' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L239): Story `Place Ticket In Column`: Scenario 'Place a ticket with no move in the earliest stage it has work in' runs the same When as 'Follow work into a later stage' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L239): Story `Place Ticket In Column`: Scenario 'Place a ticket with no move in the earliest stage it has work in' runs the same When as 'Follow work back into an earlier stage' in story 'Place Ticket In Column' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L301): Story `Activate Ticket`: Scenario 'Reopen a closed ticket by activating it' runs the same When as 'Open a ticket again after its worktree folder was deleted' in story 'Activate Ticket' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L305): Story `Find Ticket Branch And Worktree`: Scenario 'Correct a branch the session records wrongly' runs the same When as 'Find a branch and worktree made outside CDD' in story 'Find Ticket Branch And Worktree' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L637): Story `View Fidelity Files`: Scenario 'Open one tab per format, generated or not' runs the same When as 'Open one tab per format, colored by its practice, generated or not' in story 'View Fidelity Files' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1445): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Pass a node no read measured' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1445): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node whose measure is at its limit' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1445): Story `Check Code Metrics Against Clean Engineering Limits`: Scenario 'Hold a measure to the limit the project sets' runs the same When as 'Pass a node no read measured' in story 'Check Code Metrics Against Clean Engineering Limits' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1473): Story `Report Runtime Dependency That Should Be Owned`: Scenario 'Pass a class built on each call from a formatted message' runs the same When as 'Pass a dependency that is owned or handed in' in story 'Report Runtime Dependency That Should Be Owned' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L1481): Story `Report One-Class Package`: Scenario 'Pass a one-class package that keeps a document beside its class' runs the same When as 'Pass a package that holds several classes' in story 'Report One-Class Package' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\story-map.md#L2847): Story `Play Prompt Queue`: Scenario 'Pass over done prompts' runs the same When as 'Ask for the next prompt when a turn ends' in story 'Play Prompt Queue' and checks mostly the same Thens; merge them into one scenario, or make each show a different case.
