# Session example as one hierarchy

`session.yaml` drawn as a single tree. The root is the domain module; it holds the domain class, the Python class every other node comes from. Under the class sit what it has and what is generated from it, and under each generated node what extends, runs or shows it. The app is a second root in its own area, joined to the tool only by links, each written at both ends. A node appears once, where it is owned; `→ Name` is a reference to a node drawn elsewhere in the tree. Each node of a type that refines a Clean Engineering type ends with `refines →` the one Clean Engineering node it types, of the same name and place; that node keeps the id, path, parameters and return type, and the overlay's node reads them through refines.

```
space.session  (cddDomainModule)  refines → package space.session
└─ Session  (cddDomainClass)  toolset "session"  refines → class Session
   │
   ├─ baseClass
   │  └─ SessionLogTools  (cddSharedBase)   …and six more shared bases  refines → class SessionLogTools
   │     └─ mark_loop  (cddAgenticOperation)  @mcp @command @agent_tool  refines → operation mark_loop
   │        ├─ publishes  session.mark_loop  (cddMcpTool)
   │        └─ publishes  /mark-loop  (cddCommand)
   │
   ├─ dataFields
   │  └─ title  (cddDataField)  @property @data_field  refines → property title
   │
   ├─ operations
   │  ├─ show  (cddAgenticOperation)  @idempotent @mcp @agent_tool  refines → operation show
   │  │  └─ publishes  session.show  (cddMcpTool)
   │  ├─ choose_workpath  (cddAgenticOperation)  @mcp @agent_tool  refines → operation choose_workpath
   │  │  └─ publishes  session.choose_workpath  (cddMcpTool)
   │  └─ close  (cddAgenticOperation)  @mcp @command @agent_tool  refines → operation close
   │     ├─ publishes  session.close  (cddMcpTool)
   │     └─ publishes  /close-session  (cddCommand)
   │
   ├─ testedBy  → story "Switch Session" / domainStory   (link into the Stories practice)
   │
   └─ generates
      └─ Session  (cddGeneratedModel)  mirrors → space.session.Session  refines → class Session
         │
         ├─ extendedBy  SessionAdapter  (cddGeneratedAdapter)  refines → class SessionAdapter
         │  ├─ calls  → session.show, → session.choose_workpath, → session.mark_loop, → session.close
         │  ├─ through  CddConnection  (cddBaseComponent)
         │  └─ runBy  sessionRoutes  (cddGeneratedRoutes)
         │     └─ servedBy  → answer   (link into the app's hierarchy)
         │
         └─ extendedBy  SessionClientGenerated  (cddGeneratedClient)  refines → class SessionClientGenerated
            ├─ postsTo  → sessionRoutes
            ├─ dependsOn  SessionEdits  (cddGeneratedEdits)  refines → class SessionEdits
            │  └─ names  → session.choose_workpath
            ├─ extendedBy  (cddHandWrittenClient)  none for a session
            ├─ readBy  useSession  (cddGeneratedViewState)  refines → operation useSession
            └─ shownBy  SessionViewGenerated  (cddGeneratedView)  refines → operation SessionViewGenerated
               ├─ uses  → useSession
               ├─ composes  ReadOnlyField, OperationForm  (cddBaseComponent)
               ├─ wrappedBy  (cddHandWrittenView)  none for a session
               └─ drawnBy  → GuidancePage   (link into the app's hierarchy)

panel.apps.guidance_panel  (cddApp)  a root of its own, in the app's area  refines → module panel.apps.guidance_panel
├─ panes  knowledge_graph, file_explorer, content_viewer, story_ui
├─ root  GuidancePanel  (cddAppRoot)  a class  refines → class GuidancePanel
│  └─ instantiates  → SessionClientGenerated   (link into the tool's hierarchy)
├─ page  GuidancePage  (cddAppPage)  a function component  refines → operation GuidancePage
│  └─ draws  → SessionViewGenerated   (link into the tool's hierarchy)
├─ server  answer  (cddAppServer)  refines → operation answer
│  ├─ serves  → sessionRoutes
│  └─ through  → CddConnection
└─ testedBy  → story "Switch Session" / sharedStory   (link into the Stories practice)
```

The two roots above are in the Clean Engineering practice. The story is in the Stories practice, where the story map already holds it under its epic and sub-epic. The overlay adds one named place for each of its tests, and the story owns them: each test is a sub-type of the story, in code only.

```
Stories practice
└─ Interact With Generated Content Using Guidance Panel  (epic)
   └─ Work In A Session  (sub-epic)
      └─ Switch Session  (cddToolStory)  is a stories.story
         ├─ domainStory [1]     switch_session_story.test.py  (cddDomainStory)  Python, unit, stubs nothing      exists
         │  ├─ tests  → space.session.Session
         │  └─ scenario  Work on the ticket from a chat in its worktree  (cddPythonScenario, is a stories.scenario)
         │     └─ invokes  → Sessions.current   (named in a comment; the step bodies are empty today)
         ├─ heavyStory [0..1]   none: the domain story stubs nothing
         ├─ sharedStory [0..1]  switch-session.story.shared.ts  (cddSharedStory)  TypeScript; each scenario once  not written
         │  └─ scenario  Work on the ticket from a chat in its worktree  (cddSharedScenario, is a stories.scenario)
         ├─ e2eStory [0..1]     switch-session.story.ui.spec.ts  (cddE2eStory)  Playwright, real                  not written
         │  ├─ executes  → sharedStory
         │  └─ opens  → panel.apps.guidance_panel
         ├─ clientStory [0..1]  none: nothing generated for Session is extended by hand
         └─ serverStory [0..1]  none: nothing generated for Session is extended by hand
      └─ Choose Session Workpath And Areas  (cddToolStory)  is a stories.story
         ├─ shownOn  → screen "Session Areas"
         └─ scenario  Choose the session's workpath
            ├─ When  the Person chooses src/visits as pet-visits' workpath
            └─ Then  the areas dialog shows pet-visits' workpath as src/visits
```

The screen is in the UX practice, on the UX map. The overlay narrows what the base UX types already point at: the region's view to the generated view, the control's `bound_property` to a data field, and the interaction to one agentic operation. No UX map file holds this screen today; it is the pattern filled in.

```
UX practice
└─ Guidance Panel  (map)
   └─ Session Areas  (cddAppScreen)  is a ux.screen
      ├─ drawnBy  → panel.apps.guidance_panel.GuidancePage
      ├─ shows  → story "Choose Session Workpath And Areas"
      └─ region  Session  (cddViewRegion)  is a ux.region
         ├─ view  → SessionViewGenerated
         ├─ control  Title  (cddFieldControl)  is a ux.control
         │  ├─ bound_property  → Session.title  (cddDataField)
         │  └─ drawnBy  → ReadOnlyField
         └─ control  Choose workpath  (cddOperationControl)  is a ux.control
            ├─ drawnBy  → OperationForm
            └─ interaction  Choose the workpath  (cddOperationInteraction)  is a ux.interaction
               ├─ when   → When "the Person chooses src/visits as pet-visits' workpath"
               ├─ thens  → Then "the areas dialog shows pet-visits' workpath as src/visits"
               └─ invokes  → Session.choose_workpath  (cddAgenticOperation)
```


## Checked against the schemas

Every node here names a type of one of the three overlay schemas (Clean Engineering, Stories, UX), its `is:` agrees with that type's, and every attribute it carries is one the type or the base type it refines declares. The Clean Engineering schema names each relationship at both ends and says which end owns the node (`owns:`) and which only names it (`link:`), so this tree is that schema read from the root down.
