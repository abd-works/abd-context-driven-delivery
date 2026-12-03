# Graph rule validation

**Generated:** 2026-12-02 23:08:33 UTC
**Project:** abd-cdd-every-view-reads-the-kno
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-every-view-reads-the-kno\.sessions\every-view-reads-the-knowledge-graph\.context\checked-graphs\stories-acceptance-tests-20261202T230312\graph.json`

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

**Total graph violations:** 28
**Rules with graph hits:** 7
**AI rules in scope:** 42

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `examples-declare-seed-vs-interaction`

Rule text: [stories/stories.md:324](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L324)

### `shared-example-fixtures`

Rule text: [stories/stories.md:325](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L325)

### `seed-state-at-its-real-owner`

Rule text: [stories/stories.md:326](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L326)

### `missed-screen-change-tested-at-its-owner`

Rule text: [stories/stories.md:327](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L327)

### `every-step-captured`

Rule text: [stories/stories.md:328](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L328)

### `separate-test-controls-from-production-contracts`

Rule text: [stories/stories.md:329](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L329)

### `system-stubs-domain-real`

Rule text: [stories/stories.md:330](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L330)

### `assert-domain-behavior-not-seeded-state`

Rule text: [stories/stories.md:331](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L331)

### `infrastructure-in-lifecycle-hooks`

Rule text: [stories/stories.md:332](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L332)

### `inline-simple-gwt-bodies`

Rule text: [stories/stories.md:333](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L333)

### `domain-operations-inline-in-steps`

Rule text: [stories/stories.md:334](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L334)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:335](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L335)

### `extract-assertion-helper`

Rule text: [stories/stories.md:336](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L336)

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

### `and-chaining`

Rule text: [stories/stories.md:182](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L182)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L61): Scenario `Show only the opening of a ticket's text, with a link to its file`: Scenario "Show only the opening of a ticket's text, with a link to its file" ends after When without a Then; add Then or chain with And.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L219): Scenario `Keep a backlog item below the one it was dropped on`: Scenario 'Keep a backlog item below the one it was dropped on' ends after When without a Then; add Then or chain with And.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L239): Scenario `Make a backlog item the child of the one it was dropped in the middle of`: Scenario 'Make a backlog item the child of the one it was dropped in the middle of' ends after When without a Then; add Then or chain with And.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L259): Scenario `Take a child out of its parent onto the Backlog`: Scenario 'Take a child out of its parent onto the Backlog' ends after When without a Then; add Then or chain with And.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L139): Example `CHECKOUT_FLOW_TEXT`: Example 'CHECKOUT_FLOW_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L139): Example `CHECKOUT_FLOW_TEXT`: Example 'CHECKOUT_FLOW_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L153): Example `EDITED_CHECKOUT_FLOW_TEXT`: Example 'EDITED_CHECKOUT_FLOW_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L218): Example `CONFIRM_ORDER_TEXT`: Example 'CONFIRM_ORDER_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L218): Example `CONFIRM_ORDER_TEXT`: Example 'CONFIRM_ORDER_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L218): Example `EDITED_CONFIRM_ORDER_TEXT`: Example 'EDITED_CONFIRM_ORDER_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L579): Example `BILLING_TAG`: Example 'BILLING_TAG' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L595): Example `URGENT_TAG`: Example 'URGENT_TAG' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:177](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L177)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L221): Given `and confirm-order's text is Show the order and take the payment.`: Given "confirm-order's text is Show the order and take the payment." names Payment before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:191](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L191)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L61): Scenario `Show only the opening of a ticket's text, with a link to its file`: Scenario "Show only the opening of a ticket's text, with a link to its file" of the Person's story 'Edit Ticket Text' has no When in which the Person acts ('let opened: Locator'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L219): Scenario `Keep a backlog item below the one it was dropped on`: Scenario 'Keep a backlog item below the one it was dropped on' of the Person's story 'Reorder Tickets In Column' has no When in which the Person acts ("const titles = ['Gift cards', 'Returns and refunds']"); merge it into a scenario the Person acts in, or move it to a system story.

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:175](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L175)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L236): Story `Nest Backlog Items`: Story 'Nest Backlog Items' has scenarios in story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts and is not on the story map; add it to the map or name the story the scenarios belong to.

### `scenarios-shape`

Rule text: a graph rule, written in no practice document

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L61): Scenario `Show only the opening of a ticket's text, with a link to its file`: Scenario "Show only the opening of a ticket's text, with a link to its file" is missing required phase(s): Then.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L219): Scenario `Keep a backlog item below the one it was dropped on`: Scenario 'Keep a backlog item below the one it was dropped on' is missing required phase(s): Then.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L239): Scenario `Make a backlog item the child of the one it was dropped in the middle of`: Scenario 'Make a backlog item the child of the one it was dropped in the middle of' is missing required phase(s): Then.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain-tickets.story.ui.spec.ts](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain-tickets.story.ui.spec.ts#L259): Scenario `Take a child out of its parent onto the Backlog`: Scenario 'Take a child out of its parent onto the Backlog' is missing required phase(s): Then.

### `then-observes-an-example`

Rule text: [stories/stories.md:187](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L187)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L216): Then `then the Files app opens .sessions/_backlog/gift-cards.md`: Then 'the Files app opens .sessions/_backlog/gift-cards.md' observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L511): Then `then that chat's prompt is filled with one message holding the comment Split out the invoices`: Then "that chat's prompt is filled with one message holding the comment Split out the invoices" observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L512): Then `and billing-report shows the comment as sent`: Then 'billing-report shows the comment as sent' observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L532): Then `then the chat's prompt is filled with one message holding the comment Split out the refunds, once it checks in again`: Then "the chat's prompt is filled with one message holding the comment Split out the refunds, once it checks in again" observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L533): Then `and checkout-flow shows the comment as sent`: Then 'checkout-flow shows the comment as sent' observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L549): Then `then a toast says No chat works on checkout-flow yet: open its chat from its card, or pick one in the chat list.`: Then 'a toast says No chat works on checkout-flow yet: open its chat from its card, or pick one in the chat list.' observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L550): Then `and the chat receives nothing`: Then 'the chat receives nothing' observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-cdd-every-view-reads-the-kno\story_tests\move-work-forward-on-session-board\maintain-tickets\maintain_tickets_story.test.md#L551): Then `and checkout-flow shows the comment as not sent`: Then 'checkout-flow shows the comment as not sent' observes no Example, though a model is written for its area of the story map; name an example in it, or in a Given of its scenario or of its story's Background.
