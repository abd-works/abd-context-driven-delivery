# Graph rule validation

**Generated:** 2026-12-04 09:09:24 UTC
**Project:** abd-cdd-every-view-reads-the-kno
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-every-view-reads-the-kno\.sessions\every-view-reads-the-knowledge-graph\.context\checked-graphs\clean-engineering-code-20261204T090727\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/context_setup`
- `cdd_guidance/diagnostics`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/agent_tools`
- `harness/annotations`
- `harness/apps`
- `harness/catalog_generator`
- `harness/chat`
- `harness/chat-ui`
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
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `scripts`
- `scripts/names_exist`
- `scripts/unit_guard`
- `space`
- `space/.context`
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
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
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

**Total graph violations:** 200
**Rules with graph hits:** 5
**Accepted violations left out:** 4. A person accepted them as they are, in `.context/violations-accepted.json`; do not report them again.
**AI rules in scope:** 40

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

Rule text: [clean_engineering/clean_engineering.md:256](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L256)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:266](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L266)

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:366](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L366)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:367](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L367)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:264](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L264)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:369](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L369)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:268](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L268)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:269](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L269)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:372](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L372)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:282](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L282)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:283](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L283)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:377](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L377)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

**Graph violations:** 14

- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/fact_files.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\lern_domain_driven\fact_files.py#L227): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/graph_overlay.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\lern_domain_driven\graph_overlay.py#L65): Operation `candidate_files`: Operation 'candidate_files' duplicates the body of 'candidate_files'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/graph_overlay.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\oss_portal_domain_driven\graph_overlay.py#L53): Operation `candidate_files`: Operation 'candidate_files' duplicates the body of 'candidate_files'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/practices/ddd/rules/oss_tier_rules.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\oss_portal_domain_driven\practices\ddd\rules\oss_tier_rules.py#L80): Operation `check`: Operation 'check' nearly duplicates 'check' (cdd_guidance/patterns/lern_domain_driven/practices/ddd/rules/lern_tier_rules.py): 71% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L136): Operation `web_path_literals`: Operation 'web_path_literals' nearly duplicates 'web_path_literals' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 76% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L205): Operation `_in_import`: Operation '_in_import' nearly duplicates '_in_import' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 73% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L211): Operation `_in_comment`: Operation '_in_comment' nearly duplicates '_in_comment' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 75% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L283): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/code_file.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\reading\code_file.py#L487): Operation `module_cause`: Operation 'module_cause' nearly duplicates 'module_value' (cdd_guidance/practices/clean_engineering/reading/code_file.py): 87% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/story_map.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\story_map.py#L326): Operation `__init__`: Operation '__init__' nearly duplicates '__init__' (cdd_guidance/practices/bdd/model/nodes.py): 71% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L111): Operation `CanvasMount`: Operation 'CanvasMount' nearly duplicates 'canvasMount' (cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/react/jsx-runtime.js](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\mounted_view\react\jsx-runtime.js#L5): Operation `element`: Operation 'element' duplicates the body of 'element'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\process\process.py#L137): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/release/run_worktree.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\release\run_worktree.py#L96): Operation `_removed_once_writable`: Operation '_removed_once_writable' nearly duplicates '_writable_then_retried' (cdd_guidance/actions/validate/report_files.py): 72% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:379](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L379)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:382](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L382)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:383](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L383)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:272](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:385](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L385)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:390](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L390)

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:391](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L391)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:392](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:393](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L393)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:394](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:395](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:396](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L396)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:397](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:398](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:399](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L399)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:400](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:401](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L401)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:402](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L402)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:190](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L190)

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:191](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L191)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:192](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L192)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:193](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L193)

