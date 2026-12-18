/**
 * Show Load Steps While Loading, the scenarios the page decides: the Knowledge Graph app reads the cdd server's progress
 * every few hundred milliseconds while it shows (useServerProgress -> ProgressReads.read -> /cdd/progress) and draws the
 * step the load is on, a meter, how long it has run and the log of steps (LoadProgressView), with Force reload in its
 * header (SiteNav). Run by the guidance panel app's vitest. The session's side of a load, what each step reads, is in
 * story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/load-graph-and-show-violations-when-a-session-opens/.
 *
 * Story: Show Load Steps While Loading (.context/story-map.md, Set Up Graph App).
 */
import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { KnowledgeGraphPane } from '../../../../space/guidance_panel/app/knowledge-graph/KnowledgeGraphPane'
import { failures } from '../../../../space/guidance_panel/app/knowledge-graph/graph/graph-page'
import { pageApi } from '../../../../space/guidance_panel/app/page-api'
import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'

// Seed: checkout-flow's graph as session.graph_trees answers it once loaded: the Stories practice holding the story
// Delete Ticket, as the examples table checkout-flow nodes names it.
const CHECKOUT_FLOW = 'checkout-flow'
const DELETE_TICKET = 'Delete Ticket'
const STORIES_TREE = {
  node: { node_id: 'stories', name: 'stories', type: 'Practice', type_label: 'Practice', practice: 'stories', source: null },
  label: 'stories',
  children: [],
  rules: [],
  rule_texts: {},
  metrics: [],
  warnings: [],
  edge: null,
  children_left_out: 1,
}
// Interaction: the steps the cdd server reports, and why a read of its progress fails.
const READING_CLASSES = 'Reading classes'
const REFRESHING_ONE_FILE = 'Refreshing 1 files'
const READING_FILES_3_OF_12 = 'Reading files 3/12'
const CONNECTION_REFUSED = 'Connection refused'
// The status the page's server answers a progress read with when it could not reach the cdd server.
const CDD_SERVER_UNREACHED = 502
// Seconds the load has run when its time shows in minutes and seconds, and how it shows.
const PAST_A_MINUTE_MS = 65_000
const ONE_MINUTE_FIVE = 'Reading classes · 1:05'
// How long reads of the progress must keep failing before the error icon tells it (PROGRESS_FAILING_REPORT_MS).
const FAILING_FOR_MS = 10_000
// The longest a step waits for the page to draw what a read answered: one second of the elapsed count, plus a read.
const DRAWN_WITHIN_MS = 2_500

// The cdd server as the pane reaches it: the trees held until released, the progress it reports, or a failing read.
class LoadingServer {
  progress: string[] = []
  progressFails = 0
  progressFailsAlways = false
  treesAsked = 0
  private release: () => void = () => undefined
  private held: Promise<void> = Promise.resolve()

  holdTrees(): void {
    this.held = new Promise((resolve) => {
      this.release = resolve
    })
  }

  releaseTrees(): void {
    this.release()
  }

  fetched = vi.fn(async (url: string, init?: RequestInit) => {
    const operation = (String(url).split('/').pop() ?? '').replace(/-/g, '_')
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {}
    if (operation === 'progress' && (this.progressFailsAlways || this.progressFails > 0)) {
      this.progressFails = Math.max(0, this.progressFails - 1)
      // The page's server answers that it could not reach the cdd server, as it answers a progress read the cdd server
      // refused: a read that got no answer at all is sent again at once (PageApi.sentThroughRestart), so only an answer
      // of failure is one failed read.
      const refused = JSON.stringify({ error: CONNECTION_REFUSED })
      return { ok: false, status: CDD_SERVER_UNREACHED, headers: new Headers(), text: async () => refused, json: async () => JSON.parse(refused) }
    }
    const payload = await this.answer(operation, body, String(url))
    const serialized = JSON.stringify(payload)
    return { ok: true, text: async () => serialized, json: async () => payload }
  })

