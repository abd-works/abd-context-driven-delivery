# Graph rule validation

**Generated:** 2026-12-19 07:26:53 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-code-20261219T072653\graph.json`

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
- `harness/agent_tools`
- `harness/apps`
- `harness/chat`
- `harness/chat-ui`
- `harness/content_viewer`
- `harness/e2e_review`
- `harness/evals`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `panel/apps`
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
- `story_tests/move-work-forward`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/.context`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 62
**Rules with graph hits:** 13
**Schema violations:** none. Every node the graph checked has what its schema asks of it.
**Rule violations:** 62, of 13 rules.
**Candidates for the judge to read:** 65. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L81): Operation `persisted`: Operation 'persisted' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L358): Operation `__init__`: Operation '__init__' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L376): Operation `_read_off_graph_node`: Operation '_read_off_graph_node' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L778): Operation `from_graph_node`: Operation 'from_graph_node' reaches into a collaborator's private state.

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1801): Operation `_carded_at`: Operation 'PersistentNode._carded_at' hands its parameter 'file' on unchanged to 2 other classes: PersistentNode._carded_at, _written_in, Node.place_in. Read which object should hold the file, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2089): Operation `_written_before_the_answer`: Operation 'PersistentNode._written_before_the_answer' hands its parameter 'call' on unchanged to 2 other classes: PersistentNode._written_before_the_answer, PersistentNode._written_where_held, Graph.node_changed_by, Graph._found_for, PersistentNode.replayed_at, PersistentNode.load. Read which object should hold the call, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2100): Operation `_drawn_unchanging`: Operation 'PersistentNode._drawn_unchanging' hands its parameter 'call' on unchanged to 2 other classes: PersistentNode._drawn_unchanging, PersistentNode._written_where_held, Graph.node_changed_by, Graph._found_for, PersistentNode.replayed_at, PersistentNode.load. Read which object should hold the call, so the operations below it read it there.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L961): Operation `_with_places_kept`: Operation '_with_places_kept' is 23 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1948): Operation `persist`: Operation 'persist' is 21 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2281): Operation `write_in`: Operation 'write_in' is 31 statements (max 20).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2435): Operation `_made_in_own_format`: Operation '_made_in_own_format' is 37 statements (max 20).

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

**Graph violations:** 12

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L714): Operation `_refused_before_waiting`: Operation '_refused_before_waiting' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L753): Operation `not_found_because`: Operation 'not_found_because' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L767): Operation `loaded_types`: Operation 'loaded_types' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L773): Operation `loads_type`: Operation 'loads_type' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1500): Operation `names_left_written`: Operation 'names_left_written' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1509): Operation `removal_replayed_in`: Operation 'removal_replayed_in' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1524): Operation `part_left_by`: Operation 'part_left_by' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1530): Operation `moved_to_file`: Operation 'moved_to_file' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1538): Operation `written_where_left_in`: Operation 'written_where_left_in' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1563): Operation `removed_from_code`: Operation 'removed_from_code' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1572): Operation `_declaration_taken_out`: Operation '_declaration_taken_out' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1593): Operation `removed_from_card`: Operation 'removed_from_card' is a classmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2362): Operation `_lines_written_taking_hand_edit`: Operation '_lines_written_taking_hand_edit' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2435): Operation `_made_in_own_format`: Operation '_made_in_own_format' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L232): Parameter `value`: Parameter 'value' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1484): Parameter `at`: Parameter 'at' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1779): Parameter `at`: Parameter 'at' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2526): Parameter `value`: Parameter 'value' does not reveal intent.

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:408](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1725): Operation `_drawn_again`: Operation '_drawn_again' nearly duplicates '_removal_drawn_again' (harness/graph/persistent_node.py): 81% of their code is the same. Give the shared logic one function.

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:410](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L410)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L149): Operation `_checked_after_hand_edit`: Operation '_checked_after_hand_edit' swallows a caught failure or hands back a fallback in its place.

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L507): Property `id_held_at_path`: Property 'id_held_at_path' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L734): Operation `_held_at`: Function '_held_at' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L961): Operation `_with_places_kept`: Function '_with_places_kept' has 31 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1047): Operation `writes_edit_in`: Function 'writes_edit_in' has 24 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1779): Operation `_card_written`: Function '_card_written' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2208): Operation `_written_on_other_cards`: Function '_written_on_other_cards' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2281): Operation `write_in`: Function 'write_in' has 19 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2435): Operation `_made_in_own_format`: Function '_made_in_own_format' has 18 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1047): Operation `writes_edit_in`: Function 'writes_edit_in' has a readability score of 23 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2435): Operation `_made_in_own_format`: Function '_made_in_own_format' has a readability score of 27 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L397): OoadClass `PersistentNode`: Class 'PersistentNode' has a total complexity of 688 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L397): OoadClass `PersistentNode`: Class 'PersistentNode' has 192 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L397): OoadClass `PersistentNode`: Class 'PersistentNode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L397): OoadClass `PersistentNode`: Class 'PersistentNode' has 213 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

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

