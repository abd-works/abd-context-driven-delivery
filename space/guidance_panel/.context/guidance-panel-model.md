# space/guidance_panel

The CDD UIs open together on one page, the *GuidancePage*: the guidance panel is its own pane across the top, part of no other UI, and every other UI is a pane below it, left to right: the CDD Kanban, the Story UI, the File Explorer and Content Viewer, the Knowledge Graph app and the Story Explorer. The page is one application, the master app (`panel/apps/guidance_panel`): one build and one server, with a folder for each UI named by its pane's kind, no frame around any of them, and the code several UIs share in a folder no UI owns (the person, 2026-12-14, in place of an app for each UI). There are no windows or tabs. The panel follows the shape of the domain. Each Python object a person acts on has one view, and that view holds the object's generated client. The client posts to the object's generated routes, which call the object's generated adapter, which calls the object's own MCP tool, which calls the one Python operation of that name. A view of an object that holds other objects draws one view of each of them, so the panel's views nest the way the Python objects do. The Session holds its GuidanceSelection; the selection holds its stages, its practices and its format groups; a practice holds its fidelities and its shared RulesCollection; a fidelity holds its own RulesCollection; and a collection holds its Rules. Each view sits in the package of the Python class it shows, in that package's `app/` folder; this module only composes them. Stories: (E) Interact With Generated Content Using Guidance Panel in `.context/story-map.md`, (E) Arrange Panes among them, (E) Drive Child Windows From A Parent, and (E) Manage Comments And Reviews; thin slice Increment 1, Decoupled And Synchronized UIs, and Increment 15, Comment And Review Management. Every report opens in one *RightPanel*, the column at the right of the page under the panel: a validation report, the list of every pane's errors, and the chat's queued cards, where the person accepts reviews and answers decisions and does nothing else to a card or a robot.

- **Purpose:** give every UI one panel above it, so choosing a session, filtering by stage, practice, pattern, format and rules, sending to a chat, showing and fixing errors, and turning panes on and off behave the same for all of them.
- **Seam (terms):** GuidancePage, GuidancePanel, GuidancePanelView, StoryExplorerPane, RightPanel, RightPanelView, QueuedCardsView.
- **Dependencies (one-way):** space/session, space/session/practices, harness/guidance, space/repo, space/session/fix_sending, tools/error_display, tools/prompt_queue, harness/panes, harness/apps, harness/diagnostics, harness/release.

## Constraint

The page mounts `GuidancePanelView` once, across the top, and each UI below it draws nothing above its own content. Nothing in the panel calls a tool by name or posts to a route by hand: every call is an operation on a generated client (`{Object}ClientGenerated`), which the installer writes from the Python class with its routes and adapter, so the chat bar's `callTool($, 'tool.name')` calls and each app's own copy of a head go away with it. A view changes a field only by calling the operation that changes it, and reads its object through the generated `use{Object}(client)` hook, keeping no copy of its state.

Every pane reads the same session from CDD, so nothing is sent between panes but a notice that something changed: the page follows the Session's version (`Session.after`), and when it moves, the panel reads its objects again and each pane is told, and reads what it shows again. What one pane selected is kept on the Session (`Session.select`), so the panes that follow the parent read it the same way.

## GuidancePage

The *GuidancePage* is the page of the master app (`panel/apps/guidance_panel`), the one application the CDD UIs open in: the GuidancePanel's pane across the top, the PanesView below it, and the RightPanel at the right of the panes, the whole height under the panel, while it is open. The app is built and served once, and keeps each UI in a folder named by its pane's kind, such as `panel/apps/knowledge_graph/`; the page hands the PanesView the view of each. It follows the Session's version and the chat's queue's version while it is open and, when either moves, refreshes the panel, tells every pane and tells the right panel. It is an application class: no Python object stands behind it.

- **Parts.** The page holds the panel, the layout of the panes under it, and the right panel beside them; the panes share the width the right panel leaves.
- **Change notice.** A version older than the one drawn is never drawn, so a late answer never undoes a press. The queue changes without the Session, as a robot starts a step or the person answers in the band, so the page follows the queue's own version too, and every pane redraws its nodes' stage counts from it.
- **Which checkout it shows.** Every call the page makes names the checkout of the session open in it. When the SessionsView opens another session, the page names that session's checkout from then on, and each pane shows that session's content from its start.
- **Presentation state it keeps.** The page keeps how it looks to the one person at this screen, and nothing a tool or another window needs (the person, 2026-12-16: "that belongs there"): the Files app's FilesStore, which holds what the File Explorer and Content Viewer have drawn of the session's answers while they draw it; the file bar's width and word wrap, the Files app's theme (files-theme) and the page's light or dark look (page-look), each kept in the browser's localStorage so a reload keeps them; and the entries the Knowledge Graph's GraphView has opened. Every decision about what the session holds, what is listed, chosen, counted, folded or synchronized is a Python operation the page calls through its generated client; these stay in the page because no agent, tool or other window reads them, and a round trip to Python for a column's width or a theme would slow every drag and press for nothing.
- **Failures of its own calls.** Which failure of the panel's reads of the stages, practices and graph filter is said beside Retry, and when it clears, stays in the GuidancePanel: those reads fail most often when the cdd server cannot be reached, as while it restarts, and a failure that never reached Python cannot be held by a Python object; how a call's failure shows to the person is the application's to decide (cdd_architecture, Contract and failure).

+ GuidancePage(panel: GuidancePanel, panes: PanesView, rightPanel: RightPanel, session: SessionClientGenerated, queue: QueueClientGenerated)
------
+ << composition >> panel: GuidancePanel
+ << composition >> panes: PanesView
+ << composition >> rightPanel: RightPanel
+ << association >> session: SessionClientGenerated
+ << association >> queue: QueueClientGenerated
+ version: number
+ queueVersion: number
----
+ open(): void
	-> SessionClientGenerated.after
	-> QueueClientGenerated.after
+ changed(version: number): void
	// the Session's version moved: the panel reads its objects again, every pane on is told, and the right panel reads again what it shows
	-> GuidancePanel.refresh
	-> PanesView.changed
	-> RightPanel.changed
+ queueChanged(version: number): void
	// the queue's version moved: the page reads the queue again, every pane on is told each node's status from its stageCounts, so each node view draws its counts again, and the right panel reads the cards again
	-> QueueClientGenerated.showWhole
	-> PanesView.changed
	-> RightPanel.changed
+ render(): Element
	-> GuidancePanelView.render
	-> PanesView.render
	-> RightPanelView.render
	-> FailuresPaneView.render

## PageApi : BrowserApi

The page's one way to its server, a class of the base every app holds (`harness/installation/templates/typescript/cdd-page-api.ts`, `@cdd/cdd-page-api`), never extends: the guidance page makes its one `pageApi` (`page-api.ts`) with its app's label, the build it was served from and the reads its own server answers, through the options. Every call names the checkout the page is open on; a read with no answer, or one the cdd server cut off by restarting, is sent again through the few seconds a restart takes; and once a newer build of the server answers, the page is told once that it must be reloaded.

------
----
+ onServerUpdated(listener: (notice: string) => void): () => void
+ post(path: string, body: Record<string, unknown>): Result
+ openOn(project: string): void

## GuidancePanel

The *GuidancePanel* is the view model of the panel's pane. It is made with the generated client of each domain object at the top of the panel, handed in by the page, and keeps them while the page is open. It does no object's work: each operation belongs to the client of the object it changes.

