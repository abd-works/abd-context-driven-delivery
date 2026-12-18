import { CddCallRefused, type BatchEdit, type CddApi, type CddProgress } from '@cdd/cdd-shared'
import { DrawnEdits, type PageSending, type ReadStarted } from '@cdd/harness/graph/drawn-edits'
import { GraphClientGenerated, type BatchAnsweredData } from '@cdd/harness/graph/graph'
import type { FixSendingClientGenerated } from '@cdd/space/session/fix-sending'
import { NOT_SENT, SENT_TO_CHAT, type FixOutcome } from '../source/violation-prompt'
import type { RuleOnNodeData, NodeSourceData } from '@cdd/harness/graph/graph'
import type { ExplorerEntryData, RangeData, SessionClientGenerated } from '@cdd/space/session/session'
import { ChosenRules } from './chosen-rules'

import type { FileBar } from './file-bar'
import type { FilesNotices } from './files-notices'
import { ExplorerTrees } from '../graph/explorer-trees'
import type { ChosenNodes } from './chosen-nodes'
import type { FilesStore, SelectedNode } from './files-state'
import type { SourceCallout } from '../source/source-callouts'
import { listAnswered, reasonOf, saidBy } from './reason'

// How often a read under way asks the cdd server what it is doing, in milliseconds.
const PROGRESS_EVERY = 400
const pause = (milliseconds: number) => new Promise(resolve => setTimeout(resolve, milliseconds))


// Which Fix was pressed in the graph view: Fix all names neither, Fix rule the rule, Fix this one the rule and its node.
export type GraphFix = { rule?: string; nodeId?: string }

// The trees graph_trees answered, and why the session's graph was read whole again before they were kept, empty when
// it was not: none is no tree, and anything without its list of trees is that tool's failure, as listAnswered says.
export function treesAnswered(answer: unknown): { trees: ExplorerEntryData[]; rebuiltBecause: string } {
  if (answer === null || answer === undefined) return { trees: [], rebuiltBecause: '' }
  const answered = (typeof answer === 'object' ? answer : {}) as { trees?: unknown; rebuilt_because?: unknown }
  if (!Array.isArray(answered.trees)) throw new Error(`session.graph_trees answered no trees: ${saidBy(answer)}`)
  return { trees: answered.trees as ExplorerEntryData[], rebuiltBecause: typeof answered.rebuilt_because === 'string' ? answered.rebuilt_because : '' }
}

// The node filter the graph view reads the session's graph with: none of its own, since the files listed and the
// session's guidance selection decide what it holds (the person, 2026-12-15: "you can kill this we dont need connectors
// any more").
const NO_NODE_FILTER: Record<string, unknown> = {}

// The lines a section fold-out names, in the file it names, as a range of that file.
const sectionRange = (foldOut: SourceCallout): RangeData => ({ path: foldOut.path, start_line: foldOut.startLine, end_line: foldOut.endLine, content: foldOut.text, anchor: '' }) as RangeData

// Whether a rule found something on its node, as the graph says (GraphRule.is_failing): a violation, or a candidate a
// rule that requires a judge listed for a reading. Either is shown with its message and opens the lines it names.
export const isFailing = (rule: RuleOnNodeData): boolean => rule.status === 'violating' || rule.status === 'candidate'

// A rule's title, which a hover shows: its name, and what it found on its node when it found something.
export function ruleTitleOf(rule: RuleOnNodeData): string {
  const messages = isFailing(rule) ? rule.violations.map(hit => hit.message).filter(Boolean) : []
  return messages.length ? `Rule ${rule.slug}: ${messages.join('\n')}` : `Rule ${rule.slug}`
}