**Graph violations:** 40

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/source_code/statement_translation.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\source_code\statement_translation.py#L29): OoadClass `Untranslatable`: No test names the exception 'Untranslatable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/stories_formats.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\stories_formats.py#L20): OoadClass `PracticeOutsideSession`: No test names the exception 'PracticeOutsideSession', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L13): OoadClass `EsbuildNotInstalled`: No test names the exception 'EsbuildNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_explorer.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\canvas_explorer.py#L18): OoadClass `ExplorerTreeUnreadable`: No test names the exception 'ExplorerTreeUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L40): OoadClass `MountedViewsNotBuilt`: No test names the exception 'MountedViewsNotBuilt', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_files.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\screen_files.py#L43): OoadClass `ContainerCssFailed`: No test names the exception 'ContainerCssFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L47): OoadClass `ScreenWalkUnavailable`: No test names the exception 'ScreenWalkUnavailable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas_graph.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\story_canvas_graph.py#L31): OoadClass `StoryMapNotOnGraph`: No test names the exception 'StoryMapNotOnGraph', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/recipe.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\agent_tools\recipe.py#L240): OoadClass `RecipeNotAFunction`: No test names the exception 'RecipeNotAFunction', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\apps\app.py#L254): OoadClass `NpmNotFound`: No test names the exception 'NpmNotFound', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\apps\app.py#L258): OoadClass `NpmTooSlow`: No test names the exception 'NpmTooSlow', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\apps\app.py#L298): OoadClass `PackageNotInstalled`: No test names the exception 'PackageNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/catalog_generator/catalog_generator.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\catalog_generator\catalog_generator.py#L459): OoadClass `CatalogNotGenerated`: No test names the exception 'CatalogNotGenerated', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/health/app-client.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\chat-ui\pane\hooks\health\app-client.ts#L23): OoadClass `AppNotOpened`: No test names the exception 'AppNotOpened', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L13): OoadClass `CddToolFailed`: No test names the exception 'CddToolFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L25): OoadClass `CddNotAnswering`: No test names the exception 'CddNotAnswering', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L37): OoadClass `CddToolStillRunning`: No test names the exception 'CddToolStillRunning', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/diagnostics/agent_tools_probe.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\diagnostics\agent_tools_probe.py#L40): OoadClass `ProbeCallTimedOut`: No test names the exception 'ProbeCallTimedOut', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/drawio-viewer.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\files_app\app\drawio-viewer.ts#L11): OoadClass `DrawioViewerNotStarted`: No test names the exception 'DrawioViewerNotStarted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/file-explorer.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\files_app\app\file-explorer.ts#L8): OoadClass `FileNotThere`: No test names the exception 'FileNotThere', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/graph/graph-api.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\app\graph\graph-api.ts#L7): OoadClass `GraphCallFailure`: No test names the exception 'GraphCallFailure', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/action_catalogue.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\action_catalogue.py#L131): OoadClass `ActionsNotRegistered`: No test names the exception 'ActionsNotRegistered', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\practice_formats.py#L294): OoadClass `NoFormatReads`: No test names the exception 'NoFormatReads', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\practice_formats.py#L303): OoadClass `SourceFormatNotSet`: No test names the exception 'SourceFormatNotSet', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation/destination.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\installation\destination.py#L95): OoadClass `SkippedTool`: No test names the exception 'SkippedTool', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/format.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\markdown\format.py#L133): OoadClass `ContentNotHeld`: No test names the exception 'ContentNotHeld', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/cdd_home.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\mcp\cdd_home.py#L30): OoadClass `PinFailed`: No test names the exception 'PinFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/mcp_server.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\mcp\mcp_server.py#L73): OoadClass `McpStandupFailed`: No test names the exception 'McpStandupFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\process\process.py#L377): OoadClass `ProcessNotStopped`: No test names the exception 'ProcessNotStopped', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/starter_bound_job.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\process\starter_bound_job.py#L45): OoadClass `JobNotMade`: No test names the exception 'JobNotMade', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/backlog_folder.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\backlog_folder.py#L17): OoadClass `IdeaHeldError`: No test names the exception 'IdeaHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/board.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\board.py#L98): OoadClass `CardNotInColumnError`: No test names the exception 'CardNotInColumnError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\ticket_checkout.py#L294): OoadClass `TicketWorktreeBlockedError`: No test names the exception 'TicketWorktreeBlockedError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\ticket_checkout.py#L305): OoadClass `EditsInTheWayOfMergeError`: No test names the exception 'EditsInTheWayOfMergeError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\ticket_checkout.py#L320): OoadClass `TicketBranchUnclearError`: No test names the exception 'TicketBranchUnclearError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_tree.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\ticket_tree.py#L27): OoadClass `ParentLoopError`: No test names the exception 'ParentLoopError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/file_comments.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\files\file_comments.py#L51): OoadClass `FileCommentNotFoundError`: No test names the exception 'FileCommentNotFoundError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/file_deletion.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\files\file_deletion.py#L25): OoadClass `FolderPartlyDeleted`: No test names the exception 'FolderPartlyDeleted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_folder.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\session_folder.py#L30): OoadClass `SessionFolderHeldError`: No test names the exception 'SessionFolderHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-cdd-every-view-reads-the-kno\tools\prompt_queue\hooks\queue\prompt-queue.ts#L178): OoadClass `QueueCallFailed`: No test names the exception 'QueueCallFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:194](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L194)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:290](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

