/**
 * Render Practice Graph In Practice Explorer, the scenarios of what the Knowledge Graph pane shows while it waits (card
 * 41f445872b18; the person, 2026-12-16: "need some kind of indication when a ui is loading that was weird"): the pane
 * drawn as the guidance page draws it, over a server whose read of the trees waits until the test lets it answer. Run by
 * the guidance panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Render Practice Graph In Practice Explorer (.context/story-map.md, Explore Content With Practice Explorer).
 */
import { act, cleanup, render, screen } from '@testing-library/react'
import { READ_AGAIN_AFTER_FAILURES_MS } from '@cdd/cdd-browser-api'
import { useEffect, useReducer, useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { FailureIconView } from '../../../../panel/apps/guidance_panel/failure-icon-view'
import { GuidancePanel } from '../../../../panel/apps/guidance_panel/guidance-panel'
import { failures } from '../../../../panel/apps/guidance_panel/shared/page-failures'
import { KnowledgeGraphPane, PANEL_WAIT_LIMIT_MS } from '../../../../panel/apps/knowledge_graph/KnowledgeGraphPane'
import { pageApi } from '../../../../panel/apps/guidance_panel/page-api'
import { PageLink } from '../../../../panel/apps/guidance_panel/page-link'
import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'

// The files the page lists, which the Knowledge Graph reads the session's graph for.
const PAGE_FILES = ['.context/story-map.md', 'src/ticket.py']

// A practice's tree as session.graph_trees sends it: its root entry, closed, saying the node types below it.
const TYPES_BELOW: Record<string, string[]> = { stories: ['Epic', 'Story'], clean_engineering: ['Module', 'OoadClass'] }
const tree = (name: string) => ({
  node: { node_id: name, name, type: 'Practice', type_label: 'Practice', practice: name, source: null },
  label: name, children: [], rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 1, files: [], format_groups: [],
  below: { types: TYPES_BELOW[name] ?? [], practices: [name], format_groups: [], files: [], are_files_named: false, is_whole: true },
})

// A read of the trees the server holds until the test answers it: with every practice's tree, read whole, with trees
// the test names, or with a failure.
type HeldRead = { answer: (trees: unknown[]) => void; fail: (failure: Error) => void }

// The cdd server as the pane reaches it: each read of the trees waits until the test answers it, and answers the
// practices of the stage chosen when it was asked; the windows the page joins answer at once, and the change log answers
// that nothing changed, then waits until the test says an edit changed the graph.
class SlowTreesServer {
  private readonly waiting: HeldRead[] = []
  private readonly changes: (() => void)[] = []
  private position = 0

  answerReads(): void {
    this.waiting.splice(0).forEach((read) => read.answer([tree('stories'), tree('clean_engineering')]))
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
      const trees = await new Promise<unknown[]>((answer, fail) => this.waiting.push({ answer, fail }))
      return { trees, files_waiting: [], rebuilt_because: '' }
    }
    if (operation === 'graph_changes_after') return this.changesAfter(body.position as number)
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress') return []
    if (operation === 'since_each') return {}
    return null
  }

  private async changesAfter(position: number): Promise<unknown> {
    if (position >= this.position) await new Promise<void>((changed) => this.changes.push(changed))
    return { position: this.position, changed: [] }
  }
}

// The cdd server as the guidance panel and the pane reach it: checkout-flow and billing to open, each choosing Stories and
// Clean Engineering in the specification stage, with no pattern; the waiting read of a selection never answers, as
// while nobody presses anything elsewhere. The sessions a person can open wait while sessionsHeld until the test lets
// them answer; the chosen stages and practices (guidance-selection) fail while selectionFailure says why; what they show
// (graph-filter) fails while filterFailure says why, and waits while filterHeld until the test lets it answer. The trees
// are SlowTreesServer's.
class PanelServer {
  readonly trees = new SlowTreesServer()
  sessionsHeld = false
  selectionFailure = ''
  filterFailure = ''
  filterHeld = false
  private readonly heldSessions: (() => void)[] = []
  private readonly heldFilters: (() => void)[] = []
  // Each path the panel asked, in order, so a test counts what a press read again.
  readonly asked: string[] = []

