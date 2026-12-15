import type { CddApi } from '@cdd/cdd-shared'
import { ChatClientGenerated } from '@cdd/harness/chat/chat'
import { TicketClientGenerated } from '@cdd/space/kanban/ticket'
import { SessionClientGenerated, type FileEntryData, type SessionFileData } from '@cdd/space/session/session'
import type { ViolationData } from '@cdd/space/kanban/ticket'
import type { SourceCallout } from '../source/source-callouts'
import type { FilterSelection } from '../filter/filter-selection'
import { WindowSync, type SyncedSelection } from '../sync/window-sync'

import { ChatContext } from './chat-context'
import { FixSending } from './fix-sending'
import { FileBar, publishedOf } from './file-bar'
import { FileBrowser } from './file-browser'
import { FileCallouts } from './file-callouts'
import { FileCommentsActions } from './file-comments-actions'
import { FileMembers } from './file-members'
import { FileMenu } from './file-menu'
import { SessionAreas } from './session-areas'
import type { FilesLink } from './files-link'
import { FilesGraph } from './files-graph'
import { FilesFoldKeys } from './files-fold-keys'
import { FilesNotices } from './files-notices'
import { isDrawio, isWhiteboard } from './files-paths'
import { FilesStore, type FidelityFiles, type FilesScope, type SelectedNode } from './files-state'
import { formatGlyphOf } from '@session-practices/format-chips'
import { GuidanceSelector } from './guidance-selector'
import { LinkedFile, followsALink } from './linked-file'
import { OpenFiles } from './open-files'
import { PageFrames } from './page-frames'
import { reasonOf } from './reason'

// While a comment on the open file is with a chat, the file is read again this often, so the chat's change and the
// comment's processed state show without a reload. Nothing else is read again: never the list, never a board.
export const SENT_REFRESH_MILLISECONDS = 2_000

// Each file once, in the order its fidelities and formats send them.
const eachOnce = (entries: FileEntryData[]): FileEntryData[] => entries.filter((entry, index) => entries.findIndex(other => other.path === entry.path) === index)

// The Files app's page: the files its link names, read once, and the one open, read when opened and again while a
// comment on it is with a chat. A .drawio file shows in the draw.io editor instead, and a whiteboard file as its board.
export class FilesPage {
  readonly store = new FilesStore()
  readonly session: SessionClientGenerated
  // The ticket whose session the page shows, which lists its files and the violations its reports find.
  readonly ticket: TicketClientGenerated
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
  readonly graph: FilesGraph
  readonly openFiles = new OpenFiles(this.store)
  readonly foldKeys: FilesFoldKeys
  readonly callouts: FileCallouts
  readonly members: FileMembers
  readonly frames: PageFrames
  readonly linkedFile: LinkedFile
  // The repository's Send fixes directly, which the page's header turns and every fix and comment it sends follows.
  readonly fixSending: FixSending
  // The page as one of the project's windows: it says what a person selects and filters in it, and follows the window
  // that drives it.
  readonly sync: WindowSync
  private refreshTimer: ReturnType<typeof setTimeout> | null = null
  // The link's line shows in the file the link opens until the person opens another file or selects a node.
  private showsLinkedLine = true
  // Whether the open files are drawn anywhere: with none drawing them, a file pressed is marked open and not read.
  private drawsFiles: boolean

