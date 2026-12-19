# The cdd_tool overlay as one hierarchy

The `cdd_tool` overlay drawn as the CDD overlay's schema (`practices/clean_engineering/model/schema.yaml`) types it. The
root is the overlay's folder; it holds its pattern class, its reading, one schema for each practice it refines, and its
rules. A schema holds its node types; a node type holds its template and the node tools made from it. The machinery is a
second root, written once in harness, joined to the overlay by links only. A node appears once, where it is owned;
`→ Name` is a reference to a node drawn elsewhere. Each node of a type that refines a Clean Engineering type ends with
`refines →` the one Clean Engineering node it types.

Everything here is in the code today, except what is marked *(proposed)*: templates, node tools and the machinery
other than ProjectToolsets are the build plan's steps 4 and 5 in `cdd_overlay.md`. What step 2 removes is marked
*(goes)*: an overlay needs no pattern class, since `Pattern` finds its reading and rules by convention. One node type, `cddHandWrittenView`,
is drawn whole as the worked example; the others are drawn on one line each.

```
cdd_tool  (cddOverlay)  refines → package cdd_guidance.patterns.cdd_tool
│  document cdd_tool.md
│
├─ patternClass  none: Pattern finds the reading in graph_overlay.py and the rules in practices/*/rules by convention
│  └─ CddTool  (cddOverlayPatternClass)  baseClass → Pattern  refines → class CddTool        cdd_tool.py  (goes)
│        its only extra, markdown_values, reads the overlay's own rules, which Pattern does for every overlay
│
├─ reading
│  └─ CddToolOverlay  (cddOverlayReading)  baseClass → GraphOverlay  refines → class CddToolOverlay   graph_overlay.py
│     └─ types → every node type below
│
├─ schemas
│  ├─ clean_engineering  (cddOverlaySchema)  practices/clean_engineering/model/schema.yaml
│  │  └─ nodeTypes
│  │     ├─ cddDomainModule  (cddOverlayNodeType)  refinesType module
│  │     ├─ cddDomainClass  (cddOverlayNodeType)  refinesType class
│  │     ├─ cddSharedBase  (cddOverlayNodeType)  refinesType class
│  │     ├─ cddDataField  (cddOverlayNodeType)  refinesType property
│  │     ├─ cddAgenticOperation  (cddOverlayNodeType)  refinesType operation
│  │     ├─ cddAgenticInstructions  (cddOverlayNodeType)  refinesType operation
│  │     ├─ cddMcpTool, cddSkill, cddCommand, cddRulesFile, cddHook  (cddOverlayNodeType)  refine nothing: derived from what the installer publishes, no tools
│  │     ├─ cddGeneratedModel, cddGeneratedAdapter, cddGeneratedRoutes, cddGeneratedClient,
│  │     │  cddGeneratedEdits, cddGeneratedViewState, cddGeneratedView  (cddOverlayNodeType)  isGenerated, no tools
│  │     ├─ cddHandWrittenAdapter  (cddOverlayNodeType)  refinesType class
│  │     ├─ cddHandWrittenClient  (cddOverlayNodeType)  refinesType class
│  │     ├─ cddHandWrittenView  (cddOverlayNodeType)  refinesType class, to become operation (build plan step 1)
│  │     │  │  links: wraps cddGeneratedView [0..1], uses cddGeneratedViewState [0..1],
│  │     │  │         shows cddGeneratedClient | cddHandWrittenClient [1], usedBy cddAppPage [1..*]
│  │     │  │  constraints: it has a wraps or a uses, exactly one of the two; …
│  │     │  │  found "{module}/web/{app}/{object}-view.tsx"  (proposed)
│  │     │  ├─ runBy → PatternNode
│  │     │  ├─ template
│  │     │  │  └─ cdd_hand_written_view.tsx  (cddOverlayTemplate)  templates/  (proposed)
│  │     │  ├─ rules → views-start-from-the-generated-view, edits-go-through-operations
│  │     │  └─ tools  (proposed)
│  │     │     ├─ cdd-hand-written-view.show  (cddOverlayNodeTool)  madeBy → SchemaNodeTools
│  │     │     ├─ cdd-hand-written-view.rename  (cddOverlayNodeTool)
│  │     │     ├─ cdd-hand-written-view.move_to  (cddOverlayNodeTool)
│  │     │     ├─ cdd-hand-written-view.remove  (cddOverlayNodeTool)
│  │     │     ├─ cdd-hand-written-view.link  (cddOverlayNodeTool)
│  │     │     └─ cdd-hand-written-view.set_wraps / set_uses / set_shows  (cddOverlayNodeTool)
│  │     │        └─ editedThrough → CddHandWrittenViewEdits  (cddOverlayGeneratedEdits)  only where an app edits views
│  │     ├─ cddBaseComponent  (cddOverlayNodeType)  refinesType class
│  │     ├─ cddApp  (cddOverlayNodeType)  refinesType module
│  │     ├─ cddAppRoot  (cddOverlayNodeType)  refinesType class
│  │     ├─ cddAppPage  (cddOverlayNodeType)  refinesType operation
│  │     ├─ cddAppServer  (cddOverlayNodeType)  refinesType operation
│  │     ├─ cddAnnotation  (cddOverlayNodeType)  refinesType annotation
│  │     └─ cddInstaller  (cddOverlayNodeType)  refinesType class
│  │
│  ├─ stories  (cddOverlaySchema)  practices/stories/model/schema.yaml
│  │  └─ nodeTypes
│  │     ├─ cddToolStory, cddSharedStory, cddDomainStory, cddHeavyStory,
│  │     │  cddClientStory, cddServerStory  (cddOverlayNodeType)  refinesType stories.story
│  │     └─ cddSharedScenario, cddPythonScenario, cddTierScenario  (cddOverlayNodeType)  refinesType stories.scenario
│  │
│  └─ ux  (cddOverlaySchema)  practices/ux/model/schema.yaml
│     └─ nodeTypes
│        ├─ cddAppScreen  (cddOverlayNodeType)  refinesType ux.screen
│        ├─ cddViewRegion  (cddOverlayNodeType)  refinesType ux.region
│        ├─ cddFieldControl, cddOperationControl  (cddOverlayNodeType)  refinesType ux.control
│        └─ cddOperationInteraction  (cddOverlayNodeType)  refinesType ux.interaction
│
└─ rules
   ├─ practices/clean_engineering/rules/tool_rules.py
   │  ├─ ReportProgressOnLongCalls  (cddOverlayRule)  slug report-progress-on-long-calls  baseClass → PracticeGraphRule
   │  ├─ OneClassPerObject  (cddOverlayRule)  slug one-class-per-object
   │  ├─ DomainLivesInPython  (cddOverlayRule)  slug domain-lives-in-python
   │  ├─ ToolStaysThin  (cddOverlayRule)  slug tool-stays-thin
   │  ├─ ViewsStartFromTheGeneratedView  (cddOverlayRule)  slug views-start-from-the-generated-view  judges → cddApp, cddHandWrittenView
   │  ├─ StateLivesBehindTheTool  (cddOverlayRule)  slug state-lives-behind-the-tool
   │  ├─ EditsGoThroughOperations  (cddOverlayRule)  slug edits-go-through-operations  judges → cddGeneratedView, cddHandWrittenView
   │  ├─ CallsAnswerInTenSeconds  (cddOverlayRule)  slug calls-answer-in-ten-seconds
   │  └─ FailLoudOnMcp  (cddOverlayRule)  slug fail-loud-on-mcp
   └─ practices/stories/rules/__init__.py
      ├─ TestTheAdapterAgainstRealCdd  (cddOverlayRule)  slug test-the-adapter-against-real-cdd
      └─ ActOnAThrowawayProject  (cddOverlayRule)  slug act-on-a-throwaway-project
```

