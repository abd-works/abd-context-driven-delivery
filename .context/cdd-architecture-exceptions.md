# Exceptions to the CDD architecture in the four apps and the guidance panel

Checked against the code on 2026-12-18 (card e98ca1956197), against `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`. Each line says what the page does in plain words, the file and line, the part of the architecture it goes against, how big the move is (small: under an hour; medium: about an hour; large: several hours), and how sure the finding is.

The seven checks:

- **(a)** every node drawn through the generated base node view and the practice's generated views
- **(b)** reads through the generated typed client: no tool called by name, no hand-written api
- **(c)** reading children, refreshing, following graph changes, loading words, open and folded state kept by the generated view or Python, not by the page
- **(d)** every edit through the one shared sending, with the path and file the graph gave, none built in the page
- **(e)** no decision or state in TypeScript that Python should answer (filters, counts, which file a node shows from, what is hidden)
- **(f)** failures told on the panel's error icon only
- **(g)** story tests in the CDD layout (`AGENTS.md`: one `{story}_story.test.py` per story, page tests `*.story.ui.test.tsx`, all in `story_tests/<epic>/<sub-epic>/`)

Paths below are from the repository root. `app/` means `panel/apps/guidance_panel/`; `story-map/` means `panel/apps/story_ui/story-map/`.

## Counts

| App | (a) | (b) | (c) | (d) | (e) | (f) | (g) | Total |
|---|---|---|---|---|---|---|---|---|
| Knowledge Graph | 1 | 1 | 5 | 3 | 2 | 1 | 3 | 16 |
| File Explorer | 1 | 1 | 4 | 1 | 2 | 0 | 0 | 9 |
| Content Viewer | 1 | 1 | 2 | 1 | 2 | 1 | 4 | 12 |
| Story UI | 0 | 2 | 4 | 2 | 1 | 1 | 1 | 11 |
| Guidance panel's own functions | 1 | 2 | 3 | 1 | 1 | 1 | 10 | 19 |
| **All** | **4** | **7** | **18** | **8** | **8** | **4** | **18** | **67** |

(g) counts story folders, one each, not files. Five more are gaps in the architecture document itself, listed at the end.

## The causes most exceptions share

1. **The base node view reads one node and nothing more.** `NodeView` (`harness/installation/templates/typescript/harness/graph/node-view.tsx` 111) reads a node, sends its edits and says Saving and Saved. It has no children, no read on open, no open or folded state, no following of graph changes and no place (file and path) of its own. So the Knowledge Graph, the File Explorer, the Content Viewer and the Story UI each read, refresh, open and name nodes their own way: three tree readers, three stores of open entries, four refresh loops, two path keepers. This one cause is behind most of (c) and half of (d). Certain.
2. **Add, rename, remove and move lived in the app's shared code, not in the base.** Moved to the base templates (`harness/installation/templates/typescript/harness/graph/`), card 17d7688e8ff0, the second judging's fault 2: `node-add-view.tsx`, `node-graph-views.tsx` (the registry of kinds), `node-edits.ts` (add, rename, remove, move, with the failure sink each page gives, `NodeEditing.failed`), `node-graph-view.tsx` (edit buttons, drag and drop, `RefusalView`, `NameInput`), `node-remove-view.tsx` and `node-name-view.tsx` (NodeNameView) are there now; only `filesPageEditing` (it takes a FilesPage) stays the app's, in `shared/files/files-page-editing.ts`. They serve the Knowledge Graph, the File Explorer, the Content Viewer and the Node Editor, while the Knowledge Graph's own tree entries are not drawn on the base node view at all. Certain.
3. **Python has no "move after the last" edit.** The Knowledge Graph's drop and the Story UI's drop each send two `moveBefore` calls for one drop. Certain.
4. **Filters, counts and file choices worked out in the page** to save a read (card 23e0d20ab2a5 and others), where Python should answer them. Certain.
5. **The old three-file story test layout** in the panel's, the Knowledge Graph's and the Content Viewer's epics. Certain; StoryTests' cards acb241b91d98 and 3cdd95e037ef convert the Knowledge Graph's and the Content Viewer's.

