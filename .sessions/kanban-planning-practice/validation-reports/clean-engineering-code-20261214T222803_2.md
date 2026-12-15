# Graph rule validation

**Generated:** 2026-12-14 22:28:05 UTC
**Project:** abd-cdd-kanban-planning-practice
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-kanban-planning-practice\.sessions\kanban-planning-practice\.context\checked-graphs\stories-scenarios-20261214T222803\graph.json`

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

**Total graph violations:** 13
**Rules with graph hits:** 2
**Candidates for the judge to read:** 1. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 182

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L205)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L206)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L207)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L208)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L209)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L210)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L211)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:212](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L212)

### `main-flow-first`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L55): Given `and the person sends the goal ++Let a customer pay by invoice++`: Given 'the person sends the goal ++Let a customer pay by invoice++' names Invoice before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L68): Given `given the person agreed to the strategy ++new thin slice++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++`: Given 'the person agreed to the strategy ++new thin slice++ for the goal ++Let a customer pay by invoice++, delivered by the increment ++Pay By Invoice++' names Invoice before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L217)

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L219)

### `expressive-system-interactions`

Rule text: [stories/stories.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L220)

### `and-chaining`

Rule text: [stories/stories.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L221)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L222)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L223)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:224](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L224)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:225](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L225)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:226](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L226)

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L227)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L231)

### `target-names-its-dataset`

Rule text: [performance/performance.md:118](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L118)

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

Rule text: [tdd/tdd.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L230)

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:232](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L232)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:233](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L233)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:234](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L234)

### `target-has-budget-test`

Rule text: [performance/performance.md:126](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L126)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:127](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L127)

### `measurement-is-current`

Rule text: [performance/performance.md:128](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L128)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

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

Rule text: [tdd/tdd.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L230)

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:232](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L232)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:233](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L233)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:234](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L234)

### `target-has-budget-test`

Rule text: [performance/performance.md:126](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L126)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:127](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L127)

### `measurement-is-current`

Rule text: [performance/performance.md:128](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L128)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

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

### `act-follows-the-realization`

Rule text: [tdd/tdd.md:246](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L246)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 11

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new user story`: Example 'new user story' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L9): Example `new user story`: Example 'new user story' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L10): Example `new thin slice`: Example 'new thin slice' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L10): Example `new thin slice`: Example 'new thin slice' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L11): Example `bug fix`: Example 'bug fix' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L11): Example `bug fix`: Example 'bug fix' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L12): Example `half written`: Example 'half written' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L12): Example `half written`: Example 'half written' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L13): Example `regulatory or compliance heavy`: Example 'regulatory or compliance heavy' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.md](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.md#L13): Example `regulatory or compliance heavy`: Example 'regulatory or compliance heavy' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/plan-queue-with-strategy/plan_queue_with_strategy_story.test.py](C:\dev\abd-cdd-kanban-planning-practice\story_tests\queue-prompts-for-later\plan-queue-with-strategy\plan_queue_with_strategy_story.test.py#L1): Spec `plan_queue_with_strategy_story.test`: Spec 'plan_queue_with_strategy_story.test' has no descriptions relationship to Description, which the bdd practice schema requires.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/kanban/queue_planning.py](C:\dev\abd-cdd-kanban-planning-practice\cdd_guidance\practices\kanban\queue_planning.py#L17): OoadClass `QueuePlanning`: Class 'QueuePlanning' looks up a 'Strategy' by name (in next_strategies, strategies, strategy). Read whether 'QueuePlanning' should hold the Strategy it means, handed to it (association), or own it as a part it builds once and keeps (composition).
