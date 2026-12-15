# Graph rule validation

**Generated:** 2026-12-15 08:35:26 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-model-20261215T083515\graph.json`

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

**Total graph violations:** 44
**Rules with graph hits:** 3
**Candidates for the judge to read:** 10. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:277](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:280](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L102): Operation `added`: Operation 'added' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L175): Operation `LinkEdit`: Operation 'LinkEdit' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L227): Operation `NodeChange`: Operation 'NodeChange' takes 6 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L296): Operation `failed`: Operation 'failed' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L315): Operation `FailedWrite`: Operation 'FailedWrite' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L328): Operation `HandEditConflict`: Operation 'HandEditConflict' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L408): Operation `SavedGraph`: Operation 'SavedGraph' takes 4 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

### `avoid-vague-parameter-names`

Rule text: [clean_engineering/clean_engineering.md:287](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L287)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `state-change-returns-record-or-named-failure`

Rule text: [clean_engineering/clean_engineering.md:290](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L290)

### `domain-exception-carries-context`

Rule text: [clean_engineering/clean_engineering.md:291](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L291)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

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

**Graph violations:** 9

- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L146): OoadClass `FieldText`: Class 'FieldText': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L150): OoadClass `WrittenLinks`: Class 'WrittenLinks': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L197): OoadClass `NodeAdd`: Class 'NodeAdd': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L208): OoadClass `NodeRename`: Class 'NodeRename': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L212): OoadClass `DeclaredTools`: Class 'DeclaredTools': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L302): OoadClass `FilesOfChange`: Class 'FilesOfChange': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L322): OoadClass `HandEditConflict`: Class 'HandEditConflict': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L404): OoadClass `SavedGraph`: Class 'SavedGraph': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L417): OoadClass `SessionGraph`: Class 'SessionGraph': no use — delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 28

- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L34): Operation `Graph`: Operation 'Graph': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L37): Operation `synch_turn`: Operation 'synch_turn': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L38): Operation `text_read`: Operation 'text_read': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L46): Operation `load`: Operation 'load': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L63): Operation `discard`: Operation 'discard': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L175): Operation `LinkEdit`: Operation 'LinkEdit': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L189): Operation `NodeMove`: Operation 'NodeMove': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L227): Operation `NodeChange`: Operation 'NodeChange': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L241): Operation `from_line`: Operation 'from_line': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L243): Operation `replay_on`: Operation 'replay_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L246): Operation `write_on`: Operation 'write_on': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L265): Operation `ChangeLog`: Operation 'ChangeLog': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L281): Operation `shows`: Operation 'shows': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L283): Operation `known_hash`: Operation 'known_hash': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L290): Operation `former_paths`: Operation 'former_paths': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L291): Operation `wrote`: Operation 'wrote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L292): Operation `holds`: Operation 'holds': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L293): Operation `waiting_for`: Operation 'waiting_for': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L294): Operation `left_waiting`: Operation 'left_waiting': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L295): Operation `passed_over`: Operation 'passed_over': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L296): Operation `failed`: Operation 'failed': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L297): Operation `failures_at`: Operation 'failures_at': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L298): Operation `changes_since`: Operation 'changes_since': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L299): Operation `path_since`: Operation 'path_since': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L300): Operation `turn_let_go`: Operation 'turn_let_go': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L315): Operation `FailedWrite`: Operation 'FailedWrite': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L360): Operation `HandEdit`: Operation 'HandEdit': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L366): Operation `of`: Operation 'of': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 10

- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L83): Operation `PersistentNode`: Operation 'PersistentNode': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L85): Operation `field_edited`: Operation 'field_edited': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L86): Operation `linked`: Operation 'linked': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L89): Operation `unlinked`: Operation 'unlinked': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L92): Operation `relinked`: Operation 'relinked': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L95): Operation `moved_under`: Operation 'moved_under': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L102): Operation `added`: Operation 'added': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L103): Operation `child_written`: Operation 'child_written': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L104): Operation `for_chat`: Operation 'for_chat': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/graph/.context/change-log-persistence-model.md](C:\dev\abd-context-driven-delivery\harness\graph\.context\change-log-persistence-model.md#L107): Operation `persist`: Operation 'persist': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:315](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L315)