// The graph view of the Files app's file bar: the session's graph holding only the nodes of the files the bar lists, so
// it is filtered as the file list is, read again whenever the bar lists other files, showing the cdd server's progress
// while it reads. It shows the trees through its edits (DrawnEdits, as the Knowledge Graph's trees): each read lands
// on them, each branch a person opens is read into them, and an edit, such as a node removed, is drawn on them at once
// and said Saving, Saved or Not saved. A node selected here is the page's chosen node (ChosenNodes), alone or beside those already chosen. Fix this one, Fix rule and Fix all send the fix Python writes for what the view shows to
// the chat chosen for messages. Everything it shows is the session's answer, held in the store.
export class FilesGraph {
  // How many times the page changed the session's areas, which the session narrows its graph's trees to.
  private areaChanges = 0
  // The patterns the panel has on, which the session lays over its graph.
  private patterns = ''
  // The trees as the graph last read them, with every edit the page sent drawn on them, whichever pane made it, which the
  // graph list shows and the node views of its entries send their edits through (EditsSentThrough).
  readonly edits: DrawnEdits<ExplorerTrees>

  constructor(
    private readonly store: FilesStore,
    private readonly session: SessionClientGenerated,
    private readonly api: CddApi,
    private readonly fileBar: FileBar,
    private readonly notices: FilesNotices,
    private readonly nodes: () => ChosenNodes,
    private readonly showLines: (selected: SelectedNode[]) => Promise<void>,
    private readonly fixSending: FixSendingClientGenerated,
    page: PageSending<ExplorerTrees>,
  ) {
    this.edits = new DrawnEdits<ExplorerTrees>(ExplorerTrees.NONE, (shown, saving) => this.store.change(({ graph }) => ({ graph: { ...graph, trees: shown.entries, saving } })), undefined, page)
  }

  // The files the graph is read for: those the bar lists that are there to read.
  get paths(): string[] {
    return this.fileBar.entries.filter(entry => entry.exists).map(entry => entry.path)
  }

  // Whether the page is still reading which files it lists, so the graph of them cannot be read yet.
  get isListingFiles(): boolean {
    return this.store.state.isListing || this.fileBar.isReadingEveryFile
  }

  // What the graph is read for: the files listed, the session's areas and patterns, so a change of any reads it again.
  private get readKey(): string {
    return `${this.paths.join('\n')}\n${this.areaChanges}\n${this.patterns}`
  }

  // The page changed the session's areas: the trees are read again at once while the bar shows them, else when it next does.
  areasChanged(): void {
    this.areaChanges += 1
    this.store.change(({ graph }) => ({ graph: { ...graph } }))
  }

  // Reads the graph whenever the bar shows it for files or a node filter it was not read for, such as a practice turned
  // off, the Changed button pressed or operations chosen. Answers what stops it.
  follow(): () => void {
    const readWhenStale = () => {
      const { fileBar, graph } = this.store.state
      if (fileBar.view === 'graph' && !graph.isReading && graph.readFor !== this.readKey) void this.read()
    }
    readWhenStale()
    return this.store.subscribe(readWhenStale)
  }

  // Reads the trees, following the cdd server's progress until they arrive.
  // A read that fails, or answers anything other than what the tool returns, goes to the page's failures, told on the
  // guidance panel's error icon and to the chat, and leaves no trees, in
  // the edits as on the page, so an edit sent after it is drawn on no trees, never on those read before.
  async read(): Promise<void> {
    const paths = this.paths
    const readFor = this.readKey
    const started = this.edits.reading()
    this.store.change(({ graph }) => ({ graph: { ...graph, readFor, isReading: true, log: [] } }))
    void this.followProgress(readFor)
    try {
      const { trees, rebuiltBecause } = treesAnswered(await this.session.graphTrees(paths, NO_NODE_FILTER))
      this.landed(readFor, started, () => new ExplorerTrees(trees))
      if (rebuiltBecause) this.notices.toast(`The session's graph was read whole again: ${rebuiltBecause}`)
      await this.readOpenBranches(readFor)
    } catch (failure) {
      this.edits.abandoned(started)
      this.edits.read(ExplorerTrees.NONE, this.edits.reading())
      this.store.change(({ graph }) => ({ graph: { ...graph, isReading: false } }))
      this.notices.fail(`The Files app did not read the session's graph: ${reasonOf(failure)}`, 'Showing the graph view, calling session.graph_trees', { kind: 'graph_view' })
    }
  }

