# Graph rule validation

**Generated:** 2026-11-30 03:10:22 UTC
**Project:** abd-cdd-story-explorer-class-box
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-story-explorer-class-box\.sessions\story-explorer-class-boxes-docked-below-with-examples\.context\checked-graphs\clean-engineering-code-20261130T030642\graph.json`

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

**Total graph violations:** 194
**Rules with graph hits:** 16
**Candidates for the judge to read:** 18. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**Accepted violations left out:** 4. A person accepted them as they are, in `.context/violations-accepted.json`; do not report them again.
**AI rules in scope:** 39

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:254](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L254)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:264](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L264)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L208): Operation `render`: Operation 'ClaudeDesignStoryMap.render' hands its parameter 'canonical' on unchanged to 3 other classes: ClaudeDesignStoryMap.render, StoryMap.copy_of, ClaudeDesignStoryMap._copy_fields, StoryMap._copy_fields. Read which object should hold the canonical, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L285): Operation `_context_story_lines`: Operation 'ClaudeDesignStoryMap._context_story_lines' hands its parameter 'story' on unchanged to 7 other classes: ClaudeDesignStoryMap._context_story_lines, ClaudeDesignStoryMap._story_entry, ClaudeDesignStoryMap._scenario_entry, ClaudeDesignStoryMap._step_groups, ClaudeDesignStoryMap._screens_naming_no_steps, shown_on, ServesStories.lists, StoryLink.names, StoryTree.key_of, _ancestor, _parent, GraphEdges.direct_parent, EdgeIndex.direct_parent. Read which object should hold the story, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L384): Operation `_scenario_entry`: Operation 'ClaudeDesignStoryMap._scenario_entry' hands its parameter 'scenario' on unchanged to 7 other classes: ClaudeDesignStoryMap._scenario_entry, ClaudeDesignStoryMap._step_groups, ClaudeDesignStoryMap._screens_naming_no_steps, shown_on, ServesStories.lists, StoryLink.names, StoryTree.key_of, _ancestor, _parent, GraphEdges.direct_parent, EdgeIndex.direct_parent. Read which object should hold the scenario, so the operations below it read it there.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:364](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L364)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:365](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L365)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:262](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L262)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:367](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L367)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/class_cards.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\class_cards.py#L73): Property `sections`: Property 'sections' nests control flow 4 levels deep (max 3).

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:266](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L266)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:267](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L267)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:370](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L370)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:280](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:281](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L281)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:375](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L375)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L273): Operation `_context_epic_lines`: Operation '_context_epic_lines' uses the unnamed number 12.

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:282](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L282)

**Graph violations:** 12

- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/fact_files.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\lern_domain_driven\fact_files.py#L227): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/practices/ddd/rules/oss_tier_rules.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\oss_portal_domain_driven\practices\ddd\rules\oss_tier_rules.py#L80): Operation `check`: Operation 'check' nearly duplicates 'check' (cdd_guidance/patterns/lern_domain_driven/practices/ddd/rules/lern_tier_rules.py): 71% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L136): Operation `web_path_literals`: Operation 'web_path_literals' nearly duplicates 'web_path_literals' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 76% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L205): Operation `_in_import`: Operation '_in_import' nearly duplicates '_in_import' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 73% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L211): Operation `_in_comment`: Operation '_in_comment' nearly duplicates '_in_comment' (cdd_guidance/patterns/lern_domain_driven/fact_files.py): 75% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/oss_portal_domain_driven/tier_facts.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\oss_portal_domain_driven\tier_facts.py#L283): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading/code_file.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\reading\code_file.py#L462): Operation `module_cause`: Operation 'module_cause' nearly duplicates 'module_value' (cdd_guidance/practices/clean_engineering/reading/code_file.py): 87% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/story_map.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\model\story_map.py#L318): Operation `__init__`: Operation '__init__' nearly duplicates '__init__' (cdd_guidance/practices/bdd/model/nodes.py): 71% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L111): Operation `CanvasMount`: Operation 'CanvasMount' nearly duplicates 'canvasMount' (cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js): 80% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/react/jsx-runtime.js](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\mounted_view\react\jsx-runtime.js#L5): Operation `element`: Operation 'element' duplicates the body of 'element'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-cdd-story-explorer-class-box\harness\process\process.py#L137): Operation `__init__`: Operation '__init__' duplicates the body of '__init__'. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/release/test_runs.py](C:\dev\abd-cdd-story-explorer-class-box\harness\release\test_runs.py#L456): Operation `_removed_once_writable`: Operation '_removed_once_writable' nearly duplicates '_writable_then_retried' (cdd_guidance/actions/validate/report_files.py): 72% of their code is the same. Give the shared logic one function. *(outside the paths this validate was given)*

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:377](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L377)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:380](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L380)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:381](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L381)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:270](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L270)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:383](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L383)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:388](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L388)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/class_cards.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\class_cards.py#L46): Operation `from_section`: The tool 'lizard', chosen to measure 'paths_through' (paths through a function (cyclomatic complexity)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/example_tables.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\example_tables.py#L30): Operation `__init__`: The tool 'lizard', chosen to measure 'paths_through' (paths through a function (cyclomatic complexity)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L64): Operation `header_cells`: The tool 'lizard', chosen to measure 'paths_through' (paths through a function (cyclomatic complexity)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:389](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L389)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/class_cards.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\class_cards.py#L46): Operation `from_section`: The tool 'lizard', chosen to measure 'readability_score' (readability score of a function (cognitive complexity; higher is harder to read)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/example_tables.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\example_tables.py#L30): Operation `__init__`: The tool 'lizard', chosen to measure 'readability_score' (readability score of a function (cognitive complexity; higher is harder to read)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L64): Operation `header_cells`: The tool 'lizard', chosen to measure 'readability_score' (readability score of a function (cognitive complexity; higher is harder to read)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:390](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L390)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:391](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L391)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/class_cards.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\class_cards.py#L34): OoadClass `ClassCard`: The tool 'lizard', chosen to measure 'total_complexity' (total complexity of a class (the paths through all its methods, added up)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/example_tables.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\example_tables.py#L26): OoadClass `ExampleTables`: The tool 'lizard', chosen to measure 'total_complexity' (total complexity of a class (the paths through all its methods, added up)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L53): OoadClass `ClaudeDesignStory`: The tool 'lizard', chosen to measure 'total_complexity' (total complexity of a class (the paths through all its methods, added up)), is not installed. Fix: install lizard, the tool .context/config.json names for this measure, with: pip install "lizard>=1.26"   (or, from a CDD checkout: pip install -e ".[measures]")

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' has 34 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:393](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L393)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L53): OoadClass `ClaudeDesignStory`: Class 'ClaudeDesignStory' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:394](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' has 21 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:395](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' has 90 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:396](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L396)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:399](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L399)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:188](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L188)

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:189](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L189)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:190](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L190)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:191](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L191)

**Graph violations:** 40

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/source_code/statement_translation.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\source_code\statement_translation.py#L29): OoadClass `Untranslatable`: No test names the exception 'Untranslatable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L13): OoadClass `EsbuildNotInstalled`: No test names the exception 'EsbuildNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/canvas_explorer.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\canvas_explorer.py#L18): OoadClass `ExplorerTreeUnreadable`: No test names the exception 'ExplorerTreeUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L40): OoadClass `MountedViewsNotBuilt`: No test names the exception 'MountedViewsNotBuilt', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/project_story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\project_story_canvas.py#L76): OoadClass `StoryMapNotFound`: No test names the exception 'StoryMapNotFound', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_files.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\screen_files.py#L43): OoadClass `ContainerCssFailed`: No test names the exception 'ContainerCssFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L47): OoadClass `ScreenWalkUnavailable`: No test names the exception 'ScreenWalkUnavailable', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/recipe.py](C:\dev\abd-cdd-story-explorer-class-box\harness\agent_tools\recipe.py#L240): OoadClass `RecipeNotAFunction`: No test names the exception 'RecipeNotAFunction', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-story-explorer-class-box\harness\apps\app.py#L217): OoadClass `AppServerNotRestarted`: No test names the exception 'AppServerNotRestarted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-story-explorer-class-box\harness\apps\app.py#L234): OoadClass `NpmNotFound`: No test names the exception 'NpmNotFound', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-story-explorer-class-box\harness\apps\app.py#L238): OoadClass `NpmTooSlow`: No test names the exception 'NpmTooSlow', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/app.py](C:\dev\abd-cdd-story-explorer-class-box\harness\apps\app.py#L278): OoadClass `PackageNotInstalled`: No test names the exception 'PackageNotInstalled', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/catalog_generator/catalog_generator.py](C:\dev\abd-cdd-story-explorer-class-box\harness\catalog_generator\catalog_generator.py#L459): OoadClass `CatalogNotGenerated`: No test names the exception 'CatalogNotGenerated', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/health/app-client.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\chat-ui\pane\hooks\health\app-client.ts#L23): OoadClass `AppNotOpened`: No test names the exception 'AppNotOpened', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L11): OoadClass `CddToolFailed`: No test names the exception 'CddToolFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/shared/cdd-tool.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\chat-ui\pane\hooks\shared\cdd-tool.ts#L23): OoadClass `CddToolStillRunning`: No test names the exception 'CddToolStillRunning', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/diagnostics/agent_tools_probe.py](C:\dev\abd-cdd-story-explorer-class-box\harness\diagnostics\agent_tools_probe.py#L40): OoadClass `ProbeCallTimedOut`: No test names the exception 'ProbeCallTimedOut', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/drawio-viewer.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\files_app\app\drawio-viewer.ts#L11): OoadClass `DrawioViewerNotStarted`: No test names the exception 'DrawioViewerNotStarted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/files_app/app/file-explorer.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\files_app\app\file-explorer.ts#L8): OoadClass `FileNotThere`: No test names the exception 'FileNotThere', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/graph/graph-api.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\app\graph\graph-api.ts#L7): OoadClass `GraphCallFailure`: No test names the exception 'GraphCallFailure', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/action_catalogue.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\action_catalogue.py#L127): OoadClass `ActionsNotRegistered`: No test names the exception 'ActionsNotRegistered', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\practice_formats.py#L250): OoadClass `NoFormatReads`: No test names the exception 'NoFormatReads', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/practice_formats.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\practice_formats.py#L259): OoadClass `SourceFormatNotSet`: No test names the exception 'SourceFormatNotSet', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation/destination.py](C:\dev\abd-cdd-story-explorer-class-box\harness\installation\destination.py#L95): OoadClass `SkippedTool`: No test names the exception 'SkippedTool', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/format.py](C:\dev\abd-cdd-story-explorer-class-box\harness\markdown\format.py#L133): OoadClass `ContentNotHeld`: No test names the exception 'ContentNotHeld', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/cdd_home.py](C:\dev\abd-cdd-story-explorer-class-box\harness\mcp\cdd_home.py#L30): OoadClass `PinFailed`: No test names the exception 'PinFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/mcp_server.py](C:\dev\abd-cdd-story-explorer-class-box\harness\mcp\mcp_server.py#L69): OoadClass `McpStandupFailed`: No test names the exception 'McpStandupFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/tool_calls.py](C:\dev\abd-cdd-story-explorer-class-box\harness\mcp\tool_calls.py#L48): OoadClass `ToolCallStopped`: No test names the exception 'ToolCallStopped', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/process.py](C:\dev\abd-cdd-story-explorer-class-box\harness\process\process.py#L377): OoadClass `ProcessNotStopped`: No test names the exception 'ProcessNotStopped', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/process/starter_bound_job.py](C:\dev\abd-cdd-story-explorer-class-box\harness\process\starter_bound_job.py#L45): OoadClass `JobNotMade`: No test names the exception 'JobNotMade', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/backlog_folder.py](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\backlog_folder.py#L17): OoadClass `IdeaHeldError`: No test names the exception 'IdeaHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/board.py](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\board.py#L99): OoadClass `CardNotInColumnError`: No test names the exception 'CardNotInColumnError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\ticket_checkout.py#L294): OoadClass `TicketWorktreeBlockedError`: No test names the exception 'TicketWorktreeBlockedError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\ticket_checkout.py#L305): OoadClass `EditsInTheWayOfMergeError`: No test names the exception 'EditsInTheWayOfMergeError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_checkout.py](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\ticket_checkout.py#L320): OoadClass `TicketBranchUnclearError`: No test names the exception 'TicketBranchUnclearError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/ticket_tree.py](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\ticket_tree.py#L27): OoadClass `ParentLoopError`: No test names the exception 'ParentLoopError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/file_comments.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\files\file_comments.py#L48): OoadClass `FileCommentNotFoundError`: No test names the exception 'FileCommentNotFoundError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files/file_deletion.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\files\file_deletion.py#L25): OoadClass `FolderPartlyDeleted`: No test names the exception 'FolderPartlyDeleted', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_folder.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\session_folder.py#L30): OoadClass `SessionFolderHeldError`: No test names the exception 'SessionFolderHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-cdd-story-explorer-class-box\tools\prompt_queue\hooks\queue\prompt-queue.ts#L163): OoadClass `QueueCallFailed`: No test names the exception 'QueueCallFailed', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:192](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\tdd\tdd.md#L192)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Graph violations:** 46

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `Box (harness/whiteboard)`: Class 'Box (harness/whiteboard)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `ClassCard (markdown/class_card.py)`: Class 'ClassCard (markdown/class_card.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `MeasuredBody (Protocol)`: Class 'MeasuredBody (Protocol)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `ModuleMeta (module_context_files.py)`: Class 'ModuleMeta (module_context_files.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1): OoadClass `SketchFence (markdown/class_card.py)`: Class 'SketchFence (markdown/class_card.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L1): OoadClass `Clean Engineering conversion`: Class 'Clean Engineering conversion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L195): OoadClass `BuildingBlock`: Class 'BuildingBlock': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\model\.context\story-model.md#L1): OoadClass `EpicColumns (diagram_story_map.py)`: Class 'EpicColumns (diagram_story_map.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\model\.context\story-model.md#L1): OoadClass `OpenedStoryMap / UnopenedStoryMap`: Class 'OpenedStoryMap / UnopenedStoryMap': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories/model/.context/story-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\model\.context\story-model.md#L331): OoadClass `Formats`: Class 'Formats': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\.context\ux-model.md#L34): OoadClass `NoJavascriptPractice`: Class 'NoJavascriptPractice': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/.context/ux-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\.context\ux-model.md#L285): OoadClass `Formats`: Class 'Formats': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L47): OoadClass `ScreenWalkUnavailable`: Class 'ScreenWalkUnavailable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\agent_tools\.context\agent-tools-model.md#L1): OoadClass `Deploy boundary (installation)`: Class 'Deploy boundary (installation)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\agent_tools\.context\agent-tools-model.md#L1): OoadClass `ExpandedRecipe (protocol)`: Class 'ExpandedRecipe (protocol)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/agent_tools/.context/agent-tools-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\agent_tools\.context\agent-tools-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat-ui/pane/hooks/health/app-client.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\chat-ui\pane\hooks\health\app-client.ts#L23): OoadClass `AppNotOpened`: Class 'AppNotOpened': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat/chat.py](C:\dev\abd-cdd-story-explorer-class-box\harness\chat\chat.py#L63): OoadClass `SentCommand`: Class 'SentCommand': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `GraphBuild (graph_build.py)`: Class 'GraphBuild (graph_build.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `GraphPractices (graph_practices.py)`: Class 'GraphPractices (graph_practices.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `GraphReads (graph_reads.py)`: Class 'GraphReads (graph_reads.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `LoadScope (load_scope.py)`: Class 'LoadScope (load_scope.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L1): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L298): OoadClass `_EDGE_ORDER`: Class '_EDGE_ORDER': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L566): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L579): OoadClass `Edges`: Class 'Edges': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\.context\graph-populate-model.md#L594): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `RenderPlace (frozen)`: Class 'RenderPlace (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `RenderRequest (frozen)`: Class 'RenderRequest (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `Reshaped (frozen)`: Class 'Reshaped (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L1): OoadClass `Written (frozen)`: Class 'Written (frozen)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\hooks\.context\hooks-runtime-model.md#L1): OoadClass `Installed artifacts`: Class 'Installed artifacts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\hooks\.context\hooks-runtime-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\markdown\.context\markdown-collection-model.md#L1): OoadClass `Guidance (caller)`: Class 'Guidance (caller)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\markdown\.context\markdown-collection-model.md#L1): OoadClass `Language companion`: Class 'Language companion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/markdown/.context/markdown-collection-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\markdown\.context\markdown-collection-model.md#L1): OoadClass `RulesCollection (caller)`: Class 'RulesCollection (caller)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/.context/kanban-model.md](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\.context\kanban-model.md#L1144): OoadClass `MainStaysOpenError`: Class 'MainStaysOpenError': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_log/prompt_log.py](C:\dev\abd-cdd-story-explorer-class-box\tools\prompt_log\prompt_log.py#L64): OoadClass `PromptAttachment`: Class 'PromptAttachment': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_notify/.context/prompt-notify-model.md](C:\dev\abd-cdd-story-explorer-class-box\tools\prompt_notify\.context\prompt-notify-model.md#L1): OoadClass `NoticeWatcher (ide_toast, JavaScript)`: Class 'NoticeWatcher (ide_toast, JavaScript)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_notify/.context/prompt-notify-model.md](C:\dev\abd-cdd-story-explorer-class-box\tools\prompt_notify\.context\prompt-notify-model.md#L7): OoadClass `Language`: Class 'Language': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/prompt_queue/hooks/queue/prompt-queue.ts](C:\dev\abd-cdd-story-explorer-class-box\tools\prompt_queue\hooks\queue\prompt-queue.ts#L163): OoadClass `QueueCallFailed`: Class 'QueueCallFailed': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

**Graph violations:** 68

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/.context/actions-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\actions\.context\actions-model.md#L87): Operation `made_for`: Operation 'made_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions/.context/actions-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\actions\.context\actions-model.md#L106): Operation `made_for`: Operation 'made_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/.context/patterns-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\.context\patterns-model.md#L47): Operation `test_setup_text`: Operation 'test_setup_text': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/lern_domain_driven.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\lern_domain_driven\lern_domain_driven.py#L28): Operation `canvas_fixtures`: Operation 'canvas_fixtures': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/patterns/lern_domain_driven/practices/stories/model/claude_design/story_runtime.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\patterns\lern_domain_driven\practices\stories\model\claude_design\story_runtime.py#L53): Operation `check`: Operation 'check': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/measures/copied_blocks.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\measures\copied_blocks.py#L43): Property `said`: Property 'said': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L733): Operation `ClassHeading`: Operation 'ClassHeading': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1267): Operation `value_on`: Operation 'value_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/.context/ooad-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\model\.context\ooad-model.md#L1269): Operation `said_of`: Operation 'said_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\.context\ux-model.md#L13): Operation `Ux`: Operation 'Ux': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/.context/ux-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\.context\ux-model.md#L19): Operation `javascript_practice`: Operation 'javascript_practice': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/.context/ux-model.md](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\.context\ux-model.md#L431): Operation `ClassCard`: Operation 'ClassCard': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/borrowed_node_modules.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\borrowed_node_modules.py#L21): Operation `node_modules_with_esbuild`: Operation 'node_modules_with_esbuild': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L123): Operation `copy_files`: Operation 'copy_files': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\mounted_view.py#L127): Operation `sources`: Operation 'sources': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/mounted_view/canvas-runtime.js](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\mounted_view\canvas-runtime.js#L108): Operation `canvasMount`: Operation 'canvasMount': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/project_story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\project_story_canvas.py#L99): Operation `build`: Operation 'build': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/project_story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\project_story_canvas.py#L163): Operation `print_summary`: Operation 'print_summary': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/prototype_states.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\prototype_states.py#L62): Operation `story_screens`: Operation 'story_screens': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L252): Operation `walk`: Operation 'walk': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/shown_places.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\shown_places.py#L70): Operation `shown_on`: Operation 'shown_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/apps/.context/apps-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\apps\.context\apps-model.md#L23): Operation `registered`: Operation 'registered': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/design_canvas/versions.py](C:\dev\abd-cdd-story-explorer-class-box\harness\design_canvas\versions.py#L125): Property `accepted_misses`: Property 'accepted_misses': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/git/git_facts.py](C:\dev\abd-cdd-story-explorer-class-box\harness\git\git_facts.py#L77): Property `checkout`: Property 'checkout': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/explorer-filter.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\app\explorer\explorer-filter.ts#L41): Property `offered`: Property 'offered': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/app/explorer/explorer-filter.ts](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\app\explorer\explorer-filter.ts#L76): Operation `apply`: Operation 'apply': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_node_types.py](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\practice_node_types.py#L149): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/practice_reading.py](C:\dev\abd-cdd-story-explorer-class-box\harness\graph\practice_reading.py#L172): Operation `node_types`: Operation 'node_types': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\guidance-model.md#L344): Operation `keys`: Operation 'keys': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L162): Operation `SupplementWorkingSet`: Operation 'SupplementWorkingSet': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/.context/practice-guidance-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\.context\practice-guidance-model.md#L669): Operation `SchemaRelationship`: Operation 'SchemaRelationship': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\format_trip.py#L56): Property `passes`: Property 'passes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\format_trip.py#L119): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/format_trip.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\format_trip.py#L133): Operation `through_each`: Operation 'through_each': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\worked_session.py#L71): Property `recorded`: Property 'recorded': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance/worked_session.py](C:\dev\abd-cdd-story-explorer-class-box\harness\guidance\worked_session.py#L74): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/hooks/.context/hooks-runtime-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\hooks\.context\hooks-runtime-model.md#L104): Operation `HooksManifest`: Operation 'HooksManifest': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation/.context/installation-model.md](C:\dev\abd-cdd-story-explorer-class-box\harness\installation\.context\installation-model.md#L626): Operation `Identity`: Operation 'Identity': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/claude_marketplace.py](C:\dev\abd-cdd-story-explorer-class-box\harness\mcp\claude_marketplace.py#L102): Property `version`: Property 'version': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/mcp/claude_marketplace.py](C:\dev\abd-cdd-story-explorer-class-box\harness\mcp\claude_marketplace.py#L111): Property `installed_name`: Property 'installed_name': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/.context/kanban-model.md](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\.context\kanban-model.md#L1109): Operation `from_report`: Operation 'from_report': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L14): Operation `fillSplit`: Operation 'fillSplit': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L23): Property `closeHint`: Property 'closeHint': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L27): Operation `startClose`: Operation 'startClose': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L31): Operation `fillHandoff`: Operation 'fillHandoff': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L36): Operation `fillSetUpRoots`: Operation 'fillSetUpRoots': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-chat-prompts.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-chat-prompts.ts#L41): Operation `validateAgain`: Operation 'validateAgain': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-drops.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-drops.ts#L25): Operation `dropInStage`: Operation 'dropInStage': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-drops.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-drops.ts#L33): Operation `dropOn`: Operation 'dropOn': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-face.ts#L13): Property `origin`: Property 'origin': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-face.ts#L18): Property `stagePlace`: Property 'stagePlace': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-face.ts#L27): Property `runNextHint`: Property 'runNextHint': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-face.ts#L33): Property `nextNote`: Property 'nextNote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-face.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-face.ts#L38): Property `lockNote`: Property 'lockNote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-next-step.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-next-step.ts#L16): Property `canRun`: Property 'canRun': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban/app/src/kanban/ticket/ticket-next-step.ts](C:\dev\abd-cdd-story-explorer-class-box\space\kanban\app\src\kanban\ticket\ticket-next-step.ts#L25): Operation `run`: Operation 'run': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo/repo.py](C:\dev\abd-cdd-story-explorer-class-box\space\repo\repo.py#L638): Operation `serve`: Operation 'serve': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-story-explorer-class-box\space\session\.context\session-model.md#L333): Operation `line`: Operation 'line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-story-explorer-class-box\space\session\.context\session-model.md#L343): Operation `mark_loop`: Operation 'mark_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/idea_file.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\idea_file.py#L21): Property `path`: Property 'path': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\practices\guidance_selection.py#L263): Operation `command`: Operation 'command': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\practices\guidance_selection.py#L309): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\session_log.py#L125): Operation `names`: Operation 'names': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\session_log.py#L175): Operation `note`: Operation 'note': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\session_log.py#L369): Property `chat`: Property 'chat': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\session_log.py#L377): Operation `validation`: Operation 'validation': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-cdd-story-explorer-class-box\space\session\session_log.py#L397): Operation `guidance_action`: Operation 'guidance_action': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools/.context/tools-model.md](C:\dev\abd-cdd-story-explorer-class-box\tools\.context\tools-model.md#L64): Operation `log_for`: Operation 'log_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:263](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L263)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/example_tables.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\example_tables.py#L120): Operation `_add`: Operation '_add' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L155): Operation `__init__`: Operation '__init__' takes 5 parameters (maximum 3, excluding self).

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:256](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L256)

**Candidates for the judge to read:** 8

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/class_cards.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\class_cards.py#L97): OoadClass `ClassCard`: Module function '_shown' (line 97) is only used from 'ClassCard'. Move it onto 'ClassCard' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/example_tables.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\example_tables.py#L126): OoadClass `ExampleTables`: Module function '_words' (line 126) is only used from 'ExampleTables'. Move it onto 'ExampleTables' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L563): OoadClass `ClaudeDesignStoryMap`: Module function '_map_steps' (line 563) is only used from 'ClaudeDesignStoryMap'. Move it onto 'ClaudeDesignStoryMap' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L569): OoadClass `ClaudeDesignStory`: Module function '_steps_of' (line 569) is only used from 'ClaudeDesignStory'. Move it onto 'ClaudeDesignStory' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L580): OoadClass `ClaudeDesignStoryMap`: Module function '_outline_rows' (line 580) is only used from 'ClaudeDesignStoryMap'. Move it onto 'ClaudeDesignStoryMap' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L590): OoadClass `ClaudeDesignStoryMap`: Module function '_phased_steps' (line 590) is only used from 'ClaudeDesignStoryMap'. Move it onto 'ClaudeDesignStoryMap' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L600): OoadClass `_StepGroup`: Module function '_kind_of' (line 600) is only used from '_StepGroup'. Move it onto '_StepGroup' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L605): OoadClass `ClaudeDesignStoryMap`: Module function '_action_ends' (line 605) is only used from 'ClaudeDesignStoryMap'. Move it onto 'ClaudeDesignStoryMap' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:253](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L253)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/class_cards.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\class_cards.py#L101): OoadClass `ClassCards`: Class 'ClassCards' looks up a 'ClassCard' by name (in _cards, _cards_of, _read_models, shown). Read whether 'ClassCards' should hold the ClassCard it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L107): OoadClass `ClaudeDesignEpic`: Class 'ClaudeDesignEpic' looks up a 'ClaudeDesignStory' by name (in class statements, column_width, header_parts). Read whether 'ClaudeDesignEpic' should hold the ClaudeDesignStory it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' looks up a 'ClaudeDesignEpic' by name (in _add_epic_thumbnails, _context_epic_lines, _epic_entry, _story_map, class statements, thumbs_top). Read whether 'ClaudeDesignStoryMap' should hold the ClaudeDesignEpic it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' looks up a 'ClaudeDesignStory' by name (in _add_epic_thumbnails, _context_story_lines, _scenario_entry, _story_entry, _thumbnails). Read whether 'ClaudeDesignStoryMap' should hold the ClaudeDesignStory it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' looks up a 'ClaudeDesignUxMap' by name (in _prototypes, _screen_map, _screen_of, _screen_sizes, _screens_naming_no_steps, _step_groups, _stories_shown_on, _thumbnails, class statements, drawn, screen_map). Read whether 'ClaudeDesignStoryMap' should hold the ClaudeDesignUxMap it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' builds a 'Name' on each call (in _imports), from strings or dicts. Read whether 'ClaudeDesignStoryMap' should own it: a part it builds once and keeps (composition), or a Name handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L164): OoadClass `ClaudeDesignStoryMap`: Class 'ClaudeDesignStoryMap' looks up a 'ScreenArtboard' by name (in _screen_sizes). Read whether 'ClaudeDesignStoryMap' should hold the ScreenArtboard it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:146](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L146)

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\actions#L1): Module `actions`: Module 'actions' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/agent_bdd](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\agent_bdd#L1): Module `agent_bdd`: Module 'agent_bdd' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering#L1): Module `clean_engineering`: Module 'clean_engineering' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/release', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/whiteboard](C:\dev\abd-cdd-story-explorer-class-box\harness\whiteboard#L1): Module `whiteboard`: Module 'whiteboard' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-cdd-story-explorer-class-box\space\session\files#L1): Module `files`: Module 'files' imports 'space/session', which its card does not name among its dependencies. *(outside the paths this validate was given)*

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:143](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\clean_engineering\clean_engineering.md#L143)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/story_canvas.py](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\ux\model\claude_design\story_canvas.py#L196): Parameter `copy_part`: Parameter 'copy_part' is missing a type annotation.