  constructor(
    readonly api: CddApi,
    readonly link: FilesLink,
  ) {
    this.drawsFiles = link.window !== 'explorer'
    this.session = SessionClientGenerated.named(api, link.sessionFile)
    this.ticket = TicketClientGenerated.named(api, link.ticket)
    this.notices = new FilesNotices(this.store, api, link.chat)
    this.foldKeys = new FilesFoldKeys(this.session, this.notices)
    this.callouts = new FileCallouts(this.store, this.session)
    this.members = new FileMembers(this.store, this.session, this.notices)
    this.frames = new PageFrames(api)
    this.chatContext = new ChatContext(this.session, link.chat, this.notices)
    this.menu = new FileMenu(this, new FileBrowser(api, this.notices))
    this.comments = new FileCommentsActions(this, () => this.state.file?.path ?? '')
    this.linkedComments = new FileCommentsActions(this, () => this.state.linked?.file?.path ?? '')
    this.linkedFile = new LinkedFile(this.store, this.callouts, this.notices)
    this.graph = new FilesGraph(this.store, this.session, this.api, this.fileBar, this.notices, selected => this.showNodes(selected), link.chat)
    this.areas = new SessionAreas(this.session, this.notices, () => this.graph.areasChanged())
    this.guidance = new GuidanceSelector(this)
    this.fixSending = new FixSending(this.store, api, this.notices)
    this.sync = new WindowSync(api, link.windowKind, link.windowTitle, reason => this.notices.fail(reason, 'Keeping the Files app in step with the other windows'))
  }

  // Whether the page shows the file list and graph view, and whether it shows the open files: the File Explorer shows
  // only the first, the Content Viewer only the second, a page of both shows both.
  get showsFileBar(): boolean {
    return this.link.window !== 'viewer'
  }

