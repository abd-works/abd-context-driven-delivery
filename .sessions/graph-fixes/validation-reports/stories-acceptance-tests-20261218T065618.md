# Graph rule validation

**Generated:** 2026-12-18 06:56:33 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-acceptance-tests-20261218T065618\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/apps`
- `harness/chat`
- `harness/chat-ui`
- `harness/content_viewer`
- `harness/diagnostics`
- `harness/e2e_review`
- `harness/evals`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/windows`
- `scripts`
- `space`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
- `space/session`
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
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/.context`
- `tools/error_display`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 53
**Rules with graph hits:** 5
**Candidates for the judge to read:** 91. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 61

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

**Graph violations:** 30

- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L62): When `when the Person opens the call to Board.reread in Ticket.delete`: When 'when the Person opens the call to Board.reread in Ticket.delete' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L71): When `when the Person views the line `class Ticket:` and the lines of Ticket's own operations`: When "when the Person views the line `class Ticket:` and the lines of Ticket's own operations" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L80): When `when the Person views Ticket.delete`: When 'when the Person views Ticket.delete' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L89): When `when the Person unfolds Ticket.delete and opens the call `self.close()`, whose `if` block is still folded`: When 'when the Person unfolds Ticket.delete and opens the call `self.close()`, whose `if` block is still folded' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L102): When `when the Person views Ticket.delete`: When 'when the Person views Ticket.delete' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L262): When `when the Person presses the callout mark beside Delete Ticket`: When 'when the Person presses the callout mark beside Delete Ticket' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L73): When `when the Person views *board.py*`: When 'when the Person views *board.py*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L80): When `when the Person presses Source`: When 'when the Person presses Source' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L82): When `when the Person presses Rendered`: When 'when the Person presses Rendered' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L90): When `when the Person opens that violation`: When 'when the Person opens that violation' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L96): When `when the Person views *order.py*`: When 'when the Person views *order.py*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L104): When `when the Person views *order.py*`: When 'when the Person views *order.py*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L113): When `when the Person views *order.py*`: When 'when the Person views *order.py*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L122): When `when the Person views *big.py*`: When 'when the Person views *big.py*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L129): When `when the Person views *ticket.py*`: When 'when the Person views *ticket.py*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L147): When `when the Person views <file>`: When 'when the Person views <file>' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L162): When `when the Person views *ordering.html*`: When 'when the Person views *ordering.html*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L164): When `when the Person presses *Browse <all>*`: When 'when the Person presses *Browse <all>*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L166): When `when the Person zooms the mockup in`: When 'when the Person zooms the mockup in' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L168): When `when the Person plays the next story step`: When 'when the Person plays the next story step' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L177): When `when the Person views *domain-model.md*`: When 'when the Person views *domain-model.md*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L186): When `when the Person views *story-map.md*`: When 'when the Person views *story-map.md*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L195): When `when the Person views it`: When 'when the Person views it' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L203): When `when the Person views it`: When 'when the Person views it' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L269): When `when an agent saves *debug/debug-20261116T225500.md* in checkout-flow's folder with session.write_file, naming the session *checkout-flow*`: When "when an agent saves *debug/debug-20261116T225500.md* in checkout-flow's folder with session.write_file, naming the session *checkout-flow*" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L278): When `when an agent saves *.sessions/checkout-flow/session.json* with session.write_file`: When 'when an agent saves *.sessions/checkout-flow/session.json* with session.write_file' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L64): When `when the Person opens *.context/story-map.md* in the Content Viewer`: When 'when the Person opens *.context/story-map.md* in the Content Viewer' has a realization that names no operation of the model its domain terms link to: link the step's domain terms to the classes the realization calls, and name in the realization an operation the model declares.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L78): When `when the Person opens *.context/story-map.md* in the Content Viewer`: When 'when the Person opens *.context/story-map.md* in the Content Viewer' has a realization that names no operation of the model its domain terms link to: link the step's domain terms to the classes the realization calls, and name in the realization an operation the model declares.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L92): When `when the Person opens *.context/story-map.md* in the Content Viewer`: When 'when the Person opens *.context/story-map.md* in the Content Viewer' has a realization that names no operation of the model its domain terms link to: link the step's domain terms to the classes the realization calls, and name in the realization an operation the model declares.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L115): When `when the Person opens {file} in the Content Viewer`: When 'when the Person opens {file} in the Content Viewer' has a realization that names no operation of the model its domain terms link to: link the step's domain terms to the classes the realization calls, and name in the realization an operation the model declares.

