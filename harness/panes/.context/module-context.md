# harness/panes
A *Pane* is one UI shown under the guidance panel: the Story Editor, the Story Explorer, the Knowledge Graph Explorer, the File Explorer, the Content Viewer, the Class Explorer or the UX Mockup. It holds what the person has open and selected in it, whether it follows the parent, and whether it filters to the parent's node. The *PaneLayout* is which panes are on, in what order, and which one is the parent.

When the parent's selection changes, each synced pane follows it: it selects the deepest node of its own practice on the session's selection path, or the node itself when the pane shows every practice, and opens it; a pane with no node of its practice on the path selects nothing.

- **Purpose:** keep each pane's open and selected nodes and its sync on the domain, so every pane, a reloaded pane and the agent see the same state, and drive every child pane from the parent.
- **Seam (terms):** Pane, PaneLayout, the `pane` toolset
- **Dependencies (one-way):** harness/graph (the trees a pane shows), space/session (the session's selection)

Sources / context: the Increment 3 sketch, `.context/main-sketch.md` (panes), and the stories Drive Child Windows From A Parent and Arrange Panes in `.context/story-map.md`.

## Constraint

A pane view reads and changes its state only through its Pane's generated client (`select`, `open_node`, `close_node`, `follow`, `trees`); nothing a pane shows is kept in the page or in localStorage. Only the parent's selection is put on the session.