  // Adds each new progress report to the log while the read for readFor is under way. A report that does not come is
  // left out: the read itself still answers or fails.
  private async followProgress(readFor: string): Promise<void> {
    const isUnderWay = () => this.store.state.graph.isReading && this.store.state.graph.readFor === readFor
    while (isUnderWay()) {
      const reports = await this.api.post<CddProgress[]>('/cdd/progress', {}).catch(() => null)
      const newest = reports?.at(-1)?.message
      if (newest && isUnderWay()) this.store.change(({ graph }) => (graph.log.at(-1) === newest ? {} : { graph: { ...graph, log: [...graph.log, newest] } }))
      await pause(PROGRESS_EVERY)
    }
  }

  // The patterns laid over the session's graph changed: the trees are read again at once while the bar shows them, else
  // when it next does.
  patternsChanged(patterns: string): void {
    if (patterns === this.patterns) return
    this.patterns = patterns
    this.store.change(({ graph }) => ({ graph: { ...graph } }))
  }

  // The read started for readFor answered: what read gives is drawn into the trees while the bar still wants that read,
  // else it is let go, so a read for files the bar no longer lists never shows.
  private landed(readFor: string, started: ReadStarted, read: () => ExplorerTrees, change?: (trees: ExplorerTrees) => ExplorerTrees): void {
    if (this.store.state.graph.readFor !== readFor) return this.edits.abandoned(started)
    if (change) this.edits.readInto(change, started)
    else this.edits.read(read(), started)
    this.store.change(({ graph }) => ({ graph: { ...graph, isReading: false } }))
  }

  // The entries below entry, as read with it or, once a person opened it, as its branch was read into the trees.
  childrenOf(entry: ExplorerEntryData): ExplorerEntryData[] {
    return entry.children
  }

  // Removes the node through its own generated remove (edit), sent through graph.batch, and answers what the graph
  // answered. A remove the graph refused for the person is thrown as CddCallRefused, which the sending says as Not
  // saved with its words; any other failure by its kind.
  async removed(edit: BatchEdit): Promise<BatchAnsweredData | null> {
    const answer = await new GraphClientGenerated(this.api).batch([edit])
    const failed = answer?.failed ? answer.edits.find(each => each.failure || each.refusal) : undefined
    if (failed?.refusal) throw new CddCallRefused(failed.refusal)
    if (failed) throw new Error(failed.failure)
    return answer
  }

  // Go to file on a fold-out: the node it shows opens in its own file at its lines, as selecting it at its home in the
  // tree opens it; a section a markdown link opens is no node, so its file opens at the lines it names.
  async goToFile(foldOut: SourceCallout): Promise<void> {
    try {
      const ranges = foldOut.kind === 'section' ? [sectionRange(foldOut)] : listAnswered<RangeData>('session.graph_node_ranges', await this.session.graphNodeRanges(foldOut.id, this.paths))
      if (!ranges.length) return
      await this.showLines(ranges.map(lines => ({ nodeId: foldOut.id, lines })))
    } catch (failure) {
      this.notices.fail(`The Files app did not open the file of ${foldOut.title}: ${reasonOf(failure)}`, 'Go to file on a fold-out, calling session.graph_node_ranges', { kind: 'file_display' })
    }
  }

  // The rules entry is judged by, passing, broken and left to the agent's judgement, as the graph sent them with it.
  rulesOf(entry: ExplorerEntryData): RuleOnNodeData[] {
    return entry.rules
  }

  // The rules the node nodeId is judged by, as the trees read hold it; none for a node they do not hold.
  rulesHeld(nodeId: string): RuleOnNodeData[] | null {
    return new ExplorerTrees(this.store.state.graph.trees ?? []).rulesHeldBy(nodeId)
  }

  // The rules the graph list and the Knowledge Graph's tree show under entry: those the guidance panel has on.
  rulesShownOf(entry: ExplorerEntryData): RuleOnNodeData[] {
    return new ChosenRules(this.store.state.guidance).shownOf(entry.node.practice, this.rulesOf(entry))
  }

  // Whether the graph list marks entry as breaking a rule, which it does only for a rule the guidance panel has on.
  breaksARule(entry: ExplorerEntryData): boolean {
    return this.rulesShownOf(entry).some(isFailing)
  }

