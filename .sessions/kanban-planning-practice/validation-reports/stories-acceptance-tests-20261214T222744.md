# Graph rule validation

**Generated:** 2026-12-14 22:27:47 UTC
**Project:** abd-cdd-kanban-planning-practice
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-kanban-planning-practice\.sessions\kanban-planning-practice\.context\checked-graphs\stories-acceptance-tests-20261214T222744\graph.json`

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
- `harness/content_viewer`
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
- `harness/metrics`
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
- `story_tests/move-work-forward-on-board`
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

**Total graph violations:** 12
**Rules with graph hits:** 2
**No graph rule ran on:** `cdd_guidance/practices/kanban/strategy.py`, `cdd_guidance/practices/kanban/queue_planning.py`, `cdd_guidance/practices/kanban/.context/kanban-model.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 120

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `node-tools-first`

Rule text: [stories/stories.md:372](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L372)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:375](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L375)

### `shared-example-fixtures`

Rule text: [stories/stories.md:376](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L376)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:377](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L377)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:378](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L378)

### `every-step-captured`

Rule text: [stories/stories.md:379](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L379)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:380](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L380)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:381](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L381)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:382](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L382)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:383](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L383)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:384](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L384)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:385](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L385)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:386](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L386)

### `extract-assertion-helper`

Rule text: [stories/stories.md:387](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L387)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:176](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L176)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:179](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L179)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:190](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L190)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `one-server-per-file`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `budget-never-raised`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L213)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L217)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `target-has-budget-test`

Rule text: [performance/performance.md:126](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L126)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:127](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L127)

### `measurement-is-current`

Rule text: [performance/performance.md:128](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L128)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `node-tools-first`

Rule text: [stories/stories.md:372](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L372)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:375](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L375)

### `shared-example-fixtures`

Rule text: [stories/stories.md:376](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L376)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:377](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L377)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:378](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L378)

### `every-step-captured`

Rule text: [stories/stories.md:379](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L379)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:380](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L380)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:381](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L381)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:382](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L382)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:383](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L383)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:384](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L384)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:385](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L385)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:386](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L386)

### `extract-assertion-helper`

Rule text: [stories/stories.md:387](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L387)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:176](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L176)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:179](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L179)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:190](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L190)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `one-server-per-file`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `budget-never-raised`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L213)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L217)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `target-has-budget-test`

Rule text: [performance/performance.md:126](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L126)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:127](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L127)

### `measurement-is-current`

Rule text: [performance/performance.md:128](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L128)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 10

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new thin slice`: Example 'new thin slice' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new thin slice`: Example 'new thin slice' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new user story`: Example 'new user story' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new user story`: Example 'new user story' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L11): Example `bug fix`: Example 'bug fix' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L11): Example `bug fix`: Example 'bug fix' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L12): Example `half written`: Example 'half written' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L12): Example `half written`: Example 'half written' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L13): Example `regulatory or compliance heavy`: Example 'regulatory or compliance heavy' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L13): Example `regulatory or compliance heavy`: Example 'regulatory or compliance heavy' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L55): Given `and the person sends the goal ++Let a customer pay by invoice++`: Given 'the person sends the goal ++Let a customer pay by invoice++' names Invoice before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L68): Given `given the person agreed to the strategy ++new thin slice++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++`: Given 'the person agreed to the strategy ++new thin slice++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++' names Invoice before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.
