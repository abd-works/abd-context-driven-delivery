import { useSyncExternalStore } from 'react'

import { GraphClientGenerated, blankExplorerEntryData, type BatchAnsweredData, type ExplorerEntryData, type NodeData, type NodeSourceData, type RuleOnNodeData } from '@cdd/harness/graph/graph'
import type { RangeData } from '@cdd/space/session/session'

import type { DrawnEdit, EditDrawer, SaidSending } from '@cdd/harness/graph/drawn-edits'
import { ExplorerTrees, type TreeDrawing } from '@cdd/harness/graph/explorer-trees'
import { pathAfter } from '@cdd/harness/graph/graph-changes-followed'
import type { NodeChanged } from '@cdd/harness/graph/tree-reading'

import { NOT_SENT, SENT_TO_CHAT, type FixOne } from '../source/violation-prompt'
import type { SyncedSelection, WindowSync } from '../sync/window-sync'
import type { FilesPage } from './files-page'
import type { ChosenNode, EditedNode, FilesStore, PressedPlace } from './files-state'
import { partKeyOf } from './open-files'
import { listAnswered, reasonOf } from './reason'

const NO_SOURCE = 'The graph holds no source for this node. Load the graph again if it should.'
// How many files of a folder's node show open; the rest show their names, to press.
const OPEN_PARTS = 10

// A node as a tree hands it over when it is pressed: its id and name, the rules it runs, the one pressed under it, if
// any, and the node as the tree holds it, which the Node Editor edits; a pane that holds no more than its id leaves it out.
export type PressedNode = { nodeId: string; name: string; rules: RuleOnNodeData[]; rule?: string; node?: NodeData }

const started = ({ nodeId, name, rules, rule = '', node }: PressedNode): ChosenNode => ({ nodeId, name, rules, rule, path: '', nodePath: node?.path ?? '', source: null, file: null, isReadingFile: true, note: '' })

// Where a node pressed stands, for the pane it was pressed in to mark.
const placeOf = ({ nodeId, node }: PressedNode): PressedPlace => ({ nodeId, nodePath: node?.path ?? '' })

// Lines of a file a folder's node covers, as a source of that node.
const sourceOfRange = (node: ChosenNode, range: RangeData): NodeSourceData => ({
  node: { node_id: node.nodeId, name: node.name, type: '', type_label: '', removal_question: '', practice: '', path: '', file_named_by_tools: '', source: { file: range.path, start_line: range.start_line, end_line: range.end_line } },
  owner: '',
  files: [range.path],
  text: range.content,
  members: [],
  heading_folds: [],
  reaches: [],
  whole_part: null,
})

// A chosen node as an entry of a tree, so an edit's tree drawing, such as a rename's, is drawn on it as on the Knowledge
// Graph's tree: its node as the graph answered it, else its id, name and path.
const entryOfChosen = ({ nodeId, name, nodePath, source }: ChosenNode): ExplorerEntryData => {
  const blank = blankExplorerEntryData()
  const node = source?.node ?? { ...blank.node, node_id: nodeId, name, path: nodePath }
  return { ...blank, node: { ...node, name }, label: name }
}

// The nodes a person chose, in the Knowledge Graph's tree, the File Explorer's graph list or another window, in the order
// they were pressed: the one place the page keeps them, which every tree marks and the Content Viewer shows, each with
// its own lines and rules. A node shows once the graph answers its lines and the session its file, which says
// whether the lines render and holds their comments and links. A node no file's lines hold, such as a folder, shows the lines it covers in
// each file listed below it.
export class ChosenNodes {
  private readonly graph: GraphClientGenerated
  // The tree drawings of the edits the page sent and the graph has not answered yet, from any pane, drawn on the chosen
  // nodes (shown), in the order they were sent.
  private drawings: TreeDrawing[] = []
  // How the Node Editor sends an edit: through the page's one sending (PageSending), drawn at once on every pane of the
  // page, the chosen nodes included, and said Saving, Saved, with what the edit's answer said beside it, or why it was
  // not saved, in the Node Editor.
  readonly editorSending: SaidSending<ExplorerTrees>
  // How the Content Viewer sends an edit of a chosen node, through the same sending, said in the Content Viewer.
  readonly viewerSending: SaidSending<ExplorerTrees>

