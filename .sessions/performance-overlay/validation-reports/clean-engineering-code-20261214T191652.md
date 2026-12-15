# Graph rule validation

**Generated:** 2026-12-14 19:17:33 UTC
**Project:** performance-overlay-d2f0df
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.sessions\performance-overlay\.context\checked-graphs\clean-engineering-code-20261214T191652\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/align`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/apps`
- `harness/chat`
- `harness/diagnostics`
- `harness/graph`
- `harness/installation`
- `harness/mcp`
- `harness/release`
- `harness/windows`
- `scripts`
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
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools/error_display`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 37
**Rules with graph hits:** 8
**Candidates for the judge to read:** 37. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 94

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:394](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:395](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L104): Operation `_target_of`: Operation '_target_of' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L110): Operation `_docstring_lines`: Operation '_docstring_lines' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L140): Operation `_raised_without_person`: Operation '_raised_without_person' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L151): Operation `_operations_behind`: Operation '_operations_behind' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L39): Operation `names`: Operation 'names' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L52): Operation `own_fields`: Operation 'own_fields' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L77): Operation `own_fields`: Operation 'own_fields' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L73): Operation `_fact_of`: Operation '_fact_of' is a staticmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:397](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L110): Operation `_docstring_lines`: Operation '_docstring_lines' catches UnicodeDecodeError, a failure to parse or decode what it read, and answers an empty value. Raise a failure that names the file or record instead: a caller reads the empty value as nothing there and writes over what could not be read.

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:400](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:405](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L405)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:407](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L407)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:408](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:411](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:412](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L412)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:414](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:419](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L419)

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:420](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L420)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:421](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L421)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:422](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:423](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:424](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:425](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:426](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:427](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:428](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:429](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:430](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L430)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:431](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:227](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L227)

**Candidates for the judge to read:** 9

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L81): Operation `read`: No observation or step reaches the public operation 'read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L32): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L46): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L59): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L77): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L92): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L26): Operation `every`: No observation or step reaches the public operation 'every', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L52): Operation `own_fields`: No observation or step reaches the public operation 'own_fields', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L77): Operation `own_fields`: No observation or step reaches the public operation 'own_fields', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:228](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L228)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:229](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L229)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:230](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L230)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:231](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L231)

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L26)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:373](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L373)

### `shared-example-fixtures`

Rule text: [stories/stories.md:374](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L374)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:375](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L375)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:376](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L376)

### `every-step-captured`

Rule text: [stories/stories.md:377](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L377)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:378](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L378)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:379](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L379)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:380](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L380)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:381](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L381)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:382](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L382)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:383](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L383)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:384](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L384)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L67): When `when Claude Code validates stories-scenarios with the Performance overlay on`: When 'when Claude Code validates stories-scenarios with the Performance overlay on' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L93): When `when Claude Code validates stories-acceptance-tests with the Performance overlay on`: When 'when Claude Code validates stories-acceptance-tests with the Performance overlay on' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L100): When `when Claude Code validates stories-acceptance-tests with the Performance overlay on`: When 'when Claude Code validates stories-acceptance-tests with the Performance overlay on' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.

### `extract-assertion-helper`

Rule text: [stories/stories.md:385](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L385)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:176](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L176)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:177](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L177)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:178](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L178)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:179](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L179)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:180](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L180)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:181](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L181)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:182](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L182)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:183](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L183)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:184](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L184)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:187](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L187)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:188](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:189](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L189)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:190](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L190)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:191](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L191)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:192](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L192)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:193](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L193)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:194](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L194)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:195](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L195)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:196](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L196)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:197](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L197)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:198](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L198)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:199](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L199)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:200](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L200)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:201](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L201)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:202](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L202)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:203](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L203)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:204](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L204)

### `one-server-per-file`

Rule text: [tdd/tdd.md:205](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L205)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:206](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L206)

### `budget-never-raised`

Rule text: [tdd/tdd.md:207](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L207)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:210](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L210)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:211](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L211)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:214](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L214)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:215](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L215)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:216](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L216)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:217](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L217)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:218](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L218)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:219](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\tdd\tdd.md#L219)

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 12

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L81): Operation `read`: Operation 'read': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/performance.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\performance.py#L21): Property `graph_overlay`: Property 'graph_overlay': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L26): OoadClass `TargetNamesItsDataset`: Class 'TargetNamesItsDataset': no use the graph can see, but 10 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L40): OoadClass `TargetHasBudgetTest`: Class 'TargetHasBudgetTest': no use the graph can see, but 10 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L53): OoadClass `LatestMeasurementMeetsTarget`: Class 'LatestMeasurementMeetsTarget': no use the graph can see, but 10 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L71): OoadClass `MeasurementIsCurrent`: Class 'MeasurementIsCurrent': no use the graph can see, but 10 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L86): OoadClass `BudgetRaisedOnlyByPerson`: Class 'BudgetRaisedOnlyByPerson': no use the graph can see, but 10 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L14): Operation `head`: Operation 'head': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L32): Operation `head`: Operation 'head': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L26): Operation `every`: Operation 'every': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L52): Operation `own_fields`: Operation 'own_fields': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L41): Operation `record`: Operation 'record': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `deep-module`

Rule text: [clean_engineering/clean_engineering.md:148](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L148)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/metrics](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics#L1): Module `metrics`: Module 'metrics' exposes 24 of its 40 methods to other modules, more than the 14 that 35% allows; they are the public methods of its 9 public classes of 27: CommitHistory, GitCommitHistory, MeasureType, UnknownMeasureType, MeasuredFact, MeasuredFactLog, MeasuredFactLogUnreadable, Target, TargetCheck. Hide more behind fewer public methods.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L77): Operation `own_fields`: Operation 'own_fields': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L22): Property `is_measured`: Property 'is_measured': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L30): Property `is_current`: Property 'is_current': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L77): Given `given the measured fact log's file for commit c2 holds a line cut off part way, `{"node": "rename step", "figure":``: Given 'the measured fact log\'s file for commit c2 holds a line cut off part way, `{"node": "rename step", "figure":`' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L121): Operation `_record`: Operation '_record' takes 4 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L39): Operation `names`: Operation 'names': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L43): Operation `is_within`: Operation 'is_within': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L42): Operation `from_record`: Operation 'from_record': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L50): Operation `facts_of`: Operation 'facts_of': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L55): Operation `latest`: Operation 'latest': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L47): Operation `met_by`: Operation 'met_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L51): Operation `missed_by`: Operation 'missed_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L39): OoadClass `PerformanceOverlay`: Module function '_file_of' (line 39) is only used from 'PerformanceOverlay'. Move it onto 'PerformanceOverlay' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L22): OoadClass `TargetHasBudgetTest`: Module function '_wording' (line 22) is only used from 'TargetHasBudgetTest'. Move it onto 'TargetHasBudgetTest' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L45): OoadClass `WrittenTarget`: Class 'WrittenTarget' looks up a 'MeasureType' by name (in on). Read whether 'WrittenTarget' should hold the MeasureType it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L45): OoadClass `WrittenTarget`: Class 'WrittenTarget' looks up a 'Target' by name (in on). Read whether 'WrittenTarget' should hold the Target it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L71): OoadClass `PerformanceOverlay`: Class 'PerformanceOverlay' looks up a 'WrittenTarget' by name (in _target_of). Read whether 'PerformanceOverlay' should hold the WrittenTarget it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L7): OoadClass `UnknownMeasureType`: Class 'UnknownMeasureType' looks up a 'MeasureType' by name (in __init__). Read whether 'UnknownMeasureType' should hold the MeasureType it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L26): OoadClass `MeasuredFact`: Class 'MeasuredFact' looks up a 'MeasureType' by name (in from_record, key, measure_types, record, type). Read whether 'MeasuredFact' should hold the MeasureType it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L32): OoadClass `MeasuredFactLog`: Class 'MeasuredFactLog' looks up a 'MeasuredFact' by name (in _fact_of, facts_of, record). Read whether 'MeasuredFactLog' should hold the MeasuredFact it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L44): OoadClass `TargetCheck`: Class 'TargetCheck' looks up a 'MeasuredFact' by name (in checked). Read whether 'TargetCheck' should hold the MeasuredFact it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L227)

