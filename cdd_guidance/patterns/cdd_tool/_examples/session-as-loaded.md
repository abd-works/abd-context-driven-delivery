# Session as the cdd_tool overlay loads it

What a load of `space/session/session.py` gives with the Clean Engineering practice and the `cdd_tool` overlay, drawn as
one tree so it can be laid beside [session.yaml](session.yaml) and [session-tree.md](session-tree.md). It was made on
2026-12-18 by `graph.load_files` of that one file from the repository's root, with practice `clean_engineering` and
overlay `cdd_tool` (card 0e747122864a, made again on card 264895ac17ed once annotations became nodes; the load took
3.0 s). Card 70268cfcb72f loaded it again on 2026-12-18 with the installer's files and the guidance panel's beside it:
`session.py`, `harness/installation/{installer,destination,files,language_adapter,data_class}.py`,
`harness/mcp/{mcp_server,mcp_annotations}.py`, `harness/hooks/{hook_installation,hooks}.py`,
`harness/annotations/annotation.py`, `harness/agent_tools/agent_tools.py`, and `panel/apps/guidance_panel/`'s
`guidance-panel.ts`, `guidance-page.tsx`, `server.ts` and `server/files-routes.ts`. That load took 5.3 s, the 2.3 s more
being Clean Engineering reading 15 more files; the overlay's own read takes 0.009 s of it, against 0.003 s before the
card. It is a record of that load: the overlay's code is `graph_overlay.py` beside `cdd_tool.py`, and nothing here is
read back.

Each node is one the overlay adds, of the type in brackets, linked by a `refines` edge to the one class, operation,
property or annotation Clean Engineering read, which keeps its id, path, parameters and return type: its file and lines
are that node's. Under each node are its edges: `baseClass`, `dataFields`, `operations` and `publishes` place a node
under its owner; `belongsTo`, `returns`, `publishedFrom` and `annotations` name the far end. `annotations ->` lists the
CDD annotations an operation or a data field links to, in the order its decorators are written; the annotations are
drawn once each, at the end, as a root of their own.

The load of `session.py` alone holds 1 domain module, 1 domain class, 6 shared bases, 40 agentic operations, 4 agentic
instructions, 12 data fields, 44 MCP tools, 4 commands, 9 skills and 11 CDD annotations, linked by 169 `annotations`
links. The load of card 70268cfcb72f adds what the tree below draws after Session's operations: the generated
TypeScript of Session (1 each of model, adapter, routes, client, edits, view state and view), 13 installers, and the app
`panel.apps.guidance_panel` with its root and server. It also holds a second domain module and domain class, `Installer`
in `harness.installation`, which is annotated `@agent_toolset`, with its 3 operations and 3 commands (`/install`,
`/clean`, `/install-latest`); the tree leaves them out, as they are not Session's. Clean Engineering
holds 19 annotation nodes for the decorators `session.py` uses, linked by 239 `annotatedWith` edges from its classes,
operations and properties; the 8 that are not CDD's, such as `builtins.property` and `builtins.classmethod`, have no
overlay node.

