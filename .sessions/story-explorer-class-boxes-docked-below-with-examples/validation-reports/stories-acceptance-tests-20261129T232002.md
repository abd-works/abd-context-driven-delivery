# Graph rule validation

**Generated:** 2026-11-29 23:45:04 UTC
**Project:** abd-cdd-story-explorer-class-box
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-story-explorer-class-box\.sessions\story-explorer-class-boxes-docked-below-with-examples\.context\checked-graphs\stories-acceptance-tests-20261129T232002\graph.json`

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

**No graph rule ran on:** `cdd_guidance/practices/ux/model/claude_design/story_examples.py`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 42

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:295](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L295)

### `shared-example-fixtures`

Rule text: [stories/stories.md:296](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L296)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:297](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L297)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:298](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L298)

### `every-step-captured`

Rule text: [stories/stories.md:299](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L299)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:300](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L300)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:301](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L301)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:302](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L302)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:303](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L303)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:304](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L304)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:305](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L305)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:306](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L306)

### `extract-assertion-helper`

Rule text: [stories/stories.md:307](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\stories\stories.md#L307)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:149](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L149)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:150](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L150)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:151](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L151)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:152](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L152)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:153](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L153)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:154](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L154)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:155](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L155)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:156](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L156)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:157](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L157)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:160](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L160)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:161](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L161)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:162](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L162)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:163](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L163)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:164](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L164)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:165](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L165)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:166](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L166)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:167](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L167)

### `budget-never-raised`

Rule text: [tdd/tdd.md:168](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L168)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:171](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L171)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:172](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L172)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:175](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L175)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:176](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L176)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:177](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L177)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:178](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L178)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:179](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L179)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:180](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\tdd\tdd.md#L180)