  private async answer(operation: string, body: Record<string, unknown>, url: string): Promise<unknown> {
    if (operation === 'progress') return this.progress.map((message) => ({ tool: 'session.graph_trees', message }))
    if (operation === 'graph_trees') {
      this.treesAsked += 1
      await this.held
      return { trees: [STORIES_TREE], files_waiting: [], rebuilt_because: '' }
    }
    if (operation === 'graph_branch') return { ...STORIES_TREE, children: [{ ...STORIES_TREE, node: { ...STORIES_TREE.node, node_id: 'story-delete-ticket', name: DELETE_TICKET, type: 'Story', type_label: 'Story' }, label: DELETE_TICKET, children_left_out: 0 }], children_left_out: 0 }
    if (operation === 'graph_changes_after') return (body.position as number) < 0 ? { position: 0, changed: [] } : new Promise(() => undefined)
    if (operation === 'filter_choices') return { node_types: [], offered_node_types: [], relationships: ['contains'], rules: [] }
    if (operation === 'show' && url.includes('/file-comments/')) return { session_file: '', comments: [], subject_comments: [], not_sent_count: 0, processed_count: 0 }
    if (operation === 'new_window_id') return `${String(body.kind)}-000001`
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'since_each') return {}
    return 'ok'
  }
}

// The Knowledge Graph app as the guidance page draws it for checkout-flow, with the Stories practice on.
function KnowledgeGraphApp() {
  const [files] = useState(() => new FilesPage(pageApi, linkTo(CHECKOUT_FLOW), () => undefined, () => undefined))
  return <KnowledgeGraphPane practicesOn="stories" patternsOn="" nodeFilter="{}" rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={['.context']} />
}

function opened(server: LoadingServer): void {
  vi.stubGlobal('fetch', server.fetched)
  render(<KnowledgeGraphApp />)
}

const forceReload = () => screen.getByRole('button', { name: 'Force reload' }) as HTMLButtonElement
const treesShown = () => screen.findByRole('button', { name: 'Expand stories' }, { timeout: DRAWN_WITHIN_MS })
const loadLog = () => screen.findByTestId('loading-log', {}, { timeout: DRAWN_WITHIN_MS })
const failuresTold = () => failures.shown.map((shown) => shown.failure)

