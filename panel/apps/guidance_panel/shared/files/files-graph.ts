import { CddCallRefused, type BatchEdit, type CddApi } from '@cdd/cdd-shared'
import type { EditSending, PageSending, SaidSending, Saving } from '@cdd/harness/graph/drawn-edits'
import { SessionGraphReads } from '@cdd/harness/graph/session-graph-reads'
import { NodeTree } from '@cdd/harness/graph/node-tree'
import { OpenNodesShown, type OpenNodesShared } from '@cdd/harness/graph/open-nodes'
import type { TreePane, TreeShared, TreeSide } from '@cdd/harness/graph/tree-panes'
import type { TreeReadWith } from '@cdd/harness/graph/tree-reading'
import type { TreeReadStatus } from '@cdd/harness/graph/tree-read-shown'
import { TreeReadsShown, treesWantedWith } from '@cdd/harness/graph/tree-read-shown'
import { pressedOf } from '@cdd/harness/graph/chosen-nodes'
import type { GraphChangesFollowed } from '@cdd/harness/graph/graph-changes-followed'
import { GraphClientGenerated, type BatchAnsweredData } from '../../../../../harness/graph/web/generated/graph'
import type { FixSendingClientGenerated } from '../../../../../space/session/web/generated/fix-sending'
import { NOT_SENT, SENT_TO_CHAT, type FixOutcome } from '../source/violation-prompt'
import type { RuleOnNodeData } from '../../../../../harness/graph/web/generated/graph'
import type { ChangedNodeData, ExplorerEntryData, RangeData, SessionClientGenerated } from '../../../../../space/session/web/generated/session'
import { ChosenRules } from '@cdd/harness/graph/node-rules'

import type { FileBar } from './file-bar'
import type { FilesNotices } from './files-notices'
import { ExplorerTrees, TreesKept } from '@cdd/harness/graph/explorer-trees'
import type { ChosenInPanes } from './chosen-nodes'
import type { FilesStore, SelectedNode } from './files-state'
import type { SourceCallout } from '../source/source-callouts'
import { reasonOf } from '@cdd/cdd-page-failures'

// Which Fix was pressed in the graph view: Fix all names neither, Fix rule the rule, Fix this one the rule and its node.
export type GraphFix = { rule?: string; nodeId?: string }


// The page the session keeps the File Explorer's open nodes for (OpenNodes, harness/graph/open_nodes.py).
const FILE_EXPLORER_PAGE = 'file-explorer'

// The graph view of the Files app's file bar: the session's graph holding only the nodes of the files the bar lists, so
// it is filtered as the file list is. It joins the page's tree saying what it wants the trees read with and whether it
// shows (NodeTree.sharedBy): while every file shows and it wants what the Knowledge Graph wants but for node types, one
// read of the page's tree serves both, each keeping to its own types; else it reads a tree of its own, and the base reads
// them when it decides, showing the cdd server's progress while it reads. It shows the trees through the edits of the
// tree it shows (DrawnEdits, as the Knowledge Graph's trees): each read lands on them, each branch a person
// opens is read into them, and an edit, such as a node removed, is drawn on them at once and said Saving, Saved or Not
// saved. A node selected here is the page's chosen node (ChosenNodes), alone or beside those already chosen. Fix this one, Fix rule and Fix all send the fix Python writes for what the view shows to
// the chat chosen for messages. Everything it shows is the session's answer, held in the store.
export class FilesGraph {
  // The patterns the panel has on, which the session lays over its graph, set as the page draws them, so the list wants
  // them at the same check as the Knowledge Graph does.
  private patterns = ''
  // The trees the list shows, kept by the base to the practices the panel has on (TreesKept), as the Knowledge Graph's
  // are: a practice turned off leaves the list from the trees held, with no read.
  private readonly kept = new TreesKept()
  // The list's own tree, which it shows while what it wants differs from what the Knowledge Graph's tree wants beside node
  // types, such as while not every file shows, whose filter names formats and files the list does not (NodeTree.sharedBy);
  // it is read the one way every app reads its trees: whole when the list's files or patterns change, a branch when
  // opened, only the entries an edit of the graph changed after it, nothing while the list is hidden.
  private readonly own: NodeTree<ChangedNodeData>
  // The list joined to the page's tree, while the page follows: which tree it shows now.
  private shared: TreeShared<ChangedNodeData> | null = null
  // The files the bar listed when the trees were last shown, as one text.
  private pathsShown = ''
  // What the list says of the edits it sends through the page's tree while it shows it: Saving, Saved or why not, said in
  // the list alone, since the person looks where they made the edit (PageSending.saidBy).
  private readonly said: SaidSending<ExplorerTrees>
  // The entries the list shows open, kept by the session for the File Explorer's page, apart from the Knowledge Graph's.
  readonly openNodes: OpenNodesShown
  // Where the session's nodes are, read through the base: the lines a fold-out's node is at.
  private readonly graphReads: SessionGraphReads<RangeData, unknown, unknown>
  // The list's whole reads of the trees as it shows them: reading while the page's tree it shares is out, then what each
  // said in a toast, or its failure (TreeReadsShown).
  private readonly reads: TreeReadsShown

