import type { CddApi } from '@cdd/cdd-shared'
import { PageSending } from '@cdd/harness/graph/drawn-edits'
import { RefusedEntries } from '@cdd/harness/graph/node-view'
import { EditsMadeElsewhere, GraphChangesFollowed } from '@cdd/harness/graph/graph-changes-followed'
import { NodeTree } from '@cdd/harness/graph/node-tree'
import { ChatClientGenerated } from '../../../../../harness/chat/web/generated/chat'
import { TicketClientGenerated } from '../../../../../space/kanban/web/generated/ticket'
import { SessionClientGenerated, type AreaNodeData, type ChangedNodeData, type FileEntryData, type NodeSourceData, type RangeData, type SessionFileData } from '../../../../../space/session/web/generated/session'
import { SessionGraphReads } from '@cdd/harness/graph/session-graph-reads'
import { FixSendingClientGenerated } from '../../../../../space/session/web/generated/fix-sending'
import type { ViolationData } from '../../../../../space/kanban/web/generated/ticket'
import type { SourceCallout } from '../source/source-callouts'
import { WindowSync, isPaneOfThisPage, type SyncedSelection } from '@cdd/harness/windows/window-sync'

import { ChatContext } from './chat-context'
import { ChosenInPanes } from './chosen-nodes'
import { chosenChatOf } from './fix-sending'
import { FileBar, publishedOf } from './file-bar'
import { FileBrowser } from './file-browser'
import { FileCallouts } from './file-callouts'
import { FileCommentsActions } from './file-comments-actions'
import { SessionComments } from './session-comments'
import { FileMembers } from './file-members'
import { FileMenu } from './file-menu'
import { SessionAreas } from './session-areas'
import type { FilesLink } from './files-link'
import { FilesGraph } from './files-graph'
import { FilesFoldKeys } from './files-fold-keys'
import { FilesNotices } from './files-notices'
import { isDrawio, isWhiteboard } from './files-paths'
import type { ExplorerTrees } from '@cdd/harness/graph/explorer-trees'
import type { ChosenNode } from '@cdd/harness/graph/chosen-nodes'
import { FilesStore, type FilesScope, type SelectedNode } from './files-state'
import { formatGlyphOf } from '@session-practices-web/format-chips'
import { ChosenRules } from '@cdd/harness/graph/node-rules'
import { GuidanceSelector } from './guidance-selector'
import { LinkedFile, followsALink } from './linked-file'
import { OpenFiles } from './open-files'
import { PageFrames } from './page-frames'
import { ShownContentFollowed } from './shown-content-followed'
import { reasonOf } from '@cdd/cdd-page-failures'
import { ReadInTurn } from '@cdd/cdd-browser-api'

