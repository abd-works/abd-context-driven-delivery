/**
 * Refactor Content Viewer To Be Independent And Synchronized (card 0f46b460247a): the Content Viewer is a window of its
 * own, joined only while its pane shows; it shows what a window of another page selected, through the File Explorer of
 * its page, which follows the others; with its sync Off it follows nothing; and a selection it shows already is not
 * read again. The real FilesPage, ContentViewerPane and WindowSync, against the windows hub as the cdd server answers it
 * (windows-hub.ts). Run by the guidance panel app's vitest.
 *
 * Story: Refactor Content Viewer To Be Independent And Synchronized (.context/story-map.md, Decouple UIs).
 */
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterAll, describe, expect, it, vi } from 'vitest'

import type { ExplorerEntryData } from '@cdd/space/session/session'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { FilesGraphView } from '../../../../panel/apps/file_explorer/files-graph-view'
import { ContentViewerPane } from '../../../../panel/apps/content_viewer/content-viewer-pane'
import { WindowsHub } from '../windows-hub'

const ADD_ONE_BOOK_ID = 'add-one-book'
const ADD_ONE_BOOK = { nodeIds: [ADD_ONE_BOOK_ID], files: [] }

// A graph-list entry as session.graph_trees answers it.
const entryOf = (node: Record<string, unknown>, children: ExplorerEntryData[] = []): ExplorerEntryData =>
  ({ node: { source: null, path: '', file_named_by_tools: '', practice: '', ...node }, label: String(node.name), children, rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 0, is_unread: false, violation_total: 0 }) as unknown as ExplorerEntryData

// The session's graph: the Stories practice's root with the story Add one book under it.
const TREES = {
  trees: [entryOf({ node_id: 'stories', name: 'Stories', type: 'Practice', type_label: 'Practice' }, [entryOf({ node_id: ADD_ONE_BOOK_ID, name: 'Add one book', type: 'Story', type_label: 'Story', practice: 'stories', path: 'sell-books/fill-cart/add-one-book', file_named_by_tools: '.context/story-map.md' })])],
  rebuilt_because: '',
}

const graphAnswered = (path: string): unknown => (path.endsWith('/graph-trees') ? TREES : path.endsWith('/cdd/progress') ? [] : null)

const newPage = (hub: WindowsHub) => new FilesPage(hub, linkTo('checkout-flow'), () => undefined, vi.fn())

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

// How often the Content Viewer read a node's lines from the graph.
const reads = (hub: WindowsHub) => hub.asked.filter(path => path.endsWith('/graph-source')).length

