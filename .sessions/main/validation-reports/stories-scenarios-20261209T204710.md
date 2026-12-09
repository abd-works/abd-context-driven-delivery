# Graph rule validation

**Generated:** 2026-12-09 20:48:33 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\stories-scenarios-20261209T204710\graph.json`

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

**Total graph violations:** 85
**Rules with graph hits:** 4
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

Rule text: [stories/stories.md:190](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L190)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L177): Given `given the code format is active for a practice whose nodes cannot yet write their code lines`: Step 'the code format is active for a practice whose nodes cannot yet write their code lines' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L178): When `when the **Agent** renames one of its nodes`: Step 'the **Agent** renames one of its nodes' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L179): Then `then the chat is sent a ++Failed Write++ naming the rename, the code format and the file`: Step 'the chat is sent a ++Failed Write++ naming the rename, the code format and the file' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L180): Then `and the ++Change Log++ keeps the rename until the code format passes it`: Step 'the ++Change Log++ keeps the rename until the code format passes it' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L184): Given `given the code format is active for the UX practice, and html is on for its mockups, none of which shows the screen *Catalog*`: Step 'the code format is active for the UX practice, and html is on for its mockups, none of which shows the screen *Catalog*' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L185): When `when the **Agent** renames the screen *Catalog* through its node tool`: Step 'the **Agent** renames the screen *Catalog* through its node tool' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L186): Then `then the html format has passed the rename in the ++Change Log++, with nothing to write`: Step 'the html format has passed the rename in the ++Change Log++, with nothing to write' does not name a domain concept (FailuresTold, CodeProject, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeJournal, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog, ChangeLog); tie GWT to domain operations.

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

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L24): Given `and `{file}` holds the {node} on its own lines`: Given '`{file}` holds the {node} on its own lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L177): Given `given the code format is active for a practice whose nodes cannot yet write their code lines`: Given 'the code format is active for a practice whose nodes cannot yet write their code lines' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L202)

### `when-holds-the-operation`

Rule text: [stories/stories.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L203)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\stories\stories.md#L204)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L185): When `when the **Agent** renames the screen *Catalog* through its node tool`: When step 'the **Agent** renames the screen *Catalog* through its node tool' names a UI gesture; state the domain intent instead.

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

**Graph violations:** 16

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L40): Then `then `{file}` holds the new name on the {node}'s own lines`: Then "`{file}` holds the new name on the {node}'s own lines" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L41): Then `and every other line of `{file}` is as it was`: Then 'every other line of `{file}` is as it was' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L42): Then `and the code format has passed the rename in the ++Change Log++`: Then 'the code format has passed the rename in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L71): Then `then `{code}` holds {result}, every other line as it was, as the {language} format's adapter renders the edited class`: Then "`{code}` holds {result}, every other line as it was, as the {language} format's adapter renders the edited class" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L72): Then `and the knowledge graph holds the class's members as a read of the files does now`: Then "the knowledge graph holds the class's members as a read of the files does now" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L73): Then `and the {language} format has passed the edit in the ++Change Log++`: Then 'the {language} format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L101): Then `then `harness/graph/change_log_spec.py` holds {result}, every other line as it was, as the python format's adapter renders the edited block`: Then "`harness/graph/change_log_spec.py` holds {result}, every other line as it was, as the python format's adapter renders the edited block" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L102): Then `and the knowledge graph holds the nodes of `harness/graph/change_log_spec.py` as a read of the file does now`: Then 'the knowledge graph holds the nodes of `harness/graph/change_log_spec.py` as a read of the file does now' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L103): Then `and the python format has passed the edit in the ++Change Log++`: Then 'the python format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L132): Then `then `ordering/order/order.py` declares the {node} under the decorators `{decorators}`, every other line as it was, as the python format's adapter renders the edited class`: Then "`ordering/order/order.py` declares the {node} under the decorators `{decorators}`, every other line as it was, as the python format's adapter renders the edited class" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L133): Then `and `.context/domain-model.md` writes `{heading}` as the {node}'s card heading`: Then "`.context/domain-model.md` writes `{heading}` as the {node}'s card heading" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L134): Then `and the python format has passed the edit in the ++Change Log++`: Then 'the python format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L135): Then `and the knowledge graph holds the class, and the building block it is, as a fresh read of `ordering/order/order.py` does`: Then 'the knowledge graph holds the class, and the building block it is, as a fresh read of `ordering/order/order.py` does' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L161): Then `then `harness/graph/change_log_spec.py` holds {result}, every other line as it was, as the python format's adapter renders the edited block`: Then "`harness/graph/change_log_spec.py` holds {result}, every other line as it was, as the python format's adapter renders the edited block" observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L162): Then `and the knowledge graph places each node of both files as a read of both files does now`: Then 'the knowledge graph places each node of both files as a read of both files does now' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L163): Then `and the python format has passed the edit in the ++Change Log++`: Then 'the python format has passed the edit in the ++Change Log++' observes no Example, though a model is written for its area of the story map; link an example by its path or read it in its code, in it or in a Given of its scenario or of its story's Background.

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

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L31): When `when the **Agent** renames the {node} through its node tool`: When 'when the **Agent** renames the {node} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L59): When `when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool, naming it by its card`: When 'when the **Agent** {edit} the {member} `{declaration}` of the class *ChangeLog* through its node tool, naming it by its card' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L89): When `when the **Agent** {edit} the {block} through its node tool`: When 'when the **Agent** {edit} the {block} through its node tool' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L121): When `when the **Agent** {edit} the {node} through its node tool, naming it by `{named}``: When 'when the **Agent** {edit} the {node} through its node tool, naming it by `{named}`' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L150): When `when the **Agent** {edit} the {block} through its node tool, naming it by the realization`: When 'when the **Agent** {edit} the {block} through its node tool, naming it by the realization' calls nothing: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L178): When `when the **Agent** renames one of its nodes`: When 'when the **Agent** renames one of its nodes' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L185): When `when the **Agent** renames the screen *Catalog* through its node tool`: When 'when the **Agent** renames the screen *Catalog* through its node tool' calls only the story test's own helpers or seeds: call the domain operation it tests in the step.

