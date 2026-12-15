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

#### session/comments/

```
// ? new module, taken out of space/session/files/file_comments.py (the person, 2026-12-09): comments a person writes for an AI chat, on anything any pane shows — not the Content Viewer's
// in space/, since comments are kept in the session's work folder (file-comments.json, ? renamed comments.json); harness imports nothing from space
// dep -> harness/chat (sending), harness/graph (finding a node by its path), space/session/files (FileText, for a LinesComment's lines)
// stories: Comment On A Node, Keep A Node Comment When Its Lines Move, Comment On Lines Of A Plain File, Send Comments To Chat
```

##### Comments

```
// renamed from FileComments, holding every kind of comment; its tools renamed file-comments.* -> comments.*, every caller with them, no alias
// existing: show, edit, remove, send, send_open, fix, clear_processed
add lines path start_line end_line text    // existing add: a LinesComment
? add on node path text                     // a NodeComment on the node or edge the SelectionPath ends at
add about subject about text                // existing add_about: a SubjectComment
on file path                                // existing on: the comments of a file — its LinesComments, and the NodeComments on its nodes
? on node path                              // the comments on a node, for any pane's node view
```

##### Comment

```
// existing abstract base, unchanged: text, state (not sent -> sent -> processed), sending (chat and message), prompt, reworded, sent_in
// subtypes by what the comment attaches to
```

##### LinesComment

```
// renamed from FileComment: on lines of a file, its path, line range and selected text
// for a file no practice reads, such as a plain document; found again by its text, else FileCommentNoLongerOnItsLinesError, as today
```

##### NodeComment

```
// ? new: on a node or an edge of the knowledge graph, any practice
path                                        // the SelectionPath to it (practice -> node -> edge -> node), never its lines, so it stays on its node when lines move
node                                        // the node the path ends at, as the graph holds it now; refused when the path names nothing (? NodeCommentNamesNothing)
prompt                                      // the comment, then the node's practice, kind, name, file and lines now
// a comment made in the Content Viewer on lines of a file a practice reads is a NodeComment on the node written there, not a LinesComment
// ? CanvasComment (cdd_guidance/actions/render/canvas_comment.py) finds a canvas row's node by its path the same way: share the lookup, or answer a canvas comment as a NodeComment
```

##### SubjectComment

```
// existing: on a violation in a report or a ticket on the board, with CommentSubject's words — unchanged
```

##### NodeCommentsView

```
// add, edit, delete and send the comments on a node or an edge; composed into any pane's node view: Knowledge Graph, File Explorer, Content Viewer, Story Explorer, Class Explorer
// given the Comments client; the node is the one the view draws, its path from the view's own node
```

#### repo/

```
// Python: Repos, Repo — the repository the session works on and its git work
// stories: Push Work, Push Session To Main, Pull Latest (Commit Work folded into Push Work, 2026-12-10: commit also pushes)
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
// existing in the panel model; gains push, push to main, pull
```

##### RepoView

```
// the git buttons, shown on every session, main included (the person, 2026-12-10: the sketch hid them on main, which was wrong)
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
// Python: FileGeneratedFromGraph — a file as the session's knowledge graph gives it; comments moved out to session/comments/
```

##### FileGeneratedFromGraph

```
// existing: what the Content Viewer shows of one file — text, folds, violations, changes
// renamed from SessionFile (space/session/files/session_file.py), with every caller, its tool and its generated SessionFileData, in one pass (the person, 2026-12-09): the file as the session's knowledge graph gives it, with its nodes' folds, edges and violations
// Content Viewer refactor (the person, 2026-12-09): it works; the refactor puts its navigation on the graph's edges and its state on the Pane, Graph and Session
// today three hand-written callout paths, each for a few edge kinds:
//   callouts (FileCallout)  — markdown `links` edges of the File node, a heading found by its anchor (352 edges)
//   steps (StepCallout)     — a story test step's `invokes` and `observes`
//   reaches (LinesReached)  — code's `invokes` and `dependsOn`, under the calling line
// and the browser hard-codes their kinds: section | call | class | example | missing (source-callouts.ts)
// every other edge, in or across practices, opens nothing: scenarios (story -> its scenarios file, which Open Story Scenarios Across Files is missing),
//   realizes, demonstrates, alignsWith, names, shownOn/shows/showsSteps (UX), hasType, baseClass, association …
? callouts                                // one NodeCallout for each edge from a node written on this file's lines to a node of any practice, any kind; replaces callouts, steps and reaches
   -> Graph.filter                         // the relationships and node types left out open nothing: the graph's own filter, not a FileViewFilter of the page's
   -> Graph.show_rules                     // replaces the page's reads.rules: violations shown or not, the same in every pane
// ? reads.crossFile: on the Graph beside show_rules, or a rules choice of the RulesCollection
```

