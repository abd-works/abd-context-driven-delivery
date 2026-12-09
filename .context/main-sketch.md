# main — sketch

**Increment 3: Graph And Model Shaped UI Components** (`.context/thin-slice.md`), modelled on Increment 1's guidance panel model (`space/guidance_panel/.context/guidance-panel-model.md`). Pattern overlay: cdd_architecture (views mirror the domain, one client per object, views are kept source).

**Scope (confirmed 2026-12-08):**
- The Knowledge Graph Explorer is the base explorer: it handles every node the same way, and each practice gives, through a view of its own for each node kind, the node's icon, its core facts and the edges that matter most in the graph.
- The File Explorer gathers the files and folders of the graph's nodes and lays them out like an ordinary file explorer, with little specific to a practice.
- The Content Viewer, its own module apart from the File Explorer's, hands what is specific to a practice to the node's own view.
- A practice explorer is bespoke: each node kind has one view for each UI it appears in, such as the Story Explorer's and the Story Editor's (Story UI) view of a story.
- The class boxes the story explorer draws move to a class explorer; the UX mockup stays the design canvas, and its views move a person between the canvas and the other panes.
- Views are written by hand and kept, in the practice's `client/` folder, a peer of its domain (`model/`): the generated client and base UI parts directly in `client/`, and each app a folder, `client/{app}/`, with that UI's app and its view of each node. Generated: each node's typed client, the graphs, and the base UI code every app shares (events, fields, a control for each node tool), from the TypeScript generators extended for it.
- Every explorer joins the guidance panel the same way: it shows only what the session's guidance selection lets through, follows the parent pane's selection through the Session while synced, narrows its nodes to those linked to the parent's selected node, shows its failures under the panel, and takes comments on any node or edge.
- **No view models (the person, 2026-12-08):** a view holds its domain object's generated client and nothing else; no view model stands between them. Each app still has its composition root, its one `<<application>>` class (the person: "there still needs to be the master applications that wire everything together"): it makes the connection, builds the clients, mounts the views in its pane and follows the Session's version, and keeps no state of any object. Everything a page would keep — what is shown, toggled, opened or selected — is the domain's: when the domain lacks it, it is added to the Python object, such as show rules as a toggle on the Graph.
- **Placement (the person, 2026-12-08):** one overarching panel page and app at the top, in `harness/guidance_panel/` since it spans more than `space/`; every other component sits in the module of the domain it shows, as cdd_architecture says — the session and its sub-domains (branch, repo) in `space/`, the fidelities and filters in `space/session/practices/`, the rules in `harness/guidance/`, the graph in `harness/graph/`. No module gathers the shared part; each explorer's view is handed the clients of the domain objects it uses, and the rule each one follows is decided in that object's Python.

## clean engineering:

### harness/guidance_panel/

```
// the one overarching panel page and app: it spans more than space (the guidance, the graph, the panes, the tools and the practices' apps), so it belongs in harness (the person, 2026-12-08); moves from space/guidance_panel
// composes the views of every module below, owns none of their work; no view model — each view is handed its object's client
// dep -> harness/guidance, harness/panes, harness/graph, harness/files_app
// ? harness imports nothing from space, tools or cdd_guidance (AGENTS.md): the session, repo, practices, comments and failure views, and the practices' panes, register with the panel instead, as space/session registers with SESSION_OPENING.open_with
```

##### GuidancePanelApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients of the panel's objects and of each pane's, mounts GuidancePageView, follows Session.after
// keeps no state of any object: a view reads its object through its client
```

##### GuidancePageView

```
// the page: the panel across the top, PanesView below; follows Session.after and tells every view to read its object again
```

##### GuidancePanelView

```
// draws one view of each object at the top of the panel, each given that object's client: SessionsView, SessionView, RepoView, GuidanceSelectionView, PaneTogglesView, FailureView …
// GuidancePanel (the view model) goes
```

### space/

#### session/

```
// Python: Sessions, Session — the open session, its branch and worktree, its version and its selection
// app/: their views
// dep -> space/repo, space/session/practices
```

##### SessionClientGenerated : Session

```
// existing: name, branch, worktree, version; after, handoffSession
// the session linking every pane follows: the version it reads again on, the selection the parent made
selection                                 // SelectionPath: the node selected and the path taken to it (the person, 2026-12-08)
select path
   // called by Pane.select when the pane is the parent; it does not matter which pane clicked, only what the parent's selected node is
   // moves the version, so every pane reads again on Session.after
