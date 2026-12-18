# Graph rule validation

**Generated:** 2026-12-16 12:02:49 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-model-20261216T120230\graph.json`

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

**Total graph violations:** 89
**Rules with graph hits:** 10
**Candidates for the judge to read:** 106. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 37

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `model-modules-follow-the-partition`

Rule text: [clean_engineering/clean_engineering.md:269](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L269)

### `class-not-property-instance-or-subtype`

Rule text: [clean_engineering/clean_engineering.md:270](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L270)

### `keep-classes-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:271](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L271)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L130): OoadClass `SessionGraph`: Class 'SessionGraph' exposes 21 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L42): OoadClass `Sessions`: Class 'Sessions' exposes 12 public operations (budget ~9). Split responsibilities.

### `gather-members-by-concept`

Rule text: [clean_engineering/clean_engineering.md:272](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L103): Concept `Taking In a Session's Log`: Concept 'Taking In a Session's Log' of 'CheckoutGraph' is not named in title case: write it as 'Taking in a Session's Log', in its line and in its responsibility bullet.

### `write-members-under-the-divider`

Rule text: [clean_engineering/clean_engineering.md:273](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L273)

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:277](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L545): OoadClass `SessionGraph`: Module function '_whole' (line 545) is only used from 'SessionGraph'. Move it onto 'SessionGraph' as a method.

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L130): OoadClass `SessionGraph`: Class 'SessionGraph' constructs 'WaitedTurn' inside its constructor.
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L42): OoadClass `Sessions`: Class 'Sessions' constructs 'ServedAnswers' inside its constructor.
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L270): OoadClass `SessionListing`: Class 'SessionListing' constructs 'WithheldBranches' inside its constructor.

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:280](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L166): Operation `switch`: Operation 'switch' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L176): Operation `SwitchedSession`: Operation 'SwitchedSession' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L345): Operation `file`: Operation 'file' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L346): Operation `add_to_chat_context`: Operation 'add_to_chat_context' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L476): Operation `append_log`: Operation 'append_log' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L551): Operation `LogLine`: Operation 'LogLine' takes 10 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `state-change-returns-record-or-named-failure`

Rule text: [clean_engineering/clean_engineering.md:290](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

### `domain-exception-carries-context`

Rule text: [clean_engineering/clean_engineering.md:291](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L291)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `write-invariants`

Rule text: [clean_engineering/clean_engineering.md:296](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L296)

### `write-interactions`

Rule text: [clean_engineering/clean_engineering.md:297](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L297)

### `no-redundant-relationship-paths`

Rule text: [clean_engineering/clean_engineering.md:298](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L298)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `one-canonical-model-document`

Rule text: [clean_engineering/clean_engineering.md:305](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L305)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L68): OoadClass `CheckoutGraph`: Class 'CheckoutGraph': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L321): OoadClass `SelectionPath`: Class 'SelectionPath': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 72

- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L176): Operation `SwitchedSession`: Operation 'SwitchedSession': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L341): Operation `read_file`: Operation 'read_file': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L343): Operation `write_file`: Operation 'write_file': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L345): Operation `file`: Operation 'file': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L346): Operation `add_to_chat_context`: Operation 'add_to_chat_context': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L353): Operation `guidance_selection`: Operation 'guidance_selection': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L361): Operation `areas`: Operation 'areas': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L363): Operation `set_area`: Operation 'set_area': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L365): Operation `work_out_areas`: Operation 'work_out_areas': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L367): Operation `add_to_area`: Operation 'add_to_area': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L369): Operation `remove_from_area`: Operation 'remove_from_area': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L371): Operation `area_nodes`: Operation 'area_nodes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L372): Operation `matching_nodes`: Operation 'matching_nodes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L373): Operation `file_nodes`: Operation 'file_nodes': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L385): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L386): Operation `set`: Operation 'set': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L388): Operation `add`: Operation 'add': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L390): Operation `work_out`: Operation 'work_out': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L393): Operation `remove`: Operation 'remove': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L395): Operation `matching`: Operation 'matching': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L396): Operation `read_from`: Operation 'read_from': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L405): Operation `missing`: Operation 'missing': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L409): Operation `reach`: Operation 'reach': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L415): Operation `nodes_of`: Operation 'nodes_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L416): Operation `matching`: Operation 'matching': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L417): Operation `read_from`: Operation 'read_from': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L418): Operation `files_of`: Operation 'files_of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L426): Operation `open`: Operation 'open': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L436): Operation `add`: Operation 'add': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L444): Operation `whole`: Operation 'whole': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L445): Operation `holds`: Operation 'holds': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L446): Operation `within`: Operation 'within': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L452): Operation `ReadFromPath`: Operation 'ReadFromPath': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L456): Operation `is_to_read`: Operation 'is_to_read': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L472): Operation `mark_loop`: Operation 'mark_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L474): Operation `read_loop`: Operation 'read_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L476): Operation `append_log`: Operation 'append_log': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L478): Operation `write_handoff`: Operation 'write_handoff': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L480): Operation `read_handoff_format`: Operation 'read_handoff_format': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L481): Operation `handoff_session`: Operation 'handoff_session': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L482): Operation `debug_session`: Operation 'debug_session': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L489): Operation `read_cdr_format`: Operation 'read_cdr_format': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L490): Operation `list_cdrs`: Operation 'list_cdrs': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L491): Operation `write_cdr`: Operation 'write_cdr': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L493): Operation `record_decisions_session`: Operation 'record_decisions_session': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L499): Operation `SessionLog`: Operation 'SessionLog': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L509): Operation `latest`: Operation 'latest': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L510): Operation `record`: Operation 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L512): Operation `by`: Operation 'by': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L513): Operation `append_trace`: Operation 'append_trace': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L514): Operation `seed_first_loop`: Operation 'seed_first_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L515): Operation `loop_at`: Operation 'loop_at': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L516): Operation `read_loop`: Operation 'read_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L517): Operation `loop_to_note`: Operation 'loop_to_note': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L518): Operation `instructions`: Operation 'instructions': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L529): Operation `ChatLog`: Operation 'ChatLog': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L533): Operation `line`: Operation 'line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L534): Operation `validation`: Operation 'validation': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L535): Operation `action`: Operation 'action': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L536): Operation `guidance_action`: Operation 'guidance_action': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L537): Operation `tool`: Operation 'tool': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L538): Operation `note`: Operation 'note': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L539): Operation `append_note`: Operation 'append_note': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L540): Operation `failure`: Operation 'failure': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L542): Operation `next_loop`: Operation 'next_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L543): Operation `mark_loop`: Operation 'mark_loop': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L551): Operation `LogLine`: Operation 'LogLine': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L572): Operation `read`: Operation 'read': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L574): Operation `names`: Operation 'names': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L583): Operation `HookLog`: Operation 'HookLog': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L587): Operation `append`: Operation 'append': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L588): Operation `stamped`: Operation 'stamped': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 74

- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L157): Operation `OpenSessions`: Operation 'OpenSessions': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L160): Operation `state`: Operation 'state': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L161): Operation `name_for`: Operation 'name_for': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L162): Operation `open`: Operation 'open': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L163): Operation `current`: Operation 'current': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L164): Operation `close`: Operation 'close': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L165): Operation `ticket_of_worktree`: Operation 'ticket_of_worktree': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L166): Operation `switch`: Operation 'switch': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L197): Operation `of_chat`: Operation 'of_chat': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L207): Operation `Session`: Operation 'Session': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L251): Operation `changed`: Operation 'changed': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L253): Operation `after`: Operation 'after': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L257): Operation `from_file`: Operation 'from_file': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L259): Operation `placed`: Operation 'placed': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L262): Operation `context_folder`: Operation 'context_folder': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L263): Operation `path_named`: Operation 'path_named': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L264): Operation `document_named`: Operation 'document_named': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L265): Operation `from_project`: Operation 'from_project': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L267): Operation `update`: Operation 'update': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L269): Operation `extra`: Operation 'extra': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L270): Operation `save`: Operation 'save': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L271): Operation `hook_log`: Operation 'hook_log': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L272): Operation `keep_file`: Operation 'keep_file': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L273): Operation `move_to_closed`: Operation 'move_to_closed': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L274): Operation `move_to_archive`: Operation 'move_to_archive': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L275): Operation `move_to_backlog`: Operation 'move_to_backlog': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L276): Operation `reopen`: Operation 'reopen': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L278): Operation `practice`: Operation 'practice': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L279): Operation `refuse_if_main`: Operation 'refuse_if_main': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L285): Operation `choose_workpath`: Operation 'choose_workpath': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L286): Operation `show`: Operation 'show': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L287): Operation `add_tag`: Operation 'add_tag': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L288): Operation `keep_text`: Operation 'keep_text': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L289): Operation `choose_overlays`: Operation 'choose_overlays': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L294): Operation `commit_pass`: Operation 'commit_pass': no use the graph can see, but 5 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L595): Operation `MainStaysOpenError`: Operation 'MainStaysOpenError': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L604): Operation `UnknownSessionError`: Operation 'UnknownSessionError': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-cdd-graph-fixes\space\session\.context\session-model.md#L614): Operation `SessionFolderHeldError`: Operation 'SessionFolderHeldError': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L166): Property `made`: Property 'made': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L191): Property `changes`: Property 'changes': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L261): Operation `moved`: Operation 'moved': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L267): Operation `failed`: Operation 'failed': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L272): Operation `hand_edit`: Operation 'hand_edit': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L277): Operation `taken_back`: Operation 'taken_back': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L281): Operation `places_put_back`: Operation 'places_put_back': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L286): Operation `kept_by_hand`: Operation 'kept_by_hand': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L291): Operation `edits_taken_out`: Operation 'edits_taken_out': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L295): Operation `not_utf8`: Operation 'not_utf8': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L299): Operation `names_not_listed`: Operation 'names_not_listed': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L325): Operation `current_of`: Operation 'current_of': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L421): Operation `changed_in_place`: Operation 'changed_in_place': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L427): Operation `read_again`: Operation 'read_again': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L435): Operation `viewed`: Operation 'viewed': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L465): Operation `overlay`: Operation 'overlay': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L471): Operation `forget`: Operation 'forget': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L503): Property `alone`: Property 'alone': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L512): Operation `violations_held`: Operation 'violations_held': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L536): Operation `broken_over_all`: Operation 'broken_over_all': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L74): Property `file_manager`: Property 'file_manager': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L104): Property `fix_sending`: Property 'fix_sending': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L110): Property `saves`: Property 'saves': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L115): Property `backlog_folder`: Property 'backlog_folder': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L128): Operation `all`: Operation 'all': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L136): Operation `read_apart`: Operation 'read_apart': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L189): Operation `create`: Operation 'create': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L257): Property `graph`: Property 'graph': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L311): Operation `branch_owners`: Operation 'branch_owners': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L415): Operation `moved`: Operation 'moved': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L437): Operation `removed`: Operation 'removed': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L470): Operation `forget_under`: Operation 'forget_under': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L481): Operation `saved_in`: Operation 'saved_in': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L489): Operation `warm_open_in`: Operation 'warm_open_in': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L496): Operation `graphs_open`: Operation 'graphs_open': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L501): Operation `named_in`: Operation 'named_in': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L124): Operation `folder_of`: Operation 'folder_of': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L148): Operation `named`: Operation 'named': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L154): Operation `folder_named`: Operation 'folder_named': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L165): Operation `with_file`: Operation 'with_file': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:315](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L315)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L42): OoadClass `Sessions`: Class 'Sessions' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L130): OoadClass `SessionGraph`: Class 'SessionGraph' has a total complexity of 121 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L130): OoadClass `SessionGraph`: Class 'SessionGraph' has 32 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L42): OoadClass `Sessions`: Class 'Sessions' has 21 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L130): OoadClass `SessionGraph`: Class 'SessionGraph' has 42 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L435): Operation `viewed`: Function 'viewed' has 19 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L512): Operation `violations_held`: Function 'violations_held' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `operation-has-a-proving-test`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 22

- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L261): Operation `moved`: No observation or step reaches the public operation 'moved', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L277): Operation `taken_back`: No observation or step reaches the public operation 'taken_back', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L291): Operation `edits_taken_out`: No observation or step reaches the public operation 'edits_taken_out', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L295): Operation `not_utf8`: No observation or step reaches the public operation 'not_utf8', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L299): Operation `names_not_listed`: No observation or step reaches the public operation 'names_not_listed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L325): Operation `current_of`: No observation or step reaches the public operation 'current_of', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L421): Operation `changed_in_place`: No observation or step reaches the public operation 'changed_in_place', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L435): Operation `viewed`: No observation or step reaches the public operation 'viewed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L465): Operation `overlay`: No observation or step reaches the public operation 'overlay', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L471): Operation `forget`: No observation or step reaches the public operation 'forget', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L536): Operation `broken_over_all`: No observation or step reaches the public operation 'broken_over_all', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L136): Operation `read_apart`: No observation or step reaches the public operation 'read_apart', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L165): Operation `with_file`: No observation or step reaches the public operation 'with_file', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L311): Operation `branch_owners`: No observation or step reaches the public operation 'branch_owners', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L317): Operation `forget`: No observation or step reaches the public operation 'forget', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L415): Operation `moved`: No observation or step reaches the public operation 'moved', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L437): Operation `removed`: No observation or step reaches the public operation 'removed', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L481): Operation `saved_in`: No observation or step reaches the public operation 'saved_in', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L484): Operation `open_in`: No observation or step reaches the public operation 'open_in', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L489): Operation `warm_open_in`: No observation or step reaches the public operation 'warm_open_in', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L496): Operation `graphs_open`: No observation or step reaches the public operation 'graphs_open', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-cdd-graph-fixes\space\session\sessions.py#L501): Operation `named_in`: No observation or step reaches the public operation 'named_in', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\Users\jeffa\.cdd\dev\runtime-4fcd6ff5174c\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/session_graph.py](C:\dev\abd-cdd-graph-fixes\space\session\session_graph.py#L171): Property `graph`: Property 'graph' nests control flow 4 levels deep (max 3).