### `conforms-to-schema`

Rule text: a graph rule, written in no practice document

**Graph violations:** 60

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-5`: Example 'example-5' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L21): Example `example-5`: Example 'example-5' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L54): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-5`: Example 'example-5' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-5`: Example 'example-5' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-6`: Example 'example-6' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L84): Example `example-6`: Example 'example-6' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L116): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L116): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L116): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L116): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L116): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L116): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-1`: Example 'example-1' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-1`: Example 'example-1' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-2`: Example 'example-2' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-2`: Example 'example-2' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-3`: Example 'example-3' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-3`: Example 'example-3' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-4`: Example 'example-4' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-4`: Example 'example-4' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-5`: Example 'example-5' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L145): Example `example-5`: Example 'example-5' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_REALIZATION`: Example 'BDD_REALIZATION' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_REALIZATION`: Example 'BDD_REALIZATION' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_REALIZATION_TEXT`: Example 'BDD_REALIZATION_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_REALIZATION_TEXT`: Example 'BDD_REALIZATION_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_SPEC_CODE`: Example 'BDD_SPEC_CODE' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_SPEC_CODE`: Example 'BDD_SPEC_CODE' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_SPEC_CODE_TEXT`: Example 'BDD_SPEC_CODE_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L175): Example `BDD_SPEC_CODE_TEXT`: Example 'BDD_SPEC_CODE_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L182): Example `SCREEN_VIEW`: Example 'SCREEN_VIEW' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L182): Example `SCREEN_VIEW`: Example 'SCREEN_VIEW' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L182): Example `SCREEN_VIEW_TEXT`: Example 'SCREEN_VIEW_TEXT' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L182): Example `SCREEN_VIEW_TEXT`: Example 'SCREEN_VIEW_TEXT' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L182): Example `UX_MAP`: Example 'UX_MAP' has no demonstrates relationship to OoadClass | Class, which the stories practice schema requires.
- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md](C:\dev\abd-context-driven-delivery\story_tests\map-work-into-knowledge-graph\write-edits-to-active-formats\write-node-edit-to-code\write_node_edit_to_code_story.test.md#L182): Example `UX_MAP`: Example 'UX_MAP' has no retrievedUsing relationship to Operation | Property, which the stories practice schema requires.
