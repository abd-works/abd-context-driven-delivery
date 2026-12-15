# Graph rule validation

**Generated:** 2026-12-15 18:23:23 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261215T182321\graph.json`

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
- `harness/content_viewer`
- `harness/e2e_review`
- `harness/files_app`
- `harness/graph`
- `harness/guidance`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `scripts`
- `space`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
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
- `tools/.context`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 63
**Rules with graph hits:** 5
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

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L24): Given `and `{file}` holds the {node} on its own lines`: Given '`{file}` holds the {node} on its own lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L160): Given `given the drawio format is active for a practice whose nodes cannot yet write their drawio lines`: Given 'the drawio format is active for a practice whose nodes cannot yet write their drawio lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L24): Given `and `{file}` holds the {node} on its own lines`: Given '`{file}` holds the {node} on its own lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L146): Given `given the whiteboard format is active for a practice whose nodes cannot yet write their whiteboard lines`: Given 'the whiteboard format is active for a practice whose nodes cannot yet write their whiteboard lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L217)

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L219)

### `expressive-system-interactions`

Rule text: [stories/stories.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L220)

### `and-chaining`

Rule text: [stories/stories.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L221)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L222)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L55): Scenario `Each practice draws its added node in its drawio file`: Scenario outline 'Each practice draws its added node in its drawio file' runs its steps 1 time(s): an outline holds two or more examples of the same steps, so write one run as a Scenario.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L115): Scenario `A removal the drawing missed is taken off it by a later synch, the node already off the graph`: Scenario outline 'A removal the drawing missed is taken off it by a later synch, the node already off the graph' runs its steps 1 time(s): an outline holds two or more examples of the same steps, so write one run as a Scenario.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L55): Scenario `Each practice draws its added node in its whiteboard file`: Scenario outline 'Each practice draws its added node in its whiteboard file' runs its steps 1 time(s): an outline holds two or more examples of the same steps, so write one run as a Scenario.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L130): Scenario `A node read from its code is drawn on the board of the model that holds it`: Scenario outline 'A node read from its code is drawn on the board of the model that holds it' runs its steps 1 time(s): an outline holds two or more examples of the same steps, so write one run as a Scenario.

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

**Graph violations:** 37

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L40): Then `then `{file}` holds the new name on the {node}'s own lines`: Then "`{file}` holds the new name on the {node}'s own lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L41): Then `and every other line of `{file}` is as it was`: Then 'every other line of `{file}` is as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L42): Then `and the drawio format has passed the rename in the ++Change Log++`: Then 'the drawio format has passed the rename in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L59): Then `then `{file}` draws the {node} in a cell of its own, every cell drawn before where it was`: Then '`{file}` draws the {node} in a cell of its own, every cell drawn before where it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L60): Then `and the drawio format has passed the addition in the ++Change Log++`: Then 'the drawio format has passed the addition in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L72): Then `then the cell of the {node} in `{file}` shows the {fact}, every other cell as it was`: Then 'the cell of the {node} in `{file}` shows the {fact}, every other cell as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L73): Then `and the drawio format has passed the fact in the ++Change Log++`: Then 'the drawio format has passed the fact in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L90): Then `then the cell of the class *ChangeLog* in `{file}` lists its members as its drawio format renders the class {result}, every other cell and its place as it was`: Then 'the cell of the class *ChangeLog* in `{file}` lists its members as its drawio format renders the class {result}, every other cell and its place as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L91): Then `and the drawio format has passed the edit in the ++Change Log++`: Then 'the drawio format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L105): Then `then `{file}` no longer draws the {node}, nor anything drawn inside it or joining it, every other line as it was`: Then '`{file}` no longer draws the {node}, nor anything drawn inside it or joining it, every other line as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L106): Then `and the drawio format has passed the removal in the ++Change Log++`: Then 'the drawio format has passed the removal in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L120): Then `then `{file}` no longer draws the {node}, every other line as it was`: Then '`{file}` no longer draws the {node}, every other line as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L121): Then `and the drawio format has passed the removal in the ++Change Log++`: Then 'the drawio format has passed the removal in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L133): Then `then `{file}` is as it was, since a drawing keeps no order of a model's nodes and draws no description`: Then "`{file}` is as it was, since a drawing keeps no order of a model's nodes and draws no description" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L134): Then `and the drawio format has passed the edit in the ++Change Log++`: Then 'the drawio format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L148): Then `then `{file}` holds the new name on the {node}'s own lines`: Then "`{file}` holds the new name on the {node}'s own lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L149): Then `and the drawio format has passed the rename in the ++Change Log++`: Then 'the drawio format has passed the rename in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L162): Then `then the chat is sent a ++Failed Write++ naming the rename, the drawio format and the file`: Then 'the chat is sent a ++Failed Write++ naming the rename, the drawio format and the file' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L163): Then `and the ++Change Log++ keeps the rename until the drawio format passes it`: Then 'the ++Change Log++ keeps the rename until the drawio format passes it' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L40): Then `then `{file}` holds the new name on the {node}'s own lines`: Then "`{file}` holds the new name on the {node}'s own lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L41): Then `and every other line of `{file}` is as it was`: Then 'every other line of `{file}` is as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L42): Then `and the whiteboard format has passed the rename in the ++Change Log++`: Then 'the whiteboard format has passed the rename in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L59): Then `then `{file}` draws the {node} in a card of its own, every card drawn before where it was`: Then '`{file}` draws the {node} in a card of its own, every card drawn before where it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L60): Then `and the whiteboard format has passed the addition in the ++Change Log++`: Then 'the whiteboard format has passed the addition in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L72): Then `then the card of the {node} in `{file}` shows the {fact}, every other card as it was`: Then 'the card of the {node} in `{file}` shows the {fact}, every other card as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L73): Then `and the whiteboard format has passed the fact in the ++Change Log++`: Then 'the whiteboard format has passed the fact in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L90): Then `then the card of the class *ChangeLog* in `{file}` lists its members {result}`: Then 'the card of the class *ChangeLog* in `{file}` lists its members {result}' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L91): Then `and the board's elements are those the class model now in its file draws, in its order`: Then "the board's elements are those the class model now in its file draws, in its order" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L92): Then `and the whiteboard format has passed the edit in the ++Change Log++`: Then 'the whiteboard format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L106): Then `then `{file}` no longer draws the {node}, nor anything drawn inside it or joining it, every other line as it was`: Then '`{file}` no longer draws the {node}, nor anything drawn inside it or joining it, every other line as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L107): Then `and the whiteboard format has passed the removal in the ++Change Log++`: Then 'the whiteboard format has passed the removal in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L120): Then `then `{file}` is as it was, since a board keeps no order of a model's nodes and draws no description`: Then "`{file}` is as it was, since a board keeps no order of a model's nodes and draws no description" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L121): Then `and the whiteboard format has passed the edit in the ++Change Log++`: Then 'the whiteboard format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L135): Then `then `{file}` holds the new name on the {node}'s own lines`: Then "`{file}` holds the new name on the {node}'s own lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L136): Then `and the whiteboard format has passed the rename in the ++Change Log++`: Then 'the whiteboard format has passed the rename in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L148): Then `then the chat is sent a ++Failed Write++ naming the rename, the whiteboard format and the file`: Then 'the chat is sent a ++Failed Write++ naming the rename, the whiteboard format and the file' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L149): Then `and the ++Change Log++ keeps the rename until the whiteboard format passes it`: Then 'the ++Change Log++ keeps the rename until the whiteboard format passes it' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L231)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L115): Scenario `A removal the drawing missed is taken off it by a later synch, the node already off the graph`: Scenario 'A removal the drawing missed is taken off it by a later synch, the node already off the graph' of the Practice Node's story 'Write Node Edit To Drawio' has no When in which the Practice Node acts ('the drawio format is switched on and the graph synchs it'); merge it into a scenario the Practice Node acts in, or move it to a system story.