##### NodeCallout

```
// ? new value, replacing FileCallout, StepCallout and ReachedOn — one graph edge, shown in place under the line it is named on
line                                      // the line the edge is named on (edge.named_on), else the node's first line
edge                                      // the edge's kind, such as links, invokes, realizes, shownOn — a label, never a branch in the browser
node                                      // the node it reaches, with its practice, file and lines
text                                      // the node's lines, as its file holds them now
missing                                   // what the edge names that is not there (MISSING_LINKS), else nothing
path                                      // the SelectionPath to the node: this file's node -> edge -> node, so following it is a selection like any other
// removes: FileCallout, StepCallout, FileStep, LinesReached.within for the viewer, FileGeneratedFromGraph.steps and .reaches, FileViewFilter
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

##### NodeSchema

```
// ? new value: what one node type allows, read from its practice's model/schema.yaml — the generic node editor's source (the person, 2026-12-09)
child_types                               // the node types it may hold, such as epic: decomposedInto [subEpic | story]
properties                                // each property the schema gives it, with its type and whether it is optional, such as story: actor, estimate?, description_text?
edits                                     // the node tools its practice class publishes for it (@agent_tool), such as epic.new_story, story.change_actor
// read by ModelNode.schema; the schema is the one list, so the editor offers only what the practice allows (schema-matches-reading)
```

##### ModelNode (generic node editor)

```
// the generic node editor's domain (the person, 2026-12-09): add, edit, move and remove any node of any practice, offering only the children and properties its schema allows
? schema                                  // its NodeSchema
? add child node_type name                // allowed only for a type in schema.child_types; carried out by the practice's type-safe operation for that type (Epic.new_story), never a raw add under, so a story under a step is refused
? set property name value                 // allowed only for a property in schema.properties; carried out by the practice's own edit for it where one exists (Story.change_actor), else change field
// existing base edits stay: rename, change field, delete, move before, add under — every UI edit goes through these and the practice's tools, never a file write
// ? NodeTypeNotAllowed, PropertyNotAllowed: the refusals, naming the node, the type or property, and what the schema allows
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
// the tree's structural edits, on each entry (the person, 2026-12-09): Add Child To, a plain + that opens the child types its NodeSchema allows in a line to its right (the person, 2026-12-15) -> node.addChild(type, name); rename in place; remove -> node.delete
// the Story Editor's and Story Explorer's hierarchies offer the same Add Child To and remove on their entries
```

##### NodeEditorView

```
// the generic node editor's detail view, from ModelNodeViewGenerated's parts: for the selected node, a field for each property its schema allows
// given the node's ModelNodeClientGenerated: each field calls setProperty — nothing kept in the page
// adding, moving and removing are not here: they belong on the node hierarchy, NodeGraphView (the person, 2026-12-09)
// composed into the Knowledge Graph Explorer for every node; the Story Editor and Story Explorer offer the same add, remove, rename and move on their own views of Stories nodes, through the same operations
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
// given its Pane's client and the FileManager's: shows the files of the Pane's open nodes, the selected node's first, at the node's lines
// existing views kept: SourceView (Monaco, folds, change bars), the rendered page (file-view.tsx, markdown-page.ts), callouts drawn in place (source-callouts.ts, rendered-callouts.ts)
// follows the guidance panel: the stages, practices and formats selected (GuidanceSelection) and the graph's filter and show rules, all read from the domain
// follows the other windows: Pane.follow on Session.after — the deepest node of a shown practice on the Session's selection; a pane of every practice takes the node itself
// as parent: a node a person selects in a file, or a callout followed, goes to Pane.select, which puts it on the Session for the other panes
// removes from the page's store (files-state.ts): reads, linked, moreFiles, collapsedFiles, openAnchor, graph.selected — each a Pane or Graph field
// removes: LinkedFile (a followed callout is a selection: its node's file opens beside as an open node), OpenFiles' collapsed list (Pane.open_nodes),
//   FilesLink's file, line and anchor (a link to the viewer names a node, which becomes the Pane's first selection), WindowSync.selected from the files page
```

##### NodeCalloutView

```
// one drawing for every NodeCallout: its edge kind and the node's name as its label, the node's lines opened in place, missing said in place
// ? the opened node drawn by its {Object}ViewGenerated, as the Knowledge Graph draws it, or as its lines, as today
// replaces the callout kinds section | call | class | example | missing hard-coded in source-callouts.ts and linked-file.ts (followsALink)
```

##### Pane (content viewer)

```
// the Pane's fields the viewer reads (harness/panes): open_nodes (the files open, each a node's), selected, filters_to_parent, sync, follow, select, trees
? collapsed                               // the open files a person collapsed to their names, now OpenFiles in the page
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
// the Story Editor (the Story UI): app/ and the node views; moves from cdd_guidance/practices/stories/app (about 3,700 lines)
// a refactor (the person, 2026-12-09): it works; what changes is that it stops keeping a model and state of its own in the page
// today, against cdd_architecture:
//   StoryMapClient extends StoryMapClientGenerated (story-map-client.ts) — never subclass a generated client
//   EpicOnPage, StoryOnPage, ScenarioOnPage, StepOnPage, ExampleOnPage, IncrementOnPage (story-map-nodes.ts, 590 lines) — a second model of the map in the page, wrapping the generated clients
//   StoryMapApi (story-map-api.ts) — its own call, retry and server-down handling beside the generated CddConnection
//   shownEdits (story-map-shown-edits.ts) — edits drawn before the server answers, kept in the page
//   useState and localStorage in story-map-views.tsx (2,466 lines): viewMode map|increment, showScenarios, scoped, expandedNodeIds, folded lanes, theme
//   a card clicked sends the chat open_file (ChatClientGenerated.send), not a selection the other panes follow
// dep -> stories/client (generated), harness/panes (Pane), space/session (Session, GuidanceSelection)
```

##### StoryEditorApp <<application>>

```
// composition root: makes the CddConnection, builds the generated clients (StoryMap, its Pane, the Session, the Graph), mounts StoryEditorView in its pane
// existing as the Story UI's main.tsx; StoryMapApi goes: calls, retries and "server down" are CddConnection's and the failure band's, as in every pane
```

##### StoryEditorView

```
// given the StoryMap's client and its Pane's: the story map, down the epic tree (StoryMap -> Epic -> Story -> Scenario)
// draws useStoryMap(client) — the generated client's state as the last call answered; no StoryMapClient subclass, no *OnPage nodes
// what it shows, read from the domain:
//   expanded cards and folded lanes        -> Pane.open_nodes (open node, close node); localStorage folds go
//   scoped to the ticket                   -> the GuidanceSelection and Graph.filter, as every pane; the page's scoped toggle goes
//   scenarios shown                        -> the guidance panel's stage filter: Specification selected shows scenarios, Discovery alone shows none; the page's toggle goes (the person, 2026-12-09)
//   map or increments                      -> not a toggle: the increments are another view, IncrementTreeView, down the increment tree (the person, 2026-12-09)
//   ? theme, story width, drag in progress -> stay in the page: how it is drawn, never what is shown, which no agent or other pane reads
// a card clicked -> paneClient.select(path): as parent it moves the other panes; the File Explorer and Content Viewer open its file by following, so open_file to the chat goes
// a card's edits -> its generated controls (StoryRenameGenerated, StoryChangeActorGenerated …) -> the node's tool, as today, without the page model
// shownEdits goes (the person, 2026-12-09): with the saving issues fixed an edit answers fast, so the page draws what the call answers; a slow edit is fixed in its write, never hidden by a copy in the page
```

##### IncrementTreeView

```
// the Story Editor's second view: down the increment tree (thin slice -> Increment -> Story -> Scenario), drawn from the graph's increment tree, given the StoryMap's client and its Pane's
// takes the increments half of story-map-views.tsx (IncrementLabel, the increment rows); the viewMode toggle goes
// ? its own pane, or the Story Editor's second view switched in the pane — either way it follows and drives through Pane.select and Pane.follow
```

##### StoryEditorStoryView

```
// a story card on the map, kept source, built from StoryViewGenerated's field and control parts — likewise EpicLaneView, IncrementLabelView, ScenarioView, StepView, ExampleView
// takes from StoryCard, StoryCardHeader, StoryActorEditor, NodeNameInput, EpicLane, IncrementLabel in story-map-views.tsx
// composes NodeCommentsView, so a card takes comments
```

#### stories/client/story_explorer/

```
// the Story Explorer: app/ and the node views
// today: explorer.dc.html (713 lines) inside each published design canvas version, its tree baked in at render (ux story_canvas.py) and read back by CanvasExplorer
//   its selection is the URL hash and localStorage (design-canvas.link:...), followed on storage events: a sync of its own beside Session.selection
//   it draws class cards from window.CanvasGraph (classCards): these move to the Class Explorer
```

##### StoryExplorerApp <<application>>

```
// composition root: makes the CddConnection, builds the generated clients (StoryMap, its Pane, the Session, the Graph), mounts StoryExplorerView in its pane
// its own pane (the person, 2026-12-09): it links to the UX as any pane does, by parent and child sync — no screen drawn beside it; the UX Mockup pane follows it or drives it
// the canvas's built-in explorer (explorer.dc.html) is dropped from the canvas once the UX Mockup pane drives the canvas
```

##### StoryExplorerView

```
// given the StoryMap's client and its Pane's: the story hierarchy (Pane.trees)
// selection: paneClient.select(path) and Pane.follow — the hash and localStorage sync go
// draws no class boxes: a step's term selects its class, and the Class Explorer, synced, opens it
```

##### StoryExplorerStoryView

```
// a story in the story hierarchy, kept source from StoryViewGenerated — likewise ScenarioView (with the screen it plays), StepView, ExampleView
// composes NodeCommentsView
```

#### stories/client/content_viewer/

```
// the Stories nodes' views in the Content Viewer; the app is harness/content_viewer's
```

##### StoryContentView

```
// ? dropped unless asked: the refactor keeps the viewer's own drawing of a file (the person, 2026-12-09, "the Content Viewer works, just look at the code")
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

