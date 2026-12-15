# Graph rule validation

**Generated:** 2026-12-15 08:40:16 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T083954\graph.json`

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

**Total graph violations:** 62
**Rules with graph hits:** 14
**Candidates for the judge to read:** 107. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 106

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

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L86): Operation `held_by`: Operation 'held_by' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L93): Operation `refused`: Operation 'refused' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L312): Operation `from_graph_node`: Operation 'from_graph_node' reaches into a collaborator's private state.

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L129): Operation `refused_for`: Operation 'AssociatedEntities.refused_for' hands its parameter 'target' on unchanged to 3 other classes: AssociatedEntities.refused_for, BlockLinks.refused_for, AssociatedEntities.refused_in, entered_only_by_root. Read which object should hold the target, so the operations below it read it there.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L597): Operation `moved_under`: Operation 'moved_under' is 25 statements (max 20).

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L210): Operation `moved_to_file`: Operation 'moved_to_file' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L307): Operation `loads_type`: Operation 'loads_type' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L320): Operation `kind_written_by`: Operation 'kind_written_by' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1083): Operation `replayed_at`: Operation 'replayed_at' is a classmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L761): Operation `span_edited`: Operation 'span_edited' nests control flow 5 levels deep (max 3).

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L182): Operation `part_at`: Operation 'part_at' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1083): Operation `replayed_at`: Operation 'replayed_at' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.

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

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' has a descriptive comment; use invariants only.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L296): Operation `__init__`: Operation '__init__' has a descriptive comment.

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L137): Operation `changed_on`: Function 'changed_on' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L212): Operation `changed_on`: Function 'changed_on' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L359): Operation `_link_edited`: Function '_link_edited' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L470): Property `_identity_properties`: Property '_identity_properties' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L736): Operation `_peers_renamed`: Function '_peers_renamed' has 19 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L761): Operation `span_edited`: Function 'span_edited' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L863): Operation `_member_edit_taken`: Function '_member_edit_taken' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1106): Operation `identity_set`: Function 'identity_set' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L212): Operation `changed_on`: Function 'changed_on' has a readability score of 21 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' has a total complexity of 313 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' has 77 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L43): OoadClass `BlockLinks`: Class 'BlockLinks' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L129): OoadClass `DomainNode`: Class 'DomainNode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1161): OoadClass `DomainEvent`: Class 'DomainEvent' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L30): OoadClass `ClassInCode`: Class 'ClassInCode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L89): OoadClass `ClassRenamedInCode`: Class 'ClassRenamedInCode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' has 15 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' has 106 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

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

**Candidates for the judge to read:** 48

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L73): Operation `handed`: No observation or step reaches the public operation 'handed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L78): Operation `taken_by`: No observation or step reaches the public operation 'taken_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L82): Operation `linked`: No observation or step reaches the public operation 'linked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L86): Operation `held_by`: No observation or step reaches the public operation 'held_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L89): Operation `name_of`: No observation or step reaches the public operation 'name_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L93): Operation `refused`: No observation or step reaches the public operation 'refused', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L97): Operation `refused_for`: No observation or step reaches the public operation 'refused_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L101): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L107): Operation `entered_only_by_root`: No observation or step reaches the public operation 'entered_only_by_root', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L129): Operation `refused_for`: No observation or step reaches the public operation 'refused_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L134): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L184): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L206): Operation `handed`: No observation or step reaches the public operation 'handed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L245): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L255): Operation `name_of`: No observation or step reaches the public operation 'name_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L259): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L182): Operation `part_at`: No observation or step reaches the public operation 'part_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L198): Operation `move_checked`: No observation or step reaches the public operation 'move_checked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L203): Operation `parent_at`: No observation or step reaches the public operation 'parent_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L210): Operation `moved_to_file`: No observation or step reaches the public operation 'moved_to_file', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L234): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L307): Operation `loads_type`: No observation or step reaches the public operation 'loads_type', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L320): Operation `kind_written_by`: No observation or step reaches the public operation 'kind_written_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L325): Operation `span_lines`: No observation or step reaches the public operation 'span_lines', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L340): Operation `span_render`: No observation or step reaches the public operation 'span_render', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L348): Operation `described`: No observation or step reaches the public operation 'described', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L503): Operation `removed`: No observation or step reaches the public operation 'removed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L550): Operation `written_everywhere`: No observation or step reaches the public operation 'written_everywhere', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L589): Operation `moved_before`: No observation or step reaches the public operation 'moved_before', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L597): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L655): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L697): Operation `renamed_on_own_lines`: No observation or step reaches the public operation 'renamed_on_own_lines', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L725): Operation `references_renamed`: No observation or step reaches the public operation 'references_renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L781): Operation `span_holds_edit`: No observation or step reaches the public operation 'span_holds_edit', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L837): Operation `span_taken`: No observation or step reaches the public operation 'span_taken', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L884): Operation `rendered_at`: No observation or step reaches the public operation 'rendered_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1024): Operation `take_words_from`: No observation or step reaches the public operation 'take_words_from', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1083): Operation `replayed_at`: No observation or step reaches the public operation 'replayed_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1231): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L58): Operation `written`: No observation or step reaches the public operation 'written', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L174): Operation `made_on`: No observation or step reaches the public operation 'made_on', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L26): Operation `from_file`: No observation or step reaches the public operation 'from_file', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L30): Operation `naming`: No observation or step reaches the public operation 'naming', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L34): Operation `reading`: No observation or step reaches the public operation 'reading', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L65): Operation `naming`: No observation or step reaches the public operation 'naming', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L69): Operation `reading`: No observation or step reaches the public operation 'reading', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/described_block.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\described_block.py#L43): Operation `renamed`: No observation or step reaches the public operation 'renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/described_block.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\described_block.py#L55): Operation `removed`: No observation or step reaches the public operation 'removed', directly or through an operation it invokes: add a test that invokes it.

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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/service_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\service_edits_spec.py#L333): Context `that TypeScript declares`: Context 'that TypeScript declares' reads like code, not plain English.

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

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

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

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_edits_spec.py#L288): Observation `should refuse a move onto a context that holds one of that name, and write nothing`: Observation 'should refuse a move onto a context that holds one of that name, and write nothing' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_edits_spec.py#L296): Observation `should change only the second's line once the second is renamed or removed`: Observation "should change only the second's line once the second is renamed or removed" has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_edits_spec.py#L301): Observation `should number the anchor of the second once a rename or an add gives two one name`: Observation 'should number the anchor of the second once a rename or an add gives two one name' has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_edits_spec.py#L306): Observation `should leave the knowledge graph holding what a read of every file gives, each aggregate a node of its own`: Observation 'should leave the knowledge graph holding what a read of every file gives, each aggregate a node of its own' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_edits_spec.py#L325): Observation `should hold each under its own aggregate, with its own members`: Observation 'should hold each under its own aggregate, with its own members' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_edits_spec.py#L335): Observation `should leave the knowledge graph holding what a read of the document gives once an edit shares the name or leaves it to one`: Observation 'should leave the knowledge graph holding what a read of the document gives once an edit shares the name or leaves it to one' has 2 expects; use one outcome per it.

