# Grill Answers

### Graph-fixes increment: complete graph-first architecture

The new increment makes the knowledge graph the one source: every change to it is one delta, previewed, recorded and saved into a split saved graph (record-every-change-to-the-graph.md), and every view reads its links from the graph's edges (consistent-linked-model-rendering-across-formats.md). Increment 4, Draw Linked Models On The Canvas, moved to the bottom of .context/thin-slice.md (main 87ee9c5e0); its diagram-artboard stories stay there. Placement of new stories is settled by drafting and reviewing the increment file, not by asking.

### Increment 3: generated base UI code is parts

The installer (harness/installation TypeScriptViews) generates each data field and each operation control of a node as its own component, so a UI's hand-written view places only the parts it needs; today's whole-section {Object}ViewGenerated stays as one composition of those parts. Node events and typed facts and edges were not chosen (2026-12-08).

### Increment 3: base edits through a generated base client

ModelNode (harness/graph/model_node.py) is annotated so the installer writes ModelNodeClientGenerated with the base edits (rename, change a field, delete, move before, add under); every practice node's client extends it as the Python classes do (Story : CodeHeld : ModelNode), and the base edit controls are generated once.

### Increment 3: a UI's events call the domain operation only

Selecting or dragging a node calls only the domain operation through its generated client (Session.select, node.moveBefore, parent.addUnder); the page keeps nothing and every pane reads again on Session.after (cdd_architecture view-state-lives-in-the-domain).

### Increment 3: generated client and base UI code go in the practice's client/

A practice's generated client and base UI parts are written directly to its client/ folder, a peer of its domain (model/), with each app a folder inside it (client/story_editor, client/story_explorer, client/knowledge_graph, client/content_viewer); no ui/ and no base/ folder (the person, 2026-12-08: "like 2 but we don't need a ui folder, add other apps to client").

### Increment 3: the graph filter and show rules live on the session's Graph

Graph.filter (node types, relationships, overlays, today FilterSelection in the browser) and Graph.show_rules are one per session, set through the Graph's generated client, so every pane and the agent read the same. Show rules only says whether violations are drawn; RulesCollection and Rule.turn_on still choose which rules count. The practices stay on the GuidanceSelection.

### Increment 3: open nodes live on the Pane

Pane.open_nodes with open and close operations: each pane remembers its own expansion across reloads, and a parent's selection still opens the path to the selected node in the panes that follow it. Pane is on the graph-fixes branch (harness/panes), not yet on main.

### Increment 3: the Knowledge Graph draws each node's generated whole view

The Knowledge Graph Explorer draws each node with the generated whole view at the root of its practice's client/ (StoryViewGenerated from stories/client/), else ModelNodeViewGenerated; there are no hand-kept practice graph views and no client/knowledge_graph folders (the person, 2026-12-08). How the explorer finds a node type's view is still open, marked ? in the sketch.

### Increment 3: Session.selection is the parent's node and the path to it

Session.selection holds the node a person is on and the path taken to reach it: practice -> node -> edge -> node, the edge crossing practices or not. Only the parent pane sets it; it does not matter which pane clicked. A pane with sync off ignores it; a synced pane, another pane the parent, selects the node of its own practice on the path and opens it with all its children, and with filter to parent on shows only that node (the person, 2026-12-08).

### Increment 3: a following pane takes the deepest node of its practice, else clears

When several nodes on the parent's selection path are of a synced pane's practice, the pane follows the deepest, the last on the path. When none is, the pane selects nothing and closes every open node, so no connection is shown where none exists (the person, 2026-12-08).

### Increment 3: track changes in git, one commit per accepted pass

Git is the one record of change: when the person accepts a pass, it is committed once, its message ending with trailers that name the chats (Cdd-Chat), the CDD tools used (Cdd-Tool) and each context file's changed line ranges (Cdd-Change), built from the session log and git diff. An agent reads them with git log --format=%(trailers), and git revert undoes a pass whole. No per-change commits, since the viewer marks what is uncommitted; a hidden refs/cdd/changes ref is the fallback if one edit inside a pass must be reverted (the person, 2026-12-09).

### Increment 3: every action's pass is tracked, and corrections apart

A pass is one action's work. A multi-turn action's pass (sketch, iterate) is committed when the person accepts it; a single-turn action's (generate, render, satisfy, repair, document) when the next action starts, before it writes, so the viewer shows it until then. A correction ("don't do that, do this") commits the corrected pass as it was, then the fix as its own commit with Cdd-Correction (the person's words) and Cdd-Corrects (the corrected commit); every record names its action in Cdd-Action (the person, 2026-12-09).

