import type { CddApi, CddProgress } from '@cdd/cdd-shared'
import { ChatClientGenerated } from '@cdd/harness/chat/chat'
import { NOT_SENT, SENT_TO_CHAT, type FixOutcome } from '@source-view/violation-prompt'
import type { FilterChoicesData, RuleOnNodeData, NodeSourceData } from '@cdd/harness/graph/graph'
import type { ExplorerEntryData, RangeData, SessionClientGenerated } from '@cdd/space/session/session'
import { NO_CHOICES, chosen, nodeFilter, type FilterSelection } from '@graph-app/filter/filter-selection'

import type { FileBar } from './file-bar'
import type { FilesNotices } from './files-notices'
import type { FilesStore, SelectedNode } from './files-state'
import type { SourceCallout } from '@source-view/source-callouts'
import { sendingKindOf } from './fix-sending'
import { reasonOf, saidBy } from './reason'

// Where this browser remembers whether the person opened the graph view's node filter.
const STORED_FILTERS_SHOWN = 'cdd-files-graph-filters-shown'

// How often a read under way asks the cdd server what it is doing, in milliseconds.
const PROGRESS_EVERY = 400
const pause = (milliseconds: number) => new Promise(resolve => setTimeout(resolve, milliseconds))

const NO_CHAT = 'No chat opened this page, so the fix was not sent: open the Files app from the chat bar.'

// Which Fix was pressed in the graph view: Fix all names neither, Fix rule the rule, Fix this one the rule and its node.
export type GraphFix = { rule?: string; nodeId?: string }

// The list a tool answered: none is an empty list, and anything else, such as the text or error a server lane answers
// for a call it cannot run, is that tool's failure, so the page shows it rather than drawing it as a list.
export function listAnswered<Item>(tool: string, answer: unknown): Item[] {
  if (answer === null || answer === undefined) return []
  if (Array.isArray(answer)) return answer as Item[]
  throw new Error(`${tool} answered no list: ${saidBy(answer)}`)
}

// The trees graph_trees answered, and why the session's graph was read whole again before they were kept, empty when
// it was not: none is no tree, and anything without its list of trees is that tool's failure, as listAnswered says.
export function treesAnswered(answer: unknown): { trees: ExplorerEntryData[]; rebuiltBecause: string } {
  if (answer === null || answer === undefined) return { trees: [], rebuiltBecause: '' }
  const answered = (typeof answer === 'object' ? answer : {}) as { trees?: unknown; rebuilt_because?: unknown }
  if (!Array.isArray(answered.trees)) throw new Error(`session.graph_trees answered no trees: ${saidBy(answer)}`)
  return { trees: answered.trees as ExplorerEntryData[], rebuiltBecause: typeof answered.rebuilt_because === 'string' ? answered.rebuilt_because : '' }
}

// The choices graph_filter_choices answered: none offers nothing, and anything without its lists of node types, those
// offered, connectors and rules is that tool's failure, so the node filter never draws a list it was not given.
export function choicesAnswered(answer: unknown): FilterChoicesData {
  if (answer === null || answer === undefined) return NO_CHOICES
  const lists = ['node_types', 'offered_node_types', 'relationships', 'rules'] as const
  if (typeof answer === 'object' && lists.every(list => Array.isArray((answer as Record<string, unknown>)[list]))) return answer as FilterChoicesData
  throw new Error(`session.graph_filter_choices answered no choices: ${saidBy(answer)}`)
}

// The lines a section fold-out names, in the file it names, as a range of that file.
const sectionRange = (foldOut: SourceCallout): RangeData => ({ path: foldOut.path, start_line: foldOut.startLine, end_line: foldOut.endLine, content: foldOut.text, anchor: '' }) as RangeData

// The lines a broken rule names: each place its violations point at.
const violationRange = (hit: RuleOnNodeData['violations'][number]): RangeData => ({ path: hit.location, start_line: hit.line ?? 1, end_line: hit.end_line ?? hit.line ?? 1, content: '', anchor: '' })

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
// while it reads. Its node filter, the Graph app's, is a filter other than the file list that applies with it: it
// narrows the nodes of the files listed and never widens the list, and a change of either reads the graph again with
// both. Selecting a node opens its file at its lines, or each file below it when it is a folder; selecting more
// opens each of their files. Fix this one, Fix rule and Fix all send the fix Python writes for what the view shows to
// the chat that opened the page. Everything it shows is the session's answer, held in the store.
export class FilesGraph {
  // How many selects the Person has made, the last made without also, and the select that last selected each node.
  private selections = 0
  private lastAlone = 0
  private readonly selectedAt = new Map<string, number>()
  // How many times the page changed the session's areas, which the session narrows its graph's trees to.
  private areaChanges = 0