  releaseSessions(): void {
    this.sessionsHeld = false
    this.heldSessions.splice(0).forEach((answer) => answer())
  }

  releaseFilters(): void {
    this.filterHeld = false
    this.heldFilters.splice(0).forEach((answer) => answer())
  }

  askedSince(from: number, path: RegExp): number {
    return this.asked.slice(from).filter((each) => path.test(each)).length
  }

  readonly fetch = async (url: string, init?: RequestInit): Promise<Response> => {
    const path = String(url).replace(/^.*\/api/, '')
    const answer = this.panelAnswer(path, init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {})
    if (answer === undefined) return this.trees.fetch(url, init)
    this.asked.push(path)
    if (path.endsWith('/graph-filter')) return this.graphFilter()
    if (path.endsWith('/guidance-selection') && this.selectionFailure) return answered({ error: this.selectionFailure }, 500)
    if (path === '/sessions/show' && this.sessionsHeld) await new Promise<void>((answer) => this.heldSessions.push(answer))
    return answered(await answer)
  }

  private async graphFilter(): Promise<Response> {
    if (this.filterHeld) await new Promise<void>((answer) => this.heldFilters.push(answer))
    if (this.filterFailure) return answered({ error: this.filterFailure }, 500)
    return answered({ stage: 'specification' })
  }

  private panelAnswer(path: string, body: Record<string, unknown>): unknown {
    if (path === '/sessions/show') return { names: ['checkout-flow', 'billing'], open_session: panelSession('checkout-flow') }
    if (path === '/sessions/open') return panelSession(String(body.name))
    if (path === '/pane-layout/show') return { panes: [] }
    if (path.startsWith('/fix-sending/')) return { chat: null, chats: [], sends_directly: false }
    if (/^\/ticket\/.+\/overlay-choices$/.test(path)) return []
    const named = /^\/session\/([^/]+)\/(show|guidance-selection|guidance-selection-after|graph-filter)$/.exec(path)
    if (!named) return undefined
    if (named[2] === 'show') return panelSession(named[1])
    if (named[2] === 'guidance-selection') return CHOSEN
    if (named[2] === 'guidance-selection-after') return new Promise(() => undefined)
    return null
  }
}

// An answer as fetch gives it, read without the timers a real body's stream waits on.
const answered = (payload: unknown, status = 200) => {
  const text = JSON.stringify(payload)
  return { ok: status < 400, status, headers: new Headers(), text: async () => text, json: async () => payload } as unknown as Response
}

const panelSession = (name: string) => ({ name, session_file: name, root: 'C:/dev/checkout-flow', repo_name: 'checkout-flow' })
// The stages, practices and formats each session has chosen: Stories and Clean Engineering in the specification stage.
const CHOSEN = {
  version: 1, is_stage_chosen: true,
  stages: [{ session_file: '', name: 'specification', title: 'Specification', enabled: true }], covered_stages: ['Specification'],
  practices: [['stories', 'Stories'], ['clean_engineering', 'Clean Eng']].map(([key, short_name]) => ({ name: key, session_file: '', short_name, colour: '#888', fidelity_slugs: [], enabled: true, design_view: '' })),
  formats: { session_file: '', every: [], names: [], enabled: [], master: '', leading: [] }, fidelities: [], files_shown: 'session', rules: [], is_cross_file: false, shows_scenarios: true, change_count: 0, changes_mark: '', commands: {},
}

