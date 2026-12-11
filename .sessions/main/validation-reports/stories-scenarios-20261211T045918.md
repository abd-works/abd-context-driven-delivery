# Graph rule validation

**Generated:** 2026-12-11 05:02:30 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261211T045918\graph.json`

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

**Total graph violations:** 50
**Rules with graph hits:** 4
**Candidates for the judge to read:** 1. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L107): Then `but their own children stay hidden until they are opened`: But step should mark missing or absent state, not a consequence: 'their own children stay hidden until they are opened'.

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

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L154): Scenario `The Knowledge Graph app shows the practice trees the session reads`: Scenario outline 'The Knowledge Graph app shows the practice trees the session reads' needs more than two example rows (found 2).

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

**Graph violations:** 20

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L98): Then `then the Stories and Clean Engineering practice trees show collapsed`: Then 'the Stories and Clean Engineering practice trees show collapsed' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L106): Then `then Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on`: Then 'Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L107): Then `but their own children stay hidden until they are opened`: Then 'their own children stay hidden until they are opened' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L113): Then `then Ticket shows the Graph app's class icon, a box with a line under its top, before its name`: Then "Ticket shows the Graph app's class icon, a box with a line under its top, before its name" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L114): Then `and Ticket.activate and Ticket.close show its operation icon, a pair of angle brackets, before their names`: Then 'Ticket.activate and Ticket.close show its operation icon, a pair of angle brackets, before their names' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L115): Then `but no word naming a node's kind, such as class or operation, beside any of them`: Then "no word naming a node's kind, such as class or operation, beside any of them" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L128): Then `then Ticket.delete shows an invokes group holding Board.reread`: Then 'Ticket.delete shows an invokes group holding Board.reread' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L136): Then `then the metrics group holds the lines of Ticket.delete, 5, with the limit 50`: Then 'the metrics group holds the lines of Ticket.delete, 5, with the limit 50' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L137): Then `and the parameters Ticket.delete takes, 1, with the limit 3`: Then 'the parameters Ticket.delete takes, 1, with the limit 3' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L158): Then `then the Knowledge Graph app shows the Stories and Clean Engineering practice trees`: Then 'the Knowledge Graph app shows the Stories and Clean Engineering practice trees' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L159): Then `and they are the graph of {project}, whose class Ticket holds {ticket operations}`: Then 'they are the graph of {project}, whose class Ticket holds {ticket operations}' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L173): Then `then the Stories tree holds Delete Ticket, read from .context/story-map.md`: Then 'the Stories tree holds Delete Ticket, read from .context/story-map.md' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L174): Then `and holds none of the old story map's epics`: Then "holds none of the old story map's epics" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L180): Then `then the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders the story test sits in under story_tests`: Then 'the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders the story test sits in under story_tests' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L181): Then `and Delete Ticket holds the scenario its story test holds`: Then 'Delete Ticket holds the scenario its story test holds' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L182): Then `and Restore Ticket, which has a story test but is not on the markdown map yet`: Then 'Restore Ticket, which has a story test but is not on the markdown map yet' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L205): Then `then Delete Ticket holds its scenario and its steps from the scenarios file`: Then 'Delete Ticket holds its scenario and its steps from the scenarios file' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L214): Then `then Delete Ticket holds its scenario and its steps, read from its scenarios file`: Then 'Delete Ticket holds its scenario and its steps, read from its scenarios file' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L222): Then `then Delete Ticket holds the scenario its markdown holds`: Then 'Delete Ticket holds the scenario its markdown holds' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L230): Then `then the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket`: Then 'the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:369](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L369)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L97): When `when the Person opens the Knowledge Graph app`: When 'when the Person opens the Knowledge Graph app' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L112): When `when the Knowledge Graph app draws the Clean Engineering tree`: When 'when the Knowledge Graph app draws the Clean Engineering tree' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L135): When `when the Person opens Ticket.delete and its metrics group`: When 'when the Person opens Ticket.delete and its metrics group' calls nothing: call the domain operation it tests in the step.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 26

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L100): Example `LISTED`: Example 'LISTED' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L100): Example `LISTED`: Example 'LISTED' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L139): Example `BOARD_CODE`: Example 'BOARD_CODE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L139): Example `BOARD_CODE`: Example 'BOARD_CODE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L165): Example `this checkout`: Example 'this checkout' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L165): Example `this checkout`: Example 'this checkout' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L166): Example `another project`: Example 'another project' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L166): Example `another project`: Example 'another project' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L168): Example `STORY_MAP`: Example 'STORY_MAP' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L168): Example `STORY_MAP`: Example 'STORY_MAP' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L176): Example `RESTORE_TEST`: Example 'RESTORE_TEST' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L176): Example `RESTORE_TEST`: Example 'RESTORE_TEST' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L176): Example `SHARED_STORY`: Example 'SHARED_STORY' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L176): Example `SHARED_STORY`: Example 'SHARED_STORY' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L176): Example `STORY_TEST`: Example 'STORY_TEST' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L176): Example `STORY_TEST`: Example 'STORY_TEST' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L184): Example `STORY_MAP_TEXT`: Example 'STORY_MAP_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L184): Example `STORY_MAP_TEXT`: Example 'STORY_MAP_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L201): Example `SCENARIOS`: Example 'SCENARIOS' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L201): Example `SCENARIOS`: Example 'SCENARIOS' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L216): Example `CODE_ONLY_SCENARIOS`: Example 'CODE_ONLY_SCENARIOS' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L216): Example `CODE_ONLY_SCENARIOS`: Example 'CODE_ONLY_SCENARIOS' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L225): Example `STORY_MAP_DRAWIO`: Example 'STORY_MAP_DRAWIO' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L225): Example `STORY_MAP_DRAWIO`: Example 'STORY_MAP_DRAWIO' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L233): Example `STEP_STORY`: Example 'STEP_STORY' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\render-practice-graph-in-practice-explorer\render_practice_graph_in_practice_explorer_story.test.md#L233): Example `STEP_STORY`: Example 'STEP_STORY' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
