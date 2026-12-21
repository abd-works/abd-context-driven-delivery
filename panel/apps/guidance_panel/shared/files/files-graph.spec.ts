// The Files app's acceptance tests for its graph view, story by story as
// story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md
// writes them; what the session's graph answers is proved by the story tests of the Files app's stories under story_tests/.
import type { Saving } from '@cdd/harness/graph/drawn-edits'
import { fireEvent, render } from '@testing-library/react'
import { createElement } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { RuleOnNodeData, NodeMetricData, ViolationData } from '../../../../../harness/graph/web/generated/graph'
import type { ChangedNodeData, ExplorerEntryData, GuidanceSelectionData } from '../../../../../space/session/web/generated/session'
import type { WindowsData } from '../../../../../harness/windows/web/generated/windows'

import { isFailing, ruleTitleOf } from '@cdd/harness/graph/node-rules'
import { FilesGraphView } from '../../../file_explorer/files-graph-view'
import { FilesPage } from './files-page'
import { linkTo, openedInPanel, pageOf } from './panel-of-files'
import { FileExplorerPane } from '../../../file_explorer/file-explorer-pane'

// Each stage's fidelities by practice, as checkout-flow's practices declare them.
const FIDELITIES: Record<string, Record<string, string>> = {
  discovery: { stories: 'stories-story-map' },
  implementation: { clean_engineering: 'clean-engineering-code' },
}
const PRACTICES = [
  { name: 'stories', session_file: '', short_name: 'Stories', colour: '#c0392b', fidelity_slugs: [] as string[], design_view: '' },
  { name: 'clean_engineering', session_file: '', short_name: 'Clean Engineering', colour: '#2471a3', fidelity_slugs: [] as string[], design_view: '' },
]

// Seed: checkout-flow's files, as ticket.files_under_workpath answers them, the branch having changed the story map and ticket.py.
const STORY_MAP = '.context/story-map.md'
const TICKET_CODE = 'space/kanban/ticket.py'
const BOARD_CODE = 'space/kanban/board.py'
const rootFile = (path: string, format: string, fidelity: string, is_changed: boolean) => ({ path, exists: true, is_changed, link: '', format, fidelities: [fidelity] })
const CHECKOUT_FLOW_FILES = [
  rootFile(STORY_MAP, 'markdown', 'stories-story-map', true),
  rootFile(TICKET_CODE, 'python', 'clean-engineering-code', true),
  rootFile(BOARD_CODE, 'python', 'clean-engineering-code', false),
]

// Seed: a rule the file breaks, which session.file answers whenever it reads the file's rules.
const BROKEN_RULE = { range: { path: TICKET_CODE, start_line: 460, end_line: 465, content: '', anchor: '' }, violation: { rule: 'keep-operations-small-focused', message: 'activate runs 24 statements' } }

// Seed: checkout-flow's nodes, each in its file at its lines, under its practice's root.
// A node a relationship puts under another, such as the operation a step invokes, is its own node shown there: shows names
// it, and edge the relationship's kind, which its entry carries as the edge that placed it.
// A label is what the graph shows for a node that another beside it shares a name with; any other shows its name.
type SeedNode = { id: string; name: string; type: string; typeLabel?: string; file: string; start: number; end: number; parent: string; shows?: string; edge?: string; label?: string; rules?: RuleOnNodeData[]; metrics?: NodeMetricData[]; violationTotal?: number }

// The format group of a seed file, told by its extension, as the explorer names it.
const groupOf = (file: string): string => (file.endsWith('.md') ? 'markdown' : file.endsWith('.drawio') ? 'diagram' : 'code')

// Seed: a rule a node carries, as the graph answers it in the node's rules group.
const ruleOf = (name: string, status: string, violations: ViolationData[] = []): RuleOnNodeData => ({ slug: name, status, violations })
// Seed: Ticket.activate breaks keep-operations-small-focused on lines 460 to 465, passes use-intention-revealing-names,
// and leaves hide-inner-details to the agent's judgement.
const ACTIVATE_TOO_LONG: ViolationData = { rule: 'keep-operations-small-focused', practice: 'clean_engineering', node_id: 'ticket-activate', subject: 'activate', location: TICKET_CODE, line: 460, end_line: 465, message: 'activate runs 24 statements', severity: 'error', source: [], scope: 'paths' }
// Seed: a rule that requires a judge listing lines 462 to 463 of Ticket.activate as a candidate for a reading.
const ACTIVATE_CANDIDATE = ruleOf('use-intention-revealing-names', 'candidate', [{ ...ACTIVATE_TOO_LONG, rule: 'use-intention-revealing-names', line: 462, end_line: 463, message: 'activate may not say why it exists', severity: 'candidate' }])
// Seed: Ticket.activate's one metric, past its limit, as the graph answers it with the node's entry.
const ACTIVATE_LINES: NodeMetricData = { name: 'lines', label: 'lines in a function', value: 62, limit: 50, least: false, is_past_limit: true, said: 'lines in a function: 62, limit 50, past the limit' }
// The collection of rules activate's rules are in, as the guidance panel names it.
const CODE_RULES = 'clean_engineering/code'
const ACTIVATE_RULES = [ruleOf('keep-operations-small-focused', 'violating', [ACTIVATE_TOO_LONG]), ruleOf('use-intention-revealing-names', 'passing'), ruleOf('hide-inner-details', 'prompt')]
const CHECKOUT_FLOW_NODES: SeedNode[] = [
  { id: 'stories', name: 'Stories', type: 'Practice', file: '', start: 0, end: 0, parent: '' },
  { id: 'delete-ticket', name: 'Delete Ticket', type: 'Story', file: STORY_MAP, start: 315, end: 319, parent: 'stories' },
  // Seed: Delete Ticket's When step, on lines 316 to 318, invoking Ticket.close, which its invokes edge puts under it.
  { id: 'delete-ticket-when', name: 'when the Person deletes it', type: 'When', file: STORY_MAP, start: 316, end: 318, parent: 'delete-ticket' },
  { id: 'delete-ticket-when-invokes-close', name: 'close', type: 'Operation', file: TICKET_CODE, start: 538, end: 555, parent: 'delete-ticket-when', shows: 'ticket-close', edge: 'invokes' },
  // Seed: activate's one violation, counted on it and on every node above it (ExplorerEntry.violation_total).
  { id: 'clean_engineering', name: 'Clean Engineering', type: 'Practice', file: '', start: 0, end: 0, parent: '', violationTotal: 1 },
  { id: 'ticket', name: 'Ticket', type: 'OoadClass', typeLabel: 'Class', file: TICKET_CODE, start: 106, end: 670, parent: 'clean_engineering', label: 'Ticket (ticket.py)', violationTotal: 1 },
  { id: 'ticket-activate', name: 'activate', type: 'Operation', file: TICKET_CODE, start: 460, end: 465, parent: 'ticket', rules: ACTIVATE_RULES, metrics: [ACTIVATE_LINES], violationTotal: 1 },
  { id: 'ticket-close', name: 'close', type: 'Operation', file: TICKET_CODE, start: 538, end: 555, parent: 'ticket' },
  { id: 'board', name: 'Board', type: 'OoadClass', typeLabel: 'Class', file: BOARD_CODE, start: 104, end: 397, parent: 'clean_engineering' },
  { id: 'board-reread', name: 'reread', type: 'Operation', file: BOARD_CODE, start: 286, end: 289, parent: 'board' },
]

// What Python writes for a fix, which the page sends as it is; its words are pinned by Python's spec.
const FIX_PROMPT = 'Fix this violation using the Clean Engineering practice guidelines and a test-driven approach.\n…\nRule: keep-operations-small-focused'

// The Files app's page against a fake of its own server, which answers the session's graph as session.graph_trees,
// graph_branch, graph_node_ranges and graph_members do: only the nodes read from the files a call names, each root opened
// one level and every entry below it closed, its own entries left out; and the cdd server's progress reports while the
// trees are held back.
// Every file the seed's nodes are read from: the trees are read whole, never for the files a page lists.
const EVERY_FILE: string[] = []

class FakeFilesServer implements CddApi {
  readonly posts: { path: string; body: Record<string, unknown> }[] = []
  version = 0
  stages = ['discovery', 'implementation']
  practices = ['stories', 'clean_engineering']
  progress: string[] = []
  // The project's windows as their hub answers them (harness/windows): none listed yet, so this window drives, as the
  // first window to join is the parent.
  hub: WindowsData = { version: 0, windows: [], kinds: ['file-explorer', 'content-viewer', 'knowledge-graph', 'node-editor', 'practice-explorer'] }
  // What graph_trees, graph_members and graph_filter_choices answer in place of the seed's, as a server lane that cannot
  // run the call answers: a failure's text, an error, or nothing, rather than what the tool returns.
  treesAnswer: unknown = undefined
  membersAnswer: unknown = undefined
  // Why graph_trees says the session's graph was read whole again before it kept the trees; empty when it was not.
  rebuiltBecause = ''
  // What graph_fix_prompt answers: the fix Python writes, or none when the view no longer shows the rule broken.
  fixPrompt = FIX_PROMPT
  private readonly waiting: (() => void)[] = []
  // The folder the graph names its files from: the practice's own, such as kanban/ticket.py for a session working in space.
  practiceFolder = ''
  private readonly heldSources = new Map<string, Promise<void>>()
  private held: Promise<void> | null = null
  private release: () => void = () => {}

