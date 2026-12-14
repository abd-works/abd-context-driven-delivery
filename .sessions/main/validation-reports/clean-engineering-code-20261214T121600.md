# Graph rule validation

**Generated:** 2026-12-14 12:16:00 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261214T121600\graph.json`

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

**Total graph violations:** 20
**Rules with graph hits:** 8
**Candidates for the judge to read:** 68. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L927): Operation `_parsed`: Operation 'SavedGraphFile._parsed' hands its parameter 'data' on unchanged to 2 other classes: SavedGraphFile._parsed, JsonPartsRead.of_bytes, _decoded. Read which object should hold the data, so the operations below it read it there.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:394](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:395](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1228): Operation `_grouped`: Operation '_grouped' is a staticmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L810): Operation `_let_go`: Operation '_let_go' nests control flow 4 levels deep (max 3).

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

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:419](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L419)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L597): Operation `scope_name`: Function 'scope_name' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L645): Operation `survey`: Function 'survey' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L711): Operation `kept_nodes`: Function 'kept_nodes' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L746): Operation `folders_beside`: Function 'folders_beside' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1124): Operation `between`: Function 'between' has 14 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1147): Operation `from_record`: Function 'from_record' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:420](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L420)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:421](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L421)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L266): OoadClass `SavedPractice`: Class 'SavedPractice' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1088): OoadClass `PracticeChanges`: Class 'PracticeChanges' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' has 19 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' has 20 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' has 53 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' has 51 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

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

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L229): Operation `is_in`: No observation or step reaches the public operation 'is_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L316): Operation `root_in`: No observation or step reaches the public operation 'root_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L320): Operation `held_under`: No observation or step reaches the public operation 'held_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L333): Operation `outside`: No observation or step reaches the public operation 'outside', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1043): Operation `copied_at`: No observation or step reaches the public operation 'copied_at', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L228)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L229)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L230)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L927): Operation `_parsed`: Parameter 'data' in '_parsed' is vague.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L927): Parameter `data`: Parameter 'data' is vague. Use a domain-specific name.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 14

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L147): Operation `node`: Operation 'node': no use the graph can see, but 23 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L149): Operation `edge`: Operation 'edge': no use the graph can see, but 23 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L151): Operation `violation`: Operation 'violation': no use the graph can see, but 23 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L218): Property `location`: Property 'location': no use the graph can see, but 167 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L229): Operation `is_in`: Operation 'is_in': no use the graph can see, but 167 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L316): Operation `root_in`: Operation 'root_in': no use the graph can see, but 178 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L333): Operation `outside`: Operation 'outside': no use the graph can see, but 178 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L360): Property `violated`: Property 'violated': no use the graph can see, but 178 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L387): Property `record`: Property 'record': no use the graph can see, but 178 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L425): Operation `at_log_position`: Operation 'at_log_position': no use the graph can see, but 218 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L429): Operation `with_manifest`: Operation 'with_manifest': no use the graph can see, but 218 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1076): Operation `kept_for`: Operation 'kept_for': no use the graph can see, but 170 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1253): Operation `from_text`: Operation 'from_text': no use the graph can see, but 82 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1260): Property `text`: Property 'text': no use the graph can see, but 82 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' exposes 18 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L405): Operation `__init__`: Operation '__init__' takes 7 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 14

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L189): Operation `from_record`: Operation 'from_record': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L279): Operation `from_fields`: Operation 'from_fields': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L289): Operation `from_practice`: Operation 'from_practice': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L320): Operation `held_under`: Operation 'held_under': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L375): Operation `violations_changed_since`: Operation 'violations_changed_since': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L433): Operation `with_rendered`: Operation 'with_rendered': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L437): Operation `keeping_rendered`: Operation 'keeping_rendered': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L470): Operation `from_document`: Operation 'from_document': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L493): Operation `from_read`: Operation 'from_read': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L554): Operation `written_at`: Operation 'written_at': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L565): Operation `of_practices`: Operation 'of_practices': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L569): Operation `merged_over`: Operation 'merged_over': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L578): Operation `holds`: Operation 'holds': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L583): Operation `differences_from`: Operation 'differences_from': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L616): OoadClass `SavedGraph`: Module function '_overlays_named' (line 616) is only used from 'SavedGraph'. Move it onto 'SavedGraph' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1273): OoadClass `SavedFiles`: Module function '_on_demand' (line 1273) is only used from 'SavedFiles'. Move it onto 'SavedFiles' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 28

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L178): OoadClass `SavedJudgment`: Class 'SavedJudgment' looks up a 'Violation' by name (in from_record, violations). Read whether 'SavedJudgment' should hold the Violation it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L266): OoadClass `SavedPractice`: Class 'SavedPractice' looks up a 'Edge' by name (in _paths_by_id, edges, from_record, held_under, record). Read whether 'SavedPractice' should hold the Edge it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L266): OoadClass `SavedPractice`: Class 'SavedPractice' builds a 'Name' on each call (in _paths_by_id), from strings or dicts. Read whether 'SavedPractice' should own it: a part it builds once and keeps (composition), or a Name handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L266): OoadClass `SavedPractice`: Class 'SavedPractice' looks up a 'SavedNode' by name (in _paths_by_id, from_practice, from_record, nodes, outside, record, violated). Read whether 'SavedPractice' should hold the SavedNode it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L266): OoadClass `SavedPractice`: Class 'SavedPractice' looks up a 'Violation' by name (in from_record, violated, violations, violations_by_node). Read whether 'SavedPractice' should hold the Violation it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' looks up a 'GraphManifest' by name (in document, from_document, manifest). Read whether 'SavedGraph' should hold the GraphManifest it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' looks up a 'JsonPartsRead' by name (in from_file, from_read, from_text). Read whether 'SavedGraph' should hold the JsonPartsRead it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' builds a 'Name' on each call (in scope_name), from strings or dicts. Read whether 'SavedGraph' should own it: a part it builds once and keeps (composition), or a Name handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' looks up a 'SavedJudgment' by name (in document, from_document, judgment). Read whether 'SavedGraph' should hold the SavedJudgment it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' builds a 'SavedNode' on each call (in with_judgment), from strings or dicts. Read whether 'SavedGraph' should own it: a part it builds once and keeps (composition), or a SavedNode handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' looks up a 'SavedPractice' by name (in from_document, from_graph, from_violations, with_judgment). Read whether 'SavedGraph' should hold the SavedPractice it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' looks up a 'SavedStamps' by name (in document, from_document, keeping_rendered, rendered). Read whether 'SavedGraph' should hold the SavedStamps it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L397): OoadClass `SavedGraph`: Class 'SavedGraph' looks up a 'Violation' by name (in from_read, from_violations). Read whether 'SavedGraph' should hold the Violation it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L620): OoadClass `SavedFiles`: Class 'SavedFiles' looks up a 'Node' by name (in _written_besides_in_named, _written_in_files, keeps, kept_root_facts, reads, survey). Read whether 'SavedFiles' should hold the Node it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L766): OoadClass `SavedGraphRecords`: Class 'SavedGraphRecords' looks up a 'JsonPartsRead' by name (in restored_into). Read whether 'SavedGraphRecords' should hold the JsonPartsRead it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L766): OoadClass `SavedGraphRecords`: Class 'SavedGraphRecords' looks up a 'SavedGraph' by name (in restored_into). Read whether 'SavedGraphRecords' should hold the SavedGraph it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' builds a 'GraphFileWritten' on each call (in _hold), from strings or dicts. Read whether 'SavedGraphFile' should own it: a part it builds once and keeps (composition), or a GraphFileWritten handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' builds a 'GraphRebuilt' on each call (in _copied, _copied_to, kept_for), from strings or dicts. Read whether 'SavedGraphFile' should own it: a part it builds once and keeps (composition), or a GraphRebuilt handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' looks up a 'GraphRebuilt' by name (in _copied, _copied_to, _parsed, _restored, holding, kept_for, read, restored_into). Read whether 'SavedGraphFile' should hold the GraphRebuilt it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' looks up a 'JsonPartsRead' by name (in _parsed). Read whether 'SavedGraphFile' should hold the JsonPartsRead it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' looks up a 'SavedGraph' by name (in _hold, _holds_every_practice_kept, _merged, _parsed, _rooted, holding, kept_for, save). Read whether 'SavedGraphFile' should hold the SavedGraph it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L830): OoadClass `SavedGraphFile`: Class 'SavedGraphFile' looks up a 'SavedStamps' by name (in _rendered, _rendered_of_outdated, _rooted). Read whether 'SavedGraphFile' should hold the SavedStamps it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1088): OoadClass `PracticeChanges`: Class 'PracticeChanges' looks up a 'Edge' by name (in between, edges, from_record, record). Read whether 'PracticeChanges' should hold the Edge it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1088): OoadClass `PracticeChanges`: Class 'PracticeChanges' builds a 'RecordChanges' on each call (in between), from strings or dicts. Read whether 'PracticeChanges' should own it: a part it builds once and keeps (composition), or a RecordChanges handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1088): OoadClass `PracticeChanges`: Class 'PracticeChanges' looks up a 'RootFactsChange' by name (in between, from_record, record, root_facts). Read whether 'PracticeChanges' should hold the RootFactsChange it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1088): OoadClass `PracticeChanges`: Class 'PracticeChanges' looks up a 'Violation' by name (in from_record, violations_by_node). Read whether 'PracticeChanges' should hold the Violation it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1235): OoadClass `GraphChanges`: Class 'GraphChanges' looks up a 'JsonPartsRead' by name (in from_text). Read whether 'GraphChanges' should hold the JsonPartsRead it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1235): OoadClass `GraphChanges`: Class 'GraphChanges' looks up a 'PracticeChanges' by name (in _document, between, from_text, practices). Read whether 'GraphChanges' should hold the PracticeChanges it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L132): OoadClass `SavedRecordsTaker`: Class 'SavedRecordsTaker' acts on the data bag 'EdgeRecord', which holds the state but no behavior; put the behavior on the resource that owns the data.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L806): Parameter `_record`: Parameter '_record' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1186): Parameter `earlier`: Parameter 'earlier' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1186): Parameter `later`: Parameter 'later' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [harness/graph/saved_graph.py](C:\dev\abd-context-driven-delivery\harness\graph\saved_graph.py#L1201): Parameter `key`: Parameter 'key' needs a domain-specific type, not a generic container.
