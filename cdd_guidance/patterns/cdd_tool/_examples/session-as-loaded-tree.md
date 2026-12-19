# Session as loaded, drawn as the example's tree

The same tree as [session-tree.md](session-tree.md), node for node and in the same order, with what the load of `session.py` gave for each (from [session-as-loaded.md](session-as-loaded.md), made again on card 264895ac17ed once annotations became nodes). Read the two side by side.

- `=` the load holds this node as the example draws it.
- `~` the load holds it, and something about it differs; the difference follows the node.
- `x` the load does not hold it; the reason follows the node.
- `+` the load holds it and the example does not draw it.

```
=  space.session  (cddDomainModule)  refines → package space.session
=  └─ Session  (cddDomainClass)  toolset "session"  refines → class Session
      │
      ├─ baseClass
=     │  └─ SessionLogTools  (cddSharedBase)  refines → class SessionLogTools
~     │     │   …and five more shared bases, not six: SessionExplorer is in a file this load did not read
=     │     └─ mark_loop  (cddAgenticOperation)  annotations → @mcp, @command, @agent_tool  refines → operation mark_loop
=     │        ├─ publishes  session.mark_loop  (cddMcpTool)
x     │        │  └─ publishedBy  → the installer            no installer is typed until card 70268cfcb72f
=     │        └─ publishes  /mark-loop  (cddCommand)
x     │           └─ publishedBy  → the installer            no installer is typed until card 70268cfcb72f
+     │     └─ six more operations on this base, three publishing a skill (cddSkill), two of those agentic instructions
      │
      ├─ dataFields
=     │  └─ title  (cddDataField)  annotations → @data_field  refines → property title
+     │  └─ eleven more data fields, each linked to @data_field
      │
      ├─ operations
~     │  ├─ show  (cddAgenticOperation)  annotations → @idempotent, @mcp, @agent_tool, @noSessionLog  refines → operation show   and returns → Session, which the example does not write
=     │  │  └─ publishes  session.show  (cddMcpTool)
~     │  ├─ choose_workpath  (cddAgenticOperation)  annotations → @mcp, @agent_tool, @noSessionLog  refines → operation choose_workpath   and returns → Session, which the example does not write
=     │  │  └─ publishes  session.choose_workpath  (cddMcpTool)
=     │  └─ close  (cddAgenticOperation)  annotations → @mcp, @command, @agent_tool  refines → operation close
=     │     ├─ publishes  session.close  (cddMcpTool)
~     │     └─ publishes  /close-session  (cddCommand)   the command is named, its installed file is not
      │
x     ├─ testedBy  → story "Switch Session" / domainStory       the Stories part is not read
      │
x     └─ generates                                               the generated TypeScript is not typed yet
x        └─ Session  (cddGeneratedModel)
x           ├─ extendedBy  SessionAdapter  (cddGeneratedAdapter)
x           │  ├─ calls  → session.show, → session.choose_workpath, → session.mark_loop, → session.close
x           │  ├─ through  CddConnection  (cddBaseComponent)
x           │  └─ runBy  sessionRoutes  (cddGeneratedRoutes)
x           │     └─ servedBy  → answer
x           └─ extendedBy  SessionClientGenerated  (cddGeneratedClient)
x              ├─ postsTo  → sessionRoutes
x              ├─ dependsOn  SessionEdits  (cddGeneratedEdits)
x              │  └─ names  → session.choose_workpath
x              ├─ extendedBy  (cddHandWrittenClient)  none for a session
x              ├─ readBy  useSession  (cddGeneratedViewState)
x              └─ shownBy  SessionViewGenerated  (cddGeneratedView)
x                 ├─ uses  → useSession
x                 ├─ composes  ReadOnlyField, OperationForm  (cddBaseComponent)
x                 ├─ wrappedBy  (cddHandWrittenView)  none for a session
x                 └─ drawnBy  → GuidancePage

=  CDD annotations  a root of their own; no node owns them
~  ├─ @mcp  (cddAnnotation)  kind mcp  refines → annotation harness.mcp.mcp_annotations.mcp   the load sets no kind
x  │  └─ readBy  → McpInstallation                            no installer is typed until card 70268cfcb72f
~  ├─ @agent_tool  (cddAnnotation)  kind python  refines → annotation harness.agent_tools.agent_tools.agent_tool   the load sets no kind
x  │  └─ readBy  → Installer, → McpInstallation               no installer is typed until card 70268cfcb72f
~  ├─ @command  (cddAnnotation)  kind ide-files  refines → annotation harness.installation.files.command   the load sets no kind
x  │  └─ readBy  → CommandInstallation                        no installer is typed until card 70268cfcb72f
~  ├─ @idempotent  (cddAnnotation)  kind mcp  refines → annotation harness.mcp.mcp_annotations.idempotent   the load sets no kind
=  │  └─ readBy  none: the cdd server reads it at each call
~  ├─ @noSessionLog  (cddAnnotation)  kind python  refines → annotation harness.agent_tools.agent_tools.noSessionLog   the load sets no kind
=  │  └─ readBy  none: the agent tool reads it at each call
~  ├─ @data_field  (cddAnnotation)  kind typescript  refines → annotation harness.installation.data_class.data_field   the load sets no kind
x  │  └─ readBy  → LanguageAdapters, → TypeScriptToolset      no installer is typed until card 70268cfcb72f
+  └─ five more: @agent_instructions, @subAgent, @skill, @long_call, @waits_for_news

x  panel.apps.guidance_panel  (cddApp)                           the app is outside this load
x  ├─ panes  knowledge_graph, file_explorer, content_viewer, story_ui
x  ├─ root  GuidancePanel  (cddAppRoot)
x  │  └─ instantiates  → SessionClientGenerated
x  ├─ page  GuidancePage  (cddAppPage)
x  │  └─ draws  → SessionViewGenerated
x  ├─ server  answer  (cddAppServer)
x  │  ├─ serves  → sessionRoutes
x  │  └─ through  → CddConnection
x  └─ testedBy  → story "Switch Session" / sharedStory
```

```
x  Stories practice: Switch Session and Choose Session Workpath And Areas, with their tiers     not read by this load
x  UX practice: the Session Areas screen, its region and controls                                not read by this load
```

## The count behind each sign

| Example draws | Load holds |
|---|---|
| 1 domain module, 1 domain class | 1 and 1 |
| 7 shared bases, one drawn | 6 (5 beside the one drawn) |
| 4 operations drawn | 40 agentic operations and 4 agentic instructions |
| 1 data field drawn | 12 |
| 4 MCP tools, 2 commands drawn | 44 MCP tools, 4 commands, 9 skills |
| 6 CDD annotations, 14 annotations links drawn | 11 CDD annotations, 169 annotations links; 19 Clean Engineering annotations, 239 annotatedWith edges |
| The generated side, the app, the stories and the screen | none |

Signs: 14 `=`, 10 `~`, 37 `x` (two of them the Stories and UX parts) and 3 `+`.
