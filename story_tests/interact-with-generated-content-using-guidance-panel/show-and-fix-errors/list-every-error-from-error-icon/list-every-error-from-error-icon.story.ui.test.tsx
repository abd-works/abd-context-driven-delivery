/**
 * List Every Error From Error Icon, the scenario of an error a window raises showing on the guidance panel's error icon
 * alone (card 00e63b9032e0; the person, 2026-12-17: "fix errors SHOULD NOT DISPLAY IN KG OR ANY OF THE UI you need to
 * notify the icon on the panel and hover to see details, and click to see error list"). The Knowledge Graph pane is drawn
 * as the guidance page draws it, beside the panel's error icon and the error list, all three over the page's one list of
 * failures; its read of the trees fails as the server answers a failure. Run by the guidance panel app's vitest, which
 * this file's imports reach through the app's aliases.
 *
 * Mockups: GuidancePanelView.dc.html (the ▲ in the colour of its fix stage, its words in the card a hover shows, a press
 * opening the failure list) and FailureDashboardView.dc.html (the Failures list with ✕).
 *
 * Story: List Every Error From Error Icon (.context/story-map.md, Show And Fix Errors).
 */
import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { FailureIconView } from '../../../../space/guidance_panel/app/failure-icon-view'
import { FailuresPaneView } from '../../../../space/guidance_panel/app/failures-pane-view'
import { failures } from '../../../../space/guidance_panel/app/knowledge-graph/graph/graph-page'
import { KnowledgeGraphPane } from '../../../../space/guidance_panel/app/knowledge-graph/KnowledgeGraphPane'
import { pageApi } from '../../../../space/guidance_panel/app/page-api'
import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'

// The error the Knowledge Graph app raises: its read of the trees fails with the server's reason.
const RAISED = 'The Knowledge Graph app did not load'

// The cdd server as the pane reaches it: the read of the trees fails with RAISED once raise is set; the windows the page
// joins answer at once, and the change log answers that nothing changed, then waits.
class FailingServer {
  raises = false

  async fetch(url: string, init?: RequestInit): Promise<Response> {
    const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
    if (operation === 'graph_trees' && this.raises) return this.failed(RAISED)
    const payload = await this.answer(operation, init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {})
    const text = JSON.stringify(payload)
    return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
  }

  private failed(error: string): Response {
    const text = JSON.stringify({ error })
    return { ok: false, status: 500, text: async () => text, json: async () => ({ error }) } as Response
  }

  private async answer(operation: string, body: Record<string, unknown>): Promise<unknown> {
    if (operation === 'graph_trees') return { trees: [], files_waiting: [], rebuilt_because: '' }
    if (operation === 'graph_changes_after') return new Promise(() => undefined)
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress' || operation === 'since') return []
    return body && null
  }
}

// The panel's error icon, the Knowledge Graph pane and the error list, as the guidance page draws them.
function PageWithKnowledgeGraph() {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('bookshop'), () => undefined, () => undefined))
  return (
    <>
      <header data-testid="guidance-panel">
        <FailureIconView failures={failures} />
      </header>
      <section data-testid="kg-app">
        <KnowledgeGraphPane practicesOn="stories" patternsOn="" nodeFilter="{}" rulesShownOf={(entry) => entry.rules} nodes={files.nodes} session={files.session} paths={['.context/story-map.md']} />
      </section>
      <FailuresPaneView failures={failures} files={null} />
    </>
  )
}

const errorIcon = () => within(screen.getByTestId('guidance-panel')).getByRole('button', { name: /^Failures/ })
const errorList = () => screen.queryByRole('complementary', { name: 'Failures' })

describe('List Every Error From Error Icon', () => {
  describe('An error raised in a window shows on the error icon alone', () => {
    const server = new FailingServer()
    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => server.fetch(url, init)))
    })
    afterAll(() => {
      cleanup()
      vi.unstubAllGlobals()
    })

    it('Given the session of ticket bookshop holds no error, and the KG App is open', async () => {
      render(<PageWithKnowledgeGraph />)
      await waitFor(() => expect(within(screen.getByTestId('kg-app')).queryByText(/Loading|Reading/)).toBeNull())
      expect([within(screen.getByTestId('guidance-panel')).queryByRole('button', { name: /^Failures/ }), errorList()]).toEqual([null, null])
    })

    it('When the KG App raises the error "The Knowledge Graph app did not load"', async () => {
      server.raises = true
      await act(async () => fireEvent.click(screen.getByTestId('force-reload')))
    })

    it('Then the error icon on the guidance panel turns red, with no words beside it', async () => {
      await waitFor(() => errorIcon())
      expect([errorIcon().dataset.tone, screen.getByTestId('guidance-panel').textContent]).toEqual(['red', '▲'])
    })

    it('And the KG App and every other window draw no error, and no error list is open', () => {
      const kg = screen.getByTestId('kg-app')
      expect([within(kg).queryByTestId('scan-error'), within(kg).queryByText(new RegExp(RAISED)), within(kg).queryAllByRole('alert').length, errorList()]).toEqual([null, null, 0, null])
    })

    it('When the Person rests the pointer on the error icon', async () => {
      await act(async () => fireEvent.mouseEnter(errorIcon()))
    })

    it('Then a card beside the icon says "The Knowledge Graph app did not load"', async () => {
      expect((await within(screen.getByTestId('guidance-panel')).findByRole('tooltip')).textContent).toContain(RAISED)
    })

    it('When the Person presses the error icon', async () => {
      await act(async () => fireEvent.click(errorIcon()))
    })

    it('Then the error list opens at the right of the windows and shows "The Knowledge Graph app did not load"', async () => {
      await waitFor(() => expect(errorList()).not.toBeNull())
      expect(errorList()?.textContent).toContain(RAISED)
    })

    it('When the Person closes the error list', async () => {
      await act(async () => fireEvent.click(within(errorList() as HTMLElement).getByRole('button', { name: 'Close' })))
    })

    it('Then the error list is gone and the error icon stays red, since the error is still raised', async () => {
      await waitFor(() => expect(errorList()).toBeNull())
      expect(errorIcon().dataset.tone).toBe('red')
    })
  })
})
