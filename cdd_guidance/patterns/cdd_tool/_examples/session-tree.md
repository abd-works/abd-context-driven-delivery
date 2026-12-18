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
   ├─ testedBy                                   a sub-type of the story, in code only
   │  └─ switch_session_story.test.py  (cddDomainStory)  is a stories.story; Python, unit, stubs nothing    exists
   │     ├─ states  → story "Switch Session"
   │     ├─ scenario  Work on the ticket from a chat in its worktree  (cddPythonScenario, is a stories.scenario)
   │     │  └─ invokes  → Sessions.current   (named in a comment; the step bodies are empty today)
   │     └─ no cddHeavyStory: the domain story stubs nothing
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
│  ├─ instantiates  → SessionClientGenerated   (link into the tool's hierarchy)
│  └─ draws  → SessionViewGenerated
├─ server  answer  (cddAppServer)
│  ├─ serves  → sessionRoutes
│  └─ through  → CddConnection
└─ testedBy                                      the TypeScript tiers; each a sub-type of the story, in code only
   └─ switch-session.story.shared.ts  (cddSharedStory)  TypeScript; states each scenario once        not written
      ├─ states  → story "Switch Session"
      ├─ scenario  Work on the ticket from a chat in its worktree  (cddSharedScenario, is a stories.scenario)
      ├─ executedBy  switch-session.story.ui.spec.ts  (cddE2eStory)  Playwright, real                  not written
      │  └─ opens  → panel.apps.guidance_panel
      └─ no cddClientStory, no cddServerStory: nothing generated for Session is extended by hand
```

The two roots above are in the Clean Engineering practice. The story is in the Stories practice, where the story map already holds it under its epic and sub-epic. The overlay adds one named place for each of its tests:

```
Stories practice
└─ Interact With Generated Content Using Guidance Panel  (epic)
   └─ Work In A Session  (sub-epic)
      └─ Switch Session  (cddToolStory)  is a stories.story
         ├─ domainStory  → switch_session_story.test.py     [1]      exists
         ├─ heavyStory   none                               [0..1]   the domain story stubs nothing
         ├─ sharedStory  → switch-session.story.shared.ts   [0..1]   needed, an app shows Session; not written
         ├─ e2eStory     → switch-session.story.ui.spec.ts  [0..1]   needed with the shared story; not written
         ├─ clientStory  none                               [0..1]   nothing generated is extended by hand
         └─ serverStory  none                               [0..1]   nothing generated is extended by hand
```

## What the hierarchy needs from the schema

The schema writes each relationship from one end only (`baseClass`, `wraps`, `generatedFrom`). The tree is written from the owner down, so it uses the other end of each: `generates`, `extendedBy`, `wrappedBy`, `runBy`, `readBy`, `shownBy`, `drawnBy`, The schema does not yet name those.
