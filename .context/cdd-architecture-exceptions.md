# Exceptions to the CDD architecture in the four apps and the guidance panel

Each line is a place where the code still goes against `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`, checked against the code on 2026-12-18 (card 48669ed1404d). A line comes off this list when its exception is fixed. Each says what the page does in plain words, the file and line, the part of the architecture it goes against, how big the move is (small: under an hour; medium: about an hour; large: several hours), and how sure the finding is.

The seven checks:

- **(a)** every node drawn through the generated base node view and the practice's generated views
- **(b)** reads through the generated typed client: no tool called by name, no hand-written api
- **(c)** reading children, refreshing, following graph changes, loading words, open and folded state kept by the base or Python, not by the page
- **(d)** every edit through the one shared sending, with the path and file the graph gave, none built in the page
- **(e)** no decision or state in TypeScript that Python should answer (filters, counts, which file a node shows from, what is hidden)
- **(f)** failures told on the panel's error icon only
- **(g)** story tests in the CDD layout (`AGENTS.md`: one `{story}_story.test.py` per story, page tests `*.story.ui.test.tsx`, all in `story_tests/<epic>/<sub-epic>/`)

Paths below are from the repository root. `app/` means `panel/apps/guidance_panel/`; `base/` means `harness/installation/templates/typescript/harness/graph/`, the base components every practice shares; `stories-web/` means `cdd_guidance/practices/stories/web/`.

## Counts

| App | (a) | (b) | (c) | (d) | (e) | (f) | (g) | Total |
|---|---|---|---|---|---|---|---|---|
| Knowledge Graph | 1 | 0 | 1 | 0 | 2 | 1 | 0 | 5 |
| File Explorer | 1 | 0 | 3 | 1 | 2 | 1 | 0 | 8 |
| Content Viewer | 1 | 1 | 2 | 0 | 1 | 1 | 0 | 6 |
| Story UI | 0 | 1 | 1 | 1 | 1 | 0 | 1 | 5 |
| Guidance panel's own functions | 1 | 1 | 2 | 1 | 1 | 1 | 10 | 17 |
| **All** | **4** | **3** | **9** | **3** | **7** | **4** | **11** | **41** |

(g) counts story folders, one each, not files. Five gaps in the architecture document itself are listed at the end.

## The causes most exceptions share

1. **Python does not answer the filters and the counts.** The trees kept to the chosen types, when counts are read again, which files a file bar lists, whether a card shows its scenarios and a practice's fidelities are worked out in TypeScript (Knowledge Graph e1 and e2, File Explorer e1, Story UI e1, panel e1). Certain.
2. **State kept beside the tool's answer, or read again on a timer.** The chosen nodes, the File Explorer's store and the nodes it keeps, the source view's reached nodes, where fixes are sent and the windows hub (File Explorer c2 and e2, Content Viewer c1 and e1, panel c1 and c2). Certain.
3. **The old three-file story test layout** in the guidance panel's five story folders left (panel g1-g10). Certain.

## Knowledge Graph (`panel/apps/knowledge_graph`)

