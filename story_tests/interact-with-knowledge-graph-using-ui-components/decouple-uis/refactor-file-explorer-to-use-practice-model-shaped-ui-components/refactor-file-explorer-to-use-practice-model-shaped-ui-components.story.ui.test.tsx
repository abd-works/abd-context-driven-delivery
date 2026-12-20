/**
 * Refactor File Explorer To Use Practice Model Shaped UI Components (card 7ad9a37245f6): the File Explorer's graph list
 * draws each node of a practice on that practice's generated base node view, so its ✕ removes the node through the base,
 * drawn at once with Saving and Saved, and what the person enters reaches the page's catch. Run by the guidance panel
 * app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Refactor File Explorer To Use Practice Model Shaped UI Components (.context/story-map.md, Decouple UIs).
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import type { BatchAnsweredData } from '../../../../harness/graph/web/generated/graph'
import { EntriesCaughtBy, type NodeEntered } from '@cdd/harness/graph/node-view'
import type { ExplorerEntryData } from '../../../../space/session/web/generated/session'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { FilesGraphView } from '../../../../panel/apps/file_explorer/files-graph-view'
import { failures } from '../../../../panel/apps/guidance_panel/shared/page-failures'

const STORY_MAP = '.context/story-map.md'
const ADD_ONE_BOOK_PATH = 'sell-books/fill-cart/add-one-book'

// A graph-list entry as session.graph_trees answers it, naming the file its node is written in, which the list keeps it by.
const entryOf = (node: Record<string, unknown>, children: ExplorerEntryData[] = []): ExplorerEntryData =>
  ({ node: { source: null, path: '', file_named_by_tools: '', practice: '', ...node }, label: String(node.name), children, rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 0, is_unread: false, violation_total: 0, files: node.file_named_by_tools ? [node.file_named_by_tools] : [], format_groups: [], below: null }) as unknown as ExplorerEntryData

// The story Add one book, which its tools name by the story map and its path.
const ADD_ONE_BOOK = entryOf({ node_id: 'add-one-book', name: 'Add one book', type: 'Story', type_label: 'Story', practice: 'stories', path: ADD_ONE_BOOK_PATH, file_named_by_tools: STORY_MAP })

// The answer of graph.batch to one edit: made, or refused for the person with why.
const batchAnswered = (refusal = ''): BatchAnsweredData =>
  ({ edits: [{ tool: 'story.remove', position: refusal ? 0 : 1901, failure: '', refusal, told: {}, made: [], changed: [] }], answer: null, failed: Boolean(refusal), files_written: [], files_waiting: [], formats_written: [], first_position: 1901, last_position: 1901 }) as unknown as BatchAnsweredData

// The session's graph holding the Stories practice's root with Add one book under it, until a remove the graph makes
// takes it out; a remove is answered when the test lets it, made or refused as the test says.
class OneStoryServer implements CddApi {
  holdsStory = true
  refusal = ''
  treesRead = 0
  readonly removes: Record<string, unknown>[] = []
  private answer: () => void = () => undefined

  // Answers the remove sent and held.
  answerRemove(): void {
    this.answer()
  }

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
    if (path.endsWith('/graph-trees')) {
      this.treesRead += 1
      return { trees: [entryOf({ node_id: 'stories', name: 'Stories', type: 'Practice', type_label: 'Practice' }, this.holdsStory ? [ADD_ONE_BOOK] : [])], rebuilt_because: '' } as Result
    }
    if (path === '/graph/batch') {
      this.removes.push(body)
      await new Promise<void>(answered => (this.answer = answered))
      if (!this.refusal) this.holdsStory = false
      return batchAnswered(this.refusal) as Result
    }
    if (path.endsWith('/cdd/progress')) return [] as Result
    return null
  }
}

// The File Explorer's graph list on a page that catches what the person enters in every node view, read once.
async function shown(server: OneStoryServer, caught: NodeEntered[] = []): Promise<FilesPage> {
  const page = new FilesPage(server, linkTo('checkout-flow'), () => undefined, vi.fn())
  // The bar lists the story map, the file that holds the story, which the When presses a node of and the Then reads: no
  // file listed reads no tree.
  page.store.change(() => ({ isListing: false, entries: [{ path: '.context/story-map.md', exists: true, is_changed: false, link: '', format: '', fidelities: [] } as never] }))
  // The graph list shown, as a started page shows it: it joins the tree it shows (FilesGraph.follow).
  page.fileBar.show('graph')
  page.graph.follow()
  render(
    <EntriesCaughtBy onEntered={entered => caught.push(entered)}>
      <FilesGraphView page={page} />
    </EntriesCaughtBy>,
  )
  await page.graph.read()
  return page
}

const rowOf = (name: string): HTMLElement => screen.getByTitle(`Story ${name}`).closest('.tree-row') as HTMLElement
const removeOf = (name: string): HTMLElement => within(rowOf(name)).getByRole('button', { name: `Remove ${name}` })

describe('Refactor File Explorer To Use Practice Model Shaped UI Components', () => {
  describe("A node in the File Explorer's graph list is drawn on its practice's node view", () => {
    const server = new OneStoryServer()
    const caught: NodeEntered[] = []
    // How the Stories root is drawn once the list shows: taken as it shows, since the remove the Then makes leaves the
    // root no node of the files listed, and the list then shows it no more.
    let rootDrawn: { isOnNodeView: boolean; hasRemove: boolean } | null = null

    afterAll(cleanup)

    it("Given the session's graph holds the story Add one book in a file the File Explorer's bar lists", () => {
      expect(server.holdsStory).toBe(true)
    })

    it('When the File Explorer shows its graph list', async () => {
      await shown(server, caught)
      fireEvent.click(screen.getByRole('button', { name: 'Open Stories' }))
      await screen.findByTitle('Story Add one book')
      const root = screen.getByTitle('Practice Stories').closest('.tree-row') as HTMLElement
      rootDrawn = { isOnNodeView: root.closest('.cdd-node-view') !== null, hasRemove: within(root).queryByRole('button', { name: /^Remove/ }) !== null }
    })

    it("Then the story's entry is drawn on the Stories practice's node view, so what the person enters on it reaches the page's catch as a Stories node", async () => {
      expect(rowOf('Add one book').closest('.cdd-node-view')?.classList.contains('cdd-practice-stories')).toBe(true)
      vi.spyOn(window, 'confirm').mockReturnValue(false)
      fireEvent.click(removeOf('Add one book'))
      fireEvent.click(within(rowOf('Add one book')).getByTestId('node-remove-yes'))
      await waitFor(() => expect(caught).toHaveLength(1))
      expect(caught[0]).toMatchObject({ practice: 'stories', kind: 'story', entry: { operation: 'remove', values: {} } })
      server.answerRemove()
    })

    it("And an entry of no practice's kind, such as a practice's root, is drawn as before, with no remove", () => {
      expect(rootDrawn).toEqual({ isOnNodeView: false, hasRemove: false })
    })
  })

  describe("A node removed in the File Explorer's graph list is gone at once and said saved", () => {
    const server = new OneStoryServer()
    let readsBefore = 0

    beforeAll(() => {
      vi.spyOn(window, 'confirm').mockReturnValue(false)
    })
    afterAll(cleanup)

    it("Given the File Explorer's graph list shows the story Add one book", async () => {
      await shown(server)
      fireEvent.click(screen.getByRole('button', { name: 'Open Stories' }))
      await screen.findByTitle('Story Add one book')
    })

    it('When the Person removes the story with its ✕', () => {
      readsBefore = server.treesRead
      fireEvent.click(removeOf('Add one book'))
      fireEvent.click(within(rowOf('Add one book')).getByTestId('node-remove-yes'))
    })

    it("Then the story's entry is gone from the graph list at once, before the graph answers, and the pane says Saving", async () => {
      await waitFor(() => expect(screen.queryByTitle('Story Add one book')).toBeNull())
      expect(server.removes).toHaveLength(1)
      expect(screen.getByTestId('edit-saving').textContent).toBe('Saving…')
    })

    it('And once the graph answers, the pane says Saved and the graph list is read again, still without the story', async () => {
      server.answerRemove()
      await waitFor(() => expect(screen.getByTestId('edit-saving').textContent).toBe('Saved'))
      await waitFor(() => expect(server.treesRead).toBeGreaterThan(readsBefore))
      expect(screen.queryByTitle('Story Add one book')).toBeNull()
    })
  })

  describe('A remove the graph refuses brings the node back with why', () => {
    const server = new OneStoryServer()

    beforeAll(() => {
      vi.spyOn(window, 'confirm').mockReturnValue(false)
    })
    afterAll(cleanup)

    it("Given the File Explorer's graph list shows the story Add one book", async () => {
      await shown(server)
      fireEvent.click(screen.getByRole('button', { name: 'Open Stories' }))
      await screen.findByTitle('Story Add one book')
    })

    it('When the Person removes the story with its ✕ and the graph refuses the remove', async () => {
      server.refusal = 'Add one book is held by a story test in TypeScript'
      fireEvent.click(removeOf('Add one book'))
      fireEvent.click(within(rowOf('Add one book')).getByTestId('node-remove-yes'))
      await waitFor(() => expect(screen.queryByTitle('Story Add one book')).toBeNull())
      server.answerRemove()
    })

    it("Then the story's entry shows in the graph list again", async () => {
      expect(await screen.findByTitle('Story Add one book')).toBeTruthy()
    })

    it("And the guidance panel's error icon says Not saved in the File Explorer, with the graph's words of why", async () => {
      await waitFor(() => expect([screen.queryByText(/Not saved/), failures.shown.map((shown) => shown.failure).at(-1)]).toEqual([null, 'Not saved in the File Explorer: Add one book is held by a story test in TypeScript']))
    })
  })
})
