# Graph rule validation

**Generated:** 2026-12-08 02:03:11 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-scenarios-20261208T020024\graph.json`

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

**Total graph violations:** 45
**Rules with graph hits:** 3
**Candidates for the judge to read:** 3. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 28

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:190](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L190)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:191](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L191)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:192](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L192)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:193](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L193)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:194](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L194)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:195](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L195)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:196](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L196)

### `main-flow-first`

Rule text: [stories/stories.md:197](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L197)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:198](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L198)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:199](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L199)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:200](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L200)

### `but-marks-missing-state`

Rule text: [stories/stories.md:201](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L201)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L94): Then `but Stories stays disabled`: But step should mark missing or absent state, not a consequence: 'Stories stays disabled'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L108): Then `but nothing else passes between the panes`: But step should mark missing or absent state, not a consequence: 'nothing else passes between the panes'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L66): Then `but none of them draws its own top bar, with the session picker and filters each app shows when it is opened on its own`: But step should mark missing or absent state, not a consequence: 'none of them draws its own top bar, with the session picker and filters each app shows when it is opened on its own'.

### `when-holds-the-operation`

Rule text: [stories/stories.md:202](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L202)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:203](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L203)

### `expressive-system-interactions`

Rule text: [stories/stories.md:204](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L204)

### `and-chaining`

Rule text: [stories/stories.md:205](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L205)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:206](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L206)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L75): Scenario `Turn on Stories with a pane that shows it`: Scenario outline 'Turn on Stories with a pane that shows it' needs more than two example rows (found 2).

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:207](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L207)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:208](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L208)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:209](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L209)

### `then-observes-an-example`

Rule text: [stories/stories.md:210](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L210)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L62): Then `then the session's selection holds ${selected}`: Then "the session's selection holds ${selected}" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L63): Then `and ${child} shows ${shown}`: Then '${child} shows ${shown}' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:211](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L211)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:212](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L212)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:213](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L213)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:214](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L214)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 42

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L40): Example `filtered to Discovery`: Example 'filtered to Discovery' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L40): Example `filtered to Discovery`: Example 'filtered to Discovery' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L41): Example `Stories disabled`: Example 'Stories disabled' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L41): Example `Stories disabled`: Example 'Stories disabled' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L47): Example `three panes on`: Example 'three panes on' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L48): Example `every pane off`: Example 'every pane off' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L49): Example `board and graph`: Example 'board and graph' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L50): Example `Story UI on by hand`: Example 'Story UI on by hand' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L51): Example `graph leads the board`: Example 'graph leads the board' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L75): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L75): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L75): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L75): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L40): Example `graph-fixes`: Example 'graph-fixes' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L40): Example `graph-fixes`: Example 'graph-fixes' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L46): Example `three panes on`: Example 'three panes on' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L47): Example `every pane off`: Example 'every pane off' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L48): Example `Story UI off`: Example 'Story UI off' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L49): Example `board and graph halves`: Example 'board and graph halves' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L50): Example `explorer and viewer side by side`: Example 'explorer and viewer side by side' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L51): Example `viewer stacked on explorer`: Example 'viewer stacked on explorer' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L40): Example `board leads`: Example 'board leads' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L41): Example `graph leads the explorer`: Example 'graph leads the explorer' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L42): Example `explorer not following`: Example 'explorer not following' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L43): Example `graph leads alone`: Example 'graph leads alone' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L44): Example `no parent`: Example 'no parent' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-5`: Example 'example-5' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-5`: Example 'example-5' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-6`: Example 'example-6' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-6`: Example 'example-6' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-7`: Example 'example-7' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-7`: Example 'example-7' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-8`: Example 'example-8' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L58): Example `example-8`: Example 'example-8' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