  // Holds the next graph_trees answer back until released, as a long first load does.
  holdTrees(): void {
    this.held = new Promise(resolve => (this.release = resolve))
  }

  releaseTrees(): void {
    this.held = null
    this.release()
  }

  // Holds every files_under_workpath answer back from now on, as a listing of a repository-sized workpath that runs for minutes does.
  holdRootFiles(): void {
    this.workpathFilesHeld = new Promise(() => {})
  }

  private workpathFilesHeld: Promise<void> | null = null

  // Holds the files the page lists back until the answer it returns is called, as a long listing of the session's files does.
  holdListedFiles(): () => void {
    let release: () => void = () => {}
    this.listedFilesHeld = new Promise(resolve => (release = resolve))
    return () => {
      this.listedFilesHeld = null
      release()
    }
  }

  private listedFilesHeld: Promise<void> | null = null

  // Holds graph.source for the node with nodeId back until the answer it returns is called, as a slow call does.
  holdSource(nodeId: string): () => void {
    let release: () => void = () => {}
    this.heldSources.set(nodeId, new Promise(resolve => (release = resolve)))
    return () => {
      this.heldSources.delete(nodeId)
      release()
    }
  }

  // The nodes each page shows open, by their ids, as the session keeps them (OpenNodes) once keepsOpenNodes is set: a
  // whole read for a page answers them, each open with the entries below it; a branch opened on a page and the nodes a
  // page opened and closed are kept. Unset, the session says nothing of them, as a cdd server older than the page.
  keepsOpenNodes = false
  private readonly openNodes = new Map<string, Set<string>>()

  private openOn(page: string): Set<string> {
    if (!this.openNodes.has(page)) this.openNodes.set(page, new Set())
    return this.openNodes.get(page)!
  }

  private nodesShown(page: string, opened: string[], closed: string[]) {
    const open = this.openOn(page)
    opened.forEach(nodeId => open.add(nodeId))
    closed.forEach(nodeId => open.delete(nodeId))
    return { page, open_nodes: [], position: this.changeLog.length }
  }

  // The nodes each edit a chat made changed, in the order made: the change log's position is how many there are.
  private readonly changeLog: ChangedNodeData[][] = []
  private readonly changesWaiting: (() => void)[] = []

  // A chat edits the session's graph: the call held open answers the nodes it changed.
  chatEdited(changed: ChangedNodeData[]): void {
    this.changeLog.push(changed)
    this.changesWaiting.splice(0).forEach(answer => answer())
  }

  private async changesAfter(position: number): Promise<{ position: number; changed: ChangedNodeData[] }> {
    if (position < 0) return { position: this.changeLog.length, changed: [] }
    while (this.changeLog.length <= position) await new Promise<void>(resolve => this.changesWaiting.push(resolve))
    return { position: this.changeLog.length, changed: this.changeLog.slice(position).flat() }
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    this.posts.push({ path, body })
    // The session's change log, which only a chat's edit moves here (chatEdited): where it stands, then a call held open
    // until an edit is past the position asked, as the server holds it.
    if (path.endsWith('/graph-changes-after')) return (await this.changesAfter(Number(body.position))) as Result
    if (path.endsWith('/graph-trees') && this.treesAnswer !== undefined) return this.treesAnswer as Result
    if (path.endsWith('/graph-fix-prompt')) return this.fixPrompt as Result
    if (path === '/fix-sending/send') return { message: 'm-1', kind: 'fill', text: body.text, sent_at: 0, state: 'waiting', reason: '' } as Result
    if (path.endsWith('/windows/since-each')) return Object.fromEntries(Object.keys(body.versions as Record<string, number>).map(window => [window, []])) as Result
    if (path.endsWith('/windows/new-window-id')) return `${String(body.kind)}-000001` as Result
    if (path.startsWith('/windows/')) return this.hub as Result
    if (path.endsWith('/guidance-selection')) return this.selection() as Result
    if (path.endsWith('/guidance-selection-after')) return (await this.after(Number(body.version))) as Result
    if (path.endsWith('/listed-files')) await this.listedFilesHeld
    if (path.endsWith('/listed-files')) return { files: this.workpathFiles().filter(file => file.is_listed), hidden_by_formats: [] } as Result
    if (path.endsWith('/files-under-workpath')) await this.workpathFilesHeld
    if (path.endsWith('/files-under-workpath')) return this.workpathFiles() as Result
    if (path.endsWith('/graph-trees') && this.keepsOpenNodes && body.page) return { ...(await this.heldTrees(EVERY_FILE, this.openOn(String(body.page)))), open_node_ids: [...this.openOn(String(body.page))] } as Result
    if (path.endsWith('/graph-trees')) return (await this.heldTrees(EVERY_FILE)) as Result
    if (path.endsWith('/graph-nodes-shown') && this.keepsOpenNodes) return this.nodesShown(String(body.page), body.opened as string[], body.closed as string[]) as Result
    if (path.endsWith('/graph-branch') && this.keepsOpenNodes && body.opened_on) this.openOn(String(body.opened_on)).add(String(body.node_id))
    if (path.endsWith('/graph-members') && this.membersAnswer !== undefined) return this.membersAnswer as Result
    if (path.endsWith('/graph-branch')) return this.entry(this.node(String(body.node_id)), EVERY_FILE, true) as Result
    if (path.endsWith('/graph-source')) await this.heldSources.get(String(body.node_id))
    if (path.endsWith('/graph-source')) return this.source(this.node(String(body.node_id))) as Result
    if (path.endsWith('/graph-node-ranges')) return this.ranges(this.node(String(body.node_id)), body.paths as string[]) as Result
    if (path.endsWith('/graph-members')) return CHECKOUT_FLOW_NODES.filter(node => node.file && !node.shows && node.type !== 'When').map(node => ({ node: { node_id: node.id, name: node.name, type: node.type, practice: '', source: { file: node.file, start_line: 1, end_line: 1 } } })) as Result
    if (path.endsWith('/cdd/progress')) return this.progress.map(message => ({ tool: 'session.graph_trees', message })) as Result
    if (path.endsWith('/file')) return { path: body.path, text: 'line\n'.repeat(700), language: 'python', comments: [], folds: [], violations: body.rules ? [BROKEN_RULE] : [], changes: [] } as Result
    return null
  }

  // The files under the workpath as ticket.files_under_workpath answers them for the selection: listed while a fidelity it belongs to
  // is selected, and the session's work when the branch changed it.
  private workpathFiles() {
    const listed = this.selection().fidelities
    return CHECKOUT_FLOW_FILES.map(file => ({ ...file, is_listed: file.fidelities.some(slug => listed.includes(slug)), is_in_changes: file.is_changed }))
  }

  // The collections of rules the guidance panel turned on (SessionRulesChosen); Clean Engineering's code holds the rules
  // activate runs.
  rulesOn: string[] = []

  // A press another page or chat makes on a practice (practice.enable) or a collection of rules
  // (session-rules-chosen.turn_rules_on): the one named taken out of those on, or put in.
  toggle(part: string, name: string): GuidanceSelectionData {
    const flip = (names: string[]) => (names.includes(name) ? names.filter(each => each !== name) : [...names, name])
    if (part === 'rules') return this.update({ rulesOn: flip(this.rulesOn) })
    return this.update({ practices: flip(this.practices) })
  }

  // A change made on the chat bar or in the page: the version moves and every waiting read answers.
  update(body: Record<string, unknown>): GuidanceSelectionData {
    if (body.practices) this.practices = [...(body.practices as string[])]
    if (body.rulesOn) this.rulesOn = [...(body.rulesOn as string[])]
    this.version += 1
    this.waiting.splice(0).forEach(answer => answer())
    return this.selection()
  }

  private after(version: number): Promise<GuidanceSelectionData> {
    if (this.version > version) return Promise.resolve(this.selection())
    return new Promise(resolve => this.waiting.push(() => resolve(this.selection())))
  }

  selection(): GuidanceSelectionData {
    const fidelities = this.stages.flatMap(stage => this.practices.map(key => FIDELITIES[stage]![key]).filter((slug): slug is string => Boolean(slug)))
    return {
      version: this.version,
      is_stage_chosen: true,
      stages: Object.keys(FIDELITIES).map(name => ({ session_file: '', name, title: name, enabled: this.stages.includes(name) })),
      covered_stages: this.stages,
      practices: PRACTICES.map(practice => ({ ...practice, enabled: this.practices.includes(practice.name) })),
      violation_counts: Object.fromEntries(PRACTICES.map(practice => [practice.name, 0])),
      formats: { session_file: '', every: [], names: [], enabled: [], master: '', leading: [] },
      files_shown: 'session',
      rules: [CODE_RULES].map(key => ({ key, is_on: this.rulesOn.includes(key), violation_count: 0, rules: ACTIVATE_RULES.map(rule => ({ slug: rule.slug, body: '', is_on: this.rulesOn.includes(key) })) })),
      is_cross_file: false,
      shows_scenarios: true,
      are_rules_counted: true,
      change_count: 0,
      changes_mark: '',
      changes_at: 0,
      node_filter: {},
      fidelities,
      commands: {},
    } as GuidanceSelectionData
  }