  // showViewer turns the Content Viewer on when it is off, so a node pressed always shows; showEditor turns the Node
  // Editor on, as Edit on a node does.
  constructor(
    private readonly page: FilesPage,
    private readonly showViewer: () => void,
    private readonly showEditor: () => void = () => undefined,
  ) {
    this.graph = new GraphClientGenerated(page.api)
    this.editorSending = page.edits.saidBy(() => this.store.change(() => ({})))
    this.viewerSending = page.edits.saidBy(() => this.store.change(() => ({})))
    page.edits.join(this.drawer)
  }

  // How the page draws an edit on the chosen nodes: at once, until the graph answers it; then the chosen nodes are read
  // again when the answer changed one of them (changedBy), once their pane has given the node as it is now (nodeChanged)
  // or let it go (nodeRemoved), and not for an edit of nodes none of them is (second judge of card 5257b958bc64, fault
  // 5). Saved is said as the edit answers, so a read again that is slow or fails never holds it back or turns it into a
  // failure: that read tells its own failure. Each read again, or answer that needs none, tells the page's sending how
  // many places the chosen nodes show (PageSending.read), so the page lets a place go once every pane has read it.
  private readonly drawer: EditDrawer<ExplorerTrees> = {
    drawn: (drawing): DrawnEdit<ExplorerTrees> => {
      this.drawings = [...this.drawings, drawing]
      this.store.change(() => ({}))
      const undrawn = () => {
        this.drawings = this.drawings.filter(each => each !== drawing)
        this.store.change(() => ({}))
      }
      return {
        answered: (_drawing, answer) => {
          undrawn()
          this.page.shownContent.ownEditAnswered(answer)
          const placesGiven = this.page.edits.places.given
          if (!this.changedBy(answer)) return this.shownThrough(placesGiven)
          this.readsOut += 1
          void this.readAgain()
            .catch((failure: unknown) => this.page.notices.fail(`The chosen nodes were not read again: ${reasonOf(failure)}`, 'Reading the chosen nodes again after an edit', { kind: 'file_display' }))
            .finally(() => {
              this.readsOut -= 1
              this.shownThrough(placesGiven)
            })
        },
        takenBack: undrawn,
      }
    },
  }

  // How many reads again after an edit are still out: while one is, the chosen nodes may show a place it is reading.
  private readsOut = 0

  // Whether answer, an edit's answer through graph.batch, changed a chosen node or the node the Node Editor edits: it
  // changed or made a node one of them is, or is under, or wrote a file one of them is written in, whose lines it may
  // have moved.
  private changedBy(answer: unknown): boolean {
    const batch = answer as Partial<BatchAnsweredData> | null
    if (!batch?.edits) return false
    const places = this.page.edits.places
    const touched = batch.edits.flatMap(edit => [...edit.made, ...edit.changed]).map(({ entry }) => entry.node)
    const written = batch.files_written ?? []
    const edited = this.edited?.node
    const shown = [...this.all.map(node => ({ nodeId: node.nodeId, path: node.nodePath, files: [node.path, node.source?.node.source?.file ?? ''] })), ...(edited ? [{ nodeId: edited.node_id, path: edited.path, files: [edited.source?.file ?? ''] }] : [])]
    return shown.some(({ nodeId, path, files }) => {
      const now = path && places.pathNow(path)
      return touched.some(each => each.node_id === nodeId || (!!now && !!each.path && (now === each.path || now.startsWith(`${each.path}/`)))) || written.some(each => files.some(file => !!file && (file === each || file.endsWith(`/${each}`))))
    })
  }

  // The chosen nodes show every place given by placesGiven where the graph names it, unless an edit is still drawn on
  // them or a read again is still out.
  private shownThrough(placesGiven: number): void {
    if (!this.drawings.length && !this.readsOut) this.page.edits.read(this.drawer, placesGiven)
  }

