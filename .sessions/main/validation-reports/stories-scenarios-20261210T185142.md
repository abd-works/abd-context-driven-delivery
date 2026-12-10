# Graph rule validation

**Generated:** 2026-12-10 19:06:44 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261210T185142\graph.json`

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
**Rules with graph hits:** 5
**Candidates for the judge to read:** 12. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L210): Given `given the scenario *Add One Book* holds the chained line *And the cart total is the book's price*`: Given "the scenario *Add One Book* holds the chained line *And the cart total is the book's price*" names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L147): Given `given the graph view shows Ticket.close, read from lines 5 to 6 of *ticket.py*, and two lines were added at the top of *ticket.py* since the graph was read`: Given 'the graph view shows Ticket.close, read from lines 5 to 6 of *ticket.py*, and two lines were added at the top of *ticket.py* since the graph was read' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L202)

**Candidates for the judge to read:** 9

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L220): Then `but the scenarios file still holds *And the cart total is the book's price*`: But step should mark missing or absent state, not a consequence: "the scenarios file still holds *And the cart total is the book's price*".
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L227): Given `but *Add One Book* was removed from the scenarios file since the Story Explorer read it`: But step should mark missing or absent state, not a consequence: '*Add One Book* was removed from the scenarios file since the Story Explorer read it'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L324): Then `but the card and the story map keep *Gift Wrap A Book*`: But step should mark missing or absent state, not a consequence: 'the card and the story map keep *Gift Wrap A Book*'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L341): Then `but the story map keeps *Wrap Gifts* under *Sell Books*`: But step should mark missing or absent state, not a consequence: 'the story map keeps *Wrap Gifts* under *Sell Books*'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L529): Given `but *total* was removed from *Cart* since the Class Explorer read it`: But step should mark missing or absent state, not a consequence: '*total* was removed from *Cart* since the Class Explorer read it'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L611): Then `but nothing else`: But step should mark missing or absent state, not a consequence: 'nothing else'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L638): Then `but nothing is added`: But step should mark missing or absent state, not a consequence: 'nothing is added'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L183): Then `but a package whose folder was moved since the graph was read is refused, naming the folder`: But step should mark missing or absent state, not a consequence: 'a package whose folder was moved since the graph was read is refused, naming the folder'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L213): Then `but nothing is kept in the page's localStorage`: But step should mark missing or absent state, not a consequence: "nothing is kept in the page's localStorage".

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L204)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L433): When `when the Person adds the button *Remove Line* to *Cart Lines*`: When step 'the Person adds the button *Remove Line* to *Cart Lines*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L164): When `when the Person presses Collapse all`: When step 'the Person presses Collapse all' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L166): When `when the Person presses Expand all`: When step 'the Person presses Expand all' names a UI gesture; state the domain intent instead.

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

