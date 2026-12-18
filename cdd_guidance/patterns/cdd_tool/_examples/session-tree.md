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
│                 ├─ names ───► session.choose_workpath  (cddMcpTool)
│                 └─ usedBy ──► SessionClientGenerated
└─ postsTo ────► sessionRoutes  (cddGeneratedRoutes)
                  └─ runs ──► SessionAdapter  (cddGeneratedAdapter)
                               ├─ baseClass ──► Session  (cddGeneratedModel)
                               ├─ through ────► CddConnection
                               └─ calls ──────► session.show, session.choose_workpath,
                                                session.mark_loop, session.close  (cddMcpTool)

session.show             (cddMcpTool)  publishedFrom ──► Session.show
session.choose_workpath  (cddMcpTool)  publishedFrom ──► Session.choose_workpath
session.mark_loop        (cddMcpTool)  publishedFrom ──► SessionLogTools.mark_loop
session.close            (cddMcpTool)  publishedFrom ──► Session.close
/mark-loop               (cddCommand)  publishedFrom ──► SessionLogTools.mark_loop
/close-session           (cddCommand)  publishedFrom ──► Session.close

space.session  (cddDomainModule)  space/session/
└─ domainClasses ──► Session  (cddDomainClass)  toolset "session"
    ├─ baseClass ───► SessionLogTools  (cddSharedBase), and six more shared bases
    │                  └─ operations ──► mark_loop  (cddAgenticOperation)  @mcp @command @agent_tool
    │                                     └─ publishes ──► session.mark_loop, /mark-loop
    ├─ operations ──► show             (cddAgenticOperation)  @idempotent @mcp @agent_tool @noSessionLog
    │                  └─ publishes ──► session.show          returns ──► Session
    │               ► choose_workpath  (cddAgenticOperation)  @mcp @agent_tool @noSessionLog
    │                  └─ publishes ──► session.choose_workpath   returns ──► Session
    │               ► close            (cddAgenticOperation)  @mcp @command @agent_tool
    │                  └─ publishes ──► session.close, /close-session
    ├─ dataFields ──► title  (cddDataField)  @property @data_field
    └─ generates ───► useSession, SessionViewGenerated, SessionClientGenerated, Session,
                      SessionEdits, sessionRoutes, SessionAdapter
                      (each of the seven carries generatedFrom ──► space.session.Session, isGenerated: true)

cddInstaller
├─ McpInstallation      publishes ──► session.show, session.choose_workpath, session.mark_loop, session.close
├─ CommandInstallation  publishes ──► /mark-loop, /close-session
├─ TypeScriptToolset    generates ──► SessionClientGenerated, Session, SessionEdits, sessionRoutes, SessionAdapter
└─ TypeScriptViews      generates ──► useSession, SessionViewGenerated
```

## The hand-written types, from `story-card.yaml`

Session has no hand-written client or view, so these come from the Stories practice's web package as the code is today.

```
StoryCard  (cddHandWrittenView)  cdd_guidance/practices/stories/web/story_ui/story-card-view.tsx
├─ wraps ───► StoriesNodeViewGenerated  (cddGeneratedView)
├─ shows ───► StoryMapClient
└─ usedBy ──► story-hierarchy, which the Story UI app draws

StoryMapClient  (cddHandWrittenClient)  cdd_guidance/practices/stories/web/story-map-client.ts
├─ baseClass ──► RootShownWhole  (cddBaseComponent)      DIFFERS from the schema
├─ dependsOn ──► StoryMapClientGenerated  (cddGeneratedClient), which it makes and holds
│                 └─ baseClass ──► StoryMap  (cddGeneratedModel)
└─ usedBy ─────► story_ui  (panel/apps/story_ui)
```

The schema says a hand-written client has `baseClass: cddGeneratedClient`. The one hand-written client in the code extends the base component `RootShownWhole` and holds the generated client instead.