  constructor(
    private readonly store: FilesStore,
    private readonly session: SessionClientGenerated,
    private readonly api: CddApi,
    private readonly fileBar: FileBar,
    private readonly notices: FilesNotices,
    private readonly nodes: () => ChosenInPanes,
    private readonly showLines: (selected: SelectedNode[]) => Promise<void>,
    private readonly fixSending: FixSendingClientGenerated,
    page: PageSending<ExplorerTrees>,
    changes: GraphChangesFollowed<ChangedNodeData>,
    // The page's tree (FilesPage.tree), which the Knowledge Graph's pane joins and the list shares while one read serves both.
    private readonly pageTree: NodeTree<ChangedNodeData>,
    // The File Explorer's window, which hands the entries the list opens and closes to the windows synced with it.
    sharing: () => OpenNodesShared,
  ) {
    const failed = (reason: string, doing: string) => this.notices.fail(`The Files app did not read the session's graph: ${reason}`, doing, { kind: 'graph_view' })
    this.own = NodeTree.fromPage<ChangedNodeData>(page, changes, () => this.session, failed, 'the Files app graph view')
    this.own.progressFrom(this.api, ({ isReading, log }) => this.store.change(({ graph }) => ({ graph: { ...graph, isReading, log } })))
    this.said = page.saidBy(saving => this.store.change(({ graph }) => ({ graph: { ...graph, saving } })))
    this.graphReads = new SessionGraphReads(() => this.session)
    this.openNodes = new OpenNodesShown(FILE_EXPLORER_PAGE, () => this.tree, () => this.session, failed, undefined, sharing)
    this.reads = new TreeReadsShown(this.readStatus(), () => ({ isChosen: false }))
  }

  // The tree the list shows now: the page's while it shares it, else its own.
  get tree(): NodeTree<ChangedNodeData> {
    return this.shared?.tree ?? this.own
  }

  // How the list's node views send their edits: through the tree it shows, drawn at once on every pane of the page, and
  // said Saving and Saved in the list.
  get sending(): EditSending<ExplorerTrees> {
    return this.shared?.side === 'page' ? this.said : this.own.drawn
  }

  // The files the graph is read for: those the bar lists that are there to read.
  get paths(): string[] {
    return this.fileBar.entries.filter(entry => entry.exists).map(entry => entry.path)
  }

  // Whether the page is still reading which files it lists, so the graph of them cannot be read yet.
  get isListingFiles(): boolean {
    return this.store.state.isListing || this.fileBar.isReadingEveryFile
  }

  // What the trees are wanted read for: the patterns the session's answer depends on, so a change of them reads them
  // again; none while the bar lists no file, when the list shows no tree. The trees are read whole and kept to the files
  // listed in the page (showTrees).
  private get wanted(): TreeReadWith | null {
    return this.paths.length ? treesWantedWith({ patterns: this.patterns }) : null
  }