- **Parts.** The GuidancePanel holds the client of each object at the top of the panel; the objects under them, such as the stages, practices, rules and panes, come from those objects' own data.
- **Opening a session.** The GuidancePanel opens the session and hands it to its parts: [PanelPanes](#panelpanes), [PanelFixSending](#panelfixsending), [PanelPatterns](#panelpatterns) and [SelectionFollowed](#selectionfollowed), each making its calls through the one [PanelCalls](#panelcalls), so every failure reaches the error icon and every view is told once a call ends.

+ GuidancePanel(repos: ReposClientGenerated, sessions: SessionsClientGenerated, session: SessionClientGenerated, repo: RepoClientGenerated, health: ServerHealthClientGenerated, version: CddVersionClientGenerated)
	// a panel never shows a part whose client it was not handed

// Parts
------
+ << association >> repos: ReposClientGenerated
+ << association >> sessions: SessionsClientGenerated
+ << association >> session: SessionClientGenerated
+ << association >> repo: RepoClientGenerated
+ << association >> health: ServerHealthClientGenerated
+ << association >> version: CddVersionClientGenerated
+ << composition >> failures: FailureClient[]
	// the failures any pane met, newest first
+ showsGitSync: boolean
	// shown only when the session works on a branch of its own, never on main
+ choiceFailure: string
	// why the choice the panes that show the graph wait on is still missing, in the panel's own words: the failure of its last read; the Knowledge Graph says it beside Retry
+ << composition >> panes: PanelPanes
	// the panes, each on or off and which is the parent
+ << composition >> fixSending: PanelFixSending
	// where every window's messages go
+ << composition >> patterns: PanelPatterns
	// the open session's patterns
+ << composition >> selection: SelectionFollowed
	// the open session's guidance selection, followed, with the graph filter it narrows every view of the graph to
----
+ refresh(): void
	// reads the page's own session again by its name, kept in the page's address, so another page or chat opening a session on the same checkout leaves it as it is
	-> SessionClientGenerated.show
	-> GuidanceSelectionClientGenerated.load
	-> PaneLayoutClientGenerated.load
+ failed(failure: string, context: string, retry: () => Promise<unknown>): void
	// the CddApi hands every call that failed here, so it shows under the panel
	-> FailureClient.describe
+ readMissingChoice(): Promise<void>
	// reads again only what the panes that show the graph still wait on, one read at a time: a call while one runs waits on that one (the Knowledge Graph's Retry, and refresh)
	-> SessionClientGenerated.graphFilter

## GuidancePanelView

The *GuidancePanelView* draws the GuidancePanel as its own pane across the top of the page: the repositories, the session, the git buttons, the guidance selection, the panes' switches, the chat, the apps and the version, then the failures under them. It draws one view for each object at the top of the panel and lays them out; every view below those is drawn by the view of the object that holds it.

At the end of its first line, the panel's top right, it draws the *WordmarkView*: the abd.works wordmark titled CDD Interface, the name of the whole page, so no pane draws a wordmark of its own (the person, 2026-12-16: "belongs on the panel top right; title is CDD Interface").

+ GuidancePanelView(panel: GuidancePanel, rightPanel: RightPanel)
------
+ << association >> panel: GuidancePanel
+ << association >> rightPanel: RightPanel
----
+ render(): Element
	-> RightPanel.openErrors
	-> RightPanel.openQueuedCards
	-> ReposView.render
	-> SessionsView.render
	-> SessionView.render
	-> RepoView.render
	-> GuidanceSelectionView.render
	-> WordmarkView.render
	-> PaneTogglesView.render
	-> FixSendingView.render
	-> ServerHealthView.render
	-> CddVersionView.render
	-> FailureIconView.render

**What each UI removes.** Each UI becomes a pane of the GuidancePage: its page moves into its own folder of the master app, its separate build and server go, and it removes from its own head every function the panel now draws, in the same change, so the page never shows two controls for one operation. The Knowledge Graph's and the File Explorer's heads keep the window sync toggle (`WindowSyncBar`, the base's `harness/windows/window-sync-bar.tsx`, on the window hub of `harness/windows`), one toggle of Parent, Child and Off for the pane's window, until a pane's parent and sync on its title in the PanesView take its place: while that window is the parent, the Content Viewer beside it shows the nodes chosen in it; while it is a child or off, the Content Viewer stays as it is and the pane alone marks the node pressed (`ChosenNodes.chooseIn`, `WindowSync.drives`; the person, 2026-12-15: "you have to set parent and synch on!"; 2026-12-16: "synch is parent, child or off thats it; single 3 way toggle button", then "you knw a toggle nbot a radipo": one button showing the window's sync alone, each press turning it to the next, Parent, Child, Off and round again). A child pane follows a parent pane of the same page by marking, never choosing, since the page's panes share the chosen nodes: the File Explorer marks the file that holds the node the Knowledge Graph app chose (`FilesPage.markFilesOf`), and the Knowledge Graph app marks the nodes the file the File Explorer chose holds (`session.file_nodes`), joined to its tree by practice and path and opened to (`useWindowFollowing`, `places-followed.ts`; card 9a1f2d152e84). Each pane's actions sit on its header's one line, right-aligned before the close button, the sync toggle last, placed by the page's stylesheet alone. The rest of each UI is refactored to this domain-shaped approach later; until then it keeps its own content and the functions the panel does not draw. The chat bar stays in Claude Code, outside the page.

| UI (pane kind) | Removes from its head | Keeps for now |
|---|---|---|
| CDD Kanban (`kanban`), `space/kanban/app/src/kanban/board/` | `HeaderSwitchesView` (Active session only, Send fixes directly); `ChatPickerView`; `HeaderActionsView`'s Graph button and Update; `ServerBandView`, `UnsavedBandView`, `UnreadableBandView`, `BandsView`, `ToastsView`, `PageFailureView` and `PageFailures`, which the board still draws (`board-page-view.tsx`, `page-failures.ts`), since the `FailureView` meant to replace them was never built (see *tools/error_display*); `ViolationsBandView`'s count, replaced by the RulesCollectionView's count | The brand mark, the ticket count, + Ticket (until SessionsView's + Ticket lands), `ChatMessagesView`, the columns and cards with their Handoff and Close |
| Chat bar (`chat-bar`), `harness/chat-ui/pane/hooks/chat-bar/` | `MainChatListsView`, `SessionNameView`, `SessionListView`, `NewSessionFolderView`, `BacklogToggleView`, `TicketChoicesView`, `RepoListView`; the handoff `IconButtonView`; `PushButtonsView` and `PushDialogView`; `StageButtonsView`, `PracticeDotView`, `SessionCardView`, `FormatChipsView` and `formatGlyphOf`; `ServerHealthBandView`, `ServerHealthIconsView`, `ServerHealthPanelView`; `VersionBadgeView` and `UpdateDialogView`; its own `FailureView` and `FailureIconView` (`error-display/failure-view.tsx`), built on its own `FailureClient` and `FIX_STAGES_SAID` (`error-display/failure-client.ts`), which `chat-bar-view.tsx` still draws, and `ProblemView`; every `callTool($, 'tool.name')` they make | `CloseView`, the restart button, `OverlayChipsView` and `OverlayListView` (the graph view's overlays), `ActionButtonView`, `FilesButtonView`, `DebugButtonView`, `RepositoryRequiredView` |
| File Explorer and Content Viewer (`file-explorer`, `content-viewer`), `panel/apps/file_explorer/` and `panel/apps/content_viewer/`, moved from the Files app | `StageTogglesView`, `PracticeTogglesView`, `FormatTogglesView` and `format-chips.ts`, `ScopeTogglesView` (All files, Session files and Changes, now `FilesShownView` beside the formats); the Rules and Cross-file toggles of its head, replaced by the session's choice of rules, one RulesCollectionView for each collection and Cross-file beside the formats, which the page reads as its `chosenRules` (the page's own switches and its `reads` went with them, 2026-12-15); `SendsDirectlyView`, now drawn by the panel (`FixSendingView` on its last line, `app/files-choices-view.tsx`); `FailureBandView`, `FailureFixView`, `FixStageView` and `FailureFixes`; the problem line; its graph view's Filters button and Connector list (`ConnectorFilterView`) | `FilesHeadView`'s title, `WindowSyncBar`, `ViolationsPanelView`, `FormatAlignmentView`. It has no theme toggle: it wears the guidance page's look. |
| Knowledge Graph (`knowledge-graph`), `panel/apps/knowledge_graph/`, moved from `harness/graph/app` | its practice, pattern overlay, node type and rule lists, its Violations switch (its tree shows only the rules the panel's RulesCollectionViews have on, `FilesGraph.rulesShownOf`), and its Filters button with the Connector list (`ConnectorFilterView`); `FolderBar`'s session choice, replaced by SessionsView; its source view, replaced by the ContentViewerView, which shows the nodes chosen in it; `FailureToasts`, gone, and the page's failure list, now the base's `PageFailureList`, which the panel's error icon and failures pane draw (`failures-pane-view.tsx`, each failure in the shared `FailureBandView`); `SiteNav`'s abd.works wordmark titled Knowledge graph, replaced by the panel's WordmarkView titled CDD Interface (2026-12-16) | `SiteNav` with Force reload alone, `WindowSyncBar`, `ExplorerErrorBoundary`, `FixButton`; no filter of its own: its Filters button and Connector list went (the person, 2026-12-15: "you can kill this we dont need connectors any more") |
| Story UI (`story-ui`), `panel/apps/story_ui/story-map/` | `FormatTogglesView`; the ticket scope toggle, replaced by SessionsView's Active session only; `FailureBandView`, replaced by the guidance page's failure pane (`FailuresPaneView`), which `StoryMapFailures` (`story-map-failures.ts`) hands each failure to | `StoryMapToolbar`'s brand and open file, `MapSavingView` (the base node's `SavingView`, which the installer writes into the install's `harness/graph/node-edits-views.tsx` beside the graph's client, or that an edit waits in the change log), `StoryMapFailureView`. It has no theme toggle: the guidance page tells it its look (`data-theme`), and it wears that look. |
| Story Explorer (`story-explorer`), `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html` | Nothing: the explorer draws no head of its own. It becomes a pane through the StoryExplorerPane below. | The whole explorer, as the canvas renders it |

## WordmarkView

The *WordmarkView* draws the abd.works wordmark at the top right of the guidance panel, titled CDD Interface, the name of the whole page. It wears the page's look, the white wordmark on the dark engineering look and the black on the light, and draws again whenever the look changes. It replaces the wordmark the Knowledge Graph pane drew in its own header, titled Knowledge graph.

------
+ look: PageLook
----
+ render(): Element

## RightPanel

The *RightPanel* is the view model of the one column at the right of the GuidancePage, the whole height under the panel, where every report opens: a practice's validation report, the list of every pane's errors, and the chat's queued cards. It shows one at a time: opening another shows it in place of the one shown, and closing it gives the panes the whole width again. It takes the place on the page of the board's side panel for reports (`SidePanelsView`'s report panel) and of the Files app's `ViolationsPanelView`, which leave those apps' heads as the table above says. It is an application class: no Python object stands behind it.

- **What It Shows.** The RightPanel shows nothing, a report, the errors or the queued cards. A report is the violations report of one practice and fidelity, read as data and drawn by the page itself, as every pane is; the errors are the failures the GuidancePanel holds; the queued cards are the chat's queue, all of it, or only the cards about one node when a node's counts opened it.
- **Keeping Up To Date.** When the page says the Session or the queue changed, the RightPanel reads again what it shows, so a step a robot started, a review accepted in the band and a new comment card show without a reload. A read that fails shows that the cdd server is not answering in place of the cards, never the old cards as current, and the next read that answers shows the queue as it stands then.

Built (2026-12-15, card 0ef25ef78b5f): only the violations report (`app/right-panel.ts`, `app/right-panel-view.tsx`). `openReport` reads each file the page lists for the fidelity, every fidelity of the practice for its shared rules, through `session.file` with its rules, and lists the violations of the collection's rules as they come, so the report and the count both come from each file's own read in the live graph, not from the last validation report. The errors and the queued cards are other stories.

+ RightPanel(queue: QueueClientGenerated, progress: FidelityProgressClientGenerated, panel: GuidancePanel)
------
+ << association >> queue: QueueClientGenerated
+ << association >> progress: FidelityProgressClientGenerated
+ << association >> panel: GuidancePanel
// What It Shows
+ shown: string
	// none, report, errors or queued-cards; one at a time
+ node: string
	// the path of the node whose cards it lists; empty lists every card
+ openReport(practice: string, fidelity: string): void
	// the RulesCollectionView's count opens it here, no longer in a window of its own
	-> FidelityProgressClientGenerated.report
+ openErrors(): void
	// the panel's error icon opens it here; the failures stay the GuidancePanel's
+ openQueuedCards(node: string): void
	// empty node opens every card, as the panel's queue button does; a node's stage counts open only the cards about it
	-> QueueClientGenerated.showWhole
	-> QueueClientGenerated.cardsAbout
+ close(): void
// Keeping Up To Date
+ isAnswering: boolean
	// false once a read of what it shows failed, until a read answers again; never the old cards shown as current
+ changed(): void
	-> QueueClientGenerated.showWhole
	-> QueueClientGenerated.cardsAbout

## RightPanelView

The *RightPanelView* draws the RightPanel as the column at the right of the page, the whole height under the panel, with its title and ✕, and under them what it shows: the violations report of its practice and fidelity, or the QueuedCardsView. Failures are not its: they show in the FailuresPaneView, the column right of it. It draws nothing while the RightPanel shows nothing.

+ RightPanelView(panel: RightPanel, fixSending: FixSendingClientGenerated, api: CddApi)
------
+ << association >> panel: RightPanel
+ << association >> fixSending: FixSendingClientGenerated
----
+ render(): Element
	-> QueuedCardsView.render
	-> RightPanel.close

## FailuresPaneView

The *FailuresPaneView* draws the failure pane, the right-most column of the page, the one place the page shows a failure: the page's own failures (the base's PageFailureList, which takes in the guidance panel's, a pane's that stopped drawing, and any nothing caught), and the session files' problem line and failure band, each failure with ✕ to take it off, the files' with Fix, which sends it with its most common causes to the chat. No line or band at the top of the guidance panel or of a pane says a failure (the person, 2026-12-16: "panels should not display failures on the top panel and right most failure panel does that"), and no toast does either: a failure, and "The chat was not told", stay in the pane until the person takes them off. It draws nothing while nothing failed.

