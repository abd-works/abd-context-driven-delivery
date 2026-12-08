# Graph rule validation

**Generated:** 2026-12-08 20:39:49 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261208T203710\graph.json`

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
- `story_tests/review-generated-work-in-file-viewer`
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

**Total graph violations:** 9
**Rules with graph hits:** 4
**AI rules in scope:** 30

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:190](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L190)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L191)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L192)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L193)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L194)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L195)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L196)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L197)

### `main-flow-first`

Rule text: [stories/stories.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L198)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L199)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L200)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L201)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L92): Given `given the person just queued the pasted draft ++outstanding items++ with Windows line endings and trailing spaces`: Given 'the person just queued the pasted draft ++outstanding items++ with Windows line endings and trailing spaces' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L202)

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L204)

### `expressive-system-interactions`

Rule text: [stories/stories.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L205)

### `and-chaining`

Rule text: [stories/stories.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L206)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L207)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L208)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L209)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L210)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L211)

### `then-observes-an-example`

Rule text: [stories/stories.md:212](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L212)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L321): Given `given the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b), given to ++Spark++, whose theme is ++Runs the tiers++`: Step "the chat's prompt queue holds ++Write the scenarios++ (a), done, then ++Run the unit tier++ (b), given to ++Spark++, whose theme is ++Runs the tiers++" says only that the chat's prompt queue holds write the scenarios (a), done, then run the unit tier (b), given to spark, whose theme is the example 'Runs the tiers'; say in domain words what the chat's prompt queue holds write the scenarios (a), done, then run the unit tier (b), given to spark, whose theme holds or is, so a reader can follow the step without opening the example.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-queue-in-one-call/create-bot-with-its-items/create_bot_with_its_items_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-queue-in-one-call\create-bot-with-its-items\create_bot_with_its_items_story.test.md#L16): Given `given the chat's prompt queue holds ++Run the heavy tier++ given to ++Spark++, whose theme is ++Runs the tiers++`: Step "the chat's prompt queue holds ++Run the heavy tier++ given to ++Spark++, whose theme is ++Runs the tiers++" says only that the chat's prompt queue holds run the heavy tier given to spark, whose theme is the example 'Runs the tiers'; say in domain words what the chat's prompt queue holds run the heavy tier given to spark, whose theme holds or is, so a reader can follow the step without opening the example.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-queue-in-one-call/load-queue-from-file/load_queue_from_file_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-queue-in-one-call\load-queue-from-file\load_queue_from_file_story.test.md#L10): Then `then the queue holds only ++Run the heavy tier++, given to ++Spark++, whose theme is ++Runs the tiers++`: Step 'the queue holds only ++Run the heavy tier++, given to ++Spark++, whose theme is ++Runs the tiers++' says only that the queue holds only run the heavy tier, given to spark, whose theme is the example 'Runs the tiers'; say in domain words what the queue holds only run the heavy tier, given to spark, whose theme holds or is, so a reader can follow the step without opening the example.

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L167): Scenario `Keep a queued draft's image beside its prompt`: Scenario "Keep a queued draft's image beside its prompt" of the Person's story 'Attach Images To Queued Prompt' has no When in which the Person acts ('the queue attaches ++screenshot.png++ to ++Write the scenarios++'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L174): Scenario `Refuse an image for a prompt the queue does not hold`: Scenario 'Refuse an image for a prompt the queue does not hold' of the Person's story 'Attach Images To Queued Prompt' has no When in which the Person acts ('the queue attaches ++screenshot.png++ to ++missing prompt++'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L261): Scenario `Keep a card's text when the changed text is only spaces`: Scenario "Keep a card's text when the changed text is only spaces" of the Person's story 'Edit Queued Prompt' has no When in which the Person acts ('the text of b is changed to only spaces'); merge it into a scenario the Person acts in, or move it to a system story.

### `code-steps-invoke-code`

Rule text: [stories/stories.md:369](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L369)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L192): When `when the person sends Fix the Files app`: When 'when the person sends Fix the Files app' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/queue-prompts-for-later/build-prompt-queue/build_prompt_queue_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\queue-prompts-for-later\build-prompt-queue\build_prompt_queue_story.test.md#L199): When `when the person opens the prompt queue`: When 'when the person opens the prompt queue' calls nothing: call the domain operation it tests in the step.
