# Graph rule validation

**Generated:** 2026-12-19 06:57:04 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-acceptance-tests-20261219T065633\graph.json`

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
- `harness/content_viewer`
- `harness/design_canvas`
- `harness/diagnostics`
- `harness/drawio`
- `harness/e2e_review`
- `harness/evals`
- `harness/git`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/hooks`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `harness/windows`
- `panel/apps`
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
- `story_tests/move-work-forward`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/.context`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 58
**Rules with graph hits:** 5
**Schema violations:** 20. Nodes that break what their schema asks of them (`conforms-to-schema`).
**Rule violations:** 38, of 4 rules.
**Candidates for the judge to read:** 4. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**Not a check of everything:** A read of every file for the rules that compare files is under way: 3225 of 3492 files read. Check again once it ends.
**AI rules in scope:** 61

## Schema violations

Each node that breaks what its schema asks of it: a relationship it lacks, leads to too few or too many nodes by, or leads by to a node of a type the schema does not name. The rules' own findings follow under Rules.

**Graph violations:** 20

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L60): Example `EMPTY_CART_COMMENT`: Example 'EMPTY_CART_COMMENT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L60): Example `EMPTY_CART_COMMENT`: Example 'EMPTY_CART_COMMENT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L60): Example `ORDER_FILE`: Example 'ORDER_FILE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L60): Example `ORDER_FILE`: Example 'ORDER_FILE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L130): Example `CHECKOUT_CHAT`: Example 'CHECKOUT_CHAT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L130): Example `CHECKOUT_CHAT`: Example 'CHECKOUT_CHAT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L149): Example `EMPTY_CART_FILL`: Example 'EMPTY_CART_FILL' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L149): Example `EMPTY_CART_FILL`: Example 'EMPTY_CART_FILL' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L168): Example `LINE_30_COMMENT`: Example 'LINE_30_COMMENT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L168): Example `LINE_30_COMMENT`: Example 'LINE_30_COMMENT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L168): Example `LINE_40_COMMENT`: Example 'LINE_40_COMMENT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L168): Example `LINE_40_COMMENT`: Example 'LINE_40_COMMENT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L210): Example `open_board_project`: Example 'open_board_project' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L210): Example `open_board_project`: Example 'open_board_project' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Example `EDITED_LINE_14`: Example 'EDITED_LINE_14' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Example `EDITED_LINE_14`: Example 'EDITED_LINE_14' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Example `ORDER_TEXT`: Example 'ORDER_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Example `ORDER_TEXT`: Example 'ORDER_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Example `PLACE_LINES`: Example 'PLACE_LINES' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Example `PLACE_LINES`: Example 'PLACE_LINES' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L26)

### `node-tools-first`

Rule text: [stories/stories.md:381](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L381)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:384](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L384)

### `shared-example-fixtures`

Rule text: [stories/stories.md:385](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L385)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:386](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L386)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:387](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L387)

### `every-step-captured`

Rule text: [stories/stories.md:388](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L388)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:389](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L389)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:390](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L390)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:391](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L391)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:392](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L392)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:393](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L393)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:394](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L394)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:395](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L395)

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L75): When `when the Person adds the file comment *name these as person goals* to the selection`: When 'when the Person adds the file comment *name these as person goals* to the selection' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L84): When `when the Person views *order.py* again after the Files app reloads`: When 'when the Person views *order.py* again after the Files app reloads' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L90): When `when the Person adds the comment *split this by payment* to *Add Book To Cart*`: When 'when the Person adds the comment *split this by payment* to *Add Book To Cart*' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L98): When `when the Person right-clicks *Stories*`: When 'when the Person right-clicks *Stories*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L223): When `when the Person views *order.py*`: When 'when the Person views *order.py*' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L308): When `when the Person comments *split this by payment* on it`: When 'when the Person comments *split this by payment* on it' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L322): When `when the Content Viewer shows *.context/story-map.md*`: When 'when the Content Viewer shows *.context/story-map.md*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L334): When `when the Content Viewer shows *.context/story-map.md*`: When 'when the Content Viewer shows *.context/story-map.md*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L359): When `when the Person comments *split this by payment* on line 120`: When 'when the Person comments *split this by payment* on line 120' calls nothing: call the domain operation it tests in the step.

### `story-test-writes-its-scenarios-steps`

Rule text: [stories/stories.md:396](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L396)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L123): Scenario `Delete a file comment`: The story test of 'Delete a file comment' writes other steps than its scenario, so some steps show no code: comment-on-any-window.story.shared.py has no line for 'no comment marker shows beside line 12'. Write the same steps in both.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L260): Scenario `Clear the processed comments, keeping the rest`: The story test of 'Clear the processed comments, keeping the rest' writes other steps than its scenario, so some steps show no code: comment-on-any-window.story.shared.py has no line for 'no comment marker shows beside line 12'. Write the same steps in both.

### `extract-assertion-helper`

Rule text: [stories/stories.md:397](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L397)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:178](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L178)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:181](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L181)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:182](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L182)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:183](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L183)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:184](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L184)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:185](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L185)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:186](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L186)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:187](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L187)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:188](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L188)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:189](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L189)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:192](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L192)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:193](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L193)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:194](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L194)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:195](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L195)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:196](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L196)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:197](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L197)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:198](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L198)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:199](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L199)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:200](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L200)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:201](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L201)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:202](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L202)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:203](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L203)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:204](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L204)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:205](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L205)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:206](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L206)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:207](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L207)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:208](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L208)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:209](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L209)

### `one-server-per-file`

Rule text: [tdd/tdd.md:210](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L210)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:211](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L211)

### `budget-never-raised`

Rule text: [tdd/tdd.md:212](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L212)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:215](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L215)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:216](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L216)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:219](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L219)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:220](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L220)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:221](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L221)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:222](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L222)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:223](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L223)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:224](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L224)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L140)

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L217)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L188): Then `but once the Person turns Send fixes directly off again, the next comment sent waits in *checkout-chat*'s prompt as a fill`: But step should mark missing or absent state, not a consequence: "once the Person turns Send fixes directly off again, the next comment sent waits in *checkout-chat*'s prompt as a fill".

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L231)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L210): Scenario `Mark a comment processed once the chat has worked on it`: Scenario 'Mark a comment processed once the chat has worked on it' of the Chat's story 'Mark Comment Processed' has no When in which the Chat acts ("*checkout-chat*'s turn ends"); merge it into a scenario the Chat acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L250): Scenario `Show the agent's change to the open file`: Scenario "Show the agent's change to the open file" of the Files App's story 'Show Changed File After Comment' has no When in which the Files App acts ('the file comment *order.py:L12-L14* is marked processed'); merge it into a scenario the Files App acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L271): Scenario `Mark the line the chat changed, with the line it replaced`: Scenario 'Mark the line the chat changed, with the line it replaced' of the Files App's story 'Show AI Changes As Diff' has no When in which the Files App acts ('the file comment *order.py:L12-L14* is marked processed'); merge it into a scenario the Files App acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L279): Scenario `Mark the lines the chat added`: Scenario 'Mark the lines the chat added' of the Files App's story 'Show AI Changes As Diff' has no When in which the Files App acts ('the file comment *order.py:L12-L14* is marked processed'); merge it into a scenario the Files App acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L287): Scenario `Mark nothing when the chat left the file as it was`: Scenario 'Mark nothing when the chat left the file as it was' of the Files App's story 'Show AI Changes As Diff' has no When in which the Files App acts ('the file comment *order.py:L12-L14* is marked processed'); merge it into a scenario the Files App acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L318): Scenario `A node comment stays on its node when lines above it are added`: Scenario 'A node comment stays on its node when lines above it are added' of the Person's story 'Keep A Node Comment When Its Lines Move' has no When in which the Person acts ('the Content Viewer shows *.context/story-map.md*'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L330): Scenario `A comment on a node the graph no longer holds is refused`: Scenario 'A comment on a node the graph no longer holds is refused' of the Person's story 'Keep A Node Comment When Its Lines Move' has no When in which the Person acts ('the Content Viewer shows *.context/story-map.md*'); merge it into a scenario the Person acts in, or move it to a system story.

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L227)