// The Files app's page: the files its link names, read once, and the one open, read when opened and again when the
// change log names a node it holds or a comment on it changes state (ShownContentFollowed). A .drawio file shows in the
// draw.io editor instead, and a whiteboard file as its board.
export class FilesPage {
  readonly store = new FilesStore()
  readonly session: SessionClientGenerated
  // Where the session's nodes are: a node's lines, a file's members and nodes, read through the base.
  readonly graphReads: SessionGraphReads<RangeData, NodeSourceData, AreaNodeData>
  // The ticket whose session the page shows, which lists its files and the violations its reports find.
  readonly ticket: TicketClientGenerated
  // Every comment of the session, on lines and on nodes, in the one client every pane and the guidance panel use.
  readonly sessionComments: SessionComments
  readonly comments: FileCommentsActions
  // The comments on the file a link opened beside the open file, kept on that file's lines.
  readonly linkedComments: FileCommentsActions
  readonly fileBar = new FileBar(this.store)
  readonly guidance: GuidanceSelector
  readonly notices: FilesNotices
  readonly chatContext: ChatContext
  readonly menu: FileMenu
  // The session's three areas, which the file menu adds what a file holds to.
  readonly areas: SessionAreas
  // The page's one sending of edits, which every pane showing nodes joins: the Knowledge Graph's tree, the File Explorer's
  // graph list and the chosen nodes the Content Viewer and the Node Editor show, so an edit made in any is drawn in all.
  readonly edits = new PageSending<ExplorerTrees>()
  // What a person typed in each refused edit of a node view drawn on the page, kept once for every pane by the node's
  // place and following it where the page's sending moves it, as the Story UI keeps its own (third judge of card
  // 5257b958bc64, fault 4: the File Explorer's and the Node Editor's node views each kept their own, and lost the words
  // once drawn again at the node's new path).
  readonly refusedEntries = new RefusedEntries()
  // The page's one following of the session's graph (session.graph_changes_after), which every pane showing nodes joins,
  // so a node a chat edits changes in each pane showing it through one call held open.
  readonly changes: GraphChangesFollowed<ChangedNodeData>
  // The page's tree of the session's graph, which the Knowledge Graph's pane joins while it shows (NodeTree.joinedBy), and
  // the File Explorer's graph list shares while one read serves both (NodeTree.sharedBy): it lives on in the page while
  // the pane is off, following the graph's changes, so the pane turned on again reads only what the edits it missed
  // changed, never the trees whole.
  readonly tree: NodeTree<ChangedNodeData>
  readonly graph: FilesGraph
  // The nodes a person chose in any pane, which the Content Viewer shows in place of a whole file.
  readonly nodes: ChosenInPanes
  readonly openFiles = new OpenFiles(this.store)
  readonly foldKeys: FilesFoldKeys
  readonly callouts: FileCallouts
  readonly members: FileMembers
  readonly frames: PageFrames
  readonly linkedFile: LinkedFile
  // Where every message the page sends goes, the chat chosen and Send directly, which the guidance panel reads and turns
  // through this same client.
  readonly fixSending: FixSendingClientGenerated
  // The page as one of the project's windows: it says what a person selects in it, and follows the window
  // that drives it.
  readonly sync: WindowSync
  // The Content Viewer's and the Node Editor's own windows, each the parent, a child or off, as every pane is.
  readonly viewerSync: WindowSync
  // The Story UI pane's window, which drives or follows the others as every pane's does (card 1a0d457442ba).
  readonly storyUiSync: WindowSync
  readonly editorSync: WindowSync
  // What the Content Viewer shows, read again for the edits made elsewhere that the page's following names in it.
  readonly shownContent: ShownContentFollowed
  // The link's line shows in the file the link opens until the person opens another file or selects a node.
  private showsLinkedLine = true
  // Whether the open files are drawn anywhere: with none drawing them, a file pressed is marked open and not read.
  private drawsFiles = true
  // The open file's reads, one at a time (ReadInTurn): a read asked while one is out is made once that one ends, so an
  // older read that answers last never puts back what a newer one showed, such as a comment the chat has processed.
  // Another file opened gets reads of its own, so it never waits behind a read of the file it replaced.
  private openReads = { path: '', reads: new ReadInTurn(() => this.readOpenOnce(), null) }