The Knowledge Graph's tree does not draw its entries on the practice's generated base view: `NodeGraphViews.baseViewOf` is used only by the File Explorer and the Content Viewer.

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | Each tree entry is drawn by the page's own `TreeNode` around the base's `NodeGraphView` (edit buttons, drag and drop), not on its practice's generated base view | `panel/apps/knowledge_graph/graph/GraphView.tsx` 94-128 | Generated views: each application's view builds on its practice's base view; `adapter-is-generated` | large | certain |
| c1 | Says "Opening X…" itself while an entry's children are read | `panel/apps/knowledge_graph/graph/GraphView.tsx` 101, 132, 150-155 | gap G1 | small | certain |
| e1 | Which entries of the trees show is decided in TypeScript. Python reads the trees once, whole, every node of the practices switched on (`SessionGraph.viewed_whole`), and says on each entry what decides it: its node's type, the files it is read from and written in and their format groups (`files`, `format_groups`), and for a closed entry the types, practices, format groups and up to 24 files below it (`below`, *EntriesBelow*). The base's `TreesKept` (`ExplorerTrees.keptTo`, `choiceOf`, `belowChosen`) then keeps each entry whose type, files and format groups are among those the guidance panel's `graph_filter` names, a Practice or Area entry only as the way to one, and a closed entry while what lies below it may hold one, for both the Knowledge Graph (`ExplorerFilter.shownTrees`) and the File Explorer's graph (`FilesGraph.showTrees`). It stays in TypeScript because a press of a stage, a format or a file must show at once with no call: a read per press took 8 to 25 s on this repository (card 9b39e3b56078). Python still decides what each type, format and file choice means (`GuidanceSelection.graph_filter`); the page only asks membership | `base/explorer-trees.ts` 149, 275, 287, 351 | `domain-lives-in-python` | medium | certain |
| e2 | When violation counts are read again is decided in TypeScript (`owesCounts`, `isCountsOwed`) | `base/node-tree.ts` 183-191, 245-246 | `state-lives-behind-the-tool` | medium | likely |
| f1 | A refused edit is said beside the node in the tree (`RefusalView`) | `base/node-graph-view.tsx` 66-73; `base/node-name-view.tsx` 32 | `fail-loud-on-mcp`, against failures on the panel's error icon only | small | certain |

Also: the story *Generate Base UI Components For Knowledge Graph Nodes* (`.context/story-map.md` 800) has no scenarios file.