  // The page changed the session's areas, which the session narrows its graph's trees to: the trees of both the list's
  // tree and the page's are read again at once while shown, else when next shown.
  areasChanged(): void {
    this.own.answerChanged()
    this.pageTree.answerChanged()
  }

  // Joins the page's tree as a pane that may share it (NodeTree.sharedBy), and says the base each change of the page,
  // which may change what the list wants or whether it shows; the list's own tree follows the graph's changes while
  // joined. Answers what stops both.
  follow(): () => void {
    const shared = this.pageTree.sharedBy(this.pane(), this.own, side => this.showSide(side))
    this.shared = shared
    const checked = () => {
      shared.wantChecked()
      this.filesChecked()
    }
    checked()
    const unsubscribe = this.store.subscribe(checked)
    return () => {
      unsubscribe()
      shared.leave()
      this.shared = null
    }
  }

  // The list as a pane of a tree: what it wants, whether the bar shows it, what it does with a whole read, and what it
  // shows of the trees, with what it says of its own edits while the trees are the page's.
  private pane(): TreePane {
    return {
      wanted: () => this.wanted,
      isShown: () => this.store.state.fileBar.view === 'graph',
      openNodes: this.openNodes,
      readsWhole: reading => this.reads.shown(reading),
      shows: (trees, saving) => this.showTrees(trees, this.shared?.side === 'page' ? this.said.saving : saving),
    }
  }

  // Shows the trees kept to the files the bar lists, as the File Explorer lists them, and none while it lists none; the
  // files listed when they were shown are kept, so a change of the list shows them again with no read (filesChecked).
  private showTrees(trees: ExplorerTrees, saving: Saving): void {
    const paths = this.paths
    this.pathsShown = paths.join('\n')
    this.store.change(({ graph }) => ({ graph: { ...graph, trees: this.kept.of(trees, paths.length ? { written_in: paths } : null).entries, saving } }))
  }

  // Shows the trees held again once the files the bar lists changed since they were shown, kept to the new list.
  private filesChecked(): void {
    if (this.store.state.graph.trees === null || this.paths.join('\n') === this.pathsShown) return
    this.showTrees(this.tree.trees, this.store.state.graph.saving)
  }

  // The list moved to the tree it shows now: the trees that tree holds show at once.
  private showSide(side: TreeSide): void {
    if (side === 'page') return this.showTrees(this.pageTree.trees, this.said.saving)
    this.showTrees(this.own.trees, this.own.drawn.saving)
  }

  // Says the base the list's want may have changed, such as the patterns set as the page drew them.
  checked(): void {
    this.shared?.wantChecked()
  }

  // Reads the trees whole for what the list wants, as the base decides or the Person asks: a read that fails, or answers
  // anything other than what the tool returns, goes to the page's failures, told on the guidance panel's error icon and to
  // the chat, and leaves no trees, in the edits as on the page, so an edit sent after it is drawn on no trees, never on
  // those read before.
  async read(): Promise<void> {
    await this.reads.shown(this.tree.readWanted())
  }

  // How the list shows a whole read of the trees: while it shares the page's tree, it says it reads until the read lands
  // (its own tree says so itself, from the cdd server's progress); what the read said comes in a toast; a failure goes to
  // the page's failures and, on its own tree, leaves no trees, while one on the page's leaves the trees the Knowledge
  // Graph shows as they were.
  private readStatus(): TreeReadStatus {
    const isShared = () => this.shared?.side === 'page'
    const reading = (isReading: boolean) => this.store.change(({ graph }) => ({ graph: { ...graph, isReading, ...(isReading ? { log: [] } : {}) } }))
    return {
      begin: () => {
        if (isShared()) reading(true)
      },
      say: said => {
        if (said) this.notices.toast(said)
      },
      failed: failure => {
        if (!isShared()) this.own.readNothing()
        this.notices.fail(`The Files app did not read the session's graph: ${reasonOf(failure)}`, 'Showing the graph view', { kind: 'graph_view' })
      },
      end: () => {
        if (isShared()) reading(false)
      },
    }
  }

