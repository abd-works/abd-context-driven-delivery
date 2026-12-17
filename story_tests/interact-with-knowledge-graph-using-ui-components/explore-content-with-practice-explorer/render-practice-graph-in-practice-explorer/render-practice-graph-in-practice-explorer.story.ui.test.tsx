/**
 * Render Practice Graph In Practice Explorer, the scenarios of what the Knowledge Graph pane shows while it waits (card
 * 41f445872b18; the person, 2026-12-16: "need some kind of indication when a ui is loading that was weird"): the pane
 * drawn as the guidance page draws it, over a server whose read of the trees waits until the test lets it answer. Run by
 * the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Render Practice Graph In Practice Explorer (.context/story-map.md, Explore Content With Practice Explorer).
 */
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { KnowledgeGraphPane } from '../../../../space/guidance_panel/app/knowledge-graph/KnowledgeGraphPane'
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

// The cdd server as the pane reaches it: each read of the trees waits until the test answers it, and answers the
// practices of the stage chosen when it was asked; the windows the page joins and the change log answer at once.
class SlowTreesServer {
  private readonly waiting: (() => void)[] = []

  answerReads(): void {
    this.waiting.splice(0).forEach((answer) => answer())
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
      await new Promise<void>((answered) => this.waiting.push(answered))
      return { trees: stage === 'implementation' ? [tree('clean_engineering')] : [tree('stories'), tree('clean_engineering')], files_waiting: [], rebuilt_because: '' }
    }
    if (operation === 'graph_changes_after') return (body.position as number) < 0 ? { position: 0, changed: [] } : new Promise(() => undefined)
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress' || operation === 'since') return []
    return null
  }
}

// The Knowledge Graph pane as the guidance page draws it, with the guidance panel's choice given from outside, null
// until the panel has answered it.
let choose: (nodeFilter: string | null) => void = () => undefined
function PaneOfPage() {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined))
  const [nodeFilter, setNodeFilter] = useState<string | null>(null)
  choose = setNodeFilter
  return <KnowledgeGraphPane practicesOn="stories,clean_engineering" patternsOn="" nodeFilter={nodeFilter} rulesShownOf={(entry) => entry.rules} nodes={files.nodes} session={files.session} paths={PAGE_FILES} />
}

const loadView = () => screen.queryByTestId('extraction-progress')

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Render Practice Graph In Practice Explorer', () => {
  describe('The Knowledge Graph shows what it is reading until its trees show', () => {
    const server = new SlowTreesServer()

    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => server.fetch(url, init)))
    })
    afterAll(() => {
      cleanup()
      vi.unstubAllGlobals()
    })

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

    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => server.fetch(url, init)))
    })
    afterAll(() => {
      cleanup()
      vi.unstubAllGlobals()
    })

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
})
