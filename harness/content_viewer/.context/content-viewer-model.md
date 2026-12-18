---
fidelity: [model]
artifact: [ce-domain-model]
format: md
---

# harness/content_viewer

**Sources / context:** `.context/main-sketch.md` (content_viewer, session/files), `.context/story-map.md` (Read Files In Content Viewer), `story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/open_links_in_place_in_content_viewer_story.test.md`

**Module:** `harness/content_viewer`

The Content Viewer as a pane of its own, built in the master app, `panel/apps/guidance_panel/content-viewer`. Its views are written by hand and kept; each reads its object through that object's generated client and keeps no state of its own: the files open are its Pane's open nodes, the callouts are the graph's edges, and what it shows is filtered by the guidance panel and the Graph.

- **Purpose:** read any file the session works with beside the nodes of the knowledge graph it holds, and move from a line to any node it is linked to.
- **Seam (terms):** ContentViewerApp, ContentViewerView, NodeCalloutView
- **Dependencies (one-way):** harness/panes, harness/graph, space/session, space/session/files, space/session/comments

---

## Content Viewer Pane

### **ContentViewerApp** <<application>>

The *ContentViewerApp* is the Content Viewer's composition root: its server and entry page. The ContentViewerApp makes the *CddConnection*, builds the generated clients of the FileManager, the Session, the Graph and its Pane, and mounts the *ContentViewerView* in its pane. It keeps no state of any object.

+ ContentViewerApp(connection: CddConnection)
------
+ << composition >> view: ContentViewerView

### **ContentViewerView**

The *ContentViewerView* shows the nodes chosen in any pane, one below another in the order they were chosen: each one's file, its rules, and its own lines of that file, with the whole file a press away. A file chosen shows whole. The ContentViewerView asks the *FileManagerClientGenerated* for each file as the graph gives it (*FileGeneratedFromGraph*), and draws it with the views the Files app has today: the source view with its folds and change bars, and the rendered page.

The ContentViewerView follows the other panes through its *Pane*: on the Session's change it asks the Pane to follow, then draws the Pane's open nodes. As the parent, a node a person selects in a file, or a callout followed, goes to the Pane's select, which puts it on the Session for the other panes. It keeps none of the page store it replaces (reads, linked, moreFiles, collapsedFiles, openAnchor, graph.selected).

- **Showing Files.** The ContentViewerView draws each open node's file, with its callouts, its violations while the Graph shows rules, and its comments.
- **Following and Driving.** The ContentViewerView follows the parent through its Pane, and as the parent selects through it.

+ ContentViewerView(pane: PaneClientGenerated, files: FileManagerClientGenerated, comments: CommentsClientGenerated)
------

// Showing Files
+ << association >> files: FileManagerClientGenerated
+ << association >> comments: CommentsClientGenerated
+ << composition >> callouts: list[NodeCalloutView]
+ << composition >> nodeComments: NodeCommentsView

// Following and Driving
+ << association >> pane: PaneClientGenerated
+ follow(): void
	-> [Pane](../../panes/.context/panes-model.md#pane).follow
+ select(path: SelectionPath): void
	-> [Pane](../../panes/.context/panes-model.md#pane).select

### **NodeCalloutView**

The *NodeCalloutView* draws one *NodeCallout* the same way whatever its edge: the edge's kind and the node's name as its label, the node's lines opened in place under the line, and what is missing said in place. It replaces the callout kinds the browser hard-codes today (section, call, class, example, missing). Following it selects the callout's path through the ContentViewerView.

+ NodeCalloutView(callout: NodeCallout)
------
+ callout: NodeCallout
+ isOpen: boolean
	// how it is drawn, never what is selected: the node it reaches opens as a selection when followed
