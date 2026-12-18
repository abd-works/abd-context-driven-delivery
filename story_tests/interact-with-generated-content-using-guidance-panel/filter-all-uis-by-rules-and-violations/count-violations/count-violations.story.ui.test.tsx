/**
 * Count Violations, the scenario of the Knowledge Graph counting again when the Person chooses another stage (card
 * c77daee41733): the Knowledge Graph pane drawn as the guidance page draws it, with every file shown, so the guidance
 * panel's graph filter holds only the node types the stages chosen write. Run by the guidance
 * panel app's vitest, which this file's imports reach through the app's aliases.
 *
 * It proves the page's part only: the pane reads its trees again when a stage adds node types the tree does not hold,
 * the counts of its entries alone when only what the panel counts changes (card 23e0d20ab2a5), and draws the totals the
 * read answers. The totals here are written by the test as
 * session.graph_trees and session.graph_violation_totals would answer them; that the
 * session counts them right, each violation once on its practice, is proven by the domain tier of this story
 * (count-violations.story.domain.spec.py), which counts them on a real live graph.
 *
 * Story: Count Violations (.context/story-map.md, Filter All UIs By Rules And Violations).
 */
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { KnowledgeGraphPane } from '../../../../panel/apps/guidance_panel/knowledge-graph/KnowledgeGraphPane'
import { pageApi } from '../../../../panel/apps/guidance_panel/page-api'
import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'

// The files the page lists, which the Knowledge Graph reads the session's graph for.
const PAGE_FILES = ['.context/story-map.md', 'src/ticket.py']

// Every file shown: the graph filter the guidance panel answers, as session.graph_filter does, the node types the stages
// chosen write; with Implementation beside Discovery, the classes of the code too.
const DISCOVERY_SHOWN = JSON.stringify({ types: ['Epic', 'Module', 'Package', 'Story', 'SubEpic'] })
const IMPLEMENTATION_SHOWN = JSON.stringify({ types: ['Epic', 'Module', 'OoadClass', 'Operation', 'Package', 'Story', 'SubEpic'] })

// What the guidance panel counts, collection by collection, as GuidancePanel.graphCounted says it: with Discovery alone,
// the Stories story map's 2; with Implementation beside it, the Clean Engineering code's 1 too.
const DISCOVERY_COUNTED = 'stories/story_map:2'
const IMPLEMENTATION_COUNTED = 'stories/story_map:2\nclean_engineering:0\nclean_engineering/code:1'

// A practice's tree as session.graph_trees sends it: its root entry, closed, with the violations under it added up.
const tree = (name: string, violationTotal: number) => ({
  node: { node_id: name, name, type: 'Practice', type_label: 'Practice', practice: name, source: null },
  label: name, children: [], rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 1, violation_total: violationTotal,
})

// A class of the Clean Engineering tree, as session.graph_branch sends it under the practice's root.
const ticketClass = (violationTotal: number) => ({
  ...tree('Ticket', violationTotal),
  node: { node_id: 'Ticket', name: 'Ticket', type: 'OoadClass', type_label: 'Class', practice: 'clean_engineering', source: null },
  children_left_out: 0,
})

// The cdd server as the pane reaches it: each read of the trees, and of the counts, answers the totals the test sets as
// the stages change, standing in for what the session counts (the domain tier proves the counting); the Clean
// Engineering tree opens to the class Ticket; the windows the page joins answer at once, and the change log answers that
// nothing changed, then waits. It counts each read of a tree or a branch, and each read of the counts.
class CountingServer {
  totals: Record<string, number> = { stories: 2, clean_engineering: 0, Ticket: 0 }
  reads = 0
  countReads = 0

  async fetch(url: string, init?: RequestInit): Promise<Response> {
    const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
    const payload = await this.answer(operation, init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {})
    const text = JSON.stringify(payload)
    return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
  }

  private async answer(operation: string, body: Record<string, unknown>): Promise<unknown> {
    if (operation === 'graph_trees') {
      this.reads += 1
      return { trees: ['stories', 'clean_engineering'].map((name) => tree(name, this.totals[name])), files_waiting: [], rebuilt_because: '' }
    }
    if (operation === 'graph_branch') {
      this.reads += 1
      return { ...tree(String(body.node_id), this.totals[String(body.node_id)]), children: [ticketClass(this.totals.Ticket)], children_left_out: 0 }
    }
    if (operation === 'graph_violation_totals') {
      this.countReads += 1
      return Object.fromEntries((body.node_ids as string[]).map((nodeId) => [nodeId, this.totals[nodeId] ?? 0]))
    }
    if (operation === 'graph_changes_after') return new Promise(() => undefined)
    if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [] }
    if (operation === 'progress') return []
    if (operation === 'since_each') return {}
    return body && null
  }
}

