/**
 * Show KG App As Pane, the scenario of the Knowledge Graph app drawn in its pane under the guidance panel: the trees of
 * the practices the panel has on, and none of the filters, lists, switches and bars it drew on its own page. The pane is
 * drawn as the guidance page draws it, in its PaneView, with the guidance panel's practices given from outside; the cdd
 * server answers the trees of three practices, so the pane keeping only the panel's two shows. Run by the guidance panel
 * app's vitest. Walked by hand on the live page on 2026-12-19 at 5dc622551
 * (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-kg-app-as-pane). Its own file,
 * beside show-kg-app-as-pane.story.ui.test.tsx, because that one runs in node, where the page's Vite config loads.
 *
 * Story: Show KG App As Pane (.context/story-map.md, Show Every UI As A Pane).
 */
import { cleanup, render, screen, waitFor, within } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { KnowledgeGraphPane } from '../../../../../panel/apps/knowledge_graph/KnowledgeGraphPane'
import { pageApi } from '../../../../../panel/apps/guidance_panel/page-api'
import { FilesPage } from '../../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { PaneView } from '@panes-web/pane-view'

// The files the page lists, which the Knowledge Graph reads the session's graph for.
const PAGE_FILES = ['.context/story-map.md', 'src/ticket.py', '.context/ux/ux.json']

// A practice's tree as session.graph_trees sends it: its root entry, closed.
const tree = (name: string) => ({
  node: { node_id: name, name, type: 'Practice', type_label: 'Practice', practice: name, source: null },
  label: name, children: [], rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 1, violation_total: 0,
})

// The cdd server as the pane reaches it: the session's graph holds Stories, UX and Clean Engineering, and every read of
// the trees answers all three; the windows hub lists the pane's window the parent once it joins, and the change log
// answers that nothing changed, then waits.
const joined = new Set<string>()
async function answered(url: string, init?: RequestInit): Promise<Response> {
  const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
  const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {}
  const payload = await answerOf(operation, body)
  const text = JSON.stringify(payload)
  return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
}

async function answerOf(operation: string, body: Record<string, unknown>): Promise<unknown> {
  if (operation === 'graph_trees') return { trees: ['stories', 'ux', 'clean_engineering'].map(tree), files_waiting: [], rebuilt_because: '' }
  if (operation === 'graph_changes_after') return (body.position as number) < 0 ? { position: 0, changed: [] } : new Promise(() => undefined)
  if (operation === 'new_window_id') return `${String(body.kind)}-000001`
  if (operation === 'join') joined.add(String(body.window))
  if (['join', 'leave', 'choose_sync', 'publish'].includes(operation)) return { version: 0, windows: [...joined].map((window) => ({ window, kind: 'knowledge-graph', title: 'Knowledge Graph', sync: 'parent', next_sync: 'child' })) }
  if (operation === 'progress') return []
  if (operation === 'since_each') return {}
  return null
}

// The Knowledge Graph pane as the guidance page draws it in its PaneView, the guidance panel having Stories and Clean
// Engineering on, and UX, DDD and BDD off.
function KnowledgeGraphUnderPanel() {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('graph-fixes'), () => undefined, () => undefined))
  return (
    <PaneView pane={{ kind: 'knowledge-graph', title: 'Knowledge Graph', is_in_app: true, is_on: true, is_parent: true, width: 1 }} onMakeParent={() => undefined} onTurnOff={() => undefined}>
      <KnowledgeGraphPane practicesOn="stories,clean_engineering" patternsOn="" nodeFilter="{}" rulesCounted="" rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={PAGE_FILES} />
    </PaneView>
  )
}

const head = () => document.querySelector<HTMLElement>('.pane-head')!
const body = () => document.querySelector<HTMLElement>('.pane-ui')!
// What a button says to a person: its label when it has one, else its words.
const said = (button: HTMLElement) => button.getAttribute('aria-label') ?? button.textContent ?? ''

describe('Show KG App As Pane', () => {
  describe("Show the Knowledge Graph app under the panel with the panel's practices", () => {
    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn(answered))
    })
    afterAll(() => {
      cleanup()
      vi.unstubAllGlobals()
    })

    it('Given the guidance panel is open on the repo abd-cdd', () => undefined)

    it("And that repo's session graph-fixes is open, with Stories and Clean Engineering on and UX, DDD and BDD off", () => undefined)

    it('And the Knowledge Graph app pane is on', () => undefined)

    it('When the Person opens the guidance page', async () => {
      render(<KnowledgeGraphUnderPanel />)
      await screen.findByRole('button', { name: 'Practice clean_engineering' })
    })

    it('Then the Knowledge Graph app shows below the guidance panel the practice trees of Stories and Clean Engineering only, the practices the panel has on', () => {
      const shown = ['stories', 'ux', 'clean_engineering'].filter((practice) => within(body()).queryByRole('button', { name: `Practice ${practice}` }) !== null)
      expect(shown).toEqual(['stories', 'clean_engineering'])
    })

    it('But it draws no Filters button, no site navigation and no list of connectors, no source of a node, which the Content Viewer shows, no practice, pattern, node type or rules list, no Violations switch, no session choice, no failure toasts and no sync bar of its own', async () => {
      // Its header holds its title's actions alone: Force reload, the pane's sync toggle and the close button, as every
      // pane's header does; its body holds the tree alone, each button of it an entry's.
      await waitFor(() => within(head()).getByRole('button', { name: /^Sync this window/ }))
      const headed = within(head()).getAllByRole('button').map(said).map((name) => name.replace(/^Sync this window: .*/, 'sync'))
      const others = within(body()).queryAllByRole('button').filter((button) => !button.closest('.tree-row')).map(said)
      expect([headed, others, within(body()).queryAllByRole('combobox'), within(body()).queryAllByRole('checkbox'), within(body()).queryAllByRole('link'), screen.queryAllByRole('alert')]).toEqual([['Force reload', 'sync', 'Turn off Knowledge Graph'], [], [], [], [], []])
    })
  })
})
