# Graph rule validation

**Generated:** 2026-12-14 02:49:58 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261214T024958\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/agents`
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
- `story_tests/move-work-forward-on-session-board`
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

**Total graph violations:** 16
**Rules with graph hits:** 8
**Candidates for the judge to read:** 36. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 40

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L151): Operation `refresh_begins`: Operation 'StoriesReading.refresh_begins' hands its parameter 'files' on unchanged to 2 other classes: StoriesReading.refresh_begins, StoriesReadAgain.examples_placed_apart, PracticeLoading.from_root. Read which object should hold the files, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L175): Operation `_parts_held_elsewhere`: Operation 'StoriesReading._parts_held_elsewhere' hands its parameter 'epic' on unchanged to 2 other classes: StoriesReading._parts_held_elsewhere, GraphEdges.direct_children, EdgeIndex.direct_children. Read which object should hold the epic, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L782): Operation `_links_step`: Operation 'StoryLinks._links_step' hands its parameter 'step' on unchanged to 3 other classes: StoryLinks._links_step, RelinkedSteps.links_code_of, RelinkedSteps._reached_by, GraphEdges.from_parent, EdgeIndex.from_parent. Read which object should hold the step, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L953): Operation `_link_example`: Operation 'StoryLinks._link_example' hands its parameter 'example' on unchanged to 2 other classes: StoryLinks._link_example, GraphEdges.group, GraphEdges.record, EdgeIndex.record, EdgeIndex._added. Read which object should hold the example, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L972): Operation `_module_of`: Operation 'StoryLinks._module_of' hands its parameter 'operation' on unchanged to 2 other classes: StoryLinks._module_of, GraphEdges.direct_parent, EdgeIndex.direct_parent, EdgeIndex.direct_edge. Read which object should hold the operation, so the operations below it read it there.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:394](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L424): Operation `read_working_copy`: Operation 'read_working_copy' is 37 statements (max 20).

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:395](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L187): Operation `read_on_demand`: Operations 'cdd_guidance/practices/stories/model/graph_reading.py: StoriesReading.read_on_demand', 'harness/graph/graph_practices.py: GraphPractices.load_on_demand', 'harness/graph/practice_reading.py: PracticeReading.read_on_demand' name one concept, 'on_demand', with the verbs load, read. Read whether they do the same kind of work; if they do, use one verb.

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:405](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L405)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:407](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L407)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:408](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:412](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L412)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' has a descriptive comment; use invariants only.

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:419](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L419)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L287): Operation `read_with`: Function 'read_with' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L316): Operation `_draws_the_map_held`: Function '_draws_the_map_held' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L409): Operation `candidate_files`: Function 'candidate_files' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L424): Operation `read_working_copy`: Function 'read_working_copy' has 16 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L502): Operation `fidelities_shown`: Function 'fidelities_shown' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L706): Operation `_script_files`: Function '_script_files' has 15 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L953): Operation `_link_example`: Function '_link_example' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:420](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L420)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:421](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L421)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' has a total complexity of 284 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' has 59 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' has 49 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L742): OoadClass `StoryLinks`: Class 'StoryLinks' has 15 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' has 162 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L742): OoadClass `StoryLinks`: Class 'StoryLinks' has 58 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:430](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L430)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:431](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:227](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L227)

**Candidates for the judge to read:** 13

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L114): Operation `parts_as_read`: No observation or step reaches the public operation 'parts_as_read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L151): Operation `refresh_begins`: No observation or step reaches the public operation 'refresh_begins', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L187): Operation `read_on_demand`: No observation or step reaches the public operation 'read_on_demand', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L192): Operation `steps`: No observation or step reaches the public operation 'steps', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L197): Operation `is_used_from_elsewhere`: No observation or step reaches the public operation 'is_used_from_elsewhere', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L202): Operation `lines_moved`: No observation or step reaches the public operation 'lines_moved', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L282): Operation `reads_whole_for`: No observation or step reaches the public operation 'reads_whole_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L287): Operation `read_with`: No observation or step reaches the public operation 'read_with', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L383): Operation `may_read`: No observation or step reaches the public operation 'may_read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L391): Operation `keeps_hand_edits_of`: No observation or step reaches the public operation 'keeps_hand_edits_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L424): Operation `read_working_copy`: No observation or step reaches the public operation 'read_working_copy', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L593): Operation `changes_kept`: No observation or step reaches the public operation 'changes_kept', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L770): Operation `link`: No observation or step reaches the public operation 'link', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L228)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L229)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L230)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 9

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L114): Operation `parts_as_read`: Operation 'parts_as_read': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L151): Operation `refresh_begins`: Operation 'refresh_begins': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L187): Operation `read_on_demand`: Operation 'read_on_demand': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L197): Operation `is_used_from_elsewhere`: Operation 'is_used_from_elsewhere': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L202): Operation `lines_moved`: Operation 'lines_moved': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L282): Operation `reads_whole_for`: Operation 'reads_whole_for': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L287): Operation `read_with`: Operation 'read_with': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L391): Operation `keeps_hand_edits_of`: Operation 'keeps_hand_edits_of': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L593): Operation `changes_kept`: Operation 'changes_kept': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' exposes 16 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L749): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L721): OoadClass `StoryLinks`: Module function '_code_text' (line 721) is only used from 'StoryLinks'. Move it onto 'StoryLinks' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' looks up a 'Edge' by name (in _link_background_givens). Read whether 'StoriesReading' should hold the Edge it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' builds a 'Format' on each call (in fidelities_shown), from strings or dicts. Read whether 'StoriesReading' should own it: a part it builds once and keeps (composition), or a Format handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' looks up a 'Node' by name (in _draws_the_map_held, _give_back_facts_of_story_files, _parts_held_elsewhere, _realizations_of, _record_read_fidelities, _story_map_nodes_at, _warn_of_old_path_folders, fidelities_shown, headings_of, is_used_from_elsewhere, lines_moved, refresh_begins, steps). Read whether 'StoriesReading' should hold the Node it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L89): OoadClass `StoriesReading`: Class 'StoriesReading' looks up a 'ThinSlice' by name (in _read_increments). Read whether 'StoriesReading' should hold the ThinSlice it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L742): OoadClass `StoryLinks`: Class 'StoryLinks' looks up a 'Edge' by name (in _link_example). Read whether 'StoryLinks' should hold the Edge it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/graph_reading.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\graph_reading.py#L405): Parameter `on_file`: Parameter 'on_file' is missing a type annotation.
