# Graph rule validation

**Generated:** 2026-12-07 21:52:25 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-scenarios-20261207T215042\graph.json`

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

**Total graph violations:** 49
**Rules with graph hits:** 2
**AI rules in scope:** 29

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L26)

### `formats-share-identity`

Rule text: [stories/stories.md:27](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L27)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:191](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L191)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:192](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L192)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:193](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L193)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:194](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L194)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:195](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L195)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:196](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L196)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:197](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L197)

### `main-flow-first`

Rule text: [stories/stories.md:198](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L198)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:199](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L199)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:200](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L200)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:201](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L201)

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L202)

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L204)

### `expressive-system-interactions`

Rule text: [stories/stories.md:205](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L205)

### `and-chaining`

Rule text: [stories/stories.md:206](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L206)

### `outline-requires-many-permutations`

Rule text: [stories/stories.md:207](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L207)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:208](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L208)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:209](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L209)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:210](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L210)

### `then-observes-an-example`

Rule text: [stories/stories.md:211](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L211)

**Graph violations:** 41

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L58): Then `then the File Explorer shows at the end of the row, the other panes giving it an equal share`: Then 'the File Explorer shows at the end of the row, the other panes giving it an equal share' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L59): Then `and it is on when the guidance page opens next time`: Then 'it is on when the guidance page opens next time' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L66): Then `then the Story UI leaves the row and its switch in the guidance panel is off`: Then 'the Story UI leaves the row and its switch in the guidance panel is off' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L67): Then `and the board and the Knowledge Graph app share the row`: Then 'the board and the Knowledge Graph app share the row' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L77): Then `then ${panes on} turn on`: Then '${panes on} turn on' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L78): Then `and their switches show ${practice}'s colour`: Then "their switches show ${practice}'s colour" observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L93): Then `then the Knowledge Graph app stays on, as Clean Engineering still shows in it`: Then 'the Knowledge Graph app stays on, as Clean Engineering still shows in it' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L100): Then `then the Story UI stays on`: Then 'the Story UI stays on' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L107): Then `then the board stays on and the File Explorer stays off`: Then 'the board stays on and the File Explorer stays off' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L117): Then `then the session's version moves to 42`: Then "the session's version moves to 42" observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L118): Then `and the board and the Knowledge Graph app are each told once that it changed, and read again what they show`: Then 'the board and the Knowledge Graph app are each told once that it changed, and read again what they show' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L119): Then `and nothing else passes between the panes`: Then 'nothing else passes between the panes' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L126): Then `then the guidance page keeps what version 42 showed`: Then 'the guidance page keeps what version 42 showed' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L60): Then `then the guidance panel spans the full width of the page, above every pane`: Then 'the guidance panel spans the full width of the page, above every pane' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L61): Then `and the panel shows the selected repo abd-cdd, its open session graph-fixes and its stage Specification`: Then 'the panel shows the selected repo abd-cdd, its open session graph-fixes and its stage Specification' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L62): Then `and it shows Stories and Clean Engineering enabled, and UX, DDD and BDD disabled, as the session saved them`: Then 'it shows Stories and Clean Engineering enabled, and UX, DDD and BDD disabled, as the session saved them' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L63): Then `and it shows the switches of the board, the Story UI and the Knowledge Graph app on, and of the File Explorer, the Content Viewer and the Story Explorer off`: Then 'it shows the switches of the board, the Story UI and the Knowledge Graph app on, and of the File Explorer, the Content Viewer and the Story Explorer off' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L64): Then `and the board, the Story UI and the Knowledge Graph app show below the panel, each with no head of its own`: Then 'the board, the Story UI and the Knowledge Graph app show below the panel, each with no head of its own' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L72): Then `then the guidance panel spans the top of the page with the selected repo abd-cdd, its open session graph-fixes, its stage Specification, Stories and Clean Engineering enabled, and UX, DDD and BDD disabled`: Then 'the guidance panel spans the top of the page with the selected repo abd-cdd, its open session graph-fixes, its stage Specification, Stories and Clean Engineering enabled, and UX, DDD and BDD disabled' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L73): Then `and it shows the switches of all six panes off`: Then 'it shows the switches of all six panes off' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L74): Then `and the row below it says no pane is on`: Then 'the row below it says no pane is on' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L84): Then `then the board, the Story UI and the Knowledge Graph app show below the guidance panel from left to right`: Then 'the board, the Story UI and the Knowledge Graph app show below the guidance panel from left to right' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L85): Then `and they take 0.4, 0.3 and 0.3 of the row`: Then 'they take 0.4, 0.3 and 0.3 of the row' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L92): Then `then the board and the Knowledge Graph app share the row, 4/7 and 3/7 of it, keeping their proportion`: Then 'the board and the Knowledge Graph app share the row, 4/7 and 3/7 of it, keeping their proportion' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L102): Then `then the board takes 0.6 and the Knowledge Graph app 0.4`: Then 'the board takes 0.6 and the Knowledge Graph app 0.4' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L103): Then `and the guidance page opens with those shares next time`: Then 'the guidance page opens with those shares next time' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L110): Then `then the board stops at 0.9 and the Knowledge Graph app keeps 0.1`: Then 'the board stops at 0.9 and the Knowledge Graph app keeps 0.1' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L120): Then `then the panes show the Knowledge Graph app, the board and the Story UI, from left to right`: Then 'the panes show the Knowledge Graph app, the board and the Story UI, from left to right' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L127): Then `then the panes show the Story UI, the board and the Knowledge Graph app`: Then 'the panes show the Story UI, the board and the Knowledge Graph app' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L137): Then `then the Content Viewer shows below the File Explorer, the two panes sharing one place 0.4 of the row wide`: Then 'the Content Viewer shows below the File Explorer, the two panes sharing one place 0.4 of the row wide' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L138): Then `and each keeps its own title with its own buttons`: Then 'each keeps its own title with its own buttons' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\lay-out-panes-under-guidance-panel\lay_out_panes_under_guidance_panel_story.test.md#L145): Then `then the Content Viewer shows after the File Explorer, the two taking 0.2 of the row each`: Then 'the Content Viewer shows after the File Explorer, the two taking 0.2 of the row each' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L52): Then `then the Knowledge Graph app is the parent, marked on its title`: Then 'the Knowledge Graph app is the parent, marked on its title' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L53): Then `and the board is a child, and no other pane is marked`: Then 'the board is a child, and no other pane is marked' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L60): Then `then the session's selection holds Toggle Stages`: Then "the session's selection holds Toggle Stages" observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L61): Then `and the Story Explorer moves to Toggle Stages`: Then 'the Story Explorer moves to Toggle Stages' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L72): Then `then the Story Explorer still shows Toggle Stages`: Then 'the Story Explorer still shows Toggle Stages' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L79): Then `then the Story Explorer moves to Toggle Formats`: Then 'the Story Explorer moves to Toggle Formats' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L89): Then `then the board and the Story UI follow the Knowledge Graph app`: Then 'the board and the Story UI follow the Knowledge Graph app' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L90): Then `and the Knowledge Graph app stays the parent`: Then 'the Knowledge Graph app stays the parent' observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-knowledge-graph-using-ui-components\drive-child-windows-from-a-parent\drive_child_windows_from_a_parent_story.test.md#L97): Then `then Sync all is not offered, and each pane's ◆ Parent is`: Then "Sync all is not offered, and each pane's ◆ Parent is" observes no Example, though a model is written for its area of the story map; link an example by its identity or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:212](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L212)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:213](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L213)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:214](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L214)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:215](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\stories\stories.md#L215)

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md](C:\dev\abd-cdd-graph-fixes\story_tests\interact-with-generated-content-using-guidance-panel\arrange-panes\choose-panes-to-show\choose_panes_to_show_story.test.md#L73): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