  // showViewer turns the Content Viewer on, when it is off; showEditor turns the Node Editor on.
  constructor(
    readonly api: CddApi,
    readonly link: FilesLink,
    showViewer: () => void = () => undefined,
    showEditor: () => void = () => undefined,
    fixSending: FixSendingClientGenerated = new FixSendingClientGenerated(api),
  ) {
    this.fixSending = fixSending
    this.refusedEntries.namedBy(this.edits.places)
    this.session = SessionClientGenerated.named(api, link.sessionFile)
    this.graphReads = new SessionGraphReads(() => this.session)
    this.ticket = TicketClientGenerated.named(api, link.ticket)
    this.notices = new FilesNotices(this.store, api, fixSending)
    this.foldKeys = new FilesFoldKeys(this.session, this.notices)
    this.callouts = new FileCallouts(this.store, this.session)
    this.members = new FileMembers(this.store, this.session, this.notices)
    this.frames = new PageFrames(api, link.sessionFile)
    this.chatContext = new ChatContext(this.session, fixSending, this.notices)
    this.menu = new FileMenu(this, new FileBrowser(this.session, this.notices))
    this.sessionComments = new SessionComments(this)
    this.comments = new FileCommentsActions(this, () => this.state.file?.path ?? '')
    this.linkedComments = new FileCommentsActions(this, () => this.state.linked?.file?.path ?? '')
    this.linkedFile = new LinkedFile(this.store, this.callouts, this.notices)
    this.changes = new GraphChangesFollowed(() => this.session, (reason, doing) => this.notices.fail(reason, doing, { kind: 'graph_view' }), 'the Graph app')
    this.tree = NodeTree.fromPage<ChangedNodeData>(this.edits, this.changes, () => this.session, (reason, doing) => this.notices.fail(reason, doing, { kind: 'graph_view' }), "the Graph app's tree")
    this.graph = new FilesGraph(this.store, this.session, this.api, this.fileBar, this.notices, () => this.nodes, selected => this.showLines(selected), fixSending, this.edits, this.changes, this.tree, () => this.sync)
    this.nodes = new ChosenInPanes(this, {
      store: this.store,
      edits: this.edits,
      listedPaths: () => this.graph.paths,
      wholeFileNodeIds: () => this.state.graph.selected.map(node => node.nodeId),
      showNodesOnly: nodes => this.showNodesOnly(nodes),
      showViewer,
      showEditor,
      showLines: lines => this.showLines(lines),
      open: path => this.open(path),
      isCollapsed: key => this.openFiles.isCollapsed(key),
      toggle: key => this.openFiles.toggle(key),
      fileOf: path => this.chosenFileOf(path),
      ownEditAnswered: answer => this.shownContent.ownEditAnswered(answer),
      sendFix: async prompt => {
        await this.fixSending.send(prompt)
      },
      failed: (reason, doing) => this.notices.fail(reason, doing, { kind: 'file_display' }),
    })
    this.shownContent = new ShownContentFollowed(this)
    this.areas = new SessionAreas(this.session, this.notices, () => this.graph.areasChanged())
    this.guidance = new GuidanceSelector(this)
    this.sync = new WindowSync(api, 'file-explorer', 'File Explorer', reason => this.notices.fail(reason, 'Keeping the Files app in step with the other windows'))
    this.viewerSync = new WindowSync(api, 'content-viewer', 'Content Viewer', reason => this.notices.fail(reason, 'Keeping the Content Viewer in step with the other windows'))
    this.editorSync = new WindowSync(api, 'node-editor', 'Node Editor', reason => this.notices.fail(reason, 'Keeping the Node Editor in step with the other windows'))
    this.storyUiSync = new WindowSync(api, 'story-ui', 'Story UI', reason => this.notices.fail(reason, 'Keeping the Story UI in step with the other windows'))
  }

  // The Content Viewer pane was turned on or off beside the File Explorer: turned on, it reads the file marked open.
  async drawFiles(isDrawn: boolean): Promise<void> {
    if (isDrawn === this.drawsFiles) return
    this.drawsFiles = isDrawn
    if (isDrawn && this.state.openPath) await this.readOpen(this.state.openPath)
  }

  get state() {
    return this.store.state
  }

  // Read the files the link names and open the one it names, else the first. A return to the page reads nothing, the same
  // in every pane: the page's following of the change log reads again what an edit changed (ShownContentFollowed), and
  // nothing else changes what it shows (card b4ff53a63098). Answers what stops it.
  start(): () => void {
    this.fileBar.restoreWidth()
    void this.list()
    void this.readPlace()
    void this.foldKeys.read()
    void this.readWorkpathFiles()
    const stopComments = this.sessionComments.follow()
    const stopFollowing = this.follow()
    return () => {
      stopFollowing()
      stopComments()
    }
  }

  // The File Explorer's window joins the project's windows, from its pane and only while that pane shows, as the Content
  // Viewer's and the Node Editor's do (ContentViewerPane, NodeEditorPane), so a pane turned off never takes the parent
  // nobody sees; it follows the one driving this page: a selection shows the nodes it names, or opens the first file it
  // names. A selection made in another pane of this page, such as the Knowledge Graph app, shows already, since the
  // page's panes share it: the File Explorer marks the files that hold it (markFilesOf). Answers what leaves them.
  joinWindows(): () => void {
    const stopSelection = this.sync.onSelection((selection, window) => (isPaneOfThisPage(window) ? this.markFilesOf(selection) : this.followSelection(selection)))
    // The nodes another window opened and closed open and close in the list too, both ways (card 1fdf43015170).
    const stopOpened = this.sync.onOpened(({ opened, closed }) => this.graph.openNodes.followed(opened, closed))
    const leave = this.sync.start()
    return () => {
      stopSelection()
      stopOpened()
      leave()
    }
  }

  // What a pane of this page the File Explorer follows selected: the files it names, else the files that hold the nodes
  // it names, marked, with every folder above them open, so the person sees where it is (card 9a1f2d152e84; the person,
  // 2026-12-17: "you need to find the file from the node"). Nothing opens, and nothing is said back.
  private async markFilesOf(selection: SyncedSelection): Promise<void> {
    const named = selection.files.map(file => file.path)
    const files = named.length ? [...new Set(named)] : await this.nodes.chosen.filesOf(selection.nodeIds)
    this.store.change(() => ({ followedFiles: files }))
    this.fileBar.openAbove(files)
  }