```
space.session  (CddDomainModule)  moduleContext: space/session/.context/module-context.md  refines -> Module space/session
   Session  (CddDomainClass)  toolset: session; languageAdapter: typescript; identity: ['session_file']
      refines -> OoadClass space/session/session.py:595; belongsTo -> space.session
      baseClass (6)
         SessionFileTools  (CddSharedBase)
            all_files  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.all_files  (CddMcpTool)  publishedFrom -> all_files
            read_file  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.read_file  (CddMcpTool)  publishedFrom -> read_file
            write_file  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.write_file  (CddMcpTool)  publishedFrom -> write_file
            delete_file  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.delete_file  (CddMcpTool)  publishedFrom -> delete_file
            check_changed_artifact  (CddAgenticOperation)  annotations -> [@long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.check_changed_artifact  (CddMcpTool)  publishedFrom -> check_changed_artifact
            hand_edit_refusal  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.hand_edit_refusal  (CddMcpTool)  publishedFrom -> hand_edit_refusal
            file  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.file  (CddMcpTool)  publishedFrom -> file
            add_to_chat_context  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.add_to_chat_context  (CddMcpTool)  publishedFrom -> add_to_chat_context
            reveal_file  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.reveal_file  (CddMcpTool)  publishedFrom -> reveal_file
            diagram_link  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.diagram_link  (CddMcpTool)  publishedFrom -> diagram_link
            page_files_folder  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.page_files_folder  (CddMcpTool)  publishedFrom -> page_files_folder
            choose_folder  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.choose_folder  (CddMcpTool)  publishedFrom -> choose_folder
            listed_files  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               returns -> ListedFiles (OoadClass)
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.listed_files  (CddMcpTool)  publishedFrom -> listed_files
         SessionGuidanceTools  (CddSharedBase)
            guidance_selection  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.guidance_selection  (CddMcpTool)  publishedFrom -> guidance_selection
            graph_filter  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.graph_filter  (CddMcpTool)  publishedFrom -> graph_filter
            toggle_guidance  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.toggle_guidance  (CddMcpTool)  publishedFrom -> toggle_guidance
            synch_format  (CddAgenticOperation)  annotations -> [@long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.synch_format  (CddMcpTool)  publishedFrom -> synch_format
            set_up_areas  (CddAgenticInstructions)  annotations -> [@mcp, @skill, @agent_instructions]
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.set_up_areas  (CddMcpTool)  publishedFrom -> set_up_areas
               publishes set-up-areas  (CddSkill)  publishedFrom -> set_up_areas
            guidance_selection_after  (CddAgenticOperation)  annotations -> [@idempotent, @waits_for_news, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.guidance_selection_after  (CddMcpTool)  publishedFrom -> guidance_selection_after
            open_report  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.open_report  (CddMcpTool)  publishedFrom -> open_report
         SessionTestTierTools  (CddSharedBase)
            record_test_tier  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool]
               belongsTo -> SessionTestTierTools (CddSharedBase)
               publishes session.record_test_tier  (CddMcpTool)  publishedFrom -> record_test_tier
         SessionFilterTools  (CddSharedBase)
            areas  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.areas  (CddMcpTool)  publishedFrom -> areas
            set_area  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool]
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.set_area  (CddMcpTool)  publishedFrom -> set_area
            work_out_areas  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool]
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.work_out_areas  (CddMcpTool)  publishedFrom -> work_out_areas
            add_to_area  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool]
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.add_to_area  (CddMcpTool)  publishedFrom -> add_to_area
            remove_from_area  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool]
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.remove_from_area  (CddMcpTool)  publishedFrom -> remove_from_area
            area_nodes  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.area_nodes  (CddMcpTool)  publishedFrom -> area_nodes
            matching_nodes  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.matching_nodes  (CddMcpTool)  publishedFrom -> matching_nodes
            file_nodes  (CddAgenticOperation)  annotations -> [@idempotent, @long_call, @mcp, @agent_tool, @noSessionLog]; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.file_nodes  (CddMcpTool)  publishedFrom -> file_nodes
            add_file_to_area  (CddAgenticOperation)  annotations -> [@long_call, @mcp, @agent_tool]; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.add_file_to_area  (CddMcpTool)  publishedFrom -> add_file_to_area
         SessionLogTools  (CddSharedBase)
            mark_loop  (CddAgenticOperation)  annotations -> [@mcp, @command, @agent_tool]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.mark_loop  (CddMcpTool)  publishedFrom -> mark_loop
               publishes /mark-loop  (CddCommand)  publishedFrom -> mark_loop
            read_loop  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @command, @agent_tool]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.read_loop  (CddMcpTool)  publishedFrom -> read_loop
               publishes /read-loop  (CddCommand)  publishedFrom -> read_loop
            append_log  (CddAgenticOperation)  annotations -> [@mcp, @command, @agent_tool]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.append_log  (CddMcpTool)  publishedFrom -> append_log
               publishes /append-log  (CddCommand)  publishedFrom -> append_log
            write_handoff  (CddAgenticOperation)  annotations -> [@mcp, @skill, @agent_tool]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.write_handoff  (CddMcpTool)  publishedFrom -> write_handoff
               publishes write-handoff  (CddSkill)  publishedFrom -> write_handoff
            read_handoff_format  (CddAgenticOperation)  annotations -> [@mcp, @skill, @agent_tool]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.read_handoff_format  (CddMcpTool)  publishedFrom -> read_handoff_format
               publishes read-handoff-format  (CddSkill)  publishedFrom -> read_handoff_format
            handoff_session  (CddAgenticInstructions)  annotations -> [@subAgent, @mcp, @skill, @agent_instructions]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.handoff_session  (CddMcpTool)  publishedFrom -> handoff_session
               publishes handoff-session  (CddSkill)  publishedFrom -> handoff_session
            debug_session  (CddAgenticInstructions)  annotations -> [@mcp, @skill, @agent_instructions]
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.debug_session  (CddMcpTool)  publishedFrom -> debug_session
               publishes debug-session  (CddSkill)  publishedFrom -> debug_session
         SessionDecisionTools  (CddSharedBase)
            read_cdr_format  (CddAgenticOperation)  annotations -> [@mcp, @skill, @agent_tool]
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.read_cdr_format  (CddMcpTool)  publishedFrom -> read_cdr_format
               publishes read-cdr-format  (CddSkill)  publishedFrom -> read_cdr_format
            list_cdrs  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @skill, @agent_tool]
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.list_cdrs  (CddMcpTool)  publishedFrom -> list_cdrs
               publishes list-cdrs  (CddSkill)  publishedFrom -> list_cdrs
            write_cdr  (CddAgenticOperation)  annotations -> [@mcp, @skill, @agent_tool]
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.write_cdr  (CddMcpTool)  publishedFrom -> write_cdr
               publishes write-cdr  (CddSkill)  publishedFrom -> write_cdr
            record_decisions_session  (CddAgenticInstructions)  annotations -> [@mcp, @skill, @agent_instructions]
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.record_decisions_session  (CddMcpTool)  publishedFrom -> record_decisions_session
               publishes record-decisions-session  (CddSkill)  publishedFrom -> record_decisions_session
      dataFields (12)
         name  (CddDataField)  valueType: str; annotations -> [@data_field]
         session_file_from_project  (CddDataField)  key: session_file; valueType: str; annotations -> [@data_field]
         title  (CddDataField)  valueType: str; annotations -> [@data_field]
         repo_name  (CddDataField)  valueType: str; annotations -> [@data_field]
         branch  (CddDataField)  valueType: str; annotations -> [@data_field]
         is_repository  (CddDataField)  valueType: bool; annotations -> [@data_field]
         root  (CddDataField)  valueType: str; annotations -> [@data_field]
         scope  (CddDataField)  valueType: str; annotations -> [@data_field]
         parent  (CddDataField)  valueType: str; annotations -> [@data_field]
         workpath_from_checkout  (CddDataField)  key: workpath; valueType: str; annotations -> [@data_field]
         own_practices  (CddDataField)  key: practices; valueType: dict[str, PracticeSessionOutput]; annotations -> [@data_field]
         latest_handoff  (CddDataField)  key: handoff; valueType: str; annotations -> [@data_field]
      operations (3)
         close  (CddAgenticOperation)  annotations -> [@mcp, @command, @agent_tool]
            belongsTo -> Session (CddDomainClass)
            publishes session.close  (CddMcpTool)  publishedFrom -> close
            publishes /close-session  (CddCommand)  publishedFrom -> close
         choose_workpath  (CddAgenticOperation)  annotations -> [@mcp, @agent_tool, @noSessionLog]
            returns -> Session (CddDomainClass)
            belongsTo -> Session (CddDomainClass)
            publishes session.choose_workpath  (CddMcpTool)  publishedFrom -> choose_workpath
         show  (CddAgenticOperation)  annotations -> [@idempotent, @mcp, @agent_tool, @noSessionLog]
            returns -> Session (CddDomainClass)
            belongsTo -> Session (CddDomainClass)
            publishes session.show  (CddMcpTool)  publishedFrom -> show
      generates (1)
         Session  (CddGeneratedModel)  path: {install}/language-adapters/typescript/space/session/session.ts; dataType: SessionData; isGenerated: True
            generatedFrom -> Session; mirrors -> Session; fields -> [the 12 data fields, name to latest_handoff]
            extendedBy (2)
               SessionAdapter  (CddGeneratedAdapter)  path: .../space/session/session.ts; isGenerated: True
                  baseClass -> Session (CddGeneratedModel); generatedFrom -> Session
                  calls -> [44 MCP tools: the shared bases' first, session.all_files to session.record_decisions_session, then session.close, session.choose_workpath, session.show]
                  runBy (1)
                     sessionRoutes  (CddGeneratedRoutes)  path: .../space/session/session.ts; isGenerated: True
                        runs -> SessionAdapter; generatedFrom -> Session; servedBy -> answer (CddAppServer)
               SessionClientGenerated  (CddGeneratedClient)  path: .../space/session/session.ts; isGenerated: True
                  baseClass -> Session (CddGeneratedModel); generatedFrom -> Session; postsTo -> sessionRoutes
                  (GuidancePanel, the app root, instantiates it)
                  dependsOn (1)
                     SessionEdits  (CddGeneratedEdits)  path: .../space/session/session.ts; isGenerated: True
                        generatedFrom -> Session
                        names -> [40 MCP tools, those of the agentic operations; not the 4 of the agentic instructions]
                  readBy (1)
                     useSession  (CddGeneratedViewState)  path: .../space/session/session-views.tsx; isGenerated: True
                        reads -> SessionClientGenerated; generatedFrom -> Session
                  shownBy (1)
                     SessionViewGenerated  (CddGeneratedView)  path: .../space/session/session-views.tsx; isGenerated: True
                        shows -> SessionClientGenerated; uses -> useSession; generatedFrom -> Session
installers (13)
   McpInstallation  (CddInstaller)  refines -> OoadClass harness/mcp/mcp_server.py
      reads -> [@mcp]; publishes -> [the 44 MCP tools]
   SkillInstallation  (CddInstaller)  refines -> OoadClass harness/installation/files.py
      reads -> [@skill]; publishes -> [the 9 skills]
   CommandInstallation  (CddInstaller)  refines -> OoadClass harness/installation/files.py
      reads -> [@command]; publishes -> [the 4 commands of Session and the 3 of Installer]
   TypeScriptToolset  (CddInstaller)  refines -> OoadClass harness/installation/language_adapter.py
      generates -> [Session (model), SessionAdapter, sessionRoutes, SessionClientGenerated, SessionEdits]
   TypeScriptViews  (CddInstaller)  refines -> OoadClass harness/installation/language_adapter.py
      generates -> [useSession, SessionViewGenerated]
   Installer, GeneratedPlaces, LanguageAdapters, Installation, RegisteredChannel, FileInstallation, RulesInstallation,
   HookInstallation  (CddInstaller)  each refines its OoadClass; no reads, publishes or generates
panel.apps.guidance_panel  (CddApp)  refines -> Package panel/apps/guidance_panel
   root (1)
      GuidancePanel  (CddAppRoot)  refines -> OoadClass panel/apps/guidance_panel/guidance-panel.ts
         belongsTo -> panel.apps.guidance_panel; instantiates -> SessionClientGenerated
   server (1)
      answer  (CddAppServer)  refines -> Operation panel/apps/guidance_panel/server.ts:answer
         belongsTo -> panel.apps.guidance_panel; serves -> sessionRoutes
annotations (11)
   @agent_instructions  (CddAnnotation)  spelled: @agent_instructions  refines -> Annotation harness.agent_tools.agent_tools.agent_instructions (harness/agent_tools/agent_tools.py:1503)
      used by 4
   @agent_tool  (CddAnnotation)  spelled: @agent_tool  refines -> Annotation harness.agent_tools.agent_tools.agent_tool (harness/agent_tools/agent_tools.py:1501)
      used by 40
   @noSessionLog  (CddAnnotation)  spelled: @noSessionLog  refines -> Annotation harness.agent_tools.agent_tools.noSessionLog (harness/agent_tools/agent_tools.py:1495)
      used by 24
   @subAgent  (CddAnnotation)  spelled: @subAgent  refines -> Annotation harness.agent_tools.agent_tools.subAgent (harness/agent_tools/agent_tools.py:1496)
      used by 1
   @data_field  (CddAnnotation)  spelled: @data_field  refines -> Annotation harness.installation.data_class.data_field (harness/installation/data_class.py:129)
      used by 12
   @command  (CddAnnotation)  spelled: @command  refines -> Annotation harness.installation.files.command (harness/installation/files.py:62)
      used by 4
   @skill  (CddAnnotation)  spelled: @skill  refines -> Annotation harness.installation.files.skill (harness/installation/files.py:61)
      used by 9
   @idempotent  (CddAnnotation)  spelled: @idempotent  refines -> Annotation harness.mcp.mcp_annotations.idempotent (harness/mcp/mcp_annotations.py:56)
      used by 18
   @long_call  (CddAnnotation)  spelled: @long_call  refines -> Annotation harness.mcp.mcp_annotations.long_call (harness/mcp/mcp_annotations.py:28)
      used by 12
   @mcp  (CddAnnotation)  spelled: @mcp  refines -> Annotation harness.mcp.mcp_annotations.mcp (harness/mcp/mcp_annotations.py:17)
      used by 44
   @waits_for_news  (CddAnnotation)  spelled: @waits_for_news  refines -> Annotation harness.mcp.mcp_annotations.waits_for_news (harness/mcp/mcp_annotations.py:42)
      used by 1
```

