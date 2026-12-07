# Graph rule validation

**Generated:** 2026-12-06 01:19:28 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-story-map-20261206T011928\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.context/increments`

## Summary

**Total graph violations:** 3
**Rules with graph hits:** 1
**Candidates for the judge to read:** 4. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

Rule text: [stories/stories.md:98](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L98)

### `story-name-captures-system-mechanic`

Rule text: [stories/stories.md:99](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L99)

### `child-count-fits-layer`

Rule text: [stories/stories.md:100](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L100)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L32): Epic `Generate Output`: epic 'Generate Output': 1 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L47): SubEpic `Show Knowledge Tree`: sub-epic 'Show Knowledge Tree': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L57): SubEpic `Follow Edges From Node`: sub-epic 'Follow Edges From Node': 1 stories (target 2-9)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:101](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L101)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:102](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L102)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L4): SubEpic `Choose Guideline Kind`: Stories under 'Choose Guideline Kind' share the same verb 'start'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L13): SubEpic `Write Guideline Code`: Stories under 'Write Guideline Code' share the same verb 'write'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L28): SubEpic `Prove Install With Examples`: Stories under 'Prove Install With Examples' share the same verb 'install'; split by distinct mechanics or merge.
- [?] **CANDIDATE** **[graph rule]** - [.context/increments/complete-graph-first-architecture/story-map.md](C:\dev\abd-cdd-graph-fixes\.context\increments\complete-graph-first-architecture\story-map.md#L33): SubEpic `Generate Practice Output`: Stories under 'Generate Practice Output' share the same verb 'generate'; split by distinct mechanics or merge.

### `right-size-story-nodes`

Rule text: [stories/stories.md:103](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L103)

### `behaviours-not-build-tasks`

Rule text: [stories/stories.md:104](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L104)

### `kebab-case-paths`

Rule text: [stories/stories.md:105](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L105)

### `story-map-links-to-markdown`

Rule text: [stories/stories.md:106](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L106)