function closed(): void {
  cleanup()
  vi.unstubAllGlobals()
  vi.useRealTimers()
}

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Show Load Steps While Loading', () => {
  describe('The Knowledge Graph app shows the step the load is on', () => {
    const server = new LoadingServer()
    afterAll(closed)

    it("Given checkout-flow's graph is not loaded yet", () => {
      server.holdTrees()
      server.progress = [READING_CLASSES]
    })

    it('When the Person opens the Knowledge Graph app', () => {
      opened(server)
    })

    it('Then the Knowledge Graph app shows the load step the cdd server reports and how long it has run', async () => {
      const progress = await screen.findByTestId('extraction-progress', {}, { timeout: DRAWN_WITHIN_MS })
      await waitFor(() => expect(progress.querySelector('.query-now')?.textContent).toMatch(/^Reading classes · 0:0[1-9]$/), { timeout: DRAWN_WITHIN_MS })
    })

    it('And shows the practice trees once the load ends', async () => {
      server.releaseTrees()
      await treesShown()
    })
  })

  describe('The load steps show under the tree while the graph is read again', () => {
    const server = new LoadingServer()
    afterAll(closed)

    it("Given the Knowledge Graph app shows checkout-flow's practice trees", async () => {
      opened(server)
      await treesShown()
    })

    it('When the Person presses Force reload, and the cdd server reports the step Refreshing 1 files', async () => {
      server.holdTrees()
      server.progress = [REFRESHING_ONE_FILE]
      fireEvent.click(forceReload())
    })

    it('Then the Knowledge Graph app shows the practice trees at the top of the pane, where they were, and the log of load steps under them', async () => {
      const progress = await screen.findByTestId('extraction-progress', {}, { timeout: DRAWN_WITHIN_MS })
      const tree = screen.getByRole('button', { name: 'Expand stories' })
      expect(tree.compareDocumentPosition(progress) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
      server.releaseTrees()
    })
  })

  describe('Force reload is offered again only once the load ends', () => {
    const server = new LoadingServer()
    afterAll(closed)

    it("Given the Knowledge Graph app reads checkout-flow's graph, the cdd server on the step Reading classes", async () => {
      server.holdTrees()
      server.progress = [READING_CLASSES]
      opened(server)
      await waitFor(() => expect((screen.queryByTestId('loading-log')?.textContent ?? '')).toContain(READING_CLASSES), { timeout: DRAWN_WITHIN_MS })
    })

    it('When the Person wants to force a reload while that load runs', () => {
      expect(server.treesAsked).toBe(1)
    })

    it("Then Force reload in the pane's header cannot be pressed while the load runs", () => {
      expect(forceReload().disabled).toBe(true)
    })

    it('And Force reload can be pressed again once the practice trees show', async () => {
      server.releaseTrees()
      await treesShown()
      await waitFor(() => expect(forceReload().disabled).toBe(false))
    })
  })

  describe('A meter fills as the cdd server counts the steps of the load', () => {
    const server = new LoadingServer()
    afterAll(closed)

    it("Given checkout-flow's graph is not loaded yet", () => {
      server.holdTrees()
    })

    it('When the Person opens the Knowledge Graph app, and the cdd server reports the step Reading files 3/12', () => {
      server.progress = [READING_FILES_3_OF_12]
      opened(server)
    })

    it('Then the Knowledge Graph app shows a meter at step 3 of 12 under the step Reading files 3/12', async () => {
      const meter = await screen.findByTestId('load-meter', {}, { timeout: DRAWN_WITHIN_MS })
      const step = screen.getByTestId('extraction-progress').querySelector('.query-now')!
      expect([meter.getAttribute('aria-valuenow'), meter.getAttribute('aria-valuemax'), step.compareDocumentPosition(meter) & Node.DOCUMENT_POSITION_FOLLOWING ? 'under' : 'above']).toEqual(['3', '12', 'under'])
      server.releaseTrees()
    })
  })

  describe('A load that runs past a minute shows its time in minutes and seconds', () => {
    const server = new LoadingServer()
    afterAll(closed)

    it("Given the Knowledge Graph app reads checkout-flow's graph, the cdd server on the step Reading classes", async () => {
      vi.useFakeTimers({ toFake: ['Date'] })
      server.holdTrees()
      server.progress = [READING_CLASSES]
      opened(server)
      await screen.findByTestId('extraction-progress', {}, { timeout: DRAWN_WITHIN_MS })
    })

    it('When the load has run for 65 seconds', () => {
      vi.setSystemTime(Date.now() + PAST_A_MINUTE_MS)
    })

    it('Then the Knowledge Graph app shows Reading classes · 1:05', async () => {
      await waitFor(() => expect(screen.getByTestId('extraction-progress').querySelector('.query-now')?.textContent).toBe(ONE_MINUTE_FIVE), { timeout: DRAWN_WITHIN_MS })
      server.releaseTrees()
    })
  })

  describe('One failed read of the load steps is written in the log', () => {
    const server = new LoadingServer()
    let toldBefore: string[] = []
    afterAll(closed)

    it("Given the Knowledge Graph app reads checkout-flow's graph", () => {
      toldBefore = failuresTold()
      server.holdTrees()
      opened(server)
    })

    it('When one read of the cdd server\'s progress fails with the reason Connection refused', () => {
      server.progressFails = 1
    })

    it('Then the log of load steps holds error: Progress check failed: Connection refused', async () => {
      await waitFor(async () => expect((await loadLog()).textContent).toContain(`error: Progress check failed: ${CONNECTION_REFUSED}`), { timeout: DRAWN_WITHIN_MS })
    })

    it("And the guidance panel's error icon tells no failure", () => {
      expect(failuresTold().filter((failure) => !toldBefore.includes(failure))).toEqual([])
      server.releaseTrees()
    })
  })

  describe('Reads of the load steps that fail for 10 seconds are told on the error icon', () => {
    const server = new LoadingServer()
    beforeAll(() => vi.useFakeTimers({ toFake: ['Date'] }))
    afterAll(closed)

    // Card 17d7688e8ff0: the load steps are read only while the pane shows a load, never on a still page.
    it("Given the Knowledge Graph app is loading checkout-flow's graph, and shows its load steps", async () => {
      server.holdTrees()
      opened(server)
      await loadLog()
    })

    it("When every read of the cdd server's progress fails with the reason Connection refused for 10 seconds", async () => {
      server.progressFailsAlways = true
      await waitFor(() => expect(server.fetched.mock.calls.some(([url]) => String(url).endsWith('/progress'))).toBe(true))
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 500))
      })
      vi.setSystemTime(Date.now() + FAILING_FOR_MS)
    })

    it("Then the guidance panel's error icon tells The Graph app did not read the cdd server's progress: Connection refused", async () => {
      await waitFor(() => expect(failuresTold()).toContain(`The Graph app did not read the cdd server's progress: ${CONNECTION_REFUSED}`), { timeout: DRAWN_WITHIN_MS })

      server.releaseTrees()
    })
  })
})