### `target-names-its-dataset`

Rule text: [performance/performance.md:129](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L129)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:386](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L386)

**Graph violations:** 17

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L31): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L58): When `when the **Agent** adds the {node} after the {holder} through the {holder}'s node tool`: When "when the **Agent** adds the {node} after the {holder} through the {holder}'s node tool" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L71): When `when the **Agent** marks the {node} with the {fact} through its node tool`: When 'when the **Agent** marks the {node} with the {fact} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L88): When `when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool`: When 'when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L104): When `when the **Agent** removes the {node} through its node tool`: When 'when the **Agent** removes the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L119): When `when the drawio format is switched on and the graph synchs it`: When 'when the drawio format is switched on and the graph synchs it' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L132): When `when the **Agent** {edit} the {node} through its node tool`: When 'when the **Agent** {edit} the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L147): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-drawio/write_node_edit_to_drawio_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-drawio\write_node_edit_to_drawio_story.test.md#L161): When `when the **Agent** renames one of its nodes`: When 'when the **Agent** renames one of its nodes' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L31): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L58): When `when the **Agent** adds the {node} after the {holder} through the {holder}'s node tool`: When "when the **Agent** adds the {node} after the {holder} through the {holder}'s node tool" calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L71): When `when the **Agent** marks the {node} with the {fact} through its node tool`: When 'when the **Agent** marks the {node} with the {fact} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L88): When `when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool`: When 'when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L105): When `when the **Agent** removes the {node} through its node tool`: When 'when the **Agent** removes the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L119): When `when the **Agent** {edit} the {node} through its node tool`: When 'when the **Agent** {edit} the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L134): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-whiteboard/write_node_edit_to_whiteboard_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-whiteboard\write_node_edit_to_whiteboard_story.test.md#L147): When `when the **Agent** renames one of its nodes`: When 'when the **Agent** renames one of its nodes' calls nothing: call the domain operation it tests in the step.