The machinery, a second root: harness code written once, the same for every overlay, joined to the overlay by links.

```
machinery
├─ PatternNode  (cddPatternNode)  harness/graph/pattern_node.py  (proposed)
│  ├─ goesThrough → PatternedFiles
│  └─ subclassedBy  none in cdd_tool
├─ PatternedFiles  (cddPatternedFiles)  harness/graph/patterned_files.py  (proposed)
│  └─ fills → cdd_hand_written_view.tsx
├─ SchemaNodeTools  (cddSchemaNodeTools)  harness/graph/schema_node_tools.py  (proposed)
│  └─ reads → clean_engineering, stories, ux
├─ TemplatedMcpInstallation  (cddTemplatedMcpInstallation)  harness/mcp  (proposed)  baseClass → McpInstallation
│  └─ uses → SchemaNodeTools
└─ ProjectToolsets  (cddProjectToolsets)  harness/mcp/mcp_server.py  exists; enrolling overlay node tools is proposed
   └─ uses → SchemaNodeTools
```

## In numbers

- 42 node types in three schemas: 28 on Clean Engineering, 9 on Stories, 5 on UX.
- 12 get no tools: the 7 generated types, which the installer writes, and the 5 published types (`cddMcpTool`,
  `cddSkill`, `cddCommand`, `cddRulesFile`, `cddHook`), derived from what it publishes.
- 30 get node tools from the schema once the machinery is built.
- 11 rules: 9 on Clean Engineering, 2 on Stories.
