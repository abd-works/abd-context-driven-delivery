# Graph rule validation

**Generated:** 2026-12-07 21:57:23 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-scenarios-20261207T215538\graph.json`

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

**Total graph violations:** 29
**Rules with graph hits:** 1
**AI rules in scope:** 29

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

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:191](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L191)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:192](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L192)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:193](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L193)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:194](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L194)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:195](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L195)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:196](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L196)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:197](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L197)

### `main-flow-first`

Rule text: [stories/stories.md:198](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L198)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:199](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L199)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:200](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L200)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:201](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L201)

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L202)

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L204)

### `expressive-system-interactions`

Rule text: [stories/stories.md:205](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L205)

### `and-chaining`

Rule text: [stories/stories.md:206](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L206)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:207](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L207)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:208](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L208)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:209](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L209)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:210](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L210)

### `then-observes-an-example`

Rule text: [stories/stories.md:211](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L211)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:212](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L212)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:213](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L213)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:214](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L214)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:215](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L215)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 29

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L40): Example `at version 41`: Example 'at version 41' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L40): Example `at version 41`: Example 'at version 41' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L41): Example `at version 42`: Example 'at version 42' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L41): Example `at version 42`: Example 'at version 42' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L47): Example `three panes on`: Example 'three panes on' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L48): Example `every pane off`: Example 'every pane off' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L49): Example `board and graph`: Example 'board and graph' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L50): Example `Story UI on by hand`: Example 'Story UI on by hand' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L74): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L40): Example `graph-fixes`: Example 'graph-fixes' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L40): Example `graph-fixes`: Example 'graph-fixes' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L46): Example `three panes on`: Example 'three panes on' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L47): Example `every pane off`: Example 'every pane off' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L48): Example `Story UI off`: Example 'Story UI off' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L49): Example `board and graph halves`: Example 'board and graph halves' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L50): Example `explorer and viewer side by side`: Example 'explorer and viewer side by side' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L51): Example `viewer stacked on explorer`: Example 'viewer stacked on explorer' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L40): Example `board leads`: Example 'board leads' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L41): Example `graph leads the explorer`: Example 'graph leads the explorer' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L42): Example `explorer not following`: Example 'explorer not following' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L43): Example `graph leads alone`: Example 'graph leads alone' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L44): Example `no parent`: Example 'no parent' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.

## Judgment — `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md`

No judged rule fails. Each scenario's first Givens now link the session and pane layout example the Thens observe. The Givens state where the page starts: the repo selected, the session open at its stage, the practices it saved as enabled or disabled, and the panes on and off.

## Judgment — `story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md`

No judged rule fails. Practices are enabled and disabled, as the session saved them; panes turn on and off.

## Judgment — `story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md`

No judged rule fails.

## Graph hits judged noise

| File:line | Rule | Why it is noise |
|---|---|---|
| story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md:35 | conforms-to-schema | retrievedUsing is set only when an acceptance test's code reads the example's property; at the scenarios fidelity no test code exists yet. The same applies to every retrievedUsing hit in the three files. |
| story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md:35 | conforms-to-schema | The session table links `session-model.md#session`. The graph reads Session from `space/session/session.py`, with the model heading only as `written_in`, so the heading link is not followed to the class. The same applies to the session examples and the outline's practice column (PracticeSessionOutput) in choose_panes_to_show. This is a graph defect, not a scenario defect. |