A failure met again while it shows is one line with how many times it was met (RepeatCount, in the look every count wears), not a line for each time. A failure the person took off is forgotten, so meeting it again shows it and tells the chat again, since a fault that comes back is still broken (card c6003285135f). Each list keeps its latest 20 failures (the base's `MOST_FAILURES_SHOWN`, which its *FailuresShown* holds for every failure list), so a failure whose words change each time cannot fill the column.

Each line wears the colour and glyph of how far its fix has come, as FailureDashboardView.dc.html draws it (`stageLookOf`, `FixStageGlyph`): red ▲ until it is sent, yellow ⋯ once sent and while the chat fixes it, green ✓ once fixed, blue ↻ or ⬇ while the fix waits on a reload or a reinstall; a page failure takes the stage the chat reports of it (PageFailureList, from the fix stages its ChatToldFailures reads). Each line has Copy for AI, which puts its words on the clipboard to paste to a chat, in place of the Copy for AI the Knowledge Graph tree and the File Explorer graph drew before their failures moved here. The error icon (FailureIconView) takes the colour of the newest failure, the page's or the files', by the order the page met them (the base's `metNext`, `newestTone`), and shows its card on keyboard focus as on a hover. The list is closed once the last failure goes, so the next failure shows on the icon alone until the person presses it (card b51c78229dde, from the review of 00e63b9032e0). The page's own failures are listed the newest on top, as the failure dashboard of Open Failure From Its Icon lists them (card 7dfbc0e6db23).

------
----
+ render(): Element
	-> FailureBandView.render

## QueuedCardsView

The *QueuedCardsView* draws the chat's queued cards in the right panel as the queue page draws them (`queue_page.html`), but as controls on the live queue rather than copied tool calls: in sub-agent mode each robot with its cards under it, else one list, each card with its title, its steps and the decisions waiting on the person. It offers only what the person decides: Accept on a review, and an answer to a question or a review. It offers no way to add, move, remove or reassign a card, or to change a robot, since the band and the lead do those. With no card waiting it says the chat has none.

- **Reviews.** Accept ticks a [human review] or [review summary] step through the step's own operation, as the band's tick does; a review already accepted in the band is refused, and the view then shows the step as done.
- **Decisions.** An answer goes to the card through its own operation, kept there with its date and waiting among the queue's answers to deliver until the band sends it on to the card's robot or the lead; an answer of only spaces is refused, and the question stays waiting.

+ QueuedCardsView(queue: QueueClientGenerated, node: string, api: CddApi)
------
+ << association >> queue: QueueClientGenerated
+ node: string
+ render(): Element
	// each robot with its cards, or one list, each card with its title, steps and waiting decisions; with none waiting, that the chat has none
// Reviews
+ accept(item: string, step: number): void
	// a review already accepted in the band is refused, and the step then shows as done
	-> ItemStepClientGenerated.reviewDone
// Decisions
+ answer(item: string, step: number, answer: string): void
	// an answer of only spaces is refused, and the question stays waiting
	-> ItemClientGenerated.answerFromPanel

## StoryExplorerPane

The *StoryExplorerPane* makes the story explorer a pane of the GuidancePage as well as a page of the rendered design canvas. It wraps the explorer the canvas renders, unchanged: a step group the reader selects is kept on the Session as its selection, and when the page tells it the Session changed while its pane follows the parent, it moves the explorer to the story, scenario or step the parent selected. The canvas and the pane draw one explorer, and only the StoryExplorerPane knows about the other panes. It is an application class: no Python object stands behind it.

- **Selection.** A step group selected in the explorer is kept as the selection's node ids (the step nodes' identities); a selection that names a story, a scenario or a step moves the explorer there by identity through its `go`, never by name, and one that names none leaves it where it is.

+ StoryExplorerPane(pane: PaneClientGenerated, session: SessionClientGenerated, explorer: StoryExplorerView)
------
+ << association >> pane: PaneClientGenerated
	// kind story-explorer
+ << association >> session: SessionClientGenerated
+ << composition >> explorer: StoryExplorerView
----
+ select(place: StoryPlace): void
	// the explorer's own selection, by identity and place
	-> SessionClientGenerated.select
+ changed(): void
	// only while its pane follows the parent and is not the parent itself
	-> StoryExplorerView.go

## StoryExplorerView

The *StoryExplorerView* is the story explorer the UX practice renders into each canvas version (`explorer.dc.html`), loaded as it is: the live screen on the left and the story hierarchy on the right. The pane drives it through the same `go`, given a StoryPlace, that the canvas's screens call, and hears its selection through one callback, so the explorer itself does not change.

+ StoryExplorerView(canvasVersion: string, onSelect: (place: StoryPlace) => void)
------
+ canvasVersion: string
----
+ go(place: StoryPlace): void
+ render(): Element
---<<composition>>--> StoryPlace

## StoryPlace

The *StoryPlace* is where the explorer stands: the story and scenario by identity, the row of an outline's examples and the step group, the place one selection names and one `go` moves to. A value, so a place is passed whole and compared whole.

+ StoryPlace(story: string, scenario: string, row: number, group: number)
------
+ story: string
+ scenario: string
+ row: number
+ group: number

---

## NodeEditorPane

The *NodeEditorPane* is the Node Editor, a pane of the GuidancePage in its own folder (`panel/apps/node_editor`), reached from every pane: it edits the node chosen last in any pane (`ChosenNodes.edited`), drawn by its practice's generated whole view (*NodeEditorView*), with a box only for a value the page can read or one that can be added, and Add Child To, and no Remove, which stays on the tree. Edit on a node in the Knowledge Graph's tree, the File Explorer's graph list or the Content Viewer chooses it and turns the pane on (`ChosenNodes.edit`); with no node chosen it says to choose one. An edit it makes is drawn at once on the chosen nodes the Content Viewer shows (`ChosenNodes.shown`), such as a rename's new name, and taken back there when it fails; it is sent through the page's one sending of edits (`FilesPage.edits`, a *PageSending*), which every pane showing nodes joins with its own drawing: the Knowledge Graph's tree, the File Explorer's graph list and the chosen nodes the Content Viewer shows, so the edit is drawn on each at once and kept or taken back by the graph's answer; the Node Editor says Saving, Saved or why an edit was not saved under the node (`ChosenNodes.editorSending`, the shared `SavingView`), as the Content Viewer says its own (`ChosenNodes.viewerSending`), and the chosen nodes are read again once any edit of the page answers. Its Rename goes through `graph.batch` with the node's own rename tool (`renamed`, `NodeViews.tools`), and the answer's changed node (`EditAnswered.changed`) takes the old one's place on the tree (`ExplorerTrees.withReplaced`) and in the Node Editor and the chosen nodes (`ChosenNodes.nodeChanged`), so a second rename names its new path (GitHub #271). It is an application class: no Python object stands behind it (the person, 2026-12-15: "I would make the node editor a separate panel; ... we should be able to get at it from any UI, not just the KG").

## NodeGraphView

The *NodeGraphView* holds the edits on one entry of the Knowledge Graph's tree (`node-graph-view.tsx`, a base template in `harness/installation/templates/typescript/harness/graph/`, written into `@cdd/harness/graph/` by every install, card 17d7688e8ff0), each through the node's generated client, by the kind its Python class declares (*NodeGraphViews*, the base's `node-graph-views.tsx`, filled by each pane's `practice-node-views.ts`, registering each practice's generated `{practice}-node-kinds.tsx`, card b6c24c27fc18): the ✎, titled Edit and the node's name, which shows the node in the Node Editor, where it is renamed (*NodeEditorView*'s Rename field; the person, 2026-12-16: "why is the word edit at the end of every title? we have an edit image", so the word Edit and the second ✎ that renamed in place went; a double-click on the name renames it in place, *NodeNameView*); remove (✕, asked first, on a node whose tools remove it, which a UX map's do not), sent through `graph.batch` with the node's own remove tool as a rename is (`removed`), which, once answered, lets the node and every node under it go from the Node Editor, the chosen nodes and what every pane marks, each found by the path it was pressed with or read at, a node still being read included (`ChosenNodes.nodeRemoved`), so the Node Editor says to choose one, while a remove the graph refuses or that fails tells nothing and the Node Editor keeps the node (card d0bd7ea6b8b4); and the + of Add Child To, offering each child the class declares (`child_kinds`, under `child_labels`, such as Sub-epic). A practice's root or an area of it, such as the Story Map, whose node no client edits, shows a + too when the graph says what can be created there (the entry's `creations`, *NodeCreationsView*): it asks for the name and sends the node tool the graph names, such as `story-map.new_epic` on the story map, through `graph.batch` (the person, 2026-12-16: "Story Map needs a create Epic, DDD a bounded context"). Where on an entry a node is dropped decides where it goes, as the Kanban backlog takes a drop (`nodeDragging`): near the entry's top edge it moves before it, and near its bottom edge after it, which is before the next entry of its kind or, on the last of its kind, last under the entry's parent, or, where the parent is an area of the tree with no path to move under (the Stories tree's Story Map), before the entry and the entry then before it, so it lands at the end (when that second move fails, the failure says the node stands before the entry, not after it), each a move beside it of its own type (`moveBefore`, or `moveUnder` of the parent); in the middle of an entry of a type its practice lets it move under (`NodeKind.movableUnder`, the class's `movable_under`: an epic or a story under an epic or sub-epic, a scenario under a story, a UX region under a screen) it moves inside it, last (`NodeKind.moveUnder`, which sends the parent as the class's move_under takes it: a place for Stories, a path elsewhere). Where that part of the entry takes no move, the nearest that does is taken. While the node is dragged over, the entry shows where it would go: a line over or under it for a move beside it, a dashed border round it for a move inside (the person, 2026-12-16: "use __ to display a parallel move and dashed border around target to indicate move inside"). The entry knows the dragged node from the drag's start, since a browser hides a drag's data until the drop; the cue goes from an entry once another shows it or the drag ends, Escape and a drop outside the tree included, or the dragged entry leaves the tree (`useDragEndedWhenGone`), as when its node is removed meanwhile, and stays while the pointer is over the arrow or the name inside the entry. An entry takes no drop it cannot move, nor one that leaves the node where it is, nor a drag that carries no node of the tree; an area with no path, such as the Story Map, takes a node of a kind it holds dropped anywhere on it and puts it first among them (`areaDropping`), and the practice's root takes none. Each edit is drawn on the tree at once (`EditSending`, *DrawnEdits*), then kept or taken back by the graph's answer, with Saving, Saved or why it was not saved in the pane, and under Saved what each edit sent through `graph.batch` left for the person, as the node it changed tells it (`EditAnswered.told`, from the base node's `told_with_answer`, read by `toldOf`, which names no practice's field), such as a story test in a language the session did not choose that still holds a scenario removed, so a node that stays says why (card 087f5bcfa356); a node added is drawn whole where the graph put it (`added`, `EditAnswered.made`), and the entry it was added under, and the one the graph put it under, open so it shows (found walking the served app, 2026-12-16: an Increment added to the closed Increments said Saved and showed nowhere). A refusal written for the person never goes to the failure pane: it is said by Not saved beside the edits, and beside the + it came from on a practice's root or area; any other failure goes to the failure pane, which sends it to the chat to fix (`editFailed`; card c2edf049b896: a refused remove went to the failure pane and the chat as well as Not saved). It is an application class: no Python object stands behind it, and each edit is the practice's own node tool.

## NodeNameView

The *NodeNameView* is a node's name in every pane that draws nodes: the Knowledge Graph's tree, the File Explorer's graph list and the Content Viewer, which now names a node it shows alone as well (the base template `node-name-view.tsx`; the person, 2026-12-17: "double click a node name --> edit box for node, esc cancel, enter saves default for all nodes"). A double-click puts an edit box holding the name in its place (*NameInput*, labelled New name). Enter renames the node through its own node tool's rename, built by its generated edits and sent through `graph.batch` through the pane's sending (`renamed`): the Knowledge Graph's tree sending, the File Explorer's trees' edits, or the chosen nodes' sending (`filesPageEditing`, the Files app's own, `shared/files/files-page-editing.ts`), so the new name is drawn at once and the pane says Saving, Saved or Not saved. Escape, or leaving the box, puts the name back and sends nothing. A refusal written for the person is said beside the name (*RefusalView*, which the + of a practice's root shares); any other failure goes where the pane sends failures (`NodeEditing.failed`, which every pane gives: the Knowledge Graph and the Node Editor their failure pane, the Files app its notices). A node whose kind gives no rename, such as a practice's root, shows its name as it is. It is an application class: no Python object stands behind it.

## GraphChangesFollowed

The Knowledge Graph pane's one call held open on the session's graph (session.graph_changes_after, the base's harness/graph/graph-changes-followed.ts, from harness/installation/templates/typescript/), so a node a chat edits shows in an open Knowledge Graph in a fraction of a second (card ba34e08d0c61): it first asks where the change log stands, then waits past that position, and has the pane read again only the entries that show what changed (entriesToReadAgain: the node's own entry for an edit in place, the entry above where it was and where it is for a rename, a move or a removal, and the practice's root for a node at its top), each put in place so open rows stay open (ExplorerFilter.changedAt). An entry the graph no longer holds has the entry above it read again, once for every entry that reaches it, and the trees are read whole only once no entry above is held either. A log that went back, as after the cdd server started again, or that names no node past the position, has the root of each practice read again (ExplorerFilter.rootsChanged, practiceRoots), never the trees whole, which closed every open entry. A log that went back is asked once from its start, which it answers at once while it holds any edit, and each pane is told those edits with its roots, so the chosen nodes and the node the Node Editor edits follow a rename made since the server started again, and each is then looked for where it stands (graph.source_at) and let go when the graph holds it there no more, never read again at a path that is gone (card db4eb3ba1918). An entry whose read again fails is told once on the guidance panel's error icon and stays stale, read again at the next edit any chat makes, until a read of it answers or the trees are read whole. It holds the call through the base's *HeldCall* (`cdd-browser-api.ts`), as every call a page holds open does, the session's comments among them (card b4ff53a63098): a failed call is shown once and held again after waits that grow, from 2 to 32 seconds; none is held while the page is hidden, until it is shown again; and the call held is let go of, its answer kept nowhere, when the files shown whole change, so the next carries them, and when the last pane leaves. The files shown whole are the Content Viewer's, and the Story UI's story map file at the version its map was read at, which the Story UI pane hands up from the framed page and whose change it hands down (card d0f0765cf550); the server names a file only once the graph does not hold it as it is, so a file the graph's own tools wrote is told by the change log alone. It follows the change log, not the windows hub, whose notices follow parents only. It is an application class: the session's graph and its change log stand behind it.

# space/session

The views of the sessions and of the open session (`space/session/app/`). *Sessions* and *Session* are the Python objects; their clients, routes and adapters are generated from them.

- **Purpose:** show the open session and let a person switch, create, hand off and add work to it from the panel.
- **Seam (terms):** SessionsClientGenerated, SessionsView, SessionClientGenerated, SessionView.
- **Dependencies (one-way):** space/kanban, space/session/practices.

## Constraint

*Sessions* gains `@language_adapter(language="typescript")`, with `show` and `restrict_to_active` returning the Sessions and `open` the Session opened, so a page can list, open and restrict sessions; today only the chat bar can, by tool name. `open` is the page's: it answers the session as the checkout it works in reads it, which the page names in every call from then on, and keeps nothing for the checkout, so each page keeps its own session by its name. `switch` stays the chat's, and answers what the chat is told to do there.

*Session* gains `version` and `after(version)`, the one change notice every pane follows, moved on by every change to what the panes show, and `selection` with `select(node_ids)`, what the parent pane selected; the window hub's `selection` topic and `since` go with them.

## SessionsClientGenerated : Sessions

The *SessionsClientGenerated* is the browser's Sessions, written by the installer from the Python *Sessions*: the names of the sessions a person can open, the one open in the checkout the page works in, and whether the windows act only on it. Each operation posts to its route and takes on the Sessions Python answers.

+ SessionsClientGenerated(api: CddApi, state: SessionsData)
------
+ names: string[]
+ openSession: SessionData
+ isActiveOnly: boolean
+ restrictToActive(isOn: boolean): SessionsClientGenerated
	// while on, no action of any pane reaches a session but the active one
	-> Sessions.restrict_to_active
+ show(): SessionsClientGenerated
	-> Sessions.show
+ open(name: string): SessionData
	// answers that session as the checkout it works in reads it; the page names that checkout from then on and keeps the session by its name, and nothing is kept for the checkout
	-> Sessions.open

## SessionsView

The *SessionsView* draws the Sessions: the repository the page works in and its open session, the session picker, Create, the Active session only switch, and + Ticket, which is the BacklogItem's own new-object form. It composes `SessionsViewGenerated`, replacing the names field with the picker. Choosing a session in the picker opens it in the page (`open`): the page then names that session's own checkout, its worktree when it has one and else the repository's main clone, so every pane shows that session. It changes no chat's session. Working on the session in a chat of its own is its ticket's `activate`, as the chat bar's session list does today by tool name. It replaces the chat bar's `SessionListView`, `TicketChoicesView`, `BacklogToggleView`, `NewSessionFolderView` and the session half of `MainChatListsView`.

+ SessionsView(sessions: SessionsClientGenerated, api: CddApi)
------
+ << association >> sessions: SessionsClientGenerated
----
+ render(): Element
	-> SessionsViewGenerated.render
	-> TicketClientGenerated.activate
	-> BacklogItemNewViewGenerated.render

## SessionClientGenerated : Session

The *SessionClientGenerated* is the browser's open Session, written by the installer from the Python *Session*: its name, branch and worktree, and its guidance selection.

+ SessionClientGenerated(api: CddApi, state: SessionData)
------
+ name: string
+ branch: string
+ worktree: string
+ guidanceSelection(): GuidanceSelectionData
	-> Session.guidance_selection
+ handoffSession(nextFocus: string): string
	-> Session.handoff_session
+ version: number
	// moves on every change to what the panes show: the session, its guidance selection, its pane layout, its selection
+ selection: string[]
	// the node ids the parent pane selected
+ after(version: number): SessionClientGenerated
	// answers when the version has moved past version
	-> Session.after
+ select(nodeIds: string[]): SessionClientGenerated
	-> Session.select

## SessionView

The *SessionView* draws the open Session as `session · branch · worktree` with its Hand off button. It composes `SessionViewGenerated`, which already draws each read-only field and the handoff operation as a button.

+ SessionView(session: SessionClientGenerated)
------
+ << association >> session: SessionClientGenerated
----
+ render(): Element
	-> SessionViewGenerated.render

---

# space/session/practices

The views of the session's guidance selection and of every object it holds (`space/session/practices/app/`). *GuidanceSelection*, *StageSelection*, *PracticeSessionOutput*, *FidelitySessionOutput* and *FormatGroup* are the Python objects, modelled in `space/session/practices/.context/practices-model.md`; each turns itself through its own tool, so the session's `toggle_guidance(part, name)` goes.

- **Purpose:** toggle the stages, practices, patterns and formats once, for every open pane. A stage and a practice together name the fidelity, so no fidelity is toggled on its own (the person, 2026-12-15).
- **Seam (terms):** GuidanceSelectionView, StageSelectionView, PracticeSessionOutputView, FormatGroupView.
- **Dependencies (one-way):** harness/guidance.

## Constraint

The selection stays the session's: no pane keeps its own copy. A press is drawn at once and moves the Session's version, and the GuidancePage, told the version moved, has the selection read again, so every pane shows the same selection.

## GuidanceSelectionClientGenerated : GuidanceSelection

The *GuidanceSelectionClientGenerated* is the browser's GuidanceSelection, written by the installer: the stages, practices and format groups as data, and the version.

+ GuidanceSelectionClientGenerated(api: CddApi, state: GuidanceSelectionData)
------
+ version: number
+ stages: StageSelectionData[]
+ practices: PracticeSessionOutputData[]
+ formats: FormatGroupData[]
+ load(): GuidanceSelectionClientGenerated
	// read again when the page says the Session changed
	-> GuidanceSelection.load

## GuidanceSelectionView

The *GuidanceSelectionView* draws the selection as the GuidanceSelection holds it: one StageSelectionView for each stage, one PracticeSessionOutputView for each practice and pattern, and one FormatGroupView for each format group. It builds each object's client from the data the selection sent, so a press goes to that object's own tool.

+ GuidanceSelectionView(selection: GuidanceSelectionClientGenerated, api: CddApi)
------
+ << association >> selection: GuidanceSelectionClientGenerated
----
+ render(): Element
	-> StageSelectionView.render
	-> PracticeSessionOutputView.render
	-> FormatGroupView.render

## StageSelectionClientGenerated : StageSelection

The *StageSelectionClientGenerated* is the browser's StageSelection, written by the installer.

+ StageSelectionClientGenerated(api: CddApi, state: StageSelectionData)
------
+ name: string
+ title: string
+ isSelected: boolean
+ toggle(isSelected: boolean): StageSelectionClientGenerated
	-> StageSelection.toggle

## StageSelectionView

The *StageSelectionView* draws one stage as a button, pressed while it is chosen; a press calls `toggle`. It composes `StageSelectionViewGenerated`, which draws `isSelected` as the input `toggle` edits.

+ StageSelectionView(stage: StageSelectionClientGenerated)
------
+ << association >> stage: StageSelectionClientGenerated
----
+ render(): Element
	-> StageSelectionViewGenerated.render

## PracticeSessionOutputClientGenerated : PracticeSessionOutput

The *PracticeSessionOutputClientGenerated* is the browser's PracticeSessionOutput, written by the installer: one practice or pattern in the session, whether it is on, its fidelities, and its shared rules.

+ PracticeSessionOutputClientGenerated(api: CddApi, state: PracticeSessionOutputData)
------
+ name: string
+ shortName: string
+ colour: string
+ enabled: boolean
+ fidelityOutputs: FidelitySessionOutputData[]
+ rules: RulesCollectionData
+ enable(isEnabled: boolean): PracticeSessionOutputClientGenerated
	-> PracticeSessionOutput.enable

## PracticeSessionOutputView

The *PracticeSessionOutputView* draws one practice or pattern as the PracticeSessionOutput holds it: its dot in its colour, which turns the practice on and off, then on the same chip the count of its rules' violations in the session's live graph, which lists under the chip one RulesCollectionView for its shared rules and one for each of its fidelities' own (the person, 2026-12-16: "violation counts don't need practice based boxes, stick them on the practice list already there"). No box of rules stands apart from the practice list.

Built (2026-12-16, card 6799abd3a896): `space/session/practices/app/practice-selection-view.tsx` draws the chip and `practice-rules-view.tsx` (*PracticeRulesView*) its count and the collections it lists, each chip wrapped together in `GuidanceSelectionView`.

+ PracticeSessionOutputView(practice: PracticeSessionOutputClientGenerated)
------
+ << association >> practice: PracticeSessionOutputClientGenerated
----
+ render(): Element
	-> PracticeSessionOutputViewGenerated.render
	-> RulesCollectionView.render

## FidelitySessionOutputClientGenerated : FidelitySessionOutput

The *FidelitySessionOutputClientGenerated* is the browser's FidelitySessionOutput, written by the installer: one fidelity of one practice in the session, its formats, and its own rules.

+ FidelitySessionOutputClientGenerated(api: CddApi, state: FidelitySessionOutputData)
------
+ name: string
+ practiceName: string
+ chosenFormats: string[]
+ offeredFormats: string[]
+ rules: RulesCollectionData
+ chooseFormat(format: string, isChosen: boolean): FidelitySessionOutputClientGenerated
	-> FidelitySessionOutput.choose_format

## FormatGroupClientGenerated : FormatGroup

The *FormatGroupClientGenerated* is the browser's FormatGroup, written by the installer.

+ FormatGroupClientGenerated(api: CddApi, state: FormatGroupData)
------
+ label: string
+ formats: string[]
+ isChosen: boolean
+ choose(isChosen: boolean): FormatGroupClientGenerated
	-> FormatGroup.choose

## FormatGroupView

The *FormatGroupView* draws one format group as one three-way toggle with its glyph, Off, On and Master in turn (the person, 2026-12-16: "the format buttons need a three way toggle eg off on and master"): a press on a format that is off chooses it, on one that is on makes it the master (`session.toggle_guidance` part master), and on the master sets it off. The session keeps exactly one master among the formats chosen, and never one set off (`GuidanceSelection`, `FormatGroup.is_master`); the view only shows the state and sends the press, as the window sync toggle does. Choosing a group unchooses the others while a pane other than the File Explorer is the parent; with the File Explorer the parent, or no parent, several are chosen at once. It replaces the chat bar's `formatGlyphOf`, the Files app's copy of it, the board's tile chips and the Story UI's `FormatTogglesView`.

+ FormatGroupView(group: FormatGroupClientGenerated, layout: PaneLayoutClientGenerated)
------
+ << association >> group: FormatGroupClientGenerated
+ << association >> layout: PaneLayoutClientGenerated
----
+ render(): Element
	-> FormatGroupViewGenerated.render

---

# harness/guidance

The views of a practice's rules (`harness/guidance/app/`). *RulesCollection* and *Rule* are the Python objects, modelled in `harness/guidance/.context/guidance-model.md`. They turn themselves on and off through their practice, which keeps what is off for the session: its injection and validate skip it, and the knowledge graph leaves it off the practice's nodes, so the Knowledge Graph app and every window that filters by rules show only the rules that are on.

- **Purpose:** list a practice's or fidelity's rules, turn all of them or one of them on or off, and count their violations, opening the full report in its own window.
- **Seam (terms):** RulesCollectionClientGenerated, RulesCollectionView, RuleClientGenerated, RuleView.
- **Dependencies (one-way):** harness/apps.

## Constraint

*RulesCollection* and *Rule* gain `@language_adapter(language="typescript")` and an `@identity` (the session, the practice, the fidelity, and the rule's slug), so each loads by its own identity and its tool acts on that one object. The violations themselves are never listed in the panel: the count opens the Violations window, which shows the report.

## RulesCollectionClientGenerated : RulesCollection

The *RulesCollectionClientGenerated* is the browser's RulesCollection, written by the installer: its rules as data, whether it is on, and how many violations its rules have.

+ RulesCollectionClientGenerated(api: CddApi, state: RulesCollectionData)
------
+ practiceKey: string
+ fidelityName: string
+ rules: RuleData[]
+ isOn: boolean
+ violationCount: number
+ turnOn(isOn: boolean): RulesCollectionClientGenerated
	-> RulesCollection.turn_on

## RulesCollectionView

The *RulesCollectionView* draws one collection of rules as the RulesCollection holds it: the Rules switch, which turns the whole collection on or off, its violation count, and one RuleView for each of its rules. It composes `RulesCollectionViewGenerated` and replaces its `rules` field with the list of RuleViews. The count opens the collection's practice and fidelity's report in the right panel, beside the panes.

Built (2026-12-15, card 0ef25ef78b5f): `harness/guidance/app/rules-collection-view.tsx` draws each collection as the session's guidance selection holds it (`GuidanceSelectionData.rules`), listed under its practice's chip by the chip's count of violations (`PracticeRulesView`, 2026-12-16), with Cross-file on the panel's line after the files shown. Its switch and each RuleView's go through `Session.toggle_guidance` (parts `rules`, `rule` and `cross_file`), as the stage, practice and format switches do, which the session keeps in session.json (`SessionRulesChosen`); RulesCollectionClientGenerated and RuleClientGenerated are not generated yet, so moving every switch to its own object's tool is one change for all of them. The count is `RulesCollection.violation_count`, from the session's live graph.

+ RulesCollectionView(rules: RulesCollectionClientGenerated, rightPanel: RightPanel)
------
+ << association >> rules: RulesCollectionClientGenerated
+ << association >> rightPanel: RightPanel
----
+ render(): Element
	-> RulesCollectionViewGenerated.render
	-> RuleView.render
+ openViolations(): void
	-> RightPanel.openReport

## RuleClientGenerated : Rule

The *RuleClientGenerated* is the browser's Rule, written by the installer.

+ RuleClientGenerated(api: CddApi, state: RuleData)
------
+ slug: string
+ body: string
+ isOn: boolean
+ turnOn(isOn: boolean): RuleClientGenerated
	-> Rule.turn_on

## RuleView

The *RuleView* draws one rule: its slug with a switch that turns it on or off, and its body when opened. It composes `RuleViewGenerated`, which draws `isOn` as the input `turnOn` edits.

+ RuleView(rule: RuleClientGenerated)
------
+ << association >> rule: RuleClientGenerated
----
+ render(): Element
	-> RuleViewGenerated.render

---

## ViolationCount

The *ViolationCount* draws one count of violations in the one look every count wears across the interface: the Knowledge Graph's tree and the File Explorer's graph list (each node's violations added up, ExplorerEntry.violation_total), each practice's chip (PracticeRulesView) and each RulesCollectionView's count. It shows the number in the error colour while it is more than none, and the words a screen reader reads in its place ("1 violation", "3 violations"); the RightPanelView's sentence wears the same class around its number. Its look is the page stylesheet's alone, `.violation-count` in `guidance-page.css`, from the brand's tokens: the error colour as text, the smallest text size, weight 600, no fill (the person, 2026-12-16: "stay consistent with branding guidelines and across interface"). No pane styles a count of its own, which guidance-page.test checks.

Built (2026-12-16, card 05a66fa0cf21): `harness/guidance/app/violation-count.tsx`, in place of the tree's red pill (`.tree-violation-total`) and the chips' and rules' own `.has-violations` rules.

------
----
+ render(count: number, title: string, testId: string): Element

# space/repo

The views of the session's repository and of the repositories beside it (`space/repo/app/`). *Repo* and *Repos* are the Python objects.

- **Purpose:** push (commit with a message, then push), push to main and pull the session's branch from the panel, and open any repository in the repos folder in a chat of its own.
- **Seam (terms):** RepoClientGenerated, RepoView, ReposClientGenerated, ReposView.
- **Dependencies (one-way):** *(none)*

## Constraint

*Repo* gains `pull`, which no tool offers today. Stories: Sync Session Branch With Git, a later increment.

*Repos* gains `@language_adapter(language="typescript")`; `siblings` and `folder` become `@data_field`s, *SiblingRepo*'s name, path, branch, `is_published` and `has_cdd` become `@data_field`s, and `open` and `set_folder` return the Repos instead of a sentence, the steps `open` took going to the call's progress, so a page can list and open repositories; today only the chat bar can, by tool name.

## RepoClientGenerated : Repo

The *RepoClientGenerated* is the browser's Repo, written by the installer.

+ RepoClientGenerated(api: CddApi, state: RepoData)
------
+ pushCommit(message: string, paths: string[]): CommitData
	-> Repo.push_commit
+ pushWork(): CommitData
	-> Repo.push_work
+ pushToMain(): CommitData
	-> Repo.push_to_main
+ pull(): CommitData
	-> Repo.pull

## RepoView

The *RepoView* draws Push, Push to main and Pull on every session, main included, and the commit or the failure each answers. It composes `RepoViewGenerated`, which draws each operation as a button or a small form. It replaces the chat bar's `PushButtonsView` and `PushDialogView`.

+ RepoView(repo: RepoClientGenerated)
------
+ << association >> repo: RepoClientGenerated
----
+ render(): Element
	-> RepoViewGenerated.render

## ReposClientGenerated : Repos

The *ReposClientGenerated* is the browser's Repos, written by the installer from the Python *Repos* (`space/repo/repos.py`): the repositories in the repos folder, each a sibling of the others, and the folder they are kept in. Opening one gives it a chat of its own on main, which opens that repository's main session.

+ ReposClientGenerated(api: CddApi, state: ReposData)
------
+ folder: string
+ siblings: SiblingRepoData[]
	// each with its name, path, branch, whether it is published and whether CDD is installed in it
+ open(name: string, visibility: string, publish: boolean, install: boolean): ReposClientGenerated
	// a name not there yet is created first; the person is asked for visibility before publishing
	-> Repos.open
+ setFolder(path: string): ReposClientGenerated
	-> Repos.set_folder

## ReposView

The *ReposView* draws the repositories as the ⑂ list: the repository the page works in, then each sibling with its branch, a mark when it is not published and one when CDD is not installed, pressing one opening it in its own chat; under them the new-repository form, which is `open` with a name not there yet, and the repos folder, which `setFolder` changes. It composes `ReposViewGenerated`, replacing the siblings field with the list. It replaces the chat bar's `RepoListView` and the repository half of `MainChatListsView`.

+ ReposView(repos: ReposClientGenerated)
------
+ << association >> repos: ReposClientGenerated
----
+ render(): Element
	-> ReposViewGenerated.render

---

# space/session/fix_sending

Where the panel's messages go (`space/session/fix_sending.py`, its view in `space/session/app/`). *FixSending* becomes the Python object for the chat chosen and for whether a message goes straight to it.

- **Purpose:** choose the chat the page's messages go to, and send each straight to it or into its prompt first.
- **Seam (terms):** FixSending, FixSendingClientGenerated, FixSendingView.
- **Dependencies (one-way):** harness/chat.

## Constraint

*FixSending* is the fix-sending toolset, with `@language_adapter`: the chat chosen for every window's messages, the chats checking in, and Send directly, kept beside the board's file (`chat_for_messages`, `sends_fixes_directly`). `Board.set_sends_fixes_directly` is gone: the guidance panel's FixSendingView, the CDD Kanban's header switch and chat picker, and every pane's sends read and turn the one FixSending.

## FixSending

The *FixSending* is where the page's messages go: the chat chosen for them and whether a message is sent straight to that chat or put in its prompt for the person to edit first. It is kept in the board's file, `.sessions/_board.json`, beside the WIP limits it holds, and read from that file each time, so a choice made in one window holds in every other at once. Every page that shows it, the guidance panel and the CDD Kanban alike, holds one `fix-sending.show_after(version)` open on its socket in place of reading it on a timer, so a choice made in one window shows in the others within about a second.

- **Choosing the Chat.** The FixSending keeps the chat chosen, the chat that opened the page until a person chooses another.
- **Sending.** The FixSending asks the Chat to take a message, sent straight or put in its prompt as the switch says.

+ FixSending(board_file: Path, chats: Chats)
------

// Choosing the Chat
+ chats: list[Chat]
+ << association >> chat: Chat
+ open_from(chat: str): FixSending
+ choose_chat(chat: str): FixSending
	-> Chats.show

// Sending
+ sends_directly: boolean
	// off until a person turns it on
+ show_file(path: str, opened_from: str): ChatMessage
+ tell_failure(failure: str, context: str, opened_from: str): ChatMessage
+ send_directly(is_on: boolean): FixSending
+ send(text: string): ChatMessage
	-> Chat.send

//
+ version: int
+ show_after(version: int, wait_seconds: float): FixSending

## FixSendingClientGenerated : FixSending

The *FixSendingClientGenerated* is the browser's FixSending, written by the installer. The Files app's `FailureFixes` sends a failure's fix command through it (`failure-fixes.ts`), which every failure line's Fix in the failures pane reaches, so no failure view reaches the session itself.

+ FixSendingClientGenerated(api: CddApi, state: FixSendingData)
------
+ chat: ChatData
+ sendsDirectly: boolean
+ chats: ChatData[]
+ chooseChat(chat: string): FixSendingClientGenerated
	-> FixSending.choose_chat
+ sendDirectly(isOn: boolean): FixSendingClientGenerated
	-> FixSending.send_directly
+ send(text: string): ChatMessageData
	-> FixSending.send
+ openFrom(chat: string): FixSendingClientGenerated
+ show(): FixSendingClientGenerated
+ tellFailure(failure: string, context: string, openedFrom: string): ChatMessageData
+ showFile(path: string, openedFrom: string): ChatMessageData

## FixSendingView

The *FixSendingView* draws, on the guidance panel's last line, the Send directly switch ("through you" while a message waits in the chat's prompt, "direct to chat" while it is sent) and a picker of the chats checking in, a busy chat marked (busy), Pick a chat while none is chosen, and No chat connected while none checks in. It is written by hand, started from the CDD Kanban's ChatPickerView, and reads FixSending through `useFixSending`; the GuidancePanel chooses and turns through the same client (onChoose, onTurn), so the panes send where it shows. The mockup's "{{chatName}} ▾" button, which stepped to the next chat of the session, is a picker here, as the card asked.

+ FixSendingView(fixSending: FixSendingClientGenerated, onChoose: (chat: string) => void, onTurn: (sendsDirectly: boolean) => void)
------
+ << association >> fixSending: FixSendingClientGenerated
----
+ render(): Element
	-> FixSendingViewGenerated.render

---

# tools/error_display: a design that was never built

**Nothing below the Python objects is built.** *Failure* and *FailureFix* are the Python objects (`tools/error_display/failure.py`, `failure_fix.py`), already language-adapted. None of the TypeScript classes this section draws exists, and there is no `tools/error_display/app/` folder. What the code holds today: every page's failure list builds on the base's `harness/installation/templates/typescript/cdd-page-failures.ts` (`FailuresShown`, `ChatToldFailures`, `FailureFixWatch`, `PageFailureList`), the Files app's `FailureFixes` is built on `FailuresShown`, and the chat bar keeps its own `FailureClient` in `harness/chat-ui/pane/hooks/error-display/failure-client.ts`. The person has not said whether to build this design or remove it, so it is kept as written, with the lines that no longer match the code corrected.

The design: refactor the TypeScript half to the same shape as the rest of the panel, one client and one view for each object, the wording and the rules in Python, and one copy for every window.

- **Purpose:** show every failure the same way for every pane, send it to the chat to be fixed, and show how far the fix got.
- **Seam (terms):** FailureClient, FailureView, FailureFixClientGenerated, FailureFixView.
- **Dependencies (one-way):** *(none)*: a FailureView sends through the FixSendingClientGenerated the panel hands it.

## Constraint

The refactor, in one change:

- *FailureFix* would gain `said` and `is_final` as `@data_field`s, which it does not have: the sentence each stage shows (`The chat is fixing this.`, `Fixed by the chat: reload the page to get the fix.`, …) and whether the chat has more to report. The base's `cdd-page-failures.ts` and the chat bar's `failure-client.ts` would then lose `FIX_STAGES_SAID` and `FINAL_STAGES`, which both still hold, and which decide in TypeScript what only Python may decide.
- `ChatToldFailures` and `FailureFixWatch` stay in the base's `cdd-page-failures.ts`, beside `FailuresShown`, which every page's failure list builds on; `FailureClient` would be one sub-type of the generated `FailureClientGenerated` that every page holds. Where it would be kept is not decided.
- `FailureClient` and `FailureView` would replace the board's `PageFailures` with its bands (`ServerBandView`, `UnsavedBandView`, `UnreadableBandView`, `BandsView`, `ToastsView`, `PageFailureView`), the graph's failure list (the base's `PageFailureList`), the Story UI's `StoryMapFailures` and the shared `FailureBandView` it draws in the failures pane, the chat bar's own `FailureClient` (`error-display/failure-client.ts`) and `failure-view.tsx` with its `ProblemView`, and the Files app's `FailureFixes`, `FailureBandView`, `FailureFixView` and `FixStageView`.
- Every failure would reach the panel one way: the generated `CddApi` shows a call that failed by handing it to the GuidancePanel (`failed`), never to a pane's own failure list, so a failure in any pane lands under the panel, naming the pane it happened in.

## FailureClient : FailureClientGenerated

The *FailureClient* is one failure a pane met, described by the Python *Failure* that names its kind, causes and fix command. It adds only what the page alone knows: the call to run again, and whether the person dismissed it.

+ FailureClient(api: CddApi, state: FailureData, retry: () => Promise<unknown>)
------
+ kind: string
+ causes: string[]
+ fixCommand: string
+ isDismissed: boolean
+ describe(failure: string, context: string): FailureClient
	-> Failure.describe
+ retry(): Promise<unknown>
	// runs the call that failed again; on success the failure leaves the panel
+ dismiss(): void

## FailureFixClientGenerated : FailureFix

The *FailureFixClientGenerated* is the browser's FailureFix, written by the installer: how far the chat got fixing one failure, and what to say of it.

+ FailureFixClientGenerated(api: CddApi, state: FailureFixData)
------
+ state: string
+ rootCause: string
+ said: string
+ isFinal: boolean
+ of(failure: string): FailureFixClientGenerated
	-> FailureFix.of

## FailureView

The *FailureView* would draw one failure under the panel with Retry, Fix with AI Chat and Dismiss, and, once sent, one FailureFixView. It would start from a generated `FailureViewGenerated`, which the installer does not write yet, and be kept; it would be the only failure view any window draws.

+ FailureView(failure: FailureClient, fixSending: FixSendingClientGenerated, api: CddApi)
------
+ << association >> failure: FailureClient
+ << association >> fixSending: FixSendingClientGenerated
----
+ render(): Element
	-> FailureClient.retry
	-> FailureClient.dismiss
	-> FailureFixView.render
+ sendToFix(): void
	-> FixSendingClientGenerated.send

## FailureFixView

The *FailureFixView* draws how far the chat got with one failure: the FailureFix's `said` and its root cause once found. It reads the FailureFix again while the window shows it and `isFinal` is false, and stops reading once it is final, so no page keeps its own list of stages.

+ FailureFixView(fix: FailureFixClientGenerated)
------
+ << association >> fix: FailureFixClientGenerated
----
+ render(): Element
	-> FailureFixClientGenerated.of

---

# tools/prompt_queue

The browser's clients of the chat's prompt queue (`tools/prompt_queue`). *Queue*, *Item* and *ItemStep* are the Python objects, already MCP toolsets the queue band calls; they gain `@language_adapter(language="typescript")` so the installer writes their clients, and the right panel and every node view read the queue through them, never through a tool called by name.

- **Purpose:** let the guidance page show the chat's queued cards and each node's stage counts, accept reviews and answer decisions, on the same queue the band draws.
- **Seam (terms):** QueueClientGenerated, ItemClientGenerated, ItemStepClientGenerated.
- **Dependencies (one-way):** *(none)*

## Constraint

The page changes a card only by accepting a review or answering a decision: the clients it is handed expose `reviewDone` and `answerFromPanel` alone among the queue's changes, so the right panel cannot become a second band.

## QueueClientGenerated : Queue

The *QueueClientGenerated* is the browser's Queue of the chat the page works with, written by the installer: its cards and robots as `show_whole` answers them, each node's stage counts, and its version.

+ QueueClientGenerated(api: CddApi, state: QueueData)
------
+ prompts: ItemData[]
+ themes: Record<string, string>
+ isSubAgentMode: boolean
+ waitingDecisions: WaitingDecisionData[]
+ stageCounts: Record<string, StageCountsData>
	// by node path
+ version: number
+ showWhole(): QueueClientGenerated
	-> Queue.show_whole
+ cardsAbout(path: string): ItemData[]
	-> Queue.cards_about
+ after(version: number): number
	-> Queue.after

## ItemClientGenerated : Item

The *ItemClientGenerated* is one card, written by the installer; the page calls only its answer.

+ ItemClientGenerated(api: CddApi, state: ItemData)
------
+ id: string
+ title: string
+ robot: string
+ stage: string
+ answerFromPanel(step: number, answer: string): ItemClientGenerated
	-> Item.answer_from_panel

## ItemStepClientGenerated : ItemStep

The *ItemStepClientGenerated* is one step of a card, written by the installer; the page calls only the person's tick.

+ ItemStepClientGenerated(api: CddApi, item: string, step: number)
------
+ reviewDone(): ItemStepClientGenerated
	-> ItemStep.review_done

---

# harness/panes

The panes of the GuidancePage (`harness/panes`, replacing the window hub of `harness/windows` and `panel/apps/knowledge_graph/sync/`). *PaneLayout* and *Pane* are the Python objects, new: the panes of a project, which are on, in what order and width, which are stacked, which is the parent and which follow it.

- **Purpose:** lay out the UIs as panes under the panel, turn each on and off, by hand or with the practices it shows, and drive the panes that follow from the parent.
- **Seam (terms):** PaneLayoutClientGenerated, PaneClientGenerated, PaneTogglesView, PanesView, PaneView, NodeStatus, NodeView, NodeStatusView.
- **Dependencies (one-way):** space/session (the Session's version moves when the layout changes), space/session/practices (the practices each pane shows).

## Constraint

*Windows*, its topics and its join, leave, publish and since go: a pane is not a window and passes no messages: the page and its panes are one application, so the page tells a pane `changed`, carrying each node's NodeStatus, and a pane asks the page to open a node's cards, by plain calls. *PaneLayout* is kept for the repository under `~/.cdd`, never in a checkout, so the page opens as the person left it; every change to it moves the Session's version, the notice the page follows. Turning a practice on or off (`PracticeSessionOutput.enable`) turns the panes that show it on or off (`PaneLayout.show_practice`), except a pane the person turned on by hand, and the board, the File Explorer and the Content Viewer, which show every practice. One pane is the parent at most; choosing another makes the first a child. Every pane's view of a node extends *NodeView*, so a node's status, its stage counts and whether it changed since the last commit, is drawn the same way in every pane and a new pane gets it by extending NodeView; a pane draws no status of its own.

## PaneLayoutClientGenerated : PaneLayout

The *PaneLayoutClientGenerated* is the browser's PaneLayout, written by the installer from the Python *PaneLayout*: every pane in its order, and the pane that is the parent.

+ PaneLayoutClientGenerated(api: CddApi, state: PaneLayoutData)
------
+ panes: PaneData[]
	// in their order, left to right
+ parent: string
	// the kind of the parent pane, empty when none
+ load(): PaneLayoutClientGenerated
	-> PaneLayout.load
+ syncAll(): PaneLayoutClientGenerated
	// every pane that is on follows the parent
	-> PaneLayout.sync_all

## PaneClientGenerated : Pane

The *PaneClientGenerated* is one pane, written by the installer from the Python *Pane*: its kind, its title, whether the master app has its UI yet, whether it is on, its width, the pane it is stacked on, and whether it is the parent or follows it.

+ PaneClientGenerated(api: CddApi, state: PaneData)
------
+ kind: string
	// kanban, story-ui, file-explorer, content-viewer, knowledge-graph or story-explorer
+ title: string
+ isInApp: boolean
	// whether the master app has its UI yet
+ isOn: boolean
+ width: number
	// its share of the row, from 0 to 1
+ stackedOn: string
	// the kind of the pane it sits on, empty when beside the others
+ isParent: boolean
+ isSynced: boolean
+ practices: string[]
	// the practices it shows; empty for a pane that shows every practice
+ turnOn(isOn: boolean): PaneClientGenerated
	-> Pane.turn_on
+ moveBefore(other: string): PaneClientGenerated
	-> Pane.move_before
+ resize(width: number): PaneClientGenerated
	// the pane after it takes or gives the difference
	-> Pane.resize
+ stackOn(other: string): PaneClientGenerated
	// empty other puts it back beside the others
	-> Pane.stack_on
+ makeParent(isParent: boolean): PaneClientGenerated
	-> Pane.make_parent
+ sync(isSynced: boolean): PaneClientGenerated
	-> Pane.sync

## PaneTogglesView

The *PaneTogglesView* draws, in the panel, one switch for each pane, marked with the colours of the practices it shows, and Sync all. A switch turns its pane on or off; a pane a practice turned on shows that practice's colour on its switch. The switch of a pane whose UI is not in the master app yet is off, dimmed, and says so.

+ PaneTogglesView(layout: PaneLayoutClientGenerated, api: CddApi)
------
+ << association >> layout: PaneLayoutClientGenerated
----
+ render(): Element
	-> PaneClientGenerated.turnOn
	-> PaneLayoutClientGenerated.syncAll

## PanesView

The *PanesView* lays the panes that are on out under the panel, left to right in their order, each as wide as its share, with a splitter between two side by side that resizes them, and the panes stacked on one place drawn as one PaneView with a title for each. The page hands it the view of each UI by its pane's kind, so it knows no UI itself. With no pane on it says so in the space below the panel. It tells every pane on when the page says the Session changed.

+ PanesView(layout: PaneLayoutClientGenerated, api: CddApi, onOpenCards: (node: string) => void)
------
+ << association >> layout: PaneLayoutClientGenerated
+ onOpenCards: (node: string) => void
	// the page's: it opens the right panel on that node's cards
----
+ render(): Element
	-> PaneView.render
+ changed(statuses: Record<string, NodeStatus>): void
	// each node's status by its path, read from the queue by the page
	-> PaneView.changed
+ openCards(node: string): void
	// a pane asked for a node's cards; handed to the page through onOpenCards
+ dragSplitter(left: string, width: number): void
	-> PaneClientGenerated.resize

## PaneView

The *PaneView* draws one pane the same way as every other: an orange line along the top of the whole pane, then a header with its name, the pane's own actions beside it, its Parent, Child and Off toggle after them, and ✕ to turn it off; ⧉ Stack and ◀ ▶ move it, dragging the title moves it before another pane, and dropping it on another stacks it there. The UI it shows puts its actions there through *PaneActions*, such as Force reload in the Knowledge Graph, Diagnose in the File Explorer and the comment actions in the Content Viewer, and its toggle through *PaneSync*, a place of its own after the actions, so Tab reaches the toggle last, just before ✕, as it is seen; in a narrow pane the actions wrap inside their place and ✕ never shrinks, so it stays in view and the header never scrolls sideways; they stay in view however far the UI scrolls and no UI draws a second header or toggle in its body (the person, 2026-12-16: "belongs in top of panel and all panels should have this"). Choosing Parent on the toggle also makes the pane the parent of the layout, and Child or Off makes it a parent no longer, which the guidance panel's formats read. Below the header is the view of its UI, from that UI's folder of the master app, drawn in the same page and never in a frame; told that the Session changed, that view reads again what it shows.

+ PaneView(pane: PaneClientGenerated)
------
+ << association >> pane: PaneClientGenerated
----
+ render(): Element
	-> PaneClientGenerated.makeParent
	-> PaneClientGenerated.sync
	-> PaneClientGenerated.stackOn
	-> PaneClientGenerated.moveBefore
	-> PaneClientGenerated.turnOn
+ changed(statuses: Record<string, NodeStatus>): void
	// tells the view of its UI, with each node's status, to read again what it shows
+ openCards(node: string): void
	// the view of its UI asks for a node's cards by the node's path when the person opens them; handed on to the page through the PanesView
	-> PanesView.openCards

## NodeStatus

The *NodeStatus* is what every pane draws about one node beside its own data, as the page hands it to each pane with `changed`: its stage counts and the titles of the cards about it, read from the chat's queue. A value, so the panes show the queue's state without reaching the queue: the page reads it once and hands it to every pane.

+ NodeStatus(triage: number, backlog: number, inProgress: number, done: number, cardTitles: string[])
------
+ triage: number
+ backlog: number
+ inProgress: number
+ done: number
+ cardTitles: string[]

## NodeView <<abstract>>

The *NodeView* is what every pane's view of one node of the knowledge graph extends, whatever the pane draws it as: a story on the Story UI's map, a node of the Knowledge Graph app, a row of the Story Explorer, a screen's control in the UX mockup. Each pane draws the node's own data its own way; the NodeView draws the node's status the same way in every pane, in the node's top left corner, through one NodeStatusView. A pane opened later draws it as the others do, since it is the same view.

- **Status.** The NodeView knows its node by its path and asks the pane only whether the node changed since the last commit, which View Changes In Every UI reads for every pane; its NodeStatus comes from the page, by that path, with the last `changed`.

+ NodeView(path: string, status: NodeStatus | undefined)
------
+ path: string
	// the node's path, as the knowledge graph and the comments name it
+ status: NodeStatus | undefined
	// none while no card on the queue is about the node
+ isChanged: boolean
	// abstract: whether the node's lines differ from the last commit, as the pane's change tracking reads them
----
+ renderNode(): Element
	// abstract: the node's own data, drawn as the pane draws it
+ render(): Element
	// the node's own data, with its status in its top left corner
	-> NodeStatusView.render

## NodeStatusView

The *NodeStatusView* draws one node's status in its top left corner: the changed mark while the node changed since the last commit, and its stage counts, (triage) (backlog) (in progress) (done), while any card on the queue is about it. A node with neither draws nothing there. Pointing at the counts shows a tooltip listing those cards by their titles, and opening them asks the page to open the right panel on that node's cards.

+ NodeStatusView(path: string, isChanged: boolean, status: NodeStatus | undefined)
------
+ path: string
+ isChanged: boolean
+ status: NodeStatus | undefined
----
+ render(): Element
+ listCards(): Element
	// the tooltip: each card about the node by its title
+ openCards(): void
	// asks its PaneView for them by the path

	-> PaneView.openCards

---

# harness/apps

The view of one CDD app (`harness/apps/app/`). *App* is the Python object.

- **Purpose:** open any CDD window on the session and lane the window works on, the Violations window among them.
- **Seam (terms):** AppClientGenerated, AppView.
- **Dependencies (one-way):** *(none)*

## AppClientGenerated : App

The *AppClientGenerated* is the browser's App, written by the installer.

+ AppClientGenerated(api: CddApi, state: AppData)
------
+ name: string
+ status: string
+ open(): AppClientGenerated
	-> App.open

## AppView

The *AppView* draws one app in the apps menu: its name, its status and Open.

+ AppView(app: AppClientGenerated)
------
+ << association >> app: AppClientGenerated
----
+ render(): Element
	-> AppViewGenerated.render

---

# harness/diagnostics

The view of the server's health (`harness/diagnostics/app/`). *ServerHealth* is the Python object, holding the apps.

- **Purpose:** show whether CDD answers, open any pane's app on its own, and reconnect or restart CDD when it stops answering.
- **Seam (terms):** ServerHealthClientGenerated, ServerHealthView.
- **Dependencies (one-way):** harness/apps.

## Constraint

*ServerHealth* gains `restart`, taking over the `cdd.restart` tool, and its `apps` as data, so the apps menu is the ServerHealth's own view.

## ServerHealthClientGenerated : ServerHealth

The *ServerHealthClientGenerated* is the browser's ServerHealth, written by the installer.

+ ServerHealthClientGenerated(api: CddApi, state: ServerHealthData)
------
+ isAnswering: boolean
+ apps: AppData[]
+ report(): ServerHealthClientGenerated
	-> ServerHealth.report
+ restart(): ServerHealthClientGenerated
	-> ServerHealth.restart

## ServerHealthView

The *ServerHealthView* draws the apps menu as the ServerHealth holds it: one AppView for each app, then Reconnect, which reads the report again, and Restart.

+ ServerHealthView(health: ServerHealthClientGenerated)
------
+ << association >> health: ServerHealthClientGenerated
----
+ render(): Element
	-> ServerHealthViewGenerated.render
	-> AppView.render

---

# harness/release

The view of CDD's version (`harness/release/app/`). *CddVersion* is the Python object.

- **Purpose:** show the CDD version running and whether it stands behind the latest release.
- **Seam (terms):** CddVersionClientGenerated, CddVersionView.
- **Dependencies (one-way):** *(none)*

## CddVersionClientGenerated : CddVersion

The *CddVersionClientGenerated* is the browser's CddVersion, written by the installer.

+ CddVersionClientGenerated(api: CddApi, state: CddVersionData)
------
+ version: string
+ latest: string
+ isBehind: boolean
+ check(): CddVersionClientGenerated
	-> CddVersion.check

## CddVersionView

The *CddVersionView* draws the version badge, marked when it stands behind; Update sends the install-latest command through the panel's FixSendingClientGenerated.

+ CddVersionView(version: CddVersionClientGenerated, fixSending: FixSendingClientGenerated)
------
+ << association >> version: CddVersionClientGenerated
+ << association >> fixSending: FixSendingClientGenerated
----
+ render(): Element
	-> CddVersionViewGenerated.render
+ update(): void
	-> FixSendingClientGenerated.send

## PanelCalls

How every part of the panel makes a call: each failure told to the panel's error icon, and every view told once the call ends.

------
----
+ onChanged(listener: () => void): () => void
+ attempt(what: string, work: () => Promise<void>): Promise<boolean>
+ changed(): void
+ fail(what: string, cause: unknown): void

## PanelPanes

The panes as the pane layout holds them, each on or off and which is the parent, turned on and off and made the parent for every checkout of the repository.

------
+ shown: PaneData[] | null
----
+ read(): Promise<boolean>
+ open(kinds: string[]): Promise<void>
+ turnOn(kind: string, isOn: boolean): Promise<void>
+ makeParent(kind: string, isParent: boolean): Promise<void>
+ isOn(kind: string): boolean

## PanelFixSending

Where every window's messages go, as the panel reads and changes it: the chat chosen and Send directly.

------
+ client: FixSendingClientGenerated
----
+ read(openedFrom: string): Promise<boolean>
+ watch(): () => void
+ choose(chat: string): Promise<void>
+ sendDirectly(isOn: boolean): Promise<void>

## PanelPatterns

The open session's patterns as the panel shows them, asked one after another so two presses at once are both kept.

------
+ shown: SessionPatterns | null
----
+ openFor(session: string): void
+ read(): Promise<void>
+ toggle(pattern: string): Promise<void>
+ addFolder(): Promise<void>

## SelectionFollowed

The open session's guidance selection as the panel last read it, followed with one waiting read after another, and the graph filter and rule counts it narrows every view of the graph to.

------
+ guidance: GuidanceSelectionData | null
+ graphFilter: string | null
+ graphCounted: string | null
+ practicesOn: string | null
----
+ fidelitiesCountedOf(practice: string): string[]
+ follow(session: SessionData): void
+ toggle(part: SelectionPart, name: string): Promise<void>
+ readMissing(): Promise<void>