  // A node's own lines as session.graph_source answers them: its source as the graph names it, from its practice's
  // folder, and its files named from the project; none for a node no file's lines hold, such as a practice's root.
  private source(node: SeedNode) {
    if (!node.file) return null
    const file = node.file.replace(this.practiceFolder, '')
    const text = Array.from({ length: node.end - node.start + 1 }, (_, index) => `line ${node.start + index}`).join('\n')
    return { node: { node_id: node.id, name: node.name, type: node.type, type_label: node.type, practice: '', path: '', source: { file, start_line: node.start, end_line: node.end } }, owner: '', files: [node.file], text, members: [], heading_folds: [], reaches: [] }
  }

  private node(id: string): SeedNode {
    return CHECKOUT_FLOW_NODES.find(node => node.id === id)!
  }

  // Whether a node, or one below it, was read from one of paths.
  private holds(node: SeedNode, paths: string[]): boolean {
    if (paths === EVERY_FILE) return true
    return paths.includes(node.file) || CHECKOUT_FLOW_NODES.some(child => child.parent === node.id && this.holds(child, paths))
  }

  private entry(node: SeedNode, paths: string[], isOpened: boolean, open: Set<string> = new Set()): ExplorerEntryData {
    const below = CHECKOUT_FLOW_NODES.filter(child => child.parent === node.id && this.holds(child, paths))
    const node_id = node.shows ?? node.id
    // Every entry keeps its node's rules, open or closed.
    const rules = node.rules ?? []
    const metrics = node.metrics ?? []
    const label = node.label ?? node.name
    // A practice's root carries the practice's key, as the graph answers it, which a pane keeps its trees to.
    const sent = { node_id, name: node.name, type: node.type, type_label: node.typeLabel ?? node.type, practice: node.type === 'Practice' ? node.id : '', path: '', source: null }
    const edge = node.edge ? { kind: node.edge, display: 'relationship', parent: node.parent, child: node_id, facts: {} } : null
    const violation_total = node.violationTotal ?? 0
    // The files the node is read from, and what lies below a closed entry, as the explorer names them (card 9b39e3b56078).
    const files = node.file ? [node.file] : []
    const filed = { files, format_groups: files.map(groupOf) }
    if (!isOpened) return { node: sent, label, children: [], rules, rule_texts: {}, metrics, warnings: [], edge, children_left_out: below.length, is_unread: false, violation_total, ...filed, ...(below.length ? { below: this.below(node) } : {}) } as unknown as ExplorerEntryData
    return { node: sent, label, children: below.map(child => this.entry(child, paths, open.has(child.id), open)), rules, rule_texts: {}, metrics, warnings: [], edge, children_left_out: 0, is_unread: false, violation_total, ...filed } as unknown as ExplorerEntryData
  }

  // What lies below node, every level down, as EntriesBelow answers it: every file of the seed read.
  private below(node: SeedNode) {
    const under = (each: SeedNode): SeedNode[] => CHECKOUT_FLOW_NODES.filter(child => child.parent === each.id).flatMap(child => [child, ...under(child)])
    const nodes = under(node)
    const files = [...new Set(nodes.map(each => each.file).filter(Boolean))]
    return { types: [...new Set(nodes.map(each => each.type))], practices: [], format_groups: [...new Set(files.map(groupOf))], files, are_files_named: true, is_whole: true }
  }

  // The roots of the files at paths, each answered with the entries below it, and each node of open below them too.
  private trees(paths: string[], open: Set<string>): ExplorerEntryData[] {
    return CHECKOUT_FLOW_NODES.filter(node => !node.parent && this.holds(node, paths)).map(root => this.entry(root, paths, true, open))
  }

  private async heldTrees(paths: string[], open: Set<string> = new Set()): Promise<{ trees: ExplorerEntryData[]; rebuilt_because: string }> {
    if (this.held) await this.held
    return { trees: this.trees(paths, open), rebuilt_because: this.rebuiltBecause }
  }

  // A node read from a file's lines answers that range; any other, such as a practice's root or a folder, answers each
  // listed file below it, spanning the lines its nodes cover there.
  private ranges(node: SeedNode, paths: string[]) {
    const spans = new Map<string, [number, number]>()
    const widen = (each: SeedNode) => {
      if (each.file) {
        if (!paths.includes(each.file)) return
        const [start, end] = spans.get(each.file) ?? [each.start, each.end]
        spans.set(each.file, [Math.min(start, each.start), Math.max(end, each.end)])
        return
      }
      CHECKOUT_FLOW_NODES.filter(child => child.parent === each.id).forEach(widen)
    }
    widen(node)
    return [...spans].map(([path, [start, end]]) => ({ path, start_line: start, end_line: end, content: '', anchor: `${path}:${start}-${end}` }))
  }

  posted(ending: string): { path: string; body: Record<string, unknown> }[] {
    return this.posts.filter(post => post.path.endsWith(ending))
  }
}

const LINK = '?chat=chat-1'

async function settled(): Promise<void> {
  for (let turn = 0; turn < 5; turn += 1) await new Promise(resolve => setTimeout(resolve, 0))
}

// The page as the person finds it once it opened, following the session's selection, its files listed in All session
// files.
async function opened(server = new FakeFilesServer()): Promise<{ page: FilesPage; server: FakeFilesServer; stop: () => void }> {
  const page = pageOf(server, 'checkout-flow', LINK)
  const stop = openedInPanel(page)
  await settled()
  page.showScope('session')
  await settled()
  return { page, server, stop }
}

// The page showing checkout-flow's graph.
async function showingGraph(server = new FakeFilesServer()): Promise<{ page: FilesPage; server: FakeFilesServer; stop: () => void }> {
  const shown = await opened(server)
  shown.page.fileBar.show('graph')
  await settled()
  return shown
}

const treeNames = (page: FilesPage): string[] => (page.state.graph.trees ?? []).map(tree => tree.node.name)
const namesBelow = (page: FilesPage, name: string): string[] => {
  const tree = (page.state.graph.trees ?? []).find(each => each.node.name === name)
  return tree ? page.graph.childrenOf(tree).map(entry => entry.node.name) : []
}
// What the Content Viewer shows of the nodes chosen: each one's name, its file and the lines of it.
const partsOf = (page: FilesPage) => page.state.nodes.map(({ name, path, source }) => [name, path, source?.node.source?.start_line, source?.node.source?.end_line])
const ACTIVATE_PART = ['activate', TICKET_CODE, 460, 465]
const entryNamed = (page: FilesPage, name: string): ExplorerEntryData => {
  const found = (entries: ExplorerEntryData[]): ExplorerEntryData | undefined =>
    entries.map(entry => (entry.node.name === name ? entry : found(page.graph.childrenOf(entry)))).find(Boolean)
  return found(page.state.graph.trees ?? [])!
}

describe('Switch Files App To Graph View', () => {
  describe('with the Files app listing checkout-flow\'s Stories and Clean Engineering files', () => {
    it('should show the Stories and Clean Engineering practice trees when the file bar switches to the graph view', async () => {
      const { page, stop } = await showingGraph()
      stop()
      expect(treeNames(page)).toEqual(['Stories', 'Clean Engineering'])
    })

    it('should show each practice tree collapsed', async () => {
      const { page, stop } = await showingGraph()
      stop()
      const walked = (entry: ExplorerEntryData): ExplorerEntryData[] => [entry, ...entry.children.flatMap(walked)]
      expect((page.state.graph.trees ?? []).flatMap(walked).filter(entry => page.graph.isOpen(entry))).toEqual([])
    })

    it('should keep the open file open in the source view', async () => {
      const { page, stop } = await opened()
      await page.open(STORY_MAP)
      const before = page.state.openPath
      page.fileBar.show('graph')
      await settled()
      stop()
      expect([page.state.openPath, before]).toEqual([STORY_MAP, STORY_MAP])
    })
  })

  describe('with the Files app showing checkout-flow\'s graph', () => {
    it('should list checkout-flow\'s files in folders again when the file bar switches back', async () => {
      const { page, stop } = await showingGraph()
      page.fileBar.show('folders')
      stop()
      expect([page.state.fileBar.view, page.fileBar.entries.map(entry => entry.path)]).toEqual(['folders', [STORY_MAP, TICKET_CODE, BOARD_CODE]])
    })
  })
})