  // Whether an edit the page sent is still drawn, its answer not come yet.
  get isSaving(): boolean {
    return this.drawings.length > 0
  }

  get all(): ChosenNode[] {
    return this.page.state.nodes
  }

  // The chosen nodes as the Content Viewer shows them: each edit sent and not answered yet drawn on them, as the Node
  // Editor and the Knowledge Graph's tree draw it, so a node renamed shows its new name at once and a node removed goes.
  // Each is named by the path the page's record of places names it by now (NodePlaces), which every pane of the page names
  // a node by, so a node under one renamed shows its new path before the chosen nodes are read again.
  get shown(): ChosenNode[] {
    const places = this.page.edits.places
    const named = this.all.map(node => ({ ...node, nodePath: node.nodePath && places.pathNow(node.nodePath) }))
    if (!this.drawings.length) return named
    const drawn = this.drawings.reduce((trees, drawing) => drawing(trees), new ExplorerTrees(named.map(entryOfChosen)))
    return named.flatMap(node => {
      const now = drawn.nodeOf(node.nodeId)
      return now ? [{ ...node, name: now.name, nodePath: now.path }] : []
    })
  }

  get store(): FilesStore {
    return this.page.store
  }

  // The chosen nodes' ids, which every tree marks; while a node's whole file shows, that node's.
  get ids(): string[] {
    const { nodes, graph } = this.page.state
    return [...new Set((nodes.length ? nodes : graph.selected).map(node => node.nodeId))]
  }

  // What the page tells the project's other windows was chosen.
  get selection(): SyncedSelection {
    const files = this.all.flatMap(({ nodeId, source }) => (source?.node.source ? [{ path: source.node.source.file, start: source.node.source.start_line, end: source.node.source.end_line, nodeId }] : []))
    return { nodeIds: this.ids, files }
  }

  // The node chosen last in any pane of the page, which the Node Editor edits; none until one is chosen.
  get edited(): EditedNode | null {
    return this.page.state.edited
  }

  // Edit on a node in any pane: the Node Editor is turned on and edits it. In window, the pane the node was pressed in,
  // it is chosen too, as a press there chooses it; the Content Viewer's nodes are chosen already.
  async edit(pressed: PressedNode, window?: WindowSync): Promise<void> {
    if (window) await this.chooseIn(window, pressed)
    else this.chooseToEdit(pressed)
    this.showEditor()
  }

  // The node nodeId as an edit changed it, such as a rename, which gives it another name and id: the Node Editor edits it
  // as the graph answered it (GitHub #271: a second rename from the Node Editor named the old path), and the chosen and
  // pressed nodes take its new id and name, by which they are read and marked. Their paths stay as pressed or read: each
  // is named where it is now by the page's record of places (NodePlaces), the one record every pane names a node by.
  nodeChanged(nodeId: string, node: NodeData): void {
    const now = (place: PressedPlace): PressedPlace => (place.nodeId === nodeId ? { ...place, nodeId: node.node_id } : place)
    this.store.change(({ edited, nodes, pressed }) => ({
      edited: edited?.nodeId === nodeId ? { nodeId: node.node_id, name: node.name, node } : edited,
      nodes: nodes.map(each => (each.nodeId === nodeId ? { ...each, nodeId: node.node_id, name: node.name } : each)),
      pressed: Object.fromEntries(Object.entries(pressed).map(([window, places]) => [window, places.map(now)])),
    }))
  }

  // The node an edit removed, with every node under it: the Node Editor edits none of them, showing that none is
  // chosen, and no pane shows or marks them, a node still being read included, by the path it was pressed with (card
  // 7cb68d2b7fa1: a node removed with the tree's ✕ stayed in the Node Editor until another was chosen; card
  // d0bd7ea6b8b4: the nodes under it stayed marked). A node is under it when its path starts with the removed node's path,
  // each named where the page's record of places names it now, so a node under one renamed since it was pressed goes too.
  nodeRemoved(removed: Pick<NodeData, 'node_id' | 'path'>): void {
    const places = this.page.edits.places
    const gone = removed.path && places.pathNow(removed.path)
    const isGone = (nodeId: string, path = '') => nodeId === removed.node_id || (!!gone && !!path && places.pathNow(path).startsWith(`${gone}/`))
    this.store.change(({ edited, nodes, pressed }) => ({
      edited: edited && isGone(edited.nodeId, edited.node?.path) ? null : edited,
      nodes: nodes.filter(each => !isGone(each.nodeId, each.nodePath)),
      pressed: Object.fromEntries(Object.entries(pressed).map(([window, places]) => [window, places.filter(place => !isGone(place.nodeId, place.nodePath))])),
    }))
  }

