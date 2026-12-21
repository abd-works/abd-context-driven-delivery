/**
 * Refactor File Explorer To Be Independent And Synchronized (card 0f46b460247a): the File Explorer is one window of its
 * own among the project's windows, beside the Content Viewer and the Node Editor of its page, which join only from their
 * own panes; a node pressed in its graph list goes to the Content Viewer only while it is the parent; and a file a window
 * of another page selected opens in it. The real FilesPage, its graph list and its WindowSync, against the windows hub
 * as the cdd server answers it (windows-hub.ts). Run by the guidance panel app's vitest.
 *
 * Story: Refactor File Explorer To Be Independent And Synchronized (.context/story-map.md, Decouple UIs).
 */
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterAll, describe, expect, it, vi } from 'vitest'

import type { ExplorerEntryData } from '../../../../space/session/web/generated/session'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { FilesGraphView } from '../../../../panel/apps/file_explorer/files-graph-view'
import { WindowSyncBar } from '@cdd/harness/windows/window-sync-bar'
import { WindowsHub } from '../windows-hub'

const ADD_ONE_BOOK_ID = 'add-one-book'
const STORY_MAP = '.context/story-map.md'

// A graph-list entry as session.graph_trees answers it, naming the file its node is written in, which the list keeps it by.
const entryOf = (node: Record<string, unknown>, children: ExplorerEntryData[] = []): ExplorerEntryData =>
  ({ node: { source: null, path: '', file_named_by_tools: '', practice: '', ...node }, label: String(node.name), children, rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 0, is_unread: false, violation_total: 0, files: node.file_named_by_tools ? [node.file_named_by_tools] : [], format_groups: [], below: null }) as unknown as ExplorerEntryData

// The session's graph: the Stories practice's root with the story Add one book under it.
const TREES = {
  trees: [entryOf({ node_id: 'stories', name: 'Stories', type: 'Practice', type_label: 'Practice' }, [entryOf({ node_id: ADD_ONE_BOOK_ID, name: 'Add one book', type: 'Story', type_label: 'Story', practice: 'stories', path: 'sell-books/fill-cart/add-one-book', file_named_by_tools: STORY_MAP })])],
  rebuilt_because: '',
}

const graphAnswered = (path: string): unknown => (path.endsWith('/graph-trees') ? TREES : path.endsWith('/cdd/progress') ? [] : null)

// The File Explorer pane on: its page started, and its window joined as the pane joins it while it shows
// (FileExplorerPane, FilesPage.joinWindows). Answers what turns it off.
const fileExplorerOn = (page: FilesPage): (() => void) => {
  const stopPage = page.start()
  const leave = page.joinWindows()
  return () => {
    leave()
    stopPage()
  }
}

// The File Explorer's page joined to the hub, its graph list drawn and read.
async function graphListShown(hub: WindowsHub): Promise<FilesPage> {
  const page = new FilesPage(hub, linkTo('checkout-flow'), () => undefined, vi.fn())
  // The bar lists the story map, the file that holds the story, which the When presses a node of and the Then reads: no
  // file listed reads no tree.
  page.store.change(() => ({ isListing: false, entries: [{ path: '.context/story-map.md', exists: true, is_changed: false, link: '', format: '', fidelities: [] } as never] }))
  await page.sync.followNow()
  // The graph list shown, as a started page shows it: it joins the tree it shows (FilesGraph.follow).
  page.fileBar.show('graph')
  page.graph.follow()
  render(<FilesGraphView page={page} />)
  await page.graph.read()
  fireEvent.click(await screen.findByRole('button', { name: 'Open Stories' }))
  await screen.findByTitle('Story Add one book')
  return page
}

const pressAddOneBook = async (page: FilesPage) => {
  fireEvent.click(screen.getByTitle('Story Add one book'))
  await waitFor(() => expect(page.nodes.markedHere).toContain(ADD_ONE_BOOK_ID))
}