// ? replaces the panel model's selection: string[] and select(node_ids)
```

##### SelectionPath

```
// ? new value: the node a person is on and the path taken to reach it, from a practice
// practice -> node -> edge -> node, as in stories -> Add Book To Cart -> realized by -> Cart
// or practice -> node -> cross-practice edge -> node, as in stories -> Add Book To Cart -> shown on -> Cart screen (ux)
steps                                     // the practice, then each node and the edge taken to the next
node                                      // the last node: the one selected
nodes of practice                         // the nodes on the path that are of one practice
```

##### SessionsView

```
// existing: switch, create, Active session only, + Ticket
```

##### SessionView

```
// existing: session · branch · worktree, Hand off
```

##### SessionSelectionView

```
// ? — the part of a pane's view that says the node a person selected, and its path, to its Pane (PaneClientGenerated.select)
// composed into each explorer's view, not a base it extends; whether that moves the other panes is decided on the Pane, in Python
```

#### repo/

```
// Python: Repos, Repo — the repository the session works on and its git work
// stories: Commit Work, Push Work, Push Session To Main, Pull Latest
// Track Changes (the person, 2026-12-09): git is the one record of change — one commit per pass, its message carrying the change record as trailers, so an agent can read it later and git revert undoes a pass whole
// a pass is one action's work: a generate, render, satisfy, repair or document run, or one sketch or iterate pass
// committed: a multi-turn action's pass (sketch, iterate) when the person accepts it; a single-turn action's pass (generate and the rest) when the next action starts, before it writes; a corrected pass before its correction is made
// corrections live in git only (the person, 2026-12-09): the fix's commit carries Cdd-Correction and Cdd-Corrects; corrections.log goes, and the learning-from-corrections rule keeps only its fix-at-the-source half
// a separate increment, Track Changes In Git, when the thin slice is planned (the person, 2026-12-09)
```

##### WorkingTree

```
// existing: commit, uncommitted, committed_text
? changed_ranges paths                    // each file's changed line ranges against the last commit (git diff --unified=0), as Cdd-Change: path:Lstart-Lend
commit paths message                      // existing; the message now ends with the ChangeRecord's trailers
```

##### ChangeRecord

```
// ? new value: what one accepted pass changed, written as trailers at the end of its commit message
action                                    // Cdd-Action: the action and guidance that made the pass, such as generate stories-scenarios; found in the session log, never passed in
chats                                     // Cdd-Chat: each chat whose tool calls the session log holds since the last commit
tools                                     // Cdd-Tool: each CDD tool those calls used, once each
changes                                   // Cdd-Change: each context file's changed line ranges
correction                                // Cdd-Correction: the person's words, on a pass that corrects another ("don't do that, do this"); passed in, since nothing else holds them — no corrections.log entry is written
corrects                                  // Cdd-Corrects: the commit of the pass it corrects, the pass committed just before it; never passed in
trailers                                  // the lines git reads back with git log --format=%(trailers)
// no per-change commits: the viewer and the File Explorer mark what is uncommitted, so a pass stays uncommitted until it is accepted
```

##### Session

```
// existing
? commit pass message correction          // builds the ChangeRecord and commits this pass's files with it; correction, when given, is the person's words
   // finds the pass's files itself, never handed them: the files its tool calls since the last commit wrote (SessionLog) and its node edits' files (ChangeLog)
   // only those files, so another chat's uncommitted work in a shared checkout stays out of the pass
   // ? edits the agent made with its own Edit or Write, not a CDD tool: the session log may not hold them
   // called by the review gate on acceptance (sketch, iterate), by every action before it writes (the pass before it), and by the agent when the person corrects a pass
   -> SessionLog                          // existing: every CDD tool call with its chat id; the calls since the last commit, and the files they wrote
   -> ChangeLog                           // existing: the node edits since the last commit, and their files
   -> WorkingTree.changed_ranges(those files)
   -> WorkingTree.commit(those files, message + record.trailers)