  // The chosen nodes and the node the Node Editor edits as edits made elsewhere, such as a chat's, left them, the change
  // log naming each node an edit changed by its practice and path (graph-identity): a node renamed or moved, or under
  // one that was, is read where it stands now and takes the id and name the graph gives it there (nodeChanged), since its
  // old id names it as it was; a node removed, or under one that was, is let go, as an edit of the page's own that
  // removed it is (nodeRemoved). A node the graph no longer holds where the edits put it is let go too.
  async followed(changed: readonly NodeChanged[]): Promise<void> {
    const held = [...this.all.map(node => ({ nodeId: node.nodeId, practice: node.source?.node.practice ?? '', path: node.nodePath })), ...(this.edited?.node ? [{ nodeId: this.edited.nodeId, practice: this.edited.node.practice, path: this.edited.node.path }] : [])]
    const moved = new Map<string, { practice: string; path: string; was: string }>()
    for (const { nodeId, practice, path } of held) {
      if (!practice || !path || moved.has(nodeId)) continue
      const now = pathAfter(changed, practice, path)
      if (now === null) this.nodeRemoved({ node_id: nodeId, path })
      else if (now !== path) moved.set(nodeId, { practice, path: now, was: path })
    }
    await Promise.all([...moved].map(([nodeId, place]) => this.readMoved(nodeId, place)))
  }

  private async readMoved(nodeId: string, { practice, path, was }: { practice: string; path: string; was: string }): Promise<void> {
    try {
      const source = await this.graph.sourceAt(practice, path)
      if (source) return this.nodeChanged(nodeId, source.node)
      this.nodeRemoved({ node_id: nodeId, path: was })
    } catch (failure) {
      this.tell(nodeId, failure)
    }
  }

  // Chooses the node pressed, alone or, with also, after those already chosen, and shows it.
  async choose(pressed: PressedNode, also = false): Promise<void> {
    const kept = also ? this.all.filter(node => node.nodeId !== pressed.nodeId) : []
    const before = this.all.filter(node => node.nodeId === pressed.nodeId && node.source)
    // A node chosen already keeps its lines on show while they are read again.
    const parts = before.length ? before.map(node => ({ ...node, rules: pressed.rules, rule: pressed.rule ?? '' })) : [started(pressed)]
    this.page.showNodesOnly([...kept, ...parts])
    this.showViewer()
    await this.read(pressed.nodeId)
  }

  // Edit on a node of the File Explorer's graph list.
  async editHere(pressed: PressedNode): Promise<void> {
    await this.edit(pressed, this.page.sync)
  }

  // A node pressed in the File Explorer's graph list.
  async chooseHere(pressed: PressedNode, also = false): Promise<void> {
    await this.chooseIn(this.page.sync, pressed, also)
  }

  // A node pressed in the pane that joins the project's windows as window, alone or, with also, beside those pressed
  // there before. The Content Viewer shows it only while that pane drives it (WindowSync.drives: that pane's window is the
  // parent, not a child or off) and the Content Viewer is not off, and the Node Editor takes it unless it is off; otherwise the Content Viewer stays as it is and the pane alone marks the
  // node. The project's other windows hear of it either way, and their hub decides whether they follow.
  async chooseIn(window: WindowSync, pressed: PressedNode, also = false): Promise<void> {
    const before = also ? (this.page.state.pressed[window.id] ?? []).filter(place => place.nodeId !== pressed.nodeId) : []
    const places = [...before, placeOf(pressed)]
    const nodeIds = places.map(place => place.nodeId)
    this.store.change(({ pressed: inPanes }) => ({ pressed: { ...inPanes, [window.id]: places } }))
    if (!this.page.editorSync.isOff) this.chooseToEdit(pressed)
    if (!window.drives(window.id) || this.page.viewerSync.isOff) return window.selected({ nodeIds, files: [] })
    await this.choose(pressed, also)
    window.selected(this.selection)
  }

