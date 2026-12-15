# Graph rule validation

**Generated:** 2026-12-15 15:53:21 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T155243\graph.json`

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

**Total graph violations:** 20
**Rules with graph hits:** 7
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

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L280): Operation `persist`: Operation 'persist' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L32): Operation `from_graph_node`: Operation 'from_graph_node' reaches into a collaborator's private state.

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L139): Operation `_moves_folder`: Operation '_moves_folder' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L216): Operation `folder_of`: Operation 'folder_of' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L221): Operation `moved_to_file`: Operation 'moved_to_file' is a classmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L153): Operation `_refused_by_its_files`: Operation '_refused_by_its_files' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L48): Parameter `at`: Parameter 'at' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L99): Parameter `at`: Parameter 'at' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L131): Parameter `to`: Parameter 'to' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L38): Parameter `to`: Parameter 'to' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L46): Parameter `to`: Parameter 'to' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/moved_cards.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\moved_cards.py#L147): Parameter `to`: Parameter 'to' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L59): Parameter `to`: Parameter 'to' does not reveal intent.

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

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L76): Operation `followed`: Function 'followed' has 15 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L221): Operation `moved_to_file`: Function 'moved_to_file' has 16 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L59): Operation `checked`: Function 'checked' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L139): Operation `_refused_by_place`: Function '_refused_by_place' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/moved_cards.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\moved_cards.py#L40): Operation `__init__`: Function '__init__' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/new_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\new_class.py#L62): Operation `made`: Function 'made' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/new_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\new_class.py#L94): Operation `_why_not_in_file`: Function '_why_not_in_file' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package_files.py#L122): Operation `checked`: Function 'checked' has 18 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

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

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L44): OoadClass `FolderNode`: Class 'FolderNode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/moved_cards.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\moved_cards.py#L36): OoadClass `MovedCards`: Class 'MovedCards' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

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

**Candidates for the judge to read:** 12

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L48): Operation `read_as`: No observation or step reaches the public operation 'read_as', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L59): Operation `links_in`: No observation or step reaches the public operation 'links_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L76): Operation `followed`: No observation or step reaches the public operation 'followed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L99): Operation `led_to_again`: No observation or step reaches the public operation 'led_to_again', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L93): Operation `lines_written_in`: No observation or step reaches the public operation 'lines_written_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L216): Operation `folder_of`: No observation or step reaches the public operation 'folder_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L221): Operation `moved_to_file`: No observation or step reaches the public operation 'moved_to_file', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L252): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L265): Operation `other_drawings_before`: No observation or step reaches the public operation 'other_drawings_before', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L280): Operation `persist`: No observation or step reaches the public operation 'persist', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L38): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L42): Operation `keeps_drawn_before`: No observation or step reaches the public operation 'keeps_drawn_before', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:232](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L232)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:233](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L233)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:234](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L234)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/module_move.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\module_move.py#L34): OoadClass `ModuleNotMovable`: No test names the exception 'ModuleNotMovable', so no test sees it raised: add a test that breaks its invariant and expects it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/new_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\new_class.py#L27): OoadClass `ClassNotAddable`: No test names the exception 'ClassNotAddable', so no test sees it raised: add a test that breaks its invariant and expects it.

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

**Candidates for the judge to read:** 11

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L93): Operation `lines_written_in`: Operation 'lines_written_in': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L172): Property `told_with_answer`: Property 'told_with_answer': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L221): Operation `moved_to_file`: Operation 'moved_to_file': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L252): Operation `writes_edit_in`: Operation 'writes_edit_in': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L260): Operation `_drawn_before`: Operation '_drawn_before': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L265): Operation `other_drawings_before`: Operation 'other_drawings_before': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L269): Operation `_drawn_moved_under`: Operation '_drawn_moved_under': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L272): Operation `_drawn_renamed`: Operation '_drawn_renamed': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L280): Operation `persist`: Operation 'persist': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L38): Operation `writes_edit_in`: Operation 'writes_edit_in': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L42): Operation `keeps_drawn_before`: Operation 'keeps_drawn_before': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L99): Operation `led_to_again`: Operation 'led_to_again': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L44): OoadClass `FolderNode`: Class 'FolderNode' exposes 10 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L113): Operation `_leading`: Operation '_leading' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/new_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\new_class.py#L38): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package_files.py#L59): Operation `__init__`: Operation '__init__' takes 5 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package.py#L32): Operation `from_graph_node`: Operation 'from_graph_node': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/card_headings.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\card_headings.py#L124): OoadClass `CardHeadings`: Module function '_anchors' (line 124) is only used from 'CardHeadings'. Move it onto 'CardHeadings' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L38): OoadClass `FolderNode`: Module function '_is_same_name' (line 38) is only used from 'FolderNode'. Move it onto 'FolderNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/moved_cards.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\moved_cards.py#L187): OoadClass `MovedCards`: Module function '_anchors' (line 187) is only used from 'MovedCards'. Move it onto 'MovedCards' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/package_files.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\package_files.py#L194): OoadClass `PackageRemoval`: Module function '_says_nothing' (line 194) is only used from 'PackageRemoval'. Move it onto 'PackageRemoval' as a method.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/folder_node.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\folder_node.py#L280): Parameter `made`: Parameter 'made' needs a domain-specific type, not a generic container.
