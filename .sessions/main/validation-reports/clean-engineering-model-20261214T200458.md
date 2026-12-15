# Graph rule validation

**Generated:** 2026-12-14 20:05:01 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\.context\checked-graphs\clean-engineering-model-20261214T200458\graph.json`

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
- `demos/spider-man-shopping`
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
- `harness/files_app`
- `harness/git`
- `harness/graph`
- `harness/guidance`
- `harness/guidance_actions`
- `harness/hooks`
- `harness/installation`
- `harness/markdown`
- `harness/mcp`
- `harness/panes`
- `harness/process`
- `harness/release`
- `harness/whiteboard`
- `harness/windows`
- `sandbox/mm3e`
- `sandbox/space-battle`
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
- `story_tests/move-work-forward-on-board`
- `story_tests/move-work-forward-on-session-board`
- `story_tests/queue-prompts-for-later`
- `story_tests/read-files-in-content-viewer`
- `story_tests/register-and-install-toolsets`
- `story_tests/review-end-to-end-screens`
- `story_tests/review-generated-work-in-file-windows`
- `test-area/pml-web`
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

**Total graph violations:** 26
**Rules with graph hits:** 13
**Candidates for the judge to read:** 102. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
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

**Candidates for the judge to read:** 4

- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' exposes 11 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L92): OoadClass `SessionFileTools`: Class 'SessionFileTools' exposes 10 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L556): OoadClass `ChatLog`: Class 'ChatLog' exposes 10 public operations (budget ~9). Split responsibilities.
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L38): OoadClass `Sessions`: Class 'Sessions' exposes 10 public operations (budget ~9). Split responsibilities.

### `gather-members-by-concept`

Rule text: [clean_engineering/clean_engineering.md:272](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L272)

### `write-members-under-the-divider`

Rule text: [clean_engineering/clean_engineering.md:273](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L273)

### `shape-classes-around-resources`

Rule text: [clean_engineering/clean_engineering.md:274](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L274)

### `put-logic-on-the-owning-resource`

Rule text: [clean_engineering/clean_engineering.md:275](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L275)

**Candidates for the judge to read:** 27

- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L112): OoadClass `FormatGroup`: Class 'FormatGroup' builds a 'Format' on each call (in every, in_group), from strings or dicts. Read whether 'FormatGroup' should own it: a part it builds once and keeps (composition), or a Format handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L175): OoadClass `GuidanceSelection`: Class 'GuidanceSelection' looks up a 'FidelityGuidance' by name (in _format_fields, commands_on, fidelities, fidelities_of_practices, format_groups_of). Read whether 'GuidanceSelection' should hold the FidelityGuidance it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L175): OoadClass `GuidanceSelection`: Class 'GuidanceSelection' builds a 'FileListing' on each call (in listing), from strings or dicts. Read whether 'GuidanceSelection' should own it: a part it builds once and keeps (composition), or a FileListing handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L175): OoadClass `GuidanceSelection`: Class 'GuidanceSelection' looks up a 'FormatGroup' by name (in _format_fields, _select_while_held, _toggled, commands_on, format_groups_of, formats). Read whether 'GuidanceSelection' should hold the FormatGroup it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L43): OoadClass `PracticeSessionOutput`: Class 'PracticeSessionOutput' looks up a 'CanvasVersions' by name (in design_view). Read whether 'PracticeSessionOutput' should hold the CanvasVersions it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' looks up a 'DeclaredFile' by name (in _declared, _declared_files, _exists, _found, _found_by_pattern, _listed, _names, has_found_output, has_named_output). Read whether 'WrittenFiles' should hold the DeclaredFile it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' builds a 'FileEntry' on each call (in _declared_files), from strings or dicts. Read whether 'WrittenFiles' should own it: a part it builds once and keeps (composition), or a FileEntry handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' looks up a 'FileEntry' by name (in _code_under_roots, _declared_files, files_to_review). Read whether 'WrittenFiles' should hold the FileEntry it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' looks up a 'Format' by name (in _declared_files, _found, _listed_elsewhere). Read whether 'WrittenFiles' should hold the Format it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L92): OoadClass `SessionFileTools`: Class 'SessionFileTools' builds a 'ChangedArtifact' on each call (in check_changed_artifact, delete_file), from strings or dicts. Read whether 'SessionFileTools' should own it: a part it builds once and keeps (composition), or a ChangedArtifact handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L92): OoadClass `SessionFileTools`: Class 'SessionFileTools' looks up a 'Chat' by name (in add_to_chat_context). Read whether 'SessionFileTools' should hold the Chat it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L92): OoadClass `SessionFileTools`: Class 'SessionFileTools' builds a 'FileViewFilter' on each call (in file), from strings or dicts. Read whether 'SessionFileTools' should own it: a part it builds once and keeps (composition), or a FileViewFilter handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L92): OoadClass `SessionFileTools`: Class 'SessionFileTools' builds a 'SessionFile' on each call (in file), from strings or dicts. Read whether 'SessionFileTools' should own it: a part it builds once and keeps (composition), or a SessionFile handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L92): OoadClass `SessionFileTools`: Class 'SessionFileTools' looks up a 'SessionFile' by name (in add_to_chat_context, file). Read whether 'SessionFileTools' should hold the SessionFile it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L48): OoadClass `HookLog`: Class 'HookLog' builds a 'CappedLogFile' on each call (in append), from strings or dicts. Read whether 'HookLog' should own it: a part it builds once and keeps (composition), or a CappedLogFile handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L48): OoadClass `HookLog`: Class 'HookLog' looks up a 'LogTimestamp' by name (in stamped). Read whether 'HookLog' should hold the LogTimestamp it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L383): OoadClass `SessionLog`: Class 'SessionLog' builds a 'CappedLogFile' on each call (in _roll_when_full), from strings or dicts. Read whether 'SessionLog' should own it: a part it builds once and keeps (composition), or a CappedLogFile handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L383): OoadClass `SessionLog`: Class 'SessionLog' builds a 'LogLine' on each call (in seed_first_loop), from strings or dicts. Read whether 'SessionLog' should own it: a part it builds once and keeps (composition), or a LogLine handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L383): OoadClass `SessionLog`: Class 'SessionLog' looks up a 'LogTimestamp' by name (in _append, append_trace). Read whether 'SessionLog' should hold the LogTimestamp it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L556): OoadClass `ChatLog`: Class 'ChatLog' builds a 'LogLine' on each call (in action, failure, note, tool, validation), from strings or dicts. Read whether 'ChatLog' should own it: a part it builds once and keeps (composition), or a LogLine handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L38): OoadClass `Sessions`: Class 'Sessions' builds a 'Name' on each call (in create), from strings or dicts. Read whether 'Sessions' should own it: a part it builds once and keeps (composition), or a Name handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L38): OoadClass `Sessions`: Class 'Sessions' looks up a 'Repo' by name (in __init__, create, folder, repo, root, saves). Read whether 'Sessions' should hold the Repo it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L38): OoadClass `Sessions`: Class 'Sessions' looks up a 'Session' by name (in create). Read whether 'Sessions' should hold the Session it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L227): OoadClass `SessionListing`: Class 'SessionListing' builds a 'SessionClaims' on each call (in _claims_of), from strings or dicts. Read whether 'SessionListing' should own it: a part it builds once and keeps (composition), or a SessionClaims handed to it and held (association). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L333): OoadClass `HeldSessions`: Class 'HeldSessions' looks up a 'Session' by name (in _held, _let_go_of_idle_graphs, at, let_go, load, moved, removed). Read whether 'HeldSessions' should hold the Session it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L394): OoadClass `CallSessions`: Class 'CallSessions' looks up a 'Repo' by name (in of_project). Read whether 'CallSessions' should hold the Repo it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L394): OoadClass `CallSessions`: Class 'CallSessions' looks up a 'Sessions' by name (in _of_project, forget_under, named_in, of_project, open_in, saved_in). Read whether 'CallSessions' should hold the Sessions it means, handed to it (association), or own it as a part it builds once and keeps (composition). *(outside the paths this validate was given)*

### `hide-inner-details`

Rule text: [clean_engineering/clean_engineering.md:276](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L276)

### `use-property-not-accessor`

Rule text: [clean_engineering/clean_engineering.md:277](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L277)

### `prefer-class-operations`

Rule text: [clean_engineering/clean_engineering.md:278](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L278)

**Candidates for the judge to read:** 2

- [?] **CANDIDATE** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L21): OoadClass `SwitchedSession`: Module function '_switch_note' (line 21) is only used from 'SwitchedSession'. Move it onto 'SwitchedSession' as a method.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L733): OoadClass `WrittenFiles`: Module function '_once_each' (line 733) is only used from 'WrittenFiles'. Move it onto 'WrittenFiles' as a method.

### `use-explicit-dependencies`

Rule text: [clean_engineering/clean_engineering.md:279](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L279)

### `external-system-interface-is-one-way`

Rule text: [clean_engineering/clean_engineering.md:280](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L280)

### `keep-operations-single-responsibility`

Rule text: [clean_engineering/clean_engineering.md:284](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L284)

### `limit-operation-parameters`

Rule text: [clean_engineering/clean_engineering.md:285](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L285)

**Graph violations:** 5

- [X] **ERROR** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L132): Operation `switch`: Operation 'switch' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L173): Operation `__init__`: Operation '__init__' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L563): Operation `_declared_files`: Operation '_declared_files' takes 4 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/session_filter.py](C:\dev\abd-context-driven-delivery\space\session\session_filter.py#L188): Operation `_changed`: Operation '_changed' takes 5 parameters (maximum 3, excluding self).
- [X] **ERROR** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L77): Operation `__init__`: Operation '__init__' takes 10 parameters (maximum 3, excluding self).

### `hold-state-on-the-object-not-in-parameters`

Rule text: [clean_engineering/clean_engineering.md:286](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L286)

**Candidates for the judge to read:** 13

- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L58): Operation `load`: Operation 'PracticeSessionOutput.load' hands its parameter 'session' on unchanged to 4 other classes: PracticeSessionOutput.load, ToolCall.session_named, SessionOpening.named_in, CallSessions.named_in, Sessions.with_file, Sessions._is_bare_name. Read which object should hold the session, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L247): Operation `load`: Operation 'FidelitySessionOutput.load' hands its parameter 'session' on unchanged to 4 other classes: FidelitySessionOutput.load, ToolCall.session_named, SessionOpening.named_in, CallSessions.named_in, Sessions.with_file, Sessions._is_bare_name. Read which object should hold the session, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L677): Operation `_under_root`: Operation 'WrittenFiles._under_root' hands its parameter 'root' on unchanged to 2 other classes: WrittenFiles._under_root, Stories.placed_under, PracticeGuidance.placed_under. Read which object should hold the root, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L126): Operation `read_file`: Operation 'SessionFileTools.read_file' hands its parameter 'path' on unchanged to 2 other classes: SessionFileTools.read_file, SessionFiles.read, FileManager.read, FileManager._inside, FileManager._within_roots. Read which object should hold the path, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L133): Operation `write_file`: Operation 'SessionFileTools.write_file' hands its parameter 'path' on unchanged to 2 other classes: SessionFileTools.write_file, SessionFiles.write, FileManager.write, FileManager._inside, FileManager._within_roots. Read which object should hold the path, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L257): Operation `set_area`: Operation 'SessionFilterTools.set_area' hands its parameter 'practice' on unchanged to 3 other classes: SessionFilterTools.set_area, SessionFilter.set, SessionFilter._checked, GraphNodePaths.missing, GraphPractices.named. Read which object should hold the practice, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L269): Operation `add_to_area`: Operation 'SessionFilterTools.add_to_area' hands its parameter 'practice' on unchanged to 3 other classes: SessionFilterTools.add_to_area, SessionFilter.add, SessionFilter._checked, GraphNodePaths.missing, GraphPractices.named. Read which object should hold the practice, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L313): Operation `append_log`: Operation 'SessionLogTools.append_log' hands its parameter 'loop' on unchanged to 2 other classes: SessionLogTools.append_log, ChatLog.append_note, SessionLog.loop_to_note. Read which object should hold the loop, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L334): Operation `write_handoff`: Operation 'SessionLogTools.write_handoff' hands its parameter 'content' on unchanged to 2 other classes: SessionLogTools.write_handoff, SessionPaths.document_named, load_document. Read which object should hold the content, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session.py](C:\dev\abd-context-driven-delivery\space\session\session.py#L410): Operation `write_cdr`: Operation 'SessionDecisionTools.write_cdr' hands its parameter 'content' on unchanged to 2 other classes: SessionDecisionTools.write_cdr, SessionPaths.document_named, load_document. Read which object should hold the content, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L49): Operation `__init__`: Operation 'Sessions.__init__' hands its parameter 'project' on unchanged to 2 other classes: Sessions.__init__, Repo.of_project, Checkout.holding. Read which object should hold the project, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L203): Operation `switch`: Operation 'Sessions.switch' hands its parameter 'call' on unchanged to 2 other classes: Sessions.switch, OpenSessions.switch, OpenSessions._warmed, SessionGraph.warm. Read which object should hold the call, so the operations below it read it there. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L431): Operation `saved_in`: Operation 'CallSessions.saved_in' hands its parameter 'project' on unchanged to 2 other classes: CallSessions.saved_in, CallSessions.of_project, Repo.of_project, Checkout.holding. Read which object should hold the project, so the operations below it read it there. *(outside the paths this validate was given)*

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

**Candidates for the judge to read:** 1

- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L87): Parameter `value`: Parameter 'value' does not reveal intent.

### `use-consistent-naming`

Rule text: [clean_engineering/clean_engineering.md:303](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L303)

### `eliminate-duplication`

Rule text: [clean_engineering/clean_engineering.md:304](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L304)

### `one-canonical-model-document`

Rule text: [clean_engineering/clean_engineering.md:305](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L305)

### `delete-unused-classes`

Rule text: [clean_engineering/clean_engineering.md:310](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L310)

### `delete-unused-operations`

Rule text: [clean_engineering/clean_engineering.md:311](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L311)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L269): Operation `SelectionPath`: Operation 'SelectionPath': no use — delete it with its specs. Nothing calls it, on its class or on a class of its family, and none of the `code_reach` ways its `.context/config.json` names reaches it.

### `check-use-the-graph-cannot-see`

Rule text: [clean_engineering/clean_engineering.md:312](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L312)

**Candidates for the judge to read:** 37

- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L107): Operation `ticket_of_worktree`: Operation 'ticket_of_worktree': no use the graph can see, but 24 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L139): Operation `of_chat`: Operation 'of_chat': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L149): Operation `Session`: Operation 'Session': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L193): Operation `changed`: Operation 'changed': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L195): Operation `after`: Operation 'after': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L199): Operation `from_file`: Operation 'from_file': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L201): Operation `placed`: Operation 'placed': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L204): Operation `context_folder`: Operation 'context_folder': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L205): Operation `path_named`: Operation 'path_named': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L206): Operation `document_named`: Operation 'document_named': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L207): Operation `from_project`: Operation 'from_project': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L209): Operation `update`: Operation 'update': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L211): Operation `extra`: Operation 'extra': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L212): Operation `save`: Operation 'save': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L213): Operation `hook_log`: Operation 'hook_log': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L214): Operation `keep_file`: Operation 'keep_file': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L215): Operation `move_to_closed`: Operation 'move_to_closed': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L216): Operation `move_to_archive`: Operation 'move_to_archive': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L217): Operation `move_to_backlog`: Operation 'move_to_backlog': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L218): Operation `reopen`: Operation 'reopen': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L220): Operation `practice`: Operation 'practice': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L221): Operation `refuse_if_main`: Operation 'refuse_if_main': no use the graph can see, but 145 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L417): Operation `line`: Operation 'line': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/.context/session-model.md](C:\dev\abd-context-driven-delivery\space\session\.context\session-model.md#L427): Operation `mark_loop`: Operation 'mark_loop': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/.context/practices-model.md](C:\dev\abd-context-driven-delivery\space\session\practices\.context\practices-model.md#L63): Operation `select`: Operation 'select': no use the graph can see, but 20 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/.context/practices-model.md](C:\dev\abd-context-driven-delivery\space\session\practices\.context\practices-model.md#L110): Operation `load`: Operation 'load': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/.context/practices-model.md](C:\dev\abd-context-driven-delivery\space\session\practices\.context\practices-model.md#L112): Operation `toggle`: Operation 'toggle': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/.context/practices-model.md](C:\dev\abd-context-driven-delivery\space\session\practices\.context\practices-model.md#L130): Operation `load`: Operation 'load': no use the graph can see, but 2 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/.context/practices-model.md](C:\dev\abd-context-driven-delivery\space\session\practices\.context\practices-model.md#L154): Operation `has_output`: Operation 'has_output': no use the graph can see, but 6 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it.
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L269): Operation `command`: Operation 'command': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L317): Operation `select`: Operation 'select': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L97): Operation `holds`: Operation 'holds': no use the graph can see, but 8 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L567): Property `chat`: Property 'chat': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L575): Operation `validation`: Operation 'validation': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L595): Operation `guidance_action`: Operation 'guidance_action': no use the graph can see, but 3 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L112): Operation `all`: Operation 'all': no use the graph can see, but 7 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L420): Operation `forget_under`: Operation 'forget_under': no use the graph can see, but 4 calls in the files that could reach it are made on values no type says, and one may reach it. Read them, and delete it with its specs if none reaches it. *(outside the paths this validate was given)*

### `make-module-only-operations-private`

Rule text: [clean_engineering/clean_engineering.md:313](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L313)

**Candidates for the judge to read:** 12

- [?] **CANDIDATE** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L78): Operation `state`: Operation 'state': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L101): Operation `open`: Operation 'open': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L106): Operation `current`: Operation 'current': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L132): Operation `switch`: Operation 'switch': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L258): Operation `format_groups_of`: Operation 'format_groups_of': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L377): Operation `changed`: Operation 'changed': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L112): Operation `change`: Operation 'change': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L307): Operation `choose_formats`: Operation 'choose_formats': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L63): Operation `stamped`: Operation 'stamped': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L94): Operation `read`: Operation 'read': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L138): Operation `folder_named`: Operation 'folder_named': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L149): Operation `with_file`: Operation 'with_file': public on a class its module shows other modules, but only code inside the module calls it. Make it private to the module, or say which other module should call it. *(outside the paths this validate was given)*

### `connect-disconnected-classes`

Rule text: [clean_engineering/clean_engineering.md:314](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L314)

### `merge-one-class-packages`

Rule text: [clean_engineering/clean_engineering.md:315](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L315)

### `declared-exception-raised-by-a-test`

Rule text: a graph rule, written in no practice document

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/session_folder.py](C:\dev\abd-context-driven-delivery\space\session\session_folder.py#L23): OoadClass `SessionFolderHeldError`: No test names the exception 'SessionFolderHeldError', so no test sees it raised: add a test that breaks its invariant and expects it. *(outside the paths this validate was given)*

### `keep-operations-small-focused`

Rule text: [clean_engineering/clean_engineering.md:394](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L394)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L322): Operation `_select_while_held`: Operation '_select_while_held' is 22 statements (max 20).

### `limit-class-complexity`

Rule text: [clean_engineering/clean_engineering.md:422](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L422)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' has a total complexity of 167 (the paths through all its methods, added up), over the limit of 100. Find the second job the class does and give it a class of its own.

### `limit-class-coupling`

Rule text: [clean_engineering/clean_engineering.md:425](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L425)

**Graph violations:** 6

- [X] **ERROR** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L56): OoadClass `OpenSessions`: Class 'OpenSessions' has 15 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L175): OoadClass `GuidanceSelection`: Class 'GuidanceSelection' has 23 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L43): OoadClass `PracticeSessionOutput`: Class 'PracticeSessionOutput' has 18 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L226): OoadClass `FidelitySessionOutput`: Class 'FidelitySessionOutput' has 16 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' has 20 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.
- [X] **ERROR** **[graph rule]** - [space/session/sessions.py](C:\dev\abd-context-driven-delivery\space\session\sessions.py#L38): OoadClass `Sessions`: Class 'Sessions' has 20 classes it depends on (coupling between objects), over the limit of 14. Find the classes it only passes values between and let them talk to each other, or split the class by the collaborators each part needs.

### `limit-class-methods`

Rule text: [clean_engineering/clean_engineering.md:423](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L423)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' has 34 methods, over the limit of 30. Group the methods by the data they use; each group that stands alone is a class.

### `limit-class-response`

Rule text: [clean_engineering/clean_engineering.md:426](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L426)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L175): OoadClass `GuidanceSelection`: Class 'GuidanceSelection' has 68 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L374): OoadClass `WrittenFiles`: Class 'WrittenFiles' has 82 methods one call into it can set off (response for a class), over the limit of 50. Ask each collaborator for the one result the class needs instead of calling its steps one by one, or split the class by the calls each part makes.

### `limit-paths-through-a-function`

Rule text: [clean_engineering/clean_engineering.md:419](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L419)

**Graph violations:** 3

- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L438): Operation `held_among`: Function 'held_among' has 25 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L583): Operation `_code_under_roots`: Function '_code_under_roots' has 13 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.
- [X] **ERROR** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L601): Operation `_found`: Function '_found' has 12 paths through it (cyclomatic complexity), over the limit of 10. Move a branch into a function of its own, named for the case it handles.

### `never-swallow-exceptions`

Rule text: [clean_engineering/clean_engineering.md:412](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L412)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L322): Operation `_select_while_held`: Operation '_select_while_held' swallows a caught failure or hands back a fallback in its place.

### `operation-has-a-proving-test`

Rule text: a graph rule, written in no practice document

**Candidates for the judge to read:** 6

- [?] **CANDIDATE** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L70): Operation `on_session_opened`: No observation or step reaches the public operation 'on_session_opened', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L192): Operation `start_on_ticket_stage_with`: No observation or step reaches the public operation 'start_on_ticket_stage_with', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L97): Operation `holds`: No observation or step reaches the public operation 'holds', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/practices/practice_session_output.py](C:\dev\abd-context-driven-delivery\space\session\practices\practice_session_output.py#L532): Operation `has_named_output`: No observation or step reaches the public operation 'has_named_output', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L595): Operation `guidance_action`: No observation or step reaches the public operation 'guidance_action', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*
- [?] **CANDIDATE** **[graph rule]** - [space/session/session_log.py](C:\dev\abd-context-driven-delivery\space\session\session_log.py#L603): Operation `tool`: No observation or step reaches the public operation 'tool', directly or through an operation it invokes: add a test that invokes it. *(outside the paths this validate was given)*

### `prefer-instance-operations`

Rule text: [clean_engineering/clean_engineering.md:395](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L395)

**Graph violations:** 2

- [X] **ERROR** **[graph rule]** - [space/session/open_sessions.py](C:\dev\abd-context-driven-delivery\space\session\open_sessions.py#L70): Operation `on_session_opened`: Operation 'on_session_opened' is a classmethod; prefer an instance operation.
- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L192): Operation `start_on_ticket_stage_with`: Operation 'start_on_ticket_stage_with' is a classmethod; prefer an instance operation.

### `use-exceptions-properly`

Rule text: [clean_engineering/clean_engineering.md:411](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L411)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/practices/guidance_selection.py](C:\dev\abd-context-driven-delivery\space\session\practices\guidance_selection.py#L322): Operation `_select_while_held`: Operation '_select_while_held' catches every exception (a bare except, or except Exception that never re-raises).

### `use-typed-signatures`

Rule text: [clean_engineering/clean_engineering.md:153](C:\dev\abd-context-driven-delivery\cdd_guidance\practices\clean_engineering\clean_engineering.md#L153)

**Graph violations:** 1

- [X] **ERROR** **[graph rule]** - [space/session/session_filter.py](C:\dev\abd-context-driven-delivery\space\session\session_filter.py#L216): Parameter `area`: Parameter 'area' needs a domain-specific type, not a generic container.
