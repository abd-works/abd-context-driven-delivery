# harness/panes

The panes of the GuidancePage: every CDD UI is a pane under the guidance panel and a folder of the one master app (`panel/apps/guidance_panel`), and the person chooses which are on, lays them out, and names the parent the others follow (`.context/story-map.md`, (E) Arrange Panes and (E) Drive Child Windows From A Parent). It replaces the window hub of `harness/windows`: a pane is not a window and passes no messages; the Session's version is the one notice the page follows. Views: `space/guidance_panel/.context/guidance-panel-model.md`, PaneTogglesView, PanesView and PaneView.

- **Purpose:** keep, for a project, which panes are on, their order and widths, which are stacked, which is the parent and which follow it.
- **Seam (terms):** PaneLayout, Pane.
- **Dependencies (one-way):** space/session (each change tells the Session), space/session/practices (the practices each pane shows).

## PaneLayout

The panes of one project, in their order from left to right, and the one that is the parent. It is kept for the repository under `~/.cdd`, beside which session each chat has open, and never in the checkout, so the page opens as the person left it whichever session's checkout it shows. It tells the open Session at every change, so every page waiting on the Session's version draws the new layout.

- **Laying Out the Panes.** The PaneLayout holds every pane in order; a pane moved, resized or stacked changes its place in it.
- **Turning On Their Practice.** Turning a pane on turns on the practice it shows: the Story UI and the Story Explorer turn Stories on; a pane that shows every practice turns none on.
- **Driving From the Parent.** At most one pane is the parent; Sync all makes every pane on follow it.

+ PaneLayout(project: Path, session: Session)
------
+ << composition >> panes: list[Pane]
+ << association >> session: Session
+ parent: str
	// the kind of the parent pane, empty when none
+ chooses_one_format: bool
----
+ load(project: Path, session: Session): PaneLayout
	// a project with no layout yet opens every pane the master app has, side by side, in equal shares
+ sync_all(): PaneLayout
	// an MCP tool, pane-layout.sync_all
+ changed(): None
	-> Session.changed
+ show(): PaneLayout
	// an MCP tool, pane-layout.show: the layout as it is kept
+ width_of(pane: Pane): float
---<<tells>>--> Session
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## Pane

One UI as a pane of the page: its kind, its title, whether the master app has its UI yet, whether it is on and how, its share of the row, the pane it is stacked on, and whether it is the parent or follows it. The master app (`panel/apps/guidance_panel`) keeps each UI in a folder named by its pane's kind.

- **Showing the Pane.** A pane is on or off, by hand or by the practices it shows. A pane whose UI is not in the master app yet stays off, and turning it on is refused.
- **Placing the Pane.** A pane sits before or after another, takes a share of the row, or is stacked on another pane's place.
- **Keeping Its Nodes Open.** A pane keeps the nodes open and selected in it, so a reloaded pane and the agent see them as the person left them (Increment 3).
- **Following the Parent.** A pane is the parent, or follows it while synced: the parent puts the node a person selects on the Session, and a synced pane selects and opens the deepest node of its own practice on the Session's selection path.

+ Pane(layout: PaneLayout, kind: str)
------
+ << association >> layout: PaneLayout
+ kind: str
	// kanban, story-ui, file-explorer, content-viewer, knowledge-graph, story-explorer or mockup (the design canvas's screens)
+ title: str
+ is_in_app: bool
	// whether the master app has its UI yet
+ practices: list[str]
	// empty for a pane that shows every practice: the board, the File Explorer, the Content Viewer, the Knowledge Graph app

// Showing the Pane
+ is_on: bool
+ is_on_by_hand: bool
+ turn_on(is_on: bool): Pane
	// an MCP tool, pane.turn_on; turning on a pane that shows a practice enables that practice and turns it on
	-> PracticeSessionOutput.enable

// Placing the Pane
+ width: float
	// its share of the row, from 0 to 1; the shares of the panes on add up to 1
+ stacked_on: str
+ move_before(other: str): Pane
	// an MCP tool, pane.move_before; an empty other puts it last
+ resize(width: float): Pane
	// an MCP tool, pane.resize; the pane after it takes or gives the difference, and no pane is narrower than a tenth
+ stack_on(other: str): Pane
	// an MCP tool, pane.stack_on; an empty other puts it back beside the others

// Following the Parent
+ is_parent: bool
+ is_synced: bool
+ make_parent(is_parent: bool): Pane
	// an MCP tool, pane.make_parent; the pane that was the parent becomes a child, and false leaves no parent; a pane turned off is no parent until it is on again; the windows hub of every checkout of the repository follows it (Windows.lead), so a window of this pane's kind drives the others, after a cdd server restart too
+ sync(is_synced: bool): Pane
	// an MCP tool, pane.sync
+ filters_to_parent: bool
	// whether a synced pane shows only the node it follows, opened with all its children
+ filter_to_parent(is_on: bool): Pane
	// an MCP tool, pane.filter_to_parent
+ select(path: SelectionPath): Pane
	// an MCP tool, pane.select; the parent puts the path on the Session, any other pane keeps it as its own selection
	-> [Session](../../../space/session/.context/session-model.md#session).select
+ follow(): Pane
	// an MCP tool, pane.follow, called on Session.after; not synced: changes nothing; the parent never follows
	// synced: selects and opens, with all its children, the deepest node of its practice on the Session's selection path; a pane of every practice takes the selected node itself; with none of its practice on the path it selects nothing and closes every open node
	-> [SelectionPath](../../../space/session/.context/session-model.md#selectionpath).nodes_of_practice

// Keeping Its Nodes Open
+ open_nodes: list[SelectionPath]
+ selected: SelectionPath | None
+ open_node(path: SelectionPath): Pane
	// an MCP tool, pane.open_node
+ close_node(path: SelectionPath): Pane
	// an MCP tool, pane.close_node
+ trees(): list[NodeTree]
	// an MCP tool, pane.trees: the Graph's trees as this pane shows them, opened by open_nodes, selected, and narrowed to the selected node while filters_to_parent; every pane view draws these
	-> [Graph](../../../harness/graph/.context/graph-model.md#graph).trees
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter
