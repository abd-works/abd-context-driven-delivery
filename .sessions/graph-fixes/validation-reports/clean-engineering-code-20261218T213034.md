# Graph rule validation

**Generated:** 2026-12-18 21:30:34 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-code-20261218T213034\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/apps`
- `harness/chat`
- `harness/chat-ui`
- `harness/e2e_review`
- `harness/evals`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `panel/apps`
- `scripts`
- `space`
- `space/kanban`
- `space/session`
- `story_tests/author-story-maps`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 5
**Rules with graph hits:** 1
**Candidates for the judge to read:** 5. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 45

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `node-tools-first`

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:408](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:410](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L410)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:430](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L430)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:431](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:432](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L432)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:433](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L433)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:434](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L434)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:232](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L232)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L23): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L35): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L48): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L61): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L74): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:233](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L233)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:234](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L234)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:235](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L235)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:236](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L236)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L140)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L17): OoadClass `GeneratedIsNeverEdited`: Class 'GeneratedIsNeverEdited': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L29): OoadClass `BaseComponentsOwnNodeBehaviour`: Class 'BaseComponentsOwnNodeBehaviour': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L42): OoadClass `PresentationHoldsNoLogic`: Class 'PresentationHoldsNoLogic': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L55): OoadClass `AppHoldsPageAndLayoutOnly`: Class 'AppHoldsPageAndLayoutOnly': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/cdd_architecture/practices/clean_engineering/rules/layer_rules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\patterns\cdd_architecture\practices\clean_engineering\rules\layer_rules.py#L68): OoadClass `AppImportsThePresentation`: Class 'AppImportsThePresentation': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