## Differences from session.yaml

The example follows one data field and four operations; the load holds them all, so only the differences in kind are
listed. Card 264895ac17ed took away five of the fifteen differences the first load had: the `string` level in MCP tool
paths, the `refines` edge in no schema, the id and the path written on the overlay's node, parameters and return type
on the overlay's node, and annotations kept as words.

**Nodes the example has and the load lacks**

1. The shared base `SessionExplorer`, one of the seven the example names. It is written in
   `space/session/files/session_explorer.py`, which a load of `session.py` alone does not read, so the Clean Engineering
   reading holds no class for it and the overlay types six shared bases.
2. Closed on 2026-12-18: `publishedBy` was taken out of the published types, in the schema and in the example, as the
   person asked on card 70268cfcb72f. Which installer publishes a tool is said once, by the installer's `publishes`,
   which this load makes (see the installers in the tree).
3. The command's installed file, `.claude/commands/space/session/close-session.md`. The load names the command,
   `/close-session`, and not the file the installer writes for it.
4. `testedBy`, the link to the story "Switch Session". It goes to the Stories overlay's nodes, which this load does not
   read.
5. The base components `CddConnection`, `ReadOnlyField` and `OperationForm`, and the links to them (`through` from the
   adapter and the server, `composes` from the view). They are written by the templates of
   `harness/installation/templates/typescript/`, which the scan does not read and which hold no domain class to derive
   them from. Card 70268cfcb72f typed the rest of `generates`: the model `Session`, `SessionAdapter`, `sessionRoutes`,
   `SessionClientGenerated`, `SessionEdits`, `useSession` and `SessionViewGenerated`.
