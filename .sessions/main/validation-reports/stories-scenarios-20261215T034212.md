# Graph rule validation

**Generated:** 2026-12-15 03:42:19 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261215T034212\graph.json`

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
- `harness/installation`
- `harness/mcp`
- `harness/metrics`
- `harness/process`
- `scripts`
- `space`
- `space/.context`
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

**Total graph violations:** 13
**Rules with graph hits:** 2
**Candidates for the judge to read:** 8. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L253): Given `given the code format is active for a practice whose nodes cannot yet write their code lines`: Step 'the code format is active for a practice whose nodes cannot yet write their code lines' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L254): When `when the **Agent** moves one of its nodes`: Step 'the **Agent** moves one of its nodes' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L255): Then `then the chat is sent a ++Failed Write++ naming the move, the code format and the file`: Step 'the chat is sent a ++Failed Write++ naming the move, the code format and the file' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L256): Then `and the ++Change Log++ keeps the move until the code format passes it`: Step 'the ++Change Log++ keeps the move until the code format passes it' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L260): Given `given the code format is active for the UX practice, and html is on for its mockups, none of which shows the screen *Catalog*`: Step 'the code format is active for the UX practice, and html is on for its mockups, none of which shows the screen *Catalog*' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L261): When `when the **Agent** renames the screen *Catalog* through its node tool`: Step 'the **Agent** renames the screen *Catalog* through its node tool' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L262): Then `then the html format has passed the rename in the ++Change Log++, with nothing to write`: Step 'the html format has passed the rename in the ++Change Log++, with nothing to write' does not name a domain concept (FailuresTold, CodeProject, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, OrderMaker, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderMaker, OrderFactory, OrderFactory, OrderFactory, OrderFactory, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.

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

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L24): Given `and `{file}` holds the {node} on its own lines`: Given '`{file}` holds the {node} on its own lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L57): Given `and `story_tests/sell-books/fill-cart/add-book/add_book_story.test.ts` holds the story *Add Book* and its scenarios *Add one book* and *Add two books*, a blank line between them, beside the scenarios file that names them`: Given '`story_tests/sell-books/fill-cart/add-book/add_book_story.test.ts` holds the story *Add Book* and its scenarios *Add one book* and *Add two books*, a blank line between them, beside the scenarios file that names them' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L253): Given `given the code format is active for a practice whose nodes cannot yet write their code lines`: Given 'the code format is active for a practice whose nodes cannot yet write their code lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L217)

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L261): When `when the **Agent** renames the screen *Catalog* through its node tool`: When step 'the **Agent** renames the screen *Catalog* through its node tool' names a UI gesture; state the domain intent instead.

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

### `target-names-its-dataset`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:386](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L386)

**Graph violations:** 10

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L31): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L69): When `when the **Agent** {edit} the {node} through its node tool`: When 'when the **Agent** {edit} the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L89): When `when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool, naming it by its card`: When 'when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool, naming it by its card' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L119): When `when the **Agent** {edit} the {block} through its node tool`: When 'when the **Agent** {edit} the {block} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L151): When `when the **Agent** {edit} the {node} through its node tool, naming it by `{named}``: When 'when the **Agent** {edit} the {node} through its node tool, naming it by `{named}`' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L180): When `when the **Agent** {edit} the factory *OrderFactory* through its node tool, naming it by `ordering/order/order.py``: When 'when the **Agent** {edit} the factory *OrderFactory* through its node tool, naming it by `ordering/order/order.py`' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L209): When `when the **Agent** {edit} the {node} through its node tool, naming it by `ordering/order/order.py``: When 'when the **Agent** {edit} the {node} through its node tool, naming it by `ordering/order/order.py`' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L226): When `when the **Agent** {edit} the {block} through its node tool, naming it by the realization`: When 'when the **Agent** {edit} the {block} through its node tool, naming it by the realization' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L254): When `when the **Agent** moves one of its nodes`: When 'when the **Agent** moves one of its nodes' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L261): When `when the **Agent** renames the screen *Catalog* through its node tool`: When 'when the **Agent** renames the screen *Catalog* through its node tool' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
