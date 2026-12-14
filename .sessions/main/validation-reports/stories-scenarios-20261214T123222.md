# Graph rule validation

**Generated:** 2026-12-14 12:32:36 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261214T123222\graph.json`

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

**Total graph violations:** 62
**Rules with graph hits:** 5
**Candidates for the judge to read:** 3. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L217)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L233): Given `but checkout-flow has DDD turned off`: But step should mark missing or absent state, not a consequence: 'checkout-flow has DDD turned off'.

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L161): When `when the Person presses Filters`: When step 'the Person presses Filters' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L219): When `when the Person presses the markdown chip`: When step 'the Person presses the markdown chip' names a UI gesture; state the domain intent instead.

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

**Graph violations:** 29

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L155): Then `then the Knowledge Graph app shows one closed Filters toggle above the practice trees`: Then 'the Knowledge Graph app shows one closed Filters toggle above the practice trees' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L156): Then `but not the node type, connector and rule lists or the Violations switch, so the trees get the space`: Then 'not the node type, connector and rule lists or the Violations switch, so the trees get the space' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L162): Then `then the node type, connector and rule lists and the Violations switch show above the trees`: Then 'the node type, connector and rule lists and the Violations switch show above the trees' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L163): Then `and the Knowledge Graph app opens with them shown the next time this browser opens it, until the Person presses Filters again`: Then 'the Knowledge Graph app opens with them shown the next time this browser opens it, until the Person presses Filters again' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L169): Then `then the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread`: Then 'the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L170): Then `and the connectors and rules offered narrow to the ones operations carry`: Then 'the connectors and rules offered narrow to the ones operations carry' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L176): Then `then the tree holds Ticket.delete and Board.reread`: Then 'the tree holds Ticket.delete and Board.reread' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L177): Then `but not Ticket.activate or Ticket.close, which invoke none of the operations listed`: Then 'not Ticket.activate or Ticket.close, which invoke none of the operations listed' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L191): Then `then the diagram chip ◇ is among them, standing for drawio and claude_artifact, because the UX mockup draws its design canvas as a Claude artifact`: Then 'the diagram chip ◇ is among them, standing for drawio and claude_artifact, because the UX mockup draws its design canvas as a Claude artifact' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L198): Then `then the design canvas is listed by the title it is published under, {title}, in the `design-canvas` folder, beside `versions.json`, not three folders down in its version's `project` folder`: Then "the design canvas is listed by the title it is published under, {title}, in the `design-canvas` folder, beside `versions.json`, not three folders down in its version's `project` folder" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L199): Then `and pressing it opens the design canvas at {link} in a tab of its own, not the text of `canvas.json``: Then 'pressing it opens the design canvas at {link} in a tab of its own, not the text of `canvas.json`' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L212): Then `then the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too`: Then "the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L220): Then `then the session's selection has markdown chosen, and the markdown chip shows selected`: Then "the session's selection has markdown chosen, and the markdown chip shows selected" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L221): Then `and a second press while the Person's own press is still filtering starts no second change`: Then "a second press while the Person's own press is still filtering starts no second change" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L227): Then `then the top of the page shows a Stories toggle filled in Stories' colour, *#6BCB77*`: Then "the top of the page shows a Stories toggle filled in Stories' colour, *#6BCB77*" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L228): Then `and a DDD toggle drawn as an outline in DDD's colour, *#6C5CE7*`: Then "a DDD toggle drawn as an outline in DDD's colour, *#6C5CE7*" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L235): Then `then it lists *story-map.md*`: Then 'it lists *story-map.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L236): Then `but not *bounded-context-map.md*`: Then 'not *bounded-context-map.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L261): Then `then the Files app lists *story-map.md*`: Then 'the Files app lists *story-map.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L262): Then `but no longer *bounded-context-map.md*`: Then 'no longer *bounded-context-map.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L275): Then `then within a second, with no press in the Files app, the DDD toggle shows as an outline`: Then 'within a second, with no press in the Files app, the DDD toggle shows as an outline' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L276): Then `and the Files app no longer lists *bounded-context-map.md*`: Then 'the Files app no longer lists *bounded-context-map.md*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L289): Then `then the Knowledge Graph app holds only the Stories tree`: Then 'the Knowledge Graph app holds only the Stories tree' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L290): Then `and the file list, switched back, lists only story-map.md`: Then 'the file list, switched back, lists only story-map.md' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L298): Then `then the Knowledge Graph app holds no tree, since no practice reads the files listed`: Then 'the Knowledge Graph app holds no tree, since no practice reads the files listed' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L299): Then `but shows no failure`: Then 'shows no failure' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L305): Then `then the Clean Engineering tree holds Ticket and its operations`: Then 'the Clean Engineering tree holds Ticket and its operations' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L306): Then `but not Board, since board.py is unchanged on the branch`: Then 'not Board, since board.py is unchanged on the branch' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L312): Then `then the Knowledge Graph app holds only the Stories tree`: Then 'the Knowledge Graph app holds only the Stories tree' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L231)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L193): Scenario `Show a design canvas in its design-canvas folder`: Scenario 'Show a design canvas in its design-canvas folder' of the Person's story 'Show Only Chosen Stages And Fidelities In Every Open UI' has no When in which the Person acts ('the file bar shows its files in their folders'); merge it into a scenario the Person acts in, or move it to a system story.