6. The app's page, `GuidancePage`, and the Stories and UX parts of the example. The page is not typed because it draws
   no generated or hand-written view: `SessionViewGenerated` is drawn nowhere, so the schema's "draws a view" finds no
   function, and the validated load reports the app without its page (a real finding, see
   [session-validated.md](session-validated.md)). The Stories and UX parts are outside this load.

**Nodes the load has and the example lacks**

7. Skills (`cddSkill`), nine of them, such as `write-handoff` and `set-up-areas`: no operation the example follows is
   annotated `@skill`.
8. Four agentic instructions (`set_up_areas`, `handoff_session`, `debug_session`, `record_decisions_session`), typed
   `cddAgenticInstructions` because they are annotated `@agent_instructions`; the example follows none.
9. Five CDD annotations the example draws none of: `@agent_instructions`, `@subAgent`, `@skill`, `@long_call` and
   `@waits_for_news`. The example draws the six its nodes use.

**Relationships and facts that differ**

10. `returns`. The load links an operation to what it answers where Clean Engineering joined the return type to a class
    the graph holds: `show` and `choose_workpath` return `Session`, `listed_files` returns `ListedFiles`. The example
    writes no `returns`; the return type itself stays on the Clean Engineering operation in both.
11. `kind` on a CDD annotation. The schema asks for it; the load sets none, and the example writes the kind
    `cdd_tool.md` lists the annotation under (`@mcp` mcp, `@agent_tool` python, `@command` ide-files, `@data_field`
    typescript), with `@idempotent` as mcp and `@noSessionLog` as python by the file that declares them.
