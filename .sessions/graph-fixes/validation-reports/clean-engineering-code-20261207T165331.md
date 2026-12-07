# Graph rule validation

**Generated:** 2026-12-07 16:53:49 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-code-20261207T165331\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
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

**Total graph violations:** 65
**Rules with graph hits:** 4
**No graph rule ran on:** `cdd_guidance/practices/stories/model/markdown/outline_node_lines.py`, `cdd_guidance/practices/stories/model/opened_story_map.py`, `cdd_guidance/practices/stories/model/moved_in_graph.py`, `cdd_guidance/practices/stories/model/markdown/thin_slice.py`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 41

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

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:274](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:392](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:393](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L393)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:282](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L282)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:395](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:286](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:287](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:398](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:300](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L300)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:301](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L301)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:403](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:302](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/app/story-map/story-map-shown-edits.ts](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\app\story-map\story-map-shown-edits.ts#L71): Operation `movedAfter`: Operation 'movedAfter' nearly duplicates 'movedBefore' (cdd_guidance/practices/stories/app/story-map/story-map-shown-edits.ts): 84% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L111): Operation `CanvasMount`: Operation 'CanvasMount' nearly duplicates 'canvasMount' (cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/react/jsx-runtime.js](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\mounted_view\react\jsx-runtime.js#L5): Operation `element`: Operation 'element' duplicates the body of 'element'. *(outside the paths this validate was given)*

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:405](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L405)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:406](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L406)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:409](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L409)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:410](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L410)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:290](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:412](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L412)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:417](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:418](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L418)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:419](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L419)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:420](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L420)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:421](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L421)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:422](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:423](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:424](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:425](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:426](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:427](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:428](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:429](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:190](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L190)

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:191](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L191)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:192](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L192)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:193](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L193)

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

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:194](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L194)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:308](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L308)

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L48): OoadClass `ScreenWalkUnavailable`: Class 'ScreenWalkUnavailable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphBuild (graph_build.py)`: Class 'GraphBuild (graph_build.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphPractices (graph_practices.py)`: Class 'GraphPractices (graph_practices.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphReads (graph_reads.py)`: Class 'GraphReads (graph_reads.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `LoadScope (load_scope.py)`: Class 'LoadScope (load_scope.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L371): OoadClass `_EDGE_ORDER`: Class '_EDGE_ORDER': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L410): OoadClass `Call`: Class 'Call': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L639): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L652): OoadClass `Edges`: Class 'Edges': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L667): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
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

## Judgment — `cdd_guidance/practices/stories/model/markdown/outline_node_lines.py`

Passes: every operation is short and does one job (the span, a rename of the heading, a description under it); the format's own patterns are reused from `map_reading`, not copied.

## Judgment — `cdd_guidance/practices/stories/model/opened_story_map.py`

Passes for the operations this change adds (`save_renamed`, `save_described`, `_slice_renamed`, `_nodes_written_on_own_lines`, `_save_on_own_lines`, `_draw_beside`, `_reads_back`): `_save_on_own_lines` orchestrates the node's line writes, the drawings beside, the graph change and the put-back, each through a named collaborator; a write refused because the file changed outside the edit is converted to the named `StoryMapChangedSinceShown`. The class stays the central saver of every kind of edit, which `edits-live-on-the-base-node` moves onto the nodes in card d18804959547 step 4.

## Judgment — `cdd_guidance/practices/stories/model/moved_in_graph.py`

Passes: `given_descriptions` sets the facts and rebuilds the tree, reusing `_read_here` and `_describe`.

## Judgment — `cdd_guidance/practices/stories/model/markdown/thin_slice.py`

Passes: `DeliveredLines.renamed` writes only the bullets naming the story, as its other edits do.

The graph read no node from the four files under `edited_only`, so no checked rule ran on them; the 65 graph hits are all in other files (rules of scope all) and are not part of this change.
