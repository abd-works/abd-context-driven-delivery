# space/guidance_panel

The CDD UIs open together on one page, the *GuidancePage*: the guidance panel is its own pane across the top, part of no other UI, and every other UI is a pane below it, left to right, housed in its own app: the CDD Kanban, the Story UI, the File Explorer and Content Viewer, the Knowledge Graph app and the Story Explorer. There are no windows or tabs. The panel follows the shape of the domain. Each Python object a person acts on has one view, and that view holds the object's generated client. The client posts to the object's generated routes, which call the object's generated adapter, which calls the object's own MCP tool, which calls the one Python operation of that name. A view of an object that holds other objects draws one view of each of them, so the panel's views nest the way the Python objects do. The Session holds its GuidanceSelection; the selection holds its stages, its practices and its format groups; a practice holds its fidelities and its shared RulesCollection; a fidelity holds its own RulesCollection; and a collection holds its Rules. Each view sits in the package of the Python class it shows, in that package's `app/` folder; this module only composes them. Stories: (E) Interact With Generated Content Using Guidance Panel in `.context/story-map.md`, (E) Arrange Panes among them, and (E) Drive Child Windows From A Parent; thin slice Increment 1, Decoupled And Synchronized UIs.

- **Purpose:** give every UI one panel above it, so choosing a session, filtering by stage, fidelity, practice, pattern, format and rules, sending to a chat, showing and fixing errors, and turning panes on and off behave the same for all of them.
- **Seam (terms):** GuidancePage, GuidancePanel, GuidancePanelView, StoryExplorerPane.
- **Dependencies (one-way):** space/session, space/session/practices, harness/guidance, space/repo, space/session/fix_sending, tools/error_display, harness/panes, harness/apps, harness/diagnostics, harness/release.

## Constraint

The page mounts `GuidancePanelView` once, across the top, and each UI below it draws nothing above its own content. Nothing in the panel calls a tool by name or posts to a route by hand: every call is an operation on a generated client (`{Object}ClientGenerated`), which the installer writes from the Python class with its routes and adapter, so the chat bar's `callTool($, 'tool.name')` calls and each app's own copy of a head go away with it. A view changes a field only by calling the operation that changes it, and reads its object through the generated `use{Object}(client)` hook, keeping no copy of its state.

Every pane reads the same session from CDD, so nothing is sent between panes but a notice that something changed: the page follows the Session's version (`Session.after`), and when it moves, the panel reads its objects again and each pane is told, and reads what it shows again. What one pane selected is kept on the Session (`Session.select`), so the panes that follow the parent read it the same way.

## GuidancePage <!-- id:cl-dvbihc -->

The *GuidancePage* is the one page the CDD UIs open in: the GuidancePanel's pane across the top and the PanesView below it. It follows the Session's version while it is open and, when the version moves, refreshes the panel and tells every pane. It is an application class: no Python object stands behind it.

- **Parts.** The page holds the panel and the layout of the panes under it.
- **Change notice.** A version older than the one drawn is never drawn, so a late answer never undoes a press.

+ GuidancePage(panel: GuidancePanel, panes: PanesView, session: SessionClientGenerated)
------
+ << composition >> panel: GuidancePanel
+ << composition >> panes: PanesView
+ << association >> session: SessionClientGenerated
+ version: number
----
+ open(): void
	-> SessionClientGenerated.after
+ changed(version: number): void
	// the Session's version moved: the panel reads its objects again and every pane on is told
	-> GuidancePanel.refresh
	-> PanesView.changed
+ render(): Element
	-> GuidancePanelView.render
	-> PanesView.render

## GuidancePanel <!-- id:cl-gp3n8q -->

The *GuidancePanel* is the view model of the panel's pane. It is made with the generated client of each domain object at the top of the panel, handed in by the page, and keeps them while the page is open. It does no object's work: each operation belongs to the client of the object it changes.

- **Parts.** The GuidancePanel holds the client of each object at the top of the panel; the objects under them, such as the stages, practices, rules and panes, come from those objects' own data.