**Graph violations:** 46

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `Box (harness/whiteboard)`: Class 'Box (harness/whiteboard)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `ClassCard (markdown/class_card.py)`: Class 'ClassCard (markdown/class_card.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `MeasuredBody (Protocol)`: Class 'MeasuredBody (Protocol)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `ModuleMeta (module_context_files.py)`: Class 'ModuleMeta (module_context_files.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `SketchFence (markdown/class_card.py)`: Class 'SketchFence (markdown/class_card.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L1): OoadClass `Clean Engineering conversion`: Class 'Clean Engineering conversion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L195): OoadClass `BuildingBlock`: Class 'BuildingBlock': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\.context\story-model.md#L1): OoadClass `EpicColumns (diagram_story_map.py)`: Class 'EpicColumns (diagram_story_map.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\.context\story-model.md#L1): OoadClass `OpenedStoryMap / UnopenedStoryMap`: Class 'OpenedStoryMap / UnopenedStoryMap': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\.context\story-model.md#L363): OoadClass `Formats`: Class 'Formats': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\.context\ux-model.md#L34): OoadClass `NoJavascriptPractice`: Class 'NoJavascriptPractice': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/.context/ux-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\.context\ux-model.md#L282): OoadClass `Formats`: Class 'Formats': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L47): OoadClass `ScreenWalkUnavailable`: Class 'ScreenWalkUnavailable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\agent_tools\.context\agent-tools-model.md#L1): OoadClass `Deploy boundary (installation)`: Class 'Deploy boundary (installation)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\agent_tools\.context\agent-tools-model.md#L1): OoadClass `ExpandedRecipe (protocol)`: Class 'ExpandedRecipe (protocol)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\agent_tools\.context\agent-tools-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/health/app-client.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\chat-ui\pane\hooks\health\app-client.ts#L23): OoadClass `AppNotOpened`: Class 'AppNotOpened': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat/chat.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\chat\chat.py#L68): OoadClass `SentCommand`: Class 'SentCommand': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `GraphBuild (graph_build.py)`: Class 'GraphBuild (graph_build.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `GraphPractices (graph_practices.py)`: Class 'GraphPractices (graph_practices.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `GraphReads (graph_reads.py)`: Class 'GraphReads (graph_reads.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `LoadScope (load_scope.py)`: Class 'LoadScope (load_scope.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L1): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L298): OoadClass `_EDGE_ORDER`: Class '_EDGE_ORDER': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L566): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L579): OoadClass `Edges`: Class 'Edges': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\.context\graph-populate-model.md#L594): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `RenderPlace (frozen)`: Class 'RenderPlace (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `RenderRequest (frozen)`: Class 'RenderRequest (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `Reshaped (frozen)`: Class 'Reshaped (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `Written (frozen)`: Class 'Written (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\hooks\.context\hooks-runtime-model.md#L1): OoadClass `Installed artifacts`: Class 'Installed artifacts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\hooks\.context\hooks-runtime-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\markdown\.context\markdown-collection-model.md#L1): OoadClass `Guidance (caller)`: Class 'Guidance (caller)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\markdown\.context\markdown-collection-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\markdown\.context\markdown-collection-model.md#L1): OoadClass `RulesCollection (caller)`: Class 'RulesCollection (caller)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/.context/kanban-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\.context\kanban-model.md#L1161): OoadClass `MainStaysOpenError`: Class 'MainStaysOpenError': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_log/prompt_log.py](C:\dev\abd-cdd-every-view-reads-the-kno\tools\prompt_log\prompt_log.py#L64): OoadClass `PromptAttachment`: Class 'PromptAttachment': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_notify/.context/prompt-notify-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\tools\prompt_notify\.context\prompt-notify-model.md#L1): OoadClass `NoticeWatcher (ide_toast, JavaScript)`: Class 'NoticeWatcher (ide_toast, JavaScript)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_notify/.context/prompt-notify-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\tools\prompt_notify\.context\prompt-notify-model.md#L7): OoadClass `Language`: Class 'Language': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-cdd-every-view-reads-the-kno\tools\prompt_queue\hooks\queue\prompt-queue.ts#L178): OoadClass `QueueCallFailed`: Class 'QueueCallFailed': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:291](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L291)

**Graph violations:** 84

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/.context/actions-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\.context\actions-model.md#L87): Operation `made_for`: Operation 'made_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/.context/actions-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions\.context\actions-model.md#L106): Operation `made_for`: Operation 'made_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/.context/patterns-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\.context\patterns-model.md#L47): Operation `test_setup_text`: Operation 'test_setup_text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/lern_domain_driven.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\lern_domain_driven\lern_domain_driven.py#L28): Operation `canvas_fixtures`: Operation 'canvas_fixtures': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/practices/stories/model/claude_design/story_runtime.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\patterns\lern_domain_driven\practices\stories\model\claude_design\story_runtime.py#L55): Operation `check`: Operation 'check': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/measures/copied_blocks.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\measures\copied_blocks.py#L43): Property `said`: Property 'said': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L422): Operation `body`: Operation 'body': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L756): Operation `ClassHeading`: Operation 'ClassHeading': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1290): Operation `value_on`: Operation 'value_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1292): Operation `said_of`: Operation 'said_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/markdown/links.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\markdown\links.py#L44): Operation `targets`: Operation 'targets': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/markdown/nodes.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\markdown\nodes.py#L108): Operation `heading_written`: Operation 'heading_written': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/markdown/nodes.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\markdown\nodes.py#L169): Operation `heading_written`: Operation 'heading_written': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/markdown/nodes.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories\model\markdown\nodes.py#L315): Operation `heading_written`: Operation 'heading_written': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L21): Operation `node_modules_with_esbuild`: Operation 'node_modules_with_esbuild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_graph.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\canvas_graph.py#L96): Operation `facts_on_nodes`: Operation 'facts_on_nodes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L123): Operation `copy_files`: Operation 'copy_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L127): Operation `sources`: Operation 'sources': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L108): Operation `canvasMount`: Operation 'canvasMount': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L434): Property `line`: Property 'line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L98): Property `run_folder`: Property 'run_folder': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L142): Property `report`: Property 'report': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L168): Property `run`: Property 'run': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L173): Property `sub_epics`: Property 'sub_epics': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L178): Property `steps`: Property 'steps': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L183): Property `changed_steps`: Property 'changed_steps': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L188): Property `unjudged_steps`: Property 'unjudged_steps': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L193): Property `missed_steps`: Property 'missed_steps': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L198): Property `report`: Property 'report': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L223): Operation `load`: Operation 'load': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L260): Operation `run`: Operation 'run': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L291): Operation `record_verdict`: Operation 'record_verdict': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L312): Operation `record_walked_step`: Operation 'record_walked_step': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review/e2e_review.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\e2e_review\e2e_review.py#L328): Operation `accept`: Operation 'accept': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/git/git_facts.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\git\git_facts.py#L77): Property `checkout`: Property 'checkout': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/explorer-filter.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\app\explorer\explorer-filter.ts#L41): Property `offered`: Property 'offered': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/explorer-filter.ts](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\app\explorer\explorer-filter.ts#L76): Operation `apply`: Operation 'apply': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/document_links.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\document_links.py#L97): Operation `_path_of`: Operation '_path_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/document_links.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\document_links.py#L102): Operation `_names_any`: Operation '_names_any': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_manifest.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\graph_manifest.py#L86): Property `record`: Property 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/graph_manifest.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\graph_manifest.py#L141): Operation `state_of`: Operation 'state_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_node_types.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\practice_node_types.py#L149): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_reading.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph\practice_reading.py#L227): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\guidance-model.md#L344): Operation `keys`: Operation 'keys': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L162): Operation `SupplementWorkingSet`: Operation 'SupplementWorkingSet': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\.context\practice-guidance-model.md#L688): Operation `SchemaRelationship`: Operation 'SchemaRelationship': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\format_trip.py#L56): Property `passes`: Property 'passes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\format_trip.py#L119): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\format_trip.py#L133): Operation `through_each`: Operation 'through_each': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\worked_session.py#L72): Property `recorded`: Property 'recorded': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\worked_session.py#L75): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\guidance\worked_session.py#L240): Operation `files_to_review`: Operation 'files_to_review': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\hooks\.context\hooks-runtime-model.md#L104): Operation `HooksManifest`: Operation 'HooksManifest': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation/.context/installation-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\harness\installation\.context\installation-model.md#L626): Operation `Identity`: Operation 'Identity': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/claude_marketplace.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\mcp\claude_marketplace.py#L102): Property `version`: Property 'version': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/claude_marketplace.py](C:\dev\abd-cdd-every-view-reads-the-kno\harness\mcp\claude_marketplace.py#L111): Property `installed_name`: Property 'installed_name': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L14): Operation `fillSplit`: Operation 'fillSplit': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L23): Property `closeHint`: Property 'closeHint': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L27): Operation `startClose`: Operation 'startClose': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L31): Operation `fillHandoff`: Operation 'fillHandoff': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L36): Operation `fillSetUpRoots`: Operation 'fillSetUpRoots': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L41): Operation `validateAgain`: Operation 'validateAgain': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-drops.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-drops.ts#L25): Operation `dropInStage`: Operation 'dropInStage': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-drops.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-drops.ts#L33): Operation `dropOn`: Operation 'dropOn': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-face.ts#L13): Property `origin`: Property 'origin': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-face.ts#L18): Property `stagePlace`: Property 'stagePlace': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-face.ts#L27): Property `runNextHint`: Property 'runNextHint': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-face.ts#L33): Property `nextNote`: Property 'nextNote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-face.ts#L38): Property `lockNote`: Property 'lockNote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-next-step.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-next-step.ts#L16): Property `canRun`: Property 'canRun': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-next-step.ts](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\app\src\kanban\ticket\ticket-next-step.ts#L25): Operation `run`: Operation 'run': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/format_choice.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\format_choice.py#L45): Property `formats`: Property 'formats': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/format_choice.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\format_choice.py#L52): Property `offered`: Property 'offered': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/format_choice.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\format_choice.py#L58): Property `made`: Property 'made': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/format_choice.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\kanban\format_choice.py#L64): Property `is_chosen`: Property 'is_chosen': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo/repo.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\repo\repo.py#L639): Operation `serve`: Operation 'serve': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\.context\session-model.md#L333): Operation `line`: Operation 'line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\.context\session-model.md#L343): Operation `mark_loop`: Operation 'mark_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/idea_file.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\idea_file.py#L21): Property `path`: Property 'path': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\session_log.py#L178): Operation `note`: Operation 'note': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\session_log.py#L372): Property `chat`: Property 'chat': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\session_log.py#L380): Operation `validation`: Operation 'validation': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\session_log.py#L400): Operation `guidance_action`: Operation 'guidance_action': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-cdd-every-view-reads-the-kno\tools\.context\tools-model.md#L64): Operation `log_for`: Operation 'log_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:147](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L147)

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\actions#L1): Module `actions`: Module 'actions' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/agent_bdd](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\agent_bdd#L1): Module `agent_bdd`: Module 'agent_bdd' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering#L1): Module `clean_engineering`: Module 'clean_engineering' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' imports 'harness/guidance', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/source_code](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\source_code#L1): Module `source_code`: Module 'source_code' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-cdd-every-view-reads-the-kno\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/release', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-cdd-every-view-reads-the-kno\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/git', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/whiteboard](C:\dev\abd-cdd-every-view-reads-the-kno\harness\whiteboard#L1): Module `whiteboard`: Module 'whiteboard' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\files#L1): Module `files`: Module 'files' card names 'StoryTestCode' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\files#L1): Module `files`: Module 'files' imports 'space/session', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-cdd-every-view-reads-the-kno\space\session\files#L1): Module `files`: Module 'files' imports 'space/session/practices', which its card does not name among its dependencies. *(outside the paths this validate was given)*
