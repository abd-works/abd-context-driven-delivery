/**
 * Render Practice Graph In Practice Explorer, the scenarios of what the Knowledge Graph pane shows while it waits (card
 * 41f445872b18; the person, 2026-12-16: "need some kind of indication when a ui is loading that was weird"): the pane
 * drawn as the guidance page draws it, over a server whose read of the trees waits until the test lets it answer. Run by
 * the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Render Practice Graph In Practice Explorer (.context/story-map.md, Explore Content With Practice Explorer).
 */
import { act, cleanup, render, screen, waitFor } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { KnowledgeGraphPane, PANEL_WAIT_LIMIT_MS } from '../../../../space/guidance_panel/app/knowledge-graph/KnowledgeGraphPane'
import { pageApi } from '../../../../space/guidance_panel/app/page-api'
import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'

// The files the page lists, which the Knowledge Graph reads the session's graph for.
const PAGE_FILES = ['.context/story-map.md', 'src/ticket.py']

// A practice's tree as session.graph_trees sends it: its root entry, closed.
const tree = (name: string) => ({
  node: { node_id: name, name, type: 'Practice', type_label: 'Practice', practice: name, source: null },
  label: name, children: [], rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 1,
})

// A read of the trees the server holds until the test answers it: with the trees of the stage it was asked for, with
// trees the test names, or with a failure.
type HeldRead = { stage: string | undefined; answer: (trees: unknown[]) => void; fail: (failure: Error) => void }

// The cdd server as the pane reaches it: each read of the trees waits until the test answers it, and answers the
// practices of the stage chosen when it was asked; the windows the page joins answer at once, and the change log answers
// that nothing changed, then waits until the test says an edit changed the graph.
class SlowTreesServer {
  private readonly waiting: HeldRead[] = []
  private readonly changes: (() => void)[] = []
  private position = 0

  answerReads(): void {
    this.waiting.splice(0).forEach((read) => read.answer(read.stage === 'implementation' ? [tree('clean_engineering')] : [tree('stories'), tree('clean_engineering')]))
  }

  // Answers the read held at index (0 the oldest) with trees, leaving the others held.
  answerRead(index: number, trees: unknown[]): void {
    this.waiting.splice(index, 1)[0]?.answer(trees)
  }

  failReads(failure: string): void {
    this.waiting.splice(0).forEach((read) => read.fail(new Error(failure)))
  }

  // An edit of the session's graph whose answer names no node the pane shows, so the pane reads its trees whole again.
  changeGraph(): void {
    this.position += 1
    this.changes.splice(0).forEach((answer) => answer())
  }

  get readsWaiting(): number {
    return this.waiting.length
  }

  async fetch(url: string, init?: RequestInit): Promise<Response> {
    const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {}
    const payload = await this.answer(operation, body)
    const text = JSON.stringify(payload)
    return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
  }

  private async answer(operation: string, body: Record<string, unknown>): Promise<unknown> {
    if (operation === 'graph_trees') {
      const stage = (body.node_filter as { stage?: string }).stage
      const trees = await new Promise<unknown[]>((answer, fail) => this.waiting.push({ stage, answer, fail }))
      return { trees, files_waiting: [], rebuilt_because: '' }
    }
    if (operation === 'graph_changes_after') return this.changesAfter(body.position as number)
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress' || operation === 'since') return []
    return null
  }

  private async changesAfter(position: number): Promise<unknown> {
    if (position >= this.position) await new Promise<void>((changed) => this.changes.push(changed))
    return { position: this.position, changed: [] }
  }
}

// The Knowledge Graph pane as the guidance page draws it, with the guidance panel's choice given from outside, null
// until the panel has answered it; Retry asks the panel again, which the test counts.
let choose: (nodeFilter: string | null) => void = () => undefined
let panelAskedAgain = 0
function PaneOfPage() {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined))
  const [nodeFilter, setNodeFilter] = useState<string | null>(null)
  choose = setNodeFilter
  return <KnowledgeGraphPane practicesOn="stories,clean_engineering" patternsOn="" nodeFilter={nodeFilter} rulesShownOf={(entry) => entry.rules} nodes={files.nodes} session={files.session} paths={PAGE_FILES} onAskPanelAgain={() => (panelAskedAgain += 1)} />
}