+ GuidancePanel(repos: ReposClientGenerated, sessions: SessionsClientGenerated, session: SessionClientGenerated, guidance: GuidanceSelectionClientGenerated, layout: PaneLayoutClientGenerated, repo: RepoClientGenerated, fixSending: FixSendingClientGenerated, health: ServerHealthClientGenerated, version: CddVersionClientGenerated)
	// a panel never shows a part whose client it was not handed

// Parts
+ << association >> repos: ReposClientGenerated
+ << association >> sessions: SessionsClientGenerated
+ << association >> session: SessionClientGenerated
+ << association >> guidance: GuidanceSelectionClientGenerated
+ << association >> layout: PaneLayoutClientGenerated
+ << association >> repo: RepoClientGenerated
+ << association >> fixSending: FixSendingClientGenerated
+ << association >> health: ServerHealthClientGenerated
+ << association >> version: CddVersionClientGenerated
+ << composition >> failures: FailureClient[]
	// the failures any pane met, newest first
+ showsGitSync: boolean
	// shown only when the session works on a branch of its own, never on main
----
+ refresh(): void
	-> SessionsClientGenerated.load
	-> GuidanceSelectionClientGenerated.load
	-> PaneLayoutClientGenerated.load
+ failed(failure: string, context: string, retry: () => Promise<unknown>): void
	// the CddApi hands every call that failed here, so it shows under the panel
	-> FailureClient.describe

## GuidancePanelView <!-- id:cl-gv5d1r -->

The *GuidancePanelView* draws the GuidancePanel as its own pane across the top of the page: the repositories, the session, the git buttons, the guidance selection, the panes' switches, the chat, the apps and the version, then the failures under them. It draws one view for each object at the top of the panel and lays them out; every view below those is drawn by the view of the object that holds it.

+ GuidancePanelView(panel: GuidancePanel)
------
+ << association >> panel: GuidancePanel
----
+ render(): Element
	-> ReposView.render
	-> SessionsView.render
	-> SessionView.render
	-> RepoView.render
	-> GuidanceSelectionView.render
	-> PaneTogglesView.render
	-> FixSendingView.render
	-> ServerHealthView.render
	-> CddVersionView.render
	-> FailureView.render

**What each UI removes.** Each UI becomes a pane of the GuidancePage and removes from its own head every function the panel now draws, in the same change, so the page never shows two controls for one operation. Its `WindowSyncBar` goes too: a pane's parent and sync are on its title in the PanesView. The rest of each UI is refactored to this domain-shaped approach later; until then it keeps its own content and the functions the panel does not draw. The chat bar stays in Claude Code, outside the page.

