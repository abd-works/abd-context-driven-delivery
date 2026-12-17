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
import { DrawnEdits, type Saving } from '@cdd/harness/graph/drawn-edits'
import type { ExplorerEntryData, NodeData } from '@cdd/harness/graph/graph'
import { SavingView } from '@cdd/harness/graph/node-edits-views'

import { ChosenNodesView } from '../../../../space/guidance_panel/app/content-viewer/chosen-nodes-view'
import { FilesGraphView } from '../../../../space/guidance_panel/app/file-explorer/files-graph-view'
import { GraphView } from '../../../../space/guidance_panel/app/knowledge-graph/graph/GraphView'
import { NODE_VIEWS } from '../../../../space/guidance_panel/app/knowledge-graph/graph/practice-node-views'
import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'
import { ExplorerTrees } from '../../../../space/guidance_panel/app/shared/graph/explorer-trees'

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
  ({ node, label: node.name, children: [], creations: [], rules: [], outdated_rules: [], rule_texts: {}, metrics: [], warnings: [], is_unread: false, has_unread_links: false, unread_files_naming_it: 0, files_changed_since_check: 0, edge: null, children_left_out: 0, violation_total: 0 }) as unknown as ExplorerEntryData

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
    if (path === '/graph/source') return { node: SELL_BOOKS, owner: '', files: [STORY_MAP], text: '## Sell Books', members: [], heading_folds: [], reaches: [] } as Result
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
      <GraphView trees={shown.trees} loading={false} selectedIds={[]} activeRule="" rulesShownOf={(each) => each.rules} onSelect={() => undefined} onOpenBranch={async () => undefined} editing={{ views: NODE_VIEWS, api, sending }} />
    </section>
  )
}

// Each pane drawn showing Sell Books on a page of its own.
const PANES: Record<string, (server: StoryMapServer) => Promise<ReactNode>> = {
  'Knowledge Graph Explorer': async (server) => <KnowledgeGraphExplorer api={server} />,
  'File Explorer': async (server) => {
    const page = new FilesPage(server, linkTo('bookshop'), () => undefined, vi.fn())
    page.store.change(() => ({ isListing: false }))
    page.graph.edits.read(new ExplorerTrees([entryOf(SELL_BOOKS)]), page.graph.edits.reading())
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