```

##### RepoClientGenerated : Repo

```
// existing in the panel model; gains commit, push, push to main, pull
```

##### RepoView

```
// the git buttons, shown only when the session works on a branch of its own
```

##### ReposView

```
// existing: the repositories; opens one on main
```

#### session/practices/

```
// Python: GuidanceSelection, StageSelection, PracticeSessionOutput, FidelitySessionOutput, FormatGroup — the common filter
// dep -> harness/guidance
```

##### GuidanceSelection

```
// existing Python; ? gains the decision whether a node passes the selection (its stage, practice, fidelity, format turned on)
// decided once in Python, so every pane and the agent agree
```

##### GuidanceSelectionView

```
// existing: the stages, practices, patterns, fidelities and formats, toggled once for every pane
```

##### StageSelectionView

```
// existing
```

##### PracticeSessionOutputView

```
// existing; turning a practice on turns on the panes that show it
```

##### FidelitySessionOutputView

```
// existing
```

##### FormatGroupView

```
// existing
```

#### session/files/

```
// Python: FileComments — comments on a file's lines
```

##### FileComments

```
// existing Python; ? gains a comment on a node or an edge, found by the node, not by its lines
```

##### NodeCommentsView

```
// add, edit, delete a comment on a node or an edge, send the comments to chat as a draft; composed into any explorer's node view
```

### harness/

#### guidance/

```
// Python: RulesCollection, Rule — the rules and violations part of the common filter
```

##### RulesCollectionView

```
// existing: the rules toggled, the violations counted
```

##### RuleView

```
// existing
```

#### panes/

```
// Python: PaneLayout, Pane — which panes are on, in what order, which is the parent and which follow it; the frame only
```

##### PanesView

```
// existing: lays out the panes, tells each that the Session changed
```

##### PaneView

```
// existing: one pane's title (Parent, sync, stack, move, off) and the app it houses
```

##### Pane

```
// existing model only, harness/panes/.context/panes-model.md (PaneLayout, Pane: turn_on, sync, make_parent); no Pane code yet, on main or graph-fixes
// gains the nodes open in its tree (the person, 2026-12-08): each pane remembers its own expansion across reloads
open_nodes                                // the nodes this pane's tree shows open
? open node
? close node
is_parent, is_synced                      // existing in the panes model: make_parent, sync
? filters_to_parent                       // whether a synced pane shows only the parent's selected node, expanded
? filter to parent on
// Following the parent (the person, 2026-12-08)
? select path                             // a person selected a node in this pane: the parent puts it on the Session (Session.select); any other pane keeps it as its own selected
? trees                                   // the Graph's trees as this pane shows them: opened by open_nodes, selected, narrowed to selected while filters_to_parent; every explorer draws these, never Graph.trees itself
   -> Graph.trees
? follow                                  // reads the Session's selection itself, through its layout's session, on Session.after
   // not synced: ignores it
   // the parent: sets it, never follows it (SessionSelectionView -> Session.select)
   // synced, another pane the parent: when the selected node, or a node on its path, is of this pane's practice, selects it and opens it with all its children
   //    when more than one node on the path is of this pane's practice: the deepest, the last on the path (the person, 2026-12-08)
   //    a pane of every practice (Knowledge Graph, File Explorer, Content Viewer) takes the selected node itself
   //    filters_to_parent on: shows only that node, opened with all its children
   //    no node on the path of its practice: selects nothing and closes every open node, so no link is shown where none exists (the person, 2026-12-08)
selected                                  // the node this pane shows selected
```

#### graph/

```
// Python: the session's knowledge graph, ModelNode — the base edits every practice node shares
// app/: the Knowledge Graph Explorer
// dep -> space/session, space/session/practices, harness/guidance
```

##### ModelNode

```
// existing Python: rename, change a field, delete, move before, add under
// gains @language_adapter, so the installer writes ModelNodeClientGenerated and its base views
```

##### ModelNodeClientGenerated : ModelNode

```
rename name
changeField field value
delete
moveBefore sibling
addUnder parent
   -> ModelNode's MCP tools               // one tool per base edit, so every node of every practice has them once
