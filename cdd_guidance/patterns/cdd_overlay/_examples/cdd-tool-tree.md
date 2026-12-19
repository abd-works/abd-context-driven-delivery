# The cdd_tool overlay as one hierarchy

## The CDD overlay's schema: what every overlay is

```
cddOverlay                                         an overlay's folder under cdd_guidance/patterns/
├─ ◆ reading       cddOverlayReading [1]            the GraphOverlay subclass in graph_overlay.py
├─ ◆ patternClass  cddOverlayPatternClass [0..1]    only for extras; Pattern finds the reading and rules by convention
├─ ◆ sharedRules   cddOverlayRule [0..*]
├─ ◆ document  cddOverlayDocument [1]  «PatternNode»  {overlay}.md, from templates/cdd_overlay/cddOverlayDocument.md
│  └─ ◆ sections  cddOverlaySection  «PatternNode»   Overview, Participants, Guidance, Shared rules
│        → describes  a node type (one Participants entry each) or a rule (one Shared rules bullet each)
└─ ◆ practiceOverlays  cddPracticeOverlay           clean_engineering and stories always, ux optional
   │  schema  practices/<practice>/model/schema.yaml
   ├─ ◆ rules  cddOverlayRule [0..*]
   └─ ◆ nodeTypes  cddOverlayNodeType [1..*]        nested as the overlay's own schema nests them
         → refines  the practice node type it stands on [1]
         kind: exactly one of
         ├─ SchemaNode     the practice's own node, typed by its schema entry: its tools pass straight to the
         │                 practice's node tools, and it needs no class of its own. One the installer writes
         │                 (isGenerated: true) gets no tools at all
         └─ PatternNode    a new one is written from templates/<practice>/<nodeType>.<ext> at its found: place,
                           then edited through the practice's own node tools
```

The code behind the kinds is written once in harness, the same for every overlay: SchemaNodeTools makes a SchemaNode's
and a PatternNode's tools from the schema, PatternNode runs them, PatternedFiles writes a PatternNode from its
template, and TemplatedMcpInstallation and ProjectToolsets publish and enroll the tools (build plan steps 4 and 5).

## The cdd_tool overlay, filled in

The tree below is that schema filled in by one overlay, the CDD tool: each `cdd…` entry is one of its node types,
marked with its kind.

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
| «SchemaNode» «PatternNode» | the node type's kind, as the schema above defines them; «SchemaNode, generated» is one the installer writes, with no tools |
| **gap** | the schema gives the node type no owner, so nothing says which module holds it |

Everything is in the code today except what is marked *(proposed)* (templates, node tools, the machinery other than
ProjectToolsets: build plan steps 4 and 5 in `cdd_overlay.md`) and *(goes)* (step 2: an overlay needs no pattern
class). `cddHandWrittenView` also shows its template and tools, as the worked example.

