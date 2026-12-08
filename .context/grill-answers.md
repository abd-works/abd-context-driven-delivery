# Grill Answers

### Graph-fixes increment: complete graph-first architecture

The new increment makes the knowledge graph the one source: every change to it is one delta, previewed, recorded and saved into a split saved graph (record-every-change-to-the-graph.md), and every view reads its links from the graph's edges (consistent-linked-model-rendering-across-formats.md). Increment 4, Draw Linked Models On The Canvas, moved to the bottom of .context/thin-slice.md (main 87ee9c5e0); its diagram-artboard stories stay there. Placement of new stories is settled by drafting and reviewing the increment file, not by asking.

### Increment 3: generated base UI code is parts

The installer (harness/installation TypeScriptViews) generates each data field and each operation control of a node as its own component, so a UI's hand-written view places only the parts it needs; today's whole-section {Object}ViewGenerated stays as one composition of those parts. Node events and typed facts and edges were not chosen (2026-12-08).

### Increment 3: base edits through a generated base client

ModelNode (harness/graph/model_node.py) is annotated so the installer writes ModelNodeClientGenerated with the base edits (rename, change a field, delete, move before, add under); every practice node's client extends it as the Python classes do (Story : CodeHeld : ModelNode), and the base edit controls are generated once.

### Increment 3: a UI's events call the domain operation only

Selecting or dragging a node calls only the domain operation through its generated client (Session.select, node.moveBefore, parent.addUnder); the page keeps nothing and every pane reads again on Session.after (cdd_architecture view-state-lives-in-the-domain).

### Increment 3: generated base UI code goes in ui/base/

A practice's generated base UI code is written to its ui/base/ folder (the person, 2026-12-08: "actually ui/base"), shared by every UI folder beside it (ui/story_editor, ui/story_explorer, ui/knowledge_graph, ui/content_viewer), so each UI's kept views import from one place under ui/.