  // The files the File Explorer marks: the one open, and those that hold what the pane it follows selected.
  get markedFiles(): string[] {
    const { openPath, followedFiles } = this.state
    return openPath ? [openPath, ...followedFiles] : followedFiles
  }

  private async followSelection(selection: SyncedSelection): Promise<void> {
    if (selection.nodeIds.length) {
      await this.nodes.follow(selection)
      return this.nodes.chosen.acceptRules(nodeId => this.graph.rulesHeld(nodeId))
    }
    const first = selection.files[0]
    if (first) await this.open(first.path)
  }

  // Reads the graph view again whenever the files it lists change, and the open files again whenever the file view's
  // filters change. Answers what stops both.
  private follow(): () => void {
    const stopGraph = this.graph.follow()
    const stopTree = this.tree.followsChanges()
    const stopCallouts = this.followFilters()
    const elsewhere = new EditsMadeElsewhere(this.shownContent)
    const { leave } = this.changes.join(elsewhere)
    // A file shown whole opened or read again: the page's one call on the session's graph is asked with it.
    const stopShownWhole = this.store.subscribe(() => this.changes.shownWholeChanged())
    return () => {
      stopShownWhole()
      stopGraph()
      stopTree()
      stopCallouts()
      leave()
      elsewhere.stop()
    }
  }

  // Reads the open files and the nodes chosen again whenever the guidance selection changes, such as a stage turned on
  // or a practice turned off: which callouts each holds for it is the session's answer. While the graph view reads the
  // session's graph, the files wait for it, since what a step invokes and observes comes from that graph; they are read
  // once its trees arrive. The trees read again for any other reason, such as a branch opened or an edit drawn, read
  // nothing: an edit the files show is told by the change log (ShownContentFollowed). Answers what stops it.
  private followFilters(): () => void {
    let readFor = this.callouts.readFor
    let trees = this.state.graph.trees
    return this.store.subscribe(() => {
      const { graph } = this.state
      if (trees !== graph.trees) this.nodes.chosen.acceptRules(nodeId => this.graph.rulesHeld(nodeId))
      trees = graph.trees
      const now = this.callouts.readFor
      if (graph.isReading || now === readFor) return
      readFor = now
      void this.readOpenAgain()
    })
  }

  // What the Content Viewer shows, read again for an edit made elsewhere or a comment that changed state on it: the open
  // file, each file beside it, the file a link opened, and the chosen nodes.
  async readShownAgain(): Promise<void> {
    await Promise.all([this.readOpenAgain(), this.nodes.chosen.readAgain(), this.linkedFile.readAgain()])
  }

  // The files the Content Viewer shows whole or in part: the open file, each beside it, the file a link opened, and the
  // file of each chosen node.
  get shownFiles(): string[] {
    const { openPath, moreFiles, linked, nodes } = this.state
    return [...new Set([openPath, ...moreFiles.map(file => file.path), linked?.path ?? '', ...nodes.map(node => node.path)].filter(Boolean))]
  }

  // The open file and each file open beside it, read again as the session answers them now.
  private async readOpenAgain(): Promise<void> {
    await this.refreshShown()
    const beside = this.state.moreFiles.map(file => file.path)
    if (!beside.length) return
    const read = await Promise.all(beside.map(path => this.readBeside(path)))
    this.store.change(() => ({ moreFiles: read.filter((file): file is SessionFileData => file !== null) }))
  }

  // The header: the repository, the branch, and the session's folder; the session's name until the session answers.
  get heading(): string {
    return this.state.place || this.link.ticket
  }

  // Where the files are, read once as the page opens.
  private async readPlace(): Promise<void> {
    try {
      const session = await this.session.show()
      if (session) this.store.change(() => ({ place: [session.repoName, session.branch, session.root].filter(Boolean).join(' · ') }))
    } catch (failure) {
      this.notices.fail(`The Files app did not read where the session works: ${reasonOf(failure)}`, 'Opening the Files app', { kind: 'session_workpath' })
    }
  }