### `layer-isolation`

Rule text: [bdd/bdd.md:351](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L351)

### `context-sharing`

Rule text: [bdd/bdd.md:352](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L352)

### `oo-api-design`

Rule text: [bdd/bdd.md:353](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L353)

### `honors-documented-surface-contracts`

Rule text: [bdd/bdd.md:354](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L354)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:177](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L177)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:188](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `one-server-per-file`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `budget-never-raised`

Rule text: [tdd/tdd.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L211)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L215)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L223)

### `act-follows-the-realization`

Rule text: [tdd/tdd.md:247](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L247)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1212): Parameter `payload`: Parameter 'payload' is vague. Use a domain-specific name.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1212): Operation `set_payload`: Parameter 'payload' in 'set_payload' is vague.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 25

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L86): Operation `held_by`: Operation 'held_by': no use the graph can see, but 8 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L93): Operation `refused`: Operation 'refused': no use the graph can see, but 8 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L113): Operation `_is_written_in`: Operation '_is_written_in': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L119): Operation `_line_of`: Operation '_line_of': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L182): Operation `part_at`: Operation 'part_at': no use the graph can see, but 50 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L203): Operation `parent_at`: Operation 'parent_at': no use the graph can see, but 50 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L210): Operation `moved_to_file`: Operation 'moved_to_file': no use the graph can see, but 50 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L307): Operation `loads_type`: Operation 'loads_type': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L320): Operation `kind_written_by`: Operation 'kind_written_by': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L325): Operation `span_lines`: Operation 'span_lines': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L340): Operation `span_render`: Operation 'span_render': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L348): Operation `described`: Operation 'described': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L359): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L545): Property `told_with_answer`: Property 'told_with_answer': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L550): Operation `written_everywhere`: Operation 'written_everywhere': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L589): Operation `moved_before`: Operation 'moved_before': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L725): Operation `references_renamed`: Operation 'references_renamed': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L781): Operation `span_holds_edit`: Operation 'span_holds_edit': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L837): Operation `span_taken`: Operation 'span_taken': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L884): Operation `rendered_at`: Operation 'rendered_at': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L926): Property `takes_new_member`: Property 'takes_new_member': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1024): Operation `take_words_from`: Operation 'take_words_from': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1083): Operation `replayed_at`: Operation 'replayed_at': no use the graph can see, but 76 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1246): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 51 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1287): Property `told_with_answer`: Property 'told_with_answer': no use the graph can see, but 51 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L43): OoadClass `BlockLinks`: Class 'BlockLinks' exposes 12 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L129): OoadClass `DomainNode`: Class 'DomainNode' exposes 10 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' exposes 30 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L151): Operation `edited_with_code`: Operation 'edited_with_code' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L382): Operation `_checked_to_leave_one`: Operation '_checked_to_leave_one' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L799): Operation `_span_rendered`: Operation '_span_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L810): Operation `_own_edit_rendered`: Operation '_own_edit_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1260): Operation `event_edited`: Operation 'event_edited' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/code_members.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\code_members.py#L41): Operation `written_over`: Operation 'written_over' takes 4 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 6

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L666): Operation `member_of`: Operation 'member_of': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L789): Operation `reference_renamed`: Operation 'reference_renamed': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L967): Operation `from_stereotypes`: Operation 'from_stereotypes': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1260): Operation `event_edited`: Operation 'event_edited': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1305): Operation `emitted_by`: Operation 'emitted_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1310): Operation `map_entry`: Operation 'map_entry': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L68): OoadClass `DomainNode`: Module function '_files_declaring' (line 68) is only used from 'DomainNode'. Move it onto 'DomainNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1325): OoadClass `DomainClass`: Module function '_card_of' (line 1325) is only used from 'DomainClass'. Move it onto 'DomainClass' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1330): OoadClass `DomainEvent`: Module function '_heading_link' (line 1330) is only used from 'DomainEvent'. Move it onto 'DomainEvent' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L227): OoadClass `ClassLinkedInCode`: Module function '_parameters_of' (line 227) is only used from 'ClassLinkedInCode'. Move it onto 'ClassLinkedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L231): OoadClass `ClassLinkedInCode`: Module function '_places_before' (line 231) is only used from 'ClassLinkedInCode'. Move it onto 'ClassLinkedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L238): OoadClass `ClassRemovedInCode`: Module function '_needs' (line 238) is only used from 'ClassRemovedInCode'. Move it onto 'ClassRemovedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L74): OoadClass `PythonNamesUsed`: Module function '_names_in' (line 74) is only used from 'PythonNamesUsed'. Move it onto 'PythonNamesUsed' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 6

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' looks up a 'BlockLinks' by name (in _link_edited, class statements). Read whether 'DomainClass' should hold the BlockLinks it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L267): OoadClass `DomainClass`: Class 'DomainClass' builds a 'ClassRenamedInCode' on each call (in _renamed_with_code), from strings or dicts. Read whether 'DomainClass' should own it: a part it builds once and keeps (composition), or a ClassRenamedInCode handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1161): OoadClass `DomainEvent`: Class 'DomainEvent' builds a 'ClassRenamedInCode' on each call (in rename), from strings or dicts. Read whether 'DomainEvent' should own it: a part it builds once and keeps (composition), or a ClassRenamedInCode handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1161): OoadClass `DomainEvent`: Class 'DomainEvent' looks up a 'DomainClass' by name (in set_payload). Read whether 'DomainEvent' should hold the DomainClass it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1161): OoadClass `DomainEvent`: Class 'DomainEvent' builds a 'EventName' on each call (in rename), from strings or dicts. Read whether 'DomainEvent' should own it: a part it builds once and keeps (composition), or a EventName handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L155): OoadClass `ClassLinkedInCode`: Class 'ClassLinkedInCode' looks up a 'ClassNamesUsed' by name (in _refused_while_used). Read whether 'ClassLinkedInCode' should hold the ClassNamesUsed it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L43): OoadClass `BlockLinks`: Class 'BlockLinks' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L119): OoadClass `AssociatedEntities`: Class 'AssociatedEntities' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 24

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L53): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L57): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L61): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L66): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L73): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L78): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L126): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L137): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L159): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L166): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L198): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L206): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L209): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L212): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L229): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L399): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L761): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L781): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L799): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L810): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L837): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L863): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L884): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L906): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