// the UX Mockup pane (the person, 2026-12-09): the design canvas joins the panes by parent and child sync, as any pane does
// stories: Show The Design Canvas As A Pane, Move The Canvas To The Selected Node, Select The Node A Canvas Screen Shows

##### UxMockupApp <<application>>

```
// composition root: makes the CddConnection, builds the generated clients (its Pane, the Session, the Graph), mounts UxMockupView in its pane
// ? the canvas is a claude.ai artifact, served apart from the cdd server: house it in the pane if it can be framed, else the pane opens it as its own window and syncs with it the same way
```

##### UxMockupView

```
// interprets in both directions between the panes' sync and the canvas's JavaScript:
//   in:  Pane.follow -> the selected node (a story, scenario, step, screen or interaction, found by the UX graph's shownOn / shows / showsSteps edges)
//        -> the call the canvas needs to show it, such as moving to the scenario's screen and playing to the step
//   out: the canvas moved by a person, such as a screen opened or a step played -> the node it shows -> paneClient.select(path)
// replaces the canvas's own hash and localStorage navigation (followHash in explorer.dc.html)
```

##### DesignCanvasSync

```
// ? better than a frame: the generated canvas carries this sync itself (story_canvas.py writes it into the canvas), so the canvas joins the panes with no extra pane around it
// either way the canvas answers two calls, show node and node shown, and holds no selection of its own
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
    realization: FileGeneratedFromGraph.changes -> WorkingTree.committed_text           // existing: no uncommitted lines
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

### Read Files In Content Viewer

// Content Viewer refactor: navigation on the graph's edges, state on the Pane, the Graph and the Session (the person, 2026-12-09)

##### Person --> Open Any Edge In Place

```
given the story map line of the story Add Book To Cart
    and the story has scenarios in add_book_to_cart_story.test.md (scenarios), realizes Cart.add (realizes) and is shown on the Cart screen (shownOn)