  // The nodes the pane that joins the project's windows as window marks: while it drives the Content Viewer, those the
  // Content Viewer shows, else those pressed in it.
  markedIn(window: WindowSync): string[] {
    return window.drives(window.id) ? this.ids : (this.page.state.pressed[window.id] ?? []).map(place => place.nodeId)
  }

  // The nodes the File Explorer's graph list marks.
  get markedHere(): string[] {
    return this.markedIn(this.page.sync)
  }

  // The nodes nodeIds marked in the pane that joins the project's windows as window, as a pane of this page it follows
  // selected them: the pane marks them while it does not drive, and chooses none, so it says nothing back and the
  // Content Viewer stays as the pane it follows left it.
  markIn(window: WindowSync, nodeIds: string[]): void {
    this.store.change(({ pressed }) => ({ pressed: { ...pressed, [window.id]: nodeIds.map(nodeId => ({ nodeId, nodePath: '' })) } }))
  }

  // The files that hold the nodes nodeIds, as the page lists them: each node's own file, as the graph answers its lines,
  // or, for a node of no lines of its own, such as a folder's, every file listed whose lines it covers. A node that does
  // not read is told and holds no file.
  async filesOf(nodeIds: string[]): Promise<string[]> {
    const held = await Promise.all(nodeIds.map(nodeId => this.filesHolding(nodeId)))
    return [...new Set(held.flat())]
  }

  private async filesHolding(nodeId: string): Promise<string[]> {
    try {
      const lines = (await this.graph.source(nodeId))?.node.source
      if (lines && lines.file !== '.') return [this.pathOf(lines.file)]
      return (await this.rangesOf(nodeId, this.page.graph.paths)).map(range => this.pathOf(range.path))
    } catch (failure) {
      this.page.notices.fail(`The file that holds a node the File Explorer follows did not read: ${reasonOf(failure)}`, `Finding the file of ${nodeId}, calling graph.source`, { kind: 'file_display' })
      return []
    }
  }

  // Follows another window: the nodes it chose are chosen here, unless they are chosen already.
  async follow(selection: SyncedSelection): Promise<void> {
    if (this.page.viewerSync.isOff || selection.nodeIds.join('\n') === this.ids.join('\n')) return
    this.page.showNodesOnly(selection.nodeIds.map(nodeId => started({ nodeId, name: '', rules: [] })))
    await Promise.all(selection.nodeIds.map(nodeId => this.read(nodeId)))
  }

  // Chooses the rule called slug on the node nodeId, whose broken places show and can be fixed.
  chooseRule(nodeId: string, slug: string): void {
    this.change(nodeId, node => ({ ...node, rule: slug }))
  }

  // Takes the rules of each chosen node as a tree read again holds them; a node the tree does not hold keeps its own.
  // A node that holds them already is left as it is, with no change told, since the page takes the rules again on every
  // change of the trees, a branch read into them included, and a change told for nothing would bring it back here.
  acceptRules(rulesOf: (nodeId: string) => RuleOnNodeData[] | null): void {
    for (const nodeId of this.ids) {
      const rules = rulesOf(nodeId)
      const held = this.all.find(node => node.nodeId === nodeId)
      if (rules && held && held.rules !== rules) this.change(nodeId, node => ({ ...node, rules }))
    }
  }

  // The whole file of a chosen node, with its lines in view.
  async openWholeFile({ nodeId, path, source }: ChosenNode): Promise<void> {
    const lines = source?.node.source
    if (lines) await this.page.showLines([{ nodeId, lines: { path, start_line: lines.start_line, end_line: lines.end_line, content: '', anchor: '' } }])
  }

