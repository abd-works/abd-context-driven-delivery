# The cdd_tool overlay as one hierarchy

The `cdd_tool` overlay drawn as the CDD overlay types it, from the overlay down to the practice node each of its nodes
stands on:

```
overlay
└─ practice overlays          one for each practice it lays node types over
   └─ practice overlay        its schema.yaml and its rules
      └─ overlay node type    a templated node: written from its template, its verbs made from its schema entry
         └─ refines → the practice node type it stands on
```

**Refines, not wraps.** An overlay node stands on one practice node, joined by identity, and adds the architecture's
meaning to it: what it must link to, where its code sits, which rules it carries. It holds no copy of that node and
answers no call in its place: the name, members, parameters and path stay on the practice node, read through
`refines`. Its verbs go through the practice node's own tools where one stands behind it (a rename of a hand-written
view is Clean Engineering's rename of that operation), and through its template where none does.

**Templates by convention.** A node type's template is `templates/<practice>/<nodeType>.<ext>` in the overlay's folder,
so no schema entry names it. Generated and derived node types have none: the installer writes them, and they get no
tools.

## How to read the tree

Each node type is drawn under the node type that owns it, with every relation and its cardinality, as the practice
overlay's `schema.yaml` declares them:

| Mark | Meaning |
|---|---|
| `◆ relation  Type [n]` | owns: the child is drawn under it, and belongs to exactly this one owner |
| `→ relation  Type [n]` | a link to a node type drawn elsewhere in the tree |
| `refines → node` | the practice node it stands on, always exactly one |
| `[1]` `[0..1]` `[1..*]` `[0..*]` `[2]` | exactly one, at most one, one or more, any number, exactly two |
| *(generated)* | written by the installer from its domain class: no template, no tools |
| **gap** | the schema gives the node type no owner, so nothing says which module holds it |

Everything is in the code today except what is marked *(proposed)* (templates, node tools, the machinery other than
ProjectToolsets: build plan steps 4 and 5 in `cdd_overlay.md`) and *(goes)* (step 2: an overlay needs no pattern
class). `cddHandWrittenView` also shows its template and tools, as the worked example.

