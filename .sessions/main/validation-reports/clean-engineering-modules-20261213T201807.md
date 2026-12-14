# Graph rule validation

**Generated:** 2026-12-13 20:18:27 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-modules-20261213T201807\graph.json`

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

**Total graph violations:** 1133
**Rules with graph hits:** 28
**Candidates for the judge to read:** 1671. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**Accepted violations left out:** 1. A person accepted them as they are, in `.context/violations-accepted.json`; do not report them again.
**AI rules in scope:** 1

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:156](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L156)

**Graph violations:** 40

- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions](C:\dev\abd-context-driven-delivery\cdd_guidance\actions#L1): Module `actions`: Module 'actions' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/actions](C:\dev\abd-context-driven-delivery\cdd_guidance\actions#L1): Module `actions`: Module 'actions' imports 'space/repo', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/agent_bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\agent_bdd#L1): Module `agent_bdd`: Module 'agent_bdd' card names the dependency 'harness/guidance', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/agent_bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\agent_bdd#L1): Module `agent_bdd`: Module 'agent_bdd' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/bdd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd#L1): Module `bdd`: Module 'bdd' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering#L1): Module `clean_engineering`: Module 'clean_engineering' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering#L1): Module `clean_engineering`: Module 'clean_engineering' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/annotations', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/installation', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\reading#L1): Module `reading`: Module 'reading' imports 'harness/markdown', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'harness/annotations', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd#L1): Module `ddd`: Module 'ddd' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/reading](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\reading#L1): Module `reading`: Module 'reading' imports 'harness/guidance', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/catalog_generator', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/stories](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories#L1): Module `stories`: Module 'stories' imports 'harness/design_canvas', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'cdd_guidance/practices/source_code', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/mcp', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ux#L1): Module `ux`: Module 'ux' imports 'harness/release', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat](C:\dev\abd-context-driven-delivery\harness\chat#L1): Module `chat`: Module 'chat' card names 'WorkQueue' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/chat](C:\dev\abd-context-driven-delivery\harness\chat#L1): Module `chat`: Module 'chat' card names 'HandedWork' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/diagnostics](C:\dev\abd-context-driven-delivery\harness\diagnostics#L1): Module `diagnostics`: Module 'diagnostics' imports 'harness/git', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/e2e_review](C:\dev\abd-context-driven-delivery\harness\e2e_review#L1): Module `e2e_review`: Module 'e2e_review' card names the dependency 'harness/graph', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/drawio', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/git', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph](C:\dev\abd-context-driven-delivery\harness\graph#L1): Module `graph`: Module 'graph' imports 'harness/whiteboard', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/guidance](C:\dev\abd-context-driven-delivery\harness\guidance#L1): Module `guidance`: Module 'guidance' imports 'harness/process', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/installation](C:\dev\abd-context-driven-delivery\harness\installation#L1): Module `installation`: Module 'installation' imports 'harness/git', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/whiteboard](C:\dev\abd-context-driven-delivery\harness\whiteboard#L1): Module `whiteboard`: Module 'whiteboard' card names the dependency 'harness/installation', which its code does not import. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/kanban](C:\dev\abd-context-driven-delivery\space\kanban#L1): Module `kanban`: Module 'kanban' card names 'ViolationPrompts' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/repo](C:\dev\abd-context-driven-delivery\space\repo#L1): Module `repo`: Module 'repo' imports 'harness/graph', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' card names 'StoryTestCode' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' imports 'space/session', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' imports 'space/session/practices', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/validation](C:\dev\abd-context-driven-delivery\space\session\validation#L1): Module `validation`: Module 'validation' imports 'space/repo', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/validation](C:\dev\abd-context-driven-delivery\space\session\validation#L1): Module `validation`: Module 'validation' imports 'space/session/files', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [tools](C:\dev\abd-context-driven-delivery\tools#L1): Module `tools`: Module 'tools' card names 'StageCounts' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