describe('Refactor File Explorer To Be Independent And Synchronized', () => {
  describe('The File Explorer joins the other windows as a window of its own', () => {
    const hub = new WindowsHub({ 'file-explorer': 'child' }, graphAnswered)
    let page: FilesPage
    let stop: () => void = () => undefined

    afterAll(() => {
      stop()
      cleanup()
    })

    it('Given the guidance panel is open on the repo abd-cdd, with the File Explorer pane on and the Content Viewer and the Node Editor off', () => {
      page = new FilesPage(hub, linkTo('checkout-flow'), () => undefined, vi.fn())
      expect(hub.joined).toEqual([])
    })

    it('When the File Explorer starts', async () => {
      stop = fileExplorerOn(page)
      await waitFor(() => expect(hub.holds('file-explorer')).toBe(true))
    })

    it("Then it joins the project's windows as a file-explorer window called File Explorer, with a Parent, Child and Off toggle of its own", async () => {
      expect(hub.joinedAs('file-explorer').map(window => window.title)).toEqual(['File Explorer'])
      render(<WindowSyncBar sync={page.sync} />)
      expect((await screen.findByRole('button', { name: /^Sync this window/ })).textContent).toBe('Child')
    })

    it('And the Content Viewer and the Node Editor, which share its page, join no window while their panes are off', () => {
      expect([hub.joinedAs('content-viewer'), hub.joinedAs('node-editor')]).toEqual([[], []])
    })
  })

  describe('A node pressed in a File Explorer that is a child is marked there alone', () => {
    const hub = new WindowsHub({ 'file-explorer': 'child', 'content-viewer': 'child' }, graphAnswered)
    let page: FilesPage

    afterAll(cleanup)

    it("Given the File Explorer is a child of the Knowledge Graph app, and the Content Viewer is on, showing no node", async () => {
      page = await graphListShown(hub)
      await page.viewerSync.followNow()
      expect([page.sync.sync, page.nodes.chosen.ids]).toEqual(['child', []])
    })

    it("When the Person presses the story Add one book in the File Explorer's graph list", async () => {
      await pressAddOneBook(page)
    })

    it('Then the graph list marks Add one book', () => {
      expect(screen.getByTitle('Story Add one book').getAttribute('aria-pressed')).toBe('true')
    })

    it('And the Content Viewer still shows no node', () => {
      expect(page.nodes.chosen.ids).toEqual([])
    })

    it('And the File Explorer tells the other windows it selected Add one book, naming no file', async () => {
      await waitFor(() => expect(hub.saidBy('file-explorer')).toEqual([{ nodeIds: [ADD_ONE_BOOK_ID], files: [] }]))
    })
  })

  describe('A node pressed in the File Explorer as the parent opens in the Content Viewer', () => {
    const hub = new WindowsHub({ 'file-explorer': 'parent', 'content-viewer': 'child' }, graphAnswered)
    let page: FilesPage

    afterAll(cleanup)

    it('Given the File Explorer is the parent, and the Content Viewer is on and a child, showing no node', async () => {
      page = await graphListShown(hub)
      await page.viewerSync.followNow()
      expect([page.sync.sync, page.viewerSync.sync, page.nodes.chosen.ids]).toEqual(['parent', 'child', []])
    })

    it("When the Person presses the story Add one book in the File Explorer's graph list", async () => {
      await pressAddOneBook(page)
    })

    it('Then the Content Viewer shows Add one book', () => {
      expect(page.nodes.chosen.ids).toEqual([ADD_ONE_BOOK_ID])
    })

    it('And the File Explorer tells the other windows it selected Add one book', async () => {
      await waitFor(() => expect(hub.saidBy('file-explorer').map(selection => selection.nodeIds)).toEqual([[ADD_ONE_BOOK_ID]]))
    })
  })

  describe('A File Explorer opens the file a window of another page selected', () => {
    const hub = new WindowsHub({ 'file-explorer': 'child' }, graphAnswered)
    let page: FilesPage
    let stop: () => void = () => undefined

    afterAll(() => {
      stop()
      cleanup()
    })

    it('Given the File Explorer is a child, and a File Explorer open in another tab is the parent', async () => {
      page = new FilesPage(hub, linkTo('checkout-flow'), () => undefined, vi.fn())
      stop = fileExplorerOn(page)
      await waitFor(() => expect(page.sync.sync).toBe('child'))
    })

    it('When the File Explorer in that tab selects the file `.context/story-map.md`', async () => {
      hub.selectedElsewhere('file-explorer', { nodeIds: [], files: [{ path: STORY_MAP }] })
      await act(() => page.sync.followNow())
    })

    it('Then this File Explorer opens `.context/story-map.md`', async () => {
      await waitFor(() => expect(page.state.openPath).toBe(STORY_MAP))
    })

    it('And it tells the other windows nothing back, since it opened the file following another window', () => {
      expect(hub.saidBy('file-explorer')).toEqual([])
    })
  })
})
