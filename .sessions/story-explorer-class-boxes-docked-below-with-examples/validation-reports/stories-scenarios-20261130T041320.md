# Graph rule validation

**Generated:** 2026-11-30 04:18:21 UTC
**Project:** abd-cdd-story-explorer-class-box
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-story-explorer-class-box\.sessions\story-explorer-class-boxes-docked-below-with-examples\.context\checked-graphs\stories-scenarios-20261130T041320\graph.json`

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
**Rules with graph hits:** 5
**AI rules in scope:** 28

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:167](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L167)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:168](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L168)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:169](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L169)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:170](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L170)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:171](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L171)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L158): Scenario `A class card shows the model's words without their markdown marks`: Scenario "A class card shows the model's words without their markdown marks" names domain concepts ['Lines.'] but has no examples table.

### `reconcile-live-immediately`

Rule text: [stories/stories.md:172](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L172)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:173](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L173)

### `main-flow-first`

Rule text: [stories/stories.md:174](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L174)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:175](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L175)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:176](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L176)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:177](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L177)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L96): Given `given Activate Ticket's scenarios are in its scenarios file at line 12`: Given "Activate Ticket's scenarios are in its scenarios file at line 12" names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L223): Given `given the class model writes Line's definition and then `+ price: number`, with no rule`: Given "the class model writes Line's definition and then `+ price: number`, with no rule" names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L320): Given `given the class model writes Line's members with no `//` heading, since they all serve one concept`: Given "the class model writes Line's members with no `//` heading, since they all serve one concept" names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:178](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L178)

### `when-holds-the-operation`

Rule text: [stories/stories.md:179](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L179)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:180](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L180)

### `expressive-system-interactions`

Rule text: [stories/stories.md:181](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L181)

### `and-chaining`

Rule text: [stories/stories.md:182](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L182)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:183](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L183)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L37): Scenario `The explorer opens at the story, scenario and step it was sent to`: Scenario outline 'The explorer opens at the story, scenario and step it was sent to' needs more than two example rows (found 2).

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:184](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L184)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:185](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L185)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:186](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L186)

**Graph violations:** 11

- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L145): Given `given Add Book To Cart's step names the domain term ++Cart++, linked to the Cart heading of the bookshop's class model`: Step "Add Book To Cart's step names the domain term ++Cart++, linked to the Cart heading of the bookshop's class model" names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L146): When `when the Person opens the term ++Cart++ in the step`: Step 'the Person opens the term ++Cart++ in the step' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L163): When `when the Person opens the term ++Cart++ in a step`: Step 'the Person opens the term ++Cart++ in a step' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L179): When `when the Person opens the term ++Line++ in a step`: Step 'the Person opens the term ++Line++ in a step' names the domain terms ['Line'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L181): Then `and opening ++Cart++ again leaves one Cart box where it is`: Step 'opening ++Cart++ again leaves one Cart box where it is' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L217): When `when the Person opens the term ++Cart++ in a step`: Step 'the Person opens the term ++Cart++ in a step' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L224): When `when the Person opens the term ++Line++ in a step`: Step 'the Person opens the term ++Line++ in a step' names the domain terms ['Line'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L239): When `when the Person picks ${picked} and opens the term ++Cart++`: Step 'the Person picks ${picked} and opens the term ++Cart++' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L253): When `when the Person opens the term ++Cart++ in that step`: Step 'the Person opens the term ++Cart++ in that step' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L314): When `when the Person opens the term ++Cart++ in a step`: Step 'the Person opens the term ++Cart++ in a step' names the domain terms ['Cart'] without linking them to their headings in the domain model.
- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L321): When `when the Person opens the term ++Line++ in a step`: Step 'the Person opens the term ++Line++ in a step' names the domain terms ['Line'] without linking them to their headings in the domain model.

### `then-observes-an-example`

Rule text: [stories/stories.md:187](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L187)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:188](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L188)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:189](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L189)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:190](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L190)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:191](C:\dev\abd-cdd-story-explorer-class-box\cdd_guidance\practices\stories\stories.md#L191)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/explore-stories-in-story-ui/navigate-the-story-tree/navigate_the_story_tree_story.test.md](C:\dev\abd-cdd-story-explorer-class-box\story_tests\explore-stories-in-story-ui\navigate-the-story-tree\navigate_the_story_tree_story.test.md#L80): Scenario `The selected story scrolls into view`: Scenario 'The selected story scrolls into view' of the Story UI's story 'Keep The Selected Story In View' has no When in which the Story UI acts ("the selection moves to a story below the panel's edge"); merge it into a scenario the Story UI acts in, or move it to a system story.
