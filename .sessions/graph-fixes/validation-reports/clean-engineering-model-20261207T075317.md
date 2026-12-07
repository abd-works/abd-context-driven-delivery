# Graph rule validation

**Generated:** 2026-12-07 07:53:48 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-model-20261207T075317\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance/catalog`
- `cdd_guidance/practices`
- `demos/spider-man-shopping`
- `harness`
- `harness/files_app`
- `harness/graph`
- `sandbox/mm3e`
- `sandbox/space-battle`
- `space/kanban`
- `story_tests`
- `story_tests/author-story-maps`
- `story_tests/build-design-canvas-screens`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward-from-chat-bar`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-viewer`
- `test-area/pml-web`

## Summary

**Total graph violations:** 74
**Rules with graph hits:** 7
**Candidates for the judge to read:** 15. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 1

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:308](C:\Users\jeffa\.cdd\dev\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L308)

**Graph violations:** 18

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ux/model/claude_design/screen_walk.py](C:\dev\abd-cdd-graph-fixes\cdd_guidance\practices\ux\model\claude_design\screen_walk.py#L48): OoadClass `ScreenWalkUnavailable`: Class 'ScreenWalkUnavailable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `A practice in the graph (PracticeReading)`: Class 'A practice in the graph (PracticeReading)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `Explorer answers`: Class 'Explorer answers': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `FilterRequest, FilterChoices, Filter (node_filter.py)`: Class 'FilterRequest, FilterChoices, Filter (node_filter.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphBuild (graph_build.py)`: Class 'GraphBuild (graph_build.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphPractices (graph_practices.py)`: Class 'GraphPractices (graph_practices.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `GraphReads (graph_reads.py)`: Class 'GraphReads (graph_reads.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `LoadScope (load_scope.py)`: Class 'LoadScope (load_scope.py)': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `What a practice declares on its PracticeGuidance`: Class 'What a practice declares on its PracticeGuidance': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md): OoadClass `graph.json`: Class 'graph.json': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L299): OoadClass `NodeLines`: Class 'NodeLines': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L321): OoadClass `FileTexts`: Class 'FileTexts': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L369): OoadClass `_EDGE_ORDER`: Class '_EDGE_ORDER': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L408): OoadClass `Call`: Class 'Call': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L637): OoadClass `Nodes`: Class 'Nodes': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L650): OoadClass `Edges`: Class 'Edges': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/graph-populate-model.md](C:\dev\abd-cdd-graph-fixes\harness\graph\.context\graph-populate-model.md#L665): OoadClass `Rules`: Class 'Rules': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/realization_documents.py](C:\dev\abd-cdd-graph-fixes\harness\graph\realization_documents.py#L19): OoadClass `RealizationDocuments`: Class 'RealizationDocuments': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

## Judgment — `harness/graph/.context/graph-populate-model.md`

`delete-unused-classes` passes for the classes this change adds. Graph and ModelNode hold NodeLines and FileTexts by composition (`+ << composition >> file_texts: FileTexts`, `+ << composition >> lines: NodeLines`), and NodeLines writes through FileTexts. The model document's arrows give no class a use the rule counts: Nodes, Edges, Rules and Call, which the code does use, are flagged the same way. A model class is counted as used only when a code class of its name is, and these two have no code yet. The hits on the prose sections (Explorer answers, GraphReads (graph_reads.py), and the rest) were there before this change and are out of its scope.

## Graph hits judged noise

| File:line | Rule | Why it is noise |
|---|---|---|
| harness/graph/.context/graph-populate-model.md:299 | delete-unused-classes | NodeLines is held by ModelNode (`<< composition >> lines`); it has no code yet, so nothing of its name is used |
| harness/graph/.context/graph-populate-model.md:321 | delete-unused-classes | FileTexts is held by Graph (`<< composition >> file_texts`) and written through by NodeLines; it has no code yet |
