# Graph rule validation

**Generated:** 2026-12-10 19:14:14 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261210T190809\graph.json`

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

**Total graph violations:** 40
**Rules with graph hits:** 3
**Candidates for the judge to read:** 2. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L195): Given `and it shows *order.py* with lines 12 to 14 selected`: Given 'it shows *order.py* with lines 12 to 14 selected' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L202)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L74): Then `but *checkout-chat*'s queue does not`: But step should mark missing or absent state, not a consequence: "*checkout-chat*'s queue does not".
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L104): Given `but *billing-chat* has stopped checking in`: But step should mark missing or absent state, not a consequence: '*billing-chat* has stopped checking in'.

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

**Graph violations:** 23

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L71): Then `then the guidance panel shows *billing-chat* as the chat chosen`: Then 'the guidance panel shows *billing-chat* as the chat chosen' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L73): Then `then *billing-chat*'s queue holds the comment`: Then "*billing-chat*'s queue holds the comment" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L74): Then `but *checkout-chat*'s queue does not`: Then "*checkout-chat*'s queue does not" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L81): Then `then the guidance panel shows *checkout-chat* as the chat chosen`: Then 'the guidance panel shows *checkout-chat* as the chat chosen' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L87): Then `then within a second, with no press on the CDD Kanban, its chat picker shows *billing-chat*`: Then 'within a second, with no press on the CDD Kanban, its chat picker shows *billing-chat*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L93): Then `then the picker lists *billing-chat (busy)*`: Then 'the picker lists *billing-chat (busy)*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L99): Then `then the guidance panel says *No chat connected: load the cdd-board mod in a chat to send commands*`: Then 'the guidance panel says *No chat connected: load the cdd-board mod in a chat to send commands*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L106): Then `then nothing is sent, and the guidance panel says *Pick the chat to send to in the chat list first.*`: Then 'nothing is sent, and the guidance panel says *Pick the chat to send to in the chat list first.*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L108): Then `then the guidance panel shows *billing-chat* as the chat chosen`: Then 'the guidance panel shows *billing-chat* as the chat chosen' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L127): Then `then *checkout-chat*'s prompt holds */actions-sketch stories-story-map*, for the Person to edit and send`: Then "*checkout-chat*'s prompt holds */actions-sketch stories-story-map*, for the Person to edit and send" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L128): Then `and the guidance panel says *Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map*`: Then 'the guidance panel says *Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L135): Then `then *checkout-chat* receives the command */actions-sketch stories-story-map*`: Then '*checkout-chat* receives the command */actions-sketch stories-story-map*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L136): Then `and the guidance panel says *Sent to checkout-chat: /actions-sketch stories-story-map*`: Then 'the guidance panel says *Sent to checkout-chat: /actions-sketch stories-story-map*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L144): Then `then *checkout-chat*'s prompt holds {message}, for the Person to edit and send`: Then "*checkout-chat*'s prompt holds {message}, for the Person to edit and send" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L145): Then `but *checkout-chat* has not received it as a command`: Then '*checkout-chat* has not received it as a command' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L160): Then `then the CDD Kanban's *Send fixes directly* switch shows on`: Then "the CDD Kanban's *Send fixes directly* switch shows on" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L161): Then `and the File Explorer's switch shows on`: Then "the File Explorer's switch shows on" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L167): Then `then the guidance panel says *Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map It goes in when this turn ends.*`: Then 'the guidance panel says *Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map It goes in when this turn ends.*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L168): Then `and *checkout-chat*'s prompt receives it once the turn has ended`: Then "*checkout-chat*'s prompt receives it once the turn has ended" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L175): Then `then nothing is sent`: Then 'nothing is sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L176): Then `and the guidance panel says *Pick the chat to send to in the chat list first.*`: Then 'the guidance panel says *Pick the chat to send to in the chat list first.*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L190): Then `and the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt`: Then "the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L206): Then `and the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt`: Then "the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L138): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L184): Example `CHECKOUT_CHAT`: Example 'CHECKOUT_CHAT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L184): Example `CHECKOUT_CHAT`: Example 'CHECKOUT_CHAT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L184): Example `ORDER_CONTEXT_FILL`: Example 'ORDER_CONTEXT_FILL' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L184): Example `ORDER_CONTEXT_FILL`: Example 'ORDER_CONTEXT_FILL' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L184): Example `ORDER_FILE`: Example 'ORDER_FILE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L184): Example `ORDER_FILE`: Example 'ORDER_FILE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L192): Example `PLACE_CONTEXT_FILL`: Example 'PLACE_CONTEXT_FILL' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\send-work-to-chat\send_work_to_chat_story.test.md#L192): Example `PLACE_CONTEXT_FILL`: Example 'PLACE_CONTEXT_FILL' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