**Graph violations:** 20

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L76): Then `then story-review's file comments hold *review/.context/story-map.md:L6-L7* with that comment, the same comment the source view keeps for those lines`: Then "story-review's file comments hold *review/.context/story-map.md:L6-L7* with that comment, the same comment the source view keeps for those lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L77): Then `and a comment marker shows beside *Handle Ticket Deletion* on the rendered page, not sent`: Then 'a comment marker shows beside *Handle Ticket Deletion* on the rendered page, not sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L78): Then `and the Person can open, edit, delete and send it from that marker as from the source view's`: Then "the Person can open, edit, delete and send it from that marker as from the source view's" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L79): Then `but text selected inside a callout opened in place offers no comment, since it shows another file's lines`: Then "text selected inside a callout opened in place offers no comment, since it shows another file's lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L91): Then `then checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent`: Then "checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L92): Then `and the Knowledge Graph marks *Add Book To Cart* with *split this by payment*, not sent`: Then 'the Knowledge Graph marks *Add Book To Cart* with *split this by payment*, not sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L93): Then `and the guidance panel counts 1 comment not sent`: Then 'the guidance panel counts 1 comment not sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L99): Then `then the page says *Stories takes no comment: a comment is kept on a node's path, and the graph gives it none*`: Then "the page says *Stories takes no comment: a comment is kept on a node's path, and the graph gives it none*" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L100): Then `then checkout-flow's comments hold no comment`: Then "checkout-flow's comments hold no comment" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L106): Then `then the page says *no node of stories is at sell-books/fill-cart/remove-book-from-cart, so the comment was not kept*`: Then 'the page says *no node of stories is at sell-books/fill-cart/remove-book-from-cart, so the comment was not kept*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L107): Then `and checkout-flow's comments hold no comment`: Then "checkout-flow's comments hold no comment" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L314): Then `then the story carries the comment, not sent`: Then 'the story carries the comment, not sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L315): Then `and the Content Viewer shows it on the story's line of the story map`: Then "the Content Viewer shows it on the story's line of the story map" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L316): Then `and the Knowledge Graph shows it on the story's node`: Then "the Knowledge Graph shows it on the story's node" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L328): Then `then the comment sits on the story's new line`: Then "the comment sits on the story's new line" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L340): Then `then the comment is listed as naming no node, with the path it was made on`: Then 'the comment is listed as naming no node, with the path it was made on' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L341): Then `but it sits on no line`: Then 'it sits on no line' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L354): Then `then the comment sits on lines 4 to 6 of *README.md*, not sent`: Then 'the comment sits on lines 4 to 6 of *README.md*, not sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L365): Then `then the comment is kept on the story *Add Book To Cart*`: Then 'the comment is kept on the story *Add Book To Cart*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L366): Then `and it moves with the story's line`: Then "it moves with the story's line" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L98): When `when the Person right-clicks *Stories*`: When step 'the Person right-clicks *Stories*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L133): When `when the Person presses the words of the guidance panel's comment count`: When step "the Person presses the words of the guidance panel's comment count" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/comment-on-any-window/comment_on_any_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\comment-on-any-window\comment_on_any_window_story.test.md#L141): When `when the Person presses the words of the guidance panel's comment count`: When step "the Person presses the words of the guidance panel's comment count" names a UI gesture; state the domain intent instead.