describe('Refactor Content Viewer To Be Independent And Synchronized', () => {
  describe('The Content Viewer joins the windows only while its pane shows', () => {
    const hub = new WindowsHub({ 'file-explorer': 'parent' }, graphAnswered)
    let page: FilesPage
    let stop: () => void = () => undefined
    let turnOff: () => void = () => undefined

    afterAll(() => {
      stop()
      cleanup()
    })

    it('Given the guidance panel is open on the repo abd-cdd, with the File Explorer on and the Content Viewer off', async () => {
      page = newPage(hub)
      stop = fileExplorerOn(page)
      await waitFor(() => expect(hub.holds('file-explorer')).toBe(true))
      expect(hub.holds('content-viewer')).toBe(false)
    })

    it('When the Person turns the Content Viewer on', () => {
      turnOff = render(<ContentViewerPane page={page} />).unmount
    })

    it("Then the Content Viewer joins the project's windows as a content-viewer window called Content Viewer, apart from the File Explorer", async () => {
      await waitFor(() => expect(hub.joinedAs('content-viewer').map(window => window.title)).toEqual(['Content Viewer']))
      expect(hub.joinedAs('content-viewer')[0].window).not.toBe(page.sync.id)
    })

    it('And once the Person turns it off again, it leaves the windows, so a pane nobody sees never takes the parent', async () => {
      turnOff()
      await waitFor(() => expect(hub.holds('content-viewer')).toBe(false))
      expect(hub.holds('file-explorer')).toBe(true)
    })
  })

  describe('A Content Viewer that is a child shows what a window of another page selected', () => {
    const hub = new WindowsHub({ 'file-explorer': 'child', 'content-viewer': 'child' }, graphAnswered)
    let page: FilesPage
    let stop: () => void = () => undefined

    afterAll(() => {
      stop()
      cleanup()
    })

    it('Given the Content Viewer is on and a child, showing no node, and a Knowledge Graph app open in another tab is the parent', async () => {
      page = newPage(hub)
      stop = fileExplorerOn(page)
      render(<ContentViewerPane page={page} />)
      await waitFor(() => expect([page.sync.sync, page.viewerSync.sync]).toEqual(['child', 'child']))
      expect(page.nodes.chosen.ids).toEqual([])
    })

    it('When the Knowledge Graph app in that tab selects the story Add one book', async () => {
      hub.selectedElsewhere('knowledge-graph', ADD_ONE_BOOK)
      await act(() => page.sync.followNow())
    })

    it('Then the Content Viewer shows Add one book', () => {
      expect(page.nodes.chosen.ids).toEqual([ADD_ONE_BOOK_ID])
    })
  })

  describe('A Content Viewer with its sync off follows no selection', () => {
    const hub = new WindowsHub({ 'file-explorer': 'parent', 'content-viewer': 'off' }, graphAnswered)
    let page: FilesPage

    afterAll(cleanup)

    it("Given the Content Viewer is on with its sync Off, showing no node, and the File Explorer is the parent", async () => {
      page = newPage(hub)
      page.store.change(() => ({ isListing: false }))
      await page.sync.followNow()
      await page.viewerSync.followNow()
      // The graph list shown, as a started page shows it: it joins the tree it shows (FilesGraph.follow).
      page.fileBar.show('graph')
      page.graph.follow()
      render(<FilesGraphView page={page} />)
      await page.graph.read()
      fireEvent.click(await screen.findByRole('button', { name: 'Open Stories' }))
      await screen.findByTitle('Story Add one book')
      expect([page.sync.sync, page.viewerSync.sync, page.nodes.chosen.ids]).toEqual(['parent', 'off', []])
    })

    it("When the Person presses the story Add one book in the File Explorer's graph list", async () => {
      fireEvent.click(screen.getByTitle('Story Add one book'))
      await waitFor(() => expect(hub.saidBy('file-explorer')).toHaveLength(1))
    })

    it('Then the Content Viewer still shows no node', () => {
      expect(page.nodes.chosen.ids).toEqual([])
    })

    // Fails on today's code: the File Explorer, as the parent, marks the nodes the Content Viewer shows
    // (ChosenInPanes.markedIn), which is none while the Content Viewer is off, so the node pressed is not marked.
    it('And the File Explorer marks Add one book and tells the other windows it selected it', () => {
      expect(hub.saidBy('file-explorer')).toEqual([ADD_ONE_BOOK])
      expect(screen.getByTitle('Story Add one book').getAttribute('aria-pressed')).toBe('true')
    })
  })

  describe('A selection the Content Viewer shows already is not read again', () => {
    const hub = new WindowsHub({ 'file-explorer': 'child', 'content-viewer': 'child' }, graphAnswered)
    let page: FilesPage
    let readBefore = 0

    it('Given the Content Viewer is a child, showing the story Add one book', async () => {
      page = newPage(hub)
      await page.sync.followNow()
      await page.viewerSync.followNow()
      await page.nodes.follow(ADD_ONE_BOOK)
      readBefore = reads(hub)
      expect([page.viewerSync.sync, page.nodes.chosen.ids, readBefore]).toEqual(['child', [ADD_ONE_BOOK_ID], 1])
    })

    it('When a window of another page selects Add one book again', async () => {
      hub.selectedElsewhere('knowledge-graph', ADD_ONE_BOOK)
      await page.sync.followNow()
    })

    it('Then the Content Viewer reads nothing again and still shows Add one book', () => {
      expect([reads(hub), page.nodes.chosen.ids]).toEqual([readBefore, [ADD_ONE_BOOK_ID]])
    })
  })
})
