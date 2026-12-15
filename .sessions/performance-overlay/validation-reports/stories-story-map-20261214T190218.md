# Graph rule validation

**Generated:** 2026-12-14 19:02:40 UTC
**Project:** performance-overlay-d2f0df
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.sessions\performance-overlay\.context\checked-graphs\stories-story-map-20261214T190218\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance/practices`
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

**Total graph violations:** 87
**Rules with graph hits:** 3
**Candidates for the judge to read:** 10. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 1

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `child-count-fits-layer`

Rule text: [stories/stories.md:99](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\stories\stories.md#L99)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.context\story-map.md#L788): SubEpic `Keep CDD Version Current In Chat Bar`: sub-epic 'Keep CDD Version Current In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.context\story-map.md#L915): SubEpic `Integrate Practice Content Editor Apps In Chat Bar`: sub-epic 'Integrate Practice Content Editor Apps In Chat Bar': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.context\story-map.md#L1284): Epic `Interact With Generated Content Using Guidance Panel`: epic 'Interact With Generated Content Using Guidance Panel': 14 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.context\story-map.md#L1864): Epic `Map Work Into Knowledge Graph`: epic 'Map Work Into Knowledge Graph': 12 children (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.context\story-map.md#L2352): SubEpic `Count And Fix Violations From Chat Bar And Board`: sub-epic 'Count And Fix Violations From Chat Bar And Board': 1 stories (target 2-9)
- [X] **ERROR** **[graph rule]** - [.context/story-map.md](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.context\story-map.md#L3142): SubEpic `Build Prompt Queue`: sub-epic 'Build Prompt Queue': 10 stories (target 2-9)

## Judgment — `.context/story-map.md`

The session's scope is the sub-epics Hold Work To Performance Targets, Find And Fix Performance Misses and Hold Nodes To Measured Targets, and the three Clean Engineering measure stories they update. Every rule passes for them: each name is a base verb and noun naming the mechanic, each sub-epic holds 4 to 6 stories, Report Graph Rules In Validate now holds 8 children and Deliver Work With Overlays 6, every story links to its scenarios file, and each description names its source (the design agreed on 2026-12-14). The six `child-count-fits-layer` hits are on nodes outside the scope and stood before this session's change.

## Graph hits judged noise

| File:line | Rule | Why it is noise |
|---|---|---|
