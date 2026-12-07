# space/guidance_panel

The *Guidance Panel* is the one head every CDD window shows: the CDD Kanban, the chat bar, the Story UI, the File Explorer and Content Viewer, the Knowledge Graph app and the Story Explorer. Each part of the panel is the view of one Python owner the MCP tools already expose, reached through its generated TypeScript client (`{Object}ClientGenerated`, `{object}Routes`, `{Object}Adapter`), so the panel adds no rule of its own. A part's client and views sit in the package of the Python class they show (`space/session/app/`, `space/repo/app/`, `tools/error_display/app/`, `harness/windows/app/`, ...); this module only composes them into the head. Stories: (E) Interact With Generated Content Using Guidance Panel in `.context/story-map.md`; thin slice Increment 1, Decoupled And Synchronized UIs.

- **Purpose:** give every window one head, so choosing a session, filtering by stage, fidelity, practice, pattern, format and rules, sending to a chat, showing and fixing errors, and opening another window behave the same in all of them.
- **Seam (terms):** GuidancePanel, GuidancePanelView, PanelWindow.
- **Dependencies (one-way):** space/session, space/session/practices, space/repo, tools/error_display, harness/windows, harness/apps, harness/diagnostics, harness/release, harness/chat.

## Constraint

A window mounts `GuidancePanelView` with the `PanelWindow` it is and draws nothing of its own above its content. Nothing in the panel calls a tool by name: every call goes through a generated client, so the chat bar's `callTool($, 'tool.name')` calls and each app's own copy of a head go away with it.

## PanelWindow <!-- id:cl-pw7k2m -->

The *PanelWindow* is the window a panel heads: its kind, such as `file-explorer`, `content-viewer`, `knowledge-graph`, `story-ui`, `kanban`, `chat-bar` or `story-explorer`, and its title. The PanelWindow is what the panel tells the window hub it is, and what decides the few differences between one window's panel and another's.

- **Window Kind.** The PanelWindow says whether its window takes several formats at once, which only the File Explorer does, and joins the window hub under its kind.

+ PanelWindow(kind: WindowKind, title: string)
------
+ kind: WindowKind
+ title: string
+ takesSeveralFormats: boolean
	// true only for the File Explorer

## GuidancePanel <!-- id:cl-gp3n8q -->

The *GuidancePanel* is the head of one window. It is made with the window it heads and the clients of every part it shows, handed in by the window's page, and it keeps them for the window's life. When the window opens, the GuidancePanel joins the window hub as its PanelWindow and starts each part following its owner; when the window closes, it leaves the hub.

The GuidancePanel does no part's work: the SessionsClient switches sessions, the GuidanceSelectionClient toggles the guidance, the FixSendingClient sends to the chat, the PanelFailures show and fix errors, and the ServerHealthClient opens and restarts. It only says which parts a window shows.

- **Parts.** The GuidancePanel has a session part, a guidance part, a chat part, an errors band and an apps menu; it shows the git part only where the session has a branch of its own.
- **Life.** The GuidancePanel opens with its window and closes with it, joining and leaving the window hub through its WindowSync.

+ GuidancePanel(window: PanelWindow, session: SessionClient, sessions: SessionsClient, guidance: GuidanceSelectionClient, repo: RepoClient, fixSending: FixSendingClient, failures: PanelFailures, health: ServerHealthClient, version: CddVersionClient, sync: WindowSync)
	// a panel never shows a part whose client it was not handed

// Parts
+ << association >> window: PanelWindow
+ << association >> session: SessionClient
+ << association >> sessions: SessionsClient
+ << association >> guidance: GuidanceSelectionClient
+ << association >> repo: RepoClient
+ << association >> fixSending: FixSendingClient
+ << association >> failures: PanelFailures
+ << association >> health: ServerHealthClient
+ << association >> version: CddVersionClient
+ showsGitSync: boolean
	// shown only when the session works on a branch of its own, never on main

// Life
+ << association >> sync: WindowSync
+ open(): void
	// before open, no part reads its owner
	-> sync.join
	-> guidance.follow
	-> failures.watch
+ close(): void
	-> sync.leave

## GuidancePanelView <!-- id:cl-gv5d1r -->