| UI (pane kind) | Removes from its head | Keeps for now |
|---|---|---|
| CDD Kanban (`kanban`), `space/kanban/app/src/kanban/board/` | `HeaderSwitchesView` (Active session only, Send fixes directly); `ChatPickerView`; `HeaderActionsView`'s Graph button and Update; `ServerBandView`, `UnsavedBandView`, `UnreadableBandView`, `BandsView`, `ToastsView`, `PageFailureView` and `PageFailures`, replaced by `FailureView`; `ViolationsBandView`'s count, replaced by the RulesCollectionView's count | The brand mark, the ticket count, + Ticket (until SessionsView's + Ticket lands), `ChatMessagesView`, the columns and cards with their Handoff and Close |
| Chat bar (`chat-bar`), `harness/chat-ui/pane/hooks/chat-bar/` | `MainChatListsView`, `SessionNameView`, `SessionListView`, `NewSessionFolderView`, `BacklogToggleView`, `TicketChoicesView`, `RepoListView`; the handoff `IconButtonView`; `PushButtonsView` and `PushDialogView`; `StageButtonsView`, `PracticeDotView`, `SessionCardView`, `FormatChipsView` and `formatGlyphOf`; `ServerHealthBandView`, `ServerHealthIconsView`, `ServerHealthPanelView`; `VersionBadgeView` and `UpdateDialogView`; `FailureView` with its own `FailureClient` and `FIX_STAGES_SAID`, and `ProblemView`; every `callTool($, 'tool.name')` they make | `CloseView`, the restart button, `OverlayChipsView` and `OverlayListView` (the graph view's overlays), `ActionButtonView`, `FilesButtonView`, `DebugButtonView`, `RepositoryRequiredView` |
| File Explorer and Content Viewer (`file-explorer`, `content-viewer`), `harness/files_app/app/files/` | `StageTogglesView`, `PracticeTogglesView`, `FormatTogglesView` and `format-chips.ts`, `ReadsTogglesView`'s Rules toggle, `SendsDirectlyView` and `fix-sending.ts`; `FailureBandView`, `FailureFixView`, `FixStageView` and `FailureFixes`; the problem line; `WindowSyncBar` | `FilesHeadView`'s title, `ScopeTogglesView`, the Cross-file read toggle, `ThemeToggleView`, `ViolationsPanelView`, `FormatAlignmentView`, `GraphNodeFilterView` |
| Knowledge Graph (`knowledge-graph`), `harness/graph/app/` | `FilterView`'s practice filter and the rules list of `NodeFilterLists`; `FolderBar`'s session choice, replaced by SessionsView; `FailureToasts` and `GraphFailures`, replaced by `FailureView`; `WindowSyncBar` | `SiteNav`, `OverlayCatalog` and `OverlayItems`, the node type and relationship lists of `NodeFilterLists` (the `filter` topic), `ExplorerErrorBoundary`, `FixButton` |
| Story UI (`story-ui`), `cdd_guidance/practices/stories/app/story-map/` | `FormatTogglesView`; the ticket scope toggle, replaced by SessionsView's Active session only; `FailureBandView` and `StoryMapFailures`, replaced by `FailureView` | `StoryMapToolbar`'s brand and open file, the theme, `SaveStatusView`, `StoryMapFailureView` |
| Story Explorer (`story-explorer`), `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html` | Nothing: the explorer draws no head of its own. It becomes a pane through the StoryExplorerPane below. | The whole explorer, as the canvas renders it |

## StoryExplorerPane <!-- id:cl-sx4w9e -->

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

## StoryExplorerView <!-- id:cl-sx7v2k -->

The *StoryExplorerView* is the story explorer the UX practice renders into each canvas version (`explorer.dc.html`), loaded as it is: the live screen on the left and the story hierarchy on the right. The pane drives it through the same `go`, given a StoryPlace, that the canvas's screens call, and hears its selection through one callback, so the explorer itself does not change.

+ StoryExplorerView(canvasVersion: string, onSelect: (place: StoryPlace) => void)
------
+ canvasVersion: string
----
+ go(place: StoryPlace): void
+ render(): Element
---<<composition>>--> StoryPlace

## StoryPlace <!-- id:cl-sp3q8w -->

The *StoryPlace* is where the explorer stands: the story and scenario by identity, the row of an outline's examples and the step group, the place one selection names and one `go` moves to. A value, so a place is passed whole and compared whole.

+ StoryPlace(story: string, scenario: string, row: number, group: number)
------
+ story: string
+ scenario: string
+ row: number
+ group: number

---

# space/session

The views of the sessions and of the open session (`space/session/app/`). *Sessions* and *Session* are the Python objects; their clients, routes and adapters are generated from them.

- **Purpose:** show the open session and let a person switch, create, hand off and add work to it from the panel.
- **Seam (terms):** SessionsClientGenerated, SessionsView, SessionClientGenerated, SessionView.
- **Dependencies (one-way):** space/kanban, space/session/practices.

## Constraint

*Sessions* gains `@language_adapter(language="typescript")`, with `switch` and `restrict_to_active` returning the Sessions, so a page can list, switch and restrict sessions; today only the chat bar can, by tool name.

*Session* gains `version` and `after(version)`, the one change notice every pane follows, moved on by every change to what the panes show, and `selection` with `select(node_ids)`, what the parent pane selected; the window hub's `selection` topic and `since` go with them.

## SessionsClientGenerated : Sessions <!-- id:cl-bngled -->

The *SessionsClientGenerated* is the browser's Sessions, written by the installer from the Python *Sessions*: the sessions a person can open, the one open, and whether the windows act only on it. Each operation posts to its route and takes on the Sessions Python answers.

+ SessionsClientGenerated(api: CddApi, state: SessionsData)
------
+ sessions: SessionData[]
+ current: SessionData
+ isActiveOnly: boolean
+ switch(name: string, create: boolean): SessionsClientGenerated
	-> Sessions.switch
+ restrictToActive(isOn: boolean): SessionsClientGenerated
	// while on, no action of any pane reaches a session but the active one
	-> Sessions.restrict_to_active

## SessionsView <!-- id:cl-usrnwm -->

The *SessionsView* draws the Sessions: the session picker, Create, the Active session only switch, and + Ticket, which is the BacklogItem's own new-object form. It composes `SessionsViewGenerated`, replacing the sessions field with the picker. Each session in the picker shows its branch, and pressing one opens that session's ticket in its own worktree, on its own branch, in a chat of its own: the picker builds `TicketClientGenerated.named(api, name)` and calls `activate`, as the chat bar's session list does today by tool name. The repository's main session is opened from the ReposView, which opens the repository on main. It replaces the chat bar's `SessionListView`, `TicketChoicesView`, `BacklogToggleView`, `NewSessionFolderView` and the session half of `MainChatListsView`.

+ SessionsView(sessions: SessionsClientGenerated, api: CddApi)
------
+ << association >> sessions: SessionsClientGenerated
----
+ render(): Element
	-> SessionsViewGenerated.render
	-> TicketClientGenerated.activate
	-> BacklogItemNewViewGenerated.render

## SessionClientGenerated : Session <!-- id:cl-zujluj -->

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

## SessionView <!-- id:cl-5g2zt7 -->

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

- **Purpose:** toggle the stages, practices, patterns, fidelities and formats once, for every open pane.
- **Seam (terms):** GuidanceSelectionView, StageSelectionView, PracticeSessionOutputView, FidelitySessionOutputView, FormatGroupView.
- **Dependencies (one-way):** harness/guidance.

## Constraint

The selection stays the session's: no pane keeps its own copy. A press is drawn at once and moves the Session's version, and the GuidancePage, told the version moved, has the selection read again, so every pane shows the same selection.

## GuidanceSelectionClientGenerated : GuidanceSelection <!-- id:cl-qxxcth -->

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

## GuidanceSelectionView <!-- id:cl-vm2gw5 -->

The *GuidanceSelectionView* draws the selection as the GuidanceSelection holds it: one StageSelectionView for each stage, one PracticeSessionOutputView for each practice and pattern, and one FormatGroupView for each format group. It builds each object's client from the data the selection sent, so a press goes to that object's own tool.

+ GuidanceSelectionView(selection: GuidanceSelectionClientGenerated, api: CddApi)
------
+ << association >> selection: GuidanceSelectionClientGenerated
----
+ render(): Element
	-> StageSelectionView.render
	-> PracticeSessionOutputView.render
	-> FormatGroupView.render

## StageSelectionClientGenerated : StageSelection <!-- id:cl-9g6w72 -->

The *StageSelectionClientGenerated* is the browser's StageSelection, written by the installer.

+ StageSelectionClientGenerated(api: CddApi, state: StageSelectionData)
------
+ name: string
+ title: string
+ isSelected: boolean
+ toggle(isSelected: boolean): StageSelectionClientGenerated
	-> StageSelection.toggle

## StageSelectionView <!-- id:cl-o8vosl -->

The *StageSelectionView* draws one stage as a button, pressed while it is chosen; a press calls `toggle`. It composes `StageSelectionViewGenerated`, which draws `isSelected` as the input `toggle` edits.

+ StageSelectionView(stage: StageSelectionClientGenerated)
------
+ << association >> stage: StageSelectionClientGenerated
----
+ render(): Element
	-> StageSelectionViewGenerated.render

## PracticeSessionOutputClientGenerated : PracticeSessionOutput <!-- id:cl-qchro7 -->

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

## PracticeSessionOutputView <!-- id:cl-52bzns -->

The *PracticeSessionOutputView* draws one practice or pattern as the PracticeSessionOutput holds it: its dot in its colour, which turns the practice on and off, then one FidelitySessionOutputView for each of its fidelities of a chosen stage, and one RulesCollectionView for its shared rules.

+ PracticeSessionOutputView(practice: PracticeSessionOutputClientGenerated)
------
+ << association >> practice: PracticeSessionOutputClientGenerated
----
+ render(): Element
	-> PracticeSessionOutputViewGenerated.render
	-> FidelitySessionOutputView.render
	-> RulesCollectionView.render

## FidelitySessionOutputClientGenerated : FidelitySessionOutput <!-- id:cl-sq0ie3 -->

The *FidelitySessionOutputClientGenerated* is the browser's FidelitySessionOutput, written by the installer: one fidelity of one practice in the session, whether it is selected, its formats, and its own rules.

+ FidelitySessionOutputClientGenerated(api: CddApi, state: FidelitySessionOutputData)
------
+ name: string
+ practiceName: string
+ isEnabled: boolean
+ chosenFormats: string[]
+ offeredFormats: string[]
+ rules: RulesCollectionData
+ select(isSelected: boolean): FidelitySessionOutputClientGenerated
	-> FidelitySessionOutput.select
+ chooseFormat(format: string, isChosen: boolean): FidelitySessionOutputClientGenerated
	-> FidelitySessionOutput.choose_format

## FidelitySessionOutputView <!-- id:cl-c4rvn4 -->

The *FidelitySessionOutputView* draws one fidelity as a button under its stage, pressed while it is selected, and under it the RulesCollectionView of the fidelity's own rules.

+ FidelitySessionOutputView(fidelity: FidelitySessionOutputClientGenerated)
------
+ << association >> fidelity: FidelitySessionOutputClientGenerated
----
+ render(): Element
	-> FidelitySessionOutputViewGenerated.render
	-> RulesCollectionView.render

## FormatGroupClientGenerated : FormatGroup <!-- id:cl-obbsed -->

The *FormatGroupClientGenerated* is the browser's FormatGroup, written by the installer.

+ FormatGroupClientGenerated(api: CddApi, state: FormatGroupData)
------
+ label: string
+ formats: string[]
+ isChosen: boolean
+ choose(isChosen: boolean): FormatGroupClientGenerated
	-> FormatGroup.choose

## FormatGroupView <!-- id:cl-cmfgl0 -->

The *FormatGroupView* draws one format group as a chip with its glyph, pressed while it is chosen. Choosing a group unchooses the others, except while the File Explorer is the parent pane, which takes several formats at once. It replaces the chat bar's `formatGlyphOf`, the Files app's copy of it, the board's tile chips and the Story UI's `FormatTogglesView`.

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

## RulesCollectionClientGenerated : RulesCollection <!-- id:cl-bb0q37 -->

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

## RulesCollectionView <!-- id:cl-gn8yao -->

The *RulesCollectionView* draws one collection of rules as the RulesCollection holds it: the Rules switch, which turns the whole collection on or off, its violation count, and one RuleView for each of its rules. It composes `RulesCollectionViewGenerated` and replaces its `rules` field with the list of RuleViews. The count opens the Violations window on the collection's practice and fidelity, so the report stays in its own window.

+ RulesCollectionView(rules: RulesCollectionClientGenerated, violations: AppClientGenerated)
------
+ << association >> rules: RulesCollectionClientGenerated
+ << association >> violations: AppClientGenerated
----
+ render(): Element
	-> RulesCollectionViewGenerated.render
	-> RuleView.render
+ openViolations(): void
	-> AppClientGenerated.open

## RuleClientGenerated : Rule <!-- id:cl-a909jo -->

The *RuleClientGenerated* is the browser's Rule, written by the installer.

+ RuleClientGenerated(api: CddApi, state: RuleData)
------
+ slug: string
+ body: string
+ isOn: boolean
+ turnOn(isOn: boolean): RuleClientGenerated
	-> Rule.turn_on

## RuleView <!-- id:cl-n8vzg3 -->

The *RuleView* draws one rule: its slug with a switch that turns it on or off, and its body when opened. It composes `RuleViewGenerated`, which draws `isOn` as the input `turnOn` edits.

+ RuleView(rule: RuleClientGenerated)
------
+ << association >> rule: RuleClientGenerated
----
+ render(): Element
	-> RuleViewGenerated.render

---

# space/repo

The views of the session's repository and of the repositories beside it (`space/repo/app/`). *Repo* and *Repos* are the Python objects.

- **Purpose:** commit, push, push to main and pull the session's branch from the panel, and open any repository in the repos folder in a chat of its own.
- **Seam (terms):** RepoClientGenerated, RepoView, ReposClientGenerated, ReposView.
- **Dependencies (one-way):** *(none)*

## Constraint

*Repo* gains `pull`, which no tool offers today. Stories: Sync Session Branch With Git, a later increment.

*Repos* gains `@language_adapter(language="typescript")`; `siblings` and `folder` become `@data_field`s, *SiblingRepo*'s name, path, branch, `is_published` and `has_cdd` become `@data_field`s, and `open` and `set_folder` return the Repos instead of a sentence, the steps `open` took going to the call's progress, so a page can list and open repositories; today only the chat bar can, by tool name.

## RepoClientGenerated : Repo <!-- id:cl-a8ccvo -->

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

## RepoView <!-- id:cl-v275pj -->

The *RepoView* draws Commit, Push, Push to main and Pull, and the commit or the failure each answers. It composes `RepoViewGenerated`, which draws each operation as a button or a small form. It replaces the chat bar's `PushButtonsView` and `PushDialogView`.

+ RepoView(repo: RepoClientGenerated)
------
+ << association >> repo: RepoClientGenerated
----
+ render(): Element
	-> RepoViewGenerated.render

## ReposClientGenerated : Repos <!-- id:cl-rp6s2n -->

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

## ReposView <!-- id:cl-rv3k8p -->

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

*FixSending* becomes a toolset with `@language_adapter` and `@identity`, and `Board.set_sends_fixes_directly` goes: the board's switch, the Files app's `fix-sending.ts` and the chat bar's chat folder read and turn the one FixSending.

## FixSending <!-- id:cl-fs8a3w -->

The *FixSending* is where the page's messages go: the chat chosen for them and whether a message is sent straight to that chat or put in its prompt for the person to edit first. It is kept beside the board's file, so a choice made in one window holds in every other at once.

- **Choosing the Chat.** The FixSending keeps the chat chosen, the chat that opened the page until a person chooses another.
- **Sending.** The FixSending asks the Chat to take a message, sent straight or put in its prompt as the switch says.

+ FixSending(board_file: Path, chats: Chats)
------

// Choosing the Chat
+ << association >> chat: Chat
+ choose_chat(chat: str): FixSending
	-> Chats.show

// Sending
+ sends_directly: boolean
	// off until a person turns it on
+ send_directly(is_on: boolean): FixSending
+ send(text: string): ChatMessage
	-> Chat.send

## FixSendingClientGenerated : FixSending <!-- id:cl-aap61k -->

The *FixSendingClientGenerated* is the browser's FixSending, written by the installer. A FailureView sends a failure's fix command through it, so the errors module never reaches the session.

+ FixSendingClientGenerated(api: CddApi, state: FixSendingData)
------
+ chat: ChatData
+ sendsDirectly: boolean
+ chooseChat(chat: string): FixSendingClientGenerated
	-> FixSending.choose_chat
+ sendDirectly(isOn: boolean): FixSendingClientGenerated
	-> FixSending.send_directly
+ send(text: string): ChatMessageData
	-> FixSending.send

## FixSendingView <!-- id:cl-gp7h60 -->

The *FixSendingView* draws the chat chosen, the list to choose another from, and the Send directly switch. It composes `FixSendingViewGenerated`, replacing the chat field with a picker of the open chats.

+ FixSendingView(fixSending: FixSendingClientGenerated)
------
+ << association >> fixSending: FixSendingClientGenerated
----
+ render(): Element
	-> FixSendingViewGenerated.render

---

# tools/error_display

The views of a failure and its fix (`tools/error_display/app/`). *Failure* and *FailureFix* are the Python objects (`tools/error_display/failure.py`, `failure_fix.py`), already language-adapted; this module refactors the TypeScript half to the same shape as the rest of the panel: one client and one view for each object, the wording and the rules in Python, and one copy for every window.

- **Purpose:** show every failure the same way for every pane, send it to the chat to be fixed, and show how far the fix got.
- **Seam (terms):** FailureClient, FailureView, FailureFixClientGenerated, FailureFixView.
- **Dependencies (one-way):** *(none)*: a FailureView sends through the FixSendingClientGenerated the panel hands it.

## Constraint

The refactor, in one change:

- *FailureFix* gains `said` and `is_final` as `@data_field`s: the sentence each stage shows (`The chat is fixing this.`, `Fixed by the chat: reload the page to get the fix.`, …) and whether the chat has more to report. The installer's `cdd-page-failures.ts` then loses `FIX_STAGES_SAID` and `FINAL_STAGES`, which decide in TypeScript what only Python may decide.
- `cdd-page-failures.ts` goes: `ChatToldFailures` and `FailureFixWatch` are hand-kept classes in the generated layer that belong to no domain object. What they do moves to `FailureClient`, a page-only subclass of the generated `FailureClientGenerated`, kept in `tools/error_display/app/`.
- `FailureClient` and `FailureView` replace the board's `PageFailures` with its bands (`ServerBandView`, `UnsavedBandView`, `UnreadableBandView`, `BandsView`, `ToastsView`, `PageFailureView`), the graph's `GraphFailures` and `FailureToasts`, the Story UI's `StoryMapFailures` and `FailureBandView`, the chat bar's `error-display/failure-client.ts` and `failure-view.tsx` with its `ProblemView`, and the Files app's `FailureFixes`, `FailureBandView`, `FailureFixView` and `FixStageView`.
- Every failure reaches the panel one way: the generated `CddApi` shows a call that failed by handing it to the GuidancePanel (`failed`), never to a pane's own failure list, so a failure in any pane lands under the panel, naming the pane it happened in.

## FailureClient : FailureClientGenerated <!-- id:cl-el76rx -->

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

## FailureFixClientGenerated : FailureFix <!-- id:cl-aadsz6 -->

The *FailureFixClientGenerated* is the browser's FailureFix, written by the installer: how far the chat got fixing one failure, and what to say of it.

+ FailureFixClientGenerated(api: CddApi, state: FailureFixData)
------
+ state: string
+ rootCause: string
+ said: string
+ isFinal: boolean
+ of(failure: string): FailureFixClientGenerated
	-> FailureFix.of

## FailureView <!-- id:cl-t7bn0c -->

The *FailureView* draws one failure under the panel with Retry, Fix with AI Chat and Dismiss, and, once sent, one FailureFixView. It starts from `FailureViewGenerated` and is kept; it is the only failure view any window draws.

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

## FailureFixView <!-- id:cl-ff9v4t -->

The *FailureFixView* draws how far the chat got with one failure: the FailureFix's `said` and its root cause once found. It reads the FailureFix again while the window shows it and `isFinal` is false, and stops reading once it is final, so no page keeps its own list of stages.

+ FailureFixView(fix: FailureFixClientGenerated)
------
+ << association >> fix: FailureFixClientGenerated
----
+ render(): Element
	-> FailureFixClientGenerated.of

---

# harness/panes

The panes of the GuidancePage (`harness/panes`, replacing the window hub of `harness/windows` and `harness/graph/app/sync/`). *PaneLayout* and *Pane* are the Python objects, new: the panes of a project, which are on, in what order and width, which are stacked, which is the parent and which follow it.

- **Purpose:** lay out the UIs as panes under the panel, turn each on and off, by hand or with the practices it shows, and drive the panes that follow from the parent.
- **Seam (terms):** PaneLayoutClientGenerated, PaneClientGenerated, PaneTogglesView, PanesView, PaneView.
- **Dependencies (one-way):** space/session (the Session's version moves when the layout changes), space/session/practices (the practices each pane shows).

## Constraint

*Windows*, its topics and its join, leave, publish and since go: a pane is not a window and passes no messages. *PaneLayout* is kept for the project in its CDD folder, so the page opens as the person left it; every change to it moves the Session's version, the notice the page follows. Turning a practice on or off (`PracticeSessionOutput.enable`) turns the panes that show it on or off (`PaneLayout.show_practice`), except a pane the person turned on by hand, and the board, the File Explorer and the Content Viewer, which show every practice. One pane is the parent at most; choosing another makes the first a child.

## PaneLayoutClientGenerated : PaneLayout <!-- id:cl-qkgtv5 -->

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

## PaneClientGenerated : Pane <!-- id:cl-9az011 -->

The *PaneClientGenerated* is one pane, written by the installer from the Python *Pane*: its kind, its title, the app that houses it, whether it is on, its width, the pane it is stacked on, and whether it is the parent or follows it.

+ PaneClientGenerated(api: CddApi, state: PaneData)
------
+ kind: string
	// kanban, story-ui, file-explorer, content-viewer, knowledge-graph or story-explorer
+ title: string
+ app: string
	// the address of the app that houses it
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
+ makeParent(): PaneClientGenerated
	-> Pane.make_parent
+ sync(isSynced: boolean): PaneClientGenerated
	-> Pane.sync

## PaneTogglesView <!-- id:cl-p0cc69 -->

The *PaneTogglesView* draws, in the panel, one switch for each pane, marked with the colours of the practices it shows, and Sync all. A switch turns its pane on or off; a pane a practice turned on shows that practice's colour on its switch.

+ PaneTogglesView(layout: PaneLayoutClientGenerated, api: CddApi)
------
+ << association >> layout: PaneLayoutClientGenerated
----
+ render(): Element
	-> PaneClientGenerated.turnOn
	-> PaneLayoutClientGenerated.syncAll

## PanesView <!-- id:cl-oqo5l5 -->

The *PanesView* lays the panes that are on out under the panel, left to right in their order, each as wide as its share, with a splitter between two side by side that resizes them, and the panes stacked on one place drawn as one PaneView with a title for each. It tells every pane on when the page says the Session changed.

+ PanesView(layout: PaneLayoutClientGenerated, api: CddApi)
------
+ << association >> layout: PaneLayoutClientGenerated
----
+ render(): Element
	-> PaneView.render
+ changed(): void
	-> PaneView.changed
+ dragSplitter(left: string, width: number): void
	-> PaneClientGenerated.resize

## PaneView <!-- id:cl-x0qxo2 -->

The *PaneView* draws one pane: a title with its name, ◆ Parent, which makes it the parent, the sync switch, which makes it follow the parent, ⧉ Stack, ◀ ▶ to move it and ✕ to turn it off; dragging the title moves it before another pane, and dropping it on another stacks it there. Below the title is the app that houses it, framed at its own address; a notice that the Session changed reaches the app as one message, `changed`, and the app reads again what it shows.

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
+ changed(): void
	// posts `changed` to the app it houses; nothing else passes between panes

---

# harness/apps

The view of one CDD app (`harness/apps/app/`). *App* is the Python object.

- **Purpose:** open any CDD window on the session and lane the window works on, the Violations window among them.
- **Seam (terms):** AppClientGenerated, AppView.
- **Dependencies (one-way):** *(none)*

## AppClientGenerated : App <!-- id:cl-bqyviy -->

The *AppClientGenerated* is the browser's App, written by the installer.

+ AppClientGenerated(api: CddApi, state: AppData)
------
+ name: string
+ status: string
+ open(): AppClientGenerated
	-> App.open

## AppView <!-- id:cl-05s1b6 -->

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

## ServerHealthClientGenerated : ServerHealth <!-- id:cl-1i74xu -->

The *ServerHealthClientGenerated* is the browser's ServerHealth, written by the installer.

+ ServerHealthClientGenerated(api: CddApi, state: ServerHealthData)
------
+ isAnswering: boolean
+ apps: AppData[]
+ report(): ServerHealthClientGenerated
	-> ServerHealth.report
+ restart(): ServerHealthClientGenerated
	-> ServerHealth.restart

## ServerHealthView <!-- id:cl-rbk3zt -->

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

## CddVersionClientGenerated : CddVersion <!-- id:cl-cu1ryk -->

The *CddVersionClientGenerated* is the browser's CddVersion, written by the installer.

+ CddVersionClientGenerated(api: CddApi, state: CddVersionData)
------
+ version: string
+ latest: string
+ isBehind: boolean
+ check(): CddVersionClientGenerated
	-> CddVersion.check

## CddVersionView <!-- id:cl-gq2bua -->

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