```
cdd_tool  (cddOverlay)  cdd_guidance/patterns/cdd_tool/   refines → package cdd_guidance.patterns.cdd_tool
│  reading  CddToolOverlay  graph_overlay.py
│  ◆ document  cdd_tool.md «PatternNode»
│     ├─ ## Overview → ### Participants: one ### per node type, such as Session, SessionAdapter, Installer «PatternNode»
│     ├─ ## Guidance
│     └─ ## Shared rules: one bullet per rule, such as views-start-from-the-generated-view «PatternNode»
│  pattern class  CddTool  cdd_tool.py  (goes)
│
└─ ◆ practiceOverlays  cddPracticeOverlay       clean_engineering and stories always, ux optional
   │
   ├─ clean_engineering  practices/clean_engineering/model/schema.yaml
   │  │
   │  ├─ cddDomainModule «SchemaNode»                                   refines → module | package
   │  │  └─ ◆ domainClasses  cddDomainClass «SchemaNode» [1..*]          a module holds one or more; a domain class belongs to exactly 1 module
   │  │     │                                              refines → class
   │  │     │  → baseClass  cddSharedBase [0..*]
   │  │     │  → testedBy   cddDomainStory [1..*]           (stories overlay)
   │  │     │
   │  │     ├─ ◆ operations  cddAgenticOperation | cddAgenticInstructions [1..*]   each belongs to exactly 1 class or shared base
   │  │     │  ├─ cddAgenticOperation «SchemaNode»                       refines → operation
   │  │     │  │  │  → annotations  cddAnnotation [1..*]
   │  │     │  │  │  → returns      cddDomainClass | class [0..1]
   │  │     │  │  │  → changes      cddDataField [0..*]
   │  │     │  │  └─ ◆ publishes  cddMcpTool | cddSkill | cddCommand | cddHook [0..*]      each publishedFrom exactly 1   each «SchemaNode, generated»
   │  │     │  └─ cddAgenticInstructions «SchemaNode»                    refines → operation
   │  │     │     │  → annotations  cddAnnotation [1..*]
   │  │     │     └─ ◆ publishes  cddMcpTool | cddSkill | cddCommand | cddRulesFile [1..*]  each publishedFrom exactly 1   each «SchemaNode, generated»
   │  │     │
   │  │     ├─ ◆ dataFields  cddDataField «SchemaNode» [0..*]            each belongs to exactly 1 class
   │  │     │     refines → property
   │  │     │     → annotations  cddAnnotation [1..*]
   │  │     │
   │  │     └─ ◆ generates  cddGeneratedModel «SchemaNode, generated» [0..1]        only when the class names a languageAdapter
   │  │        │                                           refines → class;  → mirrors cddDomainClass [1]
   │  │        └─ ◆ extendedBy  [2]: one adapter, one client
   │  │           │
   │  │           ├─ cddGeneratedAdapter «SchemaNode, generated»                    refines → class
   │  │           │  │  → calls    cddMcpTool [1..*]
   │  │           │  │  → through  cddBaseComponent [1]
   │  │           │  ├─ ◆ runBy  cddGeneratedRoutes «SchemaNode, generated» [1]     refines nothing
   │  │           │  │     → servedBy  cddAppServer [0..*]
   │  │           │  └─ ◆ extendedBy  cddHandWrittenAdapter «PatternNode» [0..1]          refines → class
   │  │           │        → usedBy  cddAppServer [1..*]
   │  │           │
   │  │           └─ cddGeneratedClient «SchemaNode, generated»                     refines → class
   │  │              │  → postsTo  cddGeneratedRoutes [1]
   │  │              ├─ ◆ dependsOn  cddGeneratedEdits «SchemaNode, generated» [0..1]          refines → class
   │  │              │     → names  cddMcpTool [1..*]
   │  │              ├─ ◆ extendedBy  cddHandWrittenClient «PatternNode» [0..1]      refines → class
   │  │              │     → wraps   cddGeneratedClient [0..1]
   │  │              │     → usedBy  cddAppRoot [1..*]
   │  │              ├─ ◆ readBy  cddGeneratedViewState «SchemaNode, generated» [1]            refines → operation
   │  │              │  └─ ◆ usedBy  cddHandWrittenView «PatternNode» [0..*]          (drawn below, under wrappedBy)
   │  │              └─ ◆ shownBy  cddGeneratedView «SchemaNode, generated» [1..*]             refines → operation
   │  │                 │  → uses      cddGeneratedViewState [1]
   │  │                 │  → composes  cddBaseComponent [1..*]
   │  │                 │  → drawnBy   cddAppPage [0..*]
   │  │                 └─ ◆ wrappedBy  cddHandWrittenView «PatternNode» [0..*]
   │  │                    └─ cddHandWrittenView «PatternNode»               refines → operation (the schema says class today; build plan step 1)
   │  │                       │  → wraps   cddGeneratedView [0..1]
   │  │                       │  → uses    cddGeneratedViewState [0..1]     exactly one of wraps and uses
   │  │                       │  → shows   cddGeneratedClient | cddHandWrittenClient [1]
   │  │                       │  → usedBy  cddAppPage [1..*]
   │  │                       ├─ template  templates/clean_engineering/cddHandWrittenView.tsx  (proposed)
   │  │                       ├─ found     "{module}/web/{app}/{object}-view.tsx"  (proposed)
   │  │                       └─ tools     show, rename, move_to, remove, link, set_wraps, set_uses, set_shows  (proposed)
   │  │
   │  ├─ cddApp «SchemaNode»                                            refines → module | package
   │  │  │  → panes     cddApp [0..*]
   │  │  │  → testedBy  cddSharedStory [0..*]               (stories overlay)
   │  │  ├─ ◆ root    cddAppRoot [1]                        belongs to exactly 1 app;  refines → class
   │  │  │     → instantiates  cddGeneratedClient | cddHandWrittenClient [1..*]
   │  │  ├─ ◆ page    cddAppPage [1]                        belongs to exactly 1 app;  refines → operation
   │  │  │     → draws  cddGeneratedView | cddHandWrittenView [1..*]
   │  │  └─ ◆ server  cddAppServer «PatternNode» [0..1]                   belongs to exactly 1 app;  refines → operation
   │  │        → serves        cddGeneratedRoutes [1..*]
   │  │        → instantiates  cddGeneratedAdapter | cddHandWrittenAdapter [1..*]
   │  │        → through       cddBaseComponent [1]
   │  │
   │  ├─ cddSharedBase «SchemaNode»      gap      a Python base class (@hosted_only) whose @mcp operations its domain classes publish,
   │  │                               as SessionLogTools gives Session mark_loop; not a test.  refines → class
   │  │     ◆ operations  cddAgenticOperation | cddAgenticInstructions [1..*]
   │  ├─ cddBaseComponent «SchemaNode»   gap      refines → class | operation
   │  ├─ cddInstaller «SchemaNode»       gap      refines → class
   │  │     → reads  cddAnnotation [1..*];  → publishes  the 5 published types [0..*];  → generates  the 7 generated types [0..*]
   │  │     → installs  cddBaseComponent [0..*]
   │  ├─ cddAnnotation «SchemaNode»      gap      refines → annotation
   │  │
   │  └─ rules  rules/tool_rules.py: report-progress-on-long-calls, one-class-per-object, domain-lives-in-python,
   │           tool-stays-thin, fail-loud-on-mcp, views-start-from-the-generated-view, state-lives-behind-the-tool,
   │           edits-go-through-operations, calls-answer-in-ten-seconds
   │
   ├─ stories  practices/stories/model/schema.yaml
   │  │
   │  ├─ cddToolStory «SchemaNode»                                      refines → story
   │  │  ├─ ◆ domainStory  cddDomainStory «PatternNode» [1]               refines → story;  → tests  cddDomainClass [1]
   │  │  │  ├─ ◆ scenarios  cddPythonScenario «SchemaNode» [1..*]        refines → scenario;  → invokes  cddAgenticOperation | cddDataField | cddMcpTool [0..*]
   │  │  │  └─ → provenBy  cddHeavyStory [0..1]
   │  │  ├─ ◆ heavyStory   cddHeavyStory [0..1]             refines → story;  → proves  cddDomainStory [1];  → calls  cddMcpTool [1..*]
   │  │  │  └─ ◆ scenarios  cddPythonScenario «SchemaNode» [1..*]
   │  │  ├─ ◆ sharedStory  cddSharedStory «PatternNode» [0..1]            refines → story
   │  │  │  ├─ ◆ scenarios  cddSharedScenario «SchemaNode» [1..*]        refines → scenario
   │  │  │  └─ → executedBy  cddClientStory | cddServerStory | cddE2eStory [1..*]
   │  │  ├─ ◆ clientStory  cddClientStory «PatternNode» [0..1]            refines → story;  → executes  cddSharedStory [1]
   │  │  │  │  → tests  cddHandWrittenClient | cddHandWrittenView [1..*]
   │  │  │  └─ ◆ scenarios  cddTierScenario «SchemaNode» [1..*]          refines → scenario;  → executes  cddSharedScenario [1]
   │  │  ├─ ◆ serverStory  cddServerStory «PatternNode» [0..1]            refines → story;  → executes  cddSharedStory [1];  → tests  class [1..*]
   │  │  │  └─ ◆ scenarios  cddTierScenario «SchemaNode» [1..*]
   │  │  └─ ◆ e2eStory     cddE2eStory [0..1]               refines → story;  → executes  cddSharedStory [1];  → opens  cddApp [1]
   │  │     └─ ◆ scenarios  cddTierScenario «SchemaNode» [1..*]
   │  │     where: sharedStory is there exactly when a client, server or e2e story is; e2eStory whenever sharedStory is
   │  │
   │  └─ rules  rules/__init__.py: test-the-adapter-against-real-cdd, act-on-a-throwaway-project
   │
   └─ ux  practices/ux/model/schema.yaml
      │
      └─ cddAppScreen «SchemaNode»                                      refines → screen
         │  → drawnBy  cddAppPage [1]
         │  → shows    cddToolStory [1..*]
         └─ ◆ regions  cddViewRegion «SchemaNode» [1..*]                 belongs to exactly 1 screen;  refines → region
            │  → view  cddGeneratedView | cddHandWrittenView [1]
            └─ ◆ controls  [0..*]                            each belongs to exactly 1 region
               ├─ cddFieldControl «SchemaNode»                           refines → control;  → drawnBy  cddBaseComponent [1]
               └─ cddOperationControl «SchemaNode»                       refines → control;  → drawnBy  cddBaseComponent [1]
                  └─ ◆ interactions  cddOperationInteraction «SchemaNode» [1..*]   belongs to exactly 1 control;  refines → interaction
                        → invokes  cddAgenticOperation [1]
```

## Gaps the tree shows

Four Clean Engineering node types have no owner in the schema, so nothing says which module holds them:
`cddSharedBase`, `cddBaseComponent`, `cddInstaller` and `cddAnnotation`. Each needs a `belongsTo` with its owner's
`◆` relation: a shared base, an installer and an annotation to a `cddDomainModule`, a base component to the module
it is installed from.

## In numbers

- 3 practice overlays holding 43 node types: 28 on Clean Engineering, 10 on Stories, 5 on UX.
- By kind: 31 SchemaNode, 12 of them written by the installer (7 generated classes and views, 5 published files), and
  12 PatternNode (the hand-written adapter, client and view, the app's root, page and server, and the six story test files).
- 11 rules: 9 on Clean Engineering, 2 on Stories, none on UX.
