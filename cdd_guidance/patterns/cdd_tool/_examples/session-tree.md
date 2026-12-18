# Session example as a tree

`session.yaml` drawn as one tree, following the call chain from the app down to Python. Each arrow is a relationship written in that file; the type of each node is in brackets. When `session.yaml` changes, this file is written again from it.

```
guidance_panel  (cddApp)  panel/apps/guidance_panel/
├─ panes ──► knowledge_graph, file_explorer, content_viewer, story_ui   (apps with no server of their own)
├─ page ──► GuidancePage  (cddAppPage)
│   ├─ creates ──► SessionClientGenerated
│   └─ draws ────► SessionViewGenerated
└─ server ──► answer  (cddAppServer)
    ├─ serves ───► sessionRoutes
    └─ through ──► CddConnection  (cddBaseComponent)

SessionViewGenerated  (cddGeneratedView)
├─ shows ─────► SessionClientGenerated
├─ uses ──────► useSession  (cddGeneratedViewState)
│                └─ reads ──► SessionClientGenerated
└─ composes ──► ReadOnlyField, OperationForm  (cddBaseComponent)

SessionClientGenerated  (cddGeneratedClient)
├─ baseClass ──► Session  (cddGeneratedModel)
│                 ├─ mirrors ──► space.session.Session  (the Python class)
│                 └─ fields ───► title
├─ dependsOn ──► SessionEdits  (cddGeneratedEdits)
│                 └─ names ──► session.choose_workpath  (cddMcpTool)
└─ postsTo ────► sessionRoutes  (cddGeneratedRoutes)
                  └─ runs ──► SessionAdapter  (cddGeneratedAdapter)
                               ├─ baseClass ──► Session  (cddGeneratedModel)
                               ├─ through ────► CddConnection
                               └─ calls ──────► session.show, session.choose_workpath  (cddMcpTool)

session.show             (cddMcpTool)  publishedFrom ──► Session.show
session.choose_workpath  (cddMcpTool)  publishedFrom ──► Session.choose_workpath
session.mark_loop        (cddMcpTool)  publishedFrom ──► SessionLogTools.mark_loop
/mark-loop               (cddCommand)  publishedFrom ──► SessionLogTools.mark_loop

space.session  (cddDomainModule)  space/session/
└─ domainClasses ──► Session  (cddDomainClass)  toolset "session"
    ├─ baseClass ───► SessionLogTools  (cddSharedBase), and six more shared bases
    │                  └─ operations ──► mark_loop  (cddAgenticOperation)  @mcp @command @agent_tool
    │                                     └─ publishes ──► session.mark_loop, /mark-loop
    ├─ operations ──► show             (cddAgenticOperation)  @idempotent @mcp @agent_tool @noSessionLog
    │                  └─ publishes ──► session.show          returns ──► Session
    │               ► choose_workpath  (cddAgenticOperation)  @mcp @agent_tool @noSessionLog
    │                  └─ publishes ──► session.choose_workpath   returns ──► Session
    │               ► close            (listed, no entry of its own)
    ├─ dataFields ──► title  (cddDataField)  @property @data_field
    └─ generates ───► useSession, SessionViewGenerated, SessionClientGenerated, Session,
                      SessionEdits, sessionRoutes, SessionAdapter
                      (each of the seven carries generatedFrom ──► space.session.Session, isGenerated: true)

cddInstaller
├─ McpInstallation      publishes ──► session.show, session.choose_workpath, session.mark_loop
├─ CommandInstallation  publishes ──► /mark-loop
├─ TypeScriptToolset    generates ──► SessionClientGenerated, Session, SessionEdits, sessionRoutes, SessionAdapter
└─ TypeScriptViews      generates ──► useSession, SessionViewGenerated
```

## Gaps the tree shows in the example

- `close` is listed under the domain class's operations but has no operation entry of its own.
- `session.mark_loop` has no `calledBy`, though the adapter would call it like the other two tools.
- `SessionEdits` has nothing saying who sends through it; only the client's `dependsOn` reaches it.
- The hand-written client and view are empty for Session, so `baseClass: cddGeneratedClient` and `wraps: cddGeneratedView` are shown by no example.