describe('Follow An Edit Made In A Chat', () => {
  // Fault 8 of the fourth judge of card 5257b958bc64, and card 17d7688e8ff0 B2: the graph list followed no edit of the
  // graph, so a node a chat renamed stayed as it was in the list.
  describe("with checkout-flow's graph shown", () => {
    it('should read again only the practice root above a top node a chat renamed, never the trees whole', async () => {
      const { page, server, stop } = await showingGraph()
      const root = (page.state.graph.trees ?? [])[0].node
      const before = server.posts.length
      server.chatEdited([{ practice: root.practice, path: 'checkout', path_after: 'check-out', files: [] }])
      await settled()
      stop()
      const read = server.posts.slice(before).map(post => post.path.split('/').pop())
      expect([read.filter(call => call === 'graph-trees'), server.posts.slice(before).filter(post => post.path.endsWith('/graph-branch')).map(post => post.body.node_id)]).toEqual([[], [root.node_id]])
    })
  })

  // Card 17d7688e8ff0, B1 for the File Explorer: a hidden graph list reads nothing, and once shown again reads only what
  // the edits it missed changed.
  describe("with checkout-flow's graph read and the files listed in folders again", () => {
    const graphReads = (server: FakeFilesServer, before: number) => server.posts.slice(before).filter(post => post.path.endsWith('/graph-trees') || post.path.endsWith('/graph-branch')).map(post => `${post.path.split('/').pop()} ${post.body.node_id ?? ''}`.trim())

    it('should read nothing of the graph for a node a chat renamed while the graph list is hidden', async () => {
      const { page, server, stop } = await showingGraph()
      const root = (page.state.graph.trees ?? [])[0].node
      page.fileBar.show('folders')
      await settled()
      const before = server.posts.length
      server.chatEdited([{ practice: root.practice, path: 'checkout', path_after: 'check-out', files: [] }])
      await settled()
      stop()
      expect(graphReads(server, before)).toEqual([])
    })

    it('should read again only the practice root above it once the graph list shows again, never the trees whole', async () => {
      const { page, server, stop } = await showingGraph()
      const root = (page.state.graph.trees ?? [])[0].node
      page.fileBar.show('folders')
      await settled()
      const before = server.posts.length
      server.chatEdited([{ practice: root.practice, path: 'checkout', path_after: 'check-out', files: [] }])
      await settled()
      page.fileBar.show('graph')
      await settled()
      stop()
      expect(graphReads(server, before)).toEqual([`graph-branch ${root.node_id}`])
    })

    it('should read nothing of the graph once shown again when no edit came while it was hidden', async () => {
      const { page, server, stop } = await showingGraph()
      page.fileBar.show('folders')
      await settled()
      const before = server.posts.length
      page.fileBar.show('graph')
      await settled()
      stop()
      expect(graphReads(server, before)).toEqual([])
    })
  })
})

// Card 17d7688e8ff0, B3: the nodes the person opened in the graph list are kept by the session for the File Explorer's
// page, so the list drawn again, as the page opened again draws it, shows them open from its one read of the trees.
describe('Keep The Nodes Opened In The Graph List', () => {
  describe("with Clean Engineering and Ticket opened in checkout-flow's graph list, on a session that keeps them", () => {
    const openedThenDrawnAgain = async () => {
      const server = new FakeFilesServer()
      server.keepsOpenNodes = true
      const first = await showingGraph(server)
      vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
      try {
        await first.page.graph.toggle(entryNamed(first.page, 'Clean Engineering'))
        await first.page.graph.toggle(entryNamed(first.page, 'Ticket'))
        await vi.advanceTimersByTimeAsync(2500)
      } finally {
        vi.useRealTimers()
      }
      first.stop()
      const before = server.posts.length
      const again = await showingGraph(server)
      again.stop()
      const reads = server.posts.slice(before).filter(post => post.path.endsWith('/graph-trees') || post.path.endsWith('/graph-branch')).map(post => `${post.path.split('/').pop()} ${String(post.body.page ?? post.body.node_id)}`)
      return { page: again.page, reads }
    }

    it('should show Ticket open with the operations below it once the list is drawn again', async () => {
      const { page } = await openedThenDrawnAgain()
      expect([page.graph.isOpen(entryNamed(page, 'Clean Engineering')), page.graph.isOpen(entryNamed(page, 'Ticket')), page.graph.childrenOf(entryNamed(page, 'Ticket')).length > 0]).toEqual([true, true, true])
    })

    it('should read them with one read of the trees for the File Explorer and no branch of its own', async () => {
      const { reads } = await openedThenDrawnAgain()
      expect(reads).toEqual(['graph-trees file-explorer'])
    })
  })
})

describe('Filter Graph Like The File List', () => {
  describe('with Stories and Clean Engineering on', () => {
    it('should hold only the Stories tree once the Person turns Clean Engineering off', async () => {
      const { page, server, stop } = await showingGraph()
      server.toggle('practice', 'clean_engineering')
      // The session answers the files again for the selection the press leaves, then the graph is read for them.
      await settled()
      await settled()
      stop()
      expect(treeNames(page)).toEqual(['Stories'])
    })

    it('should list only story-map.md when switched back to the files', async () => {
      const { page, server, stop } = await showingGraph()
      server.toggle('practice', 'clean_engineering')
      await settled()
      await settled()
      page.fileBar.show('list')
      stop()
      expect(page.fileBar.entries.map(entry => entry.path)).toEqual([STORY_MAP])
    })

    it('should hold only the Stories tree once the Person selects only the Stories dot on the chat bar', async () => {
      const { page, server, stop } = await showingGraph()
      server.update({ practices: ['stories'] })
      await settled()
      stop()
      expect(treeNames(page)).toEqual(['Stories'])
    })
  })

  describe('with Clean Engineering on and the Changed button turned on', () => {
    it('should keep Ticket in the Clean Engineering tree but not Board, since board.py is unchanged on the branch', async () => {
      const { page, stop } = await showingGraph()
      page.showScope('changes')
      await settled()
      stop()
      expect(namesBelow(page, 'Clean Engineering')).toEqual(['Ticket'])
    })
  })
})

// Card 17d7688e8ff0, step 6 part (2b): the graph list shares the page's tree while it wants what the Knowledge Graph
// wants but for node types, and says Saving for its own edits alone.
describe("Share The Knowledge Graph's Tree", () => {
  describe("with checkout-flow's graph shown beside a Knowledge Graph wanting only epics of the same files", () => {
    // The Knowledge Graph's pane as it joins the page's tree: the same files and patterns, epics only, saying what the
    // tree's edits say beside it.
    const knowledgeGraphOf = (page: FilesPage, said: Saving[]) => page.tree.joinedBy({
      wanted: () => ({ filter: { types: ['Epic'] }, paths: page.graph.paths, answeredFor: '' }),
      readsWhole: async reading => void (await reading),
      shows: (_trees, saving) => void said.push(saving),
    })

    it('should read the trees once for both, for every node type', async () => {
      const page = pageOf(new FakeFilesServer(), 'checkout-flow', LINK)
      const joined = knowledgeGraphOf(page, [])
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      page.tree.wantChecked()
      await settled()
      const read = page.graph.tree === page.tree
      stop()
      joined.leave()
      expect([read, (page.state.graph.trees ?? []).length > 0]).toEqual([true, true])
    })

    it('should say Saving for an edit the list sends in the list alone, never in the Knowledge Graph', async () => {
      const page = pageOf(new FakeFilesServer(), 'checkout-flow', LINK)
      const said: Saving[] = []
      const joined = knowledgeGraphOf(page, said)
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      page.tree.wantChecked()
      await settled()
      // An edit the server never answers fails after EDIT_ANSWER_WAIT_MS, which this example does not wait for.
      page.graph.sending.sent(trees => trees, () => new Promise(() => {})).catch(() => undefined)
      stop()
      joined.leave()
      expect([page.state.graph.saving.state, said.some(saving => saving.state === 'saving')]).toEqual(['saving', false])
    })

    it('should keep the trees the Knowledge Graph shows when a read the list asks for fails, and tell the failure', async () => {
      const server = new FakeFilesServer()
      const page = pageOf(server, 'checkout-flow', LINK)
      const joined = knowledgeGraphOf(page, [])
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      page.tree.wantChecked()
      await settled()
      server.treesAnswer = "the server's lane cannot read the trees"
      await page.graph.read()
      stop()
      joined.leave()
      expect([page.tree.trees.entries.length > 0, page.state.failures.map(shown => shown.failure)]).toEqual([true, [expect.stringContaining("the server's lane cannot read the trees")]])
    })
  })

  // Card 17d7688e8ff0, step 6: the list shows its nodes whenever the File Explorer is on, whatever the Knowledge Graph's
  // pane does.
  describe("with checkout-flow's graph list shown and the Knowledge Graph's pane turned off from the start", () => {
    it('should show the nodes of the files listed', async () => {
      const { page, stop } = await showingGraph()
      stop()
      expect(treeNames(page)).toEqual(['Stories', 'Clean Engineering'])
    })
  })

  describe("with checkout-flow's graph list shown beside a Knowledge Graph turned off later", () => {
    it('should still show the nodes of the files listed, reading them no more', async () => {
      const server = new FakeFilesServer()
      const page = pageOf(server, 'checkout-flow', LINK)
      // The Knowledge Graph wants nothing while the page lists no file, as its pane does.
      const joined = page.tree.joinedBy({ wanted: () => (page.graph.paths.length ? { filter: { types: ['Epic'] }, paths: page.graph.paths, answeredFor: '' } : null), readsWhole: async reading => void (await reading) })
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      page.tree.wantChecked()
      await settled()
      const readBefore = server.posted('/graph-trees').length
      joined.leave()
      page.graph.checked()
      await settled()
      stop()
      expect([treeNames(page), server.posted('/graph-trees').length - readBefore]).toEqual([['Stories', 'Clean Engineering'], 0])
    })
  })

  describe("with checkout-flow's graph list shown beside a Knowledge Graph whose guidance panel has not answered", () => {
    // The Knowledge Graph's pane while the guidance panel has not read its practices or patterns, or failed to: it wants
    // nothing, until wants says what it wants.
    const waitingKnowledgeGraph = (page: FilesPage, wants: { now: Record<string, unknown> | null }) => page.tree.joinedBy({
      wanted: () => (wants.now ? { filter: wants.now, paths: page.graph.paths, answeredFor: '' } : null),
      readsWhole: async reading => void (await reading),
    })

    it('should show the nodes of the files listed', async () => {
      const page = pageOf(new FakeFilesServer(), 'checkout-flow', LINK)
      const joined = waitingKnowledgeGraph(page, { now: null })
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      page.tree.wantChecked()
      await settled()
      stop()
      joined.leave()
      expect(treeNames(page)).toEqual(['Stories', 'Clean Engineering'])
    })

    it('should read the trees no second time once the Knowledge Graph wants what the list holds', async () => {
      const server = new FakeFilesServer()
      const page = pageOf(server, 'checkout-flow', LINK)
      const wants: { now: Record<string, unknown> | null } = { now: null }
      const joined = waitingKnowledgeGraph(page, wants)
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      page.tree.wantChecked()
      await settled()
      wants.now = { types: ['Epic'] }
      page.tree.wantChecked()
      await settled()
      const isOnPageTree = page.graph.tree === page.tree
      stop()
      joined.leave()
      expect([server.posted('/graph-trees').length, isOnPageTree,page.tree.trees.entries.length > 0, treeNames(page)]).toEqual([1, true, true, ['Stories', 'Clean Engineering']])
    })
  })
})