// every practice node's client extends it as the Python classes do: StoryClientGenerated : CodeHeldClientGenerated : ModelNodeClientGenerated
```

##### Graph

```
// existing Python: the session's knowledge graph
// gains what the explorers kept in the page (the person, 2026-12-08), one for the session, so every pane and the agent read the same
filter                                    // node types, relationships, overlays — today FilterSelection in the browser; the practices stay on the GuidanceSelection
set filter node_types relationships overlays
show_rules                                // whether panes draw violations on their nodes at all
toggle show rules
   -> RulesCollection                     // still chooses which rules count; show rules only says whether they are drawn
trees                                     // existing: the trees of every practice, filtered by filter and the GuidanceSelection
// the selected node stays on the Session (Session.select), not here
// each set or toggle moves the Session's version, so every pane reads again on Session.after
```

##### KnowledgeGraphApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients (the Graph, the Session, the GuidanceSelection), mounts KnowledgeGraphExplorerView in its pane
// existing: harness/graph/app (main.tsx, server.ts)
```

##### KnowledgeGraphExplorerView

```
// the base explorer pane, given its Pane's client and the Graph's: draws the Pane's trees (Pane.trees), which the Pane opens and selects
// each node drawn by its generated whole view, the one at the root of its practice's client/ (StoryViewGenerated from stories/client/), else ModelNodeViewGenerated (the person, 2026-12-08)
// the filter and show rules toggles call the Graph's operations: setFilter, toggleShowRules
```

##### NodeGraphView

```
node                                      // a ModelNodeClientGenerated
// one tree entry: draws the node's generated whole view inside it, and its children when the Pane has it open
// open/close -> PaneClientGenerated.openNode / closeNode
// select -> SessionClientGenerated.select, drag -> node.moveBefore, drop -> parent.addUnder: the domain operation only, nothing kept in the page; every pane reads again on Session.after
```

##### NodeGraphViews

```
// ? how the explorer finds a node's generated whole view by its node type: each practice registers its client/ views with the Knowledge Graph app, as practices register with the catalogues, so harness/graph imports nothing from cdd_guidance
```

#### installation/

```
// the TypeScript generators; read the Python classes' annotations
```

##### LanguageAdapters

```
write_all                                 // existing install place, for each recorded class:
   -> TypeScriptToolset.render            // its client, adapter and routes, to its practice's client/ (? today language-adapters/typescript)
   -> TypeScriptViews.render              // then its views, to its practice's client/
```

##### TypeScriptToolset

```
render                                    // existing: writes one annotated class's client, adapter and routes; no longer calls TypeScriptViews, its peer
```

##### TypeScriptViews

```
render                                    // existing: writes one object's views; called by LanguageAdapters after TypeScriptToolset, its peer
   -> fieldParts                          // new: one component per data field
   -> operationParts                      // new: one component per operation
   -> wholeView                           // existing {Object}ViewGenerated, now composed of those parts
   // writes a practice's node views to its client/, generated on every install, never edited
   // ModelNode's views are written once; a node's views are only the fields and operations its own class adds
```

##### {Object}{Field}FieldGenerated

```
client                                    // the {Object}ClientGenerated it reads through use{Object}
// editable where a domain operation changes the field (EditableField, saving through that operation), read-only elsewhere (ReadOnlyField), a source file as SourceField
```

##### {Object}{Operation}ControlGenerated

```
client
// one operation of the object as a button or a form (OperationForm), calling only that operation on the client
```

##### {Object}ViewGenerated

```
client
fields operations                          // existing overrides by name
   {Object}{Field}FieldGenerated           <-- one of each
   {Object}{Operation}ControlGenerated     <-- one of each
```

#### files_app/

```
// app/: the File Explorer pane
// dep -> harness/graph, space/session, space/session/practices
```

##### FileExplorerApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients, mounts FileExplorerView in its pane
// existing: harness/files_app/app (main.tsx, files-server.ts), without the Content Viewer
```

##### FileExplorerView

```
// given the client of the domain object that gathers the files and folders of the graph's nodes into one tree (? on the Graph, or the session's FileManager)
```


#### content_viewer/

```
// ? name — the Content Viewer pane, its own module, not part of the File Explorer's (the person, 2026-12-08)
// dep -> harness/graph, space/session, space/session/files
```

##### ContentViewerApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients (the FileManager, the Session), mounts ContentViewerView in its pane
// ? new app, taken out of harness/files_app/app
```

##### ContentViewerView

```
// given the FileManager's client: shows the file the Session's selection names; hands each node's part to that node's content view, else the plain source view
```

##### NodeContentViews

```
// the practices' content views by node kind
```

### tools/

#### error_display/

```
// Python: Failure, FailureFix — every pane's failures shown under the panel
```

##### FailureView

```
// existing in the panel model
```

### cdd_guidance/practices/

#### stories/

```
// Python domain (existing): StoryMap, Increment, Epic, Story, Scenario, Step, Example — each @agent_toolset, its node tools @agent_tool
// client/, a peer of the domain in model/ (the person, 2026-12-08): the generated client and base UI parts sit directly in client/, and each app is a folder, client/{app}/, holding that app and its view of each node, hand-written and kept
```

#### stories/client/

```
// the generated Stories client and base UI parts, written by the installer on every install, never edited; the apps' folders sit beside them
// StoryMap, Increment, Epic, Story, Scenario, Step, Example: each its {Object}ClientGenerated, use{Object}, one field component per data field, one control per node tool, and the whole {Object}ViewGenerated
// every app folder in client/ imports from here
```

#### stories/client/story_editor/

```
// the Story Editor (the Story UI): app/ and the node views; moves from stories/app
```

##### StoryEditorApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients (the StoryMap and its nodes, the Session), mounts StoryEditorView in its pane
// existing as the Story UI: cdd_guidance/practices/stories/app (main.tsx, story-map-page.ts, story-map-routes.ts)
```

##### StoryEditorView

```
// given the StoryMap's client: the story map and its increments
```

##### StoryEditorStoryView

```
// a story card on the map — likewise Epic, Increment
```

#### stories/client/story_explorer/

```
// the Story Explorer: app/ and the node views
```

##### StoryExplorerApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients (the StoryMap, the Session), mounts StoryExplorerView beside the live screen in its pane
// ? today the explorer is rendered into each design canvas version (ux model/claude_design/explorer.dc.html); as a pane it is an app of its own
```

##### StoryExplorerView

```
// given the StoryMap's client: the story hierarchy beside the live screen; draws no class boxes now
```

##### StoryExplorerStoryView

```
// a story in the story hierarchy — likewise Scenario, Step, Example
```

#### stories/client/content_viewer/

```
// the Stories nodes' views in the Content Viewer; the app is harness/content_viewer's
```

##### StoryContentView

```
// a story's part of the story map or of its scenarios file
```

#### clean_engineering/client/class_explorer/

```
// the Class Explorer: app/ and the node views
```

##### ClassExplorerApp <<application>>

```
// composition root: its server and entry page; makes the CddConnection, builds the generated clients (the Clean Engineering model's modules and classes, the Session), mounts ClassExplorerView in its pane
// new app
```

##### ClassExplorerView

```
// given the clients of the Clean Engineering model's modules and classes: the class boxes the story explorer drew
```

##### ClassBoxView

```
// one class as a box with its operations and properties
```

#### ux/

```
// model/claude_design/: the design canvas
```

##### StoryExplorerPaneView

```
// the canvas's story explorer as a pane, given the Session's client: moves to what another pane selected, and selects back
```

##### DesignCanvasNavigation

```
// ? the view that moves a person from a canvas screen to the node in another pane, and back
```

## stories:

// sketched theme by theme (the person, 2026-12-08); realizations call the Python domain operations the clean engineering part names; a person acts in a pane, the Installer generates

### Build Guideline

#### Generate UI Components

##### (S:system) Installer --> Generate Base UI Components For Stories Practice

