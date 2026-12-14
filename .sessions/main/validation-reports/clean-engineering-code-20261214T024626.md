# Graph rule validation

**Generated:** 2026-12-14 02:46:26 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261214T024626\graph.json`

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

**No graph rule violations.** All scanned graph rules passed.
**Candidates for the judge to read:** 3. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:394](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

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

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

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

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/relinked_steps.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\relinked_steps.py#L59): Operation `links_code_of`: No observation or step reaches the public operation 'links_code_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/relinked_steps.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\relinked_steps.py#L88): Operation `holds_a_name`: No observation or step reaches the public operation 'holds_a_name', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/stories/model/relinked_steps.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\model\relinked_steps.py#L99): Operation `links_terms_of`: No observation or step reaches the public operation 'links_terms_of', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L228)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L229)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L230)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)