describe('Read The Graph Again For Its Patterns', () => {
  describe("with checkout-flow's graph shown", () => {
    it('should read the graph again once another pattern is laid over it', async () => {
      const { page, server, stop } = await showingGraph()
      const before = server.posted('/graph-trees').length
      page.graph.patternsShown('lern_domain_driven')
      page.graph.checked()
      await settled()
      stop()
      expect(server.posted('/graph-trees')).toHaveLength(before + 1)
    })
  })
})

// story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-practice-and-pattern/show-only-chosen-practices-and-patterns-in-every-open-ui:
// a practice the guidance panel turns off leaves the File Explorer's graph as it leaves the Knowledge Graph's tree, from the
// trees held and with no read; walked on the live app 2026-12-19, where DDD turned off stayed in the File Explorer's graph.
describe('Show Only Chosen Practices And Patterns In Every Open UI', () => {
  describe("with checkout-flow's graph shown, Stories and Clean Engineering on", () => {
    it('should show no tree of a practice the guidance panel turned off, with no read', async () => {
      const { page, server, stop } = await showingGraph()
      page.graph.practicesShown('stories,clean_engineering')
      const before = server.posted('/graph-trees').length
      page.graph.practicesShown('stories')
      await settled()
      stop()
      expect([treeNames(page), server.posted('/graph-trees').length]).toEqual([['Stories'], before])
    })

    it('should show the practice again once the guidance panel turns it back on', async () => {
      const { page, stop } = await showingGraph()
      page.graph.practicesShown('stories')
      page.graph.practicesShown('stories,clean_engineering')
      await settled()
      stop()
      expect(treeNames(page)).toEqual(['Stories', 'Clean Engineering'])
    })
  })
})

describe('Keep Open Nodes For A Switched File List', () => {
  describe("with Clean Engineering and Ticket open in checkout-flow's graph", () => {
    // Card 9b39e3b56078: the trees are read whole, so a switch of the file list keeps the open nodes to the changed files
    // with no read of the graph.
    it('should keep each open node, kept to the changed files, once the Person switches the file list to them, reading no graph', async () => {
      const { page, server, stop } = await showingGraph()
      await page.graph.toggle(entryNamed(page, 'Clean Engineering'))
      await page.graph.toggle(entryNamed(page, 'Ticket'))
      const before = server.posts.length
      page.showScope('changes')
      await settled()
      stop()
      const read = server.posts.slice(before).filter(post => post.path.endsWith('/graph-trees') || post.path.endsWith('/graph-branch'))
      expect([read.length, entryNamed(page, 'Ticket').children.length > 0]).toEqual([0, true])
    })
  })
})

// The person, 2026-12-16: "stay consistent with branding guidelines and across interface": the File Explorer's graph
// list shows each node's violations, added up into its parents, as the Knowledge Graph's tree does, in the one look
// every count of violations wears.
describe('Show Violations On Graph Nodes', () => {
  describe("with checkout-flow's graph shown and Ticket open", () => {
    async function drawnOpen() {
      const shown = await showingGraph()
      await shown.page.graph.toggle(entryNamed(shown.page, 'Clean Engineering'))
      await settled()
      const view = render(createElement(FilesGraphView, { page: shown.page }))
      return { ...shown, view }
    }
    const countOf = (view: ReturnType<typeof render>, name: string) => (view.getByText(name, { selector: '.node-name' }).closest('.tree-row') as HTMLElement).querySelector('.violation-count')

    it("should show on Ticket the violation of activate under it, in the look every count of violations shares", async () => {
      const { view, stop } = await drawnOpen()
      const count = countOf(view, 'Ticket (ticket.py)')
      const shown = [count?.className, count?.querySelector('[aria-hidden="true"]')?.textContent, count?.querySelector('.visually-hidden')?.textContent]
      view.unmount()
      stop()
      expect(shown).toEqual(['violation-count has-violations', '1', '1 violation'])
    })

    it('should show no count on Board, which breaks nothing', async () => {
      const { view, stop } = await drawnOpen()
      const count = countOf(view, 'Board')
      view.unmount()
      stop()
      expect(count).toBeNull()
    })
  })
})

describe('Open Several Files From Graph Nodes', () => {
  describe('with checkout-flow\'s graph shown', () => {
    async function selectedActivate() {
      const shown = await showingGraph()
      await shown.page.graph.toggle(entryNamed(shown.page, 'Clean Engineering'))
      await shown.page.graph.toggle(entryNamed(shown.page, 'Ticket'))
      await shown.page.graph.select(entryNamed(shown.page, 'activate'))
      await settled()
      return shown
    }

    it('should show lines 460 to 465 of ticket.py alone when the Person selects Ticket.activate', async () => {
      const { page, stop } = await selectedActivate()
      stop()
      expect([partsOf(page), page.state.openPath]).toEqual([[ACTIVATE_PART], ''])
    })

    it('should read the comments and links of ticket.py beside those lines, and not its folds', async () => {
      const { page, server, stop } = await selectedActivate()
      stop()
      expect(server.posted('/file').at(-1)?.body).toMatchObject({ path: TICKET_CODE, folds: false, rules: false })
      expect(page.state.nodes[0]?.file?.path).toBe(TICKET_CODE)
    })

    it('should show the lines of Ticket.activate, then those of Board.reread, when the Person also selects Board.reread', async () => {
      const { page, stop } = await selectedActivate()
      await page.graph.toggle(entryNamed(page, 'Board'))
      await page.graph.select(entryNamed(page, 'reread'), true)
      await settled()
      stop()
      expect(partsOf(page)).toEqual([ACTIVATE_PART, ['reread', BOARD_CODE, 286, 289]])
    })

    it('should keep Ticket.activate first when the Person also selects Board.reread before the lines of Ticket.activate arrive', async () => {
      const { page, server, stop } = await showingGraph()
      for (const name of ['Clean Engineering', 'Ticket', 'Board']) await page.graph.toggle(entryNamed(page, name))
      const releaseActivate = server.holdSource('ticket-activate')
      const activate = page.graph.select(entryNamed(page, 'activate'))
      await page.graph.select(entryNamed(page, 'reread'), true)
      releaseActivate()
      await activate
      await settled()
      stop()
      expect(partsOf(page)).toEqual([ACTIVATE_PART, ['reread', BOARD_CODE, 286, 289]])
    })

    it('should show the lines of two nodes of one file, each as a part of its own', async () => {
      const { page, stop } = await selectedActivate()
      await page.graph.select(entryNamed(page, 'close'), true)
      await settled()
      stop()
      expect(partsOf(page)).toEqual([ACTIVATE_PART, ['close', TICKET_CODE, 538, 555]])
    })

    it('should show Ticket.close alone when the Person selects it without Ctrl', async () => {
      const { page, stop } = await selectedActivate()
      await page.graph.select(entryNamed(page, 'close'))
      await settled()
      stop()
      expect(partsOf(page)).toEqual([['close', TICKET_CODE, 538, 555]])
    })

    it("should show the node's lines in the file the page lists, when the graph names it from its practice's folder", async () => {
      const server = Object.assign(new FakeFilesServer(), { practiceFolder: 'space/' })
      const { page, stop } = await showingGraph(server)
      for (const name of ['Clean Engineering', 'Ticket']) await page.graph.toggle(entryNamed(page, name))
      await page.graph.select(entryNamed(page, 'activate'))
      stop()
      expect(partsOf(page)).toEqual([ACTIVATE_PART])
    })

    it('should tell the other windows of the nodes selected, with the lines they sit in', async () => {
      const { server, stop } = await selectedActivate()
      stop()
      const said = server.posted('/windows/publish').filter(({ body }) => body.topic === 'selection').map(({ body }) => JSON.parse(String(body.payload)))
      expect(said.at(-1)).toEqual({ nodeIds: ['ticket-activate'], files: [{ path: TICKET_CODE, start: 460, end: 465, nodeId: 'ticket-activate' }] })
    })
  })

  // The person, 2026-12-15: "you have to set parent and synch on!"; 2026-12-16: "synch is parent, child or off thats
  // it". The Content Viewer follows a pane beside it only while that pane's window is the parent.
  describe('with the window sync toggle set', () => {
    async function selectedWithHub(sync: string) {
      const shown = await showingGraph()
      shown.server.hub.windows = [{ window: shown.page.sync.id, kind: 'file-explorer', title: 'File Explorer', sync, next_sync: sync }]
      await shown.page.sync.followNow()
      for (const name of ['Clean Engineering', 'Ticket']) await shown.page.graph.toggle(entryNamed(shown.page, name))
      await shown.page.graph.select(entryNamed(shown.page, 'activate'))
      await settled()
      shown.stop()
      return shown
    }
    const marksActivate = (page: FilesPage) => page.graph.isSelected(entryNamed(page, 'activate'))

    it('should show Ticket.activate selected in the graph list while the File Explorer is the parent', async () => {
      const { page } = await selectedWithHub('parent')
      expect([partsOf(page), marksActivate(page)]).toEqual([[ACTIVATE_PART], true])
    })

    it('should leave the Content Viewer as it was, the graph list alone marking it, while the File Explorer is a child', async () => {
      const { page } = await selectedWithHub('child')
      expect([partsOf(page), marksActivate(page)]).toEqual([[], true])
    })

    it('should leave the Content Viewer as it was, the graph list alone marking it, while the File Explorer is off', async () => {
      const { page } = await selectedWithHub('off')
      expect([partsOf(page), marksActivate(page)]).toEqual([[], true])
    })
  })
})