12. Closed on 2026-12-18: `readBy` was taken out of `cddAnnotation`, in the schema and in the example, because no
    load made the link.
13. A data field links only to `@data_field`. Its `@property` is no CDD annotation: the Clean Engineering property is
    `annotatedWith` `builtins.property`, which the overlay leaves alone. The example writes the same.
14. Where a CDD annotation sits. Each is a root of its own in the load, at the path its name gives (`mcp`,
    `agent-tool`), with the file and line of the definition it refines, such as `harness/mcp/mcp_annotations.py` line
    17 for `@mcp`; the example draws them as a root too, and names the file only.
15. One `@agent_tool` here, two in a read of `space/session` alone. This load reads from the repository's root, where
    `harness` is in the project, so `from harness.agent_tools import agent_tool` is followed through the package's
    `from .agent_tools import *` to the file that declares it: one annotation node,
    `harness.agent_tools.agent_tools.agent_tool`. A copy of `space/session` alone holds no `harness`, so a use through
    the package names `harness.agent_tools.agent_tool` and a use from the file names
    `harness.agent_tools.agent_tools.agent_tool`: two nodes, and two `@agent_tool` CDD annotations (see
    [session-validated.md](session-validated.md)).
16. `longCall: True` on the operations annotated `@long_call`, such as `all_files`. The schema declares it; the example
    writes it on no operation, and none of its four is annotated `@long_call`.