  // Another file the node is written in, such as the story test of a scenario its markdown writes, with the node's lines
  // in view.
  async openOther({ nodeId, name }: ChosenNode, file: string): Promise<void> {
    try {
      const path = this.pathOf(file)
      const ranges = await this.rangesOf(nodeId, [path])
      if (ranges.length) return await this.page.showLines(ranges.map(lines => ({ nodeId, lines })))
      await this.page.open(path)
    } catch (failure) {
      this.page.notices.fail(`${file} did not open at ${name}: ${reasonOf(failure)}`, 'Opening another file of a node, calling session.graph_node_ranges', { kind: 'file_display' })
    }
  }

  // Collapses a node's part to its name or opens it again, reading its file when it was not read yet.
  togglePart(node: ChosenNode): void {
    this.page.openFiles.toggle(partKeyOf(node))
    if (!node.file && node.path) void this.readFile(node.path)
  }

  // The other files the node is written in, one for each format beside the one shown.
  othersOf({ source }: ChosenNode): string[] {
    return (source?.files ?? []).filter(file => file !== source?.node.source?.file)
  }

  // A file as the page lists it, named from the project: the graph names it from its practice's folder, such as
  // .context/story-map.md for a session working in review. A file the page does not list keeps the graph's name.
  pathOf(file: string): string {
    const { entries, workpathFiles, everyFile } = this.page.state
    const listed = [...new Set([...entries, ...(workpathFiles ?? []), ...(everyFile ?? [])].map(entry => entry.path))]
    if (listed.includes(file)) return file
    const under = listed.filter(path => path.endsWith(`/${file}`))
    return under.length === 1 ? under[0]! : file
  }

  // The chosen nodes read again, as when the person comes back to the page, a comment on one was kept, or the change log
  // names one of them.
  async readAgain(): Promise<void> {
    await Promise.all(this.ids.map(nodeId => this.read(nodeId)))
  }

  // Fix this one on a rule a chosen node breaks: the fix Python writes from the node and the rule goes to the chat chosen
  // for messages, into its prompt or straight to it, as Send directly says (FixSending.send).
  readonly fixOne: FixOne = async ({ rule, nodeId }) => {
    const { notices, fixSending } = this.page
    const context = `Fix this one, on ${rule} in the Content Viewer`
    try {
      const prompt = await this.graph.correctionPrompt(nodeId, rule)
      if (!prompt) {
        notices.fail(`The graph holds no fix for ${rule} on this node: load the graph again if it should.`, context)
        return NOT_SENT
      }
      await fixSending.send(prompt)
      return SENT_TO_CHAT
    } catch (failure) {
      notices.fail(`The fix for ${rule} was not sent: ${reasonOf(failure)}`, context)
      return NOT_SENT
    }
  }

  // The node pressed becomes the one the Node Editor edits. A pane that handed over no more than its id leaves the node
  // to be read from the graph.
  private chooseToEdit({ nodeId, name, node }: PressedNode): void {
    this.store.change(() => ({ edited: { nodeId, name, node: node ?? null } }))
    if (!node) void this.readToEdit(nodeId)
  }

  private async readToEdit(nodeId: string): Promise<void> {
    try {
      const source = await this.graph.source(nodeId)
      const node = source?.node
      if (node && this.edited?.nodeId === nodeId) this.store.change(() => ({ edited: { nodeId, name: node.name, node } }))
    } catch (failure) {
      this.page.notices.fail(`The node to edit did not read: ${reasonOf(failure)}`, `Reading ${nodeId} for the Node Editor, calling graph.source`, { kind: 'file_display' })
    }
  }

  // Reads the lines of the node nodeId from the graph, then its file's comments and links.
  private async read(nodeId: string): Promise<void> {
    try {
      const source = await this.graph.source(nodeId)
      if (!source?.text || !source.node.source) return await this.readBelow(nodeId)
      const path = this.pathOf(source.node.source.file)
      this.change(nodeId, node => ({ ...node, name: source.node.name, path, nodePath: source.node.path || node.nodePath, source, note: '' }))
      await this.readFile(path)
    } catch (failure) {
      this.tell(nodeId, failure)
    }
  }