### `story-test-writes-its-scenarios-steps`

Rule text: [stories/stories.md:396](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L396)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L121): Scenario `Fold the file's class, its operations and their blocks`: The story test of "Fold the file's class, its operations and their blocks" writes other steps than its scenario, so some steps show no code: fold-and-mark-code-in-source-view.story.shared.py has no line for 'the source view offers a fold of *Order*, of *place* and of the *if*, each at its first line, as an IDE does'. Write the same steps in both.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L59): Scenario `A call to an operation in another file opens in place`: The story test of 'A call to an operation in another file opens in place' writes other steps than its scenario, so some steps show no code: open-links-in-place-in-content-viewer.story.shared.py has no line for 'the Person opens the call to Board.reread in Ticket.delete'. Write the same steps in both.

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

**Candidates for the judge to read:** 10

- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L136): Then `but a heading inside a code block folds nothing`: But step should mark missing or absent state, not a consequence: 'a heading inside a code block folds nothing'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L73): Then `but a line inside Ticket that names the class Board still opens Board`: But step should mark missing or absent state, not a consequence: 'a line inside Ticket that names the class Board still opens Board'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L192): Then `but the When that calls Ticket.delete carries none`: But step should mark missing or absent state, not a consequence: 'the When that calls Ticket.delete carries none'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L397): Then `but none for *Cart.add*`: But step should mark missing or absent state, not a consequence: 'none for *Cart.add*'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L170): Then `but nothing the mockup runs reaches the Files app`: But step should mark missing or absent state, not a consequence: 'nothing the mockup runs reaches the Files app'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L179): Then `but HTML the file holds in lower case, such as *<details>*, is still drawn as HTML`: But step should mark missing or absent state, not a consequence: 'HTML the file holds in lower case, such as *<details>*, is still drawn as HTML'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L271): Then `but a file named outside the session's folder and its roots is still refused`: But step should mark missing or absent state, not a consequence: "a file named outside the session's folder and its roots is still refused".
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L282): Then `but session.read_file still reads *session.json*`: But step should mark missing or absent state, not a consequence: 'session.read_file still reads *session.json*'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L304): Then `but a file whose name only starts with *.git*, such as *.gitignore*, is read and saved as any other`: But step should mark missing or absent state, not a consequence: 'a file whose name only starts with *.git*, such as *.gitignore*, is read and saved as any other'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L141): Then `but the When's line carries nothing, since ticket.py is Clean Engineering's`: But step should mark missing or absent state, not a consequence: "the When's line carries nothing, since ticket.py is Clean Engineering's".

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 10

- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L129): Example `++a class beside a story++`: Example '++a class beside a story++' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L129): Example `++a class beside a story++`: Example '++a class beside a story++' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L130): Example `++a class beside a step++`: Example '++a class beside a step++' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L130): Example `++a class beside a step++`: Example '++a class beside a step++' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L131): Example `++an operation beside a code step++`: Example '++an operation beside a code step++' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L131): Example `++an operation beside a code step++`: Example '++an operation beside a code step++' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L132): Example `++a story beside a screen++`: Example '++a story beside a screen++' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L132): Example `++a story beside a screen++`: Example '++a story beside a screen++' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L136): Example `STEP_STORY_WHEN_LINE`: Example 'STEP_STORY_WHEN_LINE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L136): Example `STEP_STORY_WHEN_LINE`: Example 'STEP_STORY_WHEN_LINE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:205](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L205)

