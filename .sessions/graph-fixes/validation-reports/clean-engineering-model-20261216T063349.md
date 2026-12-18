# Graph rule validation

**Generated:** 2026-12-16 06:33:50 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-model-20261216T063349\graph.json`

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
- `harness/content_viewer`
- `harness/e2e_review`
- `harness/graph`
- `harness/guidance`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `scripts`
- `space`
- `space/.context`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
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
- `tools`
- `tools/.context`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 94
**Rules with graph hits:** 8
**Candidates for the judge to read:** 100. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 37

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `model-modules-follow-the-partition`

Rule text: [clean_engineering/clean_engineering.md:269](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L269)

### `class-not-property-instance-or-subtype`

Rule text: [clean_engineering/clean_engineering.md:270](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L270)

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L27): OoadClass `GuidancePanel`: Class 'GuidancePanel' exposes 12 public operations (budget ~9). Split responsibilities.

### `gather-members-by-concept`

Rule text: [clean_engineering/clean_engineering.md:272](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L148): Concept `Keeping Up To Date`: Concept 'Keeping Up To Date' of 'RightPanel' is not named in title case: write it as 'Keeping up to Date', in its line and in its responsibility bullet.

### `write-members-under-the-divider`

Rule text: [clean_engineering/clean_engineering.md:273](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L273)

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:277](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:280](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L23): Operation `GuidancePage`: Operation 'GuidancePage' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L227): Operation `StoryPlace`: Operation 'StoryPlace' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L571): Operation `open`: Operation 'open' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L911): Operation `NodeStatus`: Operation 'NodeStatus' takes 5 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `state-change-returns-record-or-named-failure`

Rule text: [clean_engineering/clean_engineering.md:290](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L153): Operation `openSessionNamed`: Operation 'openSessionNamed' mutates state but does not return the record or a named failure.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L201): Operation `readPatterns`: Operation 'readPatterns' mutates state but does not return the record or a named failure.

### `domain-exception-carries-context`

Rule text: [clean_engineering/clean_engineering.md:291](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L291)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `write-invariants`

Rule text: [clean_engineering/clean_engineering.md:296](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L296)

### `write-interactions`

Rule text: [clean_engineering/clean_engineering.md:297](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L297)

### `no-redundant-relationship-paths`

Rule text: [clean_engineering/clean_engineering.md:298](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L298)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L183): Parameter `item`: Parameter 'item' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L187): Parameter `item`: Parameter 'item' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L785): Parameter `item`: Parameter 'item' does not reveal intent.

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `one-canonical-model-document`

Rule text: [clean_engineering/clean_engineering.md:305](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L305)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L85): OoadClass `GuidancePanelView`: Class 'GuidancePanelView': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L223): OoadClass `StoryPlace`: Class 'StoryPlace': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L236): OoadClass `NodeEditorPane`: Class 'NodeEditorPane': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L240): OoadClass `NodeGraphView`: Class 'NodeGraphView': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L414): OoadClass `FidelitySessionOutputClientGenerated`: Class 'FidelitySessionOutputClientGenerated': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L768): OoadClass `ItemClientGenerated`: Class 'ItemClientGenerated': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L781): OoadClass `ItemStepClientGenerated`: Class 'ItemStepClientGenerated': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 78

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L23): Operation `GuidancePage`: Operation 'GuidancePage': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L33): Operation `open`: Operation 'open': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L36): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L41): Operation `queueChanged`: Operation 'queueChanged': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L46): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L159): Operation `RightPanelView`: Operation 'RightPanelView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L164): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L176): Operation `QueuedCardsView`: Operation 'QueuedCardsView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L180): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L183): Operation `accept`: Operation 'accept': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L187): Operation `answer`: Operation 'answer': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L197): Operation `StoryExplorerPane`: Operation 'StoryExplorerPane': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L204): Operation `select`: Operation 'select': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L207): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L215): Operation `StoryExplorerView`: Operation 'StoryExplorerView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L219): Operation `go`: Operation 'go': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L220): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L280): Operation `SessionsView`: Operation 'SessionsView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L284): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L316): Operation `SessionView`: Operation 'SessionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L320): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L355): Operation `GuidanceSelectionView`: Operation 'GuidanceSelectionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L359): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L380): Operation `StageSelectionView`: Operation 'StageSelectionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L384): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L406): Operation `PracticeSessionOutputView`: Operation 'PracticeSessionOutputView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L410): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L444): Operation `FormatGroupView`: Operation 'FormatGroupView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L449): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L486): Operation `RulesCollectionView`: Operation 'RulesCollectionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L491): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L494): Operation `openViolations`: Operation 'openViolations': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L513): Operation `RuleView`: Operation 'RuleView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L517): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L555): Operation `RepoView`: Operation 'RepoView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L559): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L581): Operation `ReposView`: Operation 'ReposView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L585): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L609): Operation `FixSending`: Operation 'FixSending': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L615): Operation `open_from`: Operation 'open_from': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L616): Operation `choose_chat`: Operation 'choose_chat': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L622): Operation `show_file`: Operation 'show_file': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L623): Operation `tell_failure`: Operation 'tell_failure': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L624): Operation `send_directly`: Operation 'send_directly': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L625): Operation `send`: Operation 'send': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L652): Operation `FixSendingView`: Operation 'FixSendingView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L656): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L711): Operation `FailureView`: Operation 'FailureView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L716): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L720): Operation `sendToFix`: Operation 'sendToFix': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L727): Operation `FailureFixView`: Operation 'FailureFixView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L731): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L859): Operation `PaneTogglesView`: Operation 'PaneTogglesView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L863): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L871): Operation `PanesView`: Operation 'PanesView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L877): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L879): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L882): Operation `openCards`: Operation 'openCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L884): Operation `dragSplitter`: Operation 'dragSplitter': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L891): Operation `PaneView`: Operation 'PaneView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L895): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L901): Operation `changed`: Operation 'changed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L903): Operation `openCards`: Operation 'openCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L911): Operation `NodeStatus`: Operation 'NodeStatus': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L925): Operation `NodeView`: Operation 'NodeView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L934): Operation `renderNode`: Operation 'renderNode': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L936): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L944): Operation `NodeStatusView`: Operation 'NodeStatusView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L950): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L951): Operation `listCards`: Operation 'listCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L953): Operation `openCards`: Operation 'openCards': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L983): Operation `AppView`: Operation 'AppView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L987): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1021): Operation `ServerHealthView`: Operation 'ServerHealthView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1025): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1055): Operation `CddVersionView`: Operation 'CddVersionView': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1060): Operation `render`: Operation 'render': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1062): Operation `update`: Operation 'update': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 81

- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L141): Operation `openErrors`: Operation 'openErrors': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L143): Operation `openQueuedCards`: Operation 'openQueuedCards': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L151): Operation `changed`: Operation 'changed': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L262): Operation `SessionsClientGenerated`: Operation 'SessionsClientGenerated': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L267): Operation `restrictToActive`: Operation 'restrictToActive': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L270): Operation `show`: Operation 'show': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L272): Operation `open`: Operation 'open': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L293): Operation `SessionClientGenerated`: Operation 'SessionClientGenerated': no use the graph can see, but 20 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L298): Operation `guidanceSelection`: Operation 'guidanceSelection': no use the graph can see, but 20 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L300): Operation `handoffSession`: Operation 'handoffSession': no use the graph can see, but 20 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L306): Operation `after`: Operation 'after': no use the graph can see, but 20 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L309): Operation `select`: Operation 'select': no use the graph can see, but 20 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L341): Operation `GuidanceSelectionClientGenerated`: Operation 'GuidanceSelectionClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L347): Operation `load`: Operation 'load': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L368): Operation `StageSelectionClientGenerated`: Operation 'StageSelectionClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L373): Operation `toggle`: Operation 'toggle': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L391): Operation `PracticeSessionOutputClientGenerated`: Operation 'PracticeSessionOutputClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L432): Operation `FormatGroupClientGenerated`: Operation 'FormatGroupClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L437): Operation `choose`: Operation 'choose': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L470): Operation `RulesCollectionClientGenerated`: Operation 'RulesCollectionClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L477): Operation `turnOn`: Operation 'turnOn': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L501): Operation `RuleClientGenerated`: Operation 'RuleClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L506): Operation `turnOn`: Operation 'turnOn': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L540): Operation `RepoClientGenerated`: Operation 'RepoClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L542): Operation `pushCommit`: Operation 'pushCommit': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L544): Operation `pushWork`: Operation 'pushWork': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L546): Operation `pushToMain`: Operation 'pushToMain': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L548): Operation `pull`: Operation 'pull': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L566): Operation `ReposClientGenerated`: Operation 'ReposClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L571): Operation `open`: Operation 'open': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L574): Operation `setFolder`: Operation 'setFolder': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L632): Operation `FixSendingClientGenerated`: Operation 'FixSendingClientGenerated': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L637): Operation `chooseChat`: Operation 'chooseChat': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L639): Operation `sendDirectly`: Operation 'sendDirectly': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L641): Operation `send`: Operation 'send': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L643): Operation `openFrom`: Operation 'openFrom': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L644): Operation `show`: Operation 'show': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L645): Operation `tellFailure`: Operation 'tellFailure': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L646): Operation `showFile`: Operation 'showFile': no use the graph can see, but 27 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L682): Operation `FailureClient`: Operation 'FailureClient': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L688): Operation `describe`: Operation 'describe': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L690): Operation `retry`: Operation 'retry': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L692): Operation `dismiss`: Operation 'dismiss': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L698): Operation `FailureFixClientGenerated`: Operation 'FailureFixClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L704): Operation `of`: Operation 'of': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L752): Operation `QueueClientGenerated`: Operation 'QueueClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L761): Operation `showWhole`: Operation 'showWhole': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L763): Operation `cardsAbout`: Operation 'cardsAbout': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L765): Operation `after`: Operation 'after': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L808): Operation `PaneLayoutClientGenerated`: Operation 'PaneLayoutClientGenerated': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L814): Operation `load`: Operation 'load': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L816): Operation `syncAll`: Operation 'syncAll': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L824): Operation `PaneClientGenerated`: Operation 'PaneClientGenerated': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L840): Operation `turnOn`: Operation 'turnOn': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L842): Operation `moveBefore`: Operation 'moveBefore': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L844): Operation `resize`: Operation 'resize': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L847): Operation `stackOn`: Operation 'stackOn': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L850): Operation `makeParent`: Operation 'makeParent': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L852): Operation `sync`: Operation 'sync': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L972): Operation `AppClientGenerated`: Operation 'AppClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L976): Operation `open`: Operation 'open': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1008): Operation `ServerHealthClientGenerated`: Operation 'ServerHealthClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1012): Operation `report`: Operation 'report': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1014): Operation `restart`: Operation 'restart': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1043): Operation `CddVersionClientGenerated`: Operation 'CddVersionClientGenerated': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/.context/guidance-panel-model.md](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\.context\guidance-panel-model.md#L1048): Operation `check`: Operation 'check': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L65): Property `session`: Property 'session': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L70): Property `panes`: Property 'panes': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L75): Property `practicesOn`: Property 'practicesOn': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L79): Operation `onChanged`: Operation 'onChanged': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L89): Operation `open`: Operation 'open': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L105): Operation `watchFixSending`: Operation 'watchFixSending': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L111): Operation `chooseChat`: Operation 'chooseChat': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L116): Operation `sendDirectly`: Operation 'sendDirectly': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L148): Operation `openNamed`: Operation 'openNamed': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L164): Operation `toggleGuidance`: Operation 'toggleGuidance': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L179): Operation `makePaneParent`: Operation 'makePaneParent': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L192): Operation `togglePattern`: Operation 'togglePattern': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L196): Operation `addPatternFolder`: Operation 'addPatternFolder': no use the graph can see, but 14 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/right-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\right-panel.ts#L41): Operation `openReport`: Operation 'openReport': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/right-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\right-panel.ts#L57): Operation `close`: Operation 'close': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:315](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L315)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L27): OoadClass `GuidancePanel`: Class 'GuidancePanel' has a total complexity of 111 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L27): OoadClass `GuidancePanel`: Class 'GuidancePanel' has 33 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L281): Operation `attempt`: Operation 'attempt' swallows a caught failure or hands back a fallback in its place.

### `operation-has-a-proving-test`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 13

- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L79): Operation `onChanged`: No observation or step reaches the public operation 'onChanged', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L89): Operation `open`: No observation or step reaches the public operation 'open', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L105): Operation `watchFixSending`: No observation or step reaches the public operation 'watchFixSending', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L111): Operation `chooseChat`: No observation or step reaches the public operation 'chooseChat', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L116): Operation `sendDirectly`: No observation or step reaches the public operation 'sendDirectly', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L135): Operation `refresh`: No observation or step reaches the public operation 'refresh', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L148): Operation `openNamed`: No observation or step reaches the public operation 'openNamed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L164): Operation `toggleGuidance`: No observation or step reaches the public operation 'toggleGuidance', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L179): Operation `makePaneParent`: No observation or step reaches the public operation 'makePaneParent', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L185): Operation `turnPaneOn`: No observation or step reaches the public operation 'turnPaneOn', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L192): Operation `togglePattern`: No observation or step reaches the public operation 'togglePattern', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L196): Operation `addPatternFolder`: No observation or step reaches the public operation 'addPatternFolder', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/guidance_panel/app/right-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\right-panel.ts#L62): Operation `onChanged`: No observation or step reaches the public operation 'onChanged', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\Users\jeffa\.cdd\dev\runtime-226e26f2af3c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/guidance_panel/app/guidance-panel.ts](C:\dev\abd-cdd-graph-fixes\space\guidance_panel\app\guidance-panel.ts#L105): Parameter `interval`: Parameter 'interval' is missing a type annotation.