## Knowledge Graph (`panel/apps/knowledge_graph`)

One correction to card df2c3ae5d212: the Knowledge Graph's tree does **not** draw its entries on the generated base node view. `NODE_VIEWS.baseViewOf` is used only by the File Explorer and the Content Viewer.

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | Each tree entry is drawn by the page's own name, add, remove and drag views, not on its practice's generated base view | `panel/apps/knowledge_graph/graph/GraphView.tsx` 127-180 (TreeNode); `harness/graph/node-graph-view.tsx` (template) NodeGraphView | Generated views: each application's view builds on its practice's base view; `adapter-is-generated` | large | certain |
| b1 | Fixed (card b4ff53a63098): the server's progress is read in one place, the base's `ServerProgress` (`cdd-browser-api.ts`); `load-status.ts` only says what the pane shows of it. Was: reads `/cdd/progress` itself every 400 ms, not through `ProgressViewGenerated` | `explorer/load-status.ts` 112, 133 | `report-progress-on-long-calls` | small | certain |
| c1 | Fixed (card b4ff53a63098): the trees are read and kept by the base's `TreesKept` (`@cdd/harness/graph/explorer-trees`), which `explorer-filter.ts` holds. Was: reads the trees and every opened branch itself (`session.graph_trees`, `session.graph_branch`), and keeps its own cache of which node types it already holds to skip a read | `explorer/explorer-filter.ts` 90-100, 139-176, 244-255, 311-320 | `state-lives-behind-the-tool`; gap G1 | large | certain |
| c2 | Fixed (card b4ff53a63098): `explorer/graph-changes.ts` is deleted; every pane follows changes through the base's one held call (`HeldCall`, `ReadInTurn`). Was: follows graph changes with its own loop (`GraphChangesFollowed`, retry 5 s, wait 1 s), which no other pane shares | `explorer/graph-changes.ts` 9-12, 91-120 | gap G1 | medium | certain |
| c3 | Fixed (card b4ff53a63098): `explorer/graph-load.ts` is deleted; the base decides when the graph loads. Was: decides itself when the graph loads (on practices and patterns), and reads before the File Explorer has listed its files | `explorer/graph-load.ts` 50-63 | gap G1; `view-state-lives-in-the-domain` | small | certain |
| c4 | Fixed (card b4ff53a63098): the reading of the trees is the base's; `load-status.ts` keeps only the words the pane shows. Was: builds its own loading words ("N files are not read yet", "holds no node ... in the 0 files") | `explorer/explorer-filter.ts` 155-158; `explorer/load-status.ts` | gap G1 | small | certain |
| c5 | Keeps which entries are open in the page (`OpenEntries`) and reads an entry's children when it opens ("Opening X…") | `graph/GraphView.tsx` 36-70, 127-147, 196-201 | `view-state-lives-in-the-domain`; gap G1 | medium | certain |
| d1 | Done 2026-12-18 (card 5257b958bc64, B10 and the second judge's faults 1-5): every pane of the guidance page, the Knowledge Graph's tree, the File Explorer's graph list, the chosen nodes and the Node Editor, sends through the page's one sending (`PageSending`) and names each node through its one record of places (`NodePlaces.placeOf`, `pathNow`), which lets a place go only once every pane joined has read it, a pane that reads again only by branch included, since 4556bdb6a: a read into the trees (`DrawnEdits.readInto`) counts as a whole read once the pane has drawn every answered edit, and a pane put on the page again joins where its own reads stood (`PageSending.join`); the change log finds a tree entry through it too (`entriesToReadAgain`). Left in the page: a renamed node's entry drawn from the answer (`ExplorerTrees.withReplaced`, a drawing, not a record of places) | `graph/node-edits.ts` 91, 137 | | | |
| d2 | Done 2026-12-18 (card f997629e01a8, 77767cbdb; card 5257b958bc64): a drop after the last sibling is one `move_after`, which the base node gives every kind with a `move_before`, declared or written by hand | | | | |
| d3 | Add, rename, remove and move are written in the Knowledge Graph's folder and lent to the other panes, instead of living in the base node view | `harness/graph/node-edits.ts` and `node-name-view.tsx` (templates, the base, since card 17d7688e8ff0) | Generated views: the base holds add, remove and a field's edit | medium | certain |
| e1 | Keeps the trees to the chosen node types and practices in the page (`shownTrees`, `keptTo`) instead of asking Python | `explorer/explorer-filter.ts` 72-80; `app/shared/graph/explorer-trees.ts` (keptTo) | `domain-lives-in-python` | medium | certain |
| e2 | Decides when violation counts are read again (`countAgain`, `owesCounts`, `treesOut`, `countsOwed`) | `explorer/explorer-filter.ts` 179-215, 389-397 | `state-lives-behind-the-tool` | medium | likely |
| f1 | A refused edit is said beside the node in the tree (`RefusalView`) | `harness/graph/node-graph-view.tsx` (template) RefusalView; `harness/graph/node-name-view.tsx` (template) | `fail-loud-on-mcp`, with the person's 2026-12-17 words: errors go on the panel | small | certain |
| g1-g3 | Three stories still have the three-file layout (`.story.shared.py`, `.story.domain.spec.py`, `.story.server.spec.py`): See Rules Under Node, Act On Violations In The Violations Window, Read Violations In The Violations Window | `story_tests/interact-with-knowledge-graph-using-ui-components/...` (9 files) | `AGENTS.md` story test layout | small each (StoryTests card acb241b91d98) | certain |

Also: the story *Refactor KG App To Use Practice Model Shaped UI Components* (`.context/story-map.md` 2365) has no scenarios and no commit, and *Generate Base UI Components For Knowledge Graph Nodes* (862) neither.

## File Explorer (`panel/apps/file_explorer`, `app/shared/files`)

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | The file list is drawn by its own view, not built from `FileListViewGenerated`, and the model does not say it started from it | `panel/apps/file_explorer/file-list-view.tsx` | `read-files-through-the-file-manager`; `views-are-kept-source` | medium | likely |
| b1 | Posts `/cdd/progress` itself every 400 ms | `app/shared/files/files-graph.ts` 19-21, 142 | `report-progress-on-long-calls` | small | certain |
| c1 | A third reader of the graph's trees: reads the trees and every open branch again whenever the listed files, areas or patterns change | `app/shared/files/files-graph.ts` 72-130, 222-250 | gap G1 | large (same move as Knowledge Graph c1) | certain |
| c2 | A third store of open entries (`graph.openNodes` in the page's store) | `app/shared/files/files-graph.ts` 214-245; `files-state.ts` 37-44 | gap G1; `view-state-lives-in-the-domain` | medium | certain |
| c3 | Its own loading words ("Reading the session's graph…", waiting for files) | `panel/apps/file_explorer/files-graph-view.tsx` 256-258 | gap G1 | small | certain |
| c4 | Fixed (card b4ff53a63098): a return to the window reads nothing (69a450f53); what an edit changes comes through the page's one held call on `session.graph_changes_after`, which names the nodes the change log holds and, under `files_changed`, each file the Content Viewer shows whole that holds another version than it read, such as one a chat's editor wrote outside the node tools (`GraphChangesFollowed`, `ShownContentFollowed.shownWhole`) | `space/session/files/session_explorer.py` `graph_changes_after`; `harness/installation/templates/typescript/harness/graph/graph-changes-followed.ts` | gap G1 | none left | certain |
| d1 | Rename goes through the Knowledge Graph's `NodeNameView`, not through the base node view the row is drawn on | `panel/apps/file_explorer/files-graph-view.tsx` 11, 76 | Generated views: the base holds a field's edit | small (same move as Knowledge Graph d3) | certain |
| e1 | Which files each "files shown" choice lists (All, Changes) is worked out in the page | `app/shared/files/file-bar.ts` 104-110 | `domain-lives-in-python` | small | certain |
| e2 | The page keeps a store of what is chosen, pressed, followed and filtered (`FilesState`), a view model the architecture forbids. The person allowed presentation state there on 2026-12-16 ("that belongs there", commit 4e5d0d0c7); chosen nodes and the filter are not presentation | `app/shared/files/files-state.ts` 56-118 | `view-state-lives-in-the-domain` | large | likely |

(f): no exception; failures go to the panel's icon through `notices.fail` and `PanelSavingView`. (g): no three-file story tests under `story_tests/review-generated-work-in-file-windows`.

## Content Viewer (`panel/apps/content_viewer`, `app/shared/files/chosen-nodes.ts`, `app/shared/source`)

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | A file's text is shown by the page's own `SourceView` (282 lines), not built from `SourceViewGenerated`, and the model does not say it started from it | `app/shared/source/SourceView.tsx` | `read-files-through-the-file-manager`; `views-are-kept-source` | large | likely |
| b1 | Posts the page-files route by hand, and the server answers it with a route of its own | `app/shared/files/page-frames.ts` 45; `app/server/files-routes.ts` 160 | `one-class-per-object` | small | certain |
| c1 | Reads a chosen node's lines and parts itself, and reads them again every 2 s while a comment is with the chat, and on focus | `app/shared/files/chosen-nodes.ts` 366-400, 418-427; `session-comments.ts` 59; `files-page.ts` 136 | gap G1 | medium | certain |
| c2 | Decides which parts open and which stay folded on a first read, and keeps them in the page's store | `app/shared/files/chosen-nodes.ts` 299-302, 379-395 | gap G1; `view-state-lives-in-the-domain` | small | certain |
| d1 | Rename goes through the Knowledge Graph's `NodeNameView`, not the base view the part is drawn on | `panel/apps/content_viewer/chosen-nodes-view.tsx` 10 | Generated views | small (same move as Knowledge Graph d3) | certain |
| e1 | Decides which file a node shows from: tries the node's own lines, else its ranges in the listed files, and matches a graph file to a listed file by how its path ends | `app/shared/files/chosen-nodes.ts` 245-254, 311-317 | `domain-lives-in-python`; the graph-identity rule (join by identity, never by name) | medium | certain |
| e2 | The chosen nodes are kept in the page's store, not on a Python object, though the windows hub in Python already holds the selection for sync | `app/shared/files/chosen-nodes.ts` 61-240; `files-state.ts` 91-97 | `view-state-lives-in-the-domain` | medium | likely |
| f1 | "The page's own scripts, styles and images could not be reached" is drawn in the pane | `panel/apps/content_viewer/file-view.tsx` 184 | the person, 2026-12-17: errors on the panel | small | certain |
| (f2) | A rendering problem, such as JSON that is not valid, is drawn in the pane; this is likely the file's content, not a failure, so it is not counted | `panel/apps/content_viewer/file-view.tsx` 196 | | | guess |
| g1-g4 | Four stories still have the three-file layout: Fold And Mark Code In Source View, Open Links In Place In Content Viewer, Read Files In Source View, Show Callouts Beside Content | `story_tests/read-files-in-content-viewer/...` (12 files) | `AGENTS.md` story test layout | small each (StoryTests card 3cdd95e037ef) | certain |

## Story UI (`panel/apps/story_ui/story-map`)

(a) holds: every card is drawn on `StoriesNodeViewGenerated` (`story-map-views.tsx` 1637, 1680, 1742, 1829, 2135), and `StoryMapClient` composes the generated client (`story-map-client.ts` 102-113).

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| b1 | Its own api, `StoryMapApi`, now built on the shared `BrowserApi` (`@cdd/cdd-browser-api`, f31b09e2f), which keeps the one rule for calling again after a restart; left in it: the Story UI's own list of read routes and its refusal | `story-map/story-map-api.ts` | the card's (b) | small | certain |
| b2 | Posts `/cdd/progress` itself every second | `story-map/story-map-progress.tsx` 18, 44 | `report-progress-on-long-calls` | small | certain |
| c1 | Reads the whole map again every 2 s, skips while an edit is out, and drops an answer the same as the last | `story-map/story-map-views.tsx` 63, 115-160; `story-map-client.ts` 518-530 | gap G1 | medium | certain |
| c2 | Closed (card 1fdf43015170, F1): a story's scenarios files are read beside the map by the base's `RootsReadBeside` (template `harness/graph/root-reading.ts`), the Stories part in `cdd_guidance/practices/stories/web/scenarios-files.ts`; the page only provides `ScenariosFilesContext` | none in the page | gap G1 | done | certain |
| c3 | Its own loading words ("Loading story map…" before the first read only; catching up) | `story-map/story-map-views.tsx` 118-150; `story-map-api.ts` 59-61 | gap G1 | small | certain |
| c4 | Keeps open cards (`useExpandedNodes`), folds in browser storage and Show Scenarios in the page | `story-map/story-map-views.tsx` 253-260, 275, 858-880 | `view-state-lives-in-the-domain`; gap G3 | medium | certain |
| d1 | Names its nodes through the base's `NodePlaces`, which its page's sending lets go once a read lands holding every edit, places of nodes added and adds refused included; which nodes are saving is kept by the sending too (`isSaving`), and an answer draws every node where the record names it (`namedNow`); the page's own `savingPaths`, `settledOn` and `repathed` are gone (card 5257b958bc64, second judge fault 2). Left in the page: what each edit draws on the map (`story-map-shown-edits.ts`, group 2 S1) and a node added then moved into place as two edits (B7) | `story-map/story-map-client.ts` 135, 337-415; `story-map-shown-edits.ts` | `node-edits-drawn-at-once` | medium | certain |
| d2 | Done 2026-12-18 (card f997629e01a8): a drop after the last sibling is one `move_after` | | | | |
| e1 | Whether a card shows its Scenarios section is worked out from the node types the panel passes; opened on its own, the Story UI reads no stage choice at all | `cdd_guidance/practices/stories/web/map-framed.ts` (the messages from the guidance page, moved there from the app's `story-map-framing.ts`, card b4ff53a63098); commit a3ab96555 | `domain-lives-in-python` | small | likely |
| f1 | Opened on its own, it draws its own failure band with Retry; framed in the panel it hands failures to the icon | `story-map/story-map-views.tsx` 2321-2333, 2458, 2608 | the person, 2026-12-17 | small | certain |
| g1 | A story test pair sits in `story-map-client.spec.tsx` (about 577-675), not in its story's folder | `story-map/story-map-client.spec.tsx` | `AGENTS.md` story test layout | small | likely (from the lead's note on card 94f387d8c276, not read again) |

## Guidance panel's own functions (stages, practices, formats, rules, error icon, comments, session, panes, Node Editor)

The panel reaches every object through its generated client (`app/guidance-panel.ts` 18-51, `panel-panes.ts`, `panel-patterns.ts`, and the base's `space/session/selection-followed.ts`) and tells every failure to the error icon through `PanelCalls.attempt` (`panel-calls.ts` 20-31).

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | The panel's views are written by hand and none is built from `{Object}ViewGenerated`; the model does not say which each started from | `app/guidance-panel-view.tsx`, `pattern-toggles-view.tsx`, `right-panel-view.tsx`; `harness/panes/app/pane-toggles-view.tsx` | `views-are-kept-source` | small (a model note) | guess |
| b1 | The right panel posts `/cdd/progress` itself every 400 ms | `app/right-panel.ts` 30, 98-104 | `report-progress-on-long-calls` | small | certain |
| b2 | Each part keeps a copy of the last answer (`PanelPanes.shown`, `GuidancePanel.openSession`) instead of reading the client through `use{Object}` | `app/panel-panes.ts` 12, 64-67; `app/guidance-panel.ts` 32 | `views-share-the-client-state` | small | likely |
| c1 | Reads where fixes are sent every 2 s | `app/panel-fix-sending.ts` 7, 31-33 | gap G1 | small | certain |
| c2 | Reads the panel again on every window focus | `app/guidance-page.tsx` 41 | gap G1 | small | certain |
| c3 | Window sync polls the hub every second and keeps the window's id in session storage | `harness/installation/templates/typescript/harness/windows/window-sync.ts` (was `app/shared/sync/window-sync.ts`) | gap G1 | medium | certain |
| d1 | The Node Editor's Rename and Add Child are its own copies, beside the generated whole view it draws | `panel/apps/node_editor/node-editor-view.tsx` 38-87 | Generated views: the base holds add and a field's edit | small (same move as Knowledge Graph d3) | certain |
| e1 | Splits rule keys in the page to find a practice's fidelities | `harness/installation/templates/typescript/space/session/selection-followed.ts` (moved to the base by card b4ff53a63098) | `domain-lives-in-python` | small | likely |
| f1 | The right panel draws "The report was not read" and the report's problems in the pane | `app/right-panel-view.tsx` 41-49 | the person, 2026-12-17 | small | certain |
| g1-g10 | Ten story folders still have the three-file layout (23 files): Comment On Any Window, Show Only Chosen Practices And Patterns In Every Open UI, Toggle Practices And Patterns, Count Violations, Open Violations Window, Toggle Rules And Violations, Show Only Chosen Stages And Fidelities In Every Open UI, Open Any UI, Send Work To Chat, Work In A Session | `story_tests/interact-with-generated-content-using-guidance-panel/...` | `AGENTS.md` story test layout | small each | certain |

## Gaps in the architecture document itself

These are not exceptions in the code: the document says nothing, so every pass that followed it stopped at drawing and saving a node.

| # | Gap | Where it would go |
|---|---|---|
| G1 | Nothing says who reads a node's children (only when it is opened), who follows the session's graph changes, what a node says while it is read, or who keeps open and folded state. `NodeView` takes one node and a `read` of that node only. | *Generated views* and *Node edits are drawn at once* |
| G2 | Nothing says where an edit's file and path come from: the graph's last answer for that node, kept by the base, never built by the page. | *Node edits are drawn at once* |
| G3 | *State stays behind the tool* allows a person's saved layout outside CDD, and the person allowed page state on 2026-12-16; nothing says which state is layout (widths, theme) and which is the node's (open, chosen, filtered). | *State stays behind the tool* |
| G4 | Nothing says an application has one page api (`CddApi`); since f31b09e2f the guidance page and the Story UI share one rule for calling again after a restart (`BrowserApi`), and only the board keeps its own (`BoardApi`). | *Reaching the domain from outside Python* |
| G5 | *Node edits are drawn at once* still says the pane shows "why it was not saved", where the person, 2026-12-17 and 2026-12-18, wants every failure on the panel's error icon only. | *Node edits are drawn at once* |

## Why this is the third time

What each earlier pass moved, what it left, and why.

1. **The architecture audit, card 412b68f95be9** (2026-12-16, `.sessions/graph-fixes/architecture-audit.md`). Four reviewers found 64 violations. It moved: generated clients for every practice (4c1b8284a), typed batch edits with no tool names (fcb9b84c9), node kinds generated from Python (e8bc8bed4), the shared sending moved beside the graph's client (b76ae53de), the base view's override parts (5e24524ae), the Story UI's cards and lanes on the Stories base view (e6a397104, 945f5913d), its adds through `graph.batch` (e72244a6b), its folder under `client/` (d325a5f90), and several panel decisions into Python (b6e7d3459, 06b8d983a, 3c5ff6cfe, 0d686533a). It left the rest because its own second pass, "checked against the pattern", called them allowed: the Story UI's own api and page classes, progress read by address, patching the drawn trees, and layout in browser storage were "not violations", since the architecture document allowed or did not mention them.
2. **Refactor File Explorer and Content Viewer To Use Practice Model Shaped UI Components** (cards 7ad9a37245f6, 035ec6a4224a, dc58ece46da3: 76d23a9a3, b417d86a0, a8e5d3261, 534a4d698, 29386446d). Their scenarios asked only that a row or a part be drawn on its practice's base view and that ✕ remove it. The rows were wrapped in the base view with `node={ isRead: true }`, so the base reads nothing and draws the page's own row; the reading, open state and refresh stayed in the page, and the story tests passed.
3. **Refactor KG App To Use Practice Model Shaped UI Components** was never worked: no scenarios and no commit. So the Knowledge Graph's tree, the app the others copy from, is the one that does not use the base view at all.
4. **Card b51c78229dde** (6d32c1090) added double-click rename as a new view in the Knowledge Graph's folder and lent it to three panes, beside the base, not in it.
5. **Decouple UIs** (card 0f46b460247a, 9838b8344; ac1b33406) was about window sync and the story test layout, not node views.
6. **Commit 4e5d0d0c7** (2026-12-17) wrote into the guidance page's model that the Files store, the file bar's width and the tree's open entries belong in the page, on the person's 2026-12-16 "that belongs there". The person's 2026-12-18 words now ask for open state in the generated view, so that line of the model is out of date.

The common reason: the architecture describes how a node is drawn and saved, and nothing else (G1, G2). Each pass followed it, checked that a node was wrapped in the base view and an edit went through the shared sending, and stopped. Robots also read the architecture once a session, not before every card; the robot brief says so since 42503ca59.

## Slices proposed, in order, about an hour each

1. **Write the missing part of the architecture and the stories' scenarios** (G1-G5; scenarios for *Generate Base UI Components For Knowledge Graph Nodes* and *Refactor KG App To Use Practice Model Shaped UI Components*), so the refactor has something to be checked against. No code.
2. **Edits in the base, with the graph's place** (the person said yes to "edits first"): the base node view keeps the node's file and path from the graph's last answer and holds add, rename, remove and move; the Knowledge Graph's tree entries are drawn on their practice's base view; the File Explorer, the Content Viewer and the Node Editor use the same; `placeOf`, `besidePlace` and `node-edits.ts`'s own views go. Clears Knowledge Graph a1, d1, d3, File Explorer d1, Content Viewer d1, panel d1.
3. **One drop, one call**: a Python move that puts a node after the last sibling, used by both the Knowledge Graph and the Story UI. Clears Knowledge Graph d2, Story UI d2.
4. **One tree reading in the base**: children read when a node opens, open state by node path, loading words on the node; the Knowledge Graph's `ExplorerFilter` reads and the File Explorer's `FilesGraph` use it; `OpenEntries` and `openNodes` go. Clears Knowledge Graph c1, c4, c5, File Explorer c1-c3.
5. **One following of graph changes for every pane**: `GraphChangesFollowed` moves to the base; the Story UI's 2-second read, the Content Viewer's 2-second read and the focus reads go. Clears Knowledge Graph c2, c3, Story UI c1, Content Viewer c1, File Explorer c4, panel c1-c2.
6. **The Story UI on the same reading**: the map's structure and each scenarios file read through the base; `madeAs` and `pathNow` go. Clears Story UI c2-c4, d1.
7. **Python answers the filters and the counts**: the trees come back kept to the chosen types and practices, the files shown are listed by Python, the Content Viewer's file choice goes. Clears the (e) lines. Done in card b4ff53a63098: `pathOf` and `changedBy` are removed, and Python names each node's file from the project.
8. **Progress and failures**: every page draws progress with `ProgressViewGenerated`, and every pane's failure goes to the error icon. Clears the (b) progress lines and the (f) lines.
9. **Story tests in the CDD layout** for the panel's ten folders; the Knowledge Graph's and the Content Viewer's are on StoryTests' cards already.
