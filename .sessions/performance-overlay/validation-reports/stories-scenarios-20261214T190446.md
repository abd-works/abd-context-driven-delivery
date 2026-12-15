# Graph rule validation

**Generated:** 2026-12-14 19:04:47 UTC
**Project:** performance-overlay-d2f0df
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.sessions\performance-overlay\.context\checked-graphs\stories-scenarios-20261214T190446\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/practices`
- `harness`
- `harness/apps`
- `harness/mcp`
- `space/kanban`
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

## Summary

**Total graph violations:** 1
**Rules with graph hits:** 1
**AI rules in scope:** 30

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L26)

### `gwt-steps-trace-to-domain-operations`

Rule text: [stories/stories.md:205](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L205)

### `behavioral-and-system-observable-outcomes`

Rule text: [stories/stories.md:206](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L206)

### `explore-full-interaction-surface`

Rule text: [stories/stories.md:207](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L207)

### `edge-and-error-cases-have-scenarios`

Rule text: [stories/stories.md:208](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L208)

### `examples-trace-domain-model`

Rule text: [stories/stories.md:209](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L209)

### `example-cells-link-the-examples-they-name`

Rule text: [stories/stories.md:210](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L210)

### `reconcile-live-immediately`

Rule text: [stories/stories.md:211](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L211)

### `flagged-writes-intended-gwt`

Rule text: [stories/stories.md:212](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L212)

### `main-flow-first`

Rule text: [stories/stories.md:213](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L213)

### `scenarios-name-a-story-on-the-map`

Rule text: [stories/stories.md:214](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L214)

### `given-only-what-the-system-checks`

Rule text: [stories/stories.md:215](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L215)

### `given-names-complex-state-root-first`

Rule text: [stories/stories.md:216](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L216)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\story_tests\map-work-into-knowledge-graph\report-graph-rules-in-validate\hold-nodes-to-measured-targets\hold_nodes_to_measured_targets_story.test.md#L77): Given `given `.context/measured-facts/c2.jsonl` holds the line `{"node": "rename step", "figure":``: Given '`.context/measured-facts/c2.jsonl` holds the line `{"node": "rename step", "figure":`' names Line before its aggregate root Cart; open with Cart, then its owned parts.

### `but-marks-missing-state`

Rule text: [stories/stories.md:217](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L217)

### `when-holds-the-operation`

Rule text: [stories/stories.md:218](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L218)

### `when-names-intent-not-interface-gesture`

Rule text: [stories/stories.md:219](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L219)

### `expressive-system-interactions`

Rule text: [stories/stories.md:220](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L220)

### `and-chaining`

Rule text: [stories/stories.md:221](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L221)

### `outline-holds-examples-of-the-same-steps`

Rule text: [stories/stories.md:222](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L222)

### `outline-examples-fill-every-placeholder`

Rule text: [stories/stories.md:223](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L223)

### `plain-english-gwt-steps`

Rule text: [stories/stories.md:224](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L224)

### `seed-prior-story-as-given`

Rule text: [stories/stories.md:225](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L225)

### `domain-terms-link-to-model`

Rule text: [stories/stories.md:226](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L226)

### `then-observes-an-example`

Rule text: [stories/stories.md:227](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L227)

### `step-says-more-than-an-example-name`

Rule text: [stories/stories.md:228](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L228)

### `scenarios-differ-in-when-or-outcome`

Rule text: [stories/stories.md:229](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L229)

### `repositories-called-only-by-the-flow`

Rule text: [stories/stories.md:230](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L230)

### `person-stories-show-the-person-acting`

Rule text: [stories/stories.md:231](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L231)

## Judgment — `story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md`

Every rule passes once the cut-off line's Given opens with the measured fact log, its root (changed after this run). Each story has its main flow first and its edge cases beside it: a second figure on one commit, another dataset, a line the log cannot read, no fact yet, a higher-is-better measure, and a stale fact.

## Judgment — `story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/hold-work-to-performance-targets/hold_work_to_performance_targets_story.test.md`

Every rule passes: each person or agent story's scenarios have the agent acting in a When, system stories have Validate or the budget test acting, and each Then names an observable result on a node or in the log.

## Judgment — `story_tests/deliver-work-with-context-guidance/deliver-work-with-overlays/find-and-fix-performance-misses/find_and_fix_performance_misses_story.test.md`

Every rule passes. The scenarios of Profile Release On Throwaway Copy and Set Operation Target From Fixed Figure are agent behaviour that the validate prompt judges against the overlay's guidance; their evidence mode says so.

## Graph hits judged noise

| File:line | Rule | Why it is noise |
|---|---|---|
| story_tests/map-work-into-knowledge-graph/report-graph-rules-in-validate/hold-nodes-to-measured-targets/hold_nodes_to_measured_targets_story.test.md:77 | given-names-complex-state-root-first | It names an aggregate root Cart from another project's model; no Cart is in this Given. Reworded anyway to open with the log. |