The *GuidancePanelView* draws a GuidancePanel along the top of its window, in one order in every window: the session, the git buttons, the stages and fidelities, the practices and patterns, the formats, the rules, the chat, the apps, then the errors band under them. Each part is the view of its own client; the GuidancePanelView only lays them out.

+ GuidancePanelView(panel: GuidancePanel)
------
+ << association >> panel: GuidancePanel
----
+ render(): Element
	-> SessionHeadView.render
	-> GitSyncView.render
	-> StageTogglesView.render
	-> PracticeTogglesView.render
	-> FormatTogglesView.render
	-> RulesToggleView.render
	-> ChatChoiceView.render
	-> AppsMenuView.render
	-> FailureBandView.render

---

# space/session

The session's clients and views (`space/session/app/`). *Session* and *Sessions* are the Python owners; the panel reaches them through `SessionClientGenerated` and `SessionsClientGenerated`.

- **Purpose:** show the open session and let a person switch, create, hand off and add work to it from any window.
- **Seam (terms):** SessionClient, SessionsClient, SessionHeadView.
- **Dependencies (one-way):** space/kanban (Ticket, BacklogItem), harness/chat.

## Constraint

*Sessions* gains `@language_adapter(language="typescript")`, so a page can switch and list sessions; today only the chat bar can, by tool name.

## SessionClient : SessionClientGenerated <!-- id:cl-sc6h4t -->

The *SessionClient* is the open session as a window shows it: its name, its branch and its worktree, which the Session answers as data, and its latest handoff. The SessionClient asks the Session to write a handoff and reads the one written back.

- **Showing the Session.** The SessionClient answers the session's name, branch and worktree from the Session's data fields.
- **Handing Off.** The SessionClient asks the Session to write its handoff, and shows the latest one.

+ SessionClient(state: SessionData)
------
+ name: string
+ branch: string
+ worktree: string
	// the Session's root: the folder the branch is checked out in

// Handing Off
+ latestHandoff: Handoff
+ handOff(): Handoff
	-> Session.write_handoff

## SessionsClient : SessionsClientGenerated <!-- id:cl-ss2w9b -->

The *SessionsClient* is the sessions a person can open: the one open, the others listed, and whether a window acts only on the active session. The SessionsClient switches to another session, creates one from a new ticket, and adds a backlog item; each is one call on its Python owner, and the window reads the switched session back.

- **Choosing the Session.** The SessionsClient lists the sessions, switches to one, and creates one, asking the Ticket to be created and activated.
- **Adding Work.** The SessionsClient asks a BacklogItem to be created.
- **Active Session Only.** The SessionsClient keeps whether the windows act only on the active session.

+ SessionsClient(state: SessionsData)
------
+ << aggregation >> sessions: SessionData[]
+ << association >> current: SessionClient

// Choosing the Session
+ switchTo(session: SessionData): SessionClient
	-> Sessions.switch
+ create(title: string): SessionClient
	-> Ticket.create
	-> Ticket.activate

// Adding Work
+ addTicket(title: string): BacklogItem
	-> BacklogItem.create

// Active Session Only
+ isActiveOnly: boolean
+ restrictToActive(isOn: boolean): void
	// while on, no action of any window reaches a session but the active one
	-> Sessions.restrict_to_active

## SessionHeadView <!-- id:cl-sh8y3v -->

The *SessionHeadView* draws the session part of the panel: `session · branch · worktree`, the session picker with Create, + Ticket, the Active session only switch and Hand off. Each control calls one operation of the SessionsClient or the SessionClient.

+ SessionHeadView(sessions: SessionsClient)
------
+ << association >> sessions: SessionsClient
----
+ render(): Element

---

# space/session/practices

The guidance selection's client and views (`space/session/practices/app/`). *GuidanceSelection* is the Python owner: its stages, practices and format groups, and the version raised at every change.

- **Purpose:** toggle the stages, fidelities, practices, patterns, formats and rules once, for every open window.
- **Seam (terms):** GuidanceSelectionClient, StageTogglesView, PracticeTogglesView, FormatTogglesView, RulesToggleView.
- **Dependencies (one-way):** harness/windows.

## Constraint

*GuidanceSelection* gains the patterns beside the practices (`PracticeSelection` of a pattern) and a `rules` part with its violations count, so `session.toggle_guidance(part, name)` toggles every choice the panel shows. The selection stays the session's: no window keeps its own copy.

