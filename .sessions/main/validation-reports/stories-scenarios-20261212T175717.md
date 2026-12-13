# Graph rule validation

**Generated:** 2026-12-12 17:58:12 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261212T175717\graph.json`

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

**Total graph violations:** 15
**Rules with graph hits:** 5
**Candidates for the judge to read:** 8. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 6

- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L59): Given `given a screen of a UX map kept as the knowledge graph's slice in `ux/ux.json`, whose button carries out a When→Then pair of its story`: Step "a screen of a UX map kept as the knowledge graph's slice in `ux/ux.json`, whose button carries out a When→Then pair of its story" does not name a domain concept (JsonProject, SlicedShop); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L60): When `when the **Agent** adds the pair's Then, by its path, to what the screen shows`: Step "the **Agent** adds the pair's Then, by its path, to what the screen shows" does not name a domain concept (JsonProject, SlicedShop); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L61): Then `then `ux/ux.json` holds one link from the screen to the Then, keeping the Then's path`: Step "`ux/ux.json` holds one link from the screen to the Then, keeping the Then's path" does not name a domain concept (JsonProject, SlicedShop); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L62): Then `and every other line of `ux/ux.json` is as it was`: Step 'every other line of `ux/ux.json` is as it was' does not name a domain concept (JsonProject, SlicedShop); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L63): When `when the **Agent** takes the Then out of what the screen shows`: Step 'the **Agent** takes the Then out of what the screen shows' does not name a domain concept (JsonProject, SlicedShop); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L64): Then `then `ux/ux.json` is as it was before the Then was added`: Step '`ux/ux.json` is as it was before the Then was added' does not name a domain concept (JsonProject, SlicedShop); tie GWT to domain operations.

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

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L24): Given `and `{file}` holds the {node} on its own lines`: Given '`{file}` holds the {node} on its own lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L52): Given `given the json format is active for a practice whose nodes cannot yet write their json lines`: Given 'the json format is active for a practice whose nodes cannot yet write their json lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L217)

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L60): When `when the **Agent** adds the pair's Then, by its path, to what the screen shows`: When step "the **Agent** adds the pair's Then, by its path, to what the screen shows" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L63): When `when the **Agent** takes the Then out of what the screen shows`: When step 'the **Agent** takes the Then out of what the screen shows' names a UI gesture; state the domain intent instead.

### `expressive-system-interactions`

Rule text: [stories/stories.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L220)

### `and-chaining`

Rule text: [stories/stories.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L221)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L222)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L21): Scenario `Each practice writes its node's edit on the node's own lines in its json file`: Scenario outline "Each practice writes its node's edit on the node's own lines in its json file" runs its steps 1 time(s): an outline holds two or more examples of the same steps, so write one run as a Scenario.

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

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L40): Then `then `{file}` holds the new name on the {node}'s own lines`: Then "`{file}` holds the new name on the {node}'s own lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L41): Then `and every other line of `{file}` is as it was`: Then 'every other line of `{file}` is as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L42): Then `and the json format has passed the rename in the ++Change Log++`: Then 'the json format has passed the rename in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L54): Then `then the chat is sent a ++Failed Write++ naming the rename, the json format and the file`: Then 'the chat is sent a ++Failed Write++ naming the rename, the json format and the file' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L55): Then `and the ++Change Log++ keeps the rename until the json format passes it`: Then 'the ++Change Log++ keeps the rename until the json format passes it' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L61): Then `then `ux/ux.json` holds one link from the screen to the Then, keeping the Then's path`: Then "`ux/ux.json` holds one link from the screen to the Then, keeping the Then's path" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L62): Then `and every other line of `ux/ux.json` is as it was`: Then 'every other line of `ux/ux.json` is as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L64): Then `then `ux/ux.json` is as it was before the Then was added`: Then '`ux/ux.json` is as it was before the Then was added' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L231)

### `code-steps-invoke-code`

Rule text: [stories/stories.md:384](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L384)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L31): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L53): When `when the **Agent** renames one of its nodes`: When 'when the **Agent** renames one of its nodes' calls nothing: call the domain operation it tests in the step.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L21): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-json/write_node_edit_to_json_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-json\write_node_edit_to_json_story.test.md#L21): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
