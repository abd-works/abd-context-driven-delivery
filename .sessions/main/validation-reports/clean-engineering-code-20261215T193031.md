# Graph rule validation

**Generated:** 2026-12-15 19:30:31 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T193031\graph.json`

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
- `harness/content_viewer`
- `harness/e2e_review`
- `harness/files_app`
- `harness/graph`
- `harness/guidance`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `scripts`
- `space`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
- `space/session`
- `story_tests/author-story-maps`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools`
- `tools/.context`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 22
**Rules with graph hits:** 6
**Candidates for the judge to read:** 7. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 45

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `node-tools-first`

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L100): Operation `read`: Operation 'read' is 25 statements (max 20).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L477): Operation `called`: Operation 'called' is 22 statements (max 20).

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

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L100): Operation `read`: Function 'read' has 14 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L127): Operation `_code_unchanged`: Function '_code_unchanged' has 15 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L477): Operation `called`: Function 'called' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L100): Operation `read`: Function 'read' has a readability score of 16 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.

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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L69): OoadClass `TddOverlay`: Class 'TddOverlay' has 20 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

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

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L87): Operation `let_go_of`: No observation or step reaches the public operation 'let_go_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L95): Operation `candidate_files`: No observation or step reaches the public operation 'candidate_files', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L503): Operation `kept_from`: No observation or step reaches the public operation 'kept_from', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:232](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L232)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:233](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L233)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:234](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L234)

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

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L87): Operation `let_go_of`: Operation 'let_go_of': no use the graph can see, but 19 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L95): Operation `candidate_files`: Operation 'candidate_files': no use the graph can see, but 19 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L100): Operation `read`: Operation 'read': no use the graph can see, but 19 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L324): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L407): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L583): Operation `_may_call_others`: Operation '_may_call_others' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L591): Operation `_read_reaches`: Operation '_read_reaches' takes 4 parameters (maximum 3, excluding self).

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L462): OoadClass `TestFileCalls`: Class 'TestFileCalls' looks up a 'WalkedTestFile' by name (in _calls, _kept_with_graph, _may_call_others, _read_reaches, _taken_back, called, kept_through). Read whether 'TestFileCalls' should hold the WalkedTestFile it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 11

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L79): Parameter `pattern`: Parameter 'pattern' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L420): Parameter `in_graph`: Parameter 'in_graph' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L437): Parameter `in_graph`: Parameter 'in_graph' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L477): Parameter `clean_reading`: Parameter 'clean_reading' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L507): Parameter `clean_reading`: Parameter 'clean_reading' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L528): Parameter `clean_reading`: Parameter 'clean_reading' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L544): Parameter `clean_reading`: Parameter 'clean_reading' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L566): Parameter `clean_reading`: Parameter 'clean_reading' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L570): Parameter `in_graph`: Parameter 'in_graph' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L576): Parameter `in_graph`: Parameter 'in_graph' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/tdd/graph_overlay.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\graph_overlay.py#L591): Parameter `read`: Parameter 'read' is missing a type annotation.
