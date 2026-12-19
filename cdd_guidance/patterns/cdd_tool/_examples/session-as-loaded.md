# Session as the cdd_tool overlay loads it

What a load of `space/session/session.py` gives with the Clean Engineering practice and the `cdd_tool` overlay, drawn as
one tree so it can be laid beside [session.yaml](session.yaml) and [session-tree.md](session-tree.md). It was made on
2026-12-18 (card 0e747122864a) by `graph.load_files` of that one file, with practices `clean_engineering` and overlay
`cdd_tool`, and is a record of that load: the overlay's code is `graph_overlay.py` beside `cdd_tool.py`, and nothing here
is read back.

Each node is one the overlay adds, of the type in brackets, linked by a `refines` edge to the class, operation or
property Clean Engineering read: its file and lines are that node's, a constraint and not a node of its own. Under each
node are its edges: `baseClass`, `dataFields`, `operations` and `publishes` place a node under its owner; `belongsTo`,
`returns` and `publishedFrom` name the far end. An operation's `annotations` are its decorators as the code spells them.

The load holds 1 domain module, 1 domain class, 6 shared bases, 40 agentic operations, 4 agentic instructions, 12 data
fields, 44 MCP tools, 4 commands and 9 skills.

```
space.session  (CddDomainModule)  moduleContext: space/session/.context/module-context.md  refines -> Module space/session
   Session  (CddDomainClass)  toolset: session; languageAdapter: typescript; identity: ['session_file']
      refines -> OoadClass space/session/session; belongsTo -> space.session
      baseClass (6)
         SessionFileTools  (CddSharedBase)
            all_files  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.all_files  (CddMcpTool)  publishedFrom -> all_files
            read_file  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.read_file  (CddMcpTool)  publishedFrom -> read_file
            write_file  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.write_file  (CddMcpTool)  publishedFrom -> write_file
            delete_file  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.delete_file  (CddMcpTool)  publishedFrom -> delete_file
            check_changed_artifact  (CddAgenticOperation)  annotations: ['@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.check_changed_artifact  (CddMcpTool)  publishedFrom -> check_changed_artifact
            hand_edit_refusal  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.hand_edit_refusal  (CddMcpTool)  publishedFrom -> hand_edit_refusal
            file  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.file  (CddMcpTool)  publishedFrom -> file
            add_to_chat_context  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.add_to_chat_context  (CddMcpTool)  publishedFrom -> add_to_chat_context
            reveal_file  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.reveal_file  (CddMcpTool)  publishedFrom -> reveal_file
            diagram_link  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.diagram_link  (CddMcpTool)  publishedFrom -> diagram_link
            page_files_folder  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.page_files_folder  (CddMcpTool)  publishedFrom -> page_files_folder
            choose_folder  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.choose_folder  (CddMcpTool)  publishedFrom -> choose_folder
            listed_files  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               returns -> ListedFiles (OoadClass)
               belongsTo -> SessionFileTools (CddSharedBase)
               publishes session.listed_files  (CddMcpTool)  publishedFrom -> listed_files
         SessionGuidanceTools  (CddSharedBase)
            guidance_selection  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.guidance_selection  (CddMcpTool)  publishedFrom -> guidance_selection
            graph_filter  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.graph_filter  (CddMcpTool)  publishedFrom -> graph_filter
            toggle_guidance  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.toggle_guidance  (CddMcpTool)  publishedFrom -> toggle_guidance
            synch_format  (CddAgenticOperation)  annotations: ['@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.synch_format  (CddMcpTool)  publishedFrom -> synch_format
            set_up_areas  (CddAgenticInstructions)  annotations: ['@mcp', '@skill', '@agent_instructions']
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.set_up_areas  (CddMcpTool)  publishedFrom -> set_up_areas
               publishes set-up-areas  (CddSkill)  publishedFrom -> set_up_areas
            guidance_selection_after  (CddAgenticOperation)  annotations: ['@idempotent', '@waits_for_news', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.guidance_selection_after  (CddMcpTool)  publishedFrom -> guidance_selection_after
            open_report  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionGuidanceTools (CddSharedBase)
               publishes session.open_report  (CddMcpTool)  publishedFrom -> open_report
         SessionTestTierTools  (CddSharedBase)
            record_test_tier  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool']
               belongsTo -> SessionTestTierTools (CddSharedBase)
               publishes session.record_test_tier  (CddMcpTool)  publishedFrom -> record_test_tier
         SessionFilterTools  (CddSharedBase)
            areas  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.areas  (CddMcpTool)  publishedFrom -> areas
            set_area  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool']
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.set_area  (CddMcpTool)  publishedFrom -> set_area
            work_out_areas  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool']
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.work_out_areas  (CddMcpTool)  publishedFrom -> work_out_areas
            add_to_area  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool']
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.add_to_area  (CddMcpTool)  publishedFrom -> add_to_area
            remove_from_area  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool']
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.remove_from_area  (CddMcpTool)  publishedFrom -> remove_from_area
            area_nodes  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.area_nodes  (CddMcpTool)  publishedFrom -> area_nodes
            matching_nodes  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.matching_nodes  (CddMcpTool)  publishedFrom -> matching_nodes
            file_nodes  (CddAgenticOperation)  annotations: ['@idempotent', '@long_call', '@mcp', '@agent_tool', '@noSessionLog']; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.file_nodes  (CddMcpTool)  publishedFrom -> file_nodes
            add_file_to_area  (CddAgenticOperation)  annotations: ['@long_call', '@mcp', '@agent_tool']; longCall: True
               belongsTo -> SessionFilterTools (CddSharedBase)
               publishes session.add_file_to_area  (CddMcpTool)  publishedFrom -> add_file_to_area
         SessionLogTools  (CddSharedBase)
            mark_loop  (CddAgenticOperation)  annotations: ['@mcp', '@command', '@agent_tool']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.mark_loop  (CddMcpTool)  publishedFrom -> mark_loop
               publishes /mark-loop  (CddCommand)  publishedFrom -> mark_loop
            read_loop  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@command', '@agent_tool']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.read_loop  (CddMcpTool)  publishedFrom -> read_loop
               publishes /read-loop  (CddCommand)  publishedFrom -> read_loop
            append_log  (CddAgenticOperation)  annotations: ['@mcp', '@command', '@agent_tool']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.append_log  (CddMcpTool)  publishedFrom -> append_log
               publishes /append-log  (CddCommand)  publishedFrom -> append_log
            write_handoff  (CddAgenticOperation)  annotations: ['@mcp', '@skill', '@agent_tool']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.write_handoff  (CddMcpTool)  publishedFrom -> write_handoff
               publishes write-handoff  (CddSkill)  publishedFrom -> write_handoff
            read_handoff_format  (CddAgenticOperation)  annotations: ['@mcp', '@skill', '@agent_tool']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.read_handoff_format  (CddMcpTool)  publishedFrom -> read_handoff_format
               publishes read-handoff-format  (CddSkill)  publishedFrom -> read_handoff_format
            handoff_session  (CddAgenticInstructions)  annotations: ['@subAgent', '@mcp', '@skill', '@agent_instructions']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.handoff_session  (CddMcpTool)  publishedFrom -> handoff_session
               publishes handoff-session  (CddSkill)  publishedFrom -> handoff_session
            debug_session  (CddAgenticInstructions)  annotations: ['@mcp', '@skill', '@agent_instructions']
               belongsTo -> SessionLogTools (CddSharedBase)
               publishes session.debug_session  (CddMcpTool)  publishedFrom -> debug_session
               publishes debug-session  (CddSkill)  publishedFrom -> debug_session
         SessionDecisionTools  (CddSharedBase)
            read_cdr_format  (CddAgenticOperation)  annotations: ['@mcp', '@skill', '@agent_tool']
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.read_cdr_format  (CddMcpTool)  publishedFrom -> read_cdr_format
               publishes read-cdr-format  (CddSkill)  publishedFrom -> read_cdr_format
            list_cdrs  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@skill', '@agent_tool']
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.list_cdrs  (CddMcpTool)  publishedFrom -> list_cdrs
               publishes list-cdrs  (CddSkill)  publishedFrom -> list_cdrs
            write_cdr  (CddAgenticOperation)  annotations: ['@mcp', '@skill', '@agent_tool']
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.write_cdr  (CddMcpTool)  publishedFrom -> write_cdr
               publishes write-cdr  (CddSkill)  publishedFrom -> write_cdr
            record_decisions_session  (CddAgenticInstructions)  annotations: ['@mcp', '@skill', '@agent_instructions']
               belongsTo -> SessionDecisionTools (CddSharedBase)
               publishes session.record_decisions_session  (CddMcpTool)  publishedFrom -> record_decisions_session
               publishes record-decisions-session  (CddSkill)  publishedFrom -> record_decisions_session
      dataFields (12)
         name  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         session_file_from_project  (CddDataField)  key: session_file; valueType: str; annotations: ['@property', '@data_field']
         title  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         repo_name  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         branch  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         is_repository  (CddDataField)  valueType: bool; annotations: ['@property', '@data_field']
         root  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         scope  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         parent  (CddDataField)  valueType: str; annotations: ['@property', '@data_field']
         workpath_from_checkout  (CddDataField)  key: workpath; valueType: str; annotations: ['@property', '@data_field']
         own_practices  (CddDataField)  key: practices; valueType: dict[str, PracticeSessionOutput]; annotations: ['@property', '@data_field']
         latest_handoff  (CddDataField)  key: handoff; valueType: str; annotations: ['@property', '@data_field']
      operations (3)
         close  (CddAgenticOperation)  annotations: ['@mcp', '@command', '@agent_tool']
            belongsTo -> Session (CddDomainClass)
            publishes session.close  (CddMcpTool)  publishedFrom -> close
            publishes /close-session  (CddCommand)  publishedFrom -> close
         choose_workpath  (CddAgenticOperation)  annotations: ['@mcp', '@agent_tool', '@noSessionLog']
            returns -> Session (CddDomainClass)
            belongsTo -> Session (CddDomainClass)
            publishes session.choose_workpath  (CddMcpTool)  publishedFrom -> choose_workpath
         show  (CddAgenticOperation)  annotations: ['@idempotent', '@mcp', '@agent_tool', '@noSessionLog']
            returns -> Session (CddDomainClass)
            belongsTo -> Session (CddDomainClass)
            publishes session.show  (CddMcpTool)  publishedFrom -> show
```

