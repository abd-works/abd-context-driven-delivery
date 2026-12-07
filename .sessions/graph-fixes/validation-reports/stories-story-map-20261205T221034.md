# Graph rule validation

**Generated:** 2026-12-05 22:10:36 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\stories-story-map-20261205T221034\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `test-area/pml-web`

## Summary

**No graph rule ran on:** `.context/increments/complete-graph-first-architecture.md`, `.context/increments/complete-graph-first-architecture-modules.md`. The graph read no node from them, so only the AI rules judge them.
**AI rules in scope:** 36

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

Rule text: [stories/stories.md:95](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L95)

### `story-name-captures-system-mechanic`

Rule text: [stories/stories.md:96](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L96)

### `child-count-fits-layer`

Rule text: [stories/stories.md:97](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L97)

### `story-scenarios-at-most-seven`

Rule text: [stories/stories.md:98](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L98)

### `branch-on-mechanical-uniqueness`

Rule text: [stories/stories.md:99](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L99)

### `right-size-story-nodes`

Rule text: [stories/stories.md:100](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L100)

### `behaviours-not-build-tasks`

Rule text: [stories/stories.md:101](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L101)

### `kebab-case-paths`

Rule text: [stories/stories.md:102](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L102)

### `story-map-links-to-markdown`

Rule text: [stories/stories.md:103](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L103)

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `formats-share-identity`

Rule text: [stories/stories.md:27](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\stories\stories.md#L27)

### `domain-nouns-only`

Rule text: [clean_engineering/clean_engineering.md:141](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L141)

### `named-seam-and-constraint`

Rule text: [clean_engineering/clean_engineering.md:142](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L142)

### `high-cohesion`

Rule text: [clean_engineering/clean_engineering.md:143](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L143)

### `no-module-per-class`

Rule text: [clean_engineering/clean_engineering.md:144](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L144)

### `single-boundary`

Rule text: [clean_engineering/clean_engineering.md:145](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L145)

### `deep-module`

Rule text: [clean_engineering/clean_engineering.md:149](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L149)

### `abstraction-focus`

Rule text: [clean_engineering/clean_engineering.md:150](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L150)

### `language-opens-the-card`

Rule text: [clean_engineering/clean_engineering.md:151](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L151)

### `purpose-before-mechanism`

Rule text: [clean_engineering/clean_engineering.md:152](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L152)

### `public-seam-only`

Rule text: [clean_engineering/clean_engineering.md:153](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:154](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L154)

### `general-purpose-surface`

Rule text: [clean_engineering/clean_engineering.md:155](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L155)

### `temporal-independence`

Rule text: [clean_engineering/clean_engineering.md:156](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L156)

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:157](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L157)

### `one-way-deps`

Rule text: [clean_engineering/clean_engineering.md:161](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L161)

### `depend-toward-stability`

Rule text: [clean_engineering/clean_engineering.md:162](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L162)

### `extensions-live-with-the-domain`

Rule text: [clean_engineering/clean_engineering.md:163](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L163)

### `low-coupling`

Rule text: [clean_engineering/clean_engineering.md:164](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L164)

### `layer-separation`

Rule text: [clean_engineering/clean_engineering.md:165](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L165)

## Judgment — `.context/increments/complete-graph-first-architecture.md`

### `story-map-links-to-markdown` — Fail
- complete-graph-first-architecture.md:68 `Map Work Into Knowledge Graph`: the existing areas named no link to their entry on story-map.md (fixed in one pass: each existing top epic now links to its heading).

Passes: verb-noun-format, behaviours-not-build-tasks (refactor items moved to Planned tasks), do-not-invent-requirements (each new sub-epic traces to the person's scoping answers of 2026-12-05), formats-share-identity, child-count-fits-layer for the new epics (3–6 sub-epics each).

## Graph hits judged noise

| File:line | Rule | Why it is noise |
|---|---|---|
| .context/increments/complete-graph-first-architecture.md:68 | child-count-fits-layer | the existing areas list only the sub-epics this increment changes; on story-map.md each holds its full set |