```
given the Stories practice's node classes are annotated for TypeScript
    realization: Story, Epic, Scenario, Step, Example, Increment, StoryMap — each @language_adapter(language="typescript"), its node tools @agent_tool
    // the story map's actor is Installer, a system: no person acts
```

###### the installer writes a field part and a control part for each Story member

```
given the Story class holds the data fields kind, acceptance tests and scenarios files
    and the node tools rename, change actor and new scenario
when the Installer installs CDD
    realization: adapters.record(Story)
                 adapters.write_all()
                   -> TypeScriptToolset(Story).render()    // Story's client, adapter and routes, to stories/client/
                   -> TypeScriptViews(Story).render()      // Story's field parts, control parts and whole view, to stories/client/
then stories/client holds StoryKindFieldGenerated, StoryAcceptanceTestsFieldGenerated and StoryScenariosFilesFieldGenerated
    and StoryRenameControlGenerated, StoryChangeActorControlGenerated and StoryNewScenarioControlGenerated
    and StoryViewGenerated draws each of those parts, as the whole view does today
```

###### a field a node tool changes is editable and saves through that tool

```
given the Story class's change actor tool changes its actor
    and no tool changes its kind
when the Installer installs CDD
    realization: adapters.write_all()
                   -> TypeScriptViews(Story).render()      // a field's editing operation is the tool that returns the Story with that field changed
then StoryActorFieldGenerated is editable and saves through StoryClientGenerated.changeActor
    and StoryKindFieldGenerated is read-only
```

###### the base edits are written once, on the base node's client

```
given ModelNode holds the base edits: rename, change a field, delete, move before and add under
    realization: ? ModelNode gains @language_adapter and one @agent_tool for each base edit — not on the base node today
when the Installer installs CDD
    realization: adapters.record(ModelNode)
                 adapters.write_all()
                   -> TypeScriptToolset(ModelNode).render()   // ModelNodeClientGenerated
                   -> TypeScriptViews(ModelNode).render()     // ModelNode's control parts
then ModelNodeClientGenerated holds the base edits and a control part for each
    and StoryClientGenerated extends it, as Story extends CodeHeld extends ModelNode
    and no Stories node's own parts repeat a base edit
```

###### an install writes client/ again

```
given stories/client was written by the last install
    and the Story class gained a data field since
when the Installer installs CDD
    realization: adapters.write_all()
then stories/client holds a field part for the new field
    and the kept views in stories/client/story_editor and stories/client/story_explorer are not written
    // client/ is generated and never edited; a view kept beside it imports from it
```

### Explore Knowledge Graph

#### Filter Knowledge Graph

##### Person --> Filter Graph By Node Type

```
given the session's graph holds the Stories and Clean Engineering practices' nodes
    and the Knowledge Graph Explorer and the File Explorer are open in their panes
```

###### the filter is the session's, so every pane shows it

```
given no filter is set
when the person chooses node types Story and Class in the Knowledge Graph Explorer
    realization: graphClient.setFilter(node_types=["Story", "Class"], relationships=[], overlays=[])
                   -> graph.set_filter                     // MCP: graph.set_filter
                   -> Graph.set_filter(node_types, relationships, overlays)
                        -> session.version moves
then the Knowledge Graph Explorer shows only stories and classes
    and the File Explorer shows only the files that hold them
    realization: each pane on Session.after -> paneClient.trees() -> Pane.trees -> Graph.trees (filtered by Graph.filter and the GuidanceSelection)
```

##### Person --> Show Rule Violations On Nodes

###### show rules draws the violations of the rules turned on

```
given the rule verb-noun-format is turned on in the guidance panel
    and the story "data stuff" breaks it
when the person turns show rules on
    realization: graphClient.toggleShowRules()
                   -> Graph.toggle_show_rules              // MCP: graph.toggle_show_rules
then every pane draws the violation on "data stuff"
    realization: Graph.trees -> each node's violations of the rules RulesCollection has on
```

###### rules turned on stay hidden while show rules is off