```

###### every edge of the node on a line opens in place

```
when the person opens .context/story-map.md in the Content Viewer
    realization: ContentViewerView -> fileManagerClient.file(path) -> FileGeneratedFromGraph.callouts
                   -> for each node written on the file's lines, each edge from it -> NodeCallout(line, edge, node, text, path)
then the story's line carries callouts for its scenarios, Cart.add and the Cart screen
    and each opens the node's lines in place under the line
```

###### a relationship left out by the graph's filter opens nothing

```
given the graph's filter leaves out the realizes relationship
when the Content Viewer reads the story map again
    realization: Session.after -> FileGeneratedFromGraph.callouts -> Graph.filter leaves out realizes
then the story's line carries callouts for its scenarios and the Cart screen
    and none for Cart.add
```

##### Person --> Follow A Callout Across Practices

###### following a callout selects its node for every pane

```
given the Content Viewer is the parent
    and the story's line carries a callout for Cart.add
when the person follows it
    realization: paneClient.select(callout.path)              // stories -> Add Book To Cart -> realizes -> Cart.add
                   -> Pane.select -> the pane is the parent: Session.select(path)
                   -> Pane.open_nodes += Cart.add            // cart.py opens beside the story map
then cart.py opens beside the story map at Cart.add
    and the Class Explorer, synced, selects Cart.add