```
cdd_tool  (cddOverlay)  cdd_guidance/patterns/cdd_tool/   refines → package cdd_guidance.patterns.cdd_tool
│  reading  CddToolOverlay  graph_overlay.py
│  pattern class  CddTool  cdd_tool.py  (goes)
│
└─ ◆ practiceOverlays  cddPracticeOverlay [1..*]
   │
   ├─ clean_engineering  practices/clean_engineering/model/schema.yaml
   │  │
   │  ├─ cddDomainModule                                   refines → module | package
   │  │  └─ ◆ domainClasses  cddDomainClass [1..*]          a module holds one or more; a domain class belongs to exactly 1 module
   │  │     │                                              refines → class
   │  │     │  → baseClass  cddSharedBase [0..*]
   │  │     │  → testedBy   cddDomainStory [1..*]           (stories overlay)
   │  │     │
   │  │     ├─ ◆ operations  cddAgenticOperation | cddAgenticInstructions [1..*]   each belongs to exactly 1 class or shared base
   │  │     │  ├─ cddAgenticOperation                       refines → operation
   │  │     │  │  │  → annotations  cddAnnotation [1..*]
   │  │     │  │  │  → returns      cddDomainClass | class [0..1]
   │  │     │  │  │  → changes      cddDataField [0..*]
   │  │     │  │  └─ ◆ publishes  cddMcpTool | cddSkill | cddCommand | cddHook [0..*]      each publishedFrom exactly 1
   │  │     │  └─ cddAgenticInstructions                    refines → operation
   │  │     │     │  → annotations  cddAnnotation [1..*]
   │  │     │     └─ ◆ publishes  cddMcpTool | cddSkill | cddCommand | cddRulesFile [1..*]  each publishedFrom exactly 1
   │  │     │
   │  │     ├─ ◆ dataFields  cddDataField [0..*]            each belongs to exactly 1 class
   │  │     │     refines → property
   │  │     │     → annotations  cddAnnotation [1..*]
   │  │     │
   │  │     └─ ◆ generates  cddGeneratedModel [0..1]        (generated) only when the class names a languageAdapter
   │  │        │                                           refines → class;  → mirrors cddDomainClass [1]
   │  │        └─ ◆ extendedBy  [2]: one adapter, one client
   │  │           │
   │  │           ├─ cddGeneratedAdapter                    (generated) refines → class
   │  │           │  │  → calls    cddMcpTool [1..*]
   │  │           │  │  → through  cddBaseComponent [1]
   │  │           │  ├─ ◆ runBy  cddGeneratedRoutes [1]     (generated) refines nothing
   │  │           │  │     → servedBy  cddAppServer [0..*]
   │  │           │  └─ ◆ extendedBy  cddHandWrittenAdapter [0..1]          refines → class
   │  │           │        → usedBy  cddAppServer [1..*]
   │  │           │
   │  │           └─ cddGeneratedClient                     (generated) refines → class
   │  │              │  → postsTo  cddGeneratedRoutes [1]
   │  │              ├─ ◆ dependsOn  cddGeneratedEdits [0..1]          (generated) refines → class
   │  │              │     → names  cddMcpTool [1..*]
   │  │              ├─ ◆ extendedBy  cddHandWrittenClient [0..1]      refines → class
   │  │              │     → wraps   cddGeneratedClient [0..1]
   │  │              │     → usedBy  cddAppRoot [1..*]
   │  │              ├─ ◆ readBy  cddGeneratedViewState [1]            (generated) refines → operation
   │  │              │  └─ ◆ usedBy  cddHandWrittenView [0..*]          (drawn below, under wrappedBy)
   │  │              └─ ◆ shownBy  cddGeneratedView [1..*]             (generated) refines → operation
   │  │                 │  → uses      cddGeneratedViewState [1]
   │  │                 │  → composes  cddBaseComponent [1..*]
   │  │                 │  → drawnBy   cddAppPage [0..*]
   │  │                 └─ ◆ wrappedBy  cddHandWrittenView [0..*]
   │  │                    └─ cddHandWrittenView               refines → operation (the schema says class today; build plan step 1)
   │  │                       │  → wraps   cddGeneratedView [0..1]
   │  │                       │  → uses    cddGeneratedViewState [0..1]     exactly one of wraps and uses
   │  │                       │  → shows   cddGeneratedClient | cddHandWrittenClient [1]
   │  │                       │  → usedBy  cddAppPage [1..*]
   │  │                       ├─ template  templates/clean_engineering/cddHandWrittenView.tsx  (proposed)
   │  │                       ├─ found     "{module}/web/{app}/{object}-view.tsx"  (proposed)
   │  │                       └─ tools     show, rename, move_to, remove, link, set_wraps, set_uses, set_shows  (proposed)
   │  │
   │  ├─ cddApp                                            refines → module | package
   │  │  │  → panes     cddApp [0..*]
   │  │  │  → testedBy  cddSharedStory [0..*]               (stories overlay)
   │  │  ├─ ◆ root    cddAppRoot [1]                        belongs to exactly 1 app;  refines → class
   │  │  │     → instantiates  cddGeneratedClient | cddHandWrittenClient [1..*]
   │  │  ├─ ◆ page    cddAppPage [1]                        belongs to exactly 1 app;  refines → operation
   │  │  │     → draws  cddGeneratedView | cddHandWrittenView [1..*]
   │  │  └─ ◆ server  cddAppServer [0..1]                   belongs to exactly 1 app;  refines → operation
   │  │        → serves        cddGeneratedRoutes [1..*]
   │  │        → instantiates  cddGeneratedAdapter | cddHandWrittenAdapter [1..*]
   │  │        → through       cddBaseComponent [1]
   │  │
   │  ├─ cddSharedBase      gap      a Python base class (@hosted_only) whose @mcp operations its domain classes publish,
   │  │                               as SessionLogTools gives Session mark_loop; not a test.  refines → class
   │  │     ◆ operations  cddAgenticOperation | cddAgenticInstructions [1..*]
   │  ├─ cddBaseComponent   gap      refines → class | operation
   │  ├─ cddInstaller       gap      refines → class
   │  │     → reads  cddAnnotation [1..*];  → publishes  the 5 published types [0..*];  → generates  the 7 generated types [0..*]
   │  │     → installs  cddBaseComponent [0..*]
   │  ├─ cddAnnotation      gap      refines → annotation
   │  │
   │  └─ rules  rules/tool_rules.py: report-progress-on-long-calls, one-class-per-object, domain-lives-in-python,
   │           tool-stays-thin, fail-loud-on-mcp, views-start-from-the-generated-view, state-lives-behind-the-tool,
   │           edits-go-through-operations, calls-answer-in-ten-seconds
   │
   ├─ stories  practices/stories/model/schema.yaml
   │  │
   │  ├─ cddToolStory                                      refines → story
   │  │  ├─ ◆ domainStory  cddDomainStory [1]               refines → story;  → tests  cddDomainClass [1]
   │  │  │  ├─ ◆ scenarios  cddPythonScenario [1..*]        refines → scenario;  → invokes  cddAgenticOperation | cddDataField | cddMcpTool [0..*]
   │  │  │  └─ → provenBy  cddHeavyStory [0..1]
   │  │  ├─ ◆ heavyStory   cddHeavyStory [0..1]             refines → story;  → proves  cddDomainStory [1];  → calls  cddMcpTool [1..*]
   │  │  │  └─ ◆ scenarios  cddPythonScenario [1..*]
   │  │  ├─ ◆ sharedStory  cddSharedStory [0..1]            refines → story
   │  │  │  ├─ ◆ scenarios  cddSharedScenario [1..*]        refines → scenario
   │  │  │  └─ → executedBy  cddClientStory | cddServerStory | cddE2eStory [1..*]
   │  │  ├─ ◆ clientStory  cddClientStory [0..1]            refines → story;  → executes  cddSharedStory [1]
   │  │  │  │  → tests  cddHandWrittenClient | cddHandWrittenView [1..*]
   │  │  │  └─ ◆ scenarios  cddTierScenario [1..*]          refines → scenario;  → executes  cddSharedScenario [1]
   │  │  ├─ ◆ serverStory  cddServerStory [0..1]            refines → story;  → executes  cddSharedStory [1];  → tests  class [1..*]
   │  │  │  └─ ◆ scenarios  cddTierScenario [1..*]
   │  │  └─ ◆ e2eStory     cddE2eStory [0..1]               refines → story;  → executes  cddSharedStory [1];  → opens  cddApp [1]
   │  │     └─ ◆ scenarios  cddTierScenario [1..*]
   │  │     where: sharedStory is there exactly when a client, server or e2e story is; e2eStory whenever sharedStory is
   │  │
   │  └─ rules  rules/__init__.py: test-the-adapter-against-real-cdd, act-on-a-throwaway-project
   │
   └─ ux  practices/ux/model/schema.yaml
      │
      └─ cddAppScreen                                      refines → screen
         │  → drawnBy  cddAppPage [1]
         │  → shows    cddToolStory [1..*]
         └─ ◆ regions  cddViewRegion [1..*]                 belongs to exactly 1 screen;  refines → region
            │  → view  cddGeneratedView | cddHandWrittenView [1]
            └─ ◆ controls  [0..*]                            each belongs to exactly 1 region
               ├─ cddFieldControl                           refines → control;  → drawnBy  cddBaseComponent [1]
               └─ cddOperationControl                       refines → control;  → drawnBy  cddBaseComponent [1]
                  └─ ◆ interactions  cddOperationInteraction [1..*]   belongs to exactly 1 control;  refines → interaction
                        → invokes  cddAgenticOperation [1]
```