// The Knowledge Graph pane as the guidance page draws it over the page's real guidance panel: what the panel has read is
// handed to the pane each time the panel changes, and Retry asks the panel for what the pane still waits on. The panel's
// error icon is drawn beside it, telling of each failure of the panel's reads, as the page draws it.
function PaneOfPanel({ panel }: { panel: GuidancePanel }) {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined))
  const [, redraw] = useReducer((count: number) => count + 1, 0)
  useEffect(() => panel.onChanged(redraw), [panel])
  return (
    <>
      <FailureIconView failures={failures} />
      <KnowledgeGraphPane practicesOn={panel.selection.practicesOn} patternsOn={panel.patterns.shown?.on ?? null} nodeFilter={panel.selection.graphFilter} rulesCounted={panel.selection.graphCounted} rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={PAGE_FILES} onAskPanelAgain={() => void panel.readMissingChoice()} />
    </>
  )
}

// The guidance page opened over server: its panel opens checkout-flow and the pane shows beside it. The panel's failures
// go to the page's failures, as the page sends them, which its error icon tells of.
async function openedPanel(server: PanelServer): Promise<GuidancePanel> {
  const panel = new GuidancePanel(pageApi, new PageLink(''), (failure, context) => failures.fail(failure, context))
  render(<PaneOfPanel panel={panel} />)
  await act(() => panel.open())
  return panel
}

// The guidance page opening over server, while a read its panel opens with has not answered: the open runs on, and each
// step lets what has answered be drawn with settled.
function openingPanel(): GuidancePanel {
  const panel = new GuidancePanel(pageApi, new PageLink(''), (failure, context) => failures.fail(failure, context))
  render(<PaneOfPanel panel={panel} />)
  void panel.open()
  return panel
}

// The fetch the page calls goes to served for one describe, with fake timers alone: the clock moves only when the test
// moves it, so a wait of 10 seconds is never reached by the time the test itself takes. Each step lets what the page
// has started answer with settled, which waits on promises alone, since waitFor would wait on the faked clock.
function servedBy(served: (url: string, init?: RequestInit) => Promise<Response>): void {
  beforeAll(() => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout', 'setInterval', 'clearInterval', 'Date'] })
    vi.stubGlobal('fetch', vi.fn(served))
  })
  afterAll(() => {
    cleanup()
    vi.unstubAllGlobals()
    vi.useRealTimers()
  })
}

const PANEL_UNANSWERED_SAID = 'The guidance panel has not answered its choice of stages, practices and formats'
const FILTER_FAILED = 'the cdd server is starting again'
const statusSaid = () => screen.queryAllByRole('status').map((status) => status.textContent ?? '').join('\n')
const retry = () => screen.queryByRole('button', { name: 'Retry' })
// Lets every answer the page waits on arrive and be drawn, without moving the clock.
const settled = () => act(async () => {
  for (let turn = 0; turn < 200; turn += 1) await Promise.resolve()
})

// The Knowledge Graph pane as the guidance page draws it, with the guidance panel's choice given from outside, null
// until the panel has answered it.
let choose: (nodeFilter: string | null) => void = () => undefined
function PaneOfPage() {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined))
  const [nodeFilter, setNodeFilter] = useState<string | null>(null)
  choose = setNodeFilter
  return <KnowledgeGraphPane practicesOn="stories,clean_engineering" patternsOn="" nodeFilter={nodeFilter} rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={PAGE_FILES} />
}

// What the guidance panel answers it shows for a stage (GuidanceSelection.graph_filter): the node types of its
// fidelities, which the pane keeps the trees it holds to.
const SPECIFICATION = '{"types": ["Epic", "Story", "Module", "OoadClass"]}'
const IMPLEMENTATION = '{"types": ["Module", "OoadClass"]}'

// The pane shown with the trees of the specification stage read.
async function shownWithTrees(server: SlowTreesServer): Promise<void> {
  render(<PaneOfPage />)
  await act(async () => choose(SPECIFICATION))
  await settled()
  expect(server.readsWaiting).toBe(1)
  server.answerReads()
  await settled()
  expect(treeNamed('stories')).toBeTruthy()
}

const treesServedBy = (server: SlowTreesServer) => servedBy((url, init) => server.fetch(url, init))

