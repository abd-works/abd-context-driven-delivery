/**
 * Refactor Content Viewer To Use Practice Model Shaped UI Components (card 035ec6a4224a): the Content Viewer draws each
 * chosen node of a practice on that practice's generated base node view, as the File Explorer's graph list does, the
 * node read already, so what the person enters on it reaches the page's catch and its edits are sent as every node
 * view sends them. Run by the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Refactor Content Viewer To Use Practice Model Shaped UI Components (.context/story-map.md, Decouple UIs).
 */
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterAll, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import { DrawnEdits } from '@cdd/harness/graph/drawn-edits'
import { blankExplorerEntryData, type BatchAnsweredData, type ExplorerEntryData, type NodeData } from '@cdd/harness/graph/graph'
import { EntriesCaughtBy } from '@cdd/harness/graph/node-view'

import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'
import { ExplorerTrees } from '../../../../space/guidance_panel/app/shared/graph/explorer-trees'
import { ChosenNodesView } from '../../../../space/guidance_panel/app/content-viewer/chosen-nodes-view'
import { NodeEditorPane } from '../../../../space/guidance_panel/app/node-editor/node-editor-pane'

vi.mock('@monaco-editor/react', () => ({ default: ({ value }: { value: string }) => <pre data-testid="source-text">{value}</pre> }))

// The Node Editor sends its edits through the page's one way to its server (graph-page's api): here the same fake server
// the Content Viewer reads from, so a rename entered in the Node Editor reaches the server the test answers it from.
const served = vi.hoisted(() => ({ api: null as CddApi | null }))
vi.mock('../../../../space/guidance_panel/app/knowledge-graph/graph/graph-page', async (original) => ({
  ...(await original<Record<string, unknown>>()),
  api: { post: (path: string, body?: Record<string, unknown>) => served.api!.post(path, body) },
}))

const STORY_MAP = '.context/story-map.md'
const MAP_LINES = ['# (E) Sell Books', '', '## (E) Fill Cart', '', '### (S) Customer --> Add one book', '', 'The Customer puts a Book in the Cart.']

// The story Add one book, which its tools name by the story map and its path, and a folder, whose node has no lines of
// its own and shows the lines it covers in each file the bar lists.
const NODES: Record<string, Record<string, unknown>> = {
  'add-one-book': { node_id: 'add-one-book', name: 'Add one book', type: 'Story', type_label: 'Story', practice: 'stories', path: 'sell-books/fill-cart/add-one-book', file_named_by_tools: STORY_MAP, source: { file: STORY_MAP, start_line: 5, end_line: 7 } },
  context: { node_id: 'context', name: '.context', type: 'Folder', type_label: 'Folder', practice: '', path: '', file_named_by_tools: '', source: null },
}

// The session's graph and files as the Content Viewer reads them: graph.source for a chosen node, session.file for its
// file, and session.graph_node_ranges for a folder's lines in the files listed.
class StoryMapServer implements CddApi {
  sourcesRead = 0
  // Each edit graph.batch was sent, and the answer of the one it waits on, which the test gives.
  readonly batches: unknown[] = []
  private answer: (answered: BatchAnsweredData) => void = () => undefined

  // The graph answers the edit sent last with answered.
  answers(answered: BatchAnsweredData): void {
    this.answer(answered)
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path === '/graph/batch') {
      this.batches.push(body.edits)
      return new Promise<Result>(answered => { this.answer = answered as (answered: BatchAnsweredData) => void })
    }
    if (path === '/graph/source') {
      this.sourcesRead += 1
      return this.source(String(body.node_id)) as Result
    }
    if (path.endsWith('/graph-node-ranges')) return [{ path: STORY_MAP, start_line: 1, end_line: 7, content: MAP_LINES.join('\n'), anchor: '' }] as Result
    if (path.endsWith('/graph-members')) return [] as Result
    if (path.endsWith('/file')) return { path: String(body.path), text: MAP_LINES.join('\n'), language: '', rendered_form: 'markdown', comments: [], folds: [], violations: [], changes: [], steps: [], callouts: [], sections: [], reaches: [] } as Result
    return null
  }

  private source(id: string) {
    const node = NODES[id]!
    const text = node.source ? MAP_LINES.slice(4).join('\n') : ''
    return { node, owner: '', files: node.source ? [STORY_MAP] : [], text, members: [], heading_folds: [], reaches: [] }
  }
}

