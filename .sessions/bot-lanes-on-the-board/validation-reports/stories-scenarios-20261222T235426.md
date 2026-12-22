# Graph rule validation

**Generated:** 2026-12-22 23:54:30 UTC
**Project:** kind-nash-38a883
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery-worktrees\kind-nash-38a883\.sessions\bot-lanes-on-the-board\.context\checked-graphs\stories-scenarios-20261222T235426\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `align/web`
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
- `harness/diagnostics`
- `harness/e2e_review`
- `harness/evals`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/windows`
- `panel/apps`
- `scripts`
- `space`
- `space/kanban`
- `space/repo`
- `space/session`
- `story_tests/author-story-maps`
- `story_tests/author-story-maps-with-story-editor-ui`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/edit-files-in-content-viewer`
- `story_tests/explore-files-and-folders`
- `story_tests/explore-stories-in-story-explorer`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/manage-cdd-through-chat-bar`
- `story_tests/manage-cdd-through-guidance-panel`
- `story_tests/manage-cdd-through-kanban-board`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward`
- `story_tests/order-work-using-bots-and-queues`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/error_display`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**No graph rule violations.** All scanned graph rules passed.
**Schema violations:** none. Every node the graph checked has what its schema asks of it.
**Rule violations:** 0, of 0 rules.
**AI rules in scope:** 31

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:207](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L207)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:208](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L208)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:209](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L209)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:210](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L210)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:211](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L211)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:212](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L212)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:213](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L213)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:214](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L214)

### `main-flow-first`

Rule text: [stories/stories.md:215](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L215)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:216](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L216)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:217](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L217)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:218](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L218)

### `but-marks-missing-state`

Rule text: [stories/stories.md:219](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L219)

### `when-holds-the-operation`

Rule text: [stories/stories.md:220](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L220)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:221](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L221)

### `expressive-system-interactions`

Rule text: [stories/stories.md:222](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L222)

### `and-chaining`

Rule text: [stories/stories.md:223](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L223)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:224](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L224)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:225](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L225)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:226](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L226)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:227](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L227)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:228](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L228)

### `then-observes-an-example`

Rule text: [stories/stories.md:229](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L229)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:230](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L230)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:231](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L231)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:232](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L232)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:233](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\stories\stories.md#L233)

### `target-names-its-dataset`

Rule text: [performance/performance.md:129](C:\Users\jeffa\.cdd\dev\runtime-2db3cca29c43\cdd_guidance\practices\performance\performance.md#L129)

## Judgment — `story_tests/manage-cdd-through-kanban-board/define-board-workflow/divide-board-into-swimlanes/divide_board_into_swimlanes_story.test.md`

Every rule passes. The steps name dragging because refusing the drag, and lighting nothing, is the behaviour the person asked for.