// The pane shown with the trees of the specification stage read.
async function shownWithTrees(server: SlowTreesServer): Promise<void> {
  render(<PaneOfPage />)
  choose('{"stage": "specification"}')
  await waitFor(() => expect(server.readsWaiting).toBe(1))
  server.answerReads()
  await screen.findByRole('button', { name: 'Expand stories' })
}

// The fetch the page calls goes to server for one describe, its timers faked so a test moves the clock, which runs on
// with real time too.
function servedBy(server: SlowTreesServer): void {
  beforeAll(() => {
    vi.useFakeTimers({ shouldAdvanceTime: true })
    vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => server.fetch(url, init)))
  })
  afterAll(() => {
    cleanup()
    vi.unstubAllGlobals()
    vi.useRealTimers()
  })
}

const treeNamed = (name: string) => screen.queryByRole('button', { name: `Expand ${name}` })
const loadView = () => screen.queryByTestId('extraction-progress')

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Render Practice Graph In Practice Explorer', () => {
  describe('The Knowledge Graph shows what it is reading until its trees show', () => {
    const server = new SlowTreesServer()
    servedBy(server)

    it("Given the guidance page opens on checkout-flow's session, and the guidance panel has not yet answered its chosen stages, practices and formats", () => {
      expect(server.readsWaiting).toBe(0)
    })

    it('When the Knowledge Graph pane shows', () => {
      render(<PaneOfPage />)
    })

    it("Then the pane shows it waits for the guidance panel's choice", async () => {
      await waitFor(() => expect(loadView()?.textContent ?? "").toContain("Waiting for the guidance panel's choice"))
    })

    it("And once the panel has answered, it shows it reads the session's graph, with the time it has taken, until the Stories and Clean Engineering trees show", async () => {
      choose('{"stage": "specification"}')
      await waitFor(() => expect(server.readsWaiting).toBe(1))
      await waitFor(() => expect(loadView()?.textContent ?? "").toContain("Reading the session's graph"))
      act(() => vi.advanceTimersByTime(2_000))
      await waitFor(() => expect(loadView()?.textContent ?? "").toMatch(/Reading the session's graph.* · 0:0[2-9]/))
      server.answerReads()
      await screen.findByRole('button', { name: 'Expand stories' })
      expect(loadView()).toBeNull()
    })

    it('But the pane is never empty with no sign while it waits', () => {
      expect(screen.getByRole('button', { name: 'Expand clean_engineering' })).toBeTruthy()
    })
  })

  describe('A tree read again for a new choice shows it is reading', () => {
    const server = new SlowTreesServer()
    servedBy(server)

    it("Given the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees", async () => {
      render(<PaneOfPage />)
      choose('{"stage": "specification"}')
      await waitFor(() => expect(server.readsWaiting).toBe(1))
      server.answerReads()
      await screen.findByRole('button', { name: 'Expand stories' })
    })

    it('When the Person chooses another stage in the guidance panel', async () => {
      choose('{"stage": "implementation"}')
      await waitFor(() => expect(server.readsWaiting).toBe(1))
    })

    it("Then the pane shows it reads the session's graph until the trees of the new choice show", async () => {
      await waitFor(() => expect(loadView()?.textContent ?? "").toContain("Reading the session's graph"))
      server.answerReads()
      await waitFor(() => expect(screen.queryByRole('button', { name: 'Expand stories' })).toBeNull())
      expect(screen.getByRole('button', { name: 'Expand clean_engineering' })).toBeTruthy()
      expect(loadView()).toBeNull()
    })
  })

  describe('The Knowledge Graph stops waiting for a guidance panel that does not answer', () => {
    const server = new SlowTreesServer()
    servedBy(server)

    it("Given the guidance page opens on checkout-flow's session, and the guidance panel has not answered its chosen stages, practices and formats", async () => {
      render(<PaneOfPage />)
      await waitFor(() => expect(loadView()?.textContent ?? '').toContain("Waiting for the guidance panel's choice"))
    })

    it('When 10 seconds pass with no answer from the guidance panel', () => {
      expect(PANEL_WAIT_LIMIT_MS).toBe(10_000)
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
    })

    it('Then the pane stops showing it waits, and says the guidance panel has not answered its choice of stages, practices and formats', async () => {
      await waitFor(() => expect(loadView()).toBeNull())
      expect(screen.getByRole('status').textContent).toContain('The guidance panel has not answered its choice of stages, practices and formats')
    })

    it('And it offers Retry, which asks the guidance panel for its choice again and shows the pane waits for it again', async () => {
      const asked = panelAskedAgain
      screen.getByRole('button', { name: 'Retry' }).click()
      await waitFor(() => expect(loadView()?.textContent ?? '').toContain("Waiting for the guidance panel's choice"))
      expect(panelAskedAgain).toBe(asked + 1)
      expect(screen.queryByRole('button', { name: 'Retry' })).toBeNull()
    })
  })

  describe('A read of the trees that ends without trees says what happened', () => {
    describe('read fails', () => {
      const server = new SlowTreesServer()
      servedBy(server)

      it("Given the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice", async () => {
        render(<PaneOfPage />)
        choose('{"stage": "specification"}')
        await waitFor(() => expect(server.readsWaiting).toBe(1))
      })

      it("When the read fails with the cdd server's error", () => {
        server.failReads('the cdd server did not answer session.graph_trees')
      })

      it('Then the pane stops showing it reads', async () => {
        await waitFor(() => expect(loadView()).toBeNull())
      })

      it("And it says the server's error, with Copy for AI", () => {
        const error = screen.getByTestId('scan-error')
        expect(error.textContent).toContain('the cdd server did not answer session.graph_trees')
        expect(screen.getByRole('button', { name: 'Copy for AI' })).toBeTruthy()
      })
    })

    describe('read holds nothing', () => {
      const server = new SlowTreesServer()
      servedBy(server)

      it("Given the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice", async () => {
        render(<PaneOfPage />)
        choose('{"stage": "specification"}')
        await waitFor(() => expect(server.readsWaiting).toBe(1))
      })

      it('When the read answers no tree', () => {
        server.answerRead(0, [])
      })

      it('Then the pane stops showing it reads', async () => {
        await waitFor(() => expect(loadView()).toBeNull())
      })

      it("And it says the session's graph holds no node of the chosen stages, practices and formats in the files the page lists", async () => {
        await waitFor(() => expect(screen.getByRole('status').textContent).toContain("The session's graph holds no node of the chosen stages, practices and formats in the 2 files the page lists."))
      })
    })
  })

  describe('A read answered after a newer one never shows its trees', () => {
    const server = new SlowTreesServer()
    servedBy(server)

    it("Given the Knowledge Graph pane reads checkout-flow's trees as it opens", async () => {
      render(<PaneOfPage />)
      choose('{"stage": "specification"}')
      await waitFor(() => expect(server.readsWaiting).toBe(1))
    })

    it('And before that read answers, an edit of a node at the top of a practice has the trees read whole again', async () => {
      server.changeGraph()
      await waitFor(() => expect(server.readsWaiting).toBe(2))
    })

    it('When the read after the edit answers, then the read the pane opened with', async () => {
      server.answerRead(1, [tree('stories'), tree('ux')])
      await screen.findByRole('button', { name: 'Expand ux' })
      server.answerRead(0, [tree('stories'), tree('clean_engineering')])
      await waitFor(() => expect(loadView()).toBeNull())
    })

    it('Then the pane shows the trees the read after the edit answered', () => {
      expect(treeNamed('ux')).toBeTruthy()
    })

    it('But never the older trees the first read answered', () => {
      expect(treeNamed('clean_engineering')).toBeNull()
    })
  })

  describe('Trees read whole again after an edit stay shown while they are read', () => {
    const server = new SlowTreesServer()
    servedBy(server)

    it("Given the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees", async () => {
      await shownWithTrees(server)
    })

    it('When an edit of a node at the top of a practice has the trees read whole again', async () => {
      server.changeGraph()
      await waitFor(() => expect(server.readsWaiting).toBe(1))
    })

    it('Then the Stories and Clean Engineering trees stay shown while they are read', () => {
      expect([treeNamed('stories'), treeNamed('clean_engineering')].every(Boolean)).toBe(true)
    })

    it('And the load steps show under them, with the time the read has taken, until it answers', async () => {
      await waitFor(() => expect(loadView()?.textContent ?? '').toContain("Reading the session's graph"))
      act(() => vi.advanceTimersByTime(1_000))
      await waitFor(() => expect(loadView()?.textContent ?? '').toMatch(/ · 0:0[1-9]/))
      expect(treeNamed('stories')!.compareDocumentPosition(loadView()!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
      server.answerReads()
      await waitFor(() => expect(loadView()).toBeNull())
      expect(treeNamed('stories')).toBeTruthy()
    })
  })
})
