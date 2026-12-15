# Graph rule validation

**Generated:** 2026-12-15 05:11:26 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T051126\graph.json`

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

**Total graph violations:** 34
**Rules with graph hits:** 12
**Candidates for the judge to read:** 69. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L166): Operation `__init__`: Operation '__init__' is 24 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L396): Operation `open_saved`: Operation 'open_saved' is 22 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L441): Operation `_open_seeded`: Operation '_open_seeded' is 23 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L906): Operation `_made_current_held`: Operation '_made_current_held' is 22 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1066): Operation `unchanging`: Operation 'unchanging' is 21 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1731): Operation `_refreshed_once`: Operation '_refreshed_once' is 27 statements (max 20).

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L114): Operation `states_of`: Operation 'states_of' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1568): Operation `_written_last_by_practice`: Operation '_written_last_by_practice' is a staticmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L312): Operation `open_names`: Operation 'open_names' mixes I/O-style calls with domain calculation; split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L396): Operation `open_saved`: Operation 'open_saved' mixes I/O-style calls with domain calculation; split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L441): Operation `_open_seeded`: Operation '_open_seeded' mixes I/O-style calls with domain calculation; split responsibilities.

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1343): Operation `save_caught_up`: Operation 'save_caught_up' nests control flow 4 levels deep (max 3).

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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1591): Operation `_carry_out_joined`: Operation '_carry_out_joined' catches every exception (a bare except, or except Exception that never re-raises).

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1591): Operation `_carry_out_joined`: Operation '_carry_out_joined' swallows a caught failure or hands back a fallback in its place.

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L383): Operation `open_files`: Function 'open_files' has 14 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L676): Operation `practice_roots`: Function 'practice_roots' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L746): Operation `_made_current_by_names`: Function '_made_current_by_names' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L784): Operation `_names_read_again`: Function '_names_read_again' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L876): Operation `_made_current`: Function '_made_current' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1716): Operation `_read_apart_first`: Function '_read_apart_first' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1731): Operation `_refreshed_once`: Function '_refreshed_once' has 18 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1830): Operation `read_landed`: Function 'read_landed' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L876): Operation `_made_current`: Function '_made_current' has a readability score of 18 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1731): Operation `_refreshed_once`: Function '_refreshed_once' has a readability score of 21 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' has a total complexity of 498 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' has 119 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L62): OoadClass `JoinedRefresh`: Class 'JoinedRefresh' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' has 128 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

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

**Candidates for the judge to read:** 35

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L81): Operation `answered`: No observation or step reaches the public operation 'answered', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L90): Operation `answer`: No observation or step reaches the public operation 'answer', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L215): Operation `let_go`: No observation or step reaches the public operation 'let_go', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L341): Operation `has_read`: No observation or step reaches the public operation 'has_read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L348): Operation `open_node`: No observation or step reaches the public operation 'open_node', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L353): Operation `open_path`: No observation or step reaches the public operation 'open_path', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L368): Operation `holds_path_as_read`: No observation or step reaches the public operation 'holds_path_as_read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L383): Operation `open_files`: No observation or step reaches the public operation 'open_files', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L396): Operation `open_saved`: No observation or step reaches the public operation 'open_saved', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L507): Operation `load_saved`: No observation or step reaches the public operation 'load_saved', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L518): Operation `load`: No observation or step reaches the public operation 'load', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L670): Operation `edited_files`: No observation or step reaches the public operation 'edited_files', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L676): Operation `practice_roots`: No observation or step reaches the public operation 'practice_roots', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L712): Operation `current`: No observation or step reaches the public operation 'current', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L848): Operation `shows_first`: No observation or step reaches the public operation 'shows_first', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L853): Operation `after_rest`: No observation or step reaches the public operation 'after_rest', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L933): Operation `read_changed_by_hand`: No observation or step reaches the public operation 'read_changed_by_hand', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1066): Operation `unchanging`: No observation or step reaches the public operation 'unchanging', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1115): Operation `unchanging_after_answer`: No observation or step reaches the public operation 'unchanging_after_answer', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1130): Operation `changed_in_place`: No observation or step reaches the public operation 'changed_in_place', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1169): Operation `save_whole`: No observation or step reaches the public operation 'save_whole', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1260): Operation `catch_up`: No observation or step reaches the public operation 'catch_up', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1290): Operation `run_rules_batch_not_yet_run`: No observation or step reaches the public operation 'run_rules_batch_not_yet_run', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1335): Operation `tell_no_space`: No observation or step reaches the public operation 'tell_no_space', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1343): Operation `save_caught_up`: No observation or step reaches the public operation 'save_caught_up', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1411): Operation `read_put_off`: No observation or step reaches the public operation 'read_put_off', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1420): Operation `holds_none_of`: No observation or step reaches the public operation 'holds_none_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1446): Operation `read_later`: No observation or step reaches the public operation 'read_later', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1458): Operation `hold_whole`: No observation or step reaches the public operation 'hold_whole', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1470): Operation `read_whole`: No observation or step reaches the public operation 'read_whole', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1484): Operation `read_held`: No observation or step reaches the public operation 'read_held', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1497): Operation `refreshed`: No observation or step reaches the public operation 'refreshed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1543): Operation `warm_worker`: No observation or step reaches the public operation 'warm_worker', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1669): Operation `apply_overlays`: No observation or step reaches the public operation 'apply_overlays', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1830): Operation `read_landed`: No observation or step reaches the public operation 'read_landed', directly or through an operation it invokes: add a test that invokes it.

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

**Candidates for the judge to read:** 27

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L215): Operation `let_go`: Operation 'let_go': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L296): Property `stale_because`: Property 'stale_because': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L348): Operation `open_node`: Operation 'open_node': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L353): Operation `open_path`: Operation 'open_path': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L368): Operation `holds_path_as_read`: Operation 'holds_path_as_read': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L396): Operation `open_saved`: Operation 'open_saved': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L507): Operation `load_saved`: Operation 'load_saved': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L670): Operation `edited_files`: Operation 'edited_files': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L676): Operation `practice_roots`: Operation 'practice_roots': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L842): Property `reads_some_first`: Property 'reads_some_first': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L848): Operation `shows_first`: Operation 'shows_first': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L853): Operation `after_rest`: Operation 'after_rest': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L933): Operation `read_changed_by_hand`: Operation 'read_changed_by_hand': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1115): Operation `unchanging_after_answer`: Operation 'unchanging_after_answer': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1130): Operation `changed_in_place`: Operation 'changed_in_place': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1290): Operation `run_rules_batch_not_yet_run`: Operation 'run_rules_batch_not_yet_run': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1335): Operation `tell_no_space`: Operation 'tell_no_space': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1343): Operation `save_caught_up`: Operation 'save_caught_up': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1411): Operation `read_put_off`: Operation 'read_put_off': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1420): Operation `holds_none_of`: Operation 'holds_none_of': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1446): Operation `read_later`: Operation 'read_later': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1470): Operation `read_whole`: Operation 'read_whole': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1484): Operation `read_held`: Operation 'read_held': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1497): Operation `refreshed`: Operation 'refreshed': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1543): Operation `warm_worker`: Operation 'warm_worker': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1669): Operation `apply_overlays`: Operation 'apply_overlays': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1830): Operation `read_landed`: Operation 'read_landed': no use the graph can see, but 36 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' exposes 43 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L507): Operation `load_saved`: Operation 'load_saved' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L712): Operation `current`: Operation 'current' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L876): Operation `_made_current`: Operation '_made_current' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L906): Operation `_made_current_held`: Operation '_made_current_held' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L996): Operation `_rebuild`: Operation '_rebuild' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1011): Operation `_read_changed_of`: Operation '_read_changed_of' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1497): Operation `refreshed`: Operation 'refreshed' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1701): Operation `_refresh`: Operation '_refresh' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L1731): Operation `_refreshed_once`: Operation '_refreshed_once' takes 4 parameters (maximum 3, excluding self).

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' looks up a 'JoinedRefresh' by name (in _answered_with_reads_let_go, _carry_out_joined, _join, _waiting). Read whether 'GraphReads' should hold the JoinedRefresh it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' looks up a 'RefreshedFiles' by name (in __init__, _holds_checked_as_they_are, _holds_roots, _refreshed, _refreshed_once, _roots_read, _rules_step_run, practice_roots). Read whether 'GraphReads' should hold the RefreshedFiles it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_reads.py](C:\dev\abd-context-driven-delivery\harness\graph\graph_reads.py#L149): OoadClass `GraphReads`: Class 'GraphReads' constructs 'WaitedLock' inside its constructor.