  private async list(): Promise<void> {
    const listedFor = this.state.guidance
    try {
      await this.showListed()
      this.store.change(() => ({ isListing: false }))
      // A selection made while the files were read was not read for.
      if (this.state.guidance !== listedFor) void this.showSelected()
      // The file the link names opens as the link opened it, at the line or the heading it names; a link that names
      // none opens none, leaving the file view to say Choose a file.
      if (this.link.file && !this.state.openPath && !this.state.nodes.length) await this.openAt(this.link.file, this.link.anchor)
    } catch (failure) {
      this.store.change(() => ({ isListing: false, problem: `The files did not list: ${reasonOf(failure)}` }))
      this.notices.fail(`The Files app did not list the files: ${reasonOf(failure)}`, `Opening the Files app on ${this.link.ticket}`, { isShownOnPage: true, kind: 'session_workpath' })
    }
  }

  // The fidelities whose files the page asks for: those the guidance panel's selection covers, which are also the ones
  // it lists before anyone chose a stage. Each file the session answers says whether the page lists it.
  get asked(): string[] {
    return this.state.guidance?.fidelities ?? []
  }

  // The files the session says the page lists, shown in the order it answers them: the files of the fidelities asked
  // for first, among them those not generated yet and a design canvas at its link; then every other file under the
  // session's workpath, each once (session.listed_files). The file bar keeps the session's own work for This session.
  // An answer of no list fails, so the list shown is never taken for one read again.
  private async showListed(): Promise<void> {
    const listed = await this.session.listedFiles(this.asked)
    if (!listed) throw new FilesNotListed()
    this.store.change(() => ({ entries: listed.files, hiddenByFormats: listed.hidden_by_formats }))
  }

  // Every file under the session's workpath, read once as the page opens: what All session files lists, and This session
  // the changed ones of.
  private async readWorkpathFiles(): Promise<void> {
    try {
      const workpathFiles = (await this.ticket.filesUnderWorkpath(this.asked)) ?? []
      this.store.change(() => ({ workpathFiles }))
    } catch (failure) {
      this.notices.fail(`The Files app did not list the files under the session's workpath: ${reasonOf(failure)}`, 'Opening the Files app', { kind: 'session_workpath' })
    }
  }

  // A selection changed, here or anywhere: the session says again which files the page lists for it, so the list is
  // read again, the fidelities it asks for and every file under the session's workpath.
  // A change made elsewhere, such as a chat bar chip, says the page is filtering until the list is read again.
  async showSelected(): Promise<void> {
    if (this.state.isListing) return
    if (this.state.filtering) return this.listAgain()
    this.store.change(() => ({ filtering: 'the new selection' }))
    try {
      await this.listAgain()
    } finally {
      this.store.change(() => ({ filtering: '' }))
    }
  }

  // Lists the files the guidance panel chose to show (GuidanceSelector.accept): Changes, those changed since the last
  // commit; Session files, every file of the fidelities listed, older work included, the stages, practices and formats
  // selected filtering both; All files, every file in the session's folders. Each choice reads the files again, so one
  // renamed, added or deleted on disk since the page opened is listed as it is now.
  showScope(scope: FilesScope): void {
    this.store.change(() => ({ scope }))
    if (scope === 'all') return void this.readEveryFile()
    if (!this.state.isListing) void this.listAgain()
  }

  // Every file in the session's folders, as the session lists them for All files, each saying whether the selection
  // shows it; read afresh, so the list is empty until the session answers.
  private async readEveryFile(): Promise<void> {
    this.store.change(() => ({ everyFile: null }))
    await this.listEveryFileAgain()
  }

  // Every file in the session's folders read again, keeping the list shown until the session answers, as a selection
  // change does: which of them the selection shows is the session's to say.
  private async listEveryFileAgain(): Promise<void> {
    try {
      const everyFile = (await this.session.allFiles()) ?? []
      this.store.change(() => ({ everyFile }))
    } catch (failure) {
      this.notices.fail(`The Files app did not list every file in the session's folders: ${reasonOf(failure)}`, 'Pressing All files', { kind: 'session_workpath' })
    }
  }

  // A file or folder deleted from the file menu: the list read again without it, and the open file closed when it was
  // the one deleted or lay in the folder deleted.
  async forget(path: string): Promise<void> {
    const open = this.state.openPath
    if (open === path || open.startsWith(`${path}/`)) {
      this.store.change(() => ({ openPath: '', file: null }))
    }
    await (this.state.scope === 'all' ? this.readEveryFile() : this.listAgain())
  }

