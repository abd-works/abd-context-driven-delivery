# Graph rule validation

**Generated:** 2026-12-15 06:37:31 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T063731\graph.json`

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
- `harness/files_app`
- `harness/graph`
- `harness/guidance`
- `harness/mcp`
- `harness/metrics`
- `harness/process`
- `harness/whiteboard`
- `scripts`
- `scripts/names_exist`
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
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 15
**Rules with graph hits:** 8
**Candidates for the judge to read:** 39. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L423): Operation `_assign`: Operation '_assign' is 24 statements (max 20).

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L492): Operation `_read`: Operation '_read' nests control flow 6 levels deep (max 3).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L614): Operation `_given_several`: Operation '_given_several' nests control flow 4 levels deep (max 3).

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L119): Parameter `at`: Parameter 'at' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L588): Parameter `value`: Parameter 'value' does not reveal intent.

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

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L136): Operation `ways_of`: Function 'ways_of' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L232): Operation `_read_function`: Function '_read_function' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L423): Operation `_assign`: Function '_assign' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L574): Operation `_joined`: Function '_joined' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L614): Operation `_given_several`: Function '_given_several' has 16 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L614): Operation `_given_several`: Function '_given_several' has a readability score of 16 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L114): OoadClass `PythonLocals`: Class 'PythonLocals' has a total complexity of 181 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L114): OoadClass `PythonLocals`: Class 'PythonLocals' has 43 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L114): OoadClass `PythonLocals`: Class 'PythonLocals' has 62 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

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

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L74): Operation `reached_by`: No observation or step reaches the public operation 'reached_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L102): Operation `value_of`: No observation or step reaches the public operation 'value_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L136): Operation `ways_of`: No observation or step reaches the public operation 'ways_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L154): Operation `written`: No observation or step reaches the public operation 'written', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L161): Operation `moved`: No observation or step reaches the public operation 'moved', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L166): Operation `text_of`: No observation or step reaches the public operation 'text_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L558): Operation `visit`: No observation or step reaches the public operation 'visit', directly or through an operation it invokes: add a test that invokes it.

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

**Candidates for the judge to read:** 20

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L98): Property `key`: Property 'key': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L136): Operation `ways_of`: Operation 'ways_of': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L154): Operation `written`: Operation 'written': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L161): Operation `moved`: Operation 'moved': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L275): Operation `_run_return`: Operation '_run_return': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L280): Operation `_run_break`: Operation '_run_break': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L283): Operation `_run_continue`: Operation '_run_continue': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L286): Operation `_run_global`: Operation '_run_global': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L292): Operation `_run_import`: Operation '_run_import': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L299): Operation `_run_assign`: Operation '_run_assign': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L305): Operation `_run_annassign`: Operation '_run_annassign': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L320): Operation `_run_assert`: Operation '_run_assert': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L323): Operation `_run_if`: Operation '_run_if': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L327): Operation `_run_while`: Operation '_run_while': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L334): Operation `_run_for`: Operation '_run_for': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L357): Operation `_run_with`: Operation '_run_with': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L366): Operation `_run_try`: Operation '_run_try': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L387): Operation `_run_match`: Operation '_run_match': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L401): Operation `_run_functiondef`: Operation '_run_functiondef': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L410): Operation `_run_classdef`: Operation '_run_classdef': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L119): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L423): Operation `_assign`: Operation '_assign' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L474): Operation `_value_of`: Operation '_value_of' takes 5 parameters (maximum 3, excluding self).

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L565): OoadClass `PythonLocals`: Module function '_apart' (line 565) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L574): OoadClass `PythonLocals`: Module function '_joined' (line 574) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L595): OoadClass `PythonLocals`: Module function '_checked' (line 595) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L603): OoadClass `PythonLocals`: Module function '_one_of' (line 603) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L614): OoadClass `PythonLocals`: Module function '_given_several' (line 614) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L632): OoadClass `PythonLocals`: Module function '_arguments_of' (line 632) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L636): OoadClass `PythonLocals`: Module function '_of_own_scope' (line 636) is only used from 'PythonLocals'. Move it onto 'PythonLocals' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L114): OoadClass `PythonLocals`: Class 'PythonLocals' builds a 'Way' on each call (in ways_of), from strings or dicts. Read whether 'PythonLocals' should own it: a part it builds once and keeps (composition), or a Way handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L114): OoadClass `PythonLocals`: Class 'PythonLocals' builds a '_Use' on each call (in _branches, _use), from strings or dicts. Read whether 'PythonLocals' should own it: a part it builds once and keeps (composition), or a _Use handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/python/python_locals.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\python\python_locals.py#L114): OoadClass `PythonLocals`: Class 'PythonLocals' looks up a '_Use' by name (in _branches, _head_of, _use, _uses, ways_of). Read whether 'PythonLocals' should hold the _Use it means, handed to it (association), or own it as a part it builds once and keeps (composition).