```
given show rules is off
    and the rule verb-noun-format is turned on
when the panes read the graph again
    realization: each pane on Session.after -> paneClient.trees() -> Pane.trees -> Graph.trees
                   -> Graph.show_rules is off: no violations on any node
                 RulesCollection still holds verb-noun-format turned on
then no pane draws a violation
    and the rule stays turned on in the guidance panel
```

#### Browse Knowledge Graph

##### Person --> Open Node In Pane

###### a pane remembers the nodes open in it

```
given the epic "Sell Books" is closed in the Knowledge Graph Explorer
when the person opens it
    realization: ? paneClient.openNode(node)
                   -> Pane.open_node                       // MCP: pane.open_node — Pane is modelled, not yet code
and the person reloads the pane
then "Sell Books" is still open in the Knowledge Graph Explorer
    and it stays as it was in the File Explorer
```

###### a node is drawn by its practice's generated whole view

```
given the story "Add Book To Cart" is under "Sell Books"
when the Knowledge Graph Explorer draws the tree
    realization: NodeGraphView(node) draws StoryViewGenerated from stories/client/
                 ? found by its node type through the views the Stories practice registered
then "Add Book To Cart" shows its generated fields and controls
    and a node of no practice class shows ModelNodeViewGenerated
```

### Drive Child Windows From A Parent

##### Person --> Sync All Panes With Parent

```
given the Story Explorer is the parent
    and the Class Explorer and the Knowledge Graph Explorer are on
```

###### the parent sets the session's selection to the node and the path to it

```
given the person is in the Story Explorer, the parent
when the person selects the story "Add Book To Cart" under the epic "Sell Books"
    realization: paneClient.select(path)                        // by SessionSelectionView in the Story Explorer's view
                   -> pane.select                              // MCP: pane.select
                   -> Pane.select(SelectionPath(stories -> Sell Books -> Add Book To Cart))
                        -> the pane is the parent: Session.select(path)
                        -> session.version moves
then the session's selection is "Add Book To Cart" with its path stories, Sell Books, Add Book To Cart
```

###### a pane with sync off ignores the selection

```
given the Class Explorer's sync is off
    and the Class Explorer shows the class Till selected
when the parent selects the story "Add Book To Cart"
    realization: Session.after -> paneClient.follow() -> Pane.follow()   // not synced: changes nothing
then the Class Explorer still shows Till selected
```

##### Person --> Filter Other Practice Node Children To Items Linked To Parent UI Selected Node

###### a synced pane selects and opens the node of its practice on the parent's path

```
given the Class Explorer is synced
    and the parent's selection is stories -> Add Book To Cart -> realized by -> Cart
when the panes read the session again
    realization: Pane.follow()
                   -> SelectionPath.nodes_of_practice("clean_engineering")    // [Cart]
                   -> Pane.selected = Cart, Pane.open_nodes += Cart and all its children
then the Class Explorer shows the class Cart selected and opened, with all its operations and properties
```

###### with filter to parent on, a synced pane shows only that node

```
given the Class Explorer is synced and filters to the parent
    and the parent's selection is stories -> Add Book To Cart -> realized by -> Cart
when the panes read the session again
    realization: Session.after -> paneClient.follow() -> Pane.follow()
                   -> SelectionPath.nodes_of_practice("clean_engineering")    // [Cart]
                   -> Pane.selected = Cart, Pane.open_nodes = Cart and all its children
                 classExplorerView -> paneClient.trees() -> Pane.trees -> Graph.trees, narrowed to Cart while filters_to_parent
then the Class Explorer shows only the class Cart, opened with all its children
    and no other class
```

###### a pane of every practice takes the selected node itself

```
given the Knowledge Graph Explorer is synced
    and the parent's selection is stories -> Add Book To Cart -> realized by -> Cart
when the panes read the session again
    realization: Pane.follow()
                   -> the pane shows every practice: SelectionPath.node    // Cart
                   -> Pane.selected = Cart, Pane.open_nodes += the path to Cart, Cart and all its children
then the Knowledge Graph Explorer shows the class Cart selected and opened with all its children
```

###### a pane follows the deepest node of its practice on the path