  // What the violations displayed say when no rule is broken in the file or folder; empty otherwise.
  get violationsNote(): string {
    const shown = this.state.violations
    return shown && !shown.report.rules.length ? `No rule is broken in ${shown.path}` : ''
  }

  closeViolations(): void {
    this.store.change(() => ({ violations: null }))
  }

  // A violation the person pressed: its file opens whole, at its lines.
  async openViolation(violation: ViolationData): Promise<void> {
    const line = violation.line ?? 1
    await this.showLines([{ nodeId: violation.node_id, lines: { path: violation.location, start_line: line, end_line: violation.end_line ?? line, content: '', anchor: '' }, isViolation: true }])
  }

  // The files of the fidelities the page asks for and every file under the session's workpath, read again and shown.
  private async listAgain(): Promise<void> {
    try {
      await this.showListed()
    } catch (failure) {
      this.notices.fail(`The Files app did not list the files again: ${reasonOf(failure)}`, 'Pressing This session or All session files', { kind: 'session_workpath' })
    }
    await this.readWorkpathFiles()
    if (this.state.scope === 'all') await this.listEveryFileAgain()
  }

  // Why the list is empty: the formats chosen leave out files it would list, as the session says of the files it left out
  // for them alone, such as code at a stage whose fidelities write only documents and diagrams; else there are no files yet.
  get emptyReason(): string {
    const hiding = this.state.hiddenByFormats
    if (hiding.length) return `None of these files is in the formats chosen (${hiding.map(formatGlyphOf).join(' ')}): press a chosen format to show every format.`
    return 'No files here yet.'
  }

  // Which rules every pane shows, as the guidance panel chose them for the session: the open files are read with their
  // own rules while any collection is on, and with the rules only the whole working copy finds while Cross-file is on.
  get chosenRules(): ChosenRules {
    return new ChosenRules(this.state.guidance)
  }

  // A file a person presses in the list: a whiteboard on a board opens that board in Claude, since the board is the
  // whiteboard and the file only what it was published from; any other file opens beside the list. Answers whether a
  // whiteboard's board was asked for, false when no chat opened the page to ask.
  async press(entry: FileEntryData): Promise<boolean> {
    const published = publishedOf(entry)
    if (published?.kind === 'whiteboard' && published.link) return this.openPublished(entry)
    await this.open(entry.path)
    return true
  }


  // A file a person chooses from the list opens whole and alone, in place of the nodes chosen.
  async open(path: string): Promise<void> {
    this.showsLinkedLine = false
    this.store.change(({ graph }) => ({ nodes: [], moreFiles: [], followedFiles: [], graph: { ...graph, selected: [] } }))
    this.sync.selected({ nodeIds: [], files: [{ path }] })
    await this.openAt(path)
  }

  // Go to file on a callout, or a press on a link: a link opens the file it names beside the file it was followed from,
  // replacing the one a link opened before; a call, class or example opens in its own file, as the graph view opens it.
  async goTo(callout: SourceCallout): Promise<void> {
    if (followsALink(callout)) {
      await this.linkedFile.open(callout)
      return this.members.read(callout.path)
    }
    await this.graph.goToFile(callout)
  }

  closeLinked(): void {
    this.linkedFile.close()
  }

  // The person took the line saying what stops the files listing or opening off the failure pane, with the failures
  // it says, which their entries show only by their context.
  dismissProblem(): void {
    for (const shown of this.state.failures.filter(each => each.isOnProblemLine)) this.notices.fixes.dismiss(shown.failure)
    this.store.change(() => ({ problem: '' }))
  }

  // Closes the open file while a link opened another beside it: that file becomes the one open, at the heading its link
  // named, alone. With nothing beside it the open file stays, since the page always shows a file once one is chosen.
  closeOpen(): void {
    const linked = this.state.linked
    if (!linked) return
    this.showsLinkedLine = false
    this.store.change(({ graph }) => ({ openPath: linked.path, file: linked.file, openAnchor: linked.anchor, linked: null, nodes: [], moreFiles: [], graph: { ...graph, selected: [] } }))
    void this.refreshOpen()
  }

