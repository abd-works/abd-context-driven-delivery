# Session as loaded, drawn as the example's tree

The same tree as [session-tree.md](session-tree.md), node for node and in the same order, with what the load of `session.py` gave for each (from [session-as-loaded.md](session-as-loaded.md), card 0e747122864a). Read the two side by side.

- `=` the load holds this node as the example draws it.
- `~` the load holds it, and something about it differs; the difference follows the node.
- `x` the load does not hold it; the reason follows the node.
- `+` the load holds it and the example does not draw it.

```
=  space.session  (cddDomainModule)  space/session/
=  └─ Session  (cddDomainClass)  toolset "session"
~     │        id is clean_engineering:CddDomainClass:space/session/session.py:Session, not space.session.Session
+     │        refines → the Clean Engineering class Session   (on every node below too; in no schema)
      │
      ├─ baseClass
=     │  └─ SessionLogTools  (cddSharedBase)
~     │     │   …and five more shared bases, not six: SessionExplorer is in a file this load did not read
=     │     └─ mark_loop  (cddAgenticOperation)  @mcp @command @agent_tool
~     │        ├─ publishes  session.mark_loop  (cddMcpTool)   its path gains a level "string"
x     │        │  └─ publishedBy  → the installer            no installer class is read
=     │        └─ publishes  /mark-loop  (cddCommand)
x     │           └─ publishedBy  → the installer            no installer class is read
+     │     └─ six more operations on this base, three publishing a skill (cddSkill), two of those agentic instructions
      │
      ├─ dataFields
=     │  └─ title  (cddDataField)  @property @data_field
+     │  └─ eleven more data fields
      │
      ├─ operations
~     │  ├─ show  (cddAgenticOperation)  @idempotent @mcp @agent_tool, and @noSessionLog
=     │  │  └─ publishes  session.show  (cddMcpTool)
~     │  ├─ choose_workpath  (cddAgenticOperation)  @mcp @agent_tool, and @noSessionLog
=     │  │  └─ publishes  session.choose_workpath  (cddMcpTool)
=     │  └─ close  (cddAgenticOperation)  @mcp @command @agent_tool
=     │     ├─ publishes  session.close  (cddMcpTool)
~     │     └─ publishes  /close-session  (cddCommand)   the command is named, its installed file is not
~     │  on every operation: annotations are kept as words, where the schema asks for links to annotation nodes
~     │  on every operation: parameters and return type stay on the Clean Engineering operation; "returns" only where the type is a class the graph holds
      │
x     ├─ testedBy  → story "Switch Session" / domainStory       the Stories part is not read
      │
x     └─ generates                                               the generated TypeScript is not typed yet
x        └─ Session  (cddGeneratedModel)
x           ├─ extendedBy  SessionAdapter  (cddGeneratedAdapter)
x           │  ├─ calls  → session.show, → session.choose_workpath, → session.mark_loop, → session.close
x           │  ├─ through  CddConnection  (cddBaseComponent)
x           │  └─ runBy  sessionRoutes  (cddGeneratedRoutes)
x           └─ extendedBy  SessionClientGenerated  (cddGeneratedClient)
x              ├─ postsTo  → sessionRoutes
x              ├─ dependsOn  SessionEdits  (cddGeneratedEdits)
x              ├─ readBy  useSession  (cddGeneratedViewState)
x              └─ shownBy  SessionViewGenerated  (cddGeneratedView)

x  panel.apps.guidance_panel  (cddApp)                           the app is outside this load
x  ├─ root  GuidancePanel  (cddAppRoot)
x  ├─ page  GuidancePage  (cddAppPage)
x  └─ server  answer  (cddAppServer)
```

```
x  Stories practice: Switch Session and Choose Session Workpath And Areas, with their tiers     not read by this load
x  UX practice: the Session Areas screen, its region and controls                                not read by this load
```

## The count behind each mark

| Example draws | Load holds |
|---|---|
| 1 domain module, 1 domain class | 1 and 1 |
| 7 shared bases, one drawn | 6 (5 beside the one drawn) |
| 4 operations drawn | 40 agentic operations and 4 agentic instructions |
| 1 data field drawn | 12 |
| 4 MCP tools, 2 commands drawn | 44 MCP tools, 4 commands, 9 skills |
| The generated side, the app, the stories and the screen | none |