// The Knowledge Graph pane as the guidance page draws it, with the guidance panel's graph filter and what it counts
// given from outside.
let count: (rulesCounted: string, nodeFilter?: string) => void = () => undefined
function PaneOfPage({ shown = DISCOVERY_SHOWN }: { shown?: string }) {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined))
  const [panel, setPanel] = useState({ rulesCounted: DISCOVERY_COUNTED, nodeFilter: shown })
  count = (rulesCounted, nodeFilter) => setPanel((before) => ({ rulesCounted, nodeFilter: nodeFilter ?? before.nodeFilter }))
  return <KnowledgeGraphPane practicesOn="stories,clean_engineering" patternsOn="" nodeFilter={panel.nodeFilter} rulesCounted={panel.rulesCounted} rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={PAGE_FILES} />
}

const rowOf = (name: string) => (screen.queryByRole('button', { name: `Expand ${name}` }) ?? screen.getByText(name)).closest('.tree-row') as HTMLElement
// The count a person sees on a practice's root, without the words only a screen reader reads; null with none.
const totalOn = (name: string) => within(rowOf(name)).queryByTestId('tree-violation-total')?.querySelector('[aria-hidden="true"]')?.textContent ?? null

describe('Count Violations', () => {
  describe('The Knowledge Graph counts again when the Person chooses another stage', () => {
    const server = new CountingServer()
    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => server.fetch(url, init)))
    })
    afterAll(() => {
      cleanup()
      vi.unstubAllGlobals()
    })

    it("Given checkout-flow's live graph holds 2 violations of the Stories story map's rules and 1 of the Clean Engineering code's, every file shows, and the Knowledge Graph app counts 2 on Stories and none on Clean Engineering while the Person has the Discovery stage alone chosen", async () => {
      render(<PaneOfPage />)
      await screen.findByRole('button', { name: 'Expand stories' })
      expect([totalOn('stories'), totalOn('clean_engineering'), server.reads]).toEqual(['2', null, 1])
    })

    it('When the Person chooses the Implementation stage beside Discovery in the guidance panel', () => {
      server.totals = { stories: 2, clean_engineering: 1, Ticket: 1 }
      count(IMPLEMENTATION_COUNTED, IMPLEMENTATION_SHOWN)
    })

    it('Then the Knowledge Graph app reads its practice trees again for the node types Implementation adds, every branch it holds read in place, and reads the counts of its entries again, though every file still shows, and Clean Engineering counts 1, the same count as the session gives the practice', async () => {
      // The node types Implementation adds are not in the tree held, so the trees are read again, which count their
      // entries; no branch is open, so no branch is read.
      await waitFor(() => expect(totalOn('clean_engineering')).toBe('1'))
      expect(server.reads).toBe(2)
    })

    it('And the practices count the 3 violations between them, each on the one practice whose node holds it, as the session\'s counts of the practices add up to', () => {
      // The pane draws each total it was sent on its own root, none dropped or added; the domain tier proves the totals.
      expect(Number(totalOn('stories')) + Number(totalOn('clean_engineering'))).toBe(3)
    })
  })

  describe('Rules turned on or off reads only the counts of the Knowledge Graph', () => {
    const server = new CountingServer()
    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn((url: string, init?: RequestInit) => server.fetch(url, init)))
    })
    afterAll(() => {
      cleanup()
      vi.unstubAllGlobals()
    })

    it("Given the Person has a branch of checkout-flow's Clean Engineering tree open in the Knowledge Graph app, with Rules off", async () => {
      render(<PaneOfPage shown={IMPLEMENTATION_SHOWN} />)
      ;(await screen.findByRole('button', { name: 'Expand clean_engineering' })).click()
      expect(await screen.findByText('Ticket')).toBeTruthy()
    })

    it('When the Person turns Rules on in the guidance panel, or a check of the rules ends and changes the counts', () => {
      server.totals = { stories: 2, clean_engineering: 1, Ticket: 1 }
      count(IMPLEMENTATION_COUNTED)
    })

    it("Then the Knowledge Graph app reads each entry's count of violations again and draws it, and reads none of its practice trees again", async () => {
      await waitFor(() => expect(totalOn('Ticket')).toBe('1'))
      expect([server.countReads, server.reads]).toEqual([1, 2])
    })

    it('And every branch the Person had open stays open where it was', () => {
      expect([screen.queryByRole('button', { name: 'Collapse clean_engineering' }) !== null, screen.queryByTestId('tree-opening')]).toEqual([true, null])
    })
  })
})