## Differences from session.yaml

The example follows one data field and four operations; the load holds them all, so only the differences in kind are
listed.

**Nodes the example has and the load lacks**

1. The shared base `SessionExplorer`, one of the seven the example names. It is written in
   `space/session/files/session_explorer.py`, which a load of `session.py` alone does not read, so the Clean Engineering
   reading holds no class for it and the overlay types six shared bases.
2. `publishedBy` on each MCP tool and command (`McpInstallation`, `CommandInstallation`). The schema makes it a link to a
   `cddInstaller` node, and no installer class is read in this load, so no tool or command has it.
3. The command's installed file, `.claude/commands/space/session/close-session.md`. The load names the command,
   `/close-session`, and not the file the installer writes for it.
4. `testedBy`, the link to the story "Switch Session". It goes to the Stories overlay's nodes, which this load does not
   read.
5. `generates`: the generated model `Session`, `SessionAdapter`, `sessionRoutes`, `SessionClientGenerated`,
   `SessionEdits`, `useSession`, `SessionViewGenerated`, and the base components `CddConnection`, `ReadOnlyField` and
   `OperationForm`. The overlay types the Python side only; the generated TypeScript is not typed yet.
6. The app `panel.apps.guidance_panel` with its root, page and server, and the Stories and UX parts of the example. They
   are outside this load.

