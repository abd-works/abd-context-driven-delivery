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
so no schema entry names it; a node type with no template file is written by the practice node's tools alone. Where a
new node of the type goes is its `found:` pattern. Generated and derived node types have neither: the installer writes
them, and they get no tools.

Everything here is in the code today except what is marked *(proposed)* (templates, node tools, the machinery other
than ProjectToolsets: build plan steps 4 and 5 in `cdd_overlay.md`) and *(goes)* (step 2: an overlay needs no pattern
class). `cddHandWrittenView` is drawn whole as the worked example; the other node types take one line each.

```
cdd_tool  (cddOverlay)  cdd_guidance/patterns/cdd_tool/  refines → package cdd_guidance.patterns.cdd_tool
│  document cdd_tool.md
│  reading  CddToolOverlay  (cddOverlayReading)  graph_overlay.py, baseClass → GraphOverlay
│  pattern class  CddTool  cdd_tool.py  (goes: Pattern finds the reading and the rules by convention)
│
└─ practice overlays
   │
   ├─ clean_engineering  (cddPracticeOverlay)  practices/clean_engineering/
   │  │  schema  model/schema.yaml
   │  │
   │  ├─ cddDomainModule        refines → module
   │  ├─ cddDomainClass         refines → class
   │  ├─ cddSharedBase          refines → class
   │  ├─ cddDataField           refines → property
   │  ├─ cddAgenticOperation    refines → operation
   │  ├─ cddAgenticInstructions refines → operation
   │  ├─ cddHandWrittenAdapter  refines → class
   │  ├─ cddHandWrittenClient   refines → class
   │  ├─ cddHandWrittenView  (cddOverlayNodeType)
   │  │  ├─ refines → operation   (the schema says class today; build plan step 1)
   │  │  ├─ template  templates/clean_engineering/cddHandWrittenView.tsx  (proposed)
   │  │  ├─ found  "{module}/web/{app}/{object}-view.tsx"  (proposed)
   │  │  ├─ links  wraps cddGeneratedView [0..1], uses cddGeneratedViewState [0..1],
   │  │  │         shows cddGeneratedClient | cddHandWrittenClient [1], usedBy cddAppPage [1..*]
   │  │  ├─ where  it has a wraps or a uses, exactly one of the two; …
   │  │  ├─ rules → views-start-from-the-generated-view, edits-go-through-operations
   │  │  └─ tools  (proposed: made by SchemaNodeTools, run by PatternNode)
   │  │     ├─ cdd-hand-written-view.show / rename / move_to / remove / link
   │  │     │    rename goes through Clean Engineering's rename of the operation it refines
   │  │     └─ cdd-hand-written-view.set_wraps / set_uses / set_shows
   │  ├─ cddBaseComponent       refines → class
   │  ├─ cddApp                 refines → module
   │  ├─ cddAppRoot             refines → class
   │  ├─ cddAppPage             refines → operation
   │  ├─ cddAppServer           refines → operation
   │  ├─ cddAnnotation          refines → annotation
   │  ├─ cddInstaller           refines → class
   │  ├─ cddGeneratedModel, cddGeneratedAdapter, cddGeneratedClient, cddGeneratedEdits   refine → class      generated: no template, no tools
   │  ├─ cddGeneratedViewState, cddGeneratedView                                         refine → operation  generated: no template, no tools
   │  ├─ cddGeneratedRoutes                                                              refines nothing     generated: no template, no tools
   │  ├─ cddMcpTool, cddSkill, cddCommand, cddRulesFile, cddHook                         refine nothing      derived from what the installer publishes: no template, no tools
   │  └─ rules  rules/tool_rules.py  (cddOverlayRule, each a PracticeGraphRule)
   │     ├─ report-progress-on-long-calls      ├─ views-start-from-the-generated-view
   │     ├─ one-class-per-object               ├─ state-lives-behind-the-tool
   │     ├─ domain-lives-in-python             ├─ edits-go-through-operations
   │     ├─ tool-stays-thin                    ├─ calls-answer-in-ten-seconds
   │     └─ fail-loud-on-mcp
   │
   ├─ stories  (cddPracticeOverlay)  practices/stories/
   │  │  schema  model/schema.yaml
   │  ├─ cddToolStory, cddSharedStory, cddDomainStory,
   │  │  cddHeavyStory, cddClientStory, cddServerStory      refine → story
   │  ├─ cddSharedScenario, cddPythonScenario, cddTierScenario   refine → scenario
   │  └─ rules  rules/__init__.py
   │     ├─ test-the-adapter-against-real-cdd
   │     └─ act-on-a-throwaway-project
   │
   └─ ux  (cddPracticeOverlay)  practices/ux/
      │  schema  model/schema.yaml
      ├─ cddAppScreen            refines → screen
      ├─ cddViewRegion           refines → region
      ├─ cddFieldControl         refines → control
      ├─ cddOperationControl     refines → control
      ├─ cddOperationInteraction refines → interaction
      └─ rules  none
```

The machinery is a second root: harness code written once, the same for every overlay, joined to the overlay by
links only.

```
machinery
├─ PatternNode  harness/graph/pattern_node.py  (proposed)          runs every overlay node type's tools
│  └─ goesThrough → PatternedFiles
├─ PatternedFiles  harness/graph/patterned_files.py  (proposed)    writes a new node from its template, at its found: place
├─ SchemaNodeTools  harness/graph/schema_node_tools.py  (proposed) reads each practice overlay's schema, makes the tools
├─ TemplatedMcpInstallation  harness/mcp  (proposed)              records the tools at install; baseClass → McpInstallation
└─ ProjectToolsets  harness/mcp/mcp_server.py                      enrolls them when the server starts (enrolling is proposed)
```

## In numbers

- 3 practice overlays holding 42 node types: 28 on Clean Engineering, 9 on Stories, 5 on UX.
- 12 have no template and no tools: 7 generated, 5 derived from what the installer publishes.
- 30 get node tools from their schema entry once the machinery is built.
- 11 rules: 9 on Clean Engineering, 2 on Stories, none on UX.
