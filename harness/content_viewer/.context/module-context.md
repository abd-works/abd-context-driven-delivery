# harness/content_viewer
The *Content Viewer* is the pane that shows the files of the nodes open in it, the selected node's file first, scrolled to the node's lines. Each node written on a file's lines carries one *NodeCallout* for each of its edges, of any kind and any practice, and following one opens the other node's lines in place under the line, or selects it for every pane.

The viewer keeps no state of its own: the files open are its *Pane*'s open nodes, what it shows is filtered by the guidance panel's selection and the graph's filter and show rules, and a node followed or selected goes to the Pane, which puts it on the session for the other panes.

- **Purpose:** read any file the session works with beside the nodes of the knowledge graph it holds, and move from a line to any node it is linked to.
- **Seam (terms):** ContentViewerApp, ContentViewerView, NodeCalloutView
- **Dependencies (one-way):** harness/panes, harness/graph, space/session, space/session/files, space/session/comments

Sources / context: the Increment 3 sketch, `.context/main-sketch.md` (content_viewer), and the stories Read Files In Content Viewer in `.context/story-map.md`. Taken out of `harness/files_app/app`, where the Content Viewer is part of the Files app today.

## Constraint

Navigate only along the graph's edges, through *NodeCallout*; a callout kind of the viewer's own (a call, a class, a section, an example) is the navigation this module replaces. Keep no selection, open file or fold in the page: each is a field of the Pane or the Graph, read through its generated client.