describe('Show File Explorer And Content Viewer As Panes', () => {
  describe('with Ticket.activate shown, chosen in the graph list', () => {
    async function showingActivate(showViewer = () => undefined as void) {
      const server = new FakeFilesServer()
      const page = new FilesPage(server, linkTo('checkout-flow', LINK), showViewer)
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      for (const name of ['Clean Engineering', 'Ticket']) await page.graph.toggle(entryNamed(page, name))
      await page.graph.select(entryNamed(page, 'activate'))
      await settled()
      return { page, server, stop }
    }

    it('should turn the Content Viewer on for it', async () => {
      const showViewer = vi.fn()
      const { stop } = await showingActivate(showViewer)
      stop()
      expect(showViewer).toHaveBeenCalledOnce()
    })

    it('should mark it chosen in every tree', async () => {
      const { page, stop } = await showingActivate()
      stop()
      expect([page.nodes.chosen.ids, page.graph.isSelected(entryNamed(page, 'activate'))]).toEqual([['ticket-activate'], true])
    })

    it('should open the whole of ticket.py with lines 460 to 465 in view when the Person presses Whole file', async () => {
      const { page, stop } = await showingActivate()
      await page.nodes.chosen.openWholeFile(page.state.nodes[0]!)
      await settled()
      stop()
      expect([page.state.nodes, page.state.openPath, page.linesShownIn(TICKET_CODE)]).toEqual([[], TICKET_CODE, [{ start: 460, end: 465 }]])
    })

    // The person, 2026-12-15: "when adding a specification only the KG refreshed the content viewer stayed the same".
    it('should read it again when the guidance selection changes, though the files listed stay the same', async () => {
      const { page, server, stop } = await showingActivate()
      const reads = () => server.posted('/file').filter(post => post.body.path === TICKET_CODE).length
      const before = reads()
      server.update({})
      await settled()
      stop()
      expect([reads() > before, partsOf(page)]).toEqual([true, [ACTIVATE_PART]])
    })

    it('should show the whole of story-map.md, and mark no node, when the Person presses story-map.md in the file list', async () => {
      const { page, stop } = await showingActivate()
      await page.open(STORY_MAP)
      await settled()
      stop()
      expect([page.state.nodes, page.state.openPath, page.nodes.chosen.ids]).toEqual([[], STORY_MAP, []])
    })

    it('should show the nodes another window selected, with the rules the graph list holds for them', async () => {
      const { page, stop } = await showingActivate()
      await page.open(STORY_MAP)
      await page.nodes.follow({ nodeIds: ['ticket-activate'], files: [] })
      page.nodes.chosen.acceptRules(nodeId => page.graph.rulesHeld(nodeId))
      stop()
      expect([partsOf(page), page.state.nodes[0]?.rules.map(rule => rule.slug)]).toEqual([[ACTIVATE_PART], ACTIVATE_RULES.map(rule => rule.slug)])
    })

    // The page takes the rules again on every change of the trees, so a change told for rules held already would bring
    // it back for ever (b417d86a0, card 7ad9a37245f6).
    it('should tell no change when the nodes chosen hold the rules the graph list holds already', async () => {
      const { page, stop } = await showingActivate()
      await page.nodes.follow({ nodeIds: ['ticket-activate'], files: [] })
      page.nodes.chosen.acceptRules(nodeId => page.graph.rulesHeld(nodeId))
      const held = page.state.nodes[0]!.rules
      let changes = 0
      const stopCounting = page.store.subscribe(() => (changes += 1))
      page.nodes.chosen.acceptRules(() => held)
      stopCounting()
      stop()
      expect(changes).toBe(0)
    })
  })
})

describe('Open Every File Of A Folder Node', () => {
  describe("with checkout-flow's graph shown", () => {
    it('should show the lines it covers in ticket.py and board.py when the Person selects the Clean Engineering root', async () => {
      const { page, stop } = await showingGraph()
      await page.graph.select(entryNamed(page, 'Clean Engineering'))
      await settled()
      stop()
      expect(partsOf(page)).toEqual([['Clean Engineering', TICKET_CODE, 106, 670], ['Clean Engineering', BOARD_CODE, 104, 397]])
    })

    it('should keep one part for each file when the page reads the nodes again', async () => {
      const { page, stop } = await showingGraph()
      await page.graph.select(entryNamed(page, 'Clean Engineering'))
      await page.nodes.chosen.readAgain()
      stop()
      expect(page.state.nodes.map(node => [node.path, node.file?.path])).toEqual([[TICKET_CODE, TICKET_CODE], [BOARD_CODE, BOARD_CODE]])
    })
  })
})

describe('Show Graph Load Steps', () => {
  describe("with the session's graph still loading", () => {
    it('should show each step the cdd server reports while the trees are read', async () => {
      const server = new FakeFilesServer()
      server.holdTrees()
      server.progress = ['load: 1/2 stories']
      const { page, stop } = await showingGraph(server)
      await new Promise(resolve => setTimeout(resolve, 0))
      const reading = { isReading: page.state.graph.isReading, log: page.state.graph.log }
      server.releaseTrees()
      await settled()
      stop()
      expect([reading, page.state.graph.isReading]).toEqual([{ isReading: true, log: ['load: 1/2 stories'] }, false])
    })
  })

  // Render Practice Graph In Practice Explorer, 'The File Explorer's graph view shows it waits until its graph is read'
  // (card f85f9a81dfdc): every text the view drew, from the files still listed to the trees shown, never says the graph
  // holds no node while the files are listed or the graph is read.
  describe("with the graph view shown while the page still lists checkout-flow's files", () => {
    it('should say it reads the files, then the graph, until the trees show, and never that the graph holds no node', async () => {
      const server = new FakeFilesServer()
      const releaseFiles = server.holdListedFiles()
      server.holdTrees()
      const page = pageOf(server, 'checkout-flow', LINK)
      page.fileBar.show('graph')
      const view = render(createElement(FilesGraphView, { page }))
      const drawn: string[] = []
      const observer = new MutationObserver(() => drawn.push(view.container.textContent ?? ''))
      observer.observe(view.container, { childList: true, subtree: true, characterData: true })
      drawn.push(view.container.textContent ?? '')
      const stop = openedInPanel(page)
      await settled()
      releaseFiles()
      await settled()
      server.releaseTrees()
      await settled()
      await settled()
      observer.disconnect()
      view.unmount()
      stop()
      const said = drawn.map(text => (text.includes('Reading the files the session lists') ? 'files' : text.includes("Reading the session's graph") ? 'graph' : text.includes('holds no node') ? 'no node' : text.includes('Clean Engineering') ? 'trees' : 'other'))
      const steps = said.filter((each, index) => each !== said[index - 1])
      expect(steps).toEqual(['files', 'graph', 'trees'])
    })
  })

  // Defect Flick-1 (card 856bbf716d8c): on a repository-sized root the file list was still being filtered minutes later,
  // and the note "Filtering by the new selection…" stood in place of the graph view, so the graph's own read showed no
  // step and, had it failed, no failure in its place.
  describe('with the file list still being filtered for a new selection', () => {
    const shownWhileFiltering = async (server: FakeFilesServer): Promise<{ filtering: string; shown: string; stop: () => void }> => {
      const { page, stop } = await opened(server)
      server.holdRootFiles()
      void page.showSelected()
      page.fileBar.show('graph')
      await settled()
      await settled()
      const view = render(createElement(FileExplorerPane, { page }))
      const shown = view.container.textContent ?? ''
      view.unmount()
      return { filtering: page.state.filtering, shown, stop }
    }

    it('should show the step the graph read is on', async () => {
      const server = new FakeFilesServer()
      server.holdTrees()
      server.progress = ['load: 1/2 stories']
      const { filtering, shown, stop } = await shownWhileFiltering(server)
      server.releaseTrees()
      stop()
      expect([filtering, shown]).toEqual(['the new selection', expect.stringContaining('load: 1/2 stories')])
    })

    it('should show the trees once they are read', async () => {
      const { filtering, shown, stop } = await shownWhileFiltering(new FakeFilesServer())
      stop()
      expect([filtering, shown]).toEqual(['the new selection', expect.stringContaining('Clean Engineering')])
    })
  })
})

