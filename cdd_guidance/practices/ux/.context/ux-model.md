# cdd_guidance/practices/ux

*Ux* is the practice: information architecture, mockups, and front-end code. *UxReading* is its part in the knowledge graph: it names the node types a UX map is made of and checks its screen rules on them. The whole model of this module, internals included, is `cdd_guidance/practices/ux/model/.context/ux-model.md`; that document is canonical, and this section shows only the classes other modules use.

- **Purpose:** Keep screens, navigation, and interactions in one hierarchy that the diagram, the mockup, and the front-end code all follow.
- **Seam (terms):** Ux, UxReading, NoJavascriptPractice, UxOutsideSession
- **Dependencies (one-way):** harness/annotations, harness/agent_tools, harness/guidance, harness/graph, harness/installation, harness/design_canvas, cdd_guidance/practices/stories

## Ux : PracticeGuidance

The UX practice: information architecture, mockup, and front-end code.

+ Ux(fidelity: str = 'ia', format: str | None = None)
------
+ reading_type: type
	// UxReading
----
+ ensure_javascript(practice: str, source_format: str, content: Any): dict
+ javascript_practice(key: str): PracticeGuidance
	// the session's own Stories or Clean Engineering, at the fidelity and format it works at there
---<<raises>>--> UxOutsideSession
---<<raises>>--> NoJavascriptPractice
---<<reads the graph with>>--> UxReading
---<<registers with>>--> UxNode

## UxReading : PracticeReading

The UX practice's node types and its screen rules; a working-copy load reads no UX files yet.

------
+ node_types: tuple[str, ...]
----

## NoJavascriptPractice : ValueError

ensure_javascript was asked for JavaScript from a practice that does not write the JavaScript a mockup imports.

------
----

## UxOutsideSession : ValueError

ensure_javascript was asked of a Ux that works in no session, so it has no Stories or Clean Engineering of its own to render the JavaScript through.

------
----

---

## UX Mockup Pane (Increment 3)

The design canvas joins the panes by parent and child sync, as any pane does (`.context/main-sketch.md`, ux). The canvas answers two calls, show a node and the node shown, and holds no selection of its own; its own hash and localStorage navigation goes.

### **UxMockupApp** <<application>>

The *UxMockupApp* is the UX Mockup pane's composition root. It makes the *CddConnection*, builds the generated clients of its Pane, the Session and the Graph, and mounts the *UxMockupView* in its pane. The canvas is a claude.ai artifact served apart from the cdd server: the pane frames it when it can, and otherwise opens it as its own window and syncs with it the same way.

+ UxMockupApp(connection: CddConnection)
------
+ << composition >> view: UxMockupView

### **UxMockupView**

The *UxMockupView* translates in both directions between the panes' sync and the canvas. In: on the Session's change it asks its Pane to follow, finds the screen that shows the followed node by the UX graph's shown on, shows and shows steps edges, and tells the canvas to show that screen at that scenario and step. Out: a screen a person opens or a step they play on the canvas is the node it shows, which the UxMockupView selects through its Pane.

- **Following the Parent.** The UxMockupView moves the canvas to the screen of the node its Pane follows.
- **Driving the Panes.** The UxMockupView selects the node a canvas screen shows.

+ UxMockupView(pane: PaneClientGenerated, canvas: DesignCanvasSync)
------

// Following the Parent
+ << association >> pane: PaneClientGenerated
+ follow(): void
	-> [Pane](../../../../harness/panes/.context/panes-model.md#pane).follow
	-> [DesignCanvasSync](#designcanvassync).showNode

// Driving the Panes
+ << association >> canvas: DesignCanvasSync
+ select(path: SelectionPath): void
	-> [Pane](../../../../harness/panes/.context/panes-model.md#pane).select

### **DesignCanvasSync**

The *DesignCanvasSync* is the sync the rendered canvas carries: the two calls it answers, show a node and the node shown. Better than a frame around the canvas, the canvas's render writes it into the canvas, so the canvas joins the panes with no pane around it; either way the canvas keeps no selection of its own.

+ DesignCanvasSync(canvas: Window)
------
+ showNode(path: SelectionPath): void
	// moves the canvas to the screen that shows the node, playing its scenario to its step
+ nodeShown(listener: (path: SelectionPath) => void): void
	// tells the listener the node a screen a person opened shows
