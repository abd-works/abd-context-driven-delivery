# Graph rule validation

**Generated:** 2026-12-08 18:13:31 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-acceptance-tests-20261208T181324\graph.json`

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

**Total graph violations:** 4
**Rules with graph hits:** 2
**AI rules in scope:** 54

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:356](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L356)

### `shared-example-fixtures`

Rule text: [stories/stories.md:357](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L357)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:358](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L358)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:359](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L359)

### `every-step-captured`

Rule text: [stories/stories.md:360](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L360)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:361](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L361)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:362](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L362)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:363](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L363)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:364](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L364)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:365](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L365)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:366](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L366)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:367](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L367)

### `extract-assertion-helper`

Rule text: [stories/stories.md:368](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L368)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:176](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L176)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:177](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L177)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:178](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L178)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:179](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L179)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:188](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:189](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L189)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:190](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L190)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `one-server-per-file`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `budget-never-raised`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L211)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L215)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L216)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L217)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map/add-rename-reorder-and-remove-increments.story.ui.spec.ts](C:\dev\abd-context-driven-delivery\story_tests\author-story-maps\build-expand-rearrange-and-plan-story-map\add-rename-reorder-and-remove-increments.story.ui.spec.ts#L77): Scenario `Add an increment`: Scenario 'Add an increment' of the Story Designer's story 'Add, Rename, Reorder And Remove Increments' has no When in which the Story Designer acts ("await step(page, 'Given the Story Designer has the bookshop story map open in Increment View', () => openIncrementView(page))"; "await step(page, 'And the thin slice holds New Increment after Browse and Wish', () => expect.poll(incrementsInFile, { timeout: SAVED_MILLISECONDS }).toEqual(['Browse', 'Wish', 'New Increment']))"); merge it into a scenario the Story Designer acts in, or move it to a system story.

### `scenarios-shape`

Rule text: a graph rule, written in no practice document

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map/add-rename-reorder-and-remove-increments.story.ui.spec.ts](C:\dev\abd-context-driven-delivery\story_tests\author-story-maps\build-expand-rearrange-and-plan-story-map\add-rename-reorder-and-remove-increments.story.ui.spec.ts#L85): Scenario `Rename an increment`: Scenario 'Rename an increment' is missing required phase(s): When, Then.
- [X] **ERROR** **[graph rule]** - [story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map/add-rename-reorder-and-remove-increments.story.ui.spec.ts](C:\dev\abd-context-driven-delivery\story_tests\author-story-maps\build-expand-rearrange-and-plan-story-map\add-rename-reorder-and-remove-increments.story.ui.spec.ts#L95): Scenario `Clear an increment name and leave it`: Scenario 'Clear an increment name and leave it' is missing required phase(s): When, Then.
- [X] **ERROR** **[graph rule]** - [story_tests/author-story-maps/build-expand-rearrange-and-plan-story-map/add-rename-reorder-and-remove-increments.story.ui.spec.ts](C:\dev\abd-context-driven-delivery\story_tests\author-story-maps\build-expand-rearrange-and-plan-story-map\add-rename-reorder-and-remove-increments.story.ui.spec.ts#L106): Scenario `Delete an increment, its stories staying on the map`: Scenario 'Delete an increment, its stories staying on the map' is missing required phase(s): When, Then.