  isOpen(entry: ExplorerEntryData): boolean {
    return this.store.state.graph.openNodes.includes(entry.node.node_id)
  }

  isSelected(entry: ExplorerEntryData): boolean {
    return this.nodes().markedHere.includes(entry.node.node_id)
  }

  // Reads each node the person has open again, for the files the trees were just read for: a branch
  // read for the old list holds the old list's nodes, so an open node would go on showing them.
  private async readOpenBranches(readFor: string): Promise<void> {
    await Promise.all(this.store.state.graph.openNodes.map(nodeId => this.readBranch(nodeId, readFor)))
  }

  // Reads the branch of the node nodeId into the trees, for the files the trees were read for.
  private async readBranch(nodeId: string, readFor: string): Promise<void> {
    const started = this.edits.reading()
    try {
      const branch = await this.session.graphBranch(nodeId, this.paths, NO_NODE_FILTER)
      if (!branch) return this.edits.abandoned(started)
      this.landed(readFor, started, () => ExplorerTrees.NONE, trees => trees.withBranch(branch))
    } catch (failure) {
      this.edits.abandoned(started)
      throw failure
    }
  }

  // Opens or closes an entry, reading the entries its answer left out the first time it opens.
  async toggle(entry: ExplorerEntryData): Promise<void> {
    const isOpen = this.isOpen(entry)
    this.store.change(({ graph }) => ({ graph: { ...graph, openNodes: isOpen ? graph.openNodes.filter(id => id !== entry.node.node_id) : [...graph.openNodes, entry.node.node_id] } }))
    if (isOpen || !entry.children_left_out) return
    try {
      await this.readBranch(entry.node.node_id, this.store.state.graph.readFor)
    } catch (failure) {
      this.notices.fail(`The Files app did not open ${entry.node.name} in the graph: ${reasonOf(failure)}`, 'Opening a node in the graph view, calling session.graph_branch', { kind: 'graph_view' })
    }
  }

  // Chooses the node, alone or, with also, beside those already chosen. A node shown under a relationship group, such as
  // the operation a step invokes, is that node: its own lines show, never those of the node the group sits under.
  async select(entry: ExplorerEntryData, also: boolean = false): Promise<void> {
    await this.nodes().chooseHere({ nodeId: entry.node.node_id, name: entry.node.name, rules: this.rulesOf(entry), node: entry.node }, also)
  }

  // Edit on the node: it is chosen, and the Node Editor is turned on to edit it.
  async edit(entry: ExplorerEntryData): Promise<void> {
    await this.nodes().editHere({ nodeId: entry.node.node_id, name: entry.node.name, rules: this.rulesOf(entry), node: entry.node })
  }

  // Chooses the node with a rule entry carries, whose broken places show on the node's lines.
  async selectRule(entry: ExplorerEntryData, rule: RuleOnNodeData): Promise<void> {
    await this.nodes().chooseHere({ nodeId: entry.node.node_id, name: entry.node.name, rules: this.rulesOf(entry), rule: rule.slug })
  }

  // Fix this one, Fix rule or Fix all: the fix Python writes for the broken rules the view shows, as the trees were read
  // for the files listed and the node filter, goes to the chat chosen for messages: into its prompt for the person to
  // review and send, or straight to it, as Send directly says (FixSending.send). No chat chosen, a view that no longer
  // shows the rule broken, or a chat that does not take it, says why in a toast.
  async fix({ rule = '', nodeId = '' }: GraphFix = {}): Promise<FixOutcome> {
    const context = 'A Fix in the Files app graph view, calling session.graph_fix_prompt'
    try {
      const prompt = await this.session.graphFixPrompt(this.paths, NO_NODE_FILTER, rule, nodeId)
      if (!prompt) {
        this.notices.fail(rule ? `The graph view no longer shows ${rule} broken there: read the files again if it should be.` : 'The graph view shows no broken rule to fix.', context)
        return NOT_SENT
      }
      await this.fixSending.send(prompt)
      return SENT_TO_CHAT
    } catch (failure) {
      this.notices.fail(`The fix was not sent: ${reasonOf(failure)}`, context, { kind: 'graph_view' })
      return NOT_SENT
    }
  }
}
