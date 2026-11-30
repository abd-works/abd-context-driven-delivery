# Graph rule validation

**Generated:** 2026-11-30 04:30:17 UTC
**Project:** abd-cdd-story-explorer-class-box
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-story-explorer-class-box\.sessions\story-explorer-class-boxes-docked-below-with-examples\.context\checked-graphs\stories-acceptance-tests-20261130T042636\graph.json`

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

**No graph rule ran on:** `story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate-the-story-tree.story.ui_e2e_spec.py`, `cdd_guidance/practices/ux/model/claude_design/class_cards_spec.py`, `cdd_guidance/practices/clean_engineering/model/class_model_trip_spec.py`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 42

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L26)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:324](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L324)

### `shared-example-fixtures`

Rule text: [stories/stories.md:325](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L325)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:326](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L326)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:327](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L327)

### `every-step-captured`

Rule text: [stories/stories.md:328](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L328)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:329](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L329)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:330](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L330)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:331](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L331)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:332](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L332)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:333](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L333)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:334](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L334)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:335](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L335)

### `extract-assertion-helper`

Rule text: [stories/stories.md:336](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L336)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:149](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L149)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:150](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L150)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:151](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L151)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:152](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L152)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:153](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L153)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:154](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L154)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:155](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L155)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:156](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L156)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:157](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L157)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:160](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L160)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:161](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L161)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:162](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L162)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:163](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L163)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:164](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L164)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:165](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L165)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:166](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L166)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:167](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L167)

### `budget-never-raised`

Rule text: [tdd/tdd.md:168](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L168)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:171](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L171)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:172](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L172)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:175](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L175)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:176](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L176)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:177](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L177)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:178](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L178)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:179](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L179)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:180](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L180)
