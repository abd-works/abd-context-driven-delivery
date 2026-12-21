# Graph rule validation

**Generated:** 2026-12-20 09:12:44 UTC
**Project:** abd-cdd-graph-fixes
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-cdd-graph-fixes\.sessions\graph-fixes\.context\checked-graphs\clean-engineering-modules-20261220T091244\graph.json`

**The session's graph also held, and practice-wide rules compared against:**
- `.`
- `.context`
- `cdd_guidance`
- `cdd_guidance/actions`
- `cdd_guidance/align`
- `cdd_guidance/builders`
- `cdd_guidance/catalog`
- `cdd_guidance/context_setup`
- `cdd_guidance/diagnostics`
- `cdd_guidance/patterns`
- `cdd_guidance/practices`
- `harness`
- `harness/.context`
- `harness/agent_tools`
- `harness/annotations`
- `harness/apps`
- `harness/catalog_generator`
- `harness/chat`
- `harness/chat-ui`
- `harness/content_viewer`
- `harness/design_canvas`
- `harness/diagnostics`
- `harness/drawio`
- `harness/e2e_review`
- `harness/evals`
- `harness/git`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/hooks`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/metrics`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `harness/windows`
- `panel/apps`
- `scripts`
- `scripts/names_exist`
- `scripts/unit_guard`
- `space`
- `space/.context`
- `space/guidance_panel`
- `space/kanban`
- `space/repo`
- `space/session`
- `story_tests`
- `story_tests/author-story-maps-with-story-editor-ui`
- `story_tests/connect-sessions-across-channels-and-apps`
- `story_tests/deliver-work-with-context-guidance`
- `story_tests/draw-practice-models-on-claude-whiteboard`
- `story_tests/edit-files-in-content-viewer`
- `story_tests/explore-files-and-folders`
- `story_tests/explore-stories-in-story-explorer`
- `story_tests/manage-cdd-through-chat-bar`
- `story_tests/manage-cdd-through-guidance-panel`
- `story_tests/manage-cdd-through-kanban-board`
- `story_tests/map-work-into-knowledge-graph`
- `story_tests/order-work-using-bots-and-queues`
- `story_tests/perform-end-to-end-testing`
- `story_tests/register-and-install-toolsets`
- `tools`
- `tools/.context`
- `tools/drawio_viewer`
- `tools/echo`
- `tools/error_display`
- `tools/granola`
- `tools/prompt_log`
- `tools/prompt_notify`
- `tools/prompt_queue`
- `tools/sub_agent`

## Summary

**Total graph violations:** 7
**Rules with graph hits:** 7
**Schema violations:** none. Every node the graph checked has what its schema asks of it.
**Rule violations:** 7, of 7 rules.
**Candidates for the judge to read:** 25. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**AI rules in scope:** 23

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `vocabulary-traces-to-source`

Rule text: [clean_engineering/clean_engineering.md:18](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L18)

### `do-not-invent-terms`

Rule text: [clean_engineering/clean_engineering.md:19](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L19)

### `do-not-invent-parallel-object-models`

Rule text: [clean_engineering/clean_engineering.md:20](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L20)

### `domain-nouns-only`

Rule text: [clean_engineering/clean_engineering.md:140](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L140)

### `named-seam-and-constraint`

Rule text: [clean_engineering/clean_engineering.md:141](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L141)

### `high-cohesion`

Rule text: [clean_engineering/clean_engineering.md:142](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L142)

### `no-module-per-class`

Rule text: [clean_engineering/clean_engineering.md:143](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L143)

### `single-boundary`

Rule text: [clean_engineering/clean_engineering.md:144](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L144)

### `deep-module`

Rule text: [clean_engineering/clean_engineering.md:148](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L148)

### `abstraction-focus`

Rule text: [clean_engineering/clean_engineering.md:149](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L149)

### `language-opens-the-card`

Rule text: [clean_engineering/clean_engineering.md:150](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L150)

### `purpose-before-mechanism`

Rule text: [clean_engineering/clean_engineering.md:151](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L151)

### `public-seam-only`

Rule text: [clean_engineering/clean_engineering.md:152](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L152)

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

### `general-purpose-surface`

Rule text: [clean_engineering/clean_engineering.md:154](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L154)

### `temporal-independence`

Rule text: [clean_engineering/clean_engineering.md:155](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L155)

### `seam-names-current-code`

Rule text: [clean_engineering/clean_engineering.md:156](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L156)

### `one-way-deps`

Rule text: [clean_engineering/clean_engineering.md:160](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L160)

### `depend-toward-stability`

Rule text: [clean_engineering/clean_engineering.md:161](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L161)

### `extensions-live-with-the-domain`

Rule text: [clean_engineering/clean_engineering.md:162](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L162)

### `low-coupling`

Rule text: [clean_engineering/clean_engineering.md:163](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L163)

### `layer-separation`

Rule text: [clean_engineering/clean_engineering.md:164](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L164)

### `target-only-where-risk-is-real`

Rule text: [performance/performance.md:121](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\performance\performance.md#L121)

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L215): Property `practice`: Property 'practice': no use the graph can see, but 12 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L488): Operation `take_fidelity`: Operation 'take_fidelity': no use the graph can see, but 12 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L940): Property `agent_operation_type`: Property 'agent_operation_type': no use the graph can see, but 26 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1040): Property `session_context`: Property 'session_context': no use the graph can see, but 26 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L235): OoadClass `OverlaysDisagree`: Class 'OverlaysDisagree': joined to no other class. Name the class that owns it, and make it a part (composition) or a held collaborator (association) of that class, or say why it stands alone. *(outside the paths this validate was given)*

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/patterns_file.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\patterns_file.py#L68): Operation `record`: Operation 'record': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 3

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L716): OoadClass `SessionBrief`: Every operation of 'SessionBrief' (3) takes 'paths'. Read whether 'SessionBrief' is made for one paths and should hold it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L997): Operation `run`: Operation 'GuidanceAction.run' hands its parameter 'action' on unchanged to 2 other classes: GuidanceAction.run, GuidanceAction.log_running, Validate._log, GuidanceAction._log. Read which object should hold the action, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1058): Operation `inject_rules`: Operation 'GuidanceAction.inject_rules' hands its parameter 'tool_use' on unchanged to 3 other classes: GuidanceAction.inject_rules, GuidanceAction._listed_inject_parts, Guidance.rules_after_edit, RulesCollection.inject_rules, RuleInjection.after_edit, RuleInjection._note_session_injected_rules. Read which object should hold the tool_use, so the operations below it read it there. *(outside the paths this validate was given)*

### `keep-class-methods-sharing-data`

Rule text: [clean_engineering/clean_engineering.md:427](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L427)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/patterns_file.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\patterns_file.py#L17): OoadClass `PatternsFile`: Class 'PatternsFile' has 2 groups of methods that share no data with one another (lack of cohesion), over the limit of 1. Each group uses none of the fields the others use, so it is a second class kept inside this one: move it out.

### `keep-module-files-maintainable`

Rule text: [clean_engineering/clean_engineering.md:431](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L431)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions#L1): Module `guidance_actions`: Module 'guidance_actions' has a file with a maintainability index of 0 (0 to 100; higher is easier to change), in harness/guidance_actions/guidance_actions.py, under the limit of 20. Split the file, and take its longest and most branching functions apart first: size and branching are what lower the index most.

### `limit-average-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:432](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L432)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions#L1): Module `guidance_actions`: Module 'guidance_actions' has classes whose total complexity averages 22.75 (the paths through all a class's methods, added up), over the limit of 15. Take the branching out of its most complex classes, into classes of their own or into data a smaller method looks up.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:428](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L428)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L849): OoadClass `GuidanceAction`: Class 'GuidanceAction' has 16 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1094): Operation `run`: Operation 'run' takes 4 parameters (maximum 3, excluding self).

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L753): Operation `_patterns_held_to`: Function '_patterns_held_to' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/generated_patterns.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\generated_patterns.py#L31): Operation `recorded_for`: Operation 'recorded_for': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/generated_patterns.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\generated_patterns.py#L39): Operation `instructions`: Operation 'instructions': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L157): Operation `from_call`: Operation 'from_call': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L498): Operation `listed`: Operation 'listed': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L569): Operation `rules_to_follow`: Operation 'rules_to_follow': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*