  // The patterns laid over the session's graph, set as the page draws them, so the Knowledge Graph's want and the list's
  // name the same patterns at the same check; the page then checks the list (checked).
  patternsShown(patterns: string): void {
    this.patterns = patterns
  }

  // The practices the guidance panel has on, as the one text it keeps them as, set as the page draws them and kept by the
  // base (TreesKept.practicesShown): a change shows the trees the list holds kept to them at once, with no read. Before
  // the first read the list shows no trees, not an empty graph.
  practicesShown(practicesOn: string | null): void {
    if (this.kept.practicesShown(practicesOn) && this.store.state.graph.trees !== null) this.showTrees(this.tree.trees, this.store.state.graph.saving)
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

  // Go to file on a fold-out: the lines the base names for it (SessionGraphReads.linesOf) open, as selecting its node at
  // its home in the tree opens it.
  async goToFile(foldOut: SourceCallout): Promise<void> {
    try {
      const ranges = await this.graphReads.linesOf(foldOut, this.paths)
      if (ranges.length) await this.showLines(ranges.map(lines => ({ nodeId: foldOut.id, lines })))
    } catch (failure) {
      this.notices.fail(`The Files app did not open the file of ${foldOut.title}: ${reasonOf(failure)}`, 'Go to file on a fold-out', { kind: 'file_display' })
    }
  }

  // The rules the node nodeId is judged by, as the trees read hold it; none for a node they do not hold.
  rulesHeld(nodeId: string): RuleOnNodeData[] | null {
    return new ExplorerTrees(this.store.state.graph.trees ?? []).rulesHeldBy(nodeId)
  }

  // The rules the graph list and the Knowledge Graph's tree show, as the guidance panel chose them (ChosenRules).
  get rules(): ChosenRules {
    return new ChosenRules(this.store.state.guidance)
  }

  isOpen(entry: ExplorerEntryData): boolean {
    return this.openNodes.isOpen(entry.node.node_id)
  }

  isSelected(entry: ExplorerEntryData): boolean {
    return this.nodes().markedHere.includes(entry.node.node_id)
  }

  // Opens or closes an entry, reading the entries its answer left out the first time it opens (OpenNodesShown).
  toggle(entry: ExplorerEntryData): Promise<void> {
    return this.openNodes.toggle(entry.node.node_id)
  }

  // Chooses the node, alone or, with also, beside those already chosen. A node shown under a relationship group, such as
  // the operation a step invokes, is that node: its own lines show, never those of the node the group sits under.
  async select(entry: ExplorerEntryData, also: boolean = false): Promise<void> {
    await this.nodes().chooseHere(pressedOf(entry.node, entry.rules), also)
  }

  // Edit on the node: it is chosen, and the Node Editor is turned on to edit it.
  async edit(entry: ExplorerEntryData): Promise<void> {
    await this.nodes().editHere(pressedOf(entry.node, entry.rules))
  }

  // Chooses the node with a rule entry carries, whose broken places show on the node's lines.
  async selectRule(entry: ExplorerEntryData, rule: RuleOnNodeData): Promise<void> {
    await this.nodes().chooseHere(pressedOf(entry.node, entry.rules, rule.slug))
  }

  // Fix this one, Fix rule or Fix all: the fix Python writes for the broken rules the view shows, as the trees were read
  // for the files listed and the node filter, goes to the chat chosen for messages: into its prompt for the person to
  // review and send, or straight to it, as Send directly says (FixSending.send). No chat chosen, a view that no longer
  // shows the rule broken, or a chat that does not take it, says why in a toast.
  async fix({ rule = '', nodeId = '' }: GraphFix = {}): Promise<FixOutcome> {
    const context = 'A Fix in the Files app graph view'
    try {
      const prompt = await this.graphReads.fixPrompt(this.paths, rule, nodeId)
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
