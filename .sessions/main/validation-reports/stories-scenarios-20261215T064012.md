# Graph rule validation

**Generated:** 2026-12-15 06:40:31 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261215T064012\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/apps`
- `harness/chat`
- `harness/chat-ui`
- `harness/e2e_review`
- `harness/files_app`
- `harness/graph`
- `harness/guidance`
- `harness/mcp`
- `harness/metrics`
- `harness/process`
- `harness/whiteboard`
- `scripts`
- `scripts/names_exist`
- `space`
- `space/kanban`
- `space/session`
- `story_tests/author-story-maps`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
- `tools`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 34
**Rules with graph hits:** 4
**Candidates for the judge to read:** 7. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 31

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L205)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L206)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L207)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L208)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L209)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L210)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L211)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:212](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L212)

### `main-flow-first`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L219): Given `and confirm-order's text is Show the order and take the payment.`: Given "confirm-order's text is Show the order and take the payment." names Payment before its aggregate root BillingAccount; open with BillingAccount, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L217)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L196): Then `but the panes under it show nothing of ++billing-report++ yet`: But step should mark missing or absent state, not a consequence: 'the panes under it show nothing of ++billing-report++ yet'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L321): Then `but nothing is moved to .sessions/_archive`: But step should mark missing or absent state, not a consequence: 'nothing is moved to .sessions/_archive'.

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L14): When `when the Person presses + on Bolt's line`: When step "the Person presses + on Bolt's line" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L20): When `when the Person names the new session ++Pause button++`: When step 'the Person names the new session ++Pause button++' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L30): When `when the Person starts ++Pause button++ from the BACKLOG section`: When step 'the Person starts ++Pause button++ from the BACKLOG section' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/act-on-files-from-file-menu/act_on_files_from_file_menu_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\review-generated-work-in-file-windows\act-on-files-from-file-menu\act_on_files_from_file_menu_story.test.md#L24): When `when the Person right-clicks *notes.md* and chooses *Delete*`: When step 'the Person right-clicks *notes.md* and chooses *Delete*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/act-on-files-from-file-menu/act_on_files_from_file_menu_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\review-generated-work-in-file-windows\act-on-files-from-file-menu\act_on_files_from_file_menu_story.test.md#L45): When `when the Person deletes *board/link-in* from its menu and confirms`: When step 'the Person deletes *board/link-in* from its menu and confirms' names a UI gesture; state the domain intent instead.

### `expressive-system-interactions`

Rule text: [stories/stories.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L220)

### `and-chaining`

Rule text: [stories/stories.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L221)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L222)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L223)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:224](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L224)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:225](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L225)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:226](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L226)

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L227)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L231)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/show-and-fix-errors/send-error-to-chat-to-fix/send_error_to_chat_to_fix_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\show-and-fix-errors\send-error-to-chat-to-fix\send_error_to_chat_to_fix_story.test.md#L72): Scenario `Refuse a kind no failure has`: Scenario 'Refuse a kind no failure has' of the Person's story 'Send Error To Chat To Fix' has no When in which the Person acts ('a failure is described with the kind weather'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L232): Scenario `Start the ticket's new chat on the ticket's session`: Scenario "Start the ticket's new chat on the ticket's session" of the Person's story 'Switch Session' has no When in which the Person acts ('the main chat starts a new chat for billing-report in that worktree'); merge it into a scenario the Person acts in, or move it to a system story.

### `target-names-its-dataset`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:386](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L386)

**Graph violations:** 30

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L235): When `when the main chat starts a new chat for billing-report in that worktree`: When 'when the main chat starts a new chat for billing-report in that worktree' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L242): When `when a chat in that worktree switches session, naming no session, main, or another ticket`: When 'when a chat in that worktree switches session, naming no session, main, or another ticket' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L253): When `when a chat switches to billng-report`: When 'when a chat switches to billng-report' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L257): When `when the chat switches to billng-report, asking for a new session`: When 'when the chat switches to billng-report, asking for a new session' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L267): When `when a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true)`: When 'when a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true)' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L331): When `when the session board draws billing-report's card and tiles`: When "when the session board draws billing-report's card and tiles" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L342): When `when the Person opens billing-report's files`: When "when the Person opens billing-report's files" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L344): When `when the Person moves billing-report to Specification`: When 'when the Person moves billing-report to Specification' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L353): When `when the Person turns Active session only off`: When 'when the Person turns Active session only off' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L362): When `when the Person opens the {pane}`: When 'when the Person opens the {pane}' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L379): When `when the Person switches to the session billing-report in the guidance panel`: When 'when the Person switches to the session billing-report in the guidance panel' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/work_in_a_session_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\work-in-a-session\work_in_a_session_story.test.md#L385): When `when the Person turns Active session only off in the guidance panel`: When 'when the Person turns Active session only off in the guidance panel' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L57): When `when the Person tries to add the item`: When 'when the Person tries to add the item' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L88): When `when the Person starts Gift cards`: When 'when the Person starts Gift cards' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L91): When `when the Person chooses src/visits as its workpath`: When 'when the Person chooses src/visits as its workpath' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L99): When `when the Person starts Returns and refunds on the whole repository`: When 'when the Person starts Returns and refunds on the whole repository' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L109): When `when the Person starts Sign up`: When 'when the Person starts Sign up' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L121): When `when the Person starts that idea`: When 'when the Person starts that idea' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L187): When `when the Person edits Gift cards' text to Sell gift cards at the till.`: When "when the Person edits Gift cards' text to Sell gift cards at the till." calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L220): When `when the Person edits confirm-order's text inside checkout-flow's card to Show the order, then take the payment.`: When "when the Person edits confirm-order's text inside checkout-flow's card to Show the order, then take the payment." calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L330): When `when the Person archives pet-visits`: When 'when the Person archives pet-visits' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L384): When `when the Person deletes pet-visits`: When 'when the Person deletes pet-visits' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L397): When `when the Person deletes pet-visits`: When 'when the Person deletes pet-visits' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L494): When `when the Person comments Split out the invoices on billing-report and sends it`: When 'when the Person comments Split out the invoices on billing-report and sends it' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L538): When `when the Person comments Split out the refunds on checkout-flow and sends it`: When 'when the Person comments Split out the refunds on checkout-flow and sends it' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L14): When `when the Person presses + on Bolt's line`: When "when the Person presses + on Bolt's line" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L23): When `when the Person confirms`: When 'when the Person confirms' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L30): When `when the Person starts ++Pause button++ from the BACKLOG section`: When 'when the Person starts ++Pause button++ from the BACKLOG section' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L37): When `when the Person picks the open ticket ++queue-fixes++`: When 'when the Person picks the open ticket ++queue-fixes++' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/share-queue-among-robots/open-session-for-robot/open_session_for_robot_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\share-queue-among-robots\open-session-for-robot\open_session_for_robot_story.test.md#L68): When `when the Person has not yet accepted that review`: When 'when the Person has not yet accepted that review' calls nothing: call the domain operation it tests in the step.

### `scenarios-shape`

Rule text: a graph rule, written in no practice document

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\move-work-forward-on-board\maintain-tickets\maintain_tickets_story.test.md#L137): Scenario `Show a ticket's text from its session file`: Scenario "Show a ticket's text from its session file" starts its steps again at *Given* "the ticket checkout-flow's session folder holds checkout-flow.md with the text Pay for the basket.", after its Then: a block of steps under a heading of its own inside a scenario, such as ##### Example:, is read as more steps of the scenario. Write it as a scenario of its own, or, when it runs the same steps with other values, as a row of an outline's Examples table.