// The Content Viewer's chosen nodes on a page that catches what the person enters in every node view, the bar listing
// the story map.
function shown(server: StoryMapServer): FilesPage {
  const page = new FilesPage(server, linkTo('checkout-flow'), () => undefined, vi.fn())
  page.store.change(() => ({ isListing: false, entries: [{ path: STORY_MAP, exists: true }] as never }))
  render(
    <EntriesCaughtBy onEntered={() => undefined}>
      <ChosenNodesView page={page} />
    </EntriesCaughtBy>,
  )
  return page
}

const partOf = (name: string): HTMLElement => screen.getByRole('region', { name }) as HTMLElement

// The story Add one book renamed Add a book, as graph.batch answers the node a rename changed: another id and path.
const ADD_A_BOOK = { ...NODES['add-one-book'], node_id: 'add-a-book', name: 'Add a book', path: 'sell-books/fill-cart/add-a-book' }
const entryOf = (node: Record<string, unknown>): ExplorerEntryData => ({ ...blankExplorerEntryData(), node: node as NodeData, label: String(node.name) })
const answered = (edit: Partial<BatchAnsweredData['edits'][number]>, failed = false): BatchAnsweredData =>
  ({ edits: [{ tool: 'story.rename', position: 1, failure: '', refusal: '', told: {}, made: [], changed: [], ...edit }], answer: null, failed, files_written: [], files_waiting: [], formats_written: [] }) as unknown as BatchAnsweredData

// The Content Viewer beside the Node Editor on one page, the story Add one book chosen in the Content Viewer and Edit
// pressed on it, so the Node Editor edits it.
async function editedBeside(server: StoryMapServer): Promise<FilesPage> {
  served.api = server
  const page = new FilesPage(server, linkTo('checkout-flow'), () => undefined, vi.fn())
  page.store.change(() => ({ isListing: false, entries: [{ path: STORY_MAP, exists: true }] as never }))
  render(
    <EntriesCaughtBy onEntered={() => undefined}>
      <ChosenNodesView page={page} />
      <NodeEditorPane nodes={page.nodes} sync={page.editorSync} />
    </EntriesCaughtBy>,
  )
  await act(() => page.nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] }))
  fireEvent.click(await screen.findByRole('button', { name: 'Edit Add one book' }))
  await screen.findByLabelText('Rename')
  return page
}

// The Person types name in the Node Editor's Rename and presses Enter.
function renamedInEditor(name: string): void {
  fireEvent.change(screen.getByLabelText('Rename'), { target: { value: name } })
  fireEvent.keyDown(screen.getByLabelText('Rename'), { key: 'Enter' })
}

const editorSays = (): string => within(screen.getByTestId('node-editor')).queryByTestId('edit-saving')?.textContent ?? ''

