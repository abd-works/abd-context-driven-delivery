/**
 * Edit Node In Practice Explorer, the scenarios of a node's name renamed where it is shown (card b51c78229dde; the person,
 * 2026-12-17: "double click a node name --> edit box for node, esc cancel, enter saves default for all nodes"): the
 * Knowledge Graph Explorer, the File Explorer's graph and the Content Viewer each draw the epic Sell Books, and a
 * double-click on its name opens the one edit box every pane shares (NodeNameView), which renames the node through its
 * generated edits, sent through the pane's sending. Run by the guidance panel app's vitest, which this file's imports
 * reach through the app's aliases.
 *
 * Mockup: KnowledgeGraphView.dc.html (the name 'Select; double-click to rename', the 'New name' box, Enter saves,
 * Escape cancels).
 *
 * Story: Edit Node In Practice Explorer (.context/story-map.md, Edit Nodes In Practice Windows).
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useMemo, useState, type ReactNode } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type { BatchEdit, CddApi } from '@cdd/cdd-shared'
import { DrawnEdits, PageSending, type Saving } from '@cdd/harness/graph/drawn-edits'
import type { ExplorerEntryData, NodeData } from '../../../../harness/graph/web/generated/graph'
import { SavingView } from '@cdd/harness/graph/node-edits-views'

import { ChosenNodesView } from '../../../../panel/apps/content_viewer/chosen-nodes-view'
import { FilesGraphView } from '../../../../panel/apps/file_explorer/files-graph-view'
import { GraphView } from '../../../../panel/apps/knowledge_graph/graph/GraphView'
import { NODE_VIEWS } from '../../../../panel/apps/knowledge_graph/graph/practice-node-views'
import { PagelessGraphView } from '../../../../panel/apps/knowledge_graph/graph/graph-view-fixtures'
import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { ExplorerTrees } from '@cdd/harness/graph/explorer-trees'
import type { ChangedNodeData, GraphChangesData, SessionClientGenerated } from '../../../../space/session/web/generated/session'
import { useExplorerFilter } from '../../../../panel/apps/knowledge_graph/explorer/explorer-filter'
import { GraphChangesFollowed } from '@cdd/harness/graph/graph-changes-followed'
import { NodeTree } from '@cdd/harness/graph/node-tree'
import { useLoadStatus } from '../../../../panel/apps/knowledge_graph/explorer/load-status'
import { failures } from '../../../../panel/apps/guidance_panel/shared/page-failures'

const STORY_MAP = '.context/story-map.md'

const epic = (name: string, path: string): NodeData =>
  ({ node_id: `stories:Epic:.context:${name}`, name, type: 'Epic', type_label: 'Epic', practice: 'stories', path, file_named_by_tools: STORY_MAP, source: { file: STORY_MAP, start_line: 3, end_line: 3 } }) as NodeData

const SELL_BOOKS = epic('Sell Books', 'sell-books')
const SELL_BOOKS_ONLINE = epic('Sell Books Online', 'sell-books-online')

const story = (name: string, path: string): NodeData =>
  ({ node_id: `stories:Story:.context:${name}`, name, type: 'Story', type_label: 'Story', practice: 'stories', path, file_named_by_tools: STORY_MAP, source: { file: STORY_MAP, start_line: 5, end_line: 5 } }) as NodeData

const ADD_BOOK_TO_CART = story('Add Book To Cart', 'sell-books/add-book-to-cart')
const GIFT_WRAP_A_BOOK = story('Gift Wrap A Book', 'sell-books/gift-wrap-a-book')

const entryOf = (node: NodeData): ExplorerEntryData =>
  ({ node, label: node.name, children: [], creations: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: 0, files: [node.file_named_by_tools], format_groups: [], below: null }) as unknown as ExplorerEntryData

// The cdd server as the panes reach it: graph.batch held until answered, answering each epic.rename with the epic under
// its new name, or with refusal when one is set; graph.source answering Sell Books, as the Content Viewer reads a node
// it is handed; every other call nothing.
class StoryMapServer implements CddApi {
  readonly batches: BatchEdit[][] = []
  refusal = ''
  private answer: () => void = () => undefined

  answered(): void {
    this.answer()
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path === '/graph/batch') return (await this.batched(body.edits as BatchEdit[])) as Result
    if (path.endsWith('/graph-source')) return { node: SELL_BOOKS, owner: '', files: [STORY_MAP], text: '## Sell Books', members: [], heading_folds: [], reaches: [] } as Result
    return null
  }

  private async batched(edits: BatchEdit[]): Promise<unknown> {
    this.batches.push(edits)
    await new Promise<void>((done) => (this.answer = done))
    const tool = edits[0].tool
    if (this.refusal) return { failed: true, edits: [{ tool, position: 0, failure: `NodeNameRefused: ${this.refusal}`, refusal: this.refusal, told: {} }] }
    return { failed: false, edits: [{ tool, position: 1, failure: '', refusal: '', told: {}, made: [], changed: [{ under: '', after: '', entry: entryOf(SELL_BOOKS_ONLINE) }] }] }
  }
}

// The Knowledge Graph Explorer as its pane draws it: Saving, Saved or Not saved over the tree, and each edit drawn on the
// tree at once (DrawnEdits).
function KnowledgeGraphExplorer({ api, nodes = [SELL_BOOKS] }: { api: CddApi; nodes?: NodeData[] }) {
  const [shown, setShown] = useState<{ trees: ExplorerTrees; saving: Saving }>({ trees: new ExplorerTrees(nodes.map(entryOf)), saving: { state: 'idle' } })
  const sending = useMemo(() => new DrawnEdits(shown.trees, (trees, saving) => setShown({ trees, saving })), [])
  return (
    <section aria-label="Knowledge Graph Explorer">
      <SavingView saving={shown.saving} />
      <PagelessGraphView trees={shown.trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} editing={{ views: NODE_VIEWS, api, sending }} />
    </section>
  )
}

// Each pane drawn showing Sell Books on a page of its own.
const PANES: Record<string, (server: StoryMapServer) => Promise<ReactNode>> = {
  'Knowledge Graph Explorer': async (server) => <KnowledgeGraphExplorer api={server} />,
  'File Explorer': async (server) => {
    const page = new FilesPage(server, linkTo('bookshop'), () => undefined, vi.fn())
    // The bar lists the story map, which holds Sell Books: a list of no file shows no node.
    page.store.change(() => ({ isListing: false, entries: [{ path: STORY_MAP, exists: true, is_changed: false, link: '', format: '', fidelities: [] } as never] }))
    // The graph list shown, as a started page shows it: it joins the tree it shows (FilesGraph.follow).
    page.fileBar.show('graph')
    page.graph.follow()
    page.graph.tree.drawn.read(new ExplorerTrees([entryOf(SELL_BOOKS)]), page.graph.tree.drawn.reading())
    return <section aria-label="File Explorer"><FilesGraphView page={page} /></section>
  },
  'Content Viewer': async (server) => {
    const page = new FilesPage(server, linkTo('bookshop'), () => undefined, vi.fn())
    await page.nodes.chooseHere({ nodeId: SELL_BOOKS.node_id, name: SELL_BOOKS.name, rules: [], node: SELL_BOOKS })
    return <section aria-label="Content Viewer"><ChosenNodesView page={page} /></section>
  },
}

const paneOf = (pane: string) => screen.getByRole('region', { name: pane })
const nameBox = (pane: string) => within(paneOf(pane)).queryByRole('textbox', { name: 'New name' }) as HTMLInputElement | null
const typed = async (pane: string, name: string, key: string) => {
  const box = nameBox(pane) as HTMLInputElement
  fireEvent.change(box, { target: { value: name } })
  await act(async () => fireEvent.keyDown(box, { key }))
}
const renamesSent = (server: StoryMapServer) => server.batches.flat().filter((edit) => edit.tool.endsWith('.rename')).map((edit) => edit.arguments)

describe('Edit Node In Practice Explorer', () => {
  describe.each(['Knowledge Graph Explorer', 'File Explorer', 'Content Viewer'])("A node's name double-clicked in a pane is renamed there: %s", (pane) => {
    const server = new StoryMapServer()
    afterAll(cleanup)

    it(`Given the ${pane} shows the epic Sell Books`, async () => {
      render(await PANES[pane](server))
      expect(await within(paneOf(pane)).findAllByText('Sell Books')).not.toHaveLength(0)
    })

    it(`When the Person double-clicks the name Sell Books in the ${pane}`, async () => {
      await act(async () => fireEvent.doubleClick(within(paneOf(pane)).getAllByText('Sell Books')[0]))
    })

    it(`Then an edit box holding Sell Books takes the name's place in the ${pane}`, () => {
      expect(nameBox(pane)?.value).toBe('Sell Books')
    })

    it('When the Person types Sell Books Online in it and presses Enter', async () => {
      await typed(pane, 'Sell Books Online', 'Enter')
    })

    it(`Then the ${pane} shows Sell Books Online at once, saying Saving until the graph answers and Saved once it has`, async () => {
      expect([await within(paneOf(pane)).findAllByText('Sell Books Online').then((found) => found.length > 0), nameBox(pane), within(paneOf(pane)).getByTestId('edit-saving').textContent]).toEqual([true, null, 'Saving…'])
      await act(async () => server.answered())
      await waitFor(() => expect(within(paneOf(pane)).getByTestId('edit-saving').textContent).toBe('Saved'))
    })

    it('And the story map holds Sell Books Online in place of Sell Books', () => {
      expect(renamesSent(server)).toEqual([{ file: STORY_MAP, read_path: 'sell-books', name: 'Sell Books Online' }])
    })
  })

  describe("Escape in a name's edit box leaves the name as it was", () => {
    const server = new StoryMapServer()
    afterAll(cleanup)

    it('Given the Knowledge Graph Explorer shows the epic Sell Books with an edit box open on its name', async () => {
      render(await PANES['Knowledge Graph Explorer'](server))
      await act(async () => fireEvent.doubleClick(within(paneOf('Knowledge Graph Explorer')).getByText('Sell Books')))
      expect(nameBox('Knowledge Graph Explorer')?.value).toBe('Sell Books')
    })

    it('When the Person types Sell Books Online in it and presses Escape', async () => {
      await typed('Knowledge Graph Explorer', 'Sell Books Online', 'Escape')
    })

    it('Then the Knowledge Graph Explorer shows the name Sell Books again, with no edit box', () => {
      expect([within(paneOf('Knowledge Graph Explorer')).queryByText('Sell Books') !== null, nameBox('Knowledge Graph Explorer')]).toEqual([true, null])
    })

    it('And no rename reaches the graph, so the story map still holds Sell Books', () => {
      expect(renamesSent(server)).toEqual([])
    })
  })

  describe("A rename made in a name's edit box that the graph refuses says why beside the name", () => {
    const server = new StoryMapServer()
    const REFUSAL = 'Another story on the map is called Add Book To Cart'
    beforeAll(() => {
      server.refusal = REFUSAL
    })
    afterAll(cleanup)

    it('Given the story map holds the stories Add Book To Cart and Gift Wrap A Book, and the Knowledge Graph Explorer shows an edit box open on the name Gift Wrap A Book', async () => {
      render(<KnowledgeGraphExplorer api={server} nodes={[ADD_BOOK_TO_CART, GIFT_WRAP_A_BOOK]} />)
      await act(async () => fireEvent.doubleClick(within(paneOf('Knowledge Graph Explorer')).getByText('Gift Wrap A Book')))
      expect(nameBox('Knowledge Graph Explorer')?.value).toBe('Gift Wrap A Book')
    })

    it('When the Person types Add Book To Cart in it and presses Enter', async () => {
      await typed('Knowledge Graph Explorer', 'Add Book To Cart', 'Enter')
      await act(async () => server.answered())
    })

    it('Then the Knowledge Graph Explorer shows Gift Wrap A Book again and says beside it that the rename is refused because another story on the map is called Add Book To Cart', async () => {
      const kg = paneOf('Knowledge Graph Explorer')
      await waitFor(() => expect((within(kg).getByText('Gift Wrap A Book').closest('.tree-row') as HTMLElement).textContent).toContain(REFUSAL))
    })

    it('And the story map keeps Gift Wrap A Book', () => {
      expect([renamesSent(server), within(paneOf('Knowledge Graph Explorer')).getAllByText(/^(Add Book To Cart|Gift Wrap A Book)$/).map((name) => name.textContent)]).toEqual([[{ file: STORY_MAP, read_path: 'sell-books/gift-wrap-a-book', name: 'Add Book To Cart' }], ['Add Book To Cart', 'Gift Wrap A Book']])
    })
  })
})

// The scenarios of an open Knowledge Graph following the edits chats make (card ad6c6621f2ec, and card 2dc248f02571
// from its review): the Knowledge Graph Explorer as KnowledgeGraphPane wires it, its trees read through the page's
// ExplorerFilter and kept current by the one call held open on the session's change log (GraphChangesFollowed), against
// a session that answers from a story map the test changes as a chat's node tool would. It proves the page's part: which
// entries are read again, and that the open ones stay open. Which nodes the change log names for an edit is the
// session's (space/session/files/graph_changes.py).

// A node of the story map at path, as the explorer sends it, with the entries below it.
const mapNode = (path: string, name: string, children: ExplorerEntryData[] = []): ExplorerEntryData =>
  ({ ...entryOf({ node_id: `stories:${path}`, name, type: 'Node', type_label: 'Node', practice: 'stories', path, file_named_by_tools: STORY_MAP, source: null } as unknown as NodeData), children }) as ExplorerEntryData

const inPlace = (path: string): ChangedNodeData => ({ practice: 'stories', path, path_after: path })

// The session the Knowledge Graph reads: graph_trees answers the story map whole, graph_branch an entry of it, failing
// for each node in failing, and graph_changes_after answers where the log stands, then holds each call open until a chat's
// edit is told.
class FollowedSession {
  readonly branchesAsked: string[] = []
  readonly failing = new Set<string>()
  wholeReads = 0
  private told: (answer: GraphChangesData) => void = () => undefined

  constructor(public map: ExplorerEntryData, private position = 5) {}

  get client(): SessionClientGenerated {
    return {
      graphTrees: async () => {
        this.wholeReads += 1
        return { trees: [structuredClone(this.map)] }
      },
      graphBranch: async (nodeId: string) => {
        this.branchesAsked.push(nodeId)
        if (this.failing.has(nodeId)) throw new Error(`The server answered 500 to /session/graph_branch for ${nodeId}.`)
        return structuredClone(this.held(nodeId, this.map))
      },
      graphChangesAfter: (after: number) => (after < 0 ? Promise.resolve({ position: this.position, changed: [] }) : new Promise<GraphChangesData>((answer) => (this.told = answer))),
    } as unknown as SessionClientGenerated
  }

  // A chat's edit reaches the change log at position, naming changed.
  edited(changed: ChangedNodeData[], position = this.position + 1): void {
    this.position = position
    this.told({ position, changed })
  }

  // The story map as a node tool leaves it, the node at path replaced by what change makes of it, or removed for null.
  change(path: string, change: (node: ExplorerEntryData) => ExplorerEntryData | null): void {
    const changed = (node: ExplorerEntryData): ExplorerEntryData | null => (node.node.path === path ? change(node) : { ...node, children: node.children.map(changed).filter((each): each is ExplorerEntryData => each !== null) })
    this.map = changed(this.map) as ExplorerEntryData
  }

  private held(nodeId: string, node: ExplorerEntryData): ExplorerEntryData | null {
    if (node.node.node_id === nodeId) return node
    for (const child of node.children) {
      const found = this.held(nodeId, child)
      if (found) return found
    }
    return null
  }
}

function FollowingKnowledgeGraph({ session }: { session: SessionClientGenerated }) {
  const status = useLoadStatus()
  const source = useMemo(() => ({ session, paths: [STORY_MAP] }), [session])
  // Every practice and no pattern on, as the guidance panel answers them; the base reads the trees once they are known.
  // The page's tree, following the session's changes while the pane shows it, as FilesPage holds it.
  const tree = useMemo(() => NodeTree.fromPage<ChangedNodeData>(new PageSending<ExplorerTrees>(), new GraphChangesFollowed(() => session, () => undefined, 'the Graph app'), () => session, () => undefined, "the Graph app's tree"), [session])
  const filter = useExplorerFilter(status, '{}', source, tree, '', [], '')
  return (
    <section aria-label="Knowledge Graph Explorer">
      <GraphView trees={filter.trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} opened={filter.openNodes} editing={{ views: NODE_VIEWS, api: new StoryMapServer(), sending: filter }} />
    </section>
  )
}

const kgPane = () => paneOf('Knowledge Graph Explorer')
const opened = async (...names: string[]) => {
  for (const name of names) {
    const twist = await within(kgPane()).findByRole('button', { name: `Expand ${name}` })
    await act(async () => fireEvent.click(twist))
  }
}
const isOpen = (name: string) => within(kgPane()).queryByRole('button', { name: `Collapse ${name}` }) !== null

// Sell Books holding the story Add Book To Cart with its scenario Add one book, and the story Gift Wrap A Book, and the
// epic Check Out beside it. An entry with no entry under it has nothing to open, so each open entry keeps one.
const SELL_BOOKS_MAP = () =>
  mapNode('', 'Story Map', [
    mapNode('sell-books', 'Sell Books', [mapNode('sell-books/add-book-to-cart', 'Add Book To Cart', [mapNode('sell-books/add-book-to-cart/add-one-book', 'Add one book')]), mapNode('sell-books/gift-wrap-a-book', 'Gift Wrap A Book')]),
    mapNode('check-out', 'Check Out', [mapNode('check-out/pay', 'Pay')]),
  ])

describe('Edit Node In Practice Explorer: an open Knowledge Graph following the edits chats make', () => {
  describe('An epic a chat adds at the top of the story map keeps an open Knowledge Graph as it was', () => {
    const session = new FollowedSession(SELL_BOOKS_MAP())
    afterAll(cleanup)

    it('Given the Knowledge Graph Explorer shows the epic Sell Books open, with its story Add Book To Cart open, scrolled down to Add one book', async () => {
      render(<FollowingKnowledgeGraph session={session.client} />)
      await opened('Story Map', 'Sell Books', 'Add Book To Cart')
      expect(await within(kgPane()).findByText('Add one book')).toBeTruthy()
    })

    it('When a chat adds the epic Return Books at the top of the story map with its node tool', async () => {
      session.change('', (map) => ({ ...map, children: [mapNode('return-books', 'Return Books'), ...map.children] }))
      await act(async () => session.edited([inPlace('')]))
    })

    it("Then Return Books shows under the story map within a second, read again from the story map's root alone, while Sell Books and Add Book To Cart stay open and the tree stays where it was scrolled", async () => {
      expect(await within(kgPane()).findByText('Return Books', {}, { timeout: 1000 })).toBeTruthy()
      expect([session.branchesAsked, session.wholeReads, isOpen('Sell Books'), isOpen('Add Book To Cart')]).toEqual([['stories:'], 1, true, true])
    })
  })

  describe('An entry the graph no longer holds is read again from the entry above it', () => {
    const session = new FollowedSession(SELL_BOOKS_MAP())
    afterAll(cleanup)

    it('Given the Knowledge Graph Explorer shows the epic Sell Books open, with its story Add Book To Cart open', async () => {
      render(<FollowingKnowledgeGraph session={session.client} />)
      await opened('Story Map', 'Sell Books', 'Add Book To Cart')
    })

    it('When a chat edits Add Book To Cart, and another chat removes it before the Knowledge Graph reads it again', async () => {
      session.change('sell-books/add-book-to-cart', () => null)
      await act(async () => session.edited([inPlace('sell-books/add-book-to-cart')]))
    })

    it('Then Sell Books is read again in its place, without Add Book To Cart, and stays open, and no other entry of the tree closes', async () => {
      await waitFor(() => expect(within(kgPane()).queryByText('Add Book To Cart')).toBeNull())
      expect([session.branchesAsked, session.wholeReads, isOpen('Sell Books'), isOpen('Story Map')]).toEqual([['stories:sell-books/add-book-to-cart', 'stories:sell-books'], 1, true, true])
    })
  })

  describe('A change log that went back keeps an open Knowledge Graph as it was', () => {
    const session = new FollowedSession(SELL_BOOKS_MAP())
    afterAll(cleanup)

    it('Given the Knowledge Graph Explorer shows the epic Sell Books open, with its story Add Book To Cart open', async () => {
      render(<FollowingKnowledgeGraph session={session.client} />)
      await opened('Story Map', 'Sell Books', 'Add Book To Cart')
    })

    it("When the session's change log answers a position before the one the Knowledge Graph followed, as after the cdd server started again, or a position past it that names no node", async () => {
      await act(async () => session.edited([inPlace('sell-books')], 2))
    })

    it('Then the root of each practice the tree shows is read again in its place, while Sell Books and Add Book To Cart stay open and the tree stays where it was scrolled', async () => {
      await waitFor(() => expect(session.branchesAsked).toEqual(['stories:']))
      expect([isOpen('Sell Books'), isOpen('Add Book To Cart'), within(kgPane()).queryByText('Add one book') !== null]).toEqual([true, true, true])
    })

    it('But the trees are not read whole, which closed every open entry', () => {
      expect(session.wholeReads).toBe(1)
    })
  })

  describe('An entry whose read again fails is read again at the next edit', () => {
    const session = new FollowedSession(SELL_BOOKS_MAP())
    let told: ReturnType<typeof vi.spyOn>
    beforeAll(() => {
      told = vi.spyOn(failures, 'fail').mockImplementation(() => undefined)
    })
    afterAll(() => {
      told.mockRestore()
      cleanup()
    })

    it('Given the Knowledge Graph Explorer shows the story Add Book To Cart open, with its scenario Add one book', async () => {
      render(<FollowingKnowledgeGraph session={session.client} />)
      await opened('Story Map', 'Sell Books', 'Add Book To Cart')
      expect(await within(kgPane()).findByText('Add one book')).toBeTruthy()
    })

    it("When a chat renames Add one book to Add a single book, and the Knowledge Graph's read of Add Book To Cart again fails", async () => {
      session.failing.add('stories:sell-books/add-book-to-cart')
      session.change('sell-books/add-book-to-cart/add-one-book', (node) => mapNode('sell-books/add-book-to-cart/add-a-single-book', 'Add a single book', node.children))
      await act(async () => session.edited([{ practice: 'stories', path: 'sell-books/add-book-to-cart/add-one-book', path_after: 'sell-books/add-book-to-cart/add-a-single-book' }]))
    })

    // The error icon draws what reaches the page's failures (List Every Error From Error Icon); here, what reaches them.
    it("Then the guidance panel's error icon turns red, its hover card saying why the read failed, and the tree still shows Add Book To Cart as it was, without reading the trees whole", async () => {
      await waitFor(() => expect(told).toHaveBeenCalledWith('The server answered 500 to /session/graph_branch for stories:sell-books/add-book-to-cart.', "Reading stories:sell-books/add-book-to-cart again in the Graph app's tree after an edit of the graph"))
      expect([within(kgPane()).queryByText('Add one book') !== null, isOpen('Add Book To Cart'), session.wholeReads]).toEqual([true, true, 1])
    })

    it('And at the next edit any chat makes, Add Book To Cart is read again with the entries that edit names, and shows Add a single book', async () => {
      session.failing.clear()
      await act(async () => session.edited([inPlace('check-out')]))
      expect(await within(kgPane()).findByText('Add a single book')).toBeTruthy()
      expect(session.branchesAsked.slice(-2)).toEqual(['stories:check-out', 'stories:sell-books/add-book-to-cart'])
    })
  })

  describe('Two entries the graph no longer holds read the entry above them once', () => {
    const session = new FollowedSession(
      mapNode('', 'Story Map', [mapNode('fill-cart', 'Fill Cart', [mapNode('fill-cart/add-book-to-cart', 'Add Book To Cart', [mapNode('fill-cart/add-book-to-cart/add-one-book', 'Add one book')]), mapNode('fill-cart/change-quantity', 'Change Quantity', [mapNode('fill-cart/change-quantity/raise-to-two', 'Raise to two')]), mapNode('fill-cart/remove-book', 'Remove Book')])]),
    )
    afterAll(cleanup)

    it('Given the Knowledge Graph Explorer shows the sub-epic Fill Cart open, with its stories Add Book To Cart and Change Quantity open', async () => {
      render(<FollowingKnowledgeGraph session={session.client} />)
      await opened('Story Map', 'Fill Cart', 'Add Book To Cart', 'Change Quantity')
    })

    it('When a chat edits both stories, and another chat removes both before the Knowledge Graph reads them again', async () => {
      session.change('fill-cart/add-book-to-cart', () => null)
      session.change('fill-cart/change-quantity', () => null)
      await act(async () => session.edited([inPlace('fill-cart/add-book-to-cart'), inPlace('fill-cart/change-quantity')]))
    })

    it('Then Fill Cart is read again once, in their place, without either story, and stays open', async () => {
      await waitFor(() => expect(within(kgPane()).queryByText('Change Quantity')).toBeNull())
      expect([session.branchesAsked.filter((nodeId) => nodeId === 'stories:fill-cart').length, within(kgPane()).queryByText('Add Book To Cart'), isOpen('Fill Cart'), session.wholeReads]).toEqual([1, null, true, 1])
    })
  })
})