  // The file at path as the session answers it without the graph, for the comments, the chat's changes and the links of
  // a chosen node's lines, with what the callouts on its lines open in turn read beside it; none when it does not read.
  private async chosenFileOf(path: string): Promise<SessionFileData | null> {
    const file = await this.callouts.source(path).catch(failure => {
      // Until the page has listed the session's files it may not know the file by its own name; it is read again then.
      if (this.state.workpathFiles === null) return null
      this.notices.fail(`The comments and links of ${path} did not read: ${reasonOf(failure)}`, 'Showing a node in the Content Viewer', { kind: 'file_display' })
      return null
    })
    if (file) void this.members.read(path)
    return file
  }

  // The chosen nodes in place of the file open whole, which is open no longer.
  showNodesOnly(nodes: ChosenNode<SessionFileData>[]): void {
    this.store.change(({ graph }) => ({ nodes, openPath: '', file: null, moreFiles: [], problem: '', isReadingFolds: false, graph: { ...graph, selected: [] } }))
  }

  // Whole files at the lines asked for, such as those of a node whose whole file a person opens: each file once, the
  // first the open file, the others beside it. Each is read with its folds, which unfold to the lines asked for in it.
  async showLines(selected: SelectedNode[]): Promise<void> {
    const [first, ...others] = [...new Set(selected.map(node => node.lines.path))]
    if (!first) return
    this.store.change(({ graph }) => ({ nodes: [], followedFiles: [], graph: { ...graph, selected } }))
    this.sync.selected({ nodeIds: [...new Set(selected.map(node => node.nodeId))], files: selected.map(node => ({ path: node.lines.path, start: node.lines.start_line, end: node.lines.end_line, nodeId: node.nodeId })) })
    this.showsLinkedLine = false
    if (this.state.openPath === first && this.state.file) await this.refreshOpen()
    else await this.openAt(first)
    if (!this.drawsFiles) return
    const read = await Promise.all(others.map(path => this.readBeside(path)))
    this.store.change(() => ({ moreFiles: read.filter((file): file is SessionFileData => file !== null) }))
  }

  // A file opened below the first: one that does not read, or answers no file, is shown and told, and the others open.
  private async readBeside(path: string): Promise<SessionFileData | null> {
    try {
      const { isRead: rules, isCrossFile: crossFile } = this.chosenRules
      const file = this.withRulesAsked(await this.callouts.file(path, rules, crossFile))
      if (file) void this.members.read(path)
      return file
    } catch (failure) {
      this.notices.fail(`The Files app did not open ${path}: ${reasonOf(failure)}`, `Opening ${path} in the Files app`, { kind: 'file_display' })
      return null
    }
  }

  // The lines of the file at path asked to show, which unfold and scroll into view: those asked for in it (showLines),
  // else the line the page's link names, such as a violation's, while the link's file is the
  // one it opened.
  linesShownIn(path: string): { start: number; end: number }[] {
    const selected = this.state.graph.selected.filter(node => node.lines.path === path).map(node => ({ start: node.lines.start_line, end: node.lines.end_line }))
    return selected.length || !this.showsLinkedLine ? selected : this.link.linesIn(path)
  }

  // Whether the lines asked for in the file at path are a violation's, or the line the page's link names, such as one,
  // whose marks only the source view draws.
  opensInSource(path: string): boolean {
    const selected = this.state.graph.selected.filter(node => node.lines.path === path)
    return selected.length ? selected.some(node => node.isViolation) : this.linesShownIn(path).length > 0
  }

  private async openAt(path: string, anchor = ''): Promise<void> {
    // A whiteboard on a board in Claude opens that board: the file only points at it.
    // Whatever scope lists, the file is looked for in every list the page holds, so a link's file opens on All files too.
    const { entries, workpathFiles, everyFile } = this.state
    const entry = [...this.fileBar.entries, ...entries, ...(workpathFiles ?? []), ...(everyFile ?? [])].find(each => each.path === path)
    const published = entry ? publishedOf(entry) : null
    if (entry && published?.kind === 'whiteboard' && published.link && (await this.openPublished(entry))) return
    this.store.change(() => ({ openPath: path, file: null, openAnchor: anchor }))
    await this.readOpen(path)
  }

  // Reads the file at path, marked open, for the view that draws it.
  private async readOpen(path: string): Promise<void> {
    // A .drawio file shows in the draw.io editor beside the file list, which reads the file itself.
    if (isDrawio(path)) return
    // The File Explorer marks the file open and leaves reading it to the Content Viewer that follows it.
    if (!this.drawsFiles) return
    if (!isWhiteboard(path)) await this.showSource(path)
    await this.refreshOpen()
  }

