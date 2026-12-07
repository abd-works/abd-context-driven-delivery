# Graph rule validation

**Generated:** 2026-12-07 07:46:38 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-model-20261207T074556\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/catalog`
- `cdd_guidance/practices`
- `demos/spider-man-shopping`
- `harness`
- `harness/files_app`
- `harness/graph`
- `sandbox/mm3e`
- `sandbox/space-battle`
- `space/kanban`
- `story_tests`
- `story_tests/author-story-maps`
- `story_tests/build-design-canvas-screens`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
- `test-area/pml-web`

## Summary

**Total graph violations:** 85
**Rules with graph hits:** 8
**Candidates for the judge to read:** 15. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**No graph rule ran on:** `cdd_guidance/practices/stories/model/.context/story-model.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 37

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `formats-share-identity`

Rule text: [clean_engineering/clean_engineering.md:21](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L21)

### `model-modules-follow-the-partition`

Rule text: [clean_engineering/clean_engineering.md:268](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L268)

### `class-not-property-instance-or-subtype`

Rule text: [clean_engineering/clean_engineering.md:269](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L269)

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:270](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L270)

### `gather-members-by-concept`

Rule text: [clean_engineering/clean_engineering.md:271](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:272](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:273](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L273)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L20): OoadClass `GraphRule`: Class 'GraphRule' looks up a 'NodeViolation' by name (in record, restore). Read whether 'GraphRule' should hold the NodeViolation it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L124): OoadClass `GraphRulesCollection`: Class 'GraphRulesCollection' builds a 'GraphRule' on each call (in from_node), from strings or dicts. Read whether 'GraphRulesCollection' should own it: a part it builds once and keeps (composition), or a GraphRule handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L124): OoadClass `GraphRulesCollection`: Class 'GraphRulesCollection' looks up a 'GraphRule' by name (in _kept, chosen, entries, failed_slugs, forget_found, from_node, record, restore, violations). Read whether 'GraphRulesCollection' should hold the GraphRule it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:274](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:275](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:276](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:277](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:278](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:282](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L282)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:283](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L283)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L1): Operation `run`: Operation 'run' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/edge.py](C:\dev\abd-cdd-graph-fixes\harness\graph\edge.py#L85): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/violation.py](C:\dev\abd-cdd-graph-fixes\harness\graph\violation.py#L261): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L134): Operation `from_node`: Operation 'GraphRulesCollection.from_node' hands its parameter 'node' on unchanged to 2 other classes: GraphRulesCollection.from_node, PracticeSchema.for_node, GraphOverlay.adds_rules_to. Read which object should hold the node, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L188): Operation `record`: Operation 'GraphRulesCollection.record' hands its parameter 'finding' on unchanged to 2 other classes: GraphRulesCollection.record, GraphRule.record, NodeViolation.at_node. Read which object should hold the finding, so the operations below it read it there. *(outside the paths this validate was given)*

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:285](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:286](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:287](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

### `state-change-returns-record-or-named-failure`

Rule text: [clean_engineering/clean_engineering.md:288](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `domain-exception-carries-context`

Rule text: [clean_engineering/clean_engineering.md:289](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:290](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

### `write-invariants`

Rule text: [clean_engineering/clean_engineering.md:294](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L294)

### `write-interactions`

Rule text: [clean_engineering/clean_engineering.md:295](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L295)

### `no-redundant-relationship-paths`

Rule text: [clean_engineering/clean_engineering.md:296](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L296)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:300](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L300)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:301](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L301)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:302](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/app/story-map/story-map-shown-edits.ts](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\app\story-map\story-map-shown-edits.ts#L71): Operation `movedAfter`: Operation 'movedAfter' nearly duplicates 'movedBefore' (cdd_guidance/practices/stories/app/story-map/story-map-shown-edits.ts): 84% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L111): Operation `CanvasMount`: Operation 'CanvasMount' nearly duplicates 'canvasMount' (cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/react/jsx-runtime.js](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view\react\jsx-runtime.js#L5): Operation `element`: Operation 'element' duplicates the body of 'element'. *(outside the paths this validate was given)*

### `one-canonical-model-document`

Rule text: [clean_engineering/clean_engineering.md:303](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:308](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L308)

**Graph violations:** 18

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L48): OoadClass `ScreenWalkUnavailable`: Class 'ScreenWalkUnavailable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphBuild (graph_build.py)`: Class 'GraphBuild (graph_build.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphPractices (graph_practices.py)`: Class 'GraphPractices (graph_practices.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphReads (graph_reads.py)`: Class 'GraphReads (graph_reads.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `LoadScope (load_scope.py)`: Class 'LoadScope (load_scope.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L303): OoadClass `NodeLines`: Class 'NodeLines': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L324): OoadClass `FileTexts`: Class 'FileTexts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L372): OoadClass `_EDGE_ORDER`: Class '_EDGE_ORDER': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L411): OoadClass `Call`: Class 'Call': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L640): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L653): OoadClass `Edges`: Class 'Edges': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L668): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/realization_documents.py](C:\dev\abd-cdd-graph-fixes\harness\graph\realization_documents.py#L19): OoadClass `RealizationDocuments`: Class 'RealizationDocuments': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:309](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L309)

