# Graph rule validation

**Generated:** 2026-11-28 18:35:24 UTC
**Project:** nostalgic-mclaren-b1ae7c
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-hardening-20261128T183439\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.context`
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
- `space`
- `space/kanban`
- `space/repo`
- `space/session`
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
- `tools/echo`
- `tools/error_display`
- `tools/granola`
- `tools/prompt_log`
- `tools/prompt_notify`
- `tools/prompt_queue`
- `tools/sub_agent`

## Summary

**No graph rule ran on:** `.sessions/main/exploratory-testing/coverage-themes.md`, `.sessions/main/exploratory-testing/charters.md`, `.sessions/main/exploratory-testing/reports/final-report.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 36

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `themes-confirmed-by-the-person`

Rule text: [tdd/tdd.md:256](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L256)

### `scope-is-what-the-release-changed`

Rule text: [tdd/tdd.md:257](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L257)

### `one-robot-per-theme`

Rule text: [tdd/tdd.md:258](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L258)

### `every-theme-has-a-robot-report`

Rule text: [tdd/tdd.md:259](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L259)

### `defects-reported-as-found`

Rule text: [tdd/tdd.md:260](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L260)

### `defects-fixed-by-a-robot-per-code-area`

Rule text: [tdd/tdd.md:261](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L261)

### `every-defect-triaged`

Rule text: [tdd/tdd.md:262](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L262)

### `one-commit-per-defect-fix`

Rule text: [tdd/tdd.md:263](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L263)

### `regression-after-exploratory-testing`

Rule text: [tdd/tdd.md:266](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L266)

### `every-story-run-at-e2e`

Rule text: [tdd/tdd.md:267](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L267)

### `every-story-judged-against-the-last-release`

Rule text: [tdd/tdd.md:268](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L268)

### `observable-behavior`

Rule text: [bdd/bdd.md:109](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L109)

### `domain-practice-alignment`

Rule text: [bdd/bdd.md:110](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L110)

### `usage-order-behaviors`

Rule text: [bdd/bdd.md:111](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L111)

### `describe-is-subject-not-internal`

Rule text: [bdd/bdd.md:112](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L112)

### `describe-is-plain-english`

Rule text: [bdd/bdd.md:113](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L113)

### `shared-describe-subject`

Rule text: [bdd/bdd.md:114](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L114)

### `state-not-when`

Rule text: [bdd/bdd.md:115](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L115)

### `nest-by-enabling-events`

Rule text: [bdd/bdd.md:116](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L116)

### `context-setup-expresses-state`

Rule text: [bdd/bdd.md:117](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L117)

### `full-surface-coverage`

Rule text: [bdd/bdd.md:118](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L118)

### `scan-fixture-pair`

Rule text: [bdd/bdd.md:119](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L119)

### `themes-confirmed-by-the-person`

Rule text: [tdd/tdd.md:256](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L256)

### `scope-is-what-the-release-changed`

Rule text: [tdd/tdd.md:257](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L257)

### `one-robot-per-theme`

Rule text: [tdd/tdd.md:258](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L258)

### `every-theme-has-a-robot-report`

Rule text: [tdd/tdd.md:259](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L259)

### `defects-reported-as-found`

Rule text: [tdd/tdd.md:260](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L260)

### `defects-fixed-by-a-robot-per-code-area`

Rule text: [tdd/tdd.md:261](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L261)

### `every-defect-triaged`

Rule text: [tdd/tdd.md:262](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L262)

### `one-commit-per-defect-fix`

Rule text: [tdd/tdd.md:263](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L263)

### `regression-after-exploratory-testing`

Rule text: [tdd/tdd.md:266](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L266)

### `every-story-run-at-e2e`

Rule text: [tdd/tdd.md:267](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L267)

### `every-story-judged-against-the-last-release`

Rule text: [tdd/tdd.md:268](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L268)

## Judgment — `.sessions/main/exploratory-testing/reports/final-report.md`

### `every-story-judged-against-the-last-release` — Fail
- final-report.md:1 `Regression run`: no e2e run was ever accepted, so no v1.2.1 baseline exists. Screens were judged on their own and the person has not yet accepted any run, so the release is not ready under this rule.

### `every-story-run-at-e2e` — Fail
- final-report.md:1 `Regression run`: only the six sub-epics with browser story tests ran. Three of them capture no screens, and stories with no browser test at all had no e2e run.

### `defects-fixed-by-a-robot-per-code-area` — Fail
- final-report.md:1 `Confirmed, not fixed: no fixer owns the code`: gizmo-05 (space/repo) and bolt-01 (harness/apps) have no fixing robot assigned, since no charter's fixer owns those files.

### `every-defect-triaged` — Fail
- final-report.md:1 `Confirmed, not fixed`: gizmo-05 has no triage section; bolt-01 is triaged but has no scenario or failing test, because no fixer owns its code.

Passes: `themes-confirmed-by-the-person` (status line in coverage-themes.md, confirmed before any robot started), `scope-is-what-the-release-changed` (each theme names its commits), `one-robot-per-theme` (seven cards, seven robots, seven sandboxes and CDD_HOMEs), `every-theme-has-a-robot-report` (seven reports in reports/), `defects-reported-as-found` (46 files, each queued as a [defect] card when found), `one-commit-per-defect-fix` (one commit per fixed defect on each fixer branch), `regression-after-exploratory-testing` (run on c2d40710c and later, after every fix was merged). The BDD spec rules (`observable-behavior` through `scan-fixture-pair`) judge specs; these markdown files hold none, so they do not apply.