## File Explorer (`panel/apps/file_explorer`, `app/shared/files`)

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | The file list is drawn by its own view, not built from `FileListViewGenerated`, and the model does not say it started from it | `panel/apps/file_explorer/file-list-view.tsx` | `read-files-through-the-file-manager`; `views-are-kept-source` | medium | likely |
| c1 | Draws its own loading words ("Reading the session's graph…", waiting for files), beside the base's own for a tree read | `panel/apps/file_explorer/files-graph-view.tsx` 263-264; `base/tree-read-shown.ts` 36 | gap G1 | small | certain |
| c2 | The Files store keeps nodes the session read, in five members of its state: a linked file, the graph view's trees, the open file, the files open beside it, and the members each file reaches, filled by `FileMembers.read` (`file-members.ts` 38). An open file holds nodes because each step's callout carries the node it calls (`SessionFileData.steps`, `StepCalloutData.target`) | `app/shared/files/files-state.ts` 18, 25, 66, 86, 90 | `state-lives-behind-the-tool`; `app-holds-page-and-layout-only` (a store of nodes) | large | certain |
| c3 | A file or folder is added to an area through the session's client in the app, whose answer names the nodes added (`AreaFileAddedData.added`); the page keeps none of them and shows only what the session said, so this may be the panel's own function, which the check cannot tell from a read (gap G6) | `app/shared/files/session-areas.ts` 33 | `app-holds-page-and-layout-only` (a read of nodes in an app) | small | guess |
| d1 | A node's remove is sent through the graph's generated client in the app (`FilesGraph.removed`), not by the base | `app/shared/files/files-graph.ts` 232-238 | `app-holds-page-and-layout-only` (a call of a node's generated client in an app) | small | certain |
| e1 | Which files each "files shown" choice lists (All, Changes) is picked in the page from the flags Python answers | `app/shared/files/file-bar.ts` 105-109 | `domain-lives-in-python` | small | likely |
| e2 | The page keeps a store of what is chosen, pressed, followed and filtered (`FilesState`). Presentation state is allowed there; chosen nodes and the filter are not presentation | `app/shared/files/files-state.ts` | `view-state-lives-in-the-domain` | large | likely |
| f1 | A second rule of telling the chat of a failure once: `FilesNotices.tellChat` sends a failure each time `FailureFixes.show` says the page shows it anew, beside the base's `ChatToldFailures`, which every other page holds. It stays because `ChatToldFailures` also watches how the chat's fix comes along (`FailureFixWatch`) and tells a failure met again once each `tellAgainAfterMs`; the Files pane draws no fix stages, and its failures stay told while they show, so holding the base would read fix stages nobody draws. It comes off when the base splits telling once from watching the fix | `app/shared/files/files-notices.ts` 30, 44 | `one-class-per-object` (one rule of telling the chat once) | medium | certain |

## Content Viewer (`panel/apps/content_viewer`, `app/shared/files/chosen-nodes.ts`, `app/shared/source`)

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | A file's text is shown by the page's own `SourceView`, not built from `SourceViewGenerated`, and the model does not say it started from it | `app/shared/source/SourceView.tsx` | `read-files-through-the-file-manager`; `views-are-kept-source` | large | likely |
| b1 | Posts the page-files route by hand, and the server answers it with a route of its own | `app/shared/files/page-frames.ts` 45; `app/server/files-routes.ts` 160 | `one-class-per-object`; `app-holds-page-and-layout-only` (a route posted by hand) | small | certain |
| c1 | The source view keeps the nodes it reached in a store of its own | `app/shared/source/reached-members.ts` 15 | `state-lives-behind-the-tool`; `app-holds-page-and-layout-only` (a store of nodes) | small | certain |
| c2 | The open file, with the nodes its steps call, is read in the app through the session's client (`FileCallouts.file` and `FileCallouts.source` calling `session.file`), not by a base component | `app/shared/files/file-callouts.ts` 28, 34 | `app-holds-page-and-layout-only` (a read of nodes in an app); `read-files-through-the-file-manager` | medium | certain |
| e1 | The chosen nodes are kept in TypeScript (`ChosenNodes`, `ChosenInPanes`), not on a Python object, though the windows hub in Python already holds the selection for sync | `base/chosen-nodes.ts` 115; `app/shared/files/chosen-nodes.ts` 14 | `view-state-lives-in-the-domain` | medium | likely |
| f1 | "The page's own scripts, styles and images could not be reached" is drawn in the pane | `panel/apps/content_viewer/file-view.tsx` 175 | failures on the panel's error icon only | small | certain |

A rendering problem, such as JSON that is not valid, is drawn in the pane (`file-view.tsx` 191); it is the file's content, not a failure, so it is not counted.

## Story UI (`panel/apps/story_ui`, `stories-web/`)

Every card is drawn on the Stories practice's generated base view, and the Stories sub-type `StoryMapClient` (`stories-web/story-map-client.ts` 35) builds on the base's `RootShownWhole`, holding the generated `StoryMapClientGenerated`.

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| b1 | Its own api, `StoryMapApi`, built on the shared `BrowserApi`, with the Story UI's own list of read routes and its refusal | `stories-web/story-map-api.ts` 83 | `one-class-per-object` | small | certain |
| c1 | Its own loading words ("Loading story map…", catching up), drawn in the Stories presentation | `stories-web/story_ui/story-map-canvas.tsx` 66, 115 | gap G1 | small | certain |
| d1 | A node added then moved into place is sent as two edits | `stories-web/story-map-client.ts` | `node-edits-drawn-at-once` | medium | likely (not read again since it moved from the app) |
| e1 | Whether a card shows its Scenarios section is worked out from the node types the panel passes; opened on its own, the Story UI reads no stage choice at all | `stories-web/map-framed.ts` | `domain-lives-in-python` | small | likely |
| g1 | A story test pair sits in `story-map-client.spec.tsx`, not in its story's folder | `panel/apps/story_ui/story-map/story-map-client.spec.tsx` | `AGENTS.md` story test layout | small | likely |

## Guidance panel's own functions (stages, practices, formats, rules, error icon, comments, session, panes, Node Editor)

The panel reaches every object through its generated client (`app/guidance-panel.ts`, `panel-panes.ts`, `panel-patterns.ts`, and the base's `space/session/selection-followed.ts`) and tells every failure to the error icon through `PanelCalls.attempt` (`panel-calls.ts`).

| # | Exception in plain words | File and line | Architecture rule | Move | Sure |
|---|---|---|---|---|---|
| a1 | The panel's views are written by hand and none is built from `{Object}ViewGenerated`; the model does not say which each started from | `app/guidance-panel-view.tsx`, `pattern-toggles-view.tsx`, `right-panel-view.tsx`; `harness/panes/app/pane-toggles-view.tsx` | `views-are-kept-source` | small (a model note) | guess |
| b1 | Each part keeps a copy of the last answer (`PanelPanes.shown`, `GuidancePanel.openSession`) instead of reading the client through `use{Object}` | `app/panel-panes.ts` 12; `app/guidance-panel.ts` 34 | `views-share-the-client-state` | small | likely |
| c1 | Reads where fixes are sent every 2 s | `app/panel-fix-sending.ts` 8 | gap G1; `app-holds-page-and-layout-only` (a read on a timer) | small | certain |
| c2 | Window sync asks the hub once a second for every window, and keeps the window's id in session storage | `harness/installation/templates/typescript/harness/windows/window-sync.ts` 34, 123, 320 | gap G1 | medium | certain |
| d1 | The Node Editor's Rename is a field of its own beside the generated whole view it draws; its Add Child is the base's `NodeAddView` | `panel/apps/node_editor/node-editor-view.tsx` 37-56 | Generated views: the base holds a field's edit | small | certain |
| e1 | Splits rule keys in the page to find a practice's fidelities | `harness/installation/templates/typescript/space/session/selection-followed.ts` 61 | `domain-lives-in-python` | small | likely |
| f1 | The right panel draws "The report was not read" and the report's problems in the pane | `app/right-panel-view.tsx` 42 | failures on the panel's error icon only | small | certain |
| g1-g10 | Four story folders still have the three-file layout (8 files): Count Violations, Open Violations Window, Send Work To Chat, Work In A Session (Open Any UI, Show Only Chosen Stages And Fidelities In Every Open UI, Show Only Chosen Practices And Patterns In Every Open UI, Toggle Practices And Patterns, Toggle Rules And Violations and Comment On Any Window each moved to one `*_story.test.py` on 2026-12-19) | `story_tests/interact-with-generated-content-using-guidance-panel/...` | `AGENTS.md` story test layout | small each | certain |

## Gaps in the architecture document itself

These are not exceptions in the code: the document says too little for the code to be checked against.

| # | Gap | Where it would go |
|---|---|---|
| G1 | The document gives loading, reading again, expanding and collapsing to the base, but does not say a node's children are read only when it is opened, that the words a node shows while it is read are the base's, or how a page follows the session's graph changes. | *Rules*, and *Node edits are drawn at once* |
| G3 | Nothing says which state is a person's layout (widths, theme), which a page may keep, and which is a node's (open, chosen, filtered), which it may not. | *Rules* |
| G4 | Nothing says an application reaches the server through one page api, the base's in `cdd-browser-api.ts`. | *Every way in reaches the same tool* |
| G6 | Nothing says whether an app may make a session edit whose answer names nodes, such as adding a file to an area, and nothing in the Python marks an operation as a read or an edit, so the check takes every operation whose answer carries nodes for a read. | *Rules*, and the Python annotations of an operation |
| G5 | *Node edits are drawn at once* says the pane shows "why it was not saved", where every failure goes to the panel's error icon only; a refusal said once as Not saved beside the edits (card c2edf049b896) is the one case the two agree on. | *Node edits are drawn at once* |

## Slices proposed, in order, about an hour each

1. **Write the missing part of the architecture** (G1, G3-G6) and the scenarios of *Generate Base UI Components For Knowledge Graph Nodes*, so the rest has something to be checked against. No code.
2. **The Knowledge Graph's tree entries on their practice's base view**, with the Node Editor's Rename on the base's field edit. Clears Knowledge Graph a1, panel d1.
3. **Node logic out of the apps**: the File Explorer's remove, the page-files route and the source view's reached nodes go to the base or a generated client. Clears File Explorer d1, Content Viewer b1, c1 and c2. The Files store's nodes (File Explorer c2) follow them, a large move of its own: the base keeps what it reads and the store keeps the paths.
4. **Loading words on the node**: the base's words for a node and a tree that is read. Clears Knowledge Graph c1, File Explorer c1, Story UI c1.
5. **No read on a timer**: where fixes are sent and the windows hub follow the page's one held call. Clears panel c1 and c2.
6. **Python answers the filters and the counts.** Clears the (e) lines.
7. **Failures on the error icon only.** Clears the (f) lines.
8. **Story tests in the CDD layout** for the panel's ten folders and the Story UI's pair.