describe('Open Calls Across Files', () => {
  describe("with checkout-flow's graph read and no file open", () => {
    it('should ask for no member', async () => {
      const { server, stop } = await showingGraph()
      stop()
      expect(server.posted('/graph-members')).toEqual([])
    })
  })

  describe('with board.py open', () => {
    it("should hold every class and operation board.py's lines reach, so a call in it opens in place", async () => {
      const { page, server, stop } = await showingGraph()
      await page.open('shop/board.py')
      await settled()
      stop()
      expect([server.posted('/graph-members').at(-1)?.body.file, page.members.of('shop/board.py').map(member => member.node.name)]).toEqual([
        'shop/board.py',
        ['Delete Ticket', 'Ticket', 'activate', 'close', 'Board', 'reread'],
      ])
    })
  })
})

describe('Show A Graph Read That Failed', () => {
  // The text a server lane answers when it cannot run a graph call, as an older lane does for a newer page's call.
  const LANE_FAILURE = "TypeError: Session.graph_trees() got an unexpected keyword argument 'node_filter'"
  const drawn = (page: FilesPage) => () => render(createElement(FilesGraphView, { page })).unmount()

  describe("with session.graph_trees answering a failure's text instead of the trees", () => {
    it("should hold no tree and put the failure on the page's failures, which the error icon tells of", async () => {
      const server = new FakeFilesServer()
      server.treesAnswer = LANE_FAILURE
      const { page, stop } = await showingGraph(server)
      stop()
      expect([page.state.graph.trees, page.state.graph.isReading, page.state.failures.map(shown => shown.failure)]).toEqual([[], false, [expect.stringContaining(LANE_FAILURE)]])
    })

    it('should draw no failure in place of the graph', async () => {
      const server = new FakeFilesServer()
      server.treesAnswer = LANE_FAILURE
      const { page, stop } = await showingGraph(server)
      stop()
      const view = render(createElement(FilesGraphView, { page }))
      const drawn = view.container.textContent ?? ''
      view.unmount()
      expect(drawn).not.toContain(LANE_FAILURE)
    })

    it('should say the trees were not answered, naming no tool, when it answers an error', async () => {
      const server = new FakeFilesServer()
      server.treesAnswer = { error: LANE_FAILURE }
      const { page, stop } = await showingGraph(server)
      stop()
      expect(page.state.failures.map(shown => shown.failure)).toEqual([expect.stringContaining("The session's graph answered no trees")])
      // The page's own words name no tool; the server's answer, quoted as it came, may.
      expect(page.state.failures.map(shown => `${shown.failure.replace(LANE_FAILURE, "")} ${shown.context}`).join(" ")).not.toMatch(/graph_trees/)
    })
  })

  describe('with a read failing after one that held the trees', () => {
    it('should draw an edit sent after it on no tree, never on the trees read before', async () => {
      const server = new FakeFilesServer()
      const { page, stop } = await showingGraph(server)
      server.treesAnswer = LANE_FAILURE
      await page.graph.read()
      await page.graph.sending.sent(trees => trees, async () => null)
      stop()
      expect([page.state.graph.trees, page.state.failures.map(shown => shown.failure)]).toEqual([[], [expect.stringContaining(LANE_FAILURE)]])
    })
  })

  describe('with session.graph_trees answering that the graph was read whole again first', () => {
    it('should tell the Person why in a toast', async () => {
      const server = new FakeFilesServer()
      server.rebuiltBecause = 'the saved graph was made by other code'
      const { page, stop } = await showingGraph(server)
      stop()
      expect(page.state.toasts).toContain("The session's graph was read whole again: the saved graph was made by other code")
    })
  })

  describe('with session.graph_members answering something other than a list', () => {
    it('should keep the trees and the open file, and hold no member', async () => {
      const server = new FakeFilesServer()
      server.membersAnswer = 'no members'
      const { page, stop } = await showingGraph(server)
      await page.open('shop/board.py')
      await settled()
      stop()
      expect([treeNames(page), page.state.file?.path, page.members.of('shop/board.py')]).toEqual([['Stories', 'Clean Engineering'], 'shop/board.py', []])
    })
  })

})

describe("Open A Relationship's Member In Its Own File", () => {
  describe("with Delete Ticket's When step invoking Ticket.close, shown under its invokes relationship", () => {
    async function selectedInvokedClose() {
      const shown = await showingGraph()
      for (const name of ['Delete Ticket', 'when the Person deletes it']) await shown.page.graph.toggle(entryNamed(shown.page, name))
      const step = entryNamed(shown.page, 'when the Person deletes it')
      await shown.page.graph.select(shown.page.graph.childrenOf(step).find(entry => entry.edge?.kind === 'invokes')!)
      await settled()
      return shown
    }

    it("should show the lines close covers in ticket.py, and none of the step's own file, when the Person selects close there", async () => {
      const { page, stop } = await selectedInvokedClose()
      stop()
      expect(partsOf(page)).toEqual([['close', TICKET_CODE, 538, 555]])
    })

    it("should draw close under one closed invokes row below the step, which the Person opens", async () => {
      const { page, stop } = await showingGraph()
      for (const name of ['Stories', 'Delete Ticket', 'when the Person deletes it']) await page.graph.toggle(entryNamed(page, name))
      const view = render(createElement(FilesGraphView, { page }))
      const invokes = view.container.querySelector('[data-relation="invokes"]')!
      fireEvent.click(view.getByRole('button', { name: 'Open invokes' }))
      const shown = [...invokes.querySelectorAll('.node-name')].map(name => name.textContent)
      view.unmount()
      stop()
      expect(shown).toEqual(['invokes', 'close'])
    })
  })
})

describe('Show Rules Only When Asked', () => {
  describe('with Rules off and ticket.py open', () => {
    it('should show no broken rule in ticket.py', async () => {
      const { page, stop } = await showingGraph()
      await page.open(TICKET_CODE)
      await settled()
      stop()
      expect([page.chosenRules.isRead, page.state.file?.violations]).toEqual([false, []])
    })

    it('should mark no node of the graph list as breaking a rule, and offer no rules under activate once opened', async () => {
      const { page, stop } = await showingGraph()
      await page.graph.toggle(entryNamed(page, 'Clean Engineering'))
      await page.graph.toggle(entryNamed(page, 'Ticket'))
      stop()
      const view = render(createElement(FilesGraphView, { page }))
      const marked = view.getAllByTitle(/^Operation /).filter(node => node.className.includes('tree-violating')).length
      fireEvent.click(view.getByRole('button', { name: 'Open activate' }))
      const offered = view.queryByRole('button', { name: 'Open rules' })
      view.unmount()
      expect([marked, offered]).toEqual([0, null])
    })
  })
})

describe('Go To A Fold-out File', () => {
  describe("with close's fold-out open under Delete Ticket's When step", () => {
    const CLOSE_FOLD_OUT = { id: 'ticket-close', kind: 'call', line: 317, title: 'Ticket.close', path: 'kanban/ticket.py', startLine: 538, endLine: 555, text: '' } as const

    it('should open ticket.py at the lines close covers when the Person chooses Go to file on it', async () => {
      const { page, stop } = await showingGraph()
      await page.graph.goToFile(CLOSE_FOLD_OUT)
      await settled()
      stop()
      expect([page.state.openPath, page.linesShownIn(TICKET_CODE)]).toEqual([TICKET_CODE, [{ start: 538, end: 555 }]])
    })
  })

  describe("with a story map story's scenarios section open under its line", () => {
    const SECTION_FOLD_OUT = { id: `${STORY_MAP}:315`, kind: 'section', line: 4, title: 'Delete Ticket', path: STORY_MAP, startLine: 315, endLine: 319, text: '' } as const

    it('should open the file the section is in, at its lines', async () => {
      const { page, stop } = await showingGraph()
      await page.graph.goToFile(SECTION_FOLD_OUT)
      await settled()
      stop()
      expect([page.state.openPath, page.linesShownIn(STORY_MAP)]).toEqual([STORY_MAP, [{ start: 315, end: 319 }]])
    })
  })
})