  // The lines a node of no lines of its own covers, in each file listed: one part for each file, in the node's place.
  private async readBelow(nodeId: string): Promise<void> {
    const ranges = await this.rangesOf(nodeId, this.page.graph.paths)
    if (!ranges.length) return this.change(nodeId, node => (node.source ? node : { ...node, note: NO_SOURCE }))
    const closed = ranges.slice(OPEN_PARTS).map(range => range.path)
    this.page.store.change(({ nodes, collapsedFiles }) => {
      const at = nodes.findIndex(node => node.nodeId === nodeId)
      const node = nodes[at]
      if (!node) return {}
      const shown = nodes.filter(each => each.nodeId === nodeId)
      const parts = ranges.map(range => ({ ...node, path: range.path, source: sourceOfRange(node, range), file: shown.find(each => each.path === range.path)?.file ?? null, note: '' }))
      // Read again, the parts stay open or collapsed as the person left them.
      const isFirstRead = !shown.some(each => each.source)
      const collapsed = isFirstRead ? parts.filter(part => closed.includes(part.path)).map(partKeyOf) : []
      return { collapsedFiles: [...new Set([...collapsedFiles, ...collapsed])], nodes: [...nodes.slice(0, at), ...parts, ...nodes.slice(at).filter(each => each.nodeId !== nodeId)] }
    })
    await Promise.all(this.all.filter(node => node.nodeId === nodeId && !this.page.openFiles.isCollapsed(partKeyOf(node))).map(node => this.readFile(node.path)))
  }

  private async rangesOf(nodeId: string, paths: string[]): Promise<RangeData[]> {
    if (!paths.length) return []
    return listAnswered<RangeData>('session.graph_node_ranges', await this.page.session.graphNodeRanges(nodeId, paths))
  }

  // The file at path as the session answers it without the graph, for its comments, the chat's changes and its links.
  // A file that does not read leaves the node's lines on show.
  private async readFile(path: string): Promise<void> {
    const file = await this.page.callouts.source(path).catch(failure => {
      // Until the page has listed the session's files it may not know the file by its own name; it is read again then.
      if (this.page.state.workpathFiles === null) return null
      this.page.notices.fail(`The comments and links of ${path} did not read: ${reasonOf(failure)}`, 'Showing a node in the Content Viewer, calling session.file', { kind: 'file_display' })
      return null
    })
    if (!file) return this.ofFile(path, node => ({ ...node, isReadingFile: false }))
    this.ofFile(path, node => ({ ...node, file, isReadingFile: false }))
    // What the callouts on its lines open in turn, read beside it as a whole file's is.
    void this.page.members.read(path)
  }

  private ofFile(path: string, change: (node: ChosenNode) => ChosenNode): void {
    this.page.store.change(({ nodes }) => ({ nodes: nodes.map(node => (node.path === path ? change(node) : node)) }))
  }

  private tell(nodeId: string, failure: unknown): void {
    this.change(nodeId, node => ({ ...node, note: `${node.name || 'The node'} did not open: ${reasonOf(failure)}` }))
    this.page.notices.fail(`A chosen node did not open: ${reasonOf(failure)}`, `Showing ${nodeId} in the Content Viewer`, { kind: 'file_display' })
  }

  // A node no longer chosen when its answer arrives changes nothing.
  private change(nodeId: string, change: (node: ChosenNode) => ChosenNode): void {
    if (!this.all.some(node => node.nodeId === nodeId)) return
    this.page.store.change(({ nodes }) => ({ nodes: nodes.map(node => (node.nodeId === nodeId ? change(node) : node)) }))
  }
}

// What a tree marks, drawn again whenever it changes: the chosen nodes' ids, and the rule pressed on the last.
export function useChosenNodes(nodes: ChosenNodes, window: WindowSync): { ids: string[]; rule: string } {
  useSyncExternalStore(nodes.store.subscribe, () => nodes.store.state)
  return { ids: nodes.markedIn(window), rule: nodes.all.at(-1)?.rule ?? '' }
}