  get showsFiles(): boolean {
    return this.drawsFiles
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

  // Read the files the link names and open the one it names, else the first; reading the open file again whenever the
  // person comes back to the page. Answers what stops it.
  start(): () => void {
    this.fileBar.restoreWidth()
    const stopCatching = this.link.isOfPanel ? () => undefined : this.catchUncaught()
    void this.list()
    // A link naming no session, such as the app's bare address, has nothing to ask cdd about: list() says so.
    // The page opens on All files, every file in the session's folders.
    if (this.link.namesFiles) this.showScope('everything')
    if (this.link.namesFiles) void this.readPlace()
    if (this.link.namesFiles) void this.foldKeys.read()
    if (this.link.namesFiles) void this.fixSending.read()
    if (this.link.namesFiles && !this.link.isFolder) void this.readWorkpathFiles()
    const stopFollowing = this.follow()
    const stopSyncing = this.followWindows()
    const reread = () => void this.refreshShown()
    window.addEventListener('focus', reread)
    return () => {
      stopCatching()
      window.removeEventListener('focus', reread)
      stopFollowing()
      stopSyncing()
      this.stopRefreshing()
    }
  }

  // Tells every failure nothing caught, which a page of its own does; the guidance page catches its panes' own. Answers
  // what stops it.
  private catchUncaught(): () => void {
    const uncaught = (failure: unknown) => this.notices.fail(`The Files page met a failure nothing caught: ${reasonOf(failure)}`, 'An uncaught failure in the Files page')
    const onError = (event: ErrorEvent) => uncaught(event.error ?? event.message)
    const onRejection = (event: PromiseRejectionEvent) => uncaught(event.reason)
    window.addEventListener('error', onError)
    window.addEventListener('unhandledrejection', onRejection)
    return () => {
      window.removeEventListener('error', onError)
      window.removeEventListener('unhandledrejection', onRejection)
    }
  }

  // Joins the project's windows and follows the one driving this page: a selection opens its files at the nodes'
  // lines, or the first file it names, and a filter narrows the graph view as this page's own filter does.
  private followWindows(): () => void {
    const stopSelection = this.sync.onSelection(selection => this.followSelection(selection))
    const stopFilter = this.sync.onFilter(next => this.graph.filterTo(next))
    const leave = this.sync.start()
    return () => {
      stopSelection()
      stopFilter()
      leave()
    }
  }

  private async followSelection(selection: SyncedSelection): Promise<void> {
    const nodes: SelectedNode[] = selection.files.filter(file => file.nodeId && file.start !== undefined).map(file => ({ nodeId: file.nodeId ?? '', lines: { path: file.path, start_line: file.start ?? 1, end_line: file.end ?? file.start ?? 1, content: '', anchor: '' } }))
    if (nodes.length) {
      this.store.change(({ graph }) => ({ graph: { ...graph, selected: nodes } }))
      return this.showNodes(nodes)
    }
    const first = selection.files[0]
    if (first) await this.open(first.path)
  }

  // A person's change of the graph view's node filter, which every other window follows.
  async filterGraph(next: FilterSelection): Promise<void> {
    this.sync.filtered(next)
    await this.graph.filterTo(next)
  }

  // Follows the session's guidance selection, which a link naming a ticket's files shows and a guidance panel hands the
  // page itself, reads the graph view again
  // whenever the files it lists change, and reads the open files again whenever the file view's filters change. Answers
  // what stops all three.
  private follow(): () => void {
    const stopGuidance = this.link.isOfPanel || this.link.isFolder || !this.link.namesFiles ? () => undefined : this.guidance.follow()
    const stopGraph = this.graph.follow()
    const stopCallouts = this.followFilters()
    return () => {
      stopGuidance()
      stopGraph()
      stopCallouts()
    }
  }

  // Reads the open files again whenever the file view's filters change, such as a practice turned off or a connector
  // left out of the graph view's node filter: which callouts each holds for them is the session's answer. While the
  // graph view reads the session's graph, the files wait for it, since what a step invokes and observes comes from that
  // graph; they are read once its trees arrive. Answers what stops it.
  private followFilters(): () => void {
    let readFor = this.callouts.readFor
    let trees = this.state.graph.trees
    return this.store.subscribe(() => {
      const { graph } = this.state
      const now = this.callouts.readFor
      if (graph.isReading || (now === readFor && graph.trees === trees)) return
      readFor = now
      trees = graph.trees
      void this.readOpenAgain()
    })
  }

  // The open file and each file open beside it, read again as the session answers them now.
  private async readOpenAgain(): Promise<void> {
    await this.refreshShown()
    const beside = this.state.moreFiles.map(file => file.path)
    if (!beside.length) return
    const read = await Promise.all(beside.map(path => this.readBeside(path)))
    this.store.change(() => ({ moreFiles: read.filter((file): file is SessionFileData => file !== null) }))
  }

  // The header: the repository, the branch, and the session's folder; the link's subject until the session answers.
  get heading(): string {
    return this.state.place || this.link.subject
  }

  // Where the files are, read once as the page opens.
  private async readPlace(): Promise<void> {
    try {
      const session = await this.session.show()
      if (session) this.store.change(() => ({ place: [session.repoName, session.branch, session.root].filter(Boolean).join(' · ') }))
    } catch (failure) {
      this.notices.fail(`The Files app did not read where the session works: ${reasonOf(failure)}`, 'Opening the Files app, calling session.show', { kind: 'session_workpath' })
    }
  }

  private async list(): Promise<void> {
    if (!this.link.namesFiles) return this.store.change(() => ({ isListing: false, problem: 'This link names no files: open the Files app from the chat bar.' }))
    const listedFor = this.state.guidance
    try {
      const byFidelity = await this.filesByFidelity(this.asked)
      this.store.change(state => ({ byFidelity, isListing: false, entries: this.shownFrom({ ...state, byFidelity }) }))
      // A selection made while the files were read was not read for.
      if (this.state.guidance !== listedFor) void this.showSelected()
      // The file the link names opens as the link opened it, at the line or the heading it names; a link that names
      // none opens none, leaving the file view to say Choose a file.
      if (this.link.file && !this.state.openPath) await this.openAt(this.link.file, this.link.anchor)
    } catch (failure) {
      this.store.change(() => ({ isListing: false, problem: `The files did not list: ${reasonOf(failure)}` }))
      this.notices.fail(`The Files app did not list the files: ${reasonOf(failure)}`, `Opening the Files app on ${this.link.subject}`, { isShownOnPage: true, kind: 'session_workpath' })
    }
  }

  // The fidelities whose files the page asks for: those its link names and those the session's guidance selection
  // covers. Each file the session answers says whether the page lists it, for the selection and the link.
  get asked(): string[] {
    return [...new Set([...this.link.fidelities, ...(this.state.guidance?.fidelities ?? [])])]
  }

  // The fidelities whose files the page lists before anyone chose a stage: those its link names, or, under the guidance
  // panel, those of the stage the panel shows.
  private get linked(): string[] {
    return this.link.isOfPanel ? (this.state.guidance?.fidelities ?? []) : this.link.fidelities
  }

  // The files shown from state, each one the session says the page lists: the files of the fidelities asked for first,
  // among them those not generated yet and a design canvas at its link; then every other file under the session's workpath.
  // The file bar keeps the session's own work for This session.
  private shownFrom(state: FilesPage['state']): FileEntryData[] {
    const listed = (entries: FileEntryData[]) => entries.filter(entry => entry.is_listed)
    const ofFidelities = listed(state.byFidelity.flatMap(each => each.entries))
    return this.link.isFolder ? eachOnce(ofFidelities) : eachOnce([...ofFidelities, ...listed(state.workpathFiles ?? [])])
  }

  // Every file under the session's workpath, read once as the page opens: what All session files lists, and This session
  // the changed ones of.
  private async readWorkpathFiles(): Promise<void> {
    try {
      const workpathFiles = (await this.ticket.filesUnderWorkpath(this.linked)) ?? []
      this.store.change(state => ({ workpathFiles, entries: this.shownFrom({ ...state, workpathFiles }) }))
    } catch (failure) {
      this.notices.fail(`The Files app did not list the files under the session's workpath: ${reasonOf(failure)}`, 'Opening the Files app, calling ticket.files_under_workpath', { kind: 'session_workpath' })
    }
  }

  // A session folder is one list of no fidelity; a ticket's fidelities are kept apart, so a practice can hide its own.
  private async filesByFidelity(slugs: string[]): Promise<FidelityFiles[]> {
    if (this.link.isFolder) return [{ slug: '', entries: (await (this.link.folder === 'workpath' ? this.session.workpathFiles() : this.session.folderFiles())) ?? [] }]
    if (!slugs.length) return []
    // One call for every fidelity, which shares one look at what the branch changed.
    const bySlug = (await this.ticket.fidelityFiles(slugs, this.linked)) ?? {}
    return slugs.map(slug => ({ slug, entries: Object.values(bySlug[slug] ?? {}).flat() }))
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

  // This session lists the files the branch changed; All session files lists every file of the fidelities listed, older
  // work included. The stages, practices and formats selected filter both. Each press reads the files again, so one
  // renamed, added or deleted on disk since the page opened is listed as it is now.
  // All files lists every file in the session's folders the selection shows, read again on each press.
  showScope(scope: FilesScope): void {
    this.store.change(() => ({ scope }))
    if (scope === 'everything') return void this.readEveryFile()
    if (this.link.namesFiles && !this.link.isFolder && !this.state.isListing) void this.listAgain()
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
      this.notices.fail(`The Files app did not list every file in the session's folders: ${reasonOf(failure)}`, 'Pressing All files, calling session.all_files', { kind: 'session_workpath' })
    }
  }

  // A file or folder deleted from the file menu: the list read again without it, and the open file closed when it was
  // the one deleted or lay in the folder deleted.
  async forget(path: string): Promise<void> {
    const open = this.state.openPath
    if (open === path || open.startsWith(`${path}/`)) {
      this.stopRefreshing()
      this.store.change(() => ({ openPath: '', file: null }))
    }
    await (this.state.scope === 'everything' ? this.readEveryFile() : this.listAgain())
  }

  // What the violations displayed say when no rule is broken in the file or folder; empty otherwise.
  get violationsNote(): string {
    const shown = this.state.violations
    return shown && !shown.report.rules.length ? `No rule is broken in ${shown.path}` : ''
  }

  closeViolations(): void {
    this.store.change(() => ({ violations: null }))
  }

  // A violation the person pressed: its file opens at its lines, as a node selected in the graph view opens.
  async openViolation(violation: ViolationData): Promise<void> {
    const line = violation.line ?? 1
    const selected = [{ nodeId: violation.node_id, lines: { path: violation.location, start_line: line, end_line: violation.end_line ?? line, content: '', anchor: '' } }]
    this.store.change(({ graph }) => ({ graph: { ...graph, selected } }))
    await this.showNodes(selected)
  }

  // The files of the fidelities the page asks for and every file under the session's workpath, read again and shown.
  private async listAgain(): Promise<void> {
    try {
      const byFidelity = await this.filesByFidelity(this.link.isFolder ? [] : this.asked)
      this.store.change(state => ({ byFidelity, entries: this.shownFrom({ ...state, byFidelity }) }))
    } catch (failure) {
      this.notices.fail(`The Files app did not list the files again: ${reasonOf(failure)}`, 'Pressing This session or All session files, calling ticket.fidelity_files', { kind: 'session_workpath' })
    }
    if (!this.link.isFolder) await this.readWorkpathFiles()
    if (this.state.scope === 'everything') await this.listEveryFileAgain()
  }

  // Why the list is empty: the formats chosen leave out files it would list, as the session says of each file it left out
  // for them alone, such as code at a stage whose fidelities write only documents and diagrams; else there are no files yet.
  get emptyReason(): string {
    const answered = [...this.state.byFidelity.flatMap(each => each.entries), ...(this.state.workpathFiles ?? [])]
    const hiding = answered.find(entry => entry.hidden_by_formats.length)?.hidden_by_formats
    if (hiding) return `None of these files is in the formats chosen (${hiding.map(formatGlyphOf).join(' ')}): press a chosen format to show every format.`
    return 'No files here yet.'
  }

  // Turns on or off the open file's own rules: it is read on its own and only its rules run, under a second. The open
  // file is read again with them.
  async toggleRules(): Promise<void> {
    this.store.change(({ reads }) => ({ reads: { ...reads, rules: !reads.rules } }))
    await this.refreshShown()
  }

  // Turns on or off the rules only the whole working copy finds in the open file, linking files and practices, which
  // takes far longer; apart from its own rules, which Rules turns on.
  async toggleCrossFile(): Promise<void> {
    this.store.change(({ reads }) => ({ reads: { ...reads, crossFile: !reads.crossFile } }))
    await this.refreshShown()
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


  // A file a person chooses from the list opens alone, leaving the nodes selected in the graph view.
  async open(path: string): Promise<void> {
    this.showsLinkedLine = false
    this.store.change(({ graph }) => ({ moreFiles: [], graph: { ...graph, selected: [] } }))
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

  // Closes the open file while a link opened another beside it: that file becomes the one open, at the heading its link
  // named, alone. With nothing beside it the open file stays, since the page always shows a file once one is chosen.
  closeOpen(): void {
    const linked = this.state.linked
    if (!linked) return
    this.showsLinkedLine = false
    this.stopRefreshing()
    this.store.change(({ graph }) => ({ openPath: linked.path, file: linked.file, openAnchor: linked.anchor, linked: null, moreFiles: [], graph: { ...graph, selected: [] } }))
    void this.refreshOpen()
  }

  // The files of the nodes selected in the graph view, each once, in the order they were selected: the first is the open
  // file, the others open beside it. Each is read with its folds, as every file is, which unfold to the nodes selected in it.
  async showNodes(selected: SelectedNode[]): Promise<void> {
    const [first, ...others] = [...new Set(selected.map(node => node.lines.path))]
    if (!first) return
    this.sync.selected({ nodeIds: [...new Set(selected.map(node => node.nodeId))], files: selected.map(node => ({ path: node.lines.path, start: node.lines.start_line, end: node.lines.end_line, nodeId: node.nodeId })) })
    this.showsLinkedLine = false
    if (this.state.openPath === first && this.state.file) await this.refreshOpen()
    else await this.openAt(first)
    if (!this.showsFiles) return
    const read = await Promise.all(others.map(path => this.readBeside(path)))
    this.store.change(() => ({ moreFiles: read.filter((file): file is SessionFileData => file !== null) }))
  }

  // A file opened below the first: one that does not read, or answers no file, is shown and told, and the others open.
  private async readBeside(path: string): Promise<SessionFileData | null> {
    try {
      const { rules, crossFile } = this.state.reads
      const file = this.withRulesAsked(await this.callouts.file(path, rules, crossFile))
      if (file) void this.members.read(path)
      return file
    } catch (failure) {
      this.notices.fail(`The Files app did not open ${path}: ${reasonOf(failure)}`, `Opening ${path} in the Files app`, { kind: 'file_display' })
      return null
    }
  }

  // The lines of the file at path asked to show, which unfold and scroll into view: those of the nodes selected in the
  // graph view that sit in it, else the line the page's link names, such as a violation's, while the link's file is the
  // one it opened.
  linesShownIn(path: string): { start: number; end: number }[] {
    const selected = this.state.graph.selected.filter(node => node.lines.path === path).map(node => ({ start: node.lines.start_line, end: node.lines.end_line }))
    return selected.length || !this.showsLinkedLine ? selected : this.link.linesIn(path)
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
    if (isDrawio(path)) return this.stopRefreshing()
    // The File Explorer marks the file open and leaves reading it to the Content Viewer that follows it.
    if (!this.showsFiles) return
    if (!isWhiteboard(path)) await this.showSource(path)
    await this.refreshOpen()
  }

  // The open file and the file a link opened beside it, read again through the session.
  private async refreshShown(): Promise<void> {
    await Promise.all([this.refreshOpen(), this.linkedFile.readAgain()])
  }

  // The open file read again through the session: its text, comments, folds, violations and the chat's changes.
  private async refreshOpen(): Promise<void> {
    const path = this.state.openPath
    if (!path || !this.showsFiles) return
    this.stopRefreshing()
    // A whiteboard file is only a pointer to its board in Claude, so nothing is read from it.
    if (isWhiteboard(path)) return
    try {
      const { rules, crossFile } = this.state.reads
      const file = this.withRulesAsked(await this.callouts.file(path, rules, crossFile))
      if (this.state.openPath !== path) return
      this.store.change(() => ({ file, problem: '', isReadingFolds: false }))
      if (file) void this.members.read(path)
      if (file) this.notices.fixes.showMissingLinksOf(file)
      if (file?.comments.some(comment => comment.state === 'sent')) this.refreshTimer = setTimeout(() => void this.refreshOpen(), SENT_REFRESH_MILLISECONDS)
    } catch (failure) {
      this.store.change(() => ({ problem: `${path} did not open: ${reasonOf(failure)}`, isReadingFolds: false }))
      this.notices.fail(`The Files app did not open ${path}: ${reasonOf(failure)}`, `Opening ${path} in the Files app, calling session.file`, { isShownOnPage: true, kind: 'file_display' })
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
    const { rules, crossFile } = this.state.reads
    return file && !rules && !crossFile ? { ...file, violations: [] } : file
  }

  private stopRefreshing(): void {
    if (this.refreshTimer) clearTimeout(this.refreshTimer)
    this.refreshTimer = null
  }

  // Open a whiteboard or design canvas in Claude Desktop's artifact panel, beside the chat: the page cannot reach that
  // panel itself, so it asks the chat that opened it to open the board there. Answers false when no chat opened the
  // page, so the view opens the link in a browser instead.
  async openPublished(entry: FileEntryData): Promise<boolean> {
    const published = publishedOf(entry)
    if (!published?.link || !this.link.chat) return false
    const ask = `Open the ${published.kind} ${published.name} (${entry.path}) in the artifact panel: ${published.link}`
    const asked = await this.attempt(`The ${published.kind} ${published.name} did not open`, () => ChatClientGenerated.named(this.api, this.link.chat).send('submit', ask))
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
      await this.refreshShown()
    }
  }
}