**Candidates for the judge to read:** 21

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L367): Operation `answered_at`: No observation or step reaches the public operation 'answered_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L704): Operation `held_on`: No observation or step reaches the public operation 'held_on', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L834): Operation `moved_before`: No observation or step reaches the public operation 'moved_before', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L868): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L933): Operation `parent_at`: No observation or step reaches the public operation 'parent_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L943): Operation `lines_moved_under`: No observation or step reaches the public operation 'lines_moved_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1086): Operation `value_to_edit`: No observation or step reaches the public operation 'value_to_edit', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1094): Operation `choices_of`: No observation or step reaches the public operation 'choices_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1099): Operation `is_editable`: No observation or step reaches the public operation 'is_editable', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1128): Operation `field_edited`: No observation or step reaches the public operation 'field_edited', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1163): Operation `linked`: No observation or step reaches the public operation 'linked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1170): Operation `unlinked`: No observation or step reaches the public operation 'unlinked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1252): Operation `read_in`: No observation or step reaches the public operation 'read_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1262): Operation `writes_link_to`: No observation or step reaches the public operation 'writes_link_to', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1328): Operation `described`: No observation or step reaches the public operation 'described', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1341): Operation `added`: No observation or step reaches the public operation 'added', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1351): Operation `child_saved`: No observation or step reaches the public operation 'child_saved', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1378): Operation `put_after`: No observation or step reaches the public operation 'put_after', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1500): Operation `names_left_written`: No observation or step reaches the public operation 'names_left_written', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2038): Operation `for_chat`: No observation or step reaches the public operation 'for_chat', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2062): Operation `as_answered`: No observation or step reaches the public operation 'as_answered', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:233](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L233)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:234](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L234)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:235](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L235)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L72): OoadClass `NodeNotReplayable`: No test names the exception 'NodeNotReplayable', so no test sees it raised: add a test that breaks its invariant and expects it.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L309): OoadClass `NodeFileOutsideProject`: No test names the exception 'NodeFileOutsideProject', so no test sees it raised: add a test that breaks its invariant and expects it.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L342): OoadClass `NodeGoneFromFile`: No test names the exception 'NodeGoneFromFile', so no test sees it raised: add a test that breaks its invariant and expects it.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L351): OoadClass `NodeNotHeldAtPath`: No test names the exception 'NodeNotHeldAtPath', so no test sees it raised: add a test that breaks its invariant and expects it.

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

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 25

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L367): Operation `answered_at`: Operation 'answered_at': no use the graph can see, but 46 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L507): Property `id_held_at_path`: Property 'id_held_at_path': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L591): Property `formats_active`: Property 'formats_active': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L704): Operation `held_on`: Operation 'held_on': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L834): Operation `moved_before`: Operation 'moved_before': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L850): Operation `moved_after`: Operation 'moved_after': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L868): Operation `moved_under`: Operation 'moved_under': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L933): Operation `parent_at`: Operation 'parent_at': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1086): Operation `value_to_edit`: Operation 'value_to_edit': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1094): Operation `choices_of`: Operation 'choices_of': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1099): Operation `is_editable`: Operation 'is_editable': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1120): Property `file_named_by_tools`: Property 'file_named_by_tools': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1128): Operation `field_edited`: Operation 'field_edited': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1151): Property `linked_relations`: Property 'linked_relations': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1163): Operation `linked`: Operation 'linked': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1170): Operation `unlinked`: Operation 'unlinked': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1175): Operation `relinked`: Operation 'relinked': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1262): Operation `writes_link_to`: Operation 'writes_link_to': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1328): Operation `described`: Operation 'described': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1341): Operation `added`: Operation 'added': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1378): Operation `put_after`: Operation 'put_after': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1500): Operation `names_left_written`: Operation 'names_left_written': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1811): Operation `_on_for_its_own_fidelity`: Operation '_on_for_its_own_fidelity': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2032): Property `told_with_answer`: Property 'told_with_answer': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2038): Operation `for_chat`: Operation 'for_chat': no use the graph can see, but 105 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L397): OoadClass `PersistentNode`: Class 'PersistentNode' exposes 90 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 13

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L127): Operation `_checked_before_logging`: Operation '_checked_before_logging' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L149): Operation `_checked_after_hand_edit`: Operation '_checked_after_hand_edit' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L297): Operation `__init__`: Operation '__init__' takes 7 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L332): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L695): Operation `_held_now`: Operation '_held_now' takes 6 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L714): Operation `_refused_before_waiting`: Operation '_refused_before_waiting' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L734): Operation `_held_at`: Operation '_held_at' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1200): Operation `_span_rendered`: Operation '_span_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1341): Operation `added`: Operation 'added' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1509): Operation `removal_replayed_in`: Operation 'removal_replayed_in' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1538): Operation `written_where_left_in`: Operation 'written_where_left_in' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1593): Operation `removed_from_card`: Operation 'removed_from_card' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2435): Operation `_made_in_own_format`: Operation '_made_in_own_format' takes 4 parameters (maximum 3, excluding self).

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L217): OoadClass `PersistentNode`: Module function '_noted' (line 217) is only used from 'PersistentNode'. Move it onto 'PersistentNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L224): OoadClass `PersistentNode`: Module function '_place_said' (line 224) is only used from 'PersistentNode'. Move it onto 'PersistentNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L240): OoadClass `PersistentNode`: Module function '_held_in' (line 240) is only used from 'PersistentNode'. Move it onto 'PersistentNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L248): OoadClass `PersistentNode`: Module function '_written_in' (line 248) is only used from 'PersistentNode'. Move it onto 'PersistentNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L376): OoadClass `PersistentNode`: Module function '_read_off_graph_node' (line 376) is only used from 'PersistentNode'. Move it onto 'PersistentNode' as a method.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 13

- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L232): Parameter `value`: Parameter 'value' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L753): Parameter `in_graph`: Parameter 'in_graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L794): Parameter `adapter`: Parameter 'adapter' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1137): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1278): Parameter `adapter`: Parameter 'adapter' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1500): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1509): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1530): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1538): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1563): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1572): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L1593): Parameter `graph`: Parameter 'graph' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/persistent_node.py](C:\dev\abd-cdd-graph-fixes\harness\graph\persistent_node.py#L2526): Parameter `hint`: Parameter 'hint' needs a domain-specific type, not a generic container.
