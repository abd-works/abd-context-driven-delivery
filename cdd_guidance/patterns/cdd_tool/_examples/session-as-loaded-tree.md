# Session as loaded, drawn as the example's tree

The same tree as [session-tree.md](session-tree.md), node for node and in the same order, with what the load of `session.py` gave for each (from [session-as-loaded.md](session-as-loaded.md), made again on card 264895ac17ed once annotations became nodes, and on card 70268cfcb72f with the installer's files and the guidance panel's beside it). Read the two side by side.

On 2026-12-18, at the person's word, `publishedBy` came out of the five published types, in the schema and in the example, as `readBy` came out of `cddAnnotation` earlier that day: the two `x` lines for it under `mark_loop` are gone, and which installer publishes a tool is said by the installer's `publishes`, drawn under the installers below.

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
=     │        └─ publishes  /mark-loop  (cddCommand)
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
=     └─ generates
=        └─ Session  (cddGeneratedModel)  dataType SessionData; mirrors → Session; fields → the 12 data fields   refines no Clean Engineering node (open point 6)
=           ├─ extendedBy  SessionAdapter  (cddGeneratedAdapter)
~           │  ├─ calls  → all 44 MCP tools of Session and its shared bases, not the four drawn
x           │  ├─ through  CddConnection  (cddBaseComponent)        the base components come from templates the scan does not read
=           │  └─ runBy  sessionRoutes  (cddGeneratedRoutes)
=           │     └─ servedBy  → answer
=           └─ extendedBy  SessionClientGenerated  (cddGeneratedClient)
=              ├─ postsTo  → sessionRoutes
=              ├─ dependsOn  SessionEdits  (cddGeneratedEdits)
~              │  └─ names  → 40 MCP tools, every agentic operation's, as the generator writes them, not choose_workpath alone
=              ├─ extendedBy  (cddHandWrittenClient)  none for a session
=              ├─ readBy  useSession  (cddGeneratedViewState)
=              └─ shownBy  SessionViewGenerated  (cddGeneratedView)
=                 ├─ uses  → useSession
x                 ├─ composes  ReadOnlyField, OperationForm  (cddBaseComponent)   the base components come from templates the scan does not read
=                 ├─ wrappedBy  (cddHandWrittenView)  none for a session
x                 └─ drawnBy  → GuidancePage              GuidancePage draws no generated view: SessionViewGenerated is drawn nowhere

+  installers  a root of their own: 13 cddInstaller nodes the example no longer draws (open point 5)
+  ├─ McpInstallation  reads → @mcp; publishes → the 44 MCP tools
+  ├─ SkillInstallation  reads → @skill; publishes → the 9 skills
+  ├─ CommandInstallation  reads → @command; publishes → the 7 commands (4 of Session, 3 of Installer)
+  ├─ TypeScriptToolset  generates → Session, SessionAdapter, sessionRoutes, SessionClientGenerated, SessionEdits
+  ├─ TypeScriptViews  generates → useSession, SessionViewGenerated
+  └─ eight more that read, publish and generate nothing: Installer, GeneratedPlaces, LanguageAdapters, Installation,
+     RegisteredChannel, FileInstallation, RulesInstallation, HookInstallation

=  CDD annotations  a root of their own; no node owns them
~  ├─ @mcp  (cddAnnotation)  kind mcp  refines → annotation harness.mcp.mcp_annotations.mcp   the load sets no kind
~  ├─ @agent_tool  (cddAnnotation)  kind python  refines → annotation harness.agent_tools.agent_tools.agent_tool   the load sets no kind
~  ├─ @command  (cddAnnotation)  kind ide-files  refines → annotation harness.installation.files.command   the load sets no kind
~  ├─ @idempotent  (cddAnnotation)  kind mcp  refines → annotation harness.mcp.mcp_annotations.idempotent   the load sets no kind
~  ├─ @noSessionLog  (cddAnnotation)  kind python  refines → annotation harness.agent_tools.agent_tools.noSessionLog   the load sets no kind
~  ├─ @data_field  (cddAnnotation)  kind typescript  refines → annotation harness.installation.data_class.data_field   the load sets no kind
+  └─ five more: @agent_instructions, @subAgent, @skill, @long_call, @waits_for_news

=  panel.apps.guidance_panel  (cddApp)  refines → package panel/apps/guidance_panel
x  ├─ panes  knowledge_graph, file_explorer, content_viewer, story_ui   the panes' apps are not read by this load
=  ├─ root  GuidancePanel  (cddAppRoot)
=  │  └─ instantiates  → SessionClientGenerated              joined through guidance-panel.ts's import of @cdd/space/session/session
x  ├─ page  GuidancePage  (cddAppPage)                         it draws no generated view, so nothing says it is the page
x  │  └─ draws  → SessionViewGenerated
=  ├─ server  answer  (cddAppServer)
=  │  ├─ serves  → sessionRoutes                            joined through server/files-routes.ts's import
x  │  └─ through  → CddConnection                          the base components come from templates the scan does not read
x  └─ testedBy  → story "Switch Session" / sharedStory      the Stories part is not read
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
| 4 MCP tools, 2 commands drawn | 44 MCP tools, 4 commands, 9 skills (7 commands with Installer's) |
| 6 CDD annotations, 14 annotations links drawn | 11 CDD annotations, 169 annotations links; 19 Clean Engineering annotations, 239 annotatedWith edges |
| The generated side: model, adapter, routes, client, edits, view state, view, 3 base components | 1 of each of the seven generated types; no base component |
| No installers (since 2026-12-18) | 13 installers: 3 publish, 2 generate |
| The app with root, page and server | the app, its root and its server; no page |
| The stories and the screen | none |

Signs, counted line by line, after card 70268cfcb72f: 30 `=`, 12 `~`, 11 `x` (two of them the Stories and UX parts) and
11 `+`. Before it, and before `publishedBy` came out: 12 `=`, 10 `~`, 33 `x` and 3 `+`. Of the 22 `x` that went, 2 are the
`publishedBy` lines taken out and 20 are nodes and links the card's typing now makes: the generated side, the app's root
and server, and the links between them.
