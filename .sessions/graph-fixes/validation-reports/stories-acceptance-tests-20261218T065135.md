# Graph rule validation

**Generated:** 2026-12-18 06:51:50 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-acceptance-tests-20261218T065135\graph.json`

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
- `harness/diagnostics`
- `harness/e2e_review`
- `harness/evals`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/installation`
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
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/error_display`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 9
**Rules with graph hits:** 1
**Candidates for the judge to read:** 2. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L52): When `when the Person right-clicks *story-map.md* and chooses *Display violations*`: When 'when the Person right-clicks *story-map.md* and chooses *Display violations*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L54): When `when the Person presses the violation`: When 'when the Person presses the violation' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L60): When `when the Person displays the violations of *story_tests/checkout*`: When 'when the Person displays the violations of *story_tests/checkout*' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L66): When `when the Person displays its violations`: When 'when the Person displays its violations' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L100): When `when the Person opens the rules of the Handle Ticket Deletion story`: When 'when the Person opens the rules of the Handle Ticket Deletion story' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L108): When `when the Person hovers over story-name-captures-system-mechanic`: When 'when the Person hovers over story-name-captures-system-mechanic' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act_on_violations_in_the_violations_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\review-violations-in-a-violations-window\act-on-violations-in-the-violations-window\act_on_violations_in_the_violations_window_story.test.md#L43): When `when Claude Code validates the story map again with no violations`: When 'when Claude Code validates the story map again with no violations' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act_on_violations_in_the_violations_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\review-violations-in-a-violations-window\act-on-violations-in-the-violations-window\act_on_violations_in_the_violations_window_story.test.md#L151): When `when the Person comments Install lizard first on that violation and sends it`: When 'when the Person comments Install lizard first on that violation and sends it' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/read-violations-in-the-violations-window/read_violations_in_the_violations_window_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\review-violations-in-a-violations-window\read-violations-in-the-violations-window\read_violations_in_the_violations_window_story.test.md#L36): When `when the Person opens the verb-noun-format violation`: When 'when the Person opens the verb-noun-format violation' calls nothing: call the domain operation it tests in the step.

### `story-test-writes-its-scenarios-steps`

Rule text: [stories/stories.md:396](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L396)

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

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L52): When `when the Person right-clicks *story-map.md* and chooses *Display violations*`: When step 'the Person right-clicks *story-map.md* and chooses *Display violations*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/mark-failing-nodes-in-every-window/see-rules-under-node/see_rules_under_node_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\mark-failing-nodes-in-every-window\see-rules-under-node\see_rules_under_node_story.test.md#L54): When `when the Person presses the violation`: When step 'the Person presses the violation' names a UI gesture; state the domain intent instead.