```

##### Content Viewer --> Follow The Parent And The Guidance Panel

###### a node selected in another pane opens its file at its lines

```
given the Knowledge Graph is the parent and the Content Viewer is synced
when the person selects Cart.add in the Knowledge Graph
    realization: Session.after -> paneClient.follow() -> Pane.follow()    // a pane of every practice takes the node itself
                   -> Pane.selected = Cart.add, Pane.open_nodes = [Cart.add]
                 ContentViewerView -> paneClient.trees() -> the open nodes' files
then cart.py opens with Cart.add unfolded and scrolled into view
```

###### show rules off in the panel hides violations in the viewer

```
given cart.py breaks keep-operations-small-focused on Cart.add
when the person turns show rules off
    realization: graphClient.toggleShowRules() -> Graph.show_rules = false
                 Session.after -> FileGeneratedFromGraph.violations -> none while Graph.show_rules is off
then the Content Viewer draws no rule chip on Cart.add
    and neither does any other pane
```

### Comment On Nodes

// comments are their own module, on anything a pane shows (the person, 2026-12-09)

##### Person --> Comment On A Node

###### a comment on a story is kept on the story

```
given the Story Explorer shows the story Add Book To Cart
when the person comments "split this by payment" on it
    realization: NodeCommentsView -> commentsClient.addOnNode(path, text)
                   -> Comments.add_on_node(SelectionPath(stories -> Sell Books -> Add Book To Cart), "split this by payment")
then the story carries the comment, not sent
    and the Content Viewer shows it on the story's line of the story map
    and the Knowledge Graph shows it on the story's node
```

##### Person --> Keep A Node Comment When Its Lines Move

###### a node comment stays on its node when lines above it are added

```
given the story Add Book To Cart carries a comment
    and a story was added above it, moving it down 3 lines
when the Content Viewer shows the story map
    realization: Comments.on_file(".context/story-map.md") -> NodeComment.node -> its lines now
then the comment sits on the story's new line
```

##### Person --> Comment On Lines Of A Plain File

###### a file no practice reads takes a comment on its lines

```
given README.md, which no practice reads
when the person comments on lines 4 to 6
    realization: commentsClient.addLines("README.md", 4, 6, text) -> Comments.add_lines -> LinesComment
then the comment sits on lines 4 to 6
```

##### Person --> Send Comments To Chat

###### a node comment tells the chat what the node is

```
given the story Add Book To Cart carries the comment "split this by payment"
when the person sends it to the chat
    realization: commentsClient.send(anchor, chat) -> Comments.send -> NodeComment.prompt -> Chat
then the chat reads the comment, then the story's practice, kind, name, file and lines
    and the comment is sent
```

### Edit Any Node In The Knowledge Graph

// generic node editor (the person, 2026-12-09); waits for the saving issues and the JSON refactor of how the knowledge graph is written through MCP tools: every UI edit uses those operations

##### Person --> Add An Allowed Child To A Node

###### Add Child To on a hierarchy entry offers only the child types the schema allows

```
given the Knowledge Graph shows the epic Sell Books
when the person opens Add Child To on the epic's entry in the hierarchy
    realization: NodeGraphView -> nodeClient.schema -> ModelNode.schema -> NodeSchema(epic).child_types
then it offers Sub Epic and Story
    and nothing else
```

###### a child added goes through the practice's own operation

```
given the epic Sell Books
when the person adds the story Gift Wrap A Book
    realization: nodeClient.addChild("story", "Gift Wrap A Book") -> ModelNode.add_child -> Epic.new_story -> PersistentNode -> ChangeLog
then the epic holds the story, in the graph and in the story map
    and every pane shows it on Session.after
```

###### a type the schema does not allow is refused

```
given the step "the cart holds one book"
when an add of a story under it is asked for
    realization: ModelNode.add_child("story", ...) -> NodeSchema(step).child_types holds no story -> NodeTypeNotAllowed
then nothing is added
    and the refusal names the step, story, and the types a step allows
```

##### Person --> Edit A Node's Allowed Properties

###### each property the schema allows has a field

```
given the Knowledge Graph shows the story Add Book To Cart
when the person changes its actor to Customer
    realization: NodeEditorView -> nodeClient.setProperty("actor", "Customer") -> ModelNode.set_property -> Story.change_actor