  constructor(
    private readonly store: FilesStore,
    private readonly session: SessionClientGenerated,
    private readonly api: CddApi,
    private readonly fileBar: FileBar,
    private readonly notices: FilesNotices,
    private readonly showNodes: (selected: SelectedNode[]) => Promise<void>,
    private readonly chat: string,
  ) {}

  // The files the graph is read for: those the bar lists that are there to read.
  get paths(): string[] {
    return this.fileBar.entries.filter(entry => entry.exists).map(entry => entry.path)
  }

  // The node filter as the session's graph takes it, for the selection the person made.
  private get nodeFilter(): Record<string, unknown> {
    return nodeFilter(this.store.state.graph.filter)
  }

  // What the graph is read for: the files listed, the node filter and the session's areas, so a change of any reads it
  // again.
  private get readKey(): string {
    return `${this.paths.join('\n')}\n${JSON.stringify(this.nodeFilter)}\n${this.areaChanges}`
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

  // Reads the trees, then every member the graph holds and the node filter's choices for what it holds, following the cdd server's progress until the trees arrive.
  // A read that fails, or answers anything other than what the tool returns, is shown and told; trees that arrived stay.
  async read(): Promise<void> {
    const paths = this.paths
    const readFor = this.readKey
    this.store.change(({ graph }) => ({ graph: { ...graph, readFor, isReading: true, log: [], problem: '' } }))
    void this.followProgress(readFor)
    try {
      const { trees, rebuiltBecause } = treesAnswered(await this.session.graphTrees(paths, this.nodeFilter))
      this.store.change(({ graph }) => (graph.readFor === readFor ? { graph: { ...graph, trees, branches: {}, isReading: false } } : {}))
      if (rebuiltBecause) this.notices.toast(`The session's graph was read whole again: ${rebuiltBecause}`)
      await this.readOpenBranches(readFor)
    } catch (failure) {
      this.store.change(({ graph }) => ({ graph: { ...graph, trees: [], isReading: false, problem: `The graph did not read: ${reasonOf(failure)}` } }))
      this.notices.fail(`The Files app did not read the session's graph: ${reasonOf(failure)}`, 'Showing the graph view, calling session.graph_trees', { kind: 'graph_view' })
      return
    }
    await this.readMembers(readFor)
    await this.readFilterChoices(readFor)
  }

  // The members a call in a shown file opens. A read that fails leaves none, and is told to the page.
  private async readMembers(readFor: string): Promise<void> {
    try {
      const members = listAnswered<NodeSourceData>('session.graph_members', await this.session.graphMembers())
      this.store.change(({ graph }) => (graph.readFor === readFor ? { graph: { ...graph, members } } : {}))
    } catch (failure) {
      this.store.change(({ graph }) => ({ graph: { ...graph, members: [] } }))
      this.notices.fail(`The Files app did not read the graph's members: ${reasonOf(failure)}`, 'Showing the graph view, calling session.graph_members', { kind: 'graph_view' })
    }
  }

  // What the node filter offers for the filter in use. A read that fails leaves no choices, and is told to the page.
  private async readFilterChoices(readFor: string): Promise<void> {
    try {
      const { filter } = this.store.state.graph
      const choices = choicesAnswered(await this.session.graphFilterChoices(filter.practices, filter.node_types))
      this.store.change(({ graph }) => (graph.readFor === readFor ? { graph: { ...graph, choices } } : {}))
    } catch (failure) {
      this.store.change(({ graph }) => ({ graph: { ...graph, choices: NO_CHOICES } }))
      this.notices.fail(`The Files app did not read the graph's node filter: ${reasonOf(failure)}`, 'Showing the graph view, calling session.graph_filter_choices', { kind: 'graph_view' })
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

  // Filters the graph's nodes by next, the lists Python's Filter offers for it: a change of node types takes the
  // connectors and rules it offers for them, as the Graph app's filter does. The graph is read again with it.
  async filterTo(next: FilterSelection): Promise<void> {
    try {
      const isNewTypes = next.node_types.join('\n') !== this.store.state.graph.filter.node_types.join('\n')
      const choices = isNewTypes ? choicesAnswered(await this.session.graphFilterChoices(next.practices, next.node_types)) : this.store.state.graph.choices
      const filter = isNewTypes ? chosen(next, choices) : next
      this.store.change(({ graph }) => ({ graph: { ...graph, filter, choices } }))
    } catch (failure) {
      this.notices.fail(`The Files app did not filter the graph: ${reasonOf(failure)}`, 'Filtering the graph view, calling session.graph_filter_choices', { kind: 'graph_view' })
    }
  }

  // Whether the node filter shows above the trees: closed until the person opens it, then as this browser remembers. A
  // browser that keeps nothing, such as a private window, refuses with a DOMException and the filter stays closed.
  get areFiltersShown(): boolean {
    try {
      return window.localStorage.getItem(STORED_FILTERS_SHOWN) === 'shown'
    } catch (refusal) {
      if (!(refusal instanceof DOMException)) throw refusal
      return false
    }
  }

  // Remembers in this browser whether the person opened or closed the node filter; a browser that keeps nothing forgets.
  showFilters(isShown: boolean): void {
    try {
      window.localStorage.setItem(STORED_FILTERS_SHOWN, isShown ? 'shown' : 'closed')
    } catch (refusal) {
      if (!(refusal instanceof DOMException)) throw refusal
    }
  }

  // The entries below entry, as read with it or, once a person opened it, as its branch was read.
  childrenOf(entry: ExplorerEntryData): ExplorerEntryData[] {
    return (this.store.state.graph.branches[entry.node.node_id] ?? entry).children
  }

  // Go to file on a fold-out: the node it shows opens in its own file at its lines, as selecting it at its home in the
  // tree opens it; a section a markdown link opens is no node, so its file opens at the lines it names.
  async goToFile(foldOut: SourceCallout): Promise<void> {
    try {
      const ranges = foldOut.kind === 'section' ? [sectionRange(foldOut)] : listAnswered<RangeData>('session.graph_node_ranges', await this.session.graphNodeRanges(foldOut.id, this.paths))
      if (!ranges.length) return
      const selected = ranges.map(lines => ({ nodeId: foldOut.id, lines }))
      this.store.change(({ graph }) => ({ graph: { ...graph, selected } }))
      await this.showNodes(selected)
    } catch (failure) {
      this.notices.fail(`The Files app did not open the file of ${foldOut.title}: ${reasonOf(failure)}`, 'Go to file on a fold-out, calling session.graph_node_ranges', { kind: 'file_display' })
    }
  }

  // The rules entry is judged by, passing, broken and left to the agent's judgement, as the graph sent them with it.
  rulesOf(entry: ExplorerEntryData): RuleOnNodeData[] {
    return (this.store.state.graph.branches[entry.node.node_id] ?? entry).rules
  }

  breaksARule(entry: ExplorerEntryData): boolean {
    return this.rulesOf(entry).some(isFailing)
  }

  isOpen(entry: ExplorerEntryData): boolean {
    return this.store.state.graph.openNodes.includes(entry.node.node_id)
  }

  isSelected(entry: ExplorerEntryData): boolean {
    return this.store.state.graph.selected.some(selected => selected.nodeId === entry.node.node_id)
  }

  // Reads each node the person has open again, for the files and node filter the trees were just read for: a branch
  // read for the old list holds the old list's nodes, so an open node would go on showing them.
  private async readOpenBranches(readFor: string): Promise<void> {
    const paths = this.paths
    const filter = this.nodeFilter
    const read = await Promise.all(this.store.state.graph.openNodes.map(async nodeId => [nodeId, await this.session.graphBranch(nodeId, paths, filter)] as const))
    const branches = Object.fromEntries(read.filter((each): each is readonly [string, ExplorerEntryData] => each[1] !== null))
    this.store.change(({ graph }) => (graph.readFor === readFor ? { graph: { ...graph, branches: { ...graph.branches, ...branches } } } : {}))
  }

  // Opens or closes an entry, reading the entries its answer left out the first time it opens.
  async toggle(entry: ExplorerEntryData): Promise<void> {
    const isOpen = this.isOpen(entry)
    this.store.change(({ graph }) => ({ graph: { ...graph, openNodes: isOpen ? graph.openNodes.filter(id => id !== entry.node.node_id) : [...graph.openNodes, entry.node.node_id] } }))
    if (isOpen || !entry.children_left_out || this.store.state.graph.branches[entry.node.node_id]) return
    try {
      const branch = await this.session.graphBranch(entry.node.node_id, this.paths, this.nodeFilter)
      if (branch) this.store.change(({ graph }) => ({ graph: { ...graph, branches: { ...graph.branches, [entry.node.node_id]: branch } } }))
    } catch (failure) {
      this.notices.fail(`The Files app did not open ${entry.node.name} in the graph: ${reasonOf(failure)}`, 'Opening a node in the graph view, calling session.graph_branch', { kind: 'graph_view' })
    }
  }

  // Selects the node, alone or, with also, beside those already selected, then opens each file it covers at its lines: a
  // member's own file, or every listed file below a folder such as a package. A node shown under a relationship group,
  // such as the operation a step or another operation invokes, or an example a scenario uses, is that node: its own
  // file opens at its own lines, never the file of the node the group sits under. A node read from no lines of a file
  // selects nothing. The selections are kept in the order the Person made them, whatever order their lines arrive in: a
  // select made before a later one without also is dropped, and one without also keeps those made after it.
  async select(entry: ExplorerEntryData, also: boolean = false): Promise<void> {
    const turn = ++this.selections
    if (!also) this.lastAlone = turn
    try {
      const ranges = listAnswered<RangeData>('session.graph_node_ranges', await this.session.graphNodeRanges(entry.node.node_id, this.paths))
      if (!ranges.length || turn < this.lastAlone) return
      const nodeId = entry.node.node_id
      const kept = this.store.state.graph.selected.filter(selected => selected.nodeId !== nodeId && (also || (this.selectedAt.get(selected.nodeId) ?? 0) > turn))
      this.selectedAt.set(nodeId, turn)
      const turnOf = (selected: SelectedNode) => this.selectedAt.get(selected.nodeId) ?? 0
      const selected = [...kept, ...ranges.map(lines => ({ nodeId, lines }))].sort((one, other) => turnOf(one) - turnOf(other))
      this.store.change(({ graph }) => ({ graph: { ...graph, selected } }))
      await this.showNodes(selected)
    } catch (failure) {
      this.notices.fail(`The Files app did not open ${entry.node.name}: ${reasonOf(failure)}`, 'Selecting a node in the graph view, calling session.graph_node_ranges', { kind: 'file_display' })
    }
  }

  // Fix this one, Fix rule or Fix all: the fix Python writes for the broken rules the view shows, as the trees were read
  // for the files listed and the node filter, goes to the chat that opened the page: into its prompt for the person to
  // review and send, or straight to it, as the repository's Send fixes directly says (fix-sending.ts). A page no chat opened, a view that no longer shows the rule broken, or a chat that does not take
  // it, says why in a toast.
  async fix({ rule = '', nodeId = '' }: GraphFix = {}): Promise<FixOutcome> {
    const context = 'A Fix in the Files app graph view, calling session.graph_fix_prompt'
    if (!this.chat) {
      this.notices.fail(NO_CHAT, context)
      return NOT_SENT
    }
    try {
      const prompt = await this.session.graphFixPrompt(this.paths, this.nodeFilter, rule, nodeId)
      if (!prompt) {
        this.notices.fail(rule ? `The graph view no longer shows ${rule} broken there: read the files again if it should be.` : 'The graph view shows no broken rule to fix.', context)
        return NOT_SENT
      }
      await ChatClientGenerated.named(this.api, this.chat).send(sendingKindOf(this.store.state), prompt)
      return SENT_TO_CHAT
    } catch (failure) {
      this.notices.fail(`The fix was not sent: ${reasonOf(failure)}`, context, { kind: 'graph_view' })
      return NOT_SENT
    }
  }

  // Selects a rule entry carries: a broken rule opens the lines its violations name, unfolded, as a selected node opens
  // its own; any other rule opens the node it sits under.
  // The file a violation names, as the file bar lists it: the graph names it from its practice's source root, such as
  // .context/story-map.md for a session working in review, while the page opens files named from the project.
  private listedPathOf(location: string): string {
    const listed = this.paths
    if (listed.includes(location)) return location
    const under = listed.filter(path => path.endsWith(`/${location}`))
    return under.length === 1 ? under[0]! : location
  }

  async selectRule(entry: ExplorerEntryData, rule: RuleOnNodeData): Promise<void> {
    const named = isFailing(rule) ? rule.violations.filter(hit => hit.location && hit.line) : []
    if (!named.length) return this.select(entry)
    const selected = named.map(hit => ({ nodeId: entry.node.node_id, lines: { ...violationRange(hit), path: this.listedPathOf(hit.location) } }))
    this.store.change(({ graph }) => ({ graph: { ...graph, selected } }))
    await this.showNodes(selected)
  }
}
