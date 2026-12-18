# Graph rule validation

**Generated:** 2026-12-18 06:47:06 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-code-20261218T064705\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/apps`
- `harness/chat`
- `harness/chat-ui`
- `harness/diagnostics`
- `harness/e2e_review`
- `harness/evals`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/installation`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/windows`
- `scripts`
- `space`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
- `space/session`
- `story_tests/author-story-maps`
- `story_tests/build-design-canvas-screens`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/explore-stories-in-story-ui`
- `story_tests/interact-with-generated-content-using-guidance-panel`
- `story_tests/interact-with-knowledge-graph-using-ui-components`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/move-work-forward`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `tools`
- `tools/error_display`
- `tools/prompt_notify`
- `tools/prompt_queue`

## Summary

**Total graph violations:** 11
**Rules with graph hits:** 5
**Candidates for the judge to read:** 22. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 45

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `node-tools-first`

Rule text: [clean_engineering/clean_engineering.md:392](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L392)

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L658): OoadClass `SessionBrief`: Every operation of 'SessionBrief' (3) takes 'paths'. Read whether 'SessionBrief' is made for one paths and should hold it.

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:397](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L397)

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:398](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L398)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `simplify-control-flow`

Rule text: [clean_engineering/clean_engineering.md:400](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L400)

### `errors-out-of-existence`

Rule text: [clean_engineering/clean_engineering.md:288](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L288)

### `refuse-unreadable-input`

Rule text: [clean_engineering/clean_engineering.md:289](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L289)

### `no-prototype-swapping`

Rule text: [clean_engineering/clean_engineering.md:403](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L403)

### `use-intention-revealing-names`

Rule text: [clean_engineering/clean_engineering.md:302](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L302)

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `provide-meaningful-context`

Rule text: [clean_engineering/clean_engineering.md:408](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L408)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `no-legacy-api-after-refactor`

Rule text: [clean_engineering/clean_engineering.md:410](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L410)

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:414](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L414)

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:415](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L415)

### `limit-comments`

Rule text: [clean_engineering/clean_engineering.md:292](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L292)

### `source-parses`

Rule text: [clean_engineering/clean_engineering.md:417](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L417)

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L142): Operation `_from_entries`: Function '_from_entries' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `keep-functions-readable`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

### `limit-function-lines`

Rule text: [clean_engineering/clean_engineering.md:424](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L424)

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L97): OoadClass `GuidanceCommand`: Class 'GuidanceCommand' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:429](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L429)

### `limit-module-file-lines`

Rule text: [clean_engineering/clean_engineering.md:430](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L430)

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:431](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:432](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L432)

### `limit-copied-code-blocks`

Rule text: [clean_engineering/clean_engineering.md:433](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L433)

### `limit-modules-importing`

Rule text: [clean_engineering/clean_engineering.md:434](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L434)

### `operation-has-a-proving-test`

Rule text: [tdd/tdd.md:232](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L232)

**Candidates for the judge to read:** 10

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L431): Operation `take_fidelity`: No observation or step reaches the public operation 'take_fidelity', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L512): Operation `rules_to_follow`: No observation or step reaches the public operation 'rules_to_follow', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L579): Operation `log_session_invocation`: No observation or step reaches the public operation 'log_session_invocation', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L594): Operation `source_label`: No observation or step reaches the public operation 'source_label', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L626): Operation `read`: No observation or step reaches the public operation 'read', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L668): Operation `overlay_rules`: No observation or step reaches the public operation 'overlay_rules', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L680): Operation `replaced_rules`: No observation or step reaches the public operation 'replaced_rules', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L686): Operation `pattern_rules`: No observation or step reaches the public operation 'pattern_rules', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1024): Operation `works_on_fidelities`: No observation or step reaches the public operation 'works_on_fidelities', directly or through an operation it invokes: add a test that invokes it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1028): Operation `run`: No observation or step reaches the public operation 'run', directly or through an operation it invokes: add a test that invokes it.

### `class-demonstrated-by-a-test`

Rule text: [tdd/tdd.md:233](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L233)

### `invariant-has-a-failing-case`

Rule text: [tdd/tdd.md:234](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L234)

### `declared-exception-raised-by-a-test`

Rule text: [tdd/tdd.md:235](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L235)

### `every-branch-taken-by-a-test`

Rule text: [tdd/tdd.md:236](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\tdd\tdd.md#L236)

### `target-has-budget-test`

Rule text: [performance/performance.md:137](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L137)

### `latest-measurement-meets-target`

Rule text: [performance/performance.md:138](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L138)

### `measurement-is-current`

Rule text: [performance/performance.md:139](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L139)

### `measure-says-what-it-times`

Rule text: [performance/performance.md:140](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L140)

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L579): Operation `log_session_invocation`: Operation 'log_session_invocation': no use the graph can see, but another file imports its name, but the read joined no call to it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L874): Property `agent_operation_type`: Property 'agent_operation_type': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L923): Operation `_tool_inside`: Operation '_tool_inside': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L966): Property `rules_to_follow`: Property 'rules_to_follow': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L974): Property `session_context`: Property 'session_context': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 7

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L190): Property `practice`: Property 'practice': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L431): Operation `take_fidelity`: Operation 'take_fidelity': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L594): Operation `source_label`: Operation 'source_label': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L626): Operation `read`: Operation 'read': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L631): Operation `wrote`: Operation 'wrote': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1024): Operation `works_on_fidelities`: Operation 'works_on_fidelities': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.
- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1028): Operation `run`: Operation 'run': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1028): Operation `run`: Operation 'run' takes 4 parameters (maximum 3, excluding self).

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L885): Operation `listed`: Operation 'listed': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L889): Operation `session_practice`: Operation 'session_practice': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L941): Operation `log_running`: Operation 'log_running': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it.

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L170): OoadClass `GuidanceCommand`: Module function '_names_in' (line 170) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L176): OoadClass `GuidanceCommand`: Module function '_session_file_in' (line 176) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L787): OoadClass `GuidanceAction`: Class 'GuidanceAction' looks up a 'GuidanceCommand' by name (in _work_on, for_call). Read whether 'GuidanceAction' should hold the GuidanceCommand it means, handed to it (association), or own it as a part it builds once and keeps (composition).

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L176): Parameter `sent`: Parameter 'sent' needs a domain-specific type, not a generic container.