## GuidanceSelectionClient : SessionClientGenerated <!-- id:cl-gs4m7x -->

The *GuidanceSelectionClient* is the session's guidance selection as a window shows it: the stages and fidelities chosen, the practices and patterns, the format groups, and whether rules and violations show. One press is one `toggle_guidance` call; the client draws the press at once, and one waiting read brings back every change made anywhere, so every window shows the same selection.

The GuidanceSelectionClient tells the window hub the filter the selection makes, so a window that shows nodes rather than files, such as the Knowledge Graph app, filters the same way.

- **Stages and Fidelities.** The GuidanceSelectionClient toggles stages, several at once, and the fidelities under them.
- **Practices and Patterns.** The GuidanceSelectionClient toggles practices and the patterns beside them.
- **Formats.** The GuidanceSelectionClient toggles format groups, several at once only in a window that takes several.
- **Rules and Violations.** The GuidanceSelectionClient toggles whether rules and violations show, and reads how many violations the selection holds.
- **Following.** The GuidanceSelectionClient follows the session's selection version and publishes the filter it makes.

+ GuidanceSelectionClient(window: PanelWindow, sync: WindowSync)
	// an answer older than the version drawn is never drawn, so a late read never undoes a press
------
+ << association >> window: PanelWindow
+ version: number

// Stages and Fidelities
+ << composition >> stages: StageSelection[]
+ << composition >> fidelities: FidelitySelection[]
+ toggleStage(stage: StageSelection): void
	-> Session.toggle_guidance
+ toggleFidelity(fidelity: FidelitySelection): void
	-> Session.toggle_guidance

// Practices and Patterns
+ << composition >> practices: PracticeSelection[]
	// a pattern is a PracticeSelection marked as one, toggled beside the practices
+ togglePractice(practice: PracticeSelection): void
	-> Session.toggle_guidance

// Formats
+ << composition >> formats: FormatGroup[]
+ toggleFormat(group: FormatGroup): void
	// in a window that takes one format, choosing a group leaves it the only one chosen
	-> Session.toggle_guidance

// Rules and Violations
+ isShowingRules: boolean
+ violationCount: number
+ toggleRules(): void
	-> Session.toggle_guidance

// Following
+ << association >> sync: WindowSync
+ follow(): void
	-> Session.guidance_selection_after
	-> sync.publishFilter

## StageTogglesView <!-- id:cl-st1q6z -->

The *StageTogglesView* draws one button for each stage and, under the stages chosen, one for each fidelity; each press calls `toggleStage` or `toggleFidelity` on its GuidanceSelectionClient.

+ StageTogglesView(guidance: GuidanceSelectionClient)
------
+ << association >> guidance: GuidanceSelectionClient
----
+ render(): Element

## PracticeTogglesView <!-- id:cl-pt9e2c -->

The *PracticeTogglesView* draws one dot for each practice and pattern in its colour, each press calling `togglePractice`.

+ PracticeTogglesView(guidance: GuidanceSelectionClient)
------
+ << association >> guidance: GuidanceSelectionClient
----
+ render(): Element

## FormatTogglesView <!-- id:cl-ft3r8g -->

The *FormatTogglesView* draws one chip for each format group with its glyph, each press calling `toggleFormat`. It replaces the chat bar's `formatGlyphOf`, the Files app's copy of it, the board's tile chips and the Story UI's `FormatTogglesView`.

+ FormatTogglesView(guidance: GuidanceSelectionClient)
------
+ << association >> guidance: GuidanceSelectionClient
----
+ render(): Element

## RulesToggleView <!-- id:cl-rt5u1k -->

The *RulesToggleView* draws the Rules switch and the violations count; the count opens the Violations window through the ServerHealthClient's apps.

+ RulesToggleView(guidance: GuidanceSelectionClient, health: ServerHealthClient)
------
+ << association >> guidance: GuidanceSelectionClient
+ << association >> health: ServerHealthClient
----
+ render(): Element
+ openViolations(): void
	-> health.open

---

# space/repo

The repository's client and view (`space/repo/app/`). *Repo* is the Python owner.

- **Purpose:** commit, push, push to main and pull the session's branch from any window.
- **Seam (terms):** RepoClient, GitSyncView.
- **Dependencies (one-way):** *(none)*

## Constraint

*Repo* gains `pull`, which no tool offers today. Stories: Sync Session Branch With Git, a later increment.