then the story's actor is Customer in the graph, the story map and its scenarios file
```

##### Person --> Edit Stories In The Story Editor And Story Explorer

###### the Story Explorer adds and removes through the same operations

```
given the Story Explorer shows the story Add Book To Cart
when the person adds the scenario Add Two Books and removes the scenario Add One Book
    realization: nodeClient.addChild("scenario", "Add Two Books") -> Story.new_scenario
                 scenarioClient.delete() -> ModelNode.delete
then the story holds Add Two Books and not Add One Book, in every pane and in its scenarios file
```

### Story Editor And Story Explorer

// refactor: the Story UI and the Story Explorer draw the generated clients and keep no model or state of their own (the person, 2026-12-09)

##### Person --> Select A Story In The Story Editor

###### a card selected moves the other panes, not the chat

```
given the Story Editor is the parent and the Content Viewer and Story Explorer are synced
when the person selects the story card Add Book To Cart
    realization: StoryEditorStoryView -> paneClient.select(path) -> Pane.select -> Session.select(SelectionPath(stories -> Sell Books -> Add Book To Cart))
                 Session.after -> each synced pane: Pane.follow()
then the Story Explorer selects the story and opens its scenarios
    and the Content Viewer opens the story map at the story's line
    and no open_file is sent to the chat
```

##### Person --> Keep Story Editor Folds On The Pane

###### a folded lane stays folded in a reloaded pane and for the agent

```
given the epic Sell Books is open in the Story Editor
when the person folds it
    realization: paneClient.closeNode(path) -> Pane.close_node -> Pane.open_nodes
then the lane shows folded
    and a reloaded Story Editor shows it folded
    and nothing is kept in localStorage
```

##### Person --> Edit A Story Card Through Its Node Tool

###### a rename goes through the story's generated client

```
given the story card Add Book To Cart
when the person renames it Add A Book To The Cart
    realization: StoryRenameGenerated -> storyClient.rename(name) -> story.rename -> Story.rename -> PersistentNode -> ChangeLog
                 useStory(storyClient) answers the renamed story
then the card shows the new name
    and the story map and its scenarios file hold it
    and the page holds no StoryOnPage or StoryMapClient of its own
```

##### Person --> See Scenarios By The Stage Filter

###### the Story Editor shows scenarios when Specification is selected

```
given the guidance panel has Discovery selected
when the person selects the Specification stage too
    realization: guidanceSelectionClient.toggle("specification") -> GuidanceSelection
                 Session.after -> StoryEditorView -> paneClient.trees() -> Pane.trees -> Graph.trees by the GuidanceSelection
then each story card lists its scenarios
    and with Specification off again, no card lists them
```

##### Person --> Walk The Increment Tree

###### the increments are their own view down the increment tree

```
given the thin slice holds Increment 3 with the story Add Book To Cart
when the person opens the increment view
    realization: IncrementTreeView -> paneClient.trees() -> Pane.trees -> the graph's increment tree
then it shows Increment 3, its stories, and under them their scenarios while Specification is selected
```

##### Person --> Drive The Design Canvas From Another Pane

###### the canvas moves to the screen of the scenario selected in the Story Explorer

```
given the Story Explorer is the parent and the UX Mockup pane is synced
when the person selects the scenario Add One Book
    realization: Session.after -> paneClient.follow() -> Pane.follow() -> Add One Book
                 UxMockupView -> the scenario's screen by its shownOn edge -> the canvas's show call
then the canvas shows the Cart screen, playing Add One Book
```

###### a screen opened on the canvas selects its node for the other panes

```
given the UX Mockup pane is the parent
when the person opens the Checkout screen on the canvas
    realization: the canvas's node shown -> UxMockupView -> paneClient.select(path) -> Pane.select -> Session.select
then the Story Explorer selects the stories the Checkout screen shows
```

##### Person --> Follow The Parent In The Story Explorer

###### the Story Explorer pane follows a selection made in the Knowledge Graph

```
given the Knowledge Graph is the parent and the Story Explorer is synced
when the person selects the scenario Add One Book in the Knowledge Graph
    realization: Session.after -> paneClient.follow() -> Pane.follow() -> the deepest Stories node on the path: Add One Book
                 StoryExplorerView -> paneClient.trees() -> Pane.trees
then the Story Explorer selects Add One Book, open with its steps
    and shows the screen it plays beside it
```