**Graph violations:** 19

- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\find-and-fix-performance-misses\find_and_fix_performance_misses_story.test.md#L46): Then `then the operation's docstring reads "Target: speed at most 0.2 s on dataset cdd-story-map"`: Then 'the operation\'s docstring reads "Target: speed at most 0.2 s on dataset cdd-story-map"' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\find-and-fix-performance-misses\find_and_fix_performance_misses_story.test.md#L47): Then `and the commit that fixed it names the profile it acted on`: Then 'the commit that fixed it names the profile it acted on' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\find-and-fix-performance-misses\find_and_fix_performance_misses_story.test.md#L55): Then `then the profile was taken on a throwaway copy of the server, never the live one, and says what it timed and on which dataset`: Then 'the profile was taken on a throwaway copy of the server, never the live one, and says what it timed and on which dataset' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L40): Then `then the instructions it follows tell it to name a speed target on Rename Story and on no story whose source shows no risk`: Then 'the instructions it follows tell it to name a speed target on Rename Story and on no story whose source shows no risk' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L48): Then `then the rename step's node holds a speed target of at most 0.3 s on dataset cdd-story-map`: Then "the rename step's node holds a speed target of at most 0.3 s on dataset cdd-story-map" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L54): Then `then the operation's node holds a memory target of at most 6 MB on dataset twenty-story-edits`: Then "the operation's node holds a memory target of at most 6 MB on dataset twenty-story-edits" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\deliver-work-with-context-guidance\deliver-work-with-overlays\hold-work-to-performance-targets\hold_work_to_performance_targets_story.test.md#L60): Then `then the step's node holds no target`: Then "the step's node holds no target" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L47): Then `then the log holds one fact naming the rename step's path identity, speed, 0.17 s, commit c2, machine jeff-laptop and dataset cdd-story-map`: Then "the log holds one fact naming the rename step's path identity, speed, 0.17 s, commit c2, machine jeff-laptop and dataset cdd-story-map" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L53): Then `then the record is refused with FactAlreadyRecorded naming the step's path identity and commit c2, and the log still holds 0.17 s`: Then "the record is refused with FactAlreadyRecorded naming the step's path identity and commit c2, and the log still holds 0.17 s" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L59): Then `then the log holds both facts`: Then 'the log holds both facts' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L67): Then `then it holds `.context/measured-facts/c1.jsonl` and `.context/measured-facts/c2.jsonl`, each one line`: Then 'it holds `.context/measured-facts/c1.jsonl` and `.context/measured-facts/c2.jsonl`, each one line' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L73): Then `then they are 2.8 s on c1 then 0.17 s on c2, and the latest is 0.17 s on c2`: Then 'they are 2.8 s on c1 then 0.17 s on c2, and the latest is 0.17 s on c2' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L79): Then `then the read is refused with MeasuredFactLogUnreadable naming `.context/measured-facts/c2.jsonl` and line 1`: Then 'the read is refused with MeasuredFactLogUnreadable naming `.context/measured-facts/c2.jsonl` and line 1' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L88): Then `then it is met by 0.17 s on c2`: Then 'it is met by 0.17 s on c2' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L95): Then `then it is missed, naming 2.8 s, the limit 0.3 s and commit c1`: Then 'it is missed, naming 2.8 s, the limit 0.3 s and commit c1' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L102): Then `then it is met by 35 on c2`: Then 'it is met by 35 on c2' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L109): Then `then it is not measured`: Then 'it is not measured' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L118): Then `then the measurement is current`: Then 'the measurement is current' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L125): Then `then the measurement is stale, naming commit c3`: Then 'the measurement is stale, naming commit c3' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