## RepoClient : RepoClientGenerated <!-- id:cl-rc7i4n -->

The *RepoClient* is the session's repository as the panel shows it. Each button is one Repo tool; the RepoClient shows the commit or branch the tool answers, or the failure it was refused with.

- **Syncing the Branch.** The RepoClient commits, pushes, pushes to main and pulls the session's branch.

+ RepoClient(state: RepoData)
------
+ lastCommit: Commit
+ commit(message: string): Commit
	-> Repo.push_commit
+ push(): Branch
	-> Repo.push_work
+ pushToMain(): Branch
	-> Repo.push_to_main
+ pull(): Branch
	-> Repo.pull

## GitSyncView <!-- id:cl-gv2o9p -->

The *GitSyncView* draws Commit, Push, Push to main and Pull, each calling one operation of its RepoClient. It replaces the chat bar's `PushButtonsView` and `PushDialogView`.

+ GitSyncView(repo: RepoClient)
------
+ << association >> repo: RepoClient
----
+ render(): Element

---

# space/session/fix_sending

Where the panel's messages go (`space/session/fix_sending.py`, its client and view in `space/session/app/`). *FixSending* becomes the Python owner of the chat chosen and of whether a message goes straight to it.

- **Purpose:** choose the chat a window's messages go to, and send each straight to it or into its prompt first.
- **Seam (terms):** FixSending, FixSendingClient, ChatChoiceView.
- **Dependencies (one-way):** harness/chat.

## Constraint

*FixSending* becomes a toolset with `@language_adapter` and `@identity`, and `Board.set_sends_fixes_directly` goes: the board's switch, the Files app's `fix-sending.ts` and the chat bar's chat folder read and turn the one FixSending.

## FixSending <!-- id:cl-fs8a3w -->

The *FixSending* is where a window's messages go: the chat chosen for them and whether a message is sent straight to that chat or put in its prompt for the person to edit first. It is kept beside the board's file, so a choice made in one window holds in every other at once.

- **Choosing the Chat.** The FixSending keeps the chat chosen, the chat that opened the window until a person chooses another.
- **Sending.** The FixSending asks the Chat to take a message, sent straight or put in its prompt as the switch says.

+ FixSending(board_file: Path, chats: Chats)
------

// Choosing the Chat
+ << association >> chat: Chat
+ choose_chat(chat: Chat): FixSending
	-> Chats.show

// Sending
+ sends_directly: boolean
	// off until a person turns it on
+ send_directly(is_on: boolean): FixSending
+ send(text: string): ChatMessage
	-> Chat.send

## FixSendingClient : FixSendingClientGenerated <!-- id:cl-fc4b6e -->

The *FixSendingClient* is the FixSending as a window uses it. It is also the way the errors band sends a failure to be fixed: it fulfils the errors band's FailureSending, so the errors module never reaches the session.

+ FixSendingClient(state: FixSendingData)
------
+ send(text: string): ChatMessage
	-> FixSending.send

## ChatChoiceView <!-- id:cl-cc1f7j -->

The *ChatChoiceView* draws the chat chosen, the list to choose another from, and the Send directly switch.

+ ChatChoiceView(fixSending: FixSendingClient)
------
+ << association >> fixSending: FixSendingClient
----
+ render(): Element

---

# tools/error_display

The errors band (`tools/error_display/app/`). *Failure* and *FailureFix* are the Python owners; `ChatToldFailures` and `FailureFixWatch` are their generated page base.

- **Purpose:** show every failure the same way in every window, send it to the chat to be fixed, and fix it there by itself when the person has said so.
- **Seam (terms):** PanelFailures, FailureSending, FailureBandView.
- **Dependencies (one-way):** *(none)*: it sends through FailureSending, which the session's FixSendingClient fulfils.

## Constraint

`PanelFailures` replaces the board's `PageFailures`, the graph's `GraphFailures`, the Story UI's `StoryMapFailures`, the chat bar's `FailureClient` with its own `FIX_STAGES_SAID`, and the Files app's `FailureFixes`.

## FailureSending <!-- id:cl-fd5g2h -->

The *FailureSending* is what the errors band needs of a chat: one way to send a fix prompt. The session's FixSendingClient fulfils it.

FailureSending()
------
----
send(text: string): ChatMessage