### `operation-has-a-proving-test`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L488): Operation `take_fidelity`: No observation or step reaches the public operation 'take_fidelity', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L1094): Operation `run`: No observation or step reaches the public operation 'run', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L175): OoadClass `GuidanceCommand`: Module function '_names_in' (line 175) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L181): OoadClass `GuidanceCommand`: Module function '_overlays_in' (line 181) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L188): OoadClass `GuidanceCommand`: Module function '_overlays_agreed' (line 188) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L195): OoadClass `GuidanceCommand`: Module function '_each_once' (line 195) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L201): OoadClass `GuidanceCommand`: Module function '_session_file_in' (line 201) is only used from 'GuidanceCommand'. Move it onto 'GuidanceCommand' as a method.

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-cdd-graph-fixes-live\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 5

- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/generated_patterns.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\generated_patterns.py#L15): OoadClass `GeneratedPatterns`: Class 'GeneratedPatterns' looks up a 'PatternsFile' by name (in _recorded_in, instructions, recorded_for). Read whether 'GeneratedPatterns' should hold the PatternsFile it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L272): OoadClass `GuidanceArgument`: Class 'GuidanceArgument' looks up a 'FidelityGuidance' by name (in _listed_formats_of, _mapped). Read whether 'GuidanceArgument' should hold the FidelityGuidance it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L272): OoadClass `GuidanceArgument`: Class 'GuidanceArgument' looks up a 'ToolsetReference' by name (in _practice_of_class). Read whether 'GuidanceArgument' should hold the ToolsetReference it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L423): OoadClass `WorkList`: Class 'WorkList' looks up a 'ToolsetReference' by name (in _made). Read whether 'WorkList' should hold the ToolsetReference it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [harness/guidance_actions/guidance_actions.py](C:\dev\abd-cdd-graph-fixes\harness\guidance_actions\guidance_actions.py#L849): OoadClass `GuidanceAction`: Class 'GuidanceAction' looks up a 'GuidanceCommand' by name (in _work_on, for_call). Read whether 'GuidanceAction' should hold the GuidanceCommand it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
