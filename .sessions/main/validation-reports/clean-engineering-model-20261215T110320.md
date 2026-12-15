# Graph rule validation

**Generated:** 2026-12-15 11:03:39 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-model-20261215T110320\graph.json`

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
- `harness/files_app`
- `harness/graph`
- `harness/guidance`
- `harness/mcp`
- `harness/metrics`
- `harness/process`
- `scripts`
- `space`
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

**Total graph violations:** 71
**Rules with graph hits:** 12
**Candidates for the judge to read:** 191. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 37

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `model-modules-follow-the-partition`

Rule text: [clean_engineering/clean_engineering.md:269](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L269)

### `class-not-property-instance-or-subtype`

Rule text: [clean_engineering/clean_engineering.md:270](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L270)

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 6

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L133): OoadClass `DomainNode`: Class 'DomainNode' exposes 11 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' exposes 32 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L117): OoadClass `Integration`: Class 'Integration' exposes 10 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L461): OoadClass `Aggregate`: Class 'Aggregate' exposes 25 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1277): OoadClass `BoundedContext`: Class 'BoundedContext' exposes 18 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1586): OoadClass `BoundedContextMap`: Class 'BoundedContextMap' exposes 18 public operations (budget ~9). Split responsibilities.

### `gather-members-by-concept`

Rule text: [clean_engineering/clean_engineering.md:272](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

### `write-members-under-the-divider`

Rule text: [clean_engineering/clean_engineering.md:273](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L273)

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L200): Operation `persist`: Operation 'persist' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L390): Operation `from_graph_node`: Operation 'from_graph_node' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1016): Operation `_declared_members_taken`: Operation '_declared_members_taken' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L573): Operation `change_root`: Operation 'change_root' reaches into a collaborator's private state.

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:277](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 23

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_lines.py#L106): OoadClass `AggregateLines`: Module function '_listed' (line 106) is only used from 'AggregateLines'. Move it onto 'AggregateLines' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_lines.py#L110): OoadClass `AggregateLines`: Module function '_indent' (line 110) is only used from 'AggregateLines'. Move it onto 'AggregateLines' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L72): OoadClass `DomainNode`: Module function '_files_declaring' (line 72) is only used from 'DomainNode'. Move it onto 'DomainNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L307): OoadClass `DomainNode`: Module function '_kind_loading' (line 307) is only used from 'DomainNode'. Move it onto 'DomainNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1459): OoadClass `DomainClass`: Module function '_card_of' (line 1459) is only used from 'DomainClass'. Move it onto 'DomainClass' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1464): OoadClass `DomainEvent`: Module function '_heading_link' (line 1464) is only used from 'DomainEvent'. Move it onto 'DomainEvent' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L262): OoadClass `ClassLinkedInCode`: Module function '_parameters_of' (line 262) is only used from 'ClassLinkedInCode'. Move it onto 'ClassLinkedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L266): OoadClass `ClassLinkedInCode`: Module function '_places_before' (line 266) is only used from 'ClassLinkedInCode'. Move it onto 'ClassLinkedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L273): OoadClass `ClassRemovedInCode`: Module function '_needs' (line 273) is only used from 'ClassRemovedInCode'. Move it onto 'ClassRemovedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L74): OoadClass `PythonNamesUsed`: Module function '_names_in' (line 74) is only used from 'PythonNamesUsed'. Move it onto 'PythonNamesUsed' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/event_name.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\event_name.py#L80): OoadClass `EventName`: Module function '_is_past' (line 80) is only used from 'EventName'. Move it onto 'EventName' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/class_cards.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\class_cards.py#L112): OoadClass `CardSection`: Module function '_lines_of' (line 112) is only used from 'CardSection'. Move it onto 'CardSection' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L42): OoadClass `AggregateSection`: Module function '_parts_in_order' (line 42) is only used from 'AggregateSection'. Move it onto 'AggregateSection' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L194): OoadClass `ContextSection`: Module function '_quoted' (line 194) is only used from 'ContextSection'. Move it onto 'ContextSection' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L416): OoadClass `MarkdownBoundedContextMap`: Module function '_numbered' (line 416) is only used from 'MarkdownBoundedContextMap'. Move it onto 'MarkdownBoundedContextMap' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L421): OoadClass `MarkdownBoundedContextMap`: Module function '_numbered_in' (line 421) is only used from 'MarkdownBoundedContextMap'. Move it onto 'MarkdownBoundedContextMap' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L106): OoadClass `Aggregate`: Module function '_drawn_name' (line 106) is only used from 'Aggregate'. Move it onto 'Aggregate' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1199): OoadClass `BoundedContext`: Module function '_is_own_file' (line 1199) is only used from 'BoundedContext'. Move it onto 'BoundedContext' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_constructor.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_constructor.py#L132): OoadClass `PayloadConstructor`: Module function '_parameters_of' (line 132) is only used from 'PayloadConstructor'. Move it onto 'PayloadConstructor' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L196): OoadClass `PayloadFields`: Module function '_is_one_type' (line 196) is only used from 'PayloadFields'. Move it onto 'PayloadFields' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L201): OoadClass `PayloadFields`: Module function '_as_text' (line 201) is only used from 'PayloadFields'. Move it onto 'PayloadFields' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L206): OoadClass `PayloadFields`: Module function '_declared_on' (line 206) is only used from 'PayloadFields'. Move it onto 'PayloadFields' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/types_to_import.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\types_to_import.py#L93): OoadClass `TypesToImport`: Module function '_named_in_annotations' (line 93) is only used from 'TypesToImport'. Move it onto 'TypesToImport' as a method.

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:280](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L155): Operation `edited_with_code`: Operation 'edited_with_code' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L906): Operation `_span_rendered`: Operation '_span_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L920): Operation `_own_edit_rendered`: Operation '_own_edit_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1391): Operation `event_edited`: Operation 'event_edited' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L595): Operation `_repository_kept`: Operation '_repository_kept' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L858): Operation `called`: Operation 'called' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/unmarked_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\unmarked_class.py#L35): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1327): Operation `set_payload`: Parameter 'payload' in 'set_payload' is vague.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1327): Parameter `payload`: Parameter 'payload' is vague. Use a domain-specific name.

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L232): Operation `part_at`: Operation 'part_at' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1198): Operation `replayed_at`: Operation 'replayed_at' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `state-change-returns-record-or-named-failure`

Rule text: [clean_engineering/clean_engineering.md:290](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

### `domain-exception-carries-context`

Rule text: [clean_engineering/clean_engineering.md:291](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L291)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' has a descriptive comment; use invariants only.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L368): Operation `__init__`: Operation '__init__' has a descriptive comment.

### `write-invariants`

Rule text: [clean_engineering/clean_engineering.md:296](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L296)

### `write-interactions`

Rule text: [clean_engineering/clean_engineering.md:297](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L297)

### `no-redundant-relationship-paths`

Rule text: [clean_engineering/clean_engineering.md:298](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L298)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `one-canonical-model-document`

Rule text: [clean_engineering/clean_engineering.md:305](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L305)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L200): OoadClass `BuildingBlock`: Class 'BuildingBlock': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L362): OoadClass `CodeKept`: Class 'CodeKept': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L370): OoadClass `CodeNotKept`: Class 'CodeNotKept': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L575): OoadClass `EventMapSection`: Class 'EventMapSection': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L588): OoadClass `EventMapInWords`: Class 'EventMapInWords': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L745): OoadClass `Clean Engineering conversion`: Class 'Clean Engineering conversion': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 58

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L312): Operation `ValueObject`: Operation 'ValueObject': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/.context/ddd-model.md](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\.context\ddd-model.md#L328): Operation `DomainService`: Operation 'DomainService': no use the graph can see, but 66 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L200): Operation `persist`: Operation 'persist': no use the graph can see, but 66 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L232): Operation `part_at`: Operation 'part_at': no use the graph can see, but 66 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L253): Operation `parent_at`: Operation 'parent_at': no use the graph can see, but 66 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L271): Operation `moved_to_file`: Operation 'moved_to_file': no use the graph can see, but 66 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L385): Operation `loads_type`: Operation 'loads_type': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L398): Operation `kind_written_by`: Operation 'kind_written_by': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L403): Operation `span_lines`: Operation 'span_lines': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L418): Operation `span_render`: Operation 'span_render': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L426): Operation `described`: Operation 'described': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L447): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L629): Operation `written_everywhere`: Operation 'written_everywhere': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L672): Operation `moved_before`: Operation 'moved_before': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L808): Operation `references_renamed`: Operation 'references_renamed': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L864): Operation `span_holds_edit`: Operation 'span_holds_edit': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L892): Operation `given_payload`: Operation 'given_payload': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L947): Operation `span_taken`: Operation 'span_taken': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L994): Operation `rendered_at`: Operation 'rendered_at': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1041): Property `takes_new_member`: Property 'takes_new_member': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1139): Operation `take_words_from`: Operation 'take_words_from': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1198): Operation `replayed_at`: Operation 'replayed_at': no use the graph can see, but 118 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1367): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 71 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L42): Operation `heads_next`: Operation 'heads_next': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L45): Operation `level_of`: Operation 'level_of': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L52): Property `_span`: Property '_span': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L58): Operation `moved_before`: Operation 'moved_before': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/drawn/drawn_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\drawn\drawn_map.py#L99): Property `modules_title`: Property 'modules_title': no use the graph can see, but 17 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L230): Operation `parse_as_written`: Operation 'parse_as_written': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L277): Property `holds_classes_only`: Property 'holds_classes_only': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L281): Operation `section_read`: Operation 'section_read': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L295): Operation `card_read`: Operation 'card_read': no use the graph can see, but 1 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L154): Operation `retargeted`: Operation 'retargeted': no use the graph can see, but 35 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L160): Operation `target_renamed`: Operation 'target_renamed': no use the graph can see, but 35 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L167): Operation `context_renamed`: Operation 'context_renamed': no use the graph can see, but 35 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L223): Operation `lines`: Operation 'lines': no use the graph can see, but 35 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L635): Operation `child_written`: Operation 'child_written': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L759): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L783): Operation `put_card`: Operation 'put_card': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L788): Operation `publish`: Operation 'publish': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L805): Operation `integrate_in_place`: Operation 'integrate_in_place': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L921): Property `repository`: Property 'repository': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1005): Operation `take_words_from`: Operation 'take_words_from': no use the graph can see, but 73 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1162): Operation `field_edited`: Operation 'field_edited': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1184): Property `aggregate_names`: Property 'aggregate_names': no use the graph can see, but 33 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1429): Operation `child_written`: Operation 'child_written': no use the graph can see, but 40 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1459): Operation `put_aggregate`: Operation 'put_aggregate': no use the graph can see, but 40 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1522): Operation `context_file`: Operation 'context_file': no use the graph can see, but 40 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1528): Operation `take_words_from`: Operation 'take_words_from': no use the graph can see, but 40 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1596): Operation `card_read`: Operation 'card_read': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1621): Operation `renamed`: Operation 'renamed': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1669): Operation `let_go`: Operation 'let_go': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1683): Operation `put_context`: Operation 'put_context': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1687): Operation `context_after_nested`: Operation 'context_after_nested': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1723): Property `holds_classes_only`: Property 'holds_classes_only': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1728): Operation `section_read`: Operation 'section_read': no use the graph can see, but 84 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\whiteboard\whiteboard_bounded_context_map.py#L98): Operation `board`: Operation 'board': no use the graph can see, but 7 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\whiteboard\whiteboard_bounded_context_map.py#L129): Operation `take_board`: Operation 'take_board': no use the graph can see, but 7 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 20

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L749): Operation `member_of`: Operation 'member_of': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L872): Operation `reference_renamed`: Operation 'reference_renamed': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1082): Operation `from_stereotypes`: Operation 'from_stereotypes': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1391): Operation `event_edited`: Operation 'event_edited': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1437): Operation `emitted_by`: Operation 'emitted_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1442): Operation `map_entry`: Operation 'map_entry': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L796): Operation `reaches`: Operation 'reaches': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L801): Operation `integrate_no_more`: Operation 'integrate_no_more': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L872): Operation `load_root`: Operation 'load_root': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L879): Operation `take_root`: Operation 'take_root': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L897): Operation `take_drawn_root`: Operation 'take_drawn_root': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L943): Operation `parts_written`: Operation 'parts_written': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1042): Operation `read_arrows_across`: Operation 'read_arrows_across': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1087): Operation `drawn_on_aggregate_view`: Operation 'drawn_on_aggregate_view': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1502): Operation `nest_in`: Operation 'nest_in': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1506): Operation `is_opened_by`: Operation 'is_opened_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1537): Operation `keep_note`: Operation 'keep_note': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1546): Operation `append_context`: Operation 'append_context': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1549): Operation `append_aggregate`: Operation 'append_aggregate': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1552): Operation `aggregate_named`: Operation 'aggregate_named': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:315](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L315)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 12

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L133): OoadClass `DomainNode`: Class 'DomainNode' has 3 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1276): OoadClass `DomainEvent`: Class 'DomainEvent' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L31): OoadClass `ClassInCode`: Class 'ClassInCode' has 3 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L95): OoadClass `ClassRenamedInCode`: Class 'ClassRenamedInCode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/drawio/drawio_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\drawio\drawio_bounded_context_map.py#L262): OoadClass `DrawIOBoundedContextMap`: Class 'DrawIOBoundedContextMap' has 3 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L199): OoadClass `MarkdownBoundedContextMap`: Class 'MarkdownBoundedContextMap' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L117): OoadClass `Integration`: Class 'Integration' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L461): OoadClass `Aggregate`: Class 'Aggregate' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1144): OoadClass `ContextMapping`: Class 'ContextMapping' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1277): OoadClass `BoundedContext`: Class 'BoundedContext' has 6 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\whiteboard\whiteboard_bounded_context_map.py#L78): OoadClass `WhiteboardBoundedContextMap`: Class 'WhiteboardBoundedContextMap' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/aggregate_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\aggregate_lines.py#L22): Operation `read`: Operation 'read' is 21 statements (max 20).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L680): Operation `moved_under`: Operation 'moved_under' is 25 statements (max 20).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L164): Operation `lines`: Operation 'lines' is 21 statements (max 20).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L497): Operation `move_before`: Operation 'move_before' is 22 statements (max 20).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L635): Operation `child_written`: Operation 'child_written' is 24 statements (max 20).

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 4

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' has a total complexity of 342 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L461): OoadClass `Aggregate`: Class 'Aggregate' has a total complexity of 304 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1277): OoadClass `BoundedContext`: Class 'BoundedContext' has a total complexity of 107 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1586): OoadClass `BoundedContextMap`: Class 'BoundedContextMap' has a total complexity of 108 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' has 15 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' has 80 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L461): OoadClass `Aggregate`: Class 'Aggregate' has 57 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L339): OoadClass `DomainClass`: Class 'DomainClass' has 108 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L199): OoadClass `MarkdownBoundedContextMap`: Class 'MarkdownBoundedContextMap' has 52 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L461): OoadClass `Aggregate`: Class 'Aggregate' has 89 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 15

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L447): Operation `_link_edited`: Function '_link_edited' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L548): Property `_identity_properties`: Property '_identity_properties' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L819): Operation `_peers_renamed`: Function '_peers_renamed' has 19 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L844): Operation `span_edited`: Function 'span_edited' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L892): Operation `given_payload`: Function 'given_payload' has 14 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L973): Operation `_member_edit_taken`: Function '_member_edit_taken' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L573): Operation `change_root`: Function 'change_root' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L595): Operation `_repository_kept`: Function '_repository_kept' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L635): Operation `child_written`: Function 'child_written' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1301): Operation `remove`: Function 'remove' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1386): Operation `set_dependencies`: Function 'set_dependencies' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1621): Operation `renamed`: Function 'renamed' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1669): Operation `let_go`: Function 'let_go' has 15 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L98): Operation `_declare`: Function '_declare' has 18 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\whiteboard\whiteboard_bounded_context_map.py#L104): Operation `_frames_kept`: Function '_frames_kept' has 17 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `operation-has-a-proving-test`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 74

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_in_code.py#L119): Operation `checked`: No observation or step reaches the public operation 'checked', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L200): Operation `persist`: No observation or step reaches the public operation 'persist', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L232): Operation `part_at`: No observation or step reaches the public operation 'part_at', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L248): Operation `move_checked`: No observation or step reaches the public operation 'move_checked', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L253): Operation `parent_at`: No observation or step reaches the public operation 'parent_at', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L271): Operation `moved_to_file`: No observation or step reaches the public operation 'moved_to_file', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L295): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L385): Operation `loads_type`: No observation or step reaches the public operation 'loads_type', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L398): Operation `kind_written_by`: No observation or step reaches the public operation 'kind_written_by', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L403): Operation `span_lines`: No observation or step reaches the public operation 'span_lines', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L418): Operation `span_render`: No observation or step reaches the public operation 'span_render', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L426): Operation `described`: No observation or step reaches the public operation 'described', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L581): Operation `removed`: No observation or step reaches the public operation 'removed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L629): Operation `written_everywhere`: No observation or step reaches the public operation 'written_everywhere', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L672): Operation `moved_before`: No observation or step reaches the public operation 'moved_before', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L680): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L738): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L780): Operation `renamed_on_own_lines`: No observation or step reaches the public operation 'renamed_on_own_lines', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L808): Operation `references_renamed`: No observation or step reaches the public operation 'references_renamed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L864): Operation `span_holds_edit`: No observation or step reaches the public operation 'span_holds_edit', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L887): Operation `called`: No observation or step reaches the public operation 'called', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L892): Operation `given_payload`: No observation or step reaches the public operation 'given_payload', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L947): Operation `span_taken`: No observation or step reaches the public operation 'span_taken', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L994): Operation `rendered_at`: No observation or step reaches the public operation 'rendered_at', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1139): Operation `take_words_from`: No observation or step reaches the public operation 'take_words_from', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1198): Operation `replayed_at`: No observation or step reaches the public operation 'replayed_at', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1352): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L42): Operation `heads_next`: No observation or step reaches the public operation 'heads_next', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L45): Operation `level_of`: No observation or step reaches the public operation 'level_of', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L48): Operation `ends_outline`: No observation or step reaches the public operation 'ends_outline', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/card_node_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\card_node_lines.py#L58): Operation `moved_before`: No observation or step reaches the public operation 'moved_before', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L59): Operation `written`: No observation or step reaches the public operation 'written', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L184): Operation `made_on`: No observation or step reaches the public operation 'made_on', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L26): Operation `from_file`: No observation or step reaches the public operation 'from_file', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L30): Operation `naming`: No observation or step reaches the public operation 'naming', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L34): Operation `reading`: No observation or step reaches the public operation 'reading', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L65): Operation `naming`: No observation or step reaches the public operation 'naming', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_names_used.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_names_used.py#L69): Operation `reading`: No observation or step reaches the public operation 'reading', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/described_block.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\described_block.py#L43): Operation `renamed`: No observation or step reaches the public operation 'renamed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/described_block.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\described_block.py#L55): Operation `removed`: No observation or step reaches the public operation 'removed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L230): Operation `parse_as_written`: No observation or step reaches the public operation 'parse_as_written', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L154): Operation `retargeted`: No observation or step reaches the public operation 'retargeted', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L160): Operation `target_renamed`: No observation or step reaches the public operation 'target_renamed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L167): Operation `context_renamed`: No observation or step reaches the public operation 'context_renamed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L223): Operation `lines`: No observation or step reaches the public operation 'lines', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L474): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L635): Operation `child_written`: No observation or step reaches the public operation 'child_written', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L783): Operation `put_card`: No observation or step reaches the public operation 'put_card', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L788): Operation `publish`: No observation or step reaches the public operation 'publish', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L796): Operation `reaches`: No observation or step reaches the public operation 'reaches', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L801): Operation `integrate_no_more`: No observation or step reaches the public operation 'integrate_no_more', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L805): Operation `integrate_in_place`: No observation or step reaches the public operation 'integrate_in_place', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L858): Operation `called`: No observation or step reaches the public operation 'called', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L897): Operation `take_drawn_root`: No observation or step reaches the public operation 'take_drawn_root', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1005): Operation `take_words_from`: No observation or step reaches the public operation 'take_words_from', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1157): Operation `rename`: No observation or step reaches the public operation 'rename', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1162): Operation `field_edited`: No observation or step reaches the public operation 'field_edited', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1408): Operation `renamed_on_own_lines`: No observation or step reaches the public operation 'renamed_on_own_lines', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1429): Operation `child_written`: No observation or step reaches the public operation 'child_written', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1459): Operation `put_aggregate`: No observation or step reaches the public operation 'put_aggregate', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1528): Operation `take_words_from`: No observation or step reaches the public operation 'take_words_from', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1596): Operation `card_read`: No observation or step reaches the public operation 'card_read', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1621): Operation `renamed`: No observation or step reaches the public operation 'renamed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1669): Operation `let_go`: No observation or step reaches the public operation 'let_go', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1683): Operation `put_context`: No observation or step reaches the public operation 'put_context', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1687): Operation `context_after_nested`: No observation or step reaches the public operation 'context_after_nested', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1728): Operation `section_read`: No observation or step reaches the public operation 'section_read', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1733): Operation `section_rendered`: No observation or step reaches the public operation 'section_rendered', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L1756): Operation `aggregate_at`: No observation or step reaches the public operation 'aggregate_at', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/types_to_import.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\types_to_import.py#L48): Operation `unimported`: No observation or step reaches the public operation 'unimported', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/unmarked_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\unmarked_class.py#L54): Operation `left_without`: No observation or step reaches the public operation 'left_without', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/unmarked_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\unmarked_class.py#L67): Operation `told_of`: No observation or step reaches the public operation 'told_of', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\whiteboard\whiteboard_bounded_context_map.py#L98): Operation `board`: No observation or step reaches the public operation 'board', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\whiteboard\whiteboard_bounded_context_map.py#L129): Operation `take_board`: No observation or step reaches the public operation 'take_board', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

**Graph violations:** 8

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L271): Operation `moved_to_file`: Operation 'moved_to_file' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L385): Operation `loads_type`: Operation 'loads_type' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L398): Operation `kind_written_by`: Operation 'kind_written_by' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1198): Operation `replayed_at`: Operation 'replayed_at' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\nodes.py#L699): Operation `_property_declared`: Operation '_property_declared' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/sketch/sketch_nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\sketch\sketch_nodes.py#L50): Operation `read`: Operation 'read' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/sketch/sketch_nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\sketch\sketch_nodes.py#L58): Operation `_repository`: Operation '_repository' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/unmarked_class.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\unmarked_class.py#L54): Operation `left_without`: Operation 'left_without' is a classmethod; prefer an instance operation.

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L844): Operation `span_edited`: Operation 'span_edited' nests control flow 5 levels deep (max 3).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L892): Operation `given_payload`: Operation 'given_payload' nests control flow 4 levels deep (max 3).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/markdown/nodes.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\markdown\nodes.py#L129): Operation `_read_context_line`: Operation '_read_context_line' nests control flow 4 levels deep (max 3).

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L200): Parameter `made`: Parameter 'made' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L844): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L864): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L947): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L994): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.

## Graph hits judged noise

| File:line | Rule | Why it is noise |
|---|---|---|
| cdd_guidance/practices/ddd/model/.context/ddd-model.md:362 | delete-unused-classes | ClassInCode uses CodeKept in code that is on origin/main (d05f22da2) and not yet in this checkout |
| cdd_guidance/practices/ddd/model/.context/ddd-model.md:370 | delete-unused-classes | CodeKept raises CodeNotKept in the same code |
| cdd_guidance/practices/ddd/model/.context/ddd-model.md:575 | delete-unused-classes | MarkdownBoundedContextMap uses EventMapSection in code that is on origin/main (06a48ec6b) and not yet in this checkout |
| cdd_guidance/practices/ddd/model/.context/ddd-model.md:588 | delete-unused-classes | EventMapSection raises EventMapInWords in the same code |