  // The open file, the nodes chosen, the file a link opened beside them and the session's comments, read again through
  // the session.
  private async refreshShown(): Promise<void> {
    await Promise.all([this.refreshOpen(), this.nodes.chosen.readAgain(), this.linkedFile.readAgain(), this.sessionComments.read()])
  }

  // The open file read again through the session: its text, comments, folds, violations and the chat's changes.
  private async refreshOpen(): Promise<void> {
    const path = this.state.openPath
    if (this.openReads.path !== path) this.openReads = { path, reads: new ReadInTurn(() => this.readOpenOnce(), null) }
    await this.openReads.reads.asked()
  }

  // One read of the open file, made by refreshOpen in turn; a failure is told by the read itself, so it answers that it
  // was made.
  private async readOpenOnce(): Promise<boolean> {
    await this.readOpenFile()
    return true
  }

  private async readOpenFile(): Promise<void> {
    const path = this.state.openPath
    if (!path || !this.drawsFiles) return
    // A whiteboard file is only a pointer to its board in Claude, so nothing is read from it.
    if (isWhiteboard(path)) return
    try {
      const { isRead: rules, isCrossFile: crossFile } = this.chosenRules
      const file = this.withRulesAsked(await this.callouts.file(path, rules, crossFile))
      if (this.state.openPath !== path) return
      this.store.change(() => ({ file, problem: '', isReadingFolds: false }))
      if (file) void this.members.read(path)
      if (file) this.notices.fixes.showMissingLinksOf(file)
    } catch (failure) {
      this.store.change(() => ({ problem: `${path} did not open: ${reasonOf(failure)}`, isReadingFolds: false }))
      this.notices.fail(`The Files app did not open ${path}: ${reasonOf(failure)}`, `Opening ${path} in the Files app`, { isShownOnPage: true, kind: 'file_display' })
    }
  }

  // A file just opened shows its source first, which needs no graph, while its folds and rules are read from the
  // session's graph, which a session with no saved graph reads first (ryder-06). A source that does not read shows
  // nothing here: the read of the whole file that follows fails the same way and says why. A source that shows has
  // opened, so what the page said of the file opened before it, such as one too long to show, is said no longer.
  private async showSource(path: string): Promise<void> {
    try {
      const source = await this.callouts.source(path)
      if (this.state.openPath === path && source) this.store.change(() => ({ file: source, problem: '', isReadingFolds: true }))
    } catch {
      return
    }
  }

  // The file as the page shows it: its broken rules show only while Rules or Cross-file is on.
  private withRulesAsked(file: SessionFileData | null): SessionFileData | null {
    const { isRead: rules, isCrossFile: crossFile } = this.chosenRules
    return file && !rules && !crossFile ? { ...file, violations: [] } : file
  }

  // Open a whiteboard or design canvas in Claude Desktop's artifact panel, beside the chat: the page cannot reach that
  // panel itself, so it asks the chat chosen for messages to open the board there. Answers false while no chat is
  // chosen, so the view opens the link in a browser instead.
  async openPublished(entry: FileEntryData): Promise<boolean> {
    const published = publishedOf(entry)
    const chat = chosenChatOf(this.fixSending)
    if (!published?.link || !chat) return false
    const ask = `Open the ${published.kind} ${published.name} (${entry.path}) in the artifact panel: ${published.link}`
    const asked = await this.attempt(`The ${published.kind} ${published.name} did not open`, () => ChatClientGenerated.named(this.api, chat).send('submit', ask))
    // The chat opens it once it is free: Claude Code runs a page's message only after the chat's running turn ends.
    if (asked) this.notices.toast(`Asked the chat to open ${published.name} in Claude's artifact panel: a chat that is working opens it when its turn ends`)
    return asked
  }

  async attempt(what: string, work: () => Promise<unknown>): Promise<boolean> {
    try {
      await work()
      return true
    } catch (failure) {
      this.notices.fail(`${what}: ${reasonOf(failure)}`, 'A press on a comment in the Files app')
      return false
    } finally {
      // The press is answered once the session has answered it, so the comment box closes then; what the page shows is
      // read again after, which can take seconds on a busy graph, and a box left open that long invites a second press.
      void this.refreshShown()
    }
  }
}

// The session answered no list of the files the page lists (session.listed_files).
class FilesNotListed extends Error {
  constructor() {
    super('the session answered no list of files')
    this.name = 'FilesNotListed'
  }
}