describe('See Rules Under Node', () => {
  describe("with Ticket open in checkout-flow's graph", () => {
    async function ticketOpen() {
      const shown = await showingGraph()
      shown.server.toggle('rules', CODE_RULES)
      await settled()
      await shown.page.graph.toggle(entryNamed(shown.page, 'Clean Engineering'))
      await shown.page.graph.toggle(entryNamed(shown.page, 'Ticket'))
      shown.stop()
      return shown
    }
    const rulesView = (page: FilesPage) => render(createElement(FilesGraphView, { page }))

    it("should offer to open activate, which holds nothing below it but its rules", async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      expect(view.queryByRole('button', { name: 'Open activate' })).not.toBeNull()
      view.unmount()
    })

    it('should list the passing, broken and prompt rules of activate once the Person opens them', async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      fireEvent.click(view.getByRole('button', { name: 'Open activate' }))
      fireEvent.click(view.getByRole('button', { name: 'Open rules' }))
      const shown = view.getAllByTitle(/^Rule /).map(rule => [rule.querySelector('.node-name')?.textContent, rule.className.includes('violating') ? 'violating' : rule.className.includes('passing') ? 'passing' : 'prompt'])
      expect(shown).toEqual([['keep-operations-small-focused', 'violating'], ['use-intention-revealing-names', 'passing'], ['hide-inner-details', 'prompt']])
      view.unmount()
    })

    // A node's metrics are its own facts: the view shows them in one metrics row beside its rules.
    it('should list the metrics of activate, each as the graph says it, once the Person opens them', async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      fireEvent.click(view.getByRole('button', { name: 'Open activate' }))
      fireEvent.click(view.getByRole('button', { name: 'Open metrics' }))
      expect(view.getByText('lines in a function: 62, limit 50, past the limit')).not.toBeNull()
      view.unmount()
    })

    it('should mark activate in the tree as breaking a rule, and close as not', async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      const marked = view.getAllByTitle(/^Operation /).map(node => [node.querySelector('.node-name')?.textContent, node.className.includes('tree-violating')])
      expect(marked).toEqual([['activate', true], ['close', false]])
      view.unmount()
    })

    it('should show Ticket by the label the graph gives it', async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      const shown = view.getByTitle(/^Class Ticket/).querySelector('.node-name')?.textContent
      view.unmount()
      expect(shown).toBe('Ticket (ticket.py)')
    })

    it("should name Ticket's label in the title a hover shows", async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      const title = view.getByTitle(/^Class Ticket/).getAttribute('title')
      view.unmount()
      expect(title).toBe('Class Ticket (ticket.py)')
    })

    it("should show the broken rule's message when the Person hovers over it", async () => {
      const { page } = await ticketOpen()
      const view = rulesView(page)
      fireEvent.click(view.getByRole('button', { name: 'Open activate' }))
      fireEvent.click(view.getByRole('button', { name: 'Open rules' }))
      expect(view.getByTitle(/^Rule keep-operations-small-focused/).getAttribute('title')).toBe('Rule keep-operations-small-focused: activate runs 24 statements')
      view.unmount()
    })
  })
})

describe('Open Violation In Files App Source', () => {
  describe("with activate's rules open in checkout-flow's graph", () => {
    it('should show activate with that rule chosen when the Person selects the broken rule', async () => {
      const { page, stop } = await showingGraph()
      await page.graph.toggle(entryNamed(page, 'Clean Engineering'))
      await page.graph.toggle(entryNamed(page, 'Ticket'))
      await page.graph.selectRule(entryNamed(page, 'activate'), ACTIVATE_RULES[0]!)
      await settled()
      stop()
      expect([partsOf(page), page.state.nodes[0]?.rule]).toEqual([[ACTIVATE_PART], 'keep-operations-small-focused'])
    })

    // Found on 2026-11-22 (e2e tier): a rule that requires a judge lists a candidate, and the graph view treated it as a
    // rule that found nothing, with no message on hover.
    describe('with a rule that requires a judge listing activate as a candidate', () => {
      it("should show the candidate's message when the Person hovers over the rule", () => {
        expect(ruleTitleOf(ACTIVATE_CANDIDATE)).toBe('Rule use-intention-revealing-names: activate may not say why it exists')
      })

      it('should count as a rule that found something there', () => {
        expect(isFailing(ACTIVATE_CANDIDATE)).toBe(true)
      })
    })
  })
})

describe('Fix Graph Violations From Files App', () => {
  describe("with activate's broken rule shown in checkout-flow's graph, opened from chat-1", () => {
    async function activateShown() {
      const shown = await showingGraph()
      shown.server.toggle('rules', CODE_RULES)
      await settled()
      await shown.page.graph.toggle(entryNamed(shown.page, 'Clean Engineering'))
      await shown.page.graph.toggle(entryNamed(shown.page, 'Ticket'))
      shown.stop()
      return shown
    }
    const fixAsked = (server: FakeFilesServer) => server.posts.filter(post => post.path.endsWith('/graph-fix-prompt')).map(post => post.body)
    // What the page sent through FixSending, which puts it in the chosen chat's prompt or sends it straight there.
    const filledIn = (server: FakeFilesServer) => server.posts.filter(post => post.path === '/fix-sending/send').map(post => post.body.text)

    it('should ask Python for the fix of the rule on activate alone when the Person fixes this one', async () => {
      const { page, server } = await activateShown()
      await page.graph.fix({ rule: 'keep-operations-small-focused', nodeId: 'ticket-activate' })
      expect(fixAsked(server)).toEqual([expect.objectContaining({ rule: 'keep-operations-small-focused', node_id: 'ticket-activate' })])
    })

    it('should ask Python for the fix of the rule on every node the view shows when the Person fixes the rule', async () => {
      const { page, server } = await activateShown()
      await page.graph.fix({ rule: 'keep-operations-small-focused' })
      expect(fixAsked(server)).toEqual([expect.objectContaining({ rule: 'keep-operations-small-focused', node_id: '' })])
    })

    it('should ask Python for the fix of every rule the view shows broken, for the files listed, when the Person fixes all', async () => {
      const { page, server } = await activateShown()
      await page.graph.fix()
      expect(fixAsked(server)).toEqual([expect.objectContaining({ paths: page.graph.paths, rule: '', node_id: '' })])
    })

    it('should send the fix Python wrote to the chat chosen for messages, and answer that it was sent', async () => {
      const { page, server } = await activateShown()
      const outcome = await page.graph.fix()
      expect([filledIn(server), outcome]).toEqual([[FIX_PROMPT], { isSent: true, words: 'Sent to chat' }])
    })

    it('should offer Fix this one and Fix rule beside the broken rule, and Fix all on the view', async () => {
      const { page } = await activateShown()
      const view = render(createElement(FilesGraphView, { page }))
      fireEvent.click(view.getByRole('button', { name: 'Open activate' }))
      fireEvent.click(view.getByRole('button', { name: 'Open rules' }))
      expect([view.getAllByTestId('graph-fix-one').length, view.getAllByTestId('graph-fix-rule').length, view.getAllByTestId('graph-fix-all').length]).toEqual([1, 1, 1])
      view.unmount()
    })

    describe('with the rule no longer broken where the view shows it', () => {
      it('should send nothing, answer that it was not sent, and say why', async () => {
        const server = new FakeFilesServer()
        server.fixPrompt = ''
        const shown = await showingGraph(server)
        const outcome = await shown.page.graph.fix({ rule: 'keep-operations-small-focused' })
        shown.stop()
        expect([filledIn(server), outcome, shown.page.state.failures.some(each => each.failure.includes('no longer shows keep-operations-small-focused broken'))]).toEqual([[], { isSent: false, words: 'Not sent' }, true])
      })
    })
  })
})

describe('Show Node Editor As Pane', () => {
  describe("with Ticket open in checkout-flow's graph list", () => {
    async function editingActivate(showEditor = () => undefined as void) {
      const server = new FakeFilesServer()
      const page = new FilesPage(server, linkTo('checkout-flow', LINK), () => undefined, showEditor)
      const stop = openedInPanel(page)
      await settled()
      page.showScope('session')
      page.fileBar.show('graph')
      await settled()
      for (const name of ['Clean Engineering', 'Ticket']) await page.graph.toggle(entryNamed(page, name))
      await page.graph.edit(entryNamed(page, 'activate'))
      await settled()
      return { page, stop }
    }

    it('should turn the Node Editor on when the Person asks to edit Ticket.activate', async () => {
      const showEditor = vi.fn()
      const { stop } = await editingActivate(showEditor)
      stop()
      expect(showEditor).toHaveBeenCalledOnce()
    })

    it('should have the Node Editor edit Ticket.activate, as the graph list holds it', async () => {
      const { page, stop } = await editingActivate()
      stop()
      expect([page.nodes.chosen.edited?.name, page.nodes.chosen.edited?.node?.name]).toEqual(['activate', 'activate'])
    })

    it('should choose Ticket.activate too, showing its lines', async () => {
      const { page, stop } = await editingActivate()
      stop()
      expect(partsOf(page)).toEqual([ACTIVATE_PART])
    })
  })
})

// The second judging of card 17d7688e8ff0: the File Explorer's window joined the hub whenever the page ran, its pane off
// too, so the hub could hand the parent to a pane nobody sees. It joins only while its pane shows, as the Content
// Viewer's and the Node Editor's do.
describe("The File Explorer's window beside the other windows", () => {
  const fileExplorerJoins = (server: FakeFilesServer) => server.posted('/windows/join').filter(({ body }) => body.kind === 'file-explorer').length

  it('should join no window for a page whose File Explorer pane is off', async () => {
    const { server, stop } = await opened()
    stop()
    expect(fileExplorerJoins(server)).toBe(0)
  })

  it('should join once its pane shows', async () => {
    const { page, server, stop } = await opened()
    const leave = page.joinWindows()
    await settled()
    leave()
    stop()
    expect(fileExplorerJoins(server)).toBe(1)
  })
})
