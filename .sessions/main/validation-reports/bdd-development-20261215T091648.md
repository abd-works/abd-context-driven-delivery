# Graph rule validation

**Generated:** 2026-12-15 09:16:57 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-code-20261215T091648\graph.json`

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

**Total graph violations:** 91
**Rules with graph hits:** 14
**Candidates for the judge to read:** 201. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 106

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `node-tools-first`

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

**Candidates for the judge to read:** 7

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L35): Operation `__init__`: Operation '__init__' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L31): Operation `from_class`: Operation 'from_class' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L74): Operation `_as_imported_in`: Operation '_as_imported_in' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L87): Operation `held_by`: Operation 'held_by' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L94): Operation `refused`: Operation 'refused' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L198): Operation `persist`: Operation 'persist' reaches into a collaborator's private state.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L363): Operation `from_graph_node`: Operation 'from_graph_node' reaches into a collaborator's private state.

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 8

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L233): Operation `files_followed`: Operation 'ClassReferences.files_followed' hands its parameter 'file' on unchanged to 2 other classes: ClassReferences.files_followed, ScriptImports.class_references, path_aliases. Read which object should hold the file, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L264): Operation `brings_in`: Operation 'ClassReferences.brings_in' hands its parameter 'file' on unchanged to 2 other classes: ClassReferences.brings_in, ScriptImports.class_references, path_aliases. Read which object should hold the file, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L62): Operation `_statement`: Operation 'ScriptTypeImports._statement' hands its parameter 'name' on unchanged to 2 other classes: ScriptTypeImports._statement, ScriptTypeImports._files_importing, ClassReferences.imports_called, _called. Read which object should hold the name, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L30): Operation `told`: Operation 'TypeImports.told' hands its parameter 'after' on unchanged to 2 other classes: TypeImports.told, TypeImports._needed_by_script, ScriptTypeImports.needed_by, ScriptTypeImports.named_first_in, marks_on, code_of. Read which object should hold the after, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L68): Operation `_module_of`: Operation 'TypeImports._module_of' hands its parameter 'name' on unchanged to 2 other classes: TypeImports._module_of, TypeImports._module_imported_elsewhere, ClassReferences.imports_called, _called. Read which object should hold the name, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L135): Operation `refused_for`: Operation 'AssociatedEntities.refused_for' hands its parameter 'target' on unchanged to 3 other classes: AssociatedEntities.refused_for, BlockLinks.refused_for, AssociatedEntities.refused_in, entered_only_by_root. Read which object should hold the target, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L751): Operation `renamed_on_own_lines`: Operation 'DomainClass.renamed_on_own_lines' hands its parameter 'name' on unchanged to 2 other classes: DomainClass.renamed_on_own_lines, DomainClass._renamed_with_code, DescribedBlock.renamed, DomainClass.reference_renamed. Read which object should hold the name, so the operations below it read it there.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L853): Operation `_span_rendered`: Operation 'DomainClass._span_rendered' hands its parameter 'logged' on unchanged to 2 other classes: DomainClass._span_rendered, DomainClass._own_edit_rendered, MembersInCode.written_over, TypeImports.told, TypeImports._module_of. Read which object should hold the logged, so the operations below it read it there.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L651): Operation `moved_under`: Operation 'moved_under' is 25 statements (max 20).

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

**Graph violations:** 11

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L86): Operation `_parameters_end`: Operation '_parameters_end' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L131): Operation `_runs_alone`: Operation '_runs_alone' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L142): Operation `_as_they_are`: Operation '_as_they_are' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L261): Operation `_of_no_kind`: Operation '_of_no_kind' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L311): Operation `_is_above`: Operation '_is_above' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L250): Operation `moved_to_file`: Operation 'moved_to_file' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L358): Operation `loads_type`: Operation 'loads_type' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L371): Operation `kind_written_by`: Operation 'kind_written_by' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1140): Operation `replayed_at`: Operation 'replayed_at' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_constructor.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_constructor.py#L132): Operation `_parameters_of`: Operation '_parameters_of' is a staticmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L95): Operation `_declared_on`: Operation '_declared_on' is a staticmethod; prefer an instance operation.

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L815): Operation `span_edited`: Operation 'span_edited' nests control flow 5 levels deep (max 3).

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L222): Operation `part_at`: Operation 'part_at' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1140): Operation `replayed_at`: Operation 'replayed_at' raises a built-in failure on an empty or missing value. When nothing is there, answer an empty result; when what is there cannot be read, or the call cannot do what was asked, refuse with a failure the program declares and names.

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L292): Parameter `at`: Parameter 'at' does not reveal intent.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_constructor.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_constructor.py#L77): Parameter `at`: Parameter 'at' does not reveal intent.

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:408](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:410](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L410)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' has a descriptive comment; use invariants only.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L347): Operation `__init__`: Operation '__init__' has a descriptive comment.

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 15

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L138): Operation `_importers_read`: Function '_importers_read' has 14 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L170): Operation `imports_called`: Function 'imports_called' has 16 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L233): Operation `files_followed`: Function 'files_followed' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L292): Operation `_is_another_card`: Function '_is_another_card' has 14 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L174): Operation `taken_out`: Function 'taken_out' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L275): Operation `put_in`: Function 'put_in' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L30): Operation `told`: Function 'told' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L143): Operation `changed_on`: Function 'changed_on' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L410): Operation `_link_edited`: Function '_link_edited' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L520): Property `_identity_properties`: Property '_identity_properties' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L790): Operation `_peers_renamed`: Function '_peers_renamed' has 19 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L815): Operation `span_edited`: Function 'span_edited' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L917): Operation `_member_edit_taken`: Function '_member_edit_taken' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1163): Operation `identity_set`: Function 'identity_set' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L100): Operation `_declare`: Function '_declare' has 11 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L170): Operation `imports_called`: Function 'imports_called' has a readability score of 18 (cognitive complexity; higher is harder to read), over the limit of 15. Return early for the failing cases and take nested loops and conditions out into named functions.

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L73): OoadClass `ClassReferences`: Class 'ClassReferences' has a total complexity of 212 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L36): OoadClass `MemberLines`: Class 'MemberLines' has a total complexity of 154 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' has a total complexity of 316 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L73): OoadClass `ClassReferences`: Class 'ClassReferences' has 50 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L36): OoadClass `MemberLines`: Class 'MemberLines' has 32 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' has 77 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L51): OoadClass `MemberDeclaration`: Class 'MemberDeclaration' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L44): OoadClass `BlockLinks`: Class 'BlockLinks' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L131): OoadClass `DomainNode`: Class 'DomainNode' has 3 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' has 4 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1218): OoadClass `DomainEvent`: Class 'DomainEvent' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L30): OoadClass `ClassInCode`: Class 'ClassInCode' has 3 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L94): OoadClass `ClassRenamedInCode`: Class 'ClassRenamedInCode' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' has 17 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' has 107 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:430](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L430)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:431](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:432](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L432)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:433](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L433)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:434](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L434)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:231](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L231)

**Candidates for the judge to read:** 77

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L45): Operation `modules_of`: No observation or step reaches the public operation 'modules_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L68): Operation `written`: No observation or step reaches the public operation 'written', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L63): Operation `given_to`: No observation or step reaches the public operation 'given_to', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L98): Operation `renamed`: No observation or step reaches the public operation 'renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L107): Operation `lines_renamed`: No observation or step reaches the public operation 'lines_renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L196): Operation `callers_of`: No observation or step reaches the public operation 'callers_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L205): Operation `files_naming_member`: No observation or step reaches the public operation 'files_naming_member', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L215): Operation `files_giving_argument`: No observation or step reaches the public operation 'files_giving_argument', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L227): Operation `read`: No observation or step reaches the public operation 'read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L233): Operation `files_followed`: No observation or step reaches the public operation 'files_followed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L244): Operation `edges_to`: No observation or step reaches the public operation 'edges_to', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L249): Operation `edges_from`: No observation or step reaches the public operation 'edges_from', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L253): Operation `extended_by`: No observation or step reaches the public operation 'extended_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L257): Operation `files_meaning`: No observation or step reaches the public operation 'files_meaning', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L264): Operation `brings_in`: No observation or step reaches the public operation 'brings_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L270): Operation `importers_of`: No observation or step reaches the public operation 'importers_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L276): Operation `other_cards`: No observation or step reaches the public operation 'other_cards', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L325): Operation `nodes_carded_at`: No observation or step reaches the public operation 'nodes_carded_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L335): Operation `classes_named`: No observation or step reaches the public operation 'classes_named', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L339): Operation `document_lines`: No observation or step reaches the public operation 'document_lines', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L385): Operation `declaring_files_read`: No observation or step reaches the public operation 'declaring_files_read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L393): Operation `importing_files`: No observation or step reaches the public operation 'importing_files', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L398): Operation `nodes_of`: No observation or step reaches the public operation 'nodes_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L403): Operation `callers_renamed`: No observation or step reaches the public operation 'callers_renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L419): Operation `names_in`: No observation or step reaches the public operation 'names_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L426): Operation `lines_now`: No observation or step reaches the public operation 'lines_now', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L451): Operation `file_at`: No observation or step reaches the public operation 'file_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L95): Operation `member`: No observation or step reaches the public operation 'member', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L54): Operation `renamed`: No observation or step reaches the public operation 'renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L195): Operation `assigned_at`: No observation or step reaches the public operation 'assigned_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L199): Operation `assignment_taken_out`: No observation or step reaches the public operation 'assignment_taken_out', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L235): Operation `stands_before`: No observation or step reaches the public operation 'stands_before', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L51): Operation `lines_unimported`: No observation or step reaches the public operation 'lines_unimported', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L20): Operation `read_by`: No observation or step reaches the public operation 'read_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L74): Operation `handed`: No observation or step reaches the public operation 'handed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L79): Operation `taken_by`: No observation or step reaches the public operation 'taken_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L83): Operation `linked`: No observation or step reaches the public operation 'linked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L87): Operation `held_by`: No observation or step reaches the public operation 'held_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L90): Operation `name_of`: No observation or step reaches the public operation 'name_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L94): Operation `refused`: No observation or step reaches the public operation 'refused', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L98): Operation `refused_for`: No observation or step reaches the public operation 'refused_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L102): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L113): Operation `entered_only_by_root`: No observation or step reaches the public operation 'entered_only_by_root', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L135): Operation `refused_for`: No observation or step reaches the public operation 'refused_for', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L140): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L190): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L212): Operation `handed`: No observation or step reaches the public operation 'handed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L280): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L290): Operation `name_of`: No observation or step reaches the public operation 'name_of', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L294): Operation `refused_in`: No observation or step reaches the public operation 'refused_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L198): Operation `persist`: No observation or step reaches the public operation 'persist', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L222): Operation `part_at`: No observation or step reaches the public operation 'part_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L238): Operation `move_checked`: No observation or step reaches the public operation 'move_checked', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L243): Operation `parent_at`: No observation or step reaches the public operation 'parent_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L250): Operation `moved_to_file`: No observation or step reaches the public operation 'moved_to_file', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L274): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L358): Operation `loads_type`: No observation or step reaches the public operation 'loads_type', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L371): Operation `kind_written_by`: No observation or step reaches the public operation 'kind_written_by', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L376): Operation `span_lines`: No observation or step reaches the public operation 'span_lines', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L391): Operation `span_render`: No observation or step reaches the public operation 'span_render', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L399): Operation `described`: No observation or step reaches the public operation 'described', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L553): Operation `removed`: No observation or step reaches the public operation 'removed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L600): Operation `written_everywhere`: No observation or step reaches the public operation 'written_everywhere', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L643): Operation `moved_before`: No observation or step reaches the public operation 'moved_before', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L651): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L709): Operation `writes_edit_in`: No observation or step reaches the public operation 'writes_edit_in', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L751): Operation `renamed_on_own_lines`: No observation or step reaches the public operation 'renamed_on_own_lines', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L779): Operation `references_renamed`: No observation or step reaches the public operation 'references_renamed', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L835): Operation `span_holds_edit`: No observation or step reaches the public operation 'span_holds_edit', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L891): Operation `span_taken`: No observation or step reaches the public operation 'span_taken', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L938): Operation `rendered_at`: No observation or step reaches the public operation 'rendered_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1081): Operation `take_words_from`: No observation or step reaches the public operation 'take_words_from', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1140): Operation `replayed_at`: No observation or step reaches the public operation 'replayed_at', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1293): Operation `moved_under`: No observation or step reaches the public operation 'moved_under', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L58): Operation `written`: No observation or step reaches the public operation 'written', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L179): Operation `made_on`: No observation or step reaches the public operation 'made_on', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/types_to_import.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\types_to_import.py#L36): Operation `unimported`: No observation or step reaches the public operation 'unimported', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:232](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L232)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:233](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L233)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:234](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L234)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L20): OoadClass `BaseNotImportable`: No test names the exception 'BaseNotImportable', so no test sees it raised: add a test that breaks its invariant and expects it.

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:235](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L235)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\performance\performance.md#L140)

### `observable-behavior`

Rule text: [bdd/bdd.md:109](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L109)

### `domain-practice-alignment`

Rule text: [bdd/bdd.md:110](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L110)

### `usage-order-behaviors`

Rule text: [bdd/bdd.md:111](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L111)

### `describe-is-subject-not-internal`

Rule text: [bdd/bdd.md:112](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L112)

### `describe-is-plain-english`

Rule text: [bdd/bdd.md:113](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L113)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/typescript/typescript_imports_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\typescript\typescript_imports_spec.py#L17): Description `the imports of a TypeScript file`: Description 'the imports of a TypeScript file' reads like code, not plain English.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/event_edits_spec.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\event_edits_spec.py#L474): Context `with an event of an aggregate declared in TypeScript`: Context 'with an event of an aggregate declared in TypeScript' reads like code, not plain English.

### `shared-describe-subject`

Rule text: [bdd/bdd.md:114](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L114)

### `state-not-when`

Rule text: [bdd/bdd.md:115](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L115)

### `nest-by-enabling-events`

Rule text: [bdd/bdd.md:116](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L116)

### `context-setup-expresses-state`

Rule text: [bdd/bdd.md:117](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L117)

### `full-surface-coverage`

Rule text: [bdd/bdd.md:118](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L118)

### `scan-fixture-pair`

Rule text: [bdd/bdd.md:119](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L119)

### `node-tools-first`

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `hierarchy-preservation`

Rule text: [bdd/bdd.md:266](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L266)

### `red-then-green`

Rule text: [bdd/bdd.md:347](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L347)

### `minimum-green-code-minimalism-least-production-code-that-makes-this-assertion-pass-refactor-only-while-green`

Rule text: a graph rule, written in no practice document

### `one-signature-at-a-time`

Rule text: [bdd/bdd.md:349](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L349)

### `one-assertion-per-test`

Rule text: [bdd/bdd.md:350](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L350)

### `layer-isolation`

Rule text: [bdd/bdd.md:351](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L351)

### `context-sharing`

Rule text: [bdd/bdd.md:352](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L352)

### `oo-api-design`

Rule text: [bdd/bdd.md:353](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L353)

### `honors-documented-surface-contracts`

Rule text: [bdd/bdd.md:354](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\bdd\bdd.md#L354)

### `test-structure-through-node-tools`

Rule text: [tdd/tdd.md:177](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L177)

### `suffix-names-the-tier`

Rule text: [tdd/tdd.md:180](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L180)

### `unit-tier-fakes-every-boundary`

Rule text: [tdd/tdd.md:181](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L181)

### `heavy-tier-holds-a-real-resource`

Rule text: [tdd/tdd.md:182](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L182)

### `e2e-tier-drives-browser-or-agent`

Rule text: [tdd/tdd.md:183](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L183)

### `slow-example-moves-not-the-file`

Rule text: [tdd/tdd.md:184](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L184)

### `no-skipped-or-empty-test`

Rule text: [tdd/tdd.md:185](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L185)

### `fix-every-failure-you-meet`

Rule text: [tdd/tdd.md:186](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L186)

### `module-tiers-recorded`

Rule text: [tdd/tdd.md:187](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L187)

### `story-tested-at-each-recorded-tier`

Rule text: [tdd/tdd.md:188](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L188)

### `unit-example-within-100-ms`

Rule text: [tdd/tdd.md:191](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L191)

### `unit-file-within-2-seconds`

Rule text: [tdd/tdd.md:192](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L192)

### `unit-tier-within-25-seconds`

Rule text: [tdd/tdd.md:193](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L193)

### `specs-run-in-parallel`

Rule text: [tdd/tdd.md:194](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L194)

### `heavy-spec-owns-its-resources`

Rule text: [tdd/tdd.md:195](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L195)

### `expensive-fixture-built-once`

Rule text: [tdd/tdd.md:196](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L196)

### `no-network-in-unit-test`

Rule text: [tdd/tdd.md:197](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L197)

### `test-helper-caches-what-it-was-given`

Rule text: [tdd/tdd.md:198](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L198)

### `big-load-in-heavy`

Rule text: [tdd/tdd.md:199](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L199)

### `measure-before-speeding`

Rule text: [tdd/tdd.md:200](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L200)

### `slow-test-fixed-in-slow-code`

Rule text: [tdd/tdd.md:201](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L201)

### `spec-cheap-to-import`

Rule text: [tdd/tdd.md:202](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L202)

### `no-wait-in-unit-test`

Rule text: [tdd/tdd.md:203](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L203)

### `noise-is-fixed-in-the-harness`

Rule text: [tdd/tdd.md:204](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L204)

### `heavy-file-within-30-seconds`

Rule text: [tdd/tdd.md:205](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L205)

### `e2e-file-within-60-seconds`

Rule text: [tdd/tdd.md:206](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L206)

### `heavy-load-sized-to-its-assertion`

Rule text: [tdd/tdd.md:207](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L207)

### `real-wait-set-short-by-the-spec`

Rule text: [tdd/tdd.md:208](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L208)

### `one-server-per-file`

Rule text: [tdd/tdd.md:209](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L209)

### `heavy-spec-edits-its-own-files`

Rule text: [tdd/tdd.md:210](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L210)

### `budget-never-raised`

Rule text: [tdd/tdd.md:211](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L211)

### `stubbed-boundary-has-heavy-coverage`

Rule text: [tdd/tdd.md:214](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L214)

### `heavy-example-has-a-stubbed-twin`

Rule text: [tdd/tdd.md:215](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L215)

### `heavy-run-within-the-hour`

Rule text: [tdd/tdd.md:218](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L218)

### `e2e-run-within-the-day`

Rule text: [tdd/tdd.md:219](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L219)

### `every-run-reviewed`

Rule text: [tdd/tdd.md:220](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L220)

### `missed-change-adds-a-test-first`

Rule text: [tdd/tdd.md:221](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L221)

### `release-follows-a-green-e2e`

Rule text: [tdd/tdd.md:222](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L222)

### `person-accepts-the-baseline`

Rule text: [tdd/tdd.md:223](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L223)

### `act-follows-the-realization`

Rule text: [tdd/tdd.md:247](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\tdd\tdd.md#L247)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1269): Parameter `payload`: Parameter 'payload' is vague. Use a domain-specific name.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1269): Operation `set_payload`: Parameter 'payload' in 'set_payload' is vague.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 60

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L45): Operation `modules_of`: Operation 'modules_of': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L68): Operation `written`: Operation 'written': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L46): OoadClass `KeptCalls`: Class 'KeptCalls': no use the graph can see, but 17 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L98): Operation `renamed`: Operation 'renamed': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L196): Operation `callers_of`: Operation 'callers_of': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L205): Operation `files_naming_member`: Operation 'files_naming_member': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L215): Operation `files_giving_argument`: Operation 'files_giving_argument': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L233): Operation `files_followed`: Operation 'files_followed': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L244): Operation `edges_to`: Operation 'edges_to': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L249): Operation `edges_from`: Operation 'edges_from': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L253): Operation `extended_by`: Operation 'extended_by': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L257): Operation `files_meaning`: Operation 'files_meaning': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L264): Operation `brings_in`: Operation 'brings_in': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L270): Operation `importers_of`: Operation 'importers_of': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L276): Operation `other_cards`: Operation 'other_cards': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L314): Property `every_model_document`: Property 'every_model_document': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L321): Property `nodes_named`: Property 'nodes_named': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L325): Operation `nodes_carded_at`: Operation 'nodes_carded_at': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L331): Property `card`: Property 'card': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L335): Operation `classes_named`: Operation 'classes_named': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L359): Property `is_opened_by_names`: Property 'is_opened_by_names': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L385): Operation `declaring_files_read`: Operation 'declaring_files_read': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L393): Operation `importing_files`: Operation 'importing_files': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L398): Operation `nodes_of`: Operation 'nodes_of': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L403): Operation `callers_renamed`: Operation 'callers_renamed': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L451): Operation `file_at`: Operation 'file_at': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L455): Property `texts`: Property 'texts': no use the graph can see, but 18 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L46): Property `held_as`: Property 'held_as': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L71): Operation `read`: Operation 'read': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L95): Operation `member`: Operation 'member': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L54): Operation `renamed`: Operation 'renamed': no use the graph can see, but 6 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L195): Operation `assigned_at`: Operation 'assigned_at': no use the graph can see, but 6 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L199): Operation `assignment_taken_out`: Operation 'assignment_taken_out': no use the graph can see, but 6 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L235): Operation `stands_before`: Operation 'stands_before': no use the graph can see, but 6 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L51): Operation `lines_unimported`: Operation 'lines_unimported': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L20): Operation `read_by`: Operation 'read_by': no use the graph can see, but 59 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L87): Operation `held_by`: Operation 'held_by': no use the graph can see, but 46 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L94): Operation `refused`: Operation 'refused': no use the graph can see, but 46 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L115): Operation `_is_written_in`: Operation '_is_written_in': no use the graph can see, but 30 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L121): Operation `_line_of`: Operation '_line_of': no use the graph can see, but 30 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L198): Operation `persist`: Operation 'persist': no use the graph can see, but 63 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L222): Operation `part_at`: Operation 'part_at': no use the graph can see, but 63 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L243): Operation `parent_at`: Operation 'parent_at': no use the graph can see, but 63 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L250): Operation `moved_to_file`: Operation 'moved_to_file': no use the graph can see, but 63 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L358): Operation `loads_type`: Operation 'loads_type': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L371): Operation `kind_written_by`: Operation 'kind_written_by': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L376): Operation `span_lines`: Operation 'span_lines': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L391): Operation `span_render`: Operation 'span_render': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L399): Operation `described`: Operation 'described': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L410): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L600): Operation `written_everywhere`: Operation 'written_everywhere': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L643): Operation `moved_before`: Operation 'moved_before': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L779): Operation `references_renamed`: Operation 'references_renamed': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L835): Operation `span_holds_edit`: Operation 'span_holds_edit': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L891): Operation `span_taken`: Operation 'span_taken': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L938): Operation `rendered_at`: Operation 'rendered_at': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L983): Property `takes_new_member`: Property 'takes_new_member': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1081): Operation `take_words_from`: Operation 'take_words_from': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1140): Operation `replayed_at`: Operation 'replayed_at': no use the graph can see, but 99 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1308): Operation `_link_edited`: Operation '_link_edited': no use the graph can see, but 67 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L73): OoadClass `ClassReferences`: Class 'ClassReferences' exposes 29 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L36): OoadClass `MemberLines`: Class 'MemberLines' exposes 15 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L44): OoadClass `BlockLinks`: Class 'BlockLinks' exposes 12 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L131): OoadClass `DomainNode`: Class 'DomainNode' exposes 11 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' exposes 30 public operations (budget ~9). Split responsibilities.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L25): Operation `__init__`: Operation '__init__' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L98): Operation `renamed`: Operation 'renamed' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L107): Operation `lines_renamed`: Operation 'lines_renamed' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L30): Operation `told`: Operation 'told' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L153): Operation `edited_with_code`: Operation 'edited_with_code' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L853): Operation `_span_rendered`: Operation '_span_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L864): Operation `_own_edit_rendered`: Operation '_own_edit_rendered' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1325): Operation `event_edited`: Operation 'event_edited' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L33): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 9

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L34): Operation `read`: Operation 'read': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L37): Operation `needed_by`: Operation 'needed_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L42): Operation `named_first_in`: Operation 'named_first_in': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L720): Operation `member_of`: Operation 'member_of': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L843): Operation `reference_renamed`: Operation 'reference_renamed': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1024): Operation `from_stereotypes`: Operation 'from_stereotypes': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1325): Operation `event_edited`: Operation 'event_edited': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1371): Operation `emitted_by`: Operation 'emitted_by': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1376): Operation `map_entry`: Operation 'map_entry': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 13

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/base_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\base_imports.py#L98): OoadClass `BaseImports`: Module function '_bare' (line 98) is only used from 'BaseImports'. Move it onto 'BaseImports' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L469): OoadClass `ClassReferences`: Module function '_called' (line 469) is only used from 'ClassReferences'. Move it onto 'ClassReferences' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L474): OoadClass `ClassReferences`: Module function '_imports_naming' (line 474) is only used from 'ClassReferences'. Move it onto 'ClassReferences' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/script_type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\script_type_imports.py#L96): OoadClass `ScriptTypeImports`: Module function '_line_naming' (line 96) is only used from 'ScriptTypeImports'. Move it onto 'ScriptTypeImports' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L108): OoadClass `TakenObjects`: Module function '_called' (line 108) is only used from 'TakenObjects'. Move it onto 'TakenObjects' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L70): OoadClass `DomainNode`: Module function '_files_declaring' (line 70) is only used from 'DomainNode'. Move it onto 'DomainNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L286): OoadClass `DomainNode`: Module function '_kind_loading' (line 286) is only used from 'DomainNode'. Move it onto 'DomainNode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1391): OoadClass `DomainClass`: Module function '_card_of' (line 1391) is only used from 'DomainClass'. Move it onto 'DomainClass' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1396): OoadClass `DomainEvent`: Module function '_heading_link' (line 1396) is only used from 'DomainEvent'. Move it onto 'DomainEvent' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L227): OoadClass `ClassLinkedInCode`: Module function '_parameters_of' (line 227) is only used from 'ClassLinkedInCode'. Move it onto 'ClassLinkedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L231): OoadClass `ClassLinkedInCode`: Module function '_places_before' (line 231) is only used from 'ClassLinkedInCode'. Move it onto 'ClassLinkedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L238): OoadClass `ClassRemovedInCode`: Module function '_needs' (line 238) is only used from 'ClassRemovedInCode'. Move it onto 'ClassRemovedInCode' as a method.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/payload_fields.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\payload_fields.py#L167): OoadClass `PayloadFields`: Module function '_as_text' (line 167) is only used from 'PayloadFields'. Move it onto 'PayloadFields' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 12

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_declaration.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_declaration.py#L51): OoadClass `MemberDeclaration`: Class 'MemberDeclaration' looks up a 'DeclaredParameter' by name (in parameters, read). Read whether 'MemberDeclaration' should hold the DeclaredParameter it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L36): OoadClass `MemberLines`: Class 'MemberLines' builds a 'DeclaredParameter' on each call (in _with_parameter), from strings or dicts. Read whether 'MemberLines' should own it: a part it builds once and keeps (composition), or a DeclaredParameter handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L36): OoadClass `MemberLines`: Class 'MemberLines' looks up a 'DeclaredParameter' by name (in _as_they_are, _with_parameter, removed). Read whether 'MemberLines' should hold the DeclaredParameter it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/member_lines.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\member_lines.py#L36): OoadClass `MemberLines`: Class 'MemberLines' builds a 'MemberDeclaration' on each call (in _declarations, _with_parameter, added, removed), from strings or dicts. Read whether 'MemberLines' should own it: a part it builds once and keeps (composition), or a MemberDeclaration handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/type_imports.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\type_imports.py#L16): OoadClass `TypeImports`: Class 'TypeImports' looks up a 'ScriptTypeImports' by name (in _needed_by_script, put_in). Read whether 'TypeImports' should hold the ScriptTypeImports it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' looks up a 'BlockLinks' by name (in _checked_to_leave_one, _link_edited, class statements). Read whether 'DomainClass' should hold the BlockLinks it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L318): OoadClass `DomainClass`: Class 'DomainClass' builds a 'ClassRenamedInCode' on each call (in _renamed_with_code), from strings or dicts. Read whether 'DomainClass' should own it: a part it builds once and keeps (composition), or a ClassRenamedInCode handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1218): OoadClass `DomainEvent`: Class 'DomainEvent' builds a 'ClassRenamedInCode' on each call (in rename), from strings or dicts. Read whether 'DomainEvent' should own it: a part it builds once and keeps (composition), or a ClassRenamedInCode handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1218): OoadClass `DomainEvent`: Class 'DomainEvent' looks up a 'DomainClass' by name (in set_payload). Read whether 'DomainEvent' should hold the DomainClass it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L1218): OoadClass `DomainEvent`: Class 'DomainEvent' builds a 'EventName' on each call (in rename), from strings or dicts. Read whether 'DomainEvent' should own it: a part it builds once and keeps (composition), or a EventName handed to it and held (association).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/class_in_code.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\class_in_code.py#L160): OoadClass `ClassLinkedInCode`: Class 'ClassLinkedInCode' looks up a 'ClassNamesUsed' by name (in _refused_while_used). Read whether 'ClassLinkedInCode' should hold the ClassNamesUsed it means, handed to it (association), or own it as a part it builds once and keeps (composition).
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/types_to_import.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\types_to_import.py#L22): OoadClass `TypesToImport`: Class 'TypesToImport' looks up a 'ScriptTypeImports' by name (in _scripts). Read whether 'TypesToImport' should hold the ScriptTypeImports it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L44): OoadClass `BlockLinks`: Class 'BlockLinks' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.
- [?] **CANDIDATE** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L125): OoadClass `AssociatedEntities`: Class 'AssociatedEntities' acts on the data bag 'LinkChange', which holds the state but no behavior; put the behavior on the resource that owns the data.

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 35

- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L53): Parameter `persisted_on`: Parameter 'persisted_on' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/clean_engineering/model/class_references.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\model\class_references.py#L77): Parameter `persisted_on`: Parameter 'persisted_on' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L54): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L58): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L62): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L67): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L74): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L79): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L108): Parameter `parameter`: Parameter 'parameter' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L132): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L143): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L165): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L172): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L204): Parameter `card`: Parameter 'card' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L212): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L215): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L218): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L230): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L230): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L245): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L245): Parameter `parameter`: Parameter 'parameter' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L245): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L257): Parameter `operation`: Parameter 'operation' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L257): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/block_links.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\block_links.py#L264): Parameter `read`: Parameter 'read' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L198): Parameter `made`: Parameter 'made' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L449): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L815): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L835): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L853): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L864): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L891): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L917): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L938): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
- [X] **ERROR** **[graph rule]** - [cdd_guidance/practices/ddd/model/building_blocks.py](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\ddd\model\building_blocks.py#L960): Parameter `arguments`: Parameter 'arguments' needs a domain-specific type, not a generic container.