const treeNamed = (name: string) => screen.queryByRole('button', { name: `Expand ${name}` })
const loadView = () => screen.queryByTestId('extraction-progress')

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Render Practice Graph In Practice Explorer', () => {
  describe('The Knowledge Graph shows what it is reading until its trees show', () => {
    const server = new SlowTreesServer()
    treesServedBy(server)

    it("Given the guidance page opens on checkout-flow's session, and the guidance panel has not yet answered its chosen stages, practices and formats", () => {
      expect(server.readsWaiting).toBe(0)
    })

    it('When the Knowledge Graph pane shows', () => {
      render(<PaneOfPage />)
    })

    it("Then the pane shows it waits for the guidance panel's choice", async () => {
      await settled()
      expect(loadView()?.textContent ?? '').toContain("Waiting for the guidance panel's choice")
    })

    it("And once the panel has answered, it shows it reads the session's graph, with the time it has taken, until the Stories and Clean Engineering trees show", async () => {
      await act(async () => choose(SPECIFICATION))
      await settled()
      expect(server.readsWaiting).toBe(1)
      expect(loadView()?.textContent ?? '').toContain("Reading the session's graph")
      act(() => vi.advanceTimersByTime(2_000))
      await settled()
      expect(loadView()?.textContent ?? '').toMatch(/Reading the session's graph.* · 0:0[2-9]/)
      server.answerReads()
      await settled()
      expect(treeNamed('stories')).toBeTruthy()
      expect(loadView()).toBeNull()
    })

    it('But the pane is never empty with no sign while it waits', () => {
      expect(screen.getByRole('button', { name: 'Expand clean_engineering' })).toBeTruthy()
    })
  })

  describe('A new choice keeps the trees held and reads none', () => {
    const server = new SlowTreesServer()
    treesServedBy(server)

    it("Given the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees", async () => {
      await shownWithTrees(server)
    })

    it('When the Person chooses another stage in the guidance panel', async () => {
      await act(async () => choose(IMPLEMENTATION))
      await settled()
    })

    it("Then the pane shows the trees of the new choice at once, kept from those it holds, and asks the cdd server for no tree", () => {
      expect(server.readsWaiting).toBe(0)
      expect(treeNamed('stories')).toBeNull()
      expect(treeNamed('clean_engineering')).toBeTruthy()
      expect(loadView()).toBeNull()
    })
  })

  describe('The Knowledge Graph stops waiting for a guidance panel that does not answer', () => {
    const server = new PanelServer()
    servedBy(server.fetch)

    it("Given the guidance page opens on checkout-flow's session, and the guidance panel has not answered its chosen stages, practices and formats", async () => {
      server.filterFailure = FILTER_FAILED
      await openedPanel(server)
      await settled()
      expect(loadView()?.textContent ?? '').toContain("Waiting for the guidance panel's choice")
    })

    it('When 10 seconds pass with no answer from the guidance panel', () => {
      expect(PANEL_WAIT_LIMIT_MS).toBe(10_000)
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
    })

    it('Then the pane stops showing it waits, and says the guidance panel has not answered its choice of stages, practices and formats', async () => {
      await settled()
      expect(loadView()).toBeNull()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
    })

    it('And it offers Retry, which asks the guidance panel for its choice again and shows the pane waits for it again', async () => {
      const from = server.asked.length
      await act(async () => retry()!.click())
      await settled()
      expect(loadView()?.textContent ?? '').toContain("Waiting for the guidance panel's choice")
      await settled()
      expect(server.askedSince(from, /graph-filter$/)).toBe(1)
      expect(retry()).toBeNull()
    })

    it("And when the guidance panel's last read failed, the pane draws no failure, and the failure shows on the guidance panel's error icon", async () => {
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
      await settled()
      const icon = screen.getByRole('button', { name: /^Failures/ })
      expect([statusSaid().includes(PANEL_UNANSWERED_SAID), statusSaid().includes(FILTER_FAILED), icon.getAttribute('aria-label')?.includes(`Reading what the stages, practices and formats show failed: ${FILTER_FAILED}`)]).toEqual([true, false, true])
    })
  })

  describe('Retry reads again only what the guidance panel is missing', () => {
    const server = new PanelServer()
    servedBy(server.fetch)
    let from = 0

    it("Given the guidance panel has read checkout-flow's chosen stages, practices and formats, but its read of what they show failed, and the pane says the panel has not answered", async () => {
      server.filterFailure = FILTER_FAILED
      await openedPanel(server)
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
      await settled()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
    })

    it('When the Person retries twice before the guidance panel answers', async () => {
      server.filterFailure = ''
      server.filterHeld = true
      from = server.asked.length
      await act(async () => retry()!.click())
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
      await settled()
      expect(retry()).toBeTruthy()
      await act(async () => retry()!.click())
    })

    it('Then the guidance panel reads again what the chosen stages, practices and formats show, once, and reads nothing else again', () => {
      expect(server.askedSince(from, /graph-filter$/)).toBe(1)
      expect(server.asked.slice(from)).toEqual(['/session/checkout-flow/graph-filter'])
    })

    it("And once that read answers, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees", async () => {
      server.releaseFilters()
      await settled()
      expect(server.trees.readsWaiting).toBe(1)
      server.trees.answerReads()
      await settled()
      expect(treeNamed('stories')).toBeTruthy()
      expect(treeNamed('clean_engineering')).toBeTruthy()
    })
  })

  describe('A new wait for the guidance panel gets its full 10 seconds', () => {
    const server = new PanelServer()
    servedBy(server.fetch)
    let panel: GuidancePanel

    it("Given the pane said the guidance panel had not answered, and the panel has answered checkout-flow's choice since", async () => {
      server.filterHeld = true
      panel = await openedPanel(server)
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
      await settled()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
      server.releaseFilters()
      await settled()
      expect(server.trees.readsWaiting).toBe(1)
      server.trees.answerReads()
      await settled()
      expect(treeNamed('stories')).toBeTruthy()
    })

    it('When the Person opens another session in the guidance panel', async () => {
      server.filterHeld = true
      await act(() => panel.openNamed('billing'))
    })

    it("Then the pane shows it waits for the guidance panel's choice of the session opened", async () => {
      await settled()
      expect(loadView()?.textContent ?? '').toContain("Waiting for the guidance panel's choice")
      expect(statusSaid()).not.toContain(PANEL_UNANSWERED_SAID)
    })

    it('And it says the guidance panel has not answered only once 10 seconds more pass with no answer', async () => {
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS - 1))
      expect(statusSaid()).not.toContain(PANEL_UNANSWERED_SAID)
      expect(retry()).toBeNull()
      act(() => vi.advanceTimersByTime(1))
      await settled()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
    })
  })

  describe('A read of the trees that ends without trees says what happened', () => {
    describe('read fails', () => {
      const server = new SlowTreesServer()
      treesServedBy(server)

      it("Given the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice", async () => {
        render(<PaneOfPage />)
        await act(async () => choose(SPECIFICATION))
        await settled()
        expect(server.readsWaiting).toBe(1)
      })

      it("When the read fails with the cdd server's error", () => {
        server.failReads('the cdd server did not answer session.graph_trees')
      })

      it('Then the pane stops showing it reads', async () => {
        await settled()
        expect(loadView()).toBeNull()
      })

      it("And it says nothing of the failure, which shows on the guidance panel's error icon with the server's error", () => {
        expect([document.body.textContent?.includes('the cdd server did not answer session.graph_trees'), failures.shown.some((shown) => shown.failure.includes('the cdd server did not answer session.graph_trees'))]).toEqual([false, true])
      })
    })

    describe('read holds nothing', () => {
      const server = new SlowTreesServer()
      treesServedBy(server)

      it("Given the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice", async () => {
        render(<PaneOfPage />)
        await act(async () => choose(SPECIFICATION))
        await settled()
        expect(server.readsWaiting).toBe(1)
      })

      it('When the read answers no tree', () => {
        server.answerRead(0, [])
      })

      it('Then the pane stops showing it reads', async () => {
        await settled()
        expect(loadView()).toBeNull()
      })

      it("And it says the session's graph holds no node of the practices on", async () => {
        await settled()
        expect(screen.getByRole('status').textContent).toContain("The session's graph holds no node of the practices on.")
      })
    })
  })

  describe('A read answered after a newer one never shows its trees', () => {
    const server = new SlowTreesServer()
    treesServedBy(server)

    it("Given the Knowledge Graph pane reads checkout-flow's trees as it opens", async () => {
      render(<PaneOfPage />)
      await act(async () => choose(SPECIFICATION))
      await settled()
      expect(server.readsWaiting).toBe(1)
    })

    it('And before that read answers, an edit of a node at the top of a practice has the trees read whole again', async () => {
      server.changeGraph()
      await settled()
      expect(server.readsWaiting).toBe(2)
    })

    // Each read answers a practice the page has switched on, since the pane shows no other (card 23e0d20ab2a5).
    it('When the read after the edit answers, then the read the pane opened with', async () => {
      server.answerRead(1, [tree('clean_engineering')])
      await settled()
      expect(treeNamed('clean_engineering')).toBeTruthy()
      server.answerRead(0, [tree('stories')])
      await settled()
      expect(loadView()).toBeNull()
    })

    it('Then the pane shows the trees the read after the edit answered', () => {
      expect(treeNamed('clean_engineering')).toBeTruthy()
    })

    it('But never the older trees the first read answered', () => {
      expect(treeNamed('stories')).toBeNull()
    })
  })

  describe('Trees read whole again after an edit stay shown while they are read', () => {
    const server = new SlowTreesServer()
    treesServedBy(server)

    it("Given the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees", async () => {
      await shownWithTrees(server)
    })

    it('When an edit of a node at the top of a practice has the trees read whole again', async () => {
      server.changeGraph()
      await settled()
      expect(server.readsWaiting).toBe(1)
    })

    it('Then the Stories and Clean Engineering trees stay shown while they are read', () => {
      expect([treeNamed('stories'), treeNamed('clean_engineering')].every(Boolean)).toBe(true)
    })

    it('And the load steps show under them, with the time the read has taken, until it answers', async () => {
      await settled()
      expect(loadView()?.textContent ?? '').toContain("Reading the session's graph")
      act(() => vi.advanceTimersByTime(1_000))
      await settled()
      expect(loadView()?.textContent ?? '').toMatch(/ · 0:0[1-9]/)
      expect(treeNamed('stories')!.compareDocumentPosition(loadView()!) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
      server.answerReads()
      await settled()
      expect(loadView()).toBeNull()
      expect(treeNamed('stories')).toBeTruthy()
    })
  })

  // Card 7c6ffce8fefd: a pane whose read answered no tree read the whole trees again on every edit any chat made, 10 to
  // 18 s on this repository's graph.
  describe('An edit while the pane shows no node of the choice asks for no trees again', () => {
    const server = new SlowTreesServer()
    treesServedBy(server)
    const NO_NODE_SAID = "The session's graph holds no node of the practices on."

    it("Given the Knowledge Graph pane says the session's graph holds no node of the practices on", async () => {
      render(<PaneOfPage />)
      await act(async () => choose(SPECIFICATION))
      await settled()
      server.answerRead(0, [])
      await settled()
      expect(screen.getByRole('status').textContent).toContain(NO_NODE_SAID)
    })

    it("When a chat edits a node at the top of a practice in the session's graph", async () => {
      server.changeGraph()
      await settled()
    })

    it('Then the pane asks the cdd server for no trees again', () => {
      expect(server.readsWaiting).toBe(0)
    })

    it("And it still says the session's graph holds no node of the practices on", () => {
      expect(screen.getByRole('status').textContent).toContain(NO_NODE_SAID)
    })
  })

  // Card e7d15976627e: every return to the window read the trees again, seconds each on this repository's graph, though
  // nothing had changed; an edit moves the change log and a choice moves the guidance version, and only those read.
  describe('Coming back to the window reads no tree again', () => {
    const server = new SlowTreesServer()
    treesServedBy(server)

    it("Given the Knowledge Graph app shows the Clean Engineering tree", async () => {
      await shownWithTrees(server)
      expect(treeNamed('clean_engineering')).toBeTruthy()
    })

    it('When the Person leaves the window and comes back to it', async () => {
      act(() => { window.dispatchEvent(new Event('blur')); window.dispatchEvent(new Event('focus')) })
      await settled()
    })

    it('Then the Knowledge Graph app reads none of its trees again, since only an edit moving the change log or a choice moving the guidance version changes what it shows', () => {
      expect(server.readsWaiting).toBe(0)
    })
  })

  describe('A failure the guidance panel has read past is not said', () => {
    const server = new PanelServer()
    servedBy(server.fetch)
    const SELECTION_FAILED = 'Reading the stages and practices failed'
    let from = 0

    it("Given the guidance panel's read of checkout-flow's chosen stages and practices failed, and its read of what they show waits on the cdd server", async () => {
      server.selectionFailure = FILTER_FAILED
      server.filterHeld = true
      await openedPanel(server)
      await settled()
      expect(server.askedSince(0, /guidance-selection$/)).toBe(1)
    })

    it('When the guidance panel reads the chosen stages and practices again and they answer', async () => {
      server.selectionFailure = ''
      from = server.asked.length
      act(() => vi.advanceTimersByTime(READ_AGAIN_AFTER_FAILURES_MS[0]!))
      await settled()
      expect(server.askedSince(from, /graph-filter$/)).toBe(1)
    })

    it('Then once 10 seconds pass with no answer of what they show, the pane says the guidance panel has not answered its choice of stages, practices and formats', async () => {
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS - READ_AGAIN_AFTER_FAILURES_MS[0]!))
      await settled()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
    })

    it('But it does not say the failure of the read that has answered since', () => {
      expect(statusSaid()).not.toContain(SELECTION_FAILED)
    })
  })

  describe('Retry while the guidance panel reads the sessions asks for them once', () => {
    const server = new PanelServer()
    servedBy(server.fetch)
    let panel: GuidancePanel

    it("Given the guidance page opens on checkout-flow's session, and the guidance panel's read of the sessions has not answered for 10 seconds", async () => {
      server.sessionsHeld = true
      panel = openingPanel()
      await settled()
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
      await settled()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
    })

    it('When the Person retries', async () => {
      await act(async () => retry()!.click())
      await settled()
    })

    it('Then the guidance panel waits on the read of the sessions under way and asks for the sessions no second time', () => {
      expect(server.askedSince(0, /^\/sessions\/show$/)).toBe(1)
    })

    it("And once the sessions answer, the guidance panel shows checkout-flow's session", async () => {
      server.releaseSessions()
      await settled()
      expect(panel.session?.name).toBe('checkout-flow')
    })
  })

  describe('Retry reads the chosen stages and practices again when the guidance panel has none', () => {
    const server = new PanelServer()
    servedBy(server.fetch)
    let from = 0

    it("Given the guidance panel opened checkout-flow's session, but its read of the chosen stages and practices failed, and the pane says the panel has not answered", async () => {
      server.selectionFailure = FILTER_FAILED
      await openedPanel(server)
      act(() => vi.advanceTimersByTime(PANEL_WAIT_LIMIT_MS))
      await settled()
      expect(statusSaid()).toContain(PANEL_UNANSWERED_SAID)
    })

    it('When the Person retries', async () => {
      server.selectionFailure = ''
      from = server.asked.length
      await act(async () => retry()!.click())
      await settled()
    })

    it("Then the guidance panel reads checkout-flow's chosen stages and practices again at once", () => {
      expect(server.askedSince(from, /\/guidance-selection$/)).toBe(1)
    })

    it("And once they answer, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees", async () => {
      expect(server.trees.readsWaiting).toBe(1)
      server.trees.answerReads()
      await settled()
      expect(treeNamed('stories')).toBeTruthy()
      expect(treeNamed('clean_engineering')).toBeTruthy()
    })
  })
})