### Increment 3: operations find what their object holds

A second pass took out information handed to operations that the domain already holds: Pane.follow reads the Session's selection itself; Pane.select decides whether a selection goes to the Session (only the parent's does); Pane.trees applies the pane's open nodes, selection and filter to parent, so no view combines them; Session.commit_pass finds the pass's files, its action and the commit it corrects (the person, 2026-12-09).

### Increment 3: corrections are recorded in git only, as their own increment

corrections.log and the git trailers were two records of the same thing; git is kept. A correction's fix is its own commit with Cdd-Correction (the person's words, passed in since nothing else holds them) and Cdd-Corrects (the corrected commit). corrections.log goes, and the learning-from-corrections rule keeps only its fix-at-the-source half. Track Changes becomes a separate increment, Track Changes In Git, when the thin slice is planned (the person, 2026-12-09).

### Increment 3: the Content Viewer is a refactor onto graph edges, the Pane and the panel

The Content Viewer works; the refactor replaces its three callout paths (SessionFile.callouts for markdown links, .steps for story test steps, .reaches via LinesReached for invokes and dependsOn) with one NodeCallout per graph edge of any kind in or across practices, filtered by Graph.filter. Its page state (files-state.ts reads, linked, moreFiles, collapsedFiles, openAnchor, graph.selected) moves to the Pane, Graph.show_rules and the Session's selection, so it follows the guidance panel and the other windows like every pane (the person, 2026-12-09).

### Increment 3: SessionFile is renamed FileGeneratedFromGraph

SessionFile (space/session/files/session_file.py) becomes FileGeneratedFromGraph: the file as the session's knowledge graph gives it, with its nodes' folds, edges and violations. Renamed with every caller, its tool and its generated SessionFileData in one pass, with no alias (the person, 2026-12-09).

### Increment 3: comments are their own module, typed by what they attach to

space/session/comments/ takes FileComments out of space/session/files as Comments (tools comments.*). The abstract Comment (text, state, sending to a chat) has three subtypes: LinesComment (today's FileComment, for files no practice reads), a new NodeComment on a graph node or edge found by its SelectionPath, and SubjectComment (violations, tickets). Any pane draws them through NodeCommentsView; whether CanvasComment shares the node lookup is open (the person, 2026-12-09).

### Increment 3: the Story Editor and Story Explorer are refactors that drop their page models

The Story UI (cdd_guidance/practices/stories/app) moves to stories/client/story_editor and drops StoryMapClient (a subclass of StoryMapClientGenerated), the *OnPage node model, StoryMapApi and its useState/localStorage view state, drawing use{Object} and Pane state instead; a card clicked selects through the Pane instead of sending the chat open_file. The Story Explorer leaves the canvas's explorer.dc.html as a pane reading the live graph, its hash/localStorage sync replaced by Session.selection and its class cards moved to the Class Explorer (the person, 2026-12-09).

### Increment 3: increments, scenarios, edits shown, and the UX Mockup pane

Increments are a second view down the increment tree, not a toggle. Whether scenarios show is the guidance panel's stage filter (Specification). shownEdits goes: once saving is fixed, an edit answers fast enough. The Story Explorer is its own pane, linked to the UX by parent and child sync. A UX Mockup pane frames the design canvas and translates sync to the canvas's JavaScript and back; better still, the generated canvas carries that sync itself. If the canvas can't be housed, it may need its own window (the person, 2026-12-09).

### Increment 3: a generic node editor in the Knowledge Graph

The Knowledge Graph gains a generic node editor: for any node, add the children and set the properties its practice's model/schema.yaml allows (NodeSchema), through ModelNode.add_child and set_property, which carry out the practice's own type-safe operations and refuse anything else. Every UI edit — Knowledge Graph, Story Editor, Story Explorer — uses these node operations, never a file write. This waits for the saving fixes and the JSON refactor of how the graph is written through MCP tools (the person, 2026-12-09).

### Increment 3: Add Child To sits on the node hierarchy

Structural edits (Add Child To, with the child types the node's schema allows; rename; remove) sit on each entry of the node hierarchy (NodeGraphView, and the Story Editor's and Story Explorer's hierarchies). The detail view, NodeEditorView, holds only the node's allowed properties (the person, 2026-12-09).

