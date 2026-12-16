# Graph rule validation

**Generated:** 2026-12-15 20:51:32 UTC
**Project:** abd-cdd-graph-ui
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-ui\.sessions\graph-ui\.context\checked-graphs\stories-scenarios-20261215T205114\graph.json`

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
- `harness/e2e_review`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `scripts`
- `space`
- `space/guidance_panel`
- `space/kanban`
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
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 5
**Rules with graph hits:** 3
**Candidates for the judge to read:** 7. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 31

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:205](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L205)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:206](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L206)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:207](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L207)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:208](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L208)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:209](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L209)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:210](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L210)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:211](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L211)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:212](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L212)

### `main-flow-first`

Rule text: [stories/stories.md:213](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:214](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L214)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\move-work-forward-on-board\work-fidelity-outputs-on-board\review-fidelity-outputs-on-board\review_fidelity_outputs_on_board_story.test.md#L164): Story `Browse Ticket Folder`: Story 'Browse Ticket Folder' has scenarios in story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md and is not on the story map; add it to the map or name the story the scenarios belong to.

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:215](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L215)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L216)

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L217)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L86): Then `but neither *session.json.lock* nor *session.json.4242.1.tmp* is listed`: But step should mark missing or absent state, not a consequence: 'neither *session.json.lock* nor *session.json.4242.1.tmp* is listed'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L98): Then `but neither *session.json.lock* nor *session.json.4242.1.tmp* is listed`: But step should mark missing or absent state, not a consequence: 'neither *session.json.lock* nor *session.json.4242.1.tmp* is listed'.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L120): Then `but it reads nothing from the board`: But step should mark missing or absent state, not a consequence: 'it reads nothing from the board'.

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L219)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\move-work-forward-on-board\work-fidelity-outputs-on-board\review-fidelity-outputs-on-board\review_fidelity_outputs_on_board_story.test.md#L154): When `when the Person opens checkout-flow's session from its session button`: When step "the Person opens checkout-flow's session from its session button" names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L107): When `when the Person opens the acceptance-test link of *Open Story UI* there`: When step 'the Person opens the acceptance-test link of *Open Story UI* there' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L185): When `when the Person right-clicks *story-map.md*`: When step 'the Person right-clicks *story-map.md*' names a UI gesture; state the domain intent instead.
- [?] **CANDIDATE** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L194): When `when the Person right-clicks the *.context* folder and chooses to open it`: When step 'the Person right-clicks the *.context* folder and chooses to open it' names a UI gesture; state the domain intent instead.

### `expressive-system-interactions`

Rule text: [stories/stories.md:220](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L220)

### `and-chaining`

Rule text: [stories/stories.md:221](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L221)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:222](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L222)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:223](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L223)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:224](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L224)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:225](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L225)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:226](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L226)

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L227)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\stories\stories.md#L231)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\move-work-forward-on-board\work-fidelity-outputs-on-board\review-fidelity-outputs-on-board\review_fidelity_outputs_on_board_story.test.md#L130): Scenario `Refuse a file outside the repository`: Scenario 'Refuse a file outside the repository' of the Person's story 'View Fidelity Files' has no When in which the Person acts ('a file outside the repository is asked for'); merge it into a scenario the Person acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L114): Scenario `List each file once, without reading the board`: Scenario 'List each file once, without reading the board' of the Files App's story 'List Files The Link Names' has no When in which the Files App acts ('the File Explorer opens'); merge it into a scenario the Files App acts in, or move it to a system story.
- [X] **ERROR** **[graph rule]** - [story_tests/review-generated-work-in-file-windows/open-files-in-files-app/open_files_in_files_app_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\review-generated-work-in-file-windows\open-files-in-files-app\open_files_in_files_app_story.test.md#L122): Scenario `List a file not generated yet, which cannot be opened`: Scenario 'List a file not generated yet, which cannot be opened' of the Files App's story 'List Files The Link Names' has no When in which the Files App acts ('the File Explorer opens'); merge it into a scenario the Files App acts in, or move it to a system story.

### `target-names-its-dataset`

Rule text: [performance/performance.md:129](C:\Users\jeffa\.cdd\dev\runtime-6ae9d3361925\cdd_guidance\practices\performance\performance.md#L129)

### `scenarios-shape`

Rule text: a graph rule, written in no practice document

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md](C:\dev\abd-cdd-graph-ui\story_tests\move-work-forward-on-board\work-fidelity-outputs-on-board\review-fidelity-outputs-on-board\review_fidelity_outputs_on_board_story.test.md#L138): Scenario `Open the files beside the chat, never in it`: Scenario 'Open the files beside the chat, never in it' has no steps.
