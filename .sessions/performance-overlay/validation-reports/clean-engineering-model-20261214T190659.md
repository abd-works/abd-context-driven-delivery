# Graph rule validation

**Generated:** 2026-12-14 19:07:31 UTC
**Project:** performance-overlay-d2f0df
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\.sessions\performance-overlay\.context\checked-graphs\clean-engineering-model-20261214T190659\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/align`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness/apps`
- `harness/chat`
- `harness/diagnostics`
- `harness/graph`
- `harness/installation`
- `harness/mcp`
- `harness/release`
- `harness/windows`
- `scripts`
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
- `tools/error_display`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 39
**Rules with graph hits:** 5
**Candidates for the judge to read:** 5. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 37

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `model-modules-follow-the-partition`

Rule text: [clean_engineering/clean_engineering.md:269](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L269)

### `class-not-property-instance-or-subtype`

Rule text: [clean_engineering/clean_engineering.md:270](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L270)

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

### `gather-members-by-concept`

Rule text: [clean_engineering/clean_engineering.md:272](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

### `write-members-under-the-divider`

Rule text: [clean_engineering/clean_engineering.md:273](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L273)

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L7): OoadClass `UnknownMeasureType`: Class 'UnknownMeasureType' looks up a 'MeasureType' by name (in __init__). Read whether 'UnknownMeasureType' should hold the MeasureType it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:277](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:280](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L11): Operation `__init__`: Operation '__init__' takes 6 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L40): Operation `__init__`: Operation '__init__' takes 8 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L14): Operation `__init__`: Operation '__init__' takes 5 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `state-change-returns-record-or-named-failure`

Rule text: [clean_engineering/clean_engineering.md:290](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

### `domain-exception-carries-context`

Rule text: [clean_engineering/clean_engineering.md:291](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L291)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `write-invariants`

Rule text: [clean_engineering/clean_engineering.md:296](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L296)

### `write-interactions`

Rule text: [clean_engineering/clean_engineering.md:297](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L297)

### `no-redundant-relationship-paths`

Rule text: [clean_engineering/clean_engineering.md:298](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L298)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `one-canonical-model-document`

Rule text: [clean_engineering/clean_engineering.md:305](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L305)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L15): OoadClass `WrittenTarget`: Class 'WrittenTarget': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L15): OoadClass `TargetNamesItsDataset`: Class 'TargetNamesItsDataset': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L23): OoadClass `TargetHasBudgetTest`: Class 'TargetHasBudgetTest': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L31): OoadClass `LatestMeasurementMeetsTarget`: Class 'LatestMeasurementMeetsTarget': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L39): OoadClass `MeasurementIsCurrent`: Class 'MeasurementIsCurrent': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/rules/__init__.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\rules\__init__.py#L47): OoadClass `BudgetRaisedOnlyByPerson`: Class 'BudgetRaisedOnlyByPerson': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L22): OoadClass `MeasuredFactLogUnreadable`: Class 'MeasuredFactLogUnreadable': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 25

- [X] **ERROR** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L12): Operation `head`: Operation 'head': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L16): Operation `order`: Operation 'order': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L20): Operation `changed_after`: Operation 'changed_after': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L30): Operation `head`: Operation 'head': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L32): Operation `order`: Operation 'order': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/commit_history.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\commit_history.py#L34): Operation `changed_after`: Operation 'changed_after': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L26): Operation `every`: Operation 'every': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L31): Operation `from_name`: Operation 'from_name': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L40): Operation `is_within`: Operation 'is_within': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L21): Operation `from_record`: Operation 'from_record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L26): Property `key`: Property 'key': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact.py#L30): Operation `record`: Operation 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L39): Operation `record`: Operation 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L43): Operation `facts_of`: Operation 'facts_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L47): Operation `latest`: Operation 'latest': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L22): Operation `from_type`: Operation 'from_type': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L27): Property `names_its_dataset`: Property 'names_its_dataset': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L31): Operation `met_by`: Operation 'met_by': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L35): Operation `missed_by`: Operation 'missed_by': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target.py#L39): Operation `is_looser_than`: Operation 'is_looser_than': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L22): Property `is_measured`: Property 'is_measured': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L25): Property `is_met`: Property 'is_met': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L28): Property `is_current`: Property 'is_current': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L30): Operation `summary`: Operation 'summary': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/target_check.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\target_check.py#L42): Operation `checked`: Operation 'checked': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L44): Operation `read`: Operation 'read': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L48): Operation `_record`: Operation '_record': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L52): Operation `_operations_behind`: Operation '_operations_behind': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/performance/performance.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\performance.py#L21): Property `graph_overlay`: Property 'graph_overlay': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:315](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L315)

### `declared-exception-raised-by-a-test`

Rule text: a graph rule, written in no practice document

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [harness/metrics/measure_types.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measure_types.py#L7): OoadClass `UnknownMeasureType`: No test names the exception 'UnknownMeasureType', so no test sees it raised: add a test that breaks its invariant and expects it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L14): OoadClass `FactAlreadyRecorded`: No test names the exception 'FactAlreadyRecorded', so no test sees it raised: add a test that breaks its invariant and expects it.
- [X] **ERROR** **[graph rule]** - [harness/metrics/measured_fact_log.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\harness\metrics\measured_fact_log.py#L22): OoadClass `MeasuredFactLogUnreadable`: No test names the exception 'MeasuredFactLogUnreadable', so no test sees it raised: add a test that breaks its invariant and expects it.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\Users\jeffa\.cdd\dev\runtime-659072877b3d\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/performance/graph_overlay.py](C:\dev\abd-context-driven-delivery-worktrees\performance-overlay-d2f0df\cdd_guidance\practices\performance\graph_overlay.py#L40): Parameter `pattern`: Parameter 'pattern' is missing a type annotation.
