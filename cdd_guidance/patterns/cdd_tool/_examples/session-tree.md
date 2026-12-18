# Session example as one hierarchy

`session.yaml` drawn as a single tree. The root is the domain module; it holds the domain class, the Python class every other node comes from. Under the class sit what it has and what is generated from it, and under each generated node what extends, runs or shows it. The app is a second root in its own area, joined to the tool only by links, each written at both ends. A node appears once, where it is owned; `→ Name` is a reference to a node drawn elsewhere in the tree.

```
space.session  (cddDomainModule)  space/session/
└─ Session  (cddDomainClass)  toolset "session"
   │
   ├─ baseClass
   │  └─ SessionLogTools  (cddSharedBase)   …and six more shared bases
   │     └─ mark_loop  (cddAgenticOperation)  @mcp @command @agent_tool
   │        ├─ publishes  session.mark_loop  (cddMcpTool)
   │        └─ publishes  /mark-loop  (cddCommand)
   │
   ├─ dataFields
   │  └─ title  (cddDataField)  @property @data_field
   │
   ├─ operations
   │  ├─ show  (cddAgenticOperation)  @idempotent @mcp @agent_tool
   │  │  └─ publishes  session.show  (cddMcpTool)
   │  ├─ choose_workpath  (cddAgenticOperation)  @mcp @agent_tool
   │  │  └─ publishes  session.choose_workpath  (cddMcpTool)
   │  └─ close  (cddAgenticOperation)  @mcp @command @agent_tool
   │     ├─ publishes  session.close  (cddMcpTool)
   │     └─ publishes  /close-session  (cddCommand)
   │
   └─ generates
      └─ Session  (cddGeneratedModel)  mirrors → space.session.Session
         │
         ├─ extendedBy  SessionAdapter  (cddGeneratedAdapter)
         │  ├─ calls  → session.show, → session.choose_workpath, → session.mark_loop, → session.close
         │  ├─ through  CddConnection  (cddBaseComponent)
         │  └─ runBy  sessionRoutes  (cddGeneratedRoutes)
         │     └─ servedBy  → answer   (link into the app's hierarchy)
         │
         └─ extendedBy  SessionClientGenerated  (cddGeneratedClient)
            ├─ postsTo  → sessionRoutes
            ├─ dependsOn  SessionEdits  (cddGeneratedEdits)
            │  └─ names  → session.choose_workpath
            ├─ extendedBy  (cddHandWrittenClient)  none for a session
            ├─ readBy  useSession  (cddGeneratedViewState)
            └─ shownBy  SessionViewGenerated  (cddGeneratedView)
               ├─ uses  → useSession
               ├─ composes  ReadOnlyField, OperationForm  (cddBaseComponent)
               ├─ wrappedBy  (cddHandWrittenView)  none for a session
               └─ drawnBy  → GuidancePage   (link into the app's hierarchy)

panel.apps.guidance_panel  (cddApp)  a root of its own, in the app's area
├─ panes  knowledge_graph, file_explorer, content_viewer, story_ui
├─ page  GuidancePage  (cddAppPage)
│  ├─ creates  → SessionClientGenerated   (link into the tool's hierarchy)
│  └─ draws  → SessionViewGenerated
└─ server  answer  (cddAppServer)
   ├─ serves  → sessionRoutes
   └─ through  → CddConnection
```

## The hand-written types, from `story-card.yaml`

Session has no hand-written client or view, so this branch comes from the Stories practice module, as the code is today.

```
cdd_guidance.practices.stories  (cddDomainModule)
├─ StoryMap  (cddDomainClass)  toolset "story-map"
│  └─ generates
│     └─ StoryMap  (cddGeneratedModel)
│        └─ extendedBy  StoryMapClientGenerated  (cddGeneratedClient)
│           └─ heldBy  StoryMapClient  (cddHandWrittenClient)        DIFFERS from the schema
│              ├─ baseClass  RootShownWhole  (cddBaseComponent)
│              └─ usedBy  → story_ui  (cddApp)
└─ generates
   └─ StoriesNodeViewGenerated  (cddGeneratedView)
      └─ wrappedBy  StoryCard  (cddHandWrittenView)
         ├─ shows  → StoryMapClient
         └─ drawnBy  → story_ui  (cddApp)
```

The schema says a hand-written client extends the generated client. The one in the code extends the base component `RootShownWhole` and holds the generated client instead.

## What the hierarchy needs from the schema

The schema writes each relationship from one end only (`baseClass`, `wraps`, `generatedFrom`). The tree is written from the owner down, so it uses the other end of each: `generates`, `extendedBy`, `wrappedBy`, `runBy`, `readBy`, `shownBy`, `drawnBy`, `heldBy`. The schema does not yet name those.