**Graph violations:** 36

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L21): Operation `node_modules_with_esbuild`: Operation 'node_modules_with_esbuild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_explorer.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\canvas_explorer.py#L128): Operation `exists`: Operation 'exists': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_graph.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\canvas_graph.py#L101): Operation `facts_on_nodes`: Operation 'facts_on_nodes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L123): Operation `copy_files`: Operation 'copy_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L127): Operation `sources`: Operation 'sources': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L108): Operation `canvasMount`: Operation 'canvasMount': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_artboard.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_artboard.py#L141): Operation `of_map_file`: Operation 'of_map_file': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_artboard.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_artboard.py#L145): Operation `artboard`: Operation 'artboard': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_artboard.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_artboard.py#L150): Operation `fixtures_name`: Operation 'fixtures_name': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_screen.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\story_screen.py#L54): Operation `copy_files`: Operation 'copy_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_screen.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\story_screen.py#L58): Operation `sources`: Operation 'sources': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_screen.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\story_screen.py#L122): Operation `copy_files`: Operation 'copy_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_screen.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\story_screen.py#L127): Operation `sources`: Operation 'sources': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/explorer-filter.ts](C:\dev\abd-cdd-graph-fixes\harness\graph\app\explorer\explorer-filter.ts#L41): Property `offered`: Property 'offered': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/explorer-filter.ts](C:\dev\abd-cdd-graph-fixes\harness\graph\app\explorer\explorer-filter.ts#L76): Operation `apply`: Operation 'apply': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_manifest.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_manifest.py#L70): Property `record`: Property 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_manifest.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_manifest.py#L125): Operation `state_of`: Operation 'state_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_manifest.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_manifest.py#L313): Property `needs_rebuild`: Property 'needs_rebuild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/imported_modules.py](C:\dev\abd-cdd-graph-fixes\harness\graph\imported_modules.py#L31): Operation `of_files`: Operation 'of_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/minted_identities.py](C:\dev\abd-cdd-graph-fixes\harness\graph\minted_identities.py#L35): Operation `mint_identities`: Operation 'mint_identities': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/minted_identities.py](C:\dev\abd-cdd-graph-fixes\harness\graph\minted_identities.py#L42): Operation `mint_added_identities`: Operation 'mint_added_identities': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/minted_identities.py](C:\dev\abd-cdd-graph-fixes\harness\graph\minted_identities.py#L52): Operation `keeping_read_parts`: Operation 'keeping_read_parts': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_node_types.py](C:\dev\abd-cdd-graph-fixes\harness\graph\practice_node_types.py#L49): Operation `links`: Operation 'links': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_node_types.py](C:\dev\abd-cdd-graph-fixes\harness\graph\practice_node_types.py#L102): Operation `read_types`: Operation 'read_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_node_types.py](C:\dev\abd-cdd-graph-fixes\harness\graph\practice_node_types.py#L165): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_reading.py](C:\dev\abd-cdd-graph-fixes\harness\graph\practice_reading.py#L291): Operation `context_documents`: Operation 'context_documents': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_reading.py](C:\dev\abd-cdd-graph-fixes\harness\graph\practice_reading.py#L309): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_rule.py](C:\dev\abd-cdd-graph-fixes\harness\graph\practice_rule.py#L24): Operation `decided_values`: Operation 'decided_values': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/put_off_reads.py](C:\dev\abd-cdd-graph-fixes\harness\graph\put_off_reads.py#L31): Property `waiting`: Property 'waiting': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/put_off_reads.py](C:\dev\abd-cdd-graph-fixes\harness\graph\put_off_reads.py#L46): Operation `wait_until_read`: Operation 'wait_until_read': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/put_off_reads.py](C:\dev\abd-cdd-graph-fixes\harness\graph\put_off_reads.py#L50): Operation `stop`: Operation 'stop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/put_off_save.py](C:\dev\abd-cdd-graph-fixes\harness\graph\put_off_save.py#L35): Operation `wait_until_saved`: Operation 'wait_until_saved': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/realization_documents.py](C:\dev\abd-cdd-graph-fixes\harness\graph\realization_documents.py#L14): Operation `is_realization_document`: Operation 'is_realization_document': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/same_nodes.py](C:\dev\abd-cdd-graph-fixes\harness\graph\same_nodes.py#L40): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/same_nodes.py](C:\dev\abd-cdd-graph-fixes\harness\graph\same_nodes.py#L53): Property `left`: Property 'left': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/violation_correction.py](C:\dev\abd-cdd-graph-fixes\harness\graph\violation_correction.py#L82): Property `comment`: Property 'comment': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:310](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/graph-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-model.md#L392): Operation `node_data`: Operation 'node_data': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L299): Operation `written_lines`: Operation 'written_lines': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L174): Property `passing_slugs`: Property 'passing_slugs': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L188): Operation `record`: Operation 'record': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:311](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/edge.py](C:\dev\abd-cdd-graph-fixes\harness\graph\edge.py#L93): Operation `from_record`: Operation 'from_record': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/edge.py](C:\dev\abd-cdd-graph-fixes\harness\graph\edge.py#L97): Operation `keep_facts`: Operation 'keep_facts': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:312](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:313](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

