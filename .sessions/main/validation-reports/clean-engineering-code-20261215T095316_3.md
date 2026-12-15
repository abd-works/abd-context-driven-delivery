# Graph rule validation

**Generated:** 2026-12-15 09:53:16 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T095316_3\graph.json`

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

**Total graph violations:** 31
**Rules with graph hits:** 4
**Candidates for the judge to read:** 58. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L84): Operation `held_by`: Operation 'held_by' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L91): Operation `refused`: Operation 'refused' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L82): Operation `held_by`: Operation 'held_by' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L94): Operation `taken`: Operation 'taken' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L116): Operation `refused`: Operation 'refused' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L128): Operation `refused_as_second`: Operation 'refused_as_second' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L140): Operation `_types`: Operation '_types' reaches into a collaborator's private state.

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L91): Operation `refused`: Operation 'BlockLinks.refused' hands its parameter 'node' on unchanged to 3 other classes: BlockLinks.refused, WrittenLinks.target_of, ScreenLinks._leads_to, WrittenLinks._leads_to, WrittenLinks._types. Read which object should hold the node, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L132): Operation `refused_for`: Operation 'AssociatedEntities.refused_for' hands its parameter 'target' on unchanged to 3 other classes: AssociatedEntities.refused_for, BlockLinks.refused_for, AssociatedEntities.refused_in, entered_only_by_root. Read which object should hold the target, so the operations below it read it there.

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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L140): Operation `changed_on`: Function 'changed_on' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L44): OoadClass `BlockLinks`: Class 'BlockLinks' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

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

**Candidates for the judge to read:** 34

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L71): Operation `handed`: No observation or step reaches the public operation 'handed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L76): Operation `taken_by`: No observation or step reaches the public operation 'taken_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L80): Operation `linked`: No observation or step reaches the public operation 'linked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L84): Operation `held_by`: No observation or step reaches the public operation 'held_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L87): Operation `name_of`: No observation or step reaches the public operation 'name_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L91): Operation `refused`: No observation or step reaches the public operation 'refused', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L95): Operation `refused_for`: No observation or step reaches the public operation 'refused_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L99): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L110): Operation `entered_only_by_root`: No observation or step reaches the public operation 'entered_only_by_root', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L132): Operation `refused_for`: No observation or step reaches the public operation 'refused_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L137): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L190): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L207): Operation `handed`: No observation or step reaches the public operation 'handed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L275): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L285): Operation `name_of`: No observation or step reaches the public operation 'name_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L289): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L82): Operation `held_by`: No observation or step reaches the public operation 'held_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L86): Operation `written_in`: No observation or step reaches the public operation 'written_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L90): Operation `write_in`: No observation or step reaches the public operation 'write_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L94): Operation `taken`: No observation or step reaches the public operation 'taken', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L100): Operation `leads_to_one`: No observation or step reaches the public operation 'leads_to_one', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L104): Operation `named_by`: No observation or step reaches the public operation 'named_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L108): Operation `target_of`: No observation or step reaches the public operation 'target_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L112): Operation `text_of`: No observation or step reaches the public operation 'text_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L116): Operation `refused`: No observation or step reaches the public operation 'refused', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L128): Operation `refused_as_second`: No observation or step reaches the public operation 'refused_as_second', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L168): Operation `links_relinked`: No observation or step reaches the public operation 'links_relinked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L192): Operation `from_arguments`: No observation or step reaches the public operation 'from_arguments', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L197): Operation `checked`: No observation or step reaches the public operation 'checked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L213): Operation `made_on`: No observation or step reaches the public operation 'made_on', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L221): Operation `is_made_on`: No observation or step reaches the public operation 'is_made_on', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L227): Operation `write_in`: No observation or step reaches the public operation 'write_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L231): Operation `is_written_in`: No observation or step reaches the public operation 'is_written_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L235): Operation `taken`: No observation or step reaches the public operation 'taken', directly or through an operation it invokes: add a test that invokes it.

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

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L227): Operation `write_in`: Operation 'write_in': no use the graph can see, but 72 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L231): Operation `is_written_in`: Operation 'is_written_in': no use the graph can see, but 72 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L235): Operation `taken`: Operation 'taken': no use the graph can see, but 72 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L44): OoadClass `BlockLinks`: Class 'BlockLinks' exposes 12 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L71): OoadClass `WrittenLinks`: Class 'WrittenLinks' exposes 10 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L65): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L185): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L100): Operation `leads_to_one`: Operation 'leads_to_one': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L104): Operation `named_by`: Operation 'named_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L128): Operation `refused_as_second`: Operation 'refused_as_second': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L213): Operation `made_on`: Operation 'made_on': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L221): Operation `is_made_on`: Operation 'is_made_on': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L105): OoadClass `TakenObjects`: Module function '_called' (line 105) is only used from 'TakenObjects'. Move it onto 'TakenObjects' as a method.

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L44): OoadClass `BlockLinks`: Class 'BlockLinks' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L122): OoadClass `AssociatedEntities`: Class 'AssociatedEntities' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L161): OoadClass `AnsweredRoot`: Class 'AnsweredRoot' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L195): OoadClass `TakenObjects`: Class 'TakenObjects' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 27

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L51): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L55): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L59): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L64): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L71): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L76): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L105): Parameter `parameter`: Parameter 'parameter' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L129): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L140): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L165): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L172): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L199): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L207): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L210): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L213): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L225): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L225): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L240): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L240): Parameter `parameter`: Parameter 'parameter' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L240): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L252): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L252): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L259): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L86): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L90): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L227): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/node_links.py](C:\dev\abd-context-driven-delivery\harness\graph\node_links.py#L231): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