```
given the Class Explorer is synced
    and the parent's selection is stories -> Add Book To Cart -> realized by -> Cart -> calls -> Till
when the panes read the session again
    realization: Pane.follow()
                   -> SelectionPath.nodes_of_practice("clean_engineering")    // [Cart, Till]
                   -> the last of them: Till
then the Class Explorer shows the class Till selected and opened
    and not Cart
```

###### a pane with no node of its practice on the path selects nothing and closes

```
given the Class Explorer is synced
    and the Class Explorer shows the class Till selected and opened
    and the parent's selection is stories -> Sell Books -> Add Book To Cart, which reaches no class
when the panes read the session again
    realization: Pane.follow()
                   -> SelectionPath.nodes_of_practice("clean_engineering")    // []
                   -> Pane.selected = none, Pane.open_nodes = none
then the Class Explorer shows no class selected
    and every node it had open is closed
```

### Track Changes

// its own increment, Track Changes In Git, when the thin slice is planned (the person, 2026-12-09)

##### Person --> Accept A Pass And Record Its Changes

```
given the sketch pass was made by the chat 95015c6b with sketch.save_sketch and grill-context.write_grill_answer
    and it changed .context/main-sketch.md lines 57 to 80 and .context/grill-answers.md lines 210 to 214
```

###### the accepted pass is one commit carrying its change record

```
when the person accepts the pass
    realization: session.commit_pass("Increment 3 sketch accepted: linking panes")
                   -> SessionLog: the tool calls since the last commit -> ChangeRecord.chats, ChangeRecord.tools
                   -> the pass's files: what its tool calls and node edits wrote since the last commit
                   -> WorkingTree.changed_ranges(those files)                // git diff --unified=0
                   -> WorkingTree.commit(those files, message + record.trailers)
then the branch has one new commit
    and its message ends with Cdd-Chat: 95015c6b, Cdd-Tool: sketch.save_sketch, Cdd-Tool: grill-context.write_grill_answer
    and Cdd-Change: .context/main-sketch.md:L57-L80 and Cdd-Change: .context/grill-answers.md:L210-L214
```

###### the viewer marks nothing once the pass is committed

```
given the accepted pass is committed
when the person opens .context/main-sketch.md in the content viewer
    realization: SessionFile.changes -> WorkingTree.committed_text           // existing: no uncommitted lines
then no line is marked changed
```

###### a bad pass is undone whole

```
given the accepted pass is committed
when the person reverts it
    realization: git revert <commit>                                         // [ExternalSystem] git; no CDD tool needed
then the files are as they were before the pass
    and the revert is a commit of its own
```

###### an agent reads back what each pass changed

```
given several accepted passes are committed
when an agent asks which chats and tools changed .context/main-sketch.md
    realization: git log --format=%(trailers) -- .context/main-sketch.md     // [ExternalSystem] git
then it reads each pass's chats, tools and changed line ranges
```

##### Person --> Run An Action And Record Its Changes

###### a single-turn action's pass is committed when the next action starts

```
given generate stories-scenarios wrote .context/story-map.md lines 40 to 52 and left them uncommitted
    and the viewer marks those lines
when the person runs render stories-story-map
    realization: Render, before it writes -> session.commit_pass("generate stories-scenarios")
                   -> ChangeRecord.action = generate stories-scenarios
                   -> WorkingTree.commit(the pass's files, message + record.trailers)
then the branch has a commit for the generate pass with Cdd-Action: generate stories-scenarios and Cdd-Change: .context/story-map.md:L40-L52
    and the viewer marks only what the render changes
```

##### Person --> Correct A Pass And Record The Correction

###### a correction is committed apart from the pass it corrects

```
given generate wrote a story the person did not ask for, uncommitted
when the person says "don't add that story, split the one above instead"
    realization: session.commit_pass("generate stories-story-map")   // the pass as it was: commit A
                 the agent makes the correction
                 session.commit_pass("split the story", correction="don't add that story, split the one above instead")
                   -> ChangeRecord.correction, ChangeRecord.corrects = A
then the branch has the generate pass as one commit
    and the correction as the next, with Cdd-Correction: "don't add that story, split the one above instead" and Cdd-Corrects: A
    and either can be reverted on its own
    and no corrections.log is written
```