### `declared-exception-raised-by-a-test`

Rule text: a graph rule, written in no practice document

**Graph violations:** 10

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/app/story-map/story-map-api.ts](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\app\story-map\story-map-api.ts#L57): OoadClass `ChangedSinceShown`: No test names the exception 'ChangedSinceShown', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L13): OoadClass `EsbuildNotInstalled`: No test names the exception 'EsbuildNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_explorer.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\canvas_explorer.py#L18): OoadClass `ExplorerTreeUnreadable`: No test names the exception 'ExplorerTreeUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L40): OoadClass `MountedViewsNotBuilt`: No test names the exception 'MountedViewsNotBuilt', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_files.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_files.py#L43): OoadClass `ContainerCssFailed`: No test names the exception 'ContainerCssFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L48): OoadClass `ScreenWalkUnavailable`: No test names the exception 'ScreenWalkUnavailable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas_graph.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\story_canvas_graph.py#L31): OoadClass `StoryMapNotOnGraph`: No test names the exception 'StoryMapNotOnGraph', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/drawio-viewer.ts](C:\dev\abd-cdd-graph-fixes\harness\files_app\app\drawio-viewer.ts#L11): OoadClass `DrawioViewerNotStarted`: No test names the exception 'DrawioViewerNotStarted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/file-explorer.ts](C:\dev\abd-cdd-graph-fixes\harness\files_app\app\file-explorer.ts#L8): OoadClass `FileNotThere`: No test names the exception 'FileNotThere', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/graph/graph-api.ts](C:\dev\abd-cdd-graph-fixes\harness\graph\app\graph\graph-api.ts#L7): OoadClass `GraphCallFailure`: No test names the exception 'GraphCallFailure', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:422](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L20): OoadClass `GraphRule`: Class 'GraphRule' has 3 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `operation-has-a-proving-test`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L38): Operation `check`: No observation or step reaches the public operation 'check', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L96): Operation `forget_found`: No observation or step reaches the public operation 'forget_found', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L188): Operation `record`: No observation or step reaches the public operation 'record', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/graph_rules_collection.py](C:\dev\abd-cdd-graph-fixes\harness\graph\graph_rules_collection.py#L195): Operation `forget_found`: No observation or step reaches the public operation 'forget_found', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:157](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L157)

**Graph violations:** 11

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names 'Stories' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names 'StepId' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/guidance', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/graph', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/agent_tools', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/markdown', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/annotations', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/whiteboard', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/drawio', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' card names the dependency 'harness/mcp', which its code does not import. *(outside the paths this validate was given)*

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:154](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L154)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L1): Parameter `apart`: Parameter 'apart' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L1): Parameter `overlays`: Parameter 'overlays' is missing a type annotation.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L1): Parameter `roots`: Parameter 'roots' is missing a type annotation.