**Nodes the load has and the example lacks**

7. Skills (`cddSkill`), nine of them, such as `write-handoff` and `set-up-areas`: no operation the example follows is
   annotated `@skill`.
8. Four agentic instructions (`set_up_areas`, `handoff_session`, `debug_session`, `record_decisions_session`), typed
   `cddAgenticInstructions` because they are annotated `@agent_instructions`; the example follows none.

**Relationships and facts that differ**

9. The example writes `parameters` and `returnType` on each operation. The schema's `cddAgenticOperation` declares
   neither: they stay on the Clean Engineering operation the overlay's node refines. The overlay's node has `returns`
   only where Clean Engineering joined the return type to a class the graph holds: `show` and `choose_workpath` return
   `Session`, `listed_files` returns `ListedFiles`. `close` (`None`), `mark_loop` (`str`) and the operations returning a
   class of another file, such as `all_files` (`list[FileEntry]`), have none.
10. The example's `id: space.session.Session`. The load's id is the Clean Engineering class's with the type in place of
    `OoadClass`: `clean_engineering:CddDomainClass:space/session/session.py:Session`, and its path is
    `space-session/session`, apart from the Clean Engineering class's `space/session/session`.
11. The example's `path:` on the module and the class. The load keeps no path fact: each node sits at the file and lines
    of the node it refines (the module at `space/session`, the class at line 595 of `session.py`).
12. `annotations`. The load keeps each operation's and data field's annotations as words, as the example writes them
    (`["@mcp", "@command", "@agent_tool"]` on `mark_loop` and `close`, the same four as the example on `show` and
    `choose_workpath`, `["@property", "@data_field"]` on `title`). The schema makes `annotations` a link to `cddAnnotation`
    nodes, `[1..*]`, and none is read, so the schema check (`conforms-to-schema`) reports the missing link on each
    agentic operation, agentic instructions and data field in the overlay's spec fixture.
13. Every node of the overlay has a `refines` edge to the Clean Engineering node it types. Neither the schema nor the
    example names that relationship; it is how the overlay joins its node to the class, operation or property it
    refines, by identity.
14. Each MCP tool's path holds a level `string`, as in `space-session/session/session-log-tools/mark-loop/string/session-mark-loop`.
    The schema writes the tool's `path?: string`, and the schema reader takes a `path:` value with no `{` as the folder a
    node sits in, so it reads `string` as a folder.
15. `longCall: true` on the operations annotated `@long_call`, such as `all_files`. The schema declares it; the example
    writes it on no operation, and none of its four is annotated `@long_call`.
