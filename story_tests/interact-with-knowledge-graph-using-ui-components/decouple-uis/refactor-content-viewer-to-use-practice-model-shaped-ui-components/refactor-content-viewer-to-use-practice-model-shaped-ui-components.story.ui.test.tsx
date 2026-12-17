/**
 * Refactor Content Viewer To Use Practice Model Shaped UI Components (card 035ec6a4224a): the Content Viewer draws each
 * chosen node of a practice on that practice's generated base node view, as the File Explorer's graph list does, the
 * node read already, so what the person enters on it reaches the page's catch and its edits are sent as every node
 * view sends them. Run by the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Refactor Content Viewer To Use Practice Model Shaped UI Components (.context/story-map.md, Decouple UIs).
 */
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterAll, describe, expect, it, vi } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import { EntriesCaughtBy } from '@cdd/harness/graph/node-view'

import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'
import { ChosenNodesView } from '../../../../space/guidance_panel/app/content-viewer/chosen-nodes-view'

vi.mock('@monaco-editor/react', () => ({ default: ({ value }: { value: string }) => <pre data-testid="source-text">{value}</pre> }))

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

  async post<Result>(path: string, body: Record<string, unknown> = {}): Promise<Result | null> {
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
})