**Candidates for the judge to read:** 60

- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L134): When `when the Person views *README.md*`: Step 'the Person views *README.md*' does not name a domain concept (Order, Order); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L135): Then `then the source view offers a fold of each heading over its section, *# Checkout* over both of the others`: Step 'the source view offers a fold of each heading over its section, *# Checkout* over both of the others' does not name a domain concept (Order, Order); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L136): Then `but a heading inside a code block folds nothing`: Step 'a heading inside a code block folds nothing' does not name a domain concept (Order, Order); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L146): Then `and it marks no broken rule`: Step 'it marks no broken rule' does not name a domain concept (Order, Order); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L190): Then `then the source view marks lines 12 to 14 with *vocabulary-traces-to-source*: *EmptyCartError should say which cart and why*`: Step 'the source view marks lines 12 to 14 with *vocabulary-traces-to-source*: *EmptyCartError should say which cart and why*' does not name a domain concept (Order, Order); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L61): Given `given the Knowledge Graph app shows checkout-flow's graph and ticket.py is open`: Step "the Knowledge Graph app shows checkout-flow's graph and ticket.py is open" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L64): Then `and ticket.py stays open where it was`: Step 'ticket.py stays open where it was' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L95): Given `given the Knowledge Graph app was never opened on checkout-flow`: Step 'the Knowledge Graph app was never opened on checkout-flow' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L96): When `when the Person opens ticket.py`: Step 'the Person opens ticket.py' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L97): Then `then its calls show as written, with no fold to open them`: Step 'its calls show as written, with no fold to open them' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L118): Given `given the Files app lists the bookshop's model document `bookshop/.context/bookshop-model.md`, whose ++Cart++ writes ++id++ first, then ++lines++ and ++addLine++ under `// Lines` and ++total++ under `// Price`, and the graph is read`: Step "the Files app lists the bookshop's model document `bookshop/.context/bookshop-model.md`, whose ++Cart++ writes ++id++ first, then ++lines++ and ++addLine++ under `// Lines` and ++total++ under `// Price`, and the graph is read" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L119): When `when the Person opens ++Cart++ in the Knowledge Graph app's Clean Engineering tree`: Step "the Person opens ++Cart++ in the Knowledge Graph app's Clean Engineering tree" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L120): Then `then ++Cart++ shows its members under no concept, ++id++ among its properties, then Lines, then Price`: Step '++Cart++ shows its members under no concept, ++id++ among its properties, then Lines, then Price' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L121): Then `and opening Lines shows ++lines++ and ++addLine++, and no member shows both under Lines and straight under ++Cart++`: Step 'opening Lines shows ++lines++ and ++addLine++, and no member shows both under Lines and straight under ++Cart++' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L127): Given `given the Files app lists the bookshop's model document, whose Cart holds ++Line++, which writes no concept heading, and the graph is read`: Step "the Files app lists the bookshop's model document, whose Cart holds ++Line++, which writes no concept heading, and the graph is read" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L128): When `when the Person opens ++Line++ in the Knowledge Graph app's Clean Engineering tree`: Step "the Person opens ++Line++ in the Knowledge Graph app's Clean Engineering tree" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L129): Then `then ++Line++ shows its members straight under it, with no concept`: Step '++Line++ shows its members straight under it, with no concept' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L141): Given `given the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios`: Step "the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L142): When `when the Person selects the story Delete Ticket`: Step 'the Person selects the story Delete Ticket' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L143): Then `then the story map opens at line 5, Delete Ticket's line`: Step "the story map opens at line 5, Delete Ticket's line" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L144): Then `and the scenarios file opens below it at lines 3 to 9, from Delete Ticket's own heading through its scenario a ticket is deleted`: Step "the scenarios file opens below it at lines 3 to 9, from Delete Ticket's own heading through its scenario a ticket is deleted" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L150): Given `given the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios`: Step "the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L151): When `when the Person selects the sub-epic Remove Tickets`: Step 'the Person selects the sub-epic Remove Tickets' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L152): Then `then the scenarios file opens from its Sub-epic: Remove Tickets heading, on line 1, through its last scenario`: Step 'the scenarios file opens from its Sub-epic: Remove Tickets heading, on line 1, through its last scenario' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L156): Given `given the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios`: Step "the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L157): When `when the Person selects the scenario a ticket is deleted`: Step 'the Person selects the scenario a ticket is deleted' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L158): Then `then the scenarios file opens at lines 5 to 9, its heading through its Then`: Step 'the scenarios file opens at lines 5 to 9, its heading through its Then' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L164): Given `given the Files app shows the Stories tree of Reopen Ticket's scenarios, whose Examples table both of its scenarios use`: Step "the Files app shows the Stories tree of Reopen Ticket's scenarios, whose Examples table both of its scenarios use" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L165): When `when the Person selects the scenario Refuse a ticket still open`: Step 'the Person selects the scenario Refuse a ticket still open' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L166): Then `then the scenarios file opens at lines 20 to 24, its heading through its Then`: Step 'the scenarios file opens at lines 20 to 24, its heading through its Then' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L167): Then `but not from the first scenario or the Examples table, which the scenario uses and does not hold`: Step 'not from the first scenario or the Examples table, which the scenario uses and does not hold' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L173): Given `given the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios`: Step "the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L174): When `when the Person selects the When step the Person deletes the ticket's card`: Step "the Person selects the When step the Person deletes the ticket's card" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L175): Then `then the scenarios file opens at the When's own line alone`: Step "the scenarios file opens at the When's own line alone" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L183): Given `given checkout-flow's Delete Ticket scenarios in markdown, whose When the Person deletes the ticket's card names no code, and Clean Engineering read`: Step "checkout-flow's Delete Ticket scenarios in markdown, whose When the Person deletes the ticket's card names no code, and Clean Engineering read" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L184): When `when the Person views the scenarios file with the rules the whole working copy breaks`: Step 'the Person views the scenarios file with the rules the whole working copy breaks' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L185): Then `then the When carries no finding that it invokes nothing, since only a step backed by code can name the code it invokes`: Step 'the When carries no finding that it invokes nothing, since only a step backed by code can name the code it invokes' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L189): Given `given Delete Ticket's Python shared story test, whose When the Person looks up the deleted ticket calls only the file's own helper ticket_left`: Step "Delete Ticket's Python shared story test, whose When the Person looks up the deleted ticket calls only the file's own helper ticket_left" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L190): When `when the Person views the shared story test with its own rules`: Step 'the Person views the shared story test with its own rules' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L191): Then `then that When carries the code-steps-invoke-code finding`: Step 'that When carries the code-steps-invoke-code finding' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L192): Then `but the When that calls Ticket.delete carries none`: Step 'the When that calls Ticket.delete carries none' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L198): Given `given checkout-flow works in the folder space, and Delete Ticket's Python shared story test, under story_tests outside it, has a When that calls only the file's own helper ticket_left`: Step "checkout-flow works in the folder space, and Delete Ticket's Python shared story test, under story_tests outside it, has a When that calls only the file's own helper ticket_left" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L199): When `when the Person views the shared story test with its own rules`: Step 'the Person views the shared story test with its own rules' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L200): Then `then the story test's steps are read, and that When carries the code-steps-invoke-code finding`: Step "the story test's steps are read, and that When carries the code-steps-invoke-code finding" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L213): Given `given checkout-flow's story map links Delete Ticket to the Story: Delete Ticket heading of its scenarios`: Step "checkout-flow's story map links Delete Ticket to the Story: Delete Ticket heading of its scenarios" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L214): When `when the Person views the story map`: Step 'the Person views the story map' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L215): Then `then line 5 carries a callout to the scenarios file's lines 3 to 9, holding Delete Ticket and its scenario`: Step "line 5 carries a callout to the scenarios file's lines 3 to 9, holding Delete Ticket and its scenario" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L220): When `when the Person views the scenarios file`: Step 'the Person views the scenarios file' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L227): Given `given Delete Ticket's Given links the ticket to space/kanban/ticket.py, naming no heading`: Step "Delete Ticket's Given links the ticket to space/kanban/ticket.py, naming no heading" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L228): When `when the Person views the scenarios file`: Step 'the Person views the scenarios file' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L229): Then `then line 7 carries a callout to ticket.py's lines 1 to 9, the whole file`: Step "line 7 carries a callout to ticket.py's lines 1 to 9, the whole file" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L235): Given `given a story map's heading for Delete Ticket holds a link to its scenarios, and a markdown file links to that heading`: Step "a story map's heading for Delete Ticket holds a link to its scenarios, and a markdown file links to that heading" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L236): When `when the Person views the linking file`: Step 'the Person views the linking file' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L237): Then `then line 1 carries a callout to the map's lines 3 to 5, the heading's section`: Step "line 1 carries a callout to the map's lines 3 to 5, the heading's section" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L243): Given `given a markdown file links to a heading its target does not have, and to a file not there`: Step 'a markdown file links to a heading its target does not have, and to a file not there' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L244): When `when the Person views it`: Step 'the Person views it' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L245): Then `then line 3's callout says the kanban model has no heading no-such-heading, and line 4's that nowhere/gone.md is not there`: Step "line 3's callout says the kanban model has no heading no-such-heading, and line 4's that nowhere/gone.md is not there" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L252): When `when the Person views the story test`: Step 'the Person views the story test' does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L254): Then `and its `# Model:` line, which names the kanban's class model, carries a callout to the model's lines 1 to 9, the whole file`: Step "its `# Model:` line, which names the kanban's class model, carries a callout to the model's lines 1 to 9, the whole file" does not name a domain concept (Board); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L255): Then `and the call's line carries none, since code that reads as a link to no file is not one`: Step "the call's line carries none, since code that reads as a link to no file is not one" does not name a domain concept (Board); tie GWT to domain operations.

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L231)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L385): Scenario `A relationship the graph's filter leaves out opens nothing`: Scenario "A relationship the graph's filter leaves out opens nothing" of the Person's story 'Open Any Edge In Place' has no When in which the Person acts ('the Content Viewer reads *.context/story-map.md* again'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L207): Scenario `Serve a page's files only from the project its session works in`: Scenario "Serve a page's files only from the project its session works in" of the Person's story 'Render File As A Page' has no When in which the Person acts ("it asks where an HTML page's files are served from"); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L213): Scenario `Serve no page files for a session kept outside the project's .sessions folder`: Scenario "Serve no page files for a session kept outside the project's .sessions folder" of the Person's story 'Render File As A Page' has no When in which the Person acts ("it asks where an HTML page's files are served from"); merge it into a scenario the Person acts in, or move it to a system story.

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L227)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L71): Then `then the story's line carries a mark beside it, its node callouts closed`: Then "the story's line carries a mark beside it, its node callouts closed" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L72): Then `and the labels after the line name each edge by its kind and the node it reaches: scenarios *Add Book To Cart*, realized by *Cart.add*, shown on *Cart*`: Then 'the labels after the line name each edge by its kind and the node it reaches: scenarios *Add Book To Cart*, realized by *Cart.add*, shown on *Cart*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L85): Then `then the story's line carries a node callout labelled realized by *Cart.remove*`: Then "the story's line carries a node callout labelled realized by *Cart.remove*" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L86): Then `and it says *Cart.remove* is not there, in place of the operation's lines`: Then "it says *Cart.remove* is not there, in place of the operation's lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L99): Then `then the line of *Browse Books* carries no mark and no label`: Then 'the line of *Browse Books* carries no mark and no label' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L122): Then `then the line of {node} carries a node callout labelled {edge} {reached}`: Then 'the line of {node} carries a node callout labelled {edge} {reached}' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L123): Then `and the callout holds the lines of {reached} as {reached file} holds them now`: Then 'the callout holds the lines of {reached} as {reached file} holds them now' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/read-files-in-content-viewer/show-callouts-beside-content/show_callouts_beside_content_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\show-callouts-beside-content\show_callouts_beside_content_story.test.md#L140): Then `then the Then's line carries CHECKOUT_TICKET`: Then "the Then's line carries CHECKOUT_TICKET" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 21

- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L104): When `when the Person selects Ticket.close, which covers lines 538 to 560, and presses Whole file`: When step 'the Person selects Ticket.close, which covers lines 538 to 560, and presses Whole file' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L113): When `when the Person selects Ticket.close, which covers lines 538 to 560, and presses Whole file`: When step 'the Person selects Ticket.close, which covers lines 538 to 560, and presses Whole file' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L159): When `when the Person presses Ctrl+M Ctrl+0 in *order.py*`: When step 'the Person presses Ctrl+M Ctrl+0 in *order.py*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L161): When `when the Person presses Ctrl+M Ctrl+J`: When step 'the Person presses Ctrl+M Ctrl+J' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L163): When `when the Person presses Ctrl+Shift+[ on line 12`: When step 'the Person presses Ctrl+Shift+[ on line 12' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/fold-and-mark-code-in-source-view/fold_and_mark_code_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\fold-and-mark-code-in-source-view\fold_and_mark_code_in_source_view_story.test.md#L169): When `when the Person presses Ctrl+M Ctrl+M on line 12 of *order.py*`: When step 'the Person presses Ctrl+M Ctrl+M on line 12 of *order.py*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L262): When `when the Person presses the callout mark beside Delete Ticket`: When step 'the Person presses the callout mark beside Delete Ticket' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L273): When `when the Person presses the mark at the end of *Add Book To Cart*'s line`: When step "the Person presses the mark at the end of *Add Book To Cart*'s line" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L275): When `when the Person presses the mark at the end of the Given's line, inside it`: When step "the Person presses the mark at the end of the Given's line, inside it" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L284): When `when the Person presses one`: When step 'the Person presses one' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L292): When `when the Person presses the link *Add Book To Cart*`: When step 'the Person presses the link *Add Book To Cart*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L294): When `when the Person presses a link to a web page`: When step 'the Person presses a link to a web page' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L317): When `when the Person presses the link's text with Ctrl held`: When step "the Person presses the link's text with Ctrl held" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L326): When `when the Person presses the link *Book*`: When step 'the Person presses the link *Book*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L329): When `when the Person presses another link, in either pane`: When step 'the Person presses another link, in either pane' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L349): When `when the Person presses the label or its mark`: When step 'the Person presses the label or its mark' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L352): When `when the Person presses the mark again`: When step 'the Person presses the mark again' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\open-links-in-place-in-content-viewer\open_links_in_place_in_content_viewer_story.test.md#L358): When `when the Person presses the mark beside that call`: When step 'the Person presses the mark beside that call' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L80): When `when the Person presses Source`: When step 'the Person presses Source' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L82): When `when the Person presses Rendered`: When step 'the Person presses Rendered' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/read-files-in-content-viewer/read-files-in-source-view/read_files_in_source_view_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\read-files-in-content-viewer\read-files-in-source-view\read_files_in_source_view_story.test.md#L164): When `when the Person presses *Browse <all>*`: When step 'the Person presses *Browse <all>*' names a UI gesture; state the domain intent instead.
