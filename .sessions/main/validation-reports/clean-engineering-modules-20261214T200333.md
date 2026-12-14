# Graph rule validation

**Generated:** 2026-12-14 20:03:41 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-modules-20261214T200333\graph.json`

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
- `story_tests/move-work-forward-on-board`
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

**Total graph violations:** 15
**Rules with graph hits:** 5
**Candidates for the judge to read:** 8. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 22

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `domain-nouns-only`

Rule text: [clean_engineering/clean_engineering.md:140](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L140)

### `named-seam-and-constraint`

Rule text: [clean_engineering/clean_engineering.md:141](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L141)

### `high-cohesion`

Rule text: [clean_engineering/clean_engineering.md:142](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L142)

### `no-module-per-class`

Rule text: [clean_engineering/clean_engineering.md:143](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L143)

### `single-boundary`

Rule text: [clean_engineering/clean_engineering.md:144](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L144)

### `deep-module`

Rule text: [clean_engineering/clean_engineering.md:148](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L148)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' exposes 96 of its 274 methods to other modules, more than the 95 that 35% allows; they are the public methods of its 16 public classes of 43: CommentSubject, FileComment, FileComments, FileEntry, FileManager, FileText, Publication, FileViewFilter, SessionExplorer, FileCallout, FileTooLongToShowError, RuleReads, SessionFile, EmptyPathNamedError, NamedPathNotFoundError, SessionFiles. Hide more behind fewer public methods.
- [X] **ERROR** **[graph rule]** - [space/session/practices](C:\dev\abd-context-driven-delivery\space\session\practices#L1): Module `practices`: Module 'practices' exposes 70 of its 154 methods to other modules, more than the 53 that 35% allows; they are the public methods of its 6 public classes of 16: FileListing, FormatGroup, GuidanceSelection, FidelitySessionOutput, PracticeSessionOutput, SessionPractices. Hide more behind fewer public methods.

### `abstraction-focus`

Rule text: [clean_engineering/clean_engineering.md:149](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L149)

### `language-opens-the-card`

Rule text: [clean_engineering/clean_engineering.md:150](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L150)

### `purpose-before-mechanism`

Rule text: [clean_engineering/clean_engineering.md:151](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L151)

### `public-seam-only`

Rule text: [clean_engineering/clean_engineering.md:152](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L152)

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

### `general-purpose-surface`

Rule text: [clean_engineering/clean_engineering.md:154](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L154)

### `temporal-independence`

Rule text: [clean_engineering/clean_engineering.md:155](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L155)

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:156](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L156)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [space/kanban](C:\dev\abd-context-driven-delivery\space\kanban#L1): Module `kanban`: Module 'kanban' card names 'ViolationPrompts' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' card names 'StoryTestCode' in its seam, which no class in the module declares. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' imports 'space/session', which its card does not name among its dependencies. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files' imports 'space/session/practices', which its card does not name among its dependencies. *(outside the paths this validate was given)*

### `one-way-deps`

Rule text: [clean_engineering/clean_engineering.md:160](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L160)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Circular import: 'session' imports 'files', which imports back into 'session' through a cycle of 4 modules; dependencies must flow one way.
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Circular import: 'session' imports 'practices', which imports back into 'session' through a cycle of 4 modules; dependencies must flow one way.
- [X] **ERROR** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Circular import: 'session' imports 'validation', which imports back into 'session' through a cycle of 4 modules; dependencies must flow one way.
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Circular import: 'files' imports 'session', which imports back into 'files' through a cycle of 4 modules; dependencies must flow one way.
- [X] **ERROR** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Circular import: 'files' imports 'practices', which imports back into 'files' through a cycle of 4 modules; dependencies must flow one way.
- [X] **ERROR** **[graph rule]** - [space/session/practices](C:\dev\abd-context-driven-delivery\space\session\practices#L1): Module `practices`: Circular import: 'practices' imports 'files', which imports back into 'practices' through a cycle of 4 modules; dependencies must flow one way.
- [X] **ERROR** **[graph rule]** - [space/session/practices](C:\dev\abd-context-driven-delivery\space\session\practices#L1): Module `practices`: Circular import: 'practices' imports 'validation', which imports back into 'practices' through a cycle of 4 modules; dependencies must flow one way.

### `depend-toward-stability`

Rule text: [clean_engineering/clean_engineering.md:161](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L161)

**Candidates for the judge to read:** 8

- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'chat', which 5 modules import: 'session' now changes whenever 'chat' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'files_app', which 1 module imports: 'session' now changes whenever 'files_app' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'space', which 2 modules import: 'session' now changes whenever 'space' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'repo', which 5 modules import: 'session' now changes whenever 'repo' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'files', which 5 modules import: 'session' now changes whenever 'files' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'practices', which 3 modules import: 'session' now changes whenever 'practices' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session](C:\dev\abd-context-driven-delivery\space\session#L1): Module `session`: Module 'session', which 6 modules import, imports 'validation', which 5 modules import: 'session' now changes whenever 'validation' does, and the 6 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'session'.
- [?] **CANDIDATE** **[graph rule]** - [space/session/files](C:\dev\abd-context-driven-delivery\space\session\files#L1): Module `files`: Module 'files', which 5 modules import, imports 'practices', which 3 modules import: 'files' now changes whenever 'practices' does, and the 5 modules that import it change with it. Read whether this is deliberate, such as a small helper that seldom changes; if it is not, turn the dependency round or move what both need into 'files'.

### `extensions-live-with-the-domain`

Rule text: [clean_engineering/clean_engineering.md:162](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L162)

### `low-coupling`

Rule text: [clean_engineering/clean_engineering.md:163](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L163)

### `layer-separation`

Rule text: [clean_engineering/clean_engineering.md:164](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L164)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices](C:\dev\abd-context-driven-delivery\space\session\practices#L1): Module `practices`: Module 'practices' has a file with a maintainability index of 5.8 (0 to 100; higher is easier to change), in space/session/practices/practice_session_output.py, under the limit of 20. Split the file, and take its longest and most branching functions apart first: size and branching are what lower the index most.

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices](C:\dev\abd-context-driven-delivery\space\session\practices#L1): Module `practices`: Module 'practices' has classes whose total complexity averages 35 (the paths through all a class's methods, added up), over the limit of 15. Take the branching out of its most complex classes, into classes of their own or into data a smaller method looks up.