### `code-steps-invoke-code`

Rule text: [stories/stories.md:384](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L384)

**Graph violations:** 15

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L154): When `when the Person opens the Knowledge Graph app`: When 'when the Person opens the Knowledge Graph app' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L161): When `when the Person presses Filters`: When 'when the Person presses Filters' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L175): When `when the Person filters the graph to the invokes connector`: When 'when the Person filters the graph to the invokes connector' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L182): When `when the Person clears the node types with None`: When 'when the Person clears the node types with None' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L190): When `when the Files app shows its format chips`: When 'when the Files app shows its format chips' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L197): When `when the file bar shows its files in their folders`: When 'when the file bar shows its files in their folders' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L211): When `when the Files app lists every file under the session's root`: When "when the Files app lists every file under the session's root" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L219): When `when the Person presses the markdown chip`: When 'when the Person presses the markdown chip' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L234): When `when the Files app opens`: When 'when the Files app opens' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L234): When `when the Files app opens`: When 'when the Files app opens' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L260): When `when the Person turns DDD off`: When 'when the Person turns DDD off' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L274): When `when the Person turns DDD off on the chat bar`: When 'when the Person turns DDD off on the chat bar' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L288): When `when the Person turns Clean Engineering off`: When 'when the Person turns Clean Engineering off' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L297): When `when the Person turns every practice off`: When 'when the Person turns every practice off' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L311): When `when the Person selects only the Stories dot on the chat bar`: When 'when the Person selects only the Stories dot on the chat bar' calls nothing: call the domain operation it tests in the step.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L99): Example `another project`: Example 'another project' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L99): Example `another project`: Example 'another project' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L165): Example `LISTED`: Example 'LISTED' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L165): Example `LISTED`: Example 'LISTED' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L165): Example `OPERATIONS`: Example 'OPERATIONS' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L165): Example `OPERATIONS`: Example 'OPERATIONS' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L172): Example `OPERATIONS_ON_INVOKES`: Example 'OPERATIONS_ON_INVOKES' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L172): Example `OPERATIONS_ON_INVOKES`: Example 'OPERATIONS_ON_INVOKES' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L205): Example `this checkout`: Example 'this checkout' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L205): Example `this checkout`: Example 'this checkout' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L238): Example `CHECKOUT_FLOW_WITHOUT_DDD`: Example 'CHECKOUT_FLOW_WITHOUT_DDD' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L238): Example `CHECKOUT_FLOW_WITHOUT_DDD`: Example 'CHECKOUT_FLOW_WITHOUT_DDD' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L264): Example `CHECKOUT_CHAT`: Example 'CHECKOUT_CHAT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L264): Example `CHECKOUT_CHAT`: Example 'CHECKOUT_CHAT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L301): Example `TICKET_CODE`: Example 'TICKET_CODE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L301): Example `TICKET_CODE`: Example 'TICKET_CODE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.

### `scenarios-shape`

Rule text: a graph rule, written in no practice document

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-generated-content-using-guidance-panel\filter-all-uis-by-stage-and-fidelity\show-only-chosen-stages-and-fidelities-in-every-open-ui\show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md#L230): Scenario `List only the files of the practices turned on`: Scenario 'List only the files of the practices turned on' starts its steps again at *Given* "the Files app's link names stories-story-map and ddd-bounded-context", after its Then: a block of steps under a heading of its own inside a scenario, such as ##### Example:, is read as more steps of the scenario. Write it as a scenario of its own, or, when it runs the same steps with other values, as a row of an outline's Examples table.
