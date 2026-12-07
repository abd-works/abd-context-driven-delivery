# Graph rule validation

**Generated:** 2026-12-05 20:39:07 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-story-map-20261205T203903\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `test-area/pml-web`

## Summary

**No graph rule ran on:** `.context/increments/complete-graph-first-architecture.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 13

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-domain-source`

Rule text: [stories/stories.md:24](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L24)

### `read-all-source-context-in-full`

Rule text: [stories/stories.md:25](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L25)

### `do-not-invent-requirements`

Rule text: [stories/stories.md:26](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L26)

### `formats-share-identity`

Rule text: [stories/stories.md:27](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L27)

### `verb-noun-format`

Rule text: [stories/stories.md:84](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L84)

### `story-name-captures-system-mechanic`

Rule text: [stories/stories.md:85](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L85)

### `child-count-fits-layer`

Rule text: [stories/stories.md:86](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L86)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:87](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L87)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:88](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L88)

### `right-size-story-nodes`

Rule text: [stories/stories.md:89](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L89)

### `behaviours-not-build-tasks`

Rule text: [stories/stories.md:90](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L90)

### `kebab-case-paths`

Rule text: [stories/stories.md:91](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L91)

### `story-map-links-to-markdown`

Rule text: [stories/stories.md:92](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L92)

## Judgment — `.context/increments/complete-graph-first-architecture.md`

### `story-map-links-to-markdown` — Fail
- complete-graph-first-architecture.md:18 `Map Work Into Knowledge Graph`: no node in the increment links to its entry in `story-map.md`, though ten of them are already there (this epic at story-map.md:2332, Explore Stories In Story UI at 1932, Read Classes In Class Boxes at 1976, Build Design Canvas Screens at 2049, Draw Linked Models On The Canvas at 2296, its two stories at 2320 and 2324, Review Generated Work In File Viewer at 1428, Explore Graph In Files App at 1690). The eight new nodes are not on the map yet, so they rightly stay plain text until they are added.

### `behaviours-not-build-tasks` — Fail
- complete-graph-first-architecture.md:63 `Explore Stories And Files The Same Way`: the description says the two views "are one component" and leaves open "which of the two becomes it": that is the work of merging two components, not something a person does with the product. The behaviour underneath is a person filtering, linking and folding classes, members, stories, scenarios and steps in the Files app as they do in the story explorer.

### `story-name-captures-system-mechanic` — Fail
- complete-graph-first-architecture.md:63 `Explore Stories And Files The Same Way`: "the same way" names no operation and no record. A name such as Filter And Fold Graph In File Viewer says what the person does and what it acts on.

**Passes:** vocabulary-traces-to-domain-source (GraphChanges, PracticeChanges, ViolationHistory, specifiedBy, invokes and shownOn are the code's own names), read-all-source-context-in-full (each story names its ticket section or file), do-not-invent-requirements (every story quotes the child ticket that asks for it), formats-share-identity (the increment's drawio and whiteboard carry the same ids), verb-noun-format, child-count-fits-layer (Record Graph Changes holds 6 stories; the other sub-epics hold more stories on the map than this increment delivers), story-scenarios-at-most-seven (no scenarios yet), branch-on-mechanical-uniqueness, right-size-story-nodes, kebab-case-paths.
