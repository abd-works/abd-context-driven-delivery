# Graph rule validation

**Generated:** 2026-12-04 16:22:59 UTC
**Project:** abd-cdd-every-view-reads-the-kno
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-every-view-reads-the-kno\.sessions\every-view-reads-the-knowledge-graph\.context\checked-graphs\stories-hardening-20261204T162258\graph.json`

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

**No graph rule ran on:** `.sessions/every-view-reads-the-knowledge-graph/exploratory-testing/coverage-themes.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 15

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `formats-share-identity`

Rule text: [stories/stories.md:27](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L27)

### `themes-confirmed-by-the-person`

Rule text: [tdd/tdd.md:258](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L258)

### `scope-is-what-the-release-changed`

Rule text: [tdd/tdd.md:259](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L259)

### `one-robot-per-theme`

Rule text: [tdd/tdd.md:260](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L260)

### `every-theme-has-a-robot-report`

Rule text: [tdd/tdd.md:261](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L261)

### `defects-reported-as-found`

Rule text: [tdd/tdd.md:262](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L262)

### `defects-fixed-by-a-robot-per-code-area`

Rule text: [tdd/tdd.md:263](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L263)

### `every-defect-triaged`

Rule text: [tdd/tdd.md:264](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L264)

### `one-commit-per-defect-fix`

Rule text: [tdd/tdd.md:265](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L265)

### `regression-after-exploratory-testing`

Rule text: [tdd/tdd.md:268](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L268)

### `every-story-run-at-e2e`

Rule text: [tdd/tdd.md:269](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L269)

### `every-story-judged-against-the-last-release`

Rule text: [tdd/tdd.md:270](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L270)

## Judgment — `.sessions/every-view-reads-the-knowledge-graph/exploratory-testing/coverage-themes.md`

### `themes-confirmed-by-the-person` — Fail
- coverage-themes.md:3 Status: the six themes are proposed with their evidence, but the person has not yet confirmed, dropped or added any; no robot may start until they do.

Passes: `scope-is-what-the-release-changed` (each theme names the commits behind it, all on this ticket since bed8e8e59), `read-all-source-context-in-full` (each theme names its commits and the sub-epics' story-test counts), `do-not-invent-requirements`, `vocabulary-traces-to-domain-source`. Not yet applicable at this step (no charters, robots, defects or regression run exist yet): `one-robot-per-theme`, `every-theme-has-a-robot-report`, `defects-reported-as-found`, `defects-fixed-by-a-robot-per-code-area`, `every-defect-triaged`, `one-commit-per-defect-fix`, `regression-after-exploratory-testing`, `every-story-run-at-e2e`, `every-story-judged-against-the-last-release`. `formats-share-identity`: the file holds no story-map nodes.
