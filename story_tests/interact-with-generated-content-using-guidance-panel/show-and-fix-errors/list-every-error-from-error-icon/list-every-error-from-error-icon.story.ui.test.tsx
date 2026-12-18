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
import { FIX_READ_MS } from '@cdd/cdd-page-failures'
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
    if (operation === 'progress') return []
    if (operation === 'since_each') return {}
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
        <KnowledgeGraphPane practicesOn="stories" patternsOn="" nodeFilter="{}" rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={['.context/story-map.md']} />
      </section>
      <FailuresPaneView failures={failures} files={null} />
    </>
  )
}

// The chat as the page tells it of a failure: told, with the stage of its fix reported at each read of failure-fix.of;
// not told at all while stage is null.
class TellingServer {
  stage: string | null = null

  async fetch(url: string): Promise<Response> {
    const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
    const payload = this.answer(operation)
    const text = JSON.stringify(payload)
    return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
  }

  private answer(operation: string): unknown {
    if (operation === 'tell_failure') return this.stage === null ? null : { kind: 'message', text: '' }
    if (operation === 'of') return { failure: this.failure, state: this.stage ?? '', root_cause: '', note: '' }
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress') return []
    if (operation === 'since_each') return {}
    return null
  }

  failure = ''
}

// The panel's error icon and the error list alone, as the guidance page draws them, over the page's one list of failures.
function PanelWithErrorList() {
  return (
    <>
      <header data-testid="guidance-panel">
        <FailureIconView failures={failures} />
      </header>
      <FailuresPaneView failures={failures} files={null} />
    </>
  )
}

// Takes every failure the page shows off it, as the person's ✕ does, so the next scenario starts with none.
const noFailures = () => act(() => failures.shown.forEach((shown) => failures.dismiss(shown.failure)))

// A window raising error: the page's failures meet it, as each window hands its failures to them.
const raised = (error: string, window: string) => act(() => failures.fail(error, `In the ${window}`))

const servedBy = (server: TellingServer) => {
  beforeAll(async () => {
    vi.stubGlobal('fetch', vi.fn((url: string) => server.fetch(url)))
    await noFailures()
    render(<PanelWithErrorList />)
  })
  afterAll(() => {
    cleanup()
    vi.unstubAllGlobals()
  })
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

  const OUTLINE = [
    { error: '`.context/thin-slice.md` could not be shown', window: 'Content Viewer', fixStage: 'not sent to the chat', stage: null, colour: 'red', icon: '▲ raised' },
    { error: 'The Story UI did not open', window: 'Story UI', fixStage: 'sent to the chat, fixing', stage: 'fixing', colour: 'yellow', icon: '⋯ fixing' },
    { error: 'The Knowledge Graph app did not load', window: 'KG App', fixStage: 'fixed', stage: 'fixed', colour: 'green', icon: '✓ fixed' },
    { error: 'The Story UI did not open', window: 'Story UI', fixStage: 'reload', stage: 'reload', colour: 'blue', icon: '↻ reload the page' },
    { error: 'The Story UI did not open', window: 'Story UI', fixStage: 'reinstall', stage: 'reinstall', colour: 'blue', icon: '⬇ reinstall CDD' },
  ]

  describe.each(OUTLINE)('Each error in the list takes the colour of how far its fix has come: $fixStage', ({ error, window, fixStage, stage, colour, icon }) => {
    const server = new TellingServer()
    server.stage = stage
    server.failure = error
    servedBy(server)

    it(`Given the session of ticket bookshop holds the error "${error}", raised in the ${window}`, async () => {
      vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
      await raised(error, window)
    })

    it(`And its fix stage is ${fixStage}`, async () => {
      await act(async () => {
        await vi.advanceTimersByTimeAsync(FIX_READ_MS + 10)
      })
      vi.useRealTimers()
    })

    it('When the Person expands the error icon', async () => {
      await act(async () => fireEvent.click(errorIcon()))
    })

    it(`Then the error list shows "${error}" in ${colour}, with the icon ${icon}`, async () => {
      await waitFor(() => expect(errorList()).not.toBeNull())
      const line = within(errorList() as HTMLElement).getByText(error).closest('li') as HTMLElement
      expect([line.dataset.tone, within(line).getByRole('img').getAttribute('aria-label')]).toEqual([colour, `${icon}, ${colour}`])
    })

    it(`And the error icon on the guidance panel is ${colour} too, since "${error}" is the newest error`, () => {
      expect(errorIcon().dataset.tone).toBe(colour)
    })
  })

  describe('The error list opens only when the Person presses the error icon', () => {
    servedBy(new TellingServer())

    it('Given the KG App raised the error "The Knowledge Graph app did not load", and the Person opened the error list from the error icon', async () => {
      await raised(RAISED, 'KG App')
      await act(async () => fireEvent.click(errorIcon()))
      expect(errorList()).not.toBeNull()
    })

    it('When the Person takes the error off the error list with its ✕', async () => {
      await act(async () => fireEvent.click(within(errorList() as HTMLElement).getByRole('button', { name: 'Dismiss this failure' })))
    })

    it('Then the error icon and the error list are gone, since no error is left', () => {
      expect([within(screen.getByTestId('guidance-panel')).queryByRole('button', { name: /^Failures/ }), errorList()]).toEqual([null, null])
    })

    it('When the KG App raises the error "The Knowledge Graph app did not load" again', async () => {
      await raised(RAISED, 'KG App')
    })

    it('Then the error icon turns red, and no error list is open until the Person presses the error icon', () => {
      expect([errorIcon().dataset.tone, errorList()]).toEqual(['red', null])
    })
  })

  describe('Copy an error for the chat from the error list', () => {
    servedBy(new TellingServer())
    const copied: string[] = []

    it('Given the KG App raised the error "The Knowledge Graph app did not load", and the Person opened the error list from the error icon', async () => {
      Object.defineProperty(navigator, 'clipboard', { value: { writeText: async (text: string) => void copied.push(text) }, configurable: true })
      await raised(RAISED, 'KG App')
      await act(async () => fireEvent.click(errorIcon()))
      expect(errorList()).not.toBeNull()
    })

    it('When the Person presses Copy for AI beside "The Knowledge Graph app did not load"', async () => {
      const line = within(errorList() as HTMLElement).getByText(RAISED).closest('li') as HTMLElement
      await act(async () => fireEvent.click(within(line).getByRole('button', { name: 'Copy for AI' })))
    })

    it('Then the clipboard holds "The Knowledge Graph app did not load", for the Person to paste to a chat', () => {
      expect(copied).toEqual([RAISED])
    })
  })

  describe('Reach the error icon card from the keyboard', () => {
    servedBy(new TellingServer())

    it('Given the KG App raised the error "The Knowledge Graph app did not load"', async () => {
      await raised(RAISED, 'KG App')
    })

    it('When the Person moves the keyboard focus to the error icon', async () => {
      await act(async () => fireEvent.focus(errorIcon()))
    })

    it('Then a card beside the icon says "The Knowledge Graph app did not load"', () => {
      expect(within(screen.getByTestId('guidance-panel')).getByRole('tooltip').textContent).toContain(RAISED)
    })

    it('When the Person moves the keyboard focus off the error icon', async () => {
      await act(async () => fireEvent.blur(errorIcon()))
    })

    it('Then the card is gone', () => {
      expect(within(screen.getByTestId('guidance-panel')).queryByRole('tooltip')).toBeNull()
    })
  })
})