## PanelFailures : ChatToldFailures <!-- id:cl-pf6j8l -->

The *PanelFailures* are the failures one window has met, each described by the Failure that names its kind, causes and fix command. The PanelFailures show a failure once, tell it to the chat once, and watch the FailureFix the chat reports while it fixes it, so the band says how far the fix got.

- **Showing Errors.** The PanelFailures keep the failures met and show each once.
- **Fixing Errors.** The PanelFailures send a failure's fix command through their FailureSending, straight to the chat when the FixSending sends directly, and follow the FailureFix it reports.

+ PanelFailures(sending: FailureSending)
------

// Showing Errors
+ << composition >> failures: Failure[]
+ show(failure: Failure): void
	-> Failure.describe

// Fixing Errors
+ << association >> sending: FailureSending
+ sendToFix(failure: Failure): FailureFix
	-> sending.send
+ watch(): void
	-> FailureFix.of

## FailureBandView <!-- id:cl-fb3k9m -->

The *FailureBandView* draws the band under the panel: each failure with Retry, Fix with AI Chat and Dismiss, and the fix's stage while the chat works on it.

+ FailureBandView(failures: PanelFailures)
------
+ << association >> failures: PanelFailures
----
+ render(): Element

---

# harness/windows

The window hub's page side (`harness/windows/app/`, moved from `harness/graph/app/sync/`). *Windows* is the Python owner.

- **Purpose:** keep every open window of a project in step.
- **Seam (terms):** WindowSync.
- **Dependencies (one-way):** *(none)*

## WindowSync : WindowsClientGenerated <!-- id:cl-ws7n1o -->

The *WindowSync* is one window's way to the hub: it joins as its window, says what a person selected or filtered there, and asks once a second what to follow. It never says back what it did while following another window.

- **Joining.** The WindowSync joins the hub as its window and leaves it when the window closes.
- **Following.** The WindowSync publishes the window's selection and filter and hands on what the hub says to follow.

+ WindowSync(state: WindowsData)
------

// Joining
+ join(window: PanelWindow): void
	-> Windows.join
+ leave(): void
	-> Windows.leave

// Following
+ publishFilter(filter: FilterSelection): void
	-> Windows.publish
+ follow(): WindowMessage[]
	-> Windows.since

---

# harness/diagnostics

The apps menu and the server's health (`harness/diagnostics/app/`). *ServerHealth* and *App* are the Python owners.

- **Purpose:** open any CDD window, and reconnect or restart CDD when it stops answering.
- **Seam (terms):** ServerHealthClient, AppsMenuView.
- **Dependencies (one-way):** harness/apps.

## ServerHealthClient : ServerHealthClientGenerated <!-- id:cl-hc2p5q -->

The *ServerHealthClient* is the cdd server and its apps as a window sees them. It opens an app on the session and lane the window works on, reconnects when the server stops answering, and asks the server to restart.

- **Opening Windows.** The ServerHealthClient lists the apps and asks an App to open.
- **Keeping CDD Running.** The ServerHealthClient reconnects after the server stops answering and asks it to restart.

+ ServerHealthClient(state: ServerHealthData)
------

// Opening Windows
+ << aggregation >> apps: App[]
+ open(app: App): App
	-> App.open

// Keeping CDD Running
+ isAnswering: boolean
+ reconnect(): void
	-> ServerHealth.report
+ restart(): void
	-> cdd.restart

## AppsMenuView <!-- id:cl-am8r3s -->

The *AppsMenuView* draws the menu of every window to open, with each app's status, and the Reconnect and Restart buttons.

+ AppsMenuView(health: ServerHealthClient)
------
+ << association >> health: ServerHealthClient
----
+ render(): Element

---

# harness/release

CDD's version (`harness/release/app/`). *CddVersion* is the Python owner.

- **Purpose:** show the CDD version running and update it.
- **Seam (terms):** CddVersionClient.
- **Dependencies (one-way):** *(none)*

## CddVersionClient : CddVersionClientGenerated <!-- id:cl-vc4t6u -->

The *CddVersionClient* is the CDD version the server runs, the latest released, and whether it stands behind. Updating sends the install-latest command to the chat the window works with.

+ CddVersionClient(state: CddVersionData)
------
+ version: string
+ latest: string
+ isBehind: boolean
+ update(): void
	-> CddVersion.check