17. `SessionEdits` names 40 MCP tools, every agentic operation's; the example names only `choose_workpath`. The
    generator writes one edit for every tool of the class's agentic operations, so the load follows the generator.
18. The generated nodes refine no Clean Engineering node. The installer writes them into the install folder, which git
    ignores and the scan never enters, so they are derived from `Session` and the generator's names, and each is
    identified by its install file and name, such as `space/session/session.ts:SessionClientGenerated`. The example
    writes no `refines` for them either; the schema asks for one (open point 6).
19. The installers. The example has no installers root, now that `publishedBy` is out; the load has 13. Only
    `McpInstallation`, `SkillInstallation` and `CommandInstallation` read an annotation and publish, and only
    `TypeScriptToolset` and `TypeScriptViews` generate. The example could add the installers root (open point 5).
20. The app's server is `answer` in `server.ts`, which runs a route; it serves `sessionRoutes` because
    `server/files-routes.ts`, a file of the app's server, imports it. The example names the server and its routes the
    same way; it also has the server `instantiates` `SessionAdapter`, which the load does not make (open point 7).

## Open points for the person

1. Built-in and standard-library decorators (`@property`, `@classmethod`, `@functools.cached_property`) get annotation
   nodes as CDD's do. Kept, as the lead's default; taking them out leaves `annotatedWith` on CDD's alone.
