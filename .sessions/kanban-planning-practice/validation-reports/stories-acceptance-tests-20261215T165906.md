# Graph rule validation

**Generated:** 2026-12-15 17:02:20 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\kanban-planning-practice\.context\checked-graphs\stories-acceptance-tests-20261215T165906\graph.json`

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

**Total graph violations:** 494
**Rules with graph hits:** 7
**Candidates for the judge to read:** 1. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**Accepted violations left out:** 1. A person accepted them as they are, in `.context/violations-accepted.json`; do not report them again.
**No graph rule ran on:** `cdd_guidance/practices/kanban/examples/strategy_examples.py`. The graph read no node from them, so only the AI rules judge them.
**Not a check of everything:** 230 other files changed and were not checked. None of them uses what the checked files declare, or declares what they use.
**AI rules in scope:** 228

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

### `story-test-writes-its-scenarios-steps`

Rule text: [stories/stories.md:387](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L387)

### `extract-assertion-helper`

Rule text: [stories/stories.md:388](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L388)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:177](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L177)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:188](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `one-server-per-file`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `budget-never-raised`

Rule text: [tdd/tdd.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L211)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L215)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L223)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L140)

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

### `story-test-writes-its-scenarios-steps`

Rule text: [stories/stories.md:387](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L387)

### `extract-assertion-helper`

Rule text: [stories/stories.md:388](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L388)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:177](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L177)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:188](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `one-server-per-file`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `budget-never-raised`

Rule text: [tdd/tdd.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L211)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L215)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L223)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L140)

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `node-tools-first`

Rule text: [stories/stories.md:372](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L372)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:408](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

**Graph violations:** 36

- [X] **ERROR** **[graph rule]** - [cdd_guidance/context_setup/capture_order.py](C:\dev\abd-context-driven-delivery\cdd_guidance\context_setup\capture_order.py#L75): Operation `_answer`: Operation '_answer' nearly duplicates 'render' (cdd_guidance/actions/render/render_order.py): 75% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/fact_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\lern_domain_driven\fact_files.py#L226): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\oss_portal_domain_driven\graph_overlay.py#L54): Operation `candidate_files`: Operation 'candidate_files' duplicates the body of 'candidate_files'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/practices/ddd/rules/oss_tier_rules.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\oss_portal_domain_driven\practices\ddd\rules\oss_tier_rules.py#L80): Operation `check`: Operation 'check' nearly duplicates 'check' (cdd_guidance/patterns/lern_domain_driven/practices/ddd/rules/lern_tier_rules.py): 71% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L138): Operation `web_path_literals`: Operation 'web_path_literals' nearly duplicates 'web_path_literals' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 76% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L207): Operation `_in_import`: Operation '_in_import' nearly duplicates '_in_import' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 73% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L213): Operation `_in_comment`: Operation '_in_comment' nearly duplicates '_in_comment' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 75% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L285): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_imports.py#L85): Operation `with_type_lines`: Operation 'with_type_lines' nearly duplicates 'with_lines' (cdd_guidance/practices/clean_engineering/model/python/python_imports.py): 81% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_imports.py#L211): Operation `_absolute`: Operation '_absolute' nearly duplicates '_absolute' (cdd_guidance/practices/clean_engineering/model/python/package_imports.py): 73% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_names.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_names.py#L318): Operation `_module`: Operation '_module' duplicates the body of '_dotted'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/call_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\call_links.py#L162): Operation `__init__`: Operation '__init__' nearly duplicates '__init__' (cdd_guidance/practices/clean_engineering/reading/call_links.py): 70% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/code_file.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\code_file.py#L585): Operation `module_cause`: Operation 'module_cause' nearly duplicates 'module_value' (cdd_guidance/practices/clean_engineering/reading/code_file.py): 87% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/passed_state.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\passed_state.py#L58): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/same_bodies.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\same_bodies.py#L50): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/statement_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\statement_links.py#L47): Operation `__init__`: Operation '__init__' nearly duplicates '__init__' (cdd_guidance/practices/clean_engineering/reading/call_links.py): 79% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/source_code/code_reach.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\source_code\code_reach.py#L726): Operation `of`: Operation 'of' nearly duplicates 'of' (cdd_guidance/practices/source_code/code_reach.py): 100% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/app/story-map/story-map-shown-edits.ts](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\app\story-map\story-map-shown-edits.ts#L71): Operation `movedAfter`: Operation 'movedAfter' nearly duplicates 'movedBefore' (cdd_guidance/practices/stories/app/story-map/story-map-shown-edits.ts): 84% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/drawio/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\drawio\nodes.py#L268): Operation `_epic_cells`: Operation '_epic_cells' nearly duplicates 'cells' (cdd_guidance/practices/stories/model/drawio/nodes.py): 83% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L118): Operation `CanvasMount`: Operation 'CanvasMount' nearly duplicates 'canvasMount' (cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js): 79% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/react/jsx-runtime.js](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view\react\jsx-runtime.js#L5): Operation `element`: Operation 'element' duplicates the body of 'element'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/kept_scans.py](C:\dev\abd-context-driven-delivery\harness\graph\kept_scans.py#L90): Operation `of`: Operation 'of' duplicates the body of 'of'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/memory_spec_support.py](C:\dev\abd-context-driven-delivery\harness\graph\memory_spec_support.py#L140): Operation `__enter__`: Operation '__enter__' nearly duplicates '__enter__' (harness/graph/memory_spec_support.py): 74% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/memory_spec_support.py](C:\dev\abd-context-driven-delivery\harness\graph\memory_spec_support.py#L147): Operation `__exit__`: Operation '__exit__' duplicates the body of '__exit__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-context-driven-delivery\harness\graph\persistent_node.py#L1249): Operation `_drawn_again`: Operation '_drawn_again' nearly duplicates '_removal_drawn_again' (harness/graph/persistent_node.py): 81% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/rewritten_lines.py](C:\dev\abd-context-driven-delivery\harness\guidance\rewritten_lines.py#L27): Operation `gathering`: Operation 'gathering' nearly duplicates 'gathering' (harness/guidance/cells_placed.py): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/unjoined_nodes.py](C:\dev\abd-context-driven-delivery\harness\guidance\unjoined_nodes.py#L23): Operation `gathering`: Operation 'gathering' nearly duplicates 'gathering' (harness/guidance/cells_placed.py): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/runtime_build.py](C:\dev\abd-context-driven-delivery\harness\mcp\runtime_build.py#L173): Operation `_git`: Operation '_git' nearly duplicates '_git' (harness/mcp/cdd_home.py): 79% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/tool_calls.py](C:\dev\abd-context-driven-delivery\harness\mcp\tool_calls.py#L296): Operation `_waits_for_news`: Operation '_waits_for_news' duplicates the body of '_waits_for_news'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/left_behind_clearing.py](C:\dev\abd-context-driven-delivery\harness\process\left_behind_clearing.py#L19): Operation `_long_path`: Operation '_long_path' nearly duplicates '_long_path' (harness/git/folder_deletion.py): 77% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-context-driven-delivery\harness\process\process.py#L126): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-context-driven-delivery\harness\process\process.py#L141): Operation `claim`: Operation 'claim' nearly duplicates 'exclusive_listener' (harness/mcp/front_door.py): 89% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/whiteboard/whiteboard.py](C:\dev\abd-context-driven-delivery\harness\whiteboard\whiteboard.py#L743): Operation `taken_out`: Operation 'taken_out' nearly duplicates 'taken_off' (harness/whiteboard/whiteboard.py): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\prompt-queue.ts#L2028): Operation `toggleOutstandingDecisions`: Operation 'toggleOutstandingDecisions' duplicates the body of 'toggleSteps'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\prompt-queue.ts#L2035): Operation `toggleCardOpen`: Operation 'toggleCardOpen' duplicates the body of 'toggleSteps'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/in_memory_json_file.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\in_memory_json_file.py#L65): Operation `_read_kept`: Operation '_read_kept' nearly duplicates '_parsed' (harness/installation/json_file.py): 86% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:410](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L410)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:430](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L430)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:431](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:432](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L432)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:433](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L433)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:434](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L434)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:232](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L232)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:233](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L233)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:234](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L234)

**Graph violations:** 65

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L20): OoadClass `BaseNotImportable`: No test names the exception 'BaseNotImportable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L52): OoadClass `ClassNotRenamable`: No test names the exception 'ClassNotRenamable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_card_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_card_files.py#L32): OoadClass `ModuleNotAddable`: No test names the exception 'ModuleNotAddable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_card_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_card_files.py#L39): OoadClass `ModuleNotRemovable`: No test names the exception 'ModuleNotRemovable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L34): OoadClass `ModuleNotMovable`: No test names the exception 'ModuleNotMovable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_parts.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_parts.py#L28): OoadClass `ClassNotYetCoded`: No test names the exception 'ClassNotYetCoded', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/event_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\event_map.py#L31): OoadClass `EventMapInWords`: No test names the exception 'EventMapInWords', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/breaks_told.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\breaks_told.py#L42): OoadClass `BreaksToldUnreadable`: No test names the exception 'BreaksToldUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/source_code/statement_translation.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\source_code\statement_translation.py#L29): OoadClass `Untranslatable`: No test names the exception 'Untranslatable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/markdown/section_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\markdown\section_lines.py#L48): OoadClass `SectionLinesRefused`: No test names the exception 'SectionLinesRefused', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/outline_runs.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\outline_runs.py#L35): OoadClass `RunNotFound`: No test names the exception 'RunNotFound', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/outline_runs.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\outline_runs.py#L47): OoadClass `RunOfNoExample`: No test names the exception 'RunOfNoExample', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/step_changes_waiting.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\step_changes_waiting.py#L241): OoadClass `StepChangeNotWritten`: No test names the exception 'StepChangeNotWritten', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/story_folder_moved.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\story_folder_moved.py#L45): OoadClass `StoryFileInTheWay`: No test names the exception 'StoryFileInTheWay', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/story_names_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\story_names_in_code.py#L41): OoadClass `StoryNamedAsBefore`: No test names the exception 'StoryNamedAsBefore', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/story_test_copy.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\story_test_copy.py#L32): OoadClass `CopyStopped`: No test names the exception 'CopyStopped', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L13): OoadClass `EsbuildNotInstalled`: No test names the exception 'EsbuildNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_explorer.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\canvas_explorer.py#L18): OoadClass `ExplorerTreeUnreadable`: No test names the exception 'ExplorerTreeUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L40): OoadClass `MountedViewsNotBuilt`: No test names the exception 'MountedViewsNotBuilt', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\screen_files.py#L52): OoadClass `ContainerCssFailed`: No test names the exception 'ContainerCssFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L52): OoadClass `ScreenWalkUnavailable`: No test names the exception 'ScreenWalkUnavailable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\nodes.py#L200): OoadClass `StepNotMoved`: No test names the exception 'StepNotMoved', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/recipe.py](C:\dev\abd-context-driven-delivery\harness\agent_tools\recipe.py#L317): OoadClass `RecipeNotAFunction`: No test names the exception 'RecipeNotAFunction', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-context-driven-delivery\harness\apps\app.py#L281): OoadClass `NpmNotFound`: No test names the exception 'NpmNotFound', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-context-driven-delivery\harness\apps\app.py#L285): OoadClass `NpmTooSlow`: No test names the exception 'NpmTooSlow', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-context-driven-delivery\harness\apps\app.py#L325): OoadClass `PackageNotInstalled`: No test names the exception 'PackageNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/catalog_generator/catalog_generator.py](C:\dev\abd-context-driven-delivery\harness\catalog_generator\catalog_generator.py#L459): OoadClass `CatalogNotGenerated`: No test names the exception 'CatalogNotGenerated', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/health/app-client.ts](C:\dev\abd-context-driven-delivery\harness\chat-ui\pane\hooks\health\app-client.ts#L23): OoadClass `AppNotOpened`: No test names the exception 'AppNotOpened', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-context-driven-delivery\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L19): OoadClass `CddToolFailed`: No test names the exception 'CddToolFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-context-driven-delivery\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L31): OoadClass `CddNotAnswering`: No test names the exception 'CddNotAnswering', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-context-driven-delivery\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L43): OoadClass `CddChatHasNoProject`: No test names the exception 'CddChatHasNoProject', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-context-driven-delivery\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L66): OoadClass `CddToolStillRunning`: No test names the exception 'CddToolStillRunning', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/diagnostics/agent_tools_probe.py](C:\dev\abd-context-driven-delivery\harness\diagnostics\agent_tools_probe.py#L40): OoadClass `ProbeCallTimedOut`: No test names the exception 'ProbeCallTimedOut', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/drawio-viewer.ts](C:\dev\abd-context-driven-delivery\harness\files_app\app\drawio-viewer.ts#L11): OoadClass `DrawioViewerNotStarted`: No test names the exception 'DrawioViewerNotStarted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/file-explorer.ts](C:\dev\abd-context-driven-delivery\harness\files_app\app\file-explorer.ts#L8): OoadClass `FileNotThere`: No test names the exception 'FileNotThere', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/graph/graph-api.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\graph\graph-api.ts#L7): OoadClass `GraphCallFailure`: No test names the exception 'GraphCallFailure', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/edge.py](C:\dev\abd-context-driven-delivery\harness\graph\edge.py#L107): OoadClass `FactsKeptThroughEdge`: No test names the exception 'FactsKeptThroughEdge', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/edited_nodes.py](C:\dev\abd-context-driven-delivery\harness\graph\edited_nodes.py#L27): OoadClass `EditedNodesOfAnotherGraph`: No test names the exception 'EditedNodesOfAnotherGraph', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/field_text.py](C:\dev\abd-context-driven-delivery\harness\graph\field_text.py#L16): OoadClass `NotEditable`: No test names the exception 'NotEditable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_file_written.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_file_written.py#L11): OoadClass `GraphFileWrittenUnreadable`: No test names the exception 'GraphFileWrittenUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-context-driven-delivery\harness\graph\persistent_node.py#L66): OoadClass `NodeNotReplayable`: No test names the exception 'NodeNotReplayable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-context-driven-delivery\harness\graph\persistent_node.py#L155): OoadClass `NodeFileOutsideProject`: No test names the exception 'NodeFileOutsideProject', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-context-driven-delivery\harness\graph\persistent_node.py#L188): OoadClass `NodeGoneFromFile`: No test names the exception 'NodeGoneFromFile', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/action_catalogue.py](C:\dev\abd-context-driven-delivery\harness\guidance\action_catalogue.py#L131): OoadClass `ActionsNotRegistered`: No test names the exception 'ActionsNotRegistered', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-context-driven-delivery\harness\guidance\practice_formats.py#L39): OoadClass `PartDrawnWhole`: No test names the exception 'PartDrawnWhole', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-context-driven-delivery\harness\guidance\practice_formats.py#L366): OoadClass `NoFormatReads`: No test names the exception 'NoFormatReads', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-context-driven-delivery\harness\guidance\practice_formats.py#L375): OoadClass `SourceFormatNotSet`: No test names the exception 'SourceFormatNotSet', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation/destination.py](C:\dev\abd-context-driven-delivery\harness\installation\destination.py#L102): OoadClass `SkippedTool`: No test names the exception 'SkippedTool', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/format.py](C:\dev\abd-context-driven-delivery\harness\markdown\format.py#L151): OoadClass `ContentNotHeld`: No test names the exception 'ContentNotHeld', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/front_door.py](C:\dev\abd-context-driven-delivery\harness\mcp\front_door.py#L317): OoadClass `NoServerBehind`: No test names the exception 'NoServerBehind', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/mcp_server.py](C:\dev\abd-context-driven-delivery\harness\mcp\mcp_server.py#L77): OoadClass `McpStandupFailed`: No test names the exception 'McpStandupFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/runtime_build.py](C:\dev\abd-context-driven-delivery\harness\mcp\runtime_build.py#L21): OoadClass `PinFailed`: No test names the exception 'PinFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-context-driven-delivery\harness\process\process.py#L353): OoadClass `ProcessNotStopped`: No test names the exception 'ProcessNotStopped', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/starter_bound_job.py](C:\dev\abd-context-driven-delivery\harness\process\starter_bound_job.py#L45): OoadClass `JobNotMade`: No test names the exception 'JobNotMade', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/backlog_folder.py](C:\dev\abd-context-driven-delivery\space\kanban\backlog_folder.py#L17): OoadClass `IdeaHeldError`: No test names the exception 'IdeaHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/board.py](C:\dev\abd-context-driven-delivery\space\kanban\board.py#L98): OoadClass `CardNotInColumnError`: No test names the exception 'CardNotInColumnError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-context-driven-delivery\space\kanban\ticket_checkout.py#L332): OoadClass `TicketWorktreeBlockedError`: No test names the exception 'TicketWorktreeBlockedError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-context-driven-delivery\space\kanban\ticket_checkout.py#L343): OoadClass `EditsInTheWayOfMergeError`: No test names the exception 'EditsInTheWayOfMergeError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/file_comments.py](C:\dev\abd-context-driven-delivery\space\session\files\file_comments.py#L53): OoadClass `FileCommentNotFoundError`: No test names the exception 'FileCommentNotFoundError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/file_deletion.py](C:\dev\abd-context-driven-delivery\space\session\files\file_deletion.py#L25): OoadClass `FolderPartlyDeleted`: No test names the exception 'FolderPartlyDeleted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_folder.py](C:\dev\abd-context-driven-delivery\space\session\session_folder.py#L23): OoadClass `SessionFolderHeldError`: No test names the exception 'SessionFolderHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/error_display/failure_fix.py](C:\dev\abd-context-driven-delivery\tools\error_display\failure_fix.py#L41): OoadClass `FailureFixesUnreadable`: No test names the exception 'FailureFixesUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/queue-instructions.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\queue-instructions.ts#L14): OoadClass `QueueInstructionsUnreadable`: No test names the exception 'QueueInstructionsUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/prompt_queue.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\prompt_queue.py#L1858): OoadClass `RobotRunsUnreadable`: No test names the exception 'RobotRunsUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/prompt_queue.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\prompt_queue.py#L1886): OoadClass `PromptHandedOff`: No test names the exception 'PromptHandedOff', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:235](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L235)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L140)

### `observable-behavior`

Rule text: [bdd/bdd.md:109](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L109)

### `domain-practice-alignment`

Rule text: [bdd/bdd.md:110](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L110)

### `usage-order-behaviors`

Rule text: [bdd/bdd.md:111](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L111)

### `describe-is-subject-not-internal`

Rule text: [bdd/bdd.md:112](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L112)

### `describe-is-plain-english`

Rule text: [bdd/bdd.md:113](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L113)

### `shared-describe-subject`

Rule text: [bdd/bdd.md:114](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L114)

### `state-not-when`

Rule text: [bdd/bdd.md:115](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L115)

### `nest-by-enabling-events`

Rule text: [bdd/bdd.md:116](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L116)

### `context-setup-expresses-state`

Rule text: [bdd/bdd.md:117](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L117)

### `full-surface-coverage`

Rule text: [bdd/bdd.md:118](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L118)

### `scan-fixture-pair`

Rule text: [bdd/bdd.md:119](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L119)

### `node-tools-first`

Rule text: [stories/stories.md:372](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L372)

### `hierarchy-preservation`

Rule text: [bdd/bdd.md:266](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L266)

### `red-then-green`

Rule text: [bdd/bdd.md:347](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L347)

### `minimum-green-code-minimalism-least-production-code-that-makes-this-assertion-pass-refactor-only-while-green`

Rule text: a graph rule, written in no practice document

### `one-signature-at-a-time`

Rule text: [bdd/bdd.md:349](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L349)

### `one-assertion-per-test`

Rule text: [bdd/bdd.md:350](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L350)

### `layer-isolation`

Rule text: [bdd/bdd.md:351](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L351)

### `context-sharing`

Rule text: [bdd/bdd.md:352](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L352)

### `oo-api-design`

Rule text: [bdd/bdd.md:353](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L353)

### `honors-documented-surface-contracts`

Rule text: [bdd/bdd.md:354](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L354)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:177](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L177)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:188](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `one-server-per-file`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `budget-never-raised`

Rule text: [tdd/tdd.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L211)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L215)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L223)

### `act-follows-the-realization`

Rule text: [tdd/tdd.md:247](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L247)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 11

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new user story`: Example 'new user story' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new user story`: Example 'new user story' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L10): Example `new thin slice`: Example 'new thin slice' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L10): Example `new thin slice`: Example 'new thin slice' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L11): Example `bug fix`: Example 'bug fix' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L11): Example `bug fix`: Example 'bug fix' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L12): Example `half written`: Example 'half written' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L12): Example `half written`: Example 'half written' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L13): Example `regulatory or compliance heavy`: Example 'regulatory or compliance heavy' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L13): Example `regulatory or compliance heavy`: Example 'regulatory or compliance heavy' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.py](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.py#L1): Spec `plan_queue_with_strategy_story.test`: Spec 'plan_queue_with_strategy_story.test' has no descriptions relationship to Description, which the bdd practice schema requires.

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Graph violations:** 57

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L287): OoadClass `NameElsewhere`: Class 'NameElsewhere': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L586): OoadClass `MeasuredBody (Protocol)`: Class 'MeasuredBody (Protocol)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1048): OoadClass `ClassHeading`: Class 'ClassHeading': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1541): OoadClass `Box (harness/whiteboard)`: Class 'Box (harness/whiteboard)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/operation_counts.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading\operation_counts.py#L16): OoadClass `OperationCount`: Class 'OperationCount': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L200): OoadClass `BuildingBlock`: Class 'BuildingBlock': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L780): OoadClass `Clean Engineering conversion`: Class 'Clean Engineering conversion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/served_domain_spec_support.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\served_domain_spec_support.py#L38): OoadClass `DrawnBoxes`: Class 'DrawnBoxes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\.context\story-model.md): OoadClass `MarkdownEpic, MarkdownStory, MarkdownScenario, MarkdownStep`: Class 'MarkdownEpic, MarkdownStory, MarkdownScenario, MarkdownStep': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\.context\story-model.md#L153): OoadClass `OpenedStoryMap / UnopenedStoryMap`: Class 'OpenedStoryMap / UnopenedStoryMap': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\.context\story-model.md#L452): OoadClass `Formats`: Class 'Formats': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/written_in_every.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\written_in_every.py#L16): OoadClass `_LeftOneUnwritten`: Class '_LeftOneUnwritten': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\.context\ux-model.md#L355): OoadClass `Formats`: Class 'Formats': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L52): OoadClass `ScreenWalkUnavailable`: Class 'ScreenWalkUnavailable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-context-driven-delivery\harness\agent_tools\.context\agent-tools-model.md): OoadClass `Deploy boundary (installation)`: Class 'Deploy boundary (installation)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-context-driven-delivery\harness\agent_tools\.context\agent-tools-model.md): OoadClass `ExpandedRecipe (protocol)`: Class 'ExpandedRecipe (protocol)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-context-driven-delivery\harness\agent_tools\.context\agent-tools-model.md): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat/.context/chat-model.md](C:\dev\abd-context-driven-delivery\harness\chat\.context\chat-model.md#L57): OoadClass `WorkQueue`: Class 'WorkQueue': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat/.context/chat-model.md](C:\dev\abd-context-driven-delivery\harness\chat\.context\chat-model.md#L66): OoadClass `WorkQueueing`: Class 'WorkQueueing': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat/.context/chat-model.md](C:\dev\abd-context-driven-delivery\harness\chat\.context\chat-model.md#L76): OoadClass `HandedWork`: Class 'HandedWork': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L486): OoadClass `JoinedText`: Class 'JoinedText': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L501): OoadClass `JoinChecked`: Class 'JoinChecked': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-model.md#L298): OoadClass `NodeSchema`: Class 'NodeSchema': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-model.md#L326): OoadClass `NodeTypeNotAllowed`: Class 'NodeTypeNotAllowed': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-model.md#L332): OoadClass `PropertyNotAllowed`: Class 'PropertyNotAllowed': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L489): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L508): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L683): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L694): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L708): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L874): OoadClass `RenderFormat`: Class 'RenderFormat': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L1057): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-populate-model.md#L1085): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/declared_kinds_spec_support.py](C:\dev\abd-context-driven-delivery\harness\graph\declared_kinds_spec_support.py#L32): OoadClass `_Asked`: Class '_Asked': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-context-driven-delivery\harness\guidance\.context\practice-guidance-model.md#L9): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-context-driven-delivery\harness\guidance\.context\practice-guidance-model.md#L280): OoadClass `Written (frozen)`: Class 'Written (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-context-driven-delivery\harness\guidance\.context\practice-guidance-model.md#L291): OoadClass `RenderRequest (frozen)`: Class 'RenderRequest (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-context-driven-delivery\harness\guidance\.context\practice-guidance-model.md#L315): OoadClass `Reshaped (frozen)`: Class 'Reshaped (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-context-driven-delivery\harness\guidance\.context\practice-guidance-model.md#L478): OoadClass `RenderPlace (frozen)`: Class 'RenderPlace (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-context-driven-delivery\harness\hooks\.context\hooks-runtime-model.md): OoadClass `Installed artifacts`: Class 'Installed artifacts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-context-driven-delivery\harness\hooks\.context\hooks-runtime-model.md): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-context-driven-delivery\harness\markdown\.context\markdown-collection-model.md#L9): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-context-driven-delivery\harness\markdown\.context\markdown-collection-model.md#L50): OoadClass `Guidance (caller)`: Class 'Guidance (caller)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-context-driven-delivery\harness\markdown\.context\markdown-collection-model.md#L60): OoadClass `RulesCollection (caller)`: Class 'RulesCollection (caller)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L219): OoadClass `StoryPlace`: Class 'StoryPlace': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L758): OoadClass `ItemClientGenerated`: Class 'ItemClientGenerated': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L771): OoadClass `ItemStepClientGenerated`: Class 'ItemStepClientGenerated': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/.context/kanban-model.md](C:\dev\abd-context-driven-delivery\space\kanban\.context\kanban-model.md#L1070): OoadClass `ViolationPrompts`: Class 'ViolationPrompts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/.context/kanban-model.md](C:\dev\abd-context-driven-delivery\space\kanban\.context\kanban-model.md#L1162): OoadClass `MainStaysOpenError`: Class 'MainStaysOpenError': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo/.context/repo-model.md](C:\dev\abd-context-driven-delivery\space\repo\.context\repo-model.md#L289): OoadClass `ChangeRecord`: Class 'ChangeRecord': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L164): OoadClass `NodeCommentNamesNothing`: Class 'NodeCommentNamesNothing': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-context-driven-delivery\tools\.context\tools-model.md#L82): OoadClass `PromptNotify`: Class 'PromptNotify': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-context-driven-delivery\tools\.context\tools-model.md#L115): OoadClass `ToastFile`: Class 'ToastFile': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-context-driven-delivery\tools\.context\tools-model.md#L677): OoadClass `StageCounts`: Class 'StageCounts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-context-driven-delivery\tools\.context\tools-model.md#L690): OoadClass `GivenAnswer`: Class 'GivenAnswer': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_notify/.context/prompt-notify-model.md](C:\dev\abd-context-driven-delivery\tools\prompt_notify\.context\prompt-notify-model.md#L7): OoadClass `Language`: Class 'Language': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_notify/.context/prompt-notify-model.md](C:\dev\abd-context-driven-delivery\tools\prompt_notify\.context\prompt-notify-model.md#L61): OoadClass `NoticeWatcher (ide_toast, JavaScript)`: Class 'NoticeWatcher (ide_toast, JavaScript)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 244

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/.context/actions-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\actions\.context\actions-model.md#L87): Operation `made_for`: Operation 'made_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/.context/actions-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\actions\.context\actions-model.md#L106): Operation `made_for`: Operation 'made_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/align/callout_alignment.py](C:\dev\abd-context-driven-delivery\cdd_guidance\align\callout_alignment.py#L52): Property `named`: Property 'named': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/.context/patterns-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\.context\patterns-model.md#L48): Operation `test_setup_text`: Operation 'test_setup_text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/cdd_architecture.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\cdd_architecture\cdd_architecture.py#L26): Operation `canvas_fixtures`: Operation 'canvas_fixtures': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\cdd_architecture\graph_overlay.py#L124): Operation `forget`: Operation 'forget': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/lern_domain_driven.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\lern_domain_driven\lern_domain_driven.py#L28): Operation `canvas_fixtures`: Operation 'canvas_fixtures': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/practices/stories/model/claude_design/story_runtime.py](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns\lern_domain_driven\practices\stories\model\claude_design\story_runtime.py#L59): Operation `check`: Operation 'check': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/clean_engineering_formats.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering_formats.py#L56): Operation `drawn_apart`: Operation 'drawn_apart': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/measures/copied_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\measures\copied_blocks.py#L37): Property `tokens`: Property 'tokens': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/measures/copied_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\measures\copied_blocks.py#L55): Property `said`: Property 'said': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L642): Operation `SpanCollaborators`: Operation 'SpanCollaborators': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L647): Operation `built`: Operation 'built': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L649): Operation `locals_built_of`: Operation 'locals_built_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/drawio/diagram_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\drawio\diagram_node.py#L61): Operation `append_to`: Operation 'append_to': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/both_documents_spec_support.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\both_documents_spec_support.py#L34): Property `context_map`: Property 'context_map': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/both_documents_spec_support.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\both_documents_spec_support.py#L38): Operation `section`: Operation 'section': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/both_documents_spec_support.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\both_documents_spec_support.py#L42): Operation `refused`: Operation 'refused': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/both_documents_spec_support.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\both_documents_spec_support.py#L53): Operation `shop_of`: Operation 'shop_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/served_domain_spec_support.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\served_domain_spec_support.py#L33): Operation `edited`: Operation 'edited': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L205): Operation `StoryEditorApp`: Operation 'StoryEditorApp': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L216): Operation `StoryEditorView`: Operation 'StoryEditorView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L223): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L227): Operation `addChild`: Operation 'addChild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L234): Operation `IncrementTreeView`: Operation 'IncrementTreeView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L237): Operation `trees`: Operation 'trees': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L244): Operation `StoryEditorStoryView`: Operation 'StoryEditorStoryView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L252): Operation `StoryExplorerApp`: Operation 'StoryExplorerApp': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L260): Operation `StoryExplorerView`: Operation 'StoryExplorerView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L263): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/.context/stories-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\.context\stories-model.md#L265): Operation `follow`: Operation 'follow': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/app/story-map/story-map-api.ts](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\app\story-map\story-map-api.ts#L34): Operation `isCalledAgain`: Operation 'isCalledAgain': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\.context\story-model.md#L648): Operation `code_taken`: Operation 'code_taken': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/moved_story_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\moved_story_files.py#L40): Operation `may_move`: Operation 'may_move': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/moved_story_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\moved_story_files.py#L45): Operation `drop_gone`: Operation 'drop_gone': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/moved_story_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\moved_story_files.py#L55): Operation `to_read`: Operation 'to_read': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/python/python_story_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\python\python_story_map.py#L87): Operation `story_parted`: Operation 'story_parted': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/python/replay_lists.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\python\replay_lists.py#L51): Operation `renamed`: Operation 'renamed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/shown_maps.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\shown_maps.py#L29): Operation `holds`: Operation 'holds': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/text_left_in_scenarios_file.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\text_left_in_scenarios_file.py#L65): Operation `take`: Operation 'take': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/stories_formats.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories_formats.py#L59): Operation `semantic_type`: Operation 'semantic_type': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/stories_formats.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories_formats.py#L120): Operation `drawn_parts`: Operation 'drawn_parts': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/stories_formats.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories_formats.py#L126): Operation `part_drawn`: Operation 'part_drawn': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/stories_formats.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories_formats.py#L181): Operation `_draws_diagram`: Operation '_draws_diagram': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/stories_formats.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories_formats.py#L209): Operation `_holds_code`: Operation '_holds_code': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L58): Operation `UxMockupApp`: Operation 'UxMockupApp': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L69): Operation `UxMockupView`: Operation 'UxMockupView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L74): Operation `follow`: Operation 'follow': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L80): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L87): Operation `DesignCanvasSync`: Operation 'DesignCanvasSync': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L89): Operation `showNode`: Operation 'showNode': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\.context\ux-model.md#L91): Operation `nodeShown`: Operation 'nodeShown': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L21): Operation `node_modules_with_esbuild`: Operation 'node_modules_with_esbuild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_graph.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\canvas_graph.py#L127): Operation `facts_on_nodes`: Operation 'facts_on_nodes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L144): Operation `copy_files`: Operation 'copy_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L148): Operation `sources`: Operation 'sources': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L152): Operation `bundled`: Operation 'bundled': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L115): Operation `canvasMount`: Operation 'canvasMount': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L538): Property `line`: Property 'line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/content_viewer/.context/content-viewer-model.md](C:\dev\abd-context-driven-delivery\harness\content_viewer\.context\content-viewer-model.md#L27): Operation `ContentViewerApp`: Operation 'ContentViewerApp': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/content_viewer/.context/content-viewer-model.md](C:\dev\abd-context-driven-delivery\harness\content_viewer\.context\content-viewer-model.md#L40): Operation `ContentViewerView`: Operation 'ContentViewerView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/content_viewer/.context/content-viewer-model.md](C:\dev\abd-context-driven-delivery\harness\content_viewer\.context\content-viewer-model.md#L51): Operation `follow`: Operation 'follow': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/content_viewer/.context/content-viewer-model.md](C:\dev\abd-context-driven-delivery\harness\content_viewer\.context\content-viewer-model.md#L53): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/content_viewer/.context/content-viewer-model.md](C:\dev\abd-context-driven-delivery\harness\content_viewer\.context\content-viewer-model.md#L60): Operation `NodeCalloutView`: Operation 'NodeCalloutView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/drawio-viewer.ts](C:\dev\abd-context-driven-delivery\harness\files_app\app\drawio-viewer.ts#L51): Operation `urlOf`: Operation 'urlOf': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/file-explorer.ts](C:\dev\abd-context-driven-delivery\harness\files_app\app\file-explorer.ts#L31): Operation `reveal`: Operation 'reveal': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/git/git_facts.py](C:\dev\abd-context-driven-delivery\harness\git\git_facts.py#L88): Property `checkout`: Property 'checkout': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\graph-model.md#L415): Operation `CurrentFormat`: Operation 'CurrentFormat': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/graph-load.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\graph-load.ts#L30): Property `loadedFolder`: Property 'loadedFolder': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/graph-load.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\graph-load.ts#L34): Property `practices`: Property 'practices': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/graph-load.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\graph-load.ts#L57): Operation `browse`: Operation 'browse': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/overlays.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\overlays.ts#L28): Property `available`: Property 'available': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/overlays.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\overlays.ts#L32): Property `applying`: Property 'applying': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/overlays.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\overlays.ts#L64): Operation `addFolder`: Operation 'addFolder': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/overlays.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\overlays.ts#L75): Operation `remove`: Operation 'remove': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/overlays.ts](C:\dev\abd-context-driven-delivery\harness\graph\app\explorer\overlays.ts#L79): Operation `addNamed`: Operation 'addNamed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/checked_texts.py](C:\dev\abd-context-driven-delivery\harness\graph\checked_texts.py#L75): Operation `text_for`: Operation 'text_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/declared_kinds_spec_support.py](C:\dev\abd-context-driven-delivery\harness\graph\declared_kinds_spec_support.py#L44): Operation `asked_by`: Operation 'asked_by': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/drawn_places.py](C:\dev\abd-context-driven-delivery\harness\graph\drawn_places.py#L91): Operation `rekeyed`: Operation 'rekeyed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/edit_in_log.py](C:\dev\abd-context-driven-delivery\harness\graph\edit_in_log.py#L36): Operation `_plain`: Operation '_plain': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/edit_in_log.py](C:\dev\abd-context-driven-delivery\harness\graph\edit_in_log.py#L86): Operation `_packed`: Operation '_packed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/edit_in_log.py](C:\dev\abd-context-driven-delivery\harness\graph\edit_in_log.py#L90): Operation `_unpacked`: Operation '_unpacked': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/format_settings.py](C:\dev\abd-context-driven-delivery\harness\graph\format_settings.py#L71): Operation `reads`: Operation 'reads': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_manifest.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_manifest.py#L92): Property `record`: Property 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_node_types.py](C:\dev\abd-context-driven-delivery\harness\graph\practice_node_types.py#L157): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/write_failures.py](C:\dev\abd-context-driven-delivery\harness\graph\write_failures.py#L112): Property `way_out`: Property 'way_out': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-context-driven-delivery\harness\guidance\.context\practice-guidance-model.md#L166): Operation `SupplementWorkingSet`: Operation 'SupplementWorkingSet': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-context-driven-delivery\harness\guidance\format_trip.py#L56): Property `passes`: Property 'passes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-context-driven-delivery\harness\guidance\format_trip.py#L119): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-context-driven-delivery\harness\guidance\format_trip.py#L133): Operation `through_each`: Operation 'through_each': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/guidance_instructions.py](C:\dev\abd-context-driven-delivery\harness\guidance\guidance_instructions.py#L25): Property `listed_description`: Property 'listed_description': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-context-driven-delivery\harness\guidance\worked_session.py#L72): Property `recorded`: Property 'recorded': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-context-driven-delivery\harness\guidance\worked_session.py#L75): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/patterns_file.py](C:\dev\abd-context-driven-delivery\harness\guidance_actions\patterns_file.py#L68): Operation `record`: Operation 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-context-driven-delivery\harness\hooks\.context\hooks-runtime-model.md#L104): Operation `HooksManifest`: Operation 'HooksManifest': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation/install_mark.py](C:\dev\abd-context-driven-delivery\harness\installation\install_mark.py#L52): Property `nested`: Property 'nested': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L17): Operation `PaneLayout`: Operation 'PaneLayout': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L24): Operation `load`: Operation 'load': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L26): Operation `sync_all`: Operation 'sync_all': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L28): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L43): Operation `Pane`: Operation 'Pane': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L56): Operation `turn_on`: Operation 'turn_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L64): Operation `move_before`: Operation 'move_before': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L66): Operation `resize`: Operation 'resize': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L68): Operation `stack_on`: Operation 'stack_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L74): Operation `make_parent`: Operation 'make_parent': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L76): Operation `sync`: Operation 'sync': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L80): Operation `filter_to_parent`: Operation 'filter_to_parent': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L93): Operation `open_node`: Operation 'open_node': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/panes/.context/panes-model.md](C:\dev\abd-context-driven-delivery\harness\panes\.context\panes-model.md#L95): Operation `close_node`: Operation 'close_node': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L22): Operation `GuidancePage`: Operation 'GuidancePage': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L32): Operation `open`: Operation 'open': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L35): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L40): Operation `queueChanged`: Operation 'queueChanged': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L45): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L56): Operation `GuidancePanel`: Operation 'GuidancePanel': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L75): Operation `refresh`: Operation 'refresh': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L79): Operation `failed`: Operation 'failed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L87): Operation `GuidancePanelView`: Operation 'GuidancePanelView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L92): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L124): Operation `RightPanel`: Operation 'RightPanel': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L134): Operation `openReport`: Operation 'openReport': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L137): Operation `openErrors`: Operation 'openErrors': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L139): Operation `openQueuedCards`: Operation 'openQueuedCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L143): Operation `close`: Operation 'close': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L147): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L155): Operation `RightPanelView`: Operation 'RightPanelView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L160): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L172): Operation `QueuedCardsView`: Operation 'QueuedCardsView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L176): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L179): Operation `accept`: Operation 'accept': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L183): Operation `answer`: Operation 'answer': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L193): Operation `StoryExplorerPane`: Operation 'StoryExplorerPane': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L200): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L203): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L211): Operation `StoryExplorerView`: Operation 'StoryExplorerView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L215): Operation `go`: Operation 'go': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L216): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L265): Operation `SessionsView`: Operation 'SessionsView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L269): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L301): Operation `SessionView`: Operation 'SessionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L305): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L340): Operation `GuidanceSelectionView`: Operation 'GuidanceSelectionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L344): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L365): Operation `StageSelectionView`: Operation 'StageSelectionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L369): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L391): Operation `PracticeSessionOutputView`: Operation 'PracticeSessionOutputView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L395): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L421): Operation `FidelitySessionOutputView`: Operation 'FidelitySessionOutputView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L425): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L445): Operation `FormatGroupView`: Operation 'FormatGroupView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L450): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L485): Operation `RulesCollectionView`: Operation 'RulesCollectionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L490): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L493): Operation `openViolations`: Operation 'openViolations': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L512): Operation `RuleView`: Operation 'RuleView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L516): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L554): Operation `RepoView`: Operation 'RepoView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L558): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L580): Operation `ReposView`: Operation 'ReposView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L584): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L627): Operation `FixSendingClientGenerated`: Operation 'FixSendingClientGenerated': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L642): Operation `FixSendingView`: Operation 'FixSendingView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L646): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L701): Operation `FailureView`: Operation 'FailureView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L706): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L710): Operation `sendToFix`: Operation 'sendToFix': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L717): Operation `FailureFixView`: Operation 'FailureFixView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L721): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L849): Operation `PaneTogglesView`: Operation 'PaneTogglesView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L853): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L861): Operation `PanesView`: Operation 'PanesView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L867): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L869): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L872): Operation `openCards`: Operation 'openCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L874): Operation `dragSplitter`: Operation 'dragSplitter': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L881): Operation `PaneView`: Operation 'PaneView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L885): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L891): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L893): Operation `openCards`: Operation 'openCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L901): Operation `NodeStatus`: Operation 'NodeStatus': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L915): Operation `NodeView`: Operation 'NodeView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L924): Operation `renderNode`: Operation 'renderNode': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L926): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L934): Operation `NodeStatusView`: Operation 'NodeStatusView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L940): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L941): Operation `listCards`: Operation 'listCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L943): Operation `openCards`: Operation 'openCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L987): Operation `AppView`: Operation 'AppView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L991): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L1025): Operation `ServerHealthView`: Operation 'ServerHealthView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L1029): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L1059): Operation `CddVersionView`: Operation 'CddVersionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L1064): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-context-driven-delivery\space\guidance_panel\.context\guidance-panel-model.md#L1066): Operation `update`: Operation 'update': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/.context/kanban-model.md](C:\dev\abd-context-driven-delivery\space\kanban\.context\kanban-model.md#L1127): Operation `from_report`: Operation 'from_report': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L14): Operation `fillSplit`: Operation 'fillSplit': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L23): Property `closeHint`: Property 'closeHint': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L27): Operation `startClose`: Operation 'startClose': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L31): Operation `fillHandoff`: Operation 'fillHandoff': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L41): Operation `validateAgain`: Operation 'validateAgain': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-drops.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-drops.ts#L25): Operation `dropInStage`: Operation 'dropInStage': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-drops.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-drops.ts#L33): Operation `dropOn`: Operation 'dropOn': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-face.ts#L13): Property `origin`: Property 'origin': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-face.ts#L18): Property `stagePlace`: Property 'stagePlace': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-face.ts#L27): Property `runNextHint`: Property 'runNextHint': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-face.ts#L33): Property `nextNote`: Property 'nextNote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-face.ts#L38): Property `lockNote`: Property 'lockNote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-next-step.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-next-step.ts#L16): Property `canRun`: Property 'canRun': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-next-step.ts](C:\dev\abd-context-driven-delivery\space\kanban\app\src\kanban\ticket\ticket-next-step.ts#L25): Operation `run`: Operation 'run': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/report.py](C:\dev\abd-context-driven-delivery\space\kanban\report.py#L46): Operation `is_shown_as`: Operation 'is_shown_as': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo/cdd_written.py](C:\dev\abd-context-driven-delivery\space\repo\cdd_written.py#L83): Operation `_in_session_folders`: Operation '_in_session_folders': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo/repo.py](C:\dev\abd-context-driven-delivery\space\repo\repo.py#L391): Operation `committed_text`: Operation 'committed_text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo/repo.py](C:\dev\abd-context-driven-delivery\space\repo\repo.py#L655): Operation `serve`: Operation 'serve': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L269): Operation `SelectionPath`: Operation 'SelectionPath': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L275): Operation `nodes_of_practice`: Operation 'nodes_of_practice': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L23): Operation `Comments`: Operation 'Comments': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L34): Operation `load`: Operation 'load': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L36): Operation `show`: Operation 'show': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L38): Operation `on`: Operation 'on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L40): Operation `on_node`: Operation 'on_node': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L42): Operation `about`: Operation 'about': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L44): Operation `add`: Operation 'add': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L48): Operation `add_on_node`: Operation 'add_on_node': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L74): Operation `Comment`: Operation 'Comment': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L90): Operation `from_record`: Operation 'from_record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L92): Operation `reworded`: Operation 'reworded': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L94): Operation `sent_in`: Operation 'sent_in': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L101): Operation `LinesComment`: Operation 'LinesComment': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L110): Operation `found_in`: Operation 'found_in': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L130): Operation `SubjectComment`: Operation 'SubjectComment': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/comments/.context/comments-model.md](C:\dev\abd-context-driven-delivery\space\session\comments\.context\comments-model.md#L147): Operation `NodeComment`: Operation 'NodeComment': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/.context/files-model.md](C:\dev\abd-context-driven-delivery\space\session\files\.context\files-model.md#L164): Operation `FileGeneratedFromGraph`: Operation 'FileGeneratedFromGraph': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/.context/files-model.md](C:\dev\abd-context-driven-delivery\space\session\files\.context\files-model.md#L192): Operation `NodeCallout`: Operation 'NodeCallout': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/validation/validation_judgment.py](C:\dev\abd-context-driven-delivery\space\session\validation\validation_judgment.py#L88): Property `fails`: Property 'fails': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-context-driven-delivery\tools\.context\tools-model.md#L64): Operation `log_for`: Operation 'log_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/bot-client.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\bot-client.ts#L45): Operation `botRemove`: Operation 'botRemove': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/decision-links.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\decision-links.ts#L43): Operation `nodeLinkName`: Operation 'nodeLinkName': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/focus-ring.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\focus-ring.ts#L168): Operation `has`: Operation 'has': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\prompt-queue.ts#L2023): Operation `toggleSteps`: Operation 'toggleSteps': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/queue-order.ts](C:\dev\abd-context-driven-delivery\tools\prompt_queue\hooks\queue\queue-order.ts#L12): Property `size`: Property 'size': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/in_memory_json_file.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\in_memory_json_file.py#L26): Operation `forget_all`: Operation 'forget_all': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/in_memory_json_file.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\in_memory_json_file.py#L42): Operation `json_of`: Operation 'json_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/robot_brief.py](C:\dev\abd-context-driven-delivery\tools\prompt_queue\robot_brief.py#L128): Operation `created`: Operation 'created': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L55): Given `and the person sends the goal ++Let a customer pay by invoice++`: Given 'the person sends the goal ++Let a customer pay by invoice++' names Invoice before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L68): Given `given the person agreed to the strategy ++new thin slice++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++`: Given 'the person agreed to the strategy ++new thin slice++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++' names Invoice before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/kanban/queue_planning.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\kanban\queue_planning.py#L17): OoadClass `QueuePlanning`: Class 'QueuePlanning' looks up a 'Strategy' by name (in next_strategies, strategies, strategy). Read whether 'QueuePlanning' should hold the Strategy it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:156](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L156)

**Graph violations:** 79

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions](C:\dev\abd-context-driven-delivery\cdd_guidance\actions#L1): Module `actions`: Module 'actions' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions](C:\dev\abd-context-driven-delivery\cdd_guidance\actions#L1): Module `actions`: Module 'actions' imports 'space/repo', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/align](C:\dev\abd-context-driven-delivery\cdd_guidance\align#L1): Module `align`: Module 'align' imports 'harness/whiteboard', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns](C:\dev\abd-context-driven-delivery\cdd_guidance\patterns#L1): Module `patterns`: Module 'patterns' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/agent_bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\agent_bdd#L1): Module `agent_bdd`: Module 'agent_bdd' card names the dependency 'harness/guidance', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/agent_bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\agent_bdd#L1): Module `agent_bdd`: Module 'agent_bdd' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'cdd_guidance/practices/stories', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering#L1): Module `clean_engineering`: Module 'clean_engineering' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering#L1): Module `clean_engineering`: Module 'clean_engineering' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/annotations', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'cdd_guidance/practices/source_code', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'cdd_guidance/practices/stories', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'harness/annotations', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' card names the dependency 'cdd_guidance/practices/source_code', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' card names the dependency 'harness/graph', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' card names the dependency 'harness/markdown', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' card names the dependency 'harness/agent_tools', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' imports 'harness/guidance', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance#L1): Module `performance`: Module 'performance' card names the dependency 'harness/guidance', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance#L1): Module `performance`: Module 'performance' imports 'harness/agent_tools', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance#L1): Module `performance`: Module 'performance' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance#L1): Module `performance`: Module 'performance' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/source_code](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\source_code#L1): Module `source_code`: Module 'source_code' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd#L1): Module `tdd`: Module 'tdd' card names the dependency 'harness/guidance', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd#L1): Module `tdd`: Module 'tdd' card names the dependency 'harness/agent_tools', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'cdd_guidance/practices/source_code', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat](C:\dev\abd-context-driven-delivery\harness\chat#L1): Module `chat`: Module 'chat' card names 'WorkQueue' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat](C:\dev\abd-context-driven-delivery\harness\chat#L1): Module `chat`: Module 'chat' card names 'HandedWork' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/diagnostics](C:\dev\abd-context-driven-delivery\harness\diagnostics#L1): Module `diagnostics`: Module 'diagnostics' imports 'harness/git', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review](C:\dev\abd-context-driven-delivery\harness\e2e_review#L1): Module `e2e_review`: Module 'e2e_review' card names the dependency 'harness/graph', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' card names the dependency 'harness/git', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'cdd_guidance/practices/clean_engineering', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/drawio', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/whiteboard', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'space/session', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' card names the dependency 'harness/agent_tools', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' card names the dependency 'harness/annotations', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' card names the dependency 'harness/mcp', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' card names the dependency 'harness/hooks', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' imports 'harness/whiteboard', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation](C:\dev\abd-context-driven-delivery\harness\installation#L1): Module `installation`: Module 'installation' imports 'harness/git', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown](C:\dev\abd-context-driven-delivery\harness\markdown#L1): Module `markdown`: Module 'markdown' card names the dependency 'harness/annotations', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/metrics](C:\dev\abd-context-driven-delivery\harness\metrics#L1): Module `metrics`: Module 'metrics' card names the dependency 'harness/graph', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/whiteboard](C:\dev\abd-context-driven-delivery\harness\whiteboard#L1): Module `whiteboard`: Module 'whiteboard' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space](C:\dev\abd-context-driven-delivery\space#L1): Module `space`: Module 'space' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space](C:\dev\abd-context-driven-delivery\space#L1): Module `space`: Module 'space' card names the dependency 'harness/mcp', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban](C:\dev\abd-context-driven-delivery\space\kanban#L1): Module `kanban`: Module 'kanban' card names 'ViolationPrompts' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo](C:\dev\abd-context-driven-delivery\space\repo#L1): Module `repo`: Module 'repo' imports 'harness/graph', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'space/repo', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/process', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/mcp', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/guidance', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/graph', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/annotations', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/chat', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/git', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session' card names the dependency 'harness/files_app', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' card names 'StoryTestCode' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' card names the dependency 'harness/chat', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' card names the dependency 'harness/markdown', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' card names the dependency 'harness/git', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/validation](C:\dev\abd-context-driven-delivery\space\session\validation#L1): Module `validation`: Module 'validation' imports 'space/repo', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/validation](C:\dev\abd-context-driven-delivery\space\session\validation#L1): Module `validation`: Module 'validation' imports 'space/session/files', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools](C:\dev\abd-context-driven-delivery\tools#L1): Module `tools`: Module 'tools' card names 'StageCounts' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