describe('Refactor Content Viewer To Use Practice Model Shaped UI Components', () => {
  describe("A chosen node in the Content Viewer is drawn on its practice's node view", () => {
    const server = new StoryMapServer()
    let page: FilesPage
    let readsWhenShown = 0

    afterAll(cleanup)

    it('Given the Person chose the story Add one book in a pane that drives the Content Viewer', async () => {
      page = shown(server)
      await act(() => page.nodes.choose({ nodeId: 'add-one-book', name: 'Add one book', rules: [] }))
    })

    it('When the Content Viewer shows the story', async () => {
      await screen.findByRole('region', { name: 'Add one book' })
      readsWhenShown = server.sourcesRead
    })

    it("Then the story's part is drawn on the Stories practice's node view, as a story", () => {
      const view = partOf('Add one book').closest('.cdd-node-view')
      expect([view?.classList.contains('cdd-practice-stories'), view?.classList.contains('cdd-story')]).toEqual([true, true])
    })

    it('And its node view reads nothing more before drawing it, since the Content Viewer read the story when it was chosen', () => {
      expect([readsWhenShown, server.sourcesRead]).toEqual([1, 1])
      expect(partOf('Add one book').textContent).not.toContain('Reading')
    })

    it("And a chosen part of no practice's kind, such as a folder's range, is drawn as before, on no node view", async () => {
      await act(() => page.nodes.choose({ nodeId: 'context', name: '.context', rules: [] }))
      const folder = await screen.findByRole('region', { name: '.context' })
      expect([folder.closest('.cdd-node-view'), folder.textContent?.includes('Add one book')]).toEqual([null, true])
    })
  })

  describe('An edit of a chosen node in the Node Editor is drawn in the Content Viewer at once', () => {
    const server = new StoryMapServer()

    afterAll(cleanup)

    it('Given the Person chose the story Add one book in the Content Viewer and pressed Edit on it, with no Knowledge Graph tree open', async () => {
      await editedBeside(server)
    })

    it('When the Person renames the story Add a book in the Node Editor', () => {
      renamedInEditor('Add a book')
    })

    it('Then the Content Viewer names the story Add a book at once, before the graph answers', () => {
      expect([screen.queryByRole('region', { name: 'Add a book' }) !== null, screen.queryByRole('region', { name: 'Add one book' })]).toEqual([true, null])
    })

    it('And the Node Editor says Saving until the graph answers', () => {
      expect(editorSays()).toBe('Saving…')
    })

    it("And the rename is sent through graph.batch as the story's own generated rename, story.rename", () => {
      expect(server.batches).toEqual([[{ tool: 'story.rename', arguments: { file: STORY_MAP, read_path: 'sell-books/fill-cart/add-one-book', name: 'Add a book' } }]])
    })

    it('And the Node Editor says Saved once the graph answers', async () => {
      NODES['add-a-book'] = ADD_A_BOOK
      await act(async () => server.answers(answered({ changed: [{ entry: entryOf(ADD_A_BOOK), under: '', after: '' }] })))
      await vi.waitFor(() => expect(editorSays()).toBe('Saved'))
      expect(partOf('Add a book')).toBeTruthy()
    })
  })

  describe('A refused edit of a chosen node is taken back in the Content Viewer', () => {
    const server = new StoryMapServer()
    const REFUSAL = 'Fill Cart holds a story called Pay for cart already'

    afterAll(cleanup)

    it('Given the Person chose the story Add one book in the Content Viewer and pressed Edit on it', async () => {
      await editedBeside(server)
    })

    it('When the Person renames the story Pay for cart in the Node Editor, a name its sub-epic holds already', async () => {
      renamedInEditor('Pay for cart')
      await act(async () => server.answers(answered({ failure: `NodeNameRefused: ${REFUSAL}`, refusal: REFUSAL }, true)))
    })

    it("Then the Node Editor says Not saved, with the graph's refusal", async () => {
      await vi.waitFor(() => expect(editorSays()).toBe(`Not saved: ${REFUSAL}`))
    })

    it('And the Content Viewer names the story Add one book again', () => {
      expect([screen.queryByRole('region', { name: 'Add one book' }) !== null, screen.queryByRole('region', { name: 'Pay for cart' })]).toEqual([true, null])
    })
  })

  describe("An edit drawn on the Knowledge Graph's tree is drawn in the Content Viewer too", () => {
    const server = new StoryMapServer()
    // The Knowledge Graph's tree as its pane draws the page's edits (ExplorerFilter.sending): the story's entry, joined to
    // the page's one sending, so each edit any pane of the page makes is drawn on it at once.
    let tree = new ExplorerTrees([entryOf(NODES['add-one-book']!)])
    let page: FilesPage

    afterAll(cleanup)

    it('Given the Person chose the story Add one book in the Content Viewer and pressed Edit on it', async () => {
      page = await editedBeside(server)
    })

    it('And the Knowledge Graph pane shows its tree, which draws every edit the page sends', () => {
      act(() => void new DrawnEdits<ExplorerTrees>(tree, shown => { tree = shown }, undefined, page.edits).joined())
    })

    it('When the Person renames the story Add a book in the Node Editor', () => {
      renamedInEditor('Add a book')
    })

    it("Then the Knowledge Graph's tree names the story Add a book at once", () => {
      expect(tree.nodeOf('add-one-book')?.name).toBe('Add a book')
    })

    it('And the Content Viewer names the story Add a book at once too', () => {
      expect(screen.queryByRole('region', { name: 'Add a book' })).not.toBeNull()
    })
  })
})
