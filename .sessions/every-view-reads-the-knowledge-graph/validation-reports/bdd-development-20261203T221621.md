# Graph rule validation

**Generated:** 2026-12-03 22:19:12 UTC
**Project:** abd-cdd-every-view-reads-the-kno
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-every-view-reads-the-kno\.sessions\every-view-reads-the-knowledge-graph\.context\checked-graphs\bdd-development-20261203T221621\graph.json`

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

**Total graph violations:** 5
**Rules with graph hits:** 2
**AI rules in scope:** 48

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `observable-behavior`

Rule text: [bdd/bdd.md:109](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L109)

### `domain-practice-alignment`

Rule text: [bdd/bdd.md:110](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L110)

### `usage-order-behaviors`

Rule text: [bdd/bdd.md:111](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L111)

### `describe-is-subject-not-internal`

Rule text: [bdd/bdd.md:112](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L112)

### `describe-is-plain-english`

Rule text: [bdd/bdd.md:113](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L113)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/render/reshaped_code_spec.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\render\reshaped_code_spec.py#L262): Context `in TypeScript`: Context 'in TypeScript' reads like code, not plain English.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/render/reshaped_code_spec.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\render\reshaped_code_spec.py#L269): Context `in JavaScript`: Context 'in JavaScript' reads like code, not plain English.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/render/reshaped_code_spec.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\render\reshaped_code_spec.py#L289): Context `a TypeScript operation whose body holds a brace inside a string`: Context 'a TypeScript operation whose body holds a brace inside a string' reads like code, not plain English.

### `shared-describe-subject`

Rule text: [bdd/bdd.md:114](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L114)

### `state-not-when`

Rule text: [bdd/bdd.md:115](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L115)

### `nest-by-enabling-events`

Rule text: [bdd/bdd.md:116](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L116)

### `context-setup-expresses-state`

Rule text: [bdd/bdd.md:117](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L117)

### `full-surface-coverage`

Rule text: [bdd/bdd.md:118](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L118)

### `scan-fixture-pair`

Rule text: [bdd/bdd.md:119](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L119)

### `formats-share-identity`

Rule text: [bdd/bdd.md:120](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L120)

### `hierarchy-preservation`

Rule text: [bdd/bdd.md:251](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L251)

### `red-then-green`

Rule text: [bdd/bdd.md:331](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L331)

### `minimum-green-code-minimalism-least-production-code-that-makes-this-assertion-pass-refactor-only-while-green`

Rule text: a graph rule, written in no practice document

### `one-signature-at-a-time`

Rule text: [bdd/bdd.md:333](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L333)

### `one-assertion-per-test`

Rule text: [bdd/bdd.md:334](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L334)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/render/reshaped_code_spec.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\render\reshaped_code_spec.py#L301): Observation `should write the rendered shape and set the file's own lines apart below it, as comments`: Observation "should write the rendered shape and set the file's own lines apart below it, as comments" has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/render/reshaped_code_spec.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\render\reshaped_code_spec.py#L308): Observation `should change nothing`: Observation 'should change nothing' has 2 expects; use one outcome per it.

### `layer-isolation`

Rule text: [bdd/bdd.md:335](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L335)

### `context-sharing`

Rule text: [bdd/bdd.md:336](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L336)

### `oo-api-design`

Rule text: [bdd/bdd.md:337](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L337)

### `honors-documented-surface-contracts`

Rule text: [bdd/bdd.md:338](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L338)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:151](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L151)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:152](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L152)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:153](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L153)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:154](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L154)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:155](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L155)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:156](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L156)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:157](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L157)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:158](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L158)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:159](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L159)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:162](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L162)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:163](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L163)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:164](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L164)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:165](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L165)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:166](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L166)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:167](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L167)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:168](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L168)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:169](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L169)

### `budget-never-raised`

Rule text: [tdd/tdd.md:170](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L170)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:173](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L173)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:174](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L174)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:177](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L177)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:178](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L178)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:179](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L179)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:180](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L180)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:181](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L181)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:182](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L182)

### `act-follows-the-realization`

Rule text: [tdd/tdd.md:206](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L206)