The machinery is a second root: harness code written once, the same for every overlay, joined to the overlay by
links only.

```
machinery
├─ PatternNode  harness/graph/pattern_node.py  (proposed)          runs every overlay node type's tools
│  └─ → goesThrough  PatternedFiles [1]
├─ PatternedFiles  harness/graph/patterned_files.py  (proposed)    writes a new node from its template, at its found: place
├─ SchemaNodeTools  harness/graph/schema_node_tools.py  (proposed) reads each practice overlay's schema, makes the tools
├─ TemplatedMcpInstallation  harness/mcp  (proposed)              records the tools at install; baseClass → McpInstallation
└─ ProjectToolsets  harness/mcp/mcp_server.py                      enrolls them when the server starts (enrolling is proposed)
```

## Gaps the tree shows

Four Clean Engineering node types have no owner in the schema, so nothing says which module holds them:
`cddSharedBase`, `cddBaseComponent`, `cddInstaller` and `cddAnnotation`. Each needs a `belongsTo` with its owner's
`◆` relation: a shared base, an installer and an annotation to a `cddDomainModule`, a base component to the module
it is installed from.

## In numbers

- 3 practice overlays holding 43 node types: 28 on Clean Engineering, 10 on Stories, 5 on UX.
- 12 have no template and no tools: 7 generated, 5 derived from what the installer publishes.
- 11 rules: 9 on Clean Engineering, 2 on Stories, none on UX.