2. A project decorator declared with `def`, such as a plain function used as a decorator, gets no annotation node
   today: only a module-level assignment of a lower-case name to a class or an instance of one declares one.
3. Rule findings land on the Clean Engineering node only, never on the overlay's node that refines it, though its
   `is:` type carries the same rules.
4. Closed on 2026-12-18: `readBy` was taken out of `cddAnnotation`.
5. `session.yaml` has no installers root since `publishedBy` came out. Recommended: add one with `McpInstallation`,
   `CommandInstallation`, `SkillInstallation`, `TypeScriptToolset` and `TypeScriptViews` and their `publishes`,
   `reads` and `generates`, so the example still shows which installer publishes a tool and which generates a client.
6. The generated types say `is: class` (or `operation`) and `refines: ... [1]`, and no Clean Engineering node exists
   for them, so each of the 39 generated nodes of the validated load is reported for a missing `refines`. Recommended:
   take `is` and `refines` out of the seven generated types, since the overlay derives them and says so by `generatedFrom`;
   the other way, having Clean Engineering read the install folder, puts install output into the graph of every project.
7. `cddAppServer.instantiates: cddGeneratedAdapter [1..*]`. The guidance panel's `answer` makes no adapter: it runs a
   route, and the generated route makes the adapter. `files-routes.ts` makes `SessionAdapter` itself in
   `sessionPressedIn`, which is a route of its own written by hand. Recommended: take `instantiates` off the server and
   let the routes' `runs` say which adapter answers, or make it `[0..*]`.
8. The generated names (`{Name}ClientGenerated`, `use{Name}`, `{camel(slug)}Routes` and the rest) are copied from the
   generator's inline names in `harness/installation/language_adapter.py` into `generated_typing.py`. Recommended: one
   class of names in `harness/installation` that both use, so a rename in the generator cannot leave the overlay behind.
9. `cddInstaller.reads: cddAnnotation [1..*]`. Ten of the 13 installers read no annotation: `Installer` runs the
   others, `GeneratedPlaces`, `LanguageAdapters`, `TypeScriptToolset` and `TypeScriptViews` read the domain class and
   its `@language_adapter` through `data_class.py` without naming the annotation's class in their class statements,
   and the bases `Installation`, `RegisteredChannel`, `FileInstallation`, `RulesInstallation` and `HookInstallation`
   name none. Recommended: make it `[0..*]`; the installers that read one are found and linked.
10. The schema recognises an installer by its class in `harness/installation` or `harness/mcp`, but `HookInstallation`
    is written in `harness/hooks`. The overlay recognises every subclass of `InstallPlace`, `Installation` or
    `RegisteredChannel` wherever it is written, beside `Installer` and the generator's four classes. Recommended: say so
    in the schema's "recognised by".
11. The hand-written side of the schema has `cddHandWrittenAdapter`, `cddHandWrittenClient` and `cddHandWrittenView`;
    the card spoke of a hand-written sub-type. The overlay types `cddHandWrittenClient`, a class outside every app whose
    base is a generated client its file imports, such as Kanban's `BacklogItemClient`; Session has none. It does not
    yet type a hand-written adapter or view, or the `wraps` and `usedBy` links, since no file of this load holds one.
    Recommended: type them on the card that loads Kanban, which holds them.

