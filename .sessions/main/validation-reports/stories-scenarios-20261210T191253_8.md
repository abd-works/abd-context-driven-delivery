# Graph rule validation

**Generated:** 2026-12-10 19:15:54 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261210T191253_8\graph.json`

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

**Total graph violations:** 70
**Rules with graph hits:** 5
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

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L202)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L51): Given `but nobody has run validate since`: But step should mark missing or absent state, not a consequence: 'nobody has run validate since'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L283): Then `but .context/story-map.md is left as it was, in every format`: But step should mark missing or absent state, not a consequence: '.context/story-map.md is left as it was, in every format'.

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

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L176): Scenario `Fix runs on the scope the Person picks`: Scenario outline 'Fix runs on the scope the Person picks' needs more than two example rows (found 2).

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

**Graph violations:** 46

- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L53): Then `then the session's graph is read from the saved graph, with only `.context/story-map.md` read again`: Then "the session's graph is read from the saved graph, with only `.context/story-map.md` read again" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L54): Then `and the board's checkout-flow tile counts 4 violations`: Then "the board's checkout-flow tile counts 4 violations" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L55): Then `and the chat bar counts 2 violations beside Stories, 1 beside UX and 1 beside Clean Engineering`: Then 'the chat bar counts 2 violations beside Stories, 1 beside UX and 1 beside Clean Engineering' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L61): Then `then the whole working copy is read once and saved as the session's graph`: Then "the whole working copy is read once and saved as the session's graph" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L62): Then `and the session's log says the graph was read whole because no graph was saved yet`: Then "the session's log says the graph was read whole because no graph was saved yet" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L63): Then `and the board and the chat bar count the 4 violations of checkout-flow`: Then 'the board and the chat bar count the 4 violations of checkout-flow' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L69): Then `then the session's graph reads `.context/story-map.md` again and no other file`: Then "the session's graph reads `.context/story-map.md` again and no other file" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L70): Then `and the chat bar counts 1 violation beside Stories, and the board's checkout-flow tile counts 3`: Then "the chat bar counts 1 violation beside Stories, and the board's checkout-flow tile counts 3" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L76): Then `then the Story UI is answered from the graph the warm read made current`: Then 'the Story UI is answered from the graph the warm read made current' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L77): Then `but no second read of the working copy is started`: Then 'no second read of the working copy is started' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L83): Then `then the session's log holds the failure and its reason, named as the session graph warm`: Then "the session's log holds the failure and its reason, named as the session graph warm" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L99): Then `then the graph reloads from the changed files`: Then 'the graph reloads from the changed files' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L100): Then `and the band says the latest graph holds 4 violations`: Then 'the band says the latest graph holds 4 violations' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L107): Then `then nothing is generated and the graph is not reloaded`: Then 'nothing is generated and the graph is not reloaded' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L108): Then `and the band says to pick at least one practice`: Then 'the band says to pick at least one practice' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L123): Then `then the ++${violation}++ violation shows on the band's ${practice} square`: Then "the ++${violation}++ violation shows on the band's ${practice} square" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L124): Then `and it shows on checkout-flow's tile, the story map's cards and the Inspector`: Then "it shows on checkout-flow's tile, the story map's cards and the Inspector" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L138): Then `then the graph reloads`: Then 'the graph reloads' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L139): Then `and the violation leaves the band, the tile, the story map and the Inspector`: Then 'the violation leaves the band, the tile, the story map and the Inspector' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L155): Then `then each violation card in the Inspector names the rule it broke`: Then 'each violation card in the Inspector names the rule it broke' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L156): Then `and the cards are grouped by rule, with verb-noun-format holding 2`: Then 'the cards are grouped by rule, with verb-noun-format holding 2' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L157): Then `and no separate validate run is needed`: Then 'no separate validate run is needed' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L173): Then `then `/actions-fix` runs on every violation`: Then '`/actions-fix` runs on every violation' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L174): Then `and the graph reloads with none left`: Then 'the graph reloads with none left' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L180): Then `then `/actions-fix` runs on ${fixed}`: Then '`/actions-fix` runs on ${fixed}' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L181): Then `and ${left} violations stay on the latest graph`: Then '${left} violations stay on the latest graph' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L194): Then `then no fix is sent`: Then 'no fix is sent' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L195): Then `and the band says the latest graph holds no violations here`: Then 'the band says the latest graph holds no violations here' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L209): Then `then a validation report is written for story-map.md`: Then 'a validation report is written for story-map.md' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L210): Then `and the board and the chat bar offer no Validate of their own`: Then 'the board and the chat bar offer no Validate of their own' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L239): Then `then the graph rules run on .context/story-map.md for stories-story-map, with no explicit validate`: Then 'the graph rules run on .context/story-map.md for stories-story-map, with no explicit validate' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L240): Then `and the chat bar counts 1 violation on stories-story-map`: Then 'the chat bar counts 1 violation on stories-story-map' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L246): Then `then the graph rules run on .context/story-map.md again`: Then 'the graph rules run on .context/story-map.md again' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L247): Then `and the chat bar counts no violation on stories-story-map`: Then 'the chat bar counts no violation on stories-story-map' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L253): Then `then no graph rule runs on README.md`: Then 'no graph rule runs on README.md' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L254): Then `and no validation report is written`: Then 'no validation report is written' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L260): Then `then the chat bar asks for no check of .context/story-map.md`: Then 'the chat bar asks for no check of .context/story-map.md' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L266): Then `then .context/story-map.md holds Split Order under Place New Order, written in every format the session keeps`: Then '.context/story-map.md holds Split Order under Place New Order, written in every format the session keeps' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L267): Then `and the node tool's answer names the violation child-count-fits-layer on Place New Order, holding ten stories where an epic of stories holds four to nine`: Then "the node tool's answer names the violation child-count-fits-layer on Place New Order, holding ten stories where an epic of stories holds four to nine" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L268): Then `and the chat bar counts 1 violation on stories-story-map`: Then 'the chat bar counts 1 violation on stories-story-map' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L275): Then `then the node tool's answer names no violation`: Then "the node tool's answer names no violation" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L276): Then `and the chat bar counts no violation on stories-story-map`: Then 'the chat bar counts no violation on stories-story-map' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L282): Then `then the node tool refuses the edit, naming the story, the rename and the rule that every story's identity is unique on the map`: Then "the node tool refuses the edit, naming the story, the rename and the rule that every story's identity is unique on the map" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L283): Then `but .context/story-map.md is left as it was, in every format`: Then '.context/story-map.md is left as it was, in every format' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L289): Then `then the rules of stories-story-map run on Place New Order and the stories under it`: Then 'the rules of stories-story-map run on Place New Order and the stories under it' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L290): Then `but no rule of Clean Engineering runs for that edit`: Then 'no rule of Clean Engineering runs for that edit' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L258): Given `given checkout-flow's story map is the ++one sub-epic map++`: Step "checkout-flow's story map is the ++one sub-epic map++" says only that checkout-flow's story map is the example 'one sub-epic map'; say in domain words what checkout-flow's story map holds or is, so a reader can follow the step without opening the example.

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:369](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L369)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L259): When `when the Agent's edit of .context/story-map.md fails`: When "when the Agent's edit of .context/story-map.md fails" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L265): When `when the Agent adds the story Split Order to Place New Order through its node tool`: When 'when the Agent adds the story Split Order to Place New Order through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L273): When `when the Agent accepts that violation as not applicable`: When 'when the Agent accepts that violation as not applicable' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L274): When `and the Agent renames the story Split Order to Split Order By Warehouse through its node tool`: When 'and the Agent renames the story Split Order to Split Order By Warehouse through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L281): When `when the Agent renames one story under Place New Order to the name another story under it holds, through its node tool`: When 'when the Agent renames one story under Place New Order to the name another story under it holds, through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L288): When `when the Agent adds the story Split Order to Place New Order through its node tool`: When 'when the Agent adds the story Split Order to Place New Order through its node tool' calls nothing: call the domain operation it tests in the step.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L119): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L119): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L119): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L119): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L119): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L119): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L176): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L176): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L176): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L176): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L230): Example `one sub-epic map`: Example 'one sub-epic map' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L230): Example `one sub-epic map`: Example 'one sub-epic map' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L231): Example `place order map`: Example 'place order map' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L231): Example `place order map`: Example 'place order map' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L232): Example `nine story epic`: Example 'nine story epic' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\connect-sessions-across-channels-and-apps\check-work-in-generate\check_work_in_generate_story.test.md#L232): Example `nine story epic`: Example 'nine story epic' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
