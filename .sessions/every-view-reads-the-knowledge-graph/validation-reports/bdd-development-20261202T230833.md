# Graph rule validation

**Generated:** 2026-12-02 23:13:41 UTC
**Project:** abd-cdd-every-view-reads-the-kno
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-every-view-reads-the-kno\.sessions\every-view-reads-the-knowledge-graph\.context\checked-graphs\bdd-development-20261202T230833\graph.json`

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

**Total graph violations:** 17
**Rules with graph hits:** 1
**AI rules in scope:** 47

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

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

### `hierarchy-preservation`

Rule text: [bdd/bdd.md:250](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L250)

### `red-then-green`

Rule text: [bdd/bdd.md:330](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L330)

### `minimum-green-code-minimalism-least-production-code-that-makes-this-assertion-pass-refactor-only-while-green`

Rule text: a graph rule, written in no practice document

### `one-signature-at-a-time`

Rule text: [bdd/bdd.md:332](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L332)

### `one-assertion-per-test`

Rule text: [bdd/bdd.md:333](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L333)

**Graph violations:** 17

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L47): Observation `Show a ticket's text from its session file`: Observation "Show a ticket's text from its session file" has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L82): Observation `Edit a ticket's text`: Observation "Edit a ticket's text" has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L100): Observation `Write the text file for a ticket that has none`: Observation 'Write the text file for a ticket that has none' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L119): Observation `Edit a backlog item's text`: Observation "Edit a backlog item's text" has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L153): Observation `Edit a child's text inside its parent`: Observation "Edit a child's text inside its parent" has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L239): Observation `Make a backlog item the child of the one it was dropped in the middle of`: Observation 'Make a backlog item the child of the one it was dropped in the middle of' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L259): Observation `Take a child out of its parent onto the Backlog`: Observation 'Take a child out of its parent onto the Backlog' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L299): Observation `Refuse to delete a ticket the board does not have`: Observation 'Refuse to delete a ticket the board does not have' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L326): Observation `Delete a backlog item and its file`: Observation 'Delete a backlog item and its file' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L347): Observation `Delete a parent backlog item with its children`: Observation 'Delete a parent backlog item with its children' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L367): Observation `Delete a child backlog item, keeping its parent`: Observation 'Delete a child backlog item, keeping its parent' has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L393): Observation `Tag a ticket's session`: Observation "Tag a ticket's session" has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L409): Observation `Add a second tag`: Observation 'Add a second tag' has 2 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L437): Observation `Comment on a ticket and send it to the chat`: Observation 'Comment on a ticket and send it to the chat' has 5 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L469): Observation `Send a ticket's comment to the chat that has its session open`: Observation "Send a ticket's comment to the chat that has its session open" has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L496): Observation `Send a ticket's comment to its chat after the cdd server restarted`: Observation "Send a ticket's comment to its chat after the cdd server restarted" has 3 expects; use one outcome per it.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L524): Observation `Ask for a chat when a ticket's comment has none to go to`: Observation "Ask for a chat when a ticket's comment has none to go to" has 4 expects; use one outcome per it.

### `layer-isolation`

Rule text: [bdd/bdd.md:334](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L334)

### `context-sharing`

Rule text: [bdd/bdd.md:335](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L335)

### `oo-api-design`

Rule text: [bdd/bdd.md:336](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L336)

### `honors-documented-surface-contracts`

Rule text: [bdd/bdd.md:337](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\bdd\bdd.md#L337)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:149](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L149)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:150](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L150)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:151](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L151)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:152](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L152)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:153](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L153)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:154](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L154)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:155](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L155)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:156](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L156)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:157](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L157)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:160](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L160)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:161](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L161)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:162](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L162)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:163](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L163)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:164](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L164)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:165](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L165)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:166](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L166)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:167](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L167)

### `budget-never-raised`

Rule text: [tdd/tdd.md:168](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L168)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:171](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L171)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:172](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L172)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:175](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L175)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:176](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L176)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:177](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L177)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:178](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L178)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:179](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L179)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:180](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L180)

### `act-follows-the-realization`

Rule text: [tdd/tdd.md:204](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\tdd\tdd.md#L204)