**Graph violations:** 25

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L80): Then `then the Story Explorer shows *Add One Book* selected, open with its steps`: Then 'the Story Explorer shows *Add One Book* selected, open with its steps' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L94): Then `then the Story Explorer shows *Add Book To Cart* selected, open with its scenarios`: Then 'the Story Explorer shows *Add Book To Cart* selected, open with its scenarios' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L95): Then `and the Content Viewer shows the story map at the line of *Add Book To Cart*`: Then 'the Content Viewer shows the story map at the line of *Add Book To Cart*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L96): Then `but no open file request is sent to the chat`: Then 'no open file request is sent to the chat' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L110): Then `then the Class Explorer shows the class *Cart* selected, open with its operations and properties`: Then 'the Class Explorer shows the class *Cart* selected, open with its operations and properties' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L111): Then `but the Story Explorer draws no class box for *Cart*`: Then 'the Story Explorer draws no class box for *Cart*' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L132): Then `then that project's ticket.py opens in the source view, not the CDD checkout's`: Then "that project's ticket.py opens in the source view, not the CDD checkout's" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L140): Then `then the Files app says Ticket did not open because nothing is at *ticket.py*, naming the file`: Then 'the Files app says Ticket did not open because nothing is at *ticket.py*, naming the file' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L141): Then `and the node selected before stays selected, with its own file on show`: Then 'the node selected before stays selected, with its own file on show' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L149): Then `then *ticket.py* opens at lines 7 to 8, where Ticket.close is now`: Then '*ticket.py* opens at lines 7 to 8, where Ticket.close is now' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L155): Then `then ticket.py and board.py are both open in the source view`: Then 'ticket.py and board.py are both open in the source view' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L163): Then `then board.py shows only its name, and ticket.py and story-map.md stay whole`: Then 'board.py shows only its name, and ticket.py and story-map.md stay whole' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L165): Then `then every open file shows only its name`: Then 'every open file shows only its name' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L167): Then `then every open file shows whole again`: Then 'every open file shows whole again' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L174): Then `and board.py opens below it at lines 104 to 397, the lines Board covers`: Then 'board.py opens below it at lines 104 to 397, the lines Board covers' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L182): Then `then ticket.py and board.py both open, each at the lines of the class it holds`: Then 'ticket.py and board.py both open, each at the lines of the class it holds' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L183): Then `but a package whose folder was moved since the graph was read is refused, naming the folder`: Then 'a package whose folder was moved since the graph was read is refused, naming the folder' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L199): Then `then *Sell Books* is still open in the Knowledge Graph Explorer`: Then '*Sell Books* is still open in the Knowledge Graph Explorer' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L200): Then `and it stays as it was in the File Explorer`: Then 'it stays as it was in the File Explorer' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L211): Then `then the lane shows folded`: Then 'the lane shows folded' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L212): Then `and a reloaded Story Editor shows it folded`: Then 'a reloaded Story Editor shows it folded' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L213): Then `but nothing is kept in the page's localStorage`: Then "nothing is kept in the page's localStorage" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L229): Then `then it shows *Increment 3*, its stories, and under them their scenarios`: Then 'it shows *Increment 3*, its stories, and under them their scenarios' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L241): Then `then the increment view shows *Increment 3* and its stories`: Then 'the increment view shows *Increment 3* and its stories' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L242): Then `but no scenario`: Then 'no scenario' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:213](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L214)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L215)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:216](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\edit-nodes-in-practice-windows\edit_nodes_in_practice_windows_story.test.md#L627): Scenario `A type the schema does not allow is refused`: Scenario 'A type the schema does not allow is refused' of the Person's story 'Add An Allowed Child To A Node' has no When in which the Person acts ('an add of a story under the step is asked for'); merge it into a scenario the Person acts in, or move it to a system story.

### `code-steps-invoke-code`

Rule text: [stories/stories.md:369](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L369)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L131): When `when the Person selects Ticket.delete`: When 'when the Person selects Ticket.delete' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L139): When `when the Person selects Ticket`: When 'when the Person selects Ticket' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L148): When `when the Person selects Ticket.close`: When 'when the Person selects Ticket.close' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L154): When `when the Person also selects Board.reread`: When 'when the Person also selects Board.reread' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L162): When `when the Person collapses board.py`: When 'when the Person collapses board.py' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L164): When `when the Person presses Collapse all`: When 'when the Person presses Collapse all' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L166): When `when the Person presses Expand all`: When 'when the Person presses Expand all' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L181): When `when the Person selects the package kanban`: When 'when the Person selects the package kanban' calls nothing: call the domain operation it tests in the step.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L121): Example `TICKET_CODE`: Example 'TICKET_CODE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L121): Example `TICKET_CODE`: Example 'TICKET_CODE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L169): Example `BOARD_CODE`: Example 'BOARD_CODE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/explore_content_with_practice_explorer_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\interact-with-knowledge-graph-using-ui-components\explore-content-with-practice-explorer\explore_content_with_practice_explorer_story.test.md#L169): Example `BOARD_CODE`: Example 'BOARD_CODE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
