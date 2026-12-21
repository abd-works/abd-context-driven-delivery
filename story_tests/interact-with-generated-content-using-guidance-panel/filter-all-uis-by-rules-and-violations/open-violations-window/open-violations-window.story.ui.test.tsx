/**
 * Open Violations Window, the page's part of three scenarios (card afdf2cc92a79, the person, 2026-12-17: "we dont need a
 * list box for the stages at top ... just total number per fidelity toggled on! click from kg should open violation
 * panel! violations needs same functionality as violations report on kanban board with a fix button that reuses the chat
 * comment functionality"):
 *
 * - each fidelity the Person chose shows its own count on its practice's chip, with no list to open first;
 * - a count in the Knowledge Graph opens its practice's violations, over every fidelity chosen, in the right panel;
 * - Fix on a violation in the right panel sends it through the chat's comments (Comments.fix), as the Content
 *   Viewer's Fix rule does, and says Sent to chat.
 *
 * The session's answers are written here as session.graph_trees and session.open_report answer them; that the session
 * counts and reports them right is the domain tier's (open-violations-window.story.domain.spec.py). Run by the guidance
 * panel app's vitest, which reaches this file's imports through the app's aliases.
 *
 * Story: Open Violations Window (.context/story-map.md, Filter All UIs By Rules And Violations).
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useState } from 'react'
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import type { ViolationData } from '../../../../harness/graph/web/generated/graph'
import type { GuidanceSelectionData, ViolationsReportData } from '../../../../space/session/web/generated/session'
import { GuidanceSelectionView } from '@session-practices-web/guidance-selection-view'

import { KnowledgeGraphPane } from '../../../../panel/apps/knowledge_graph/KnowledgeGraphPane'
import { pageApi } from '../../../../panel/apps/guidance_panel/page-api'
import { RightPanel } from '../../../../panel/apps/guidance_panel/right-panel'
import { RightPanelView } from '../../../../panel/apps/guidance_panel/right-panel-view'
import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'

const STORY_MAP = '.context/story-map.md'
const SCENARIOS = 'story_tests/manage-tickets/manage_tickets_story.test.md'

const broken = (rule: string, location: string, line: number): ViolationData => ({ rule, practice: 'stories', node_id: `${location}:${line}`, subject: '', location, line, end_line: line, message: `${rule} at ${line}`, severity: 'error', scope: '', source: [] })

// Each Stories fidelity's violations, the story map's 2, the scenarios' 1, and none of the practice's shared rules, and
// the report Session.open_report answers for the fidelities asked: one fidelity's under its own title, several under the
// practice's.
const VIOLATIONS: Record<string, ViolationData[]> = {
  '': [],
  story_map: [broken('epic-has-more-than-one-child', STORY_MAP, 4), broken('epic-has-more-than-one-child', STORY_MAP, 12)],
  scenarios: [broken('scenario-has-a-then', SCENARIOS, 7)],
}
const reportOf = (fidelities: string[]): ViolationsReportData => ({
  practice: 'stories',
  fidelities,
  title: fidelities.length === 1 ? `stories ${fidelities[0].replace('_', ' ') || 'shared rules'}` : 'stories',
  violations: fidelities.flatMap((fidelity) => VIOLATIONS[fidelity]),
  files_listed: fidelities.length,
  files_read: fidelities.length,
  problems: [],
})

// The guidance selection the session answers with Discovery and Specification chosen and Stories on.
const SELECTION = {
  stages: [{ session_file: '', name: 'Discovery', title: 'Discovery', enabled: true }, { session_file: '', name: 'Specification', title: 'Specification', enabled: true }],
  practices: [{ name: 'stories', session_file: '', short_name: 'Stories', colour: '', fidelity_slugs: [], enabled: true, design_view: '' }],
  violation_counts: { stories: 3 },
  formats: { session_file: '', every: [], names: [], enabled: [], master: '', leading: [] },
  rules: [
    { key: 'stories', is_on: false, violation_count: 0, rules: [] },
    { key: 'stories/story_map', is_on: false, violation_count: 2, rules: [{ slug: 'epic-has-more-than-one-child', is_on: true, body: '' }] },
    { key: 'stories/scenarios', is_on: false, violation_count: 1, rules: [{ slug: 'scenario-has-a-then', is_on: true, body: '' }] },
  ],
  files_shown: 'session',
  is_cross_file: false,
  shows_scenarios: true,
} as unknown as GuidanceSelectionData

// The page as the right panel reaches it: the session answers each report asked for, or holds it while reading is set,
// the cdd server's progress tells one more of the steps in told each time it is read, and the session's comments send
// each fix asked of them (SessionComments.fix, which calls comments.fix on the comments of the chat chosen).
function pageOf({ told = [] as string[], reading = false } = {}) {
  const asked: string[][] = []
  const fixed: string[][] = []
  let read = 0
  const page = {
    session: { openReport: async (_practice: string, fidelities: string[]) => { asked.push(fidelities); return reading ? new Promise(() => undefined) : reportOf(fidelities) } },
    sessionComments: { fix: async (path: string, rule: string) => { fixed.push([path, rule]); return true } },
    api: { post: async (path: string) => (path === '/cdd/progress' ? told.slice(0, ++read).map((message) => ({ tool: 'session.open_report', message })) : null) },
    openViolation: async () => undefined,
  } as unknown as FilesPage
  return { page, asked, fixed }
}

// A practice's tree as session.graph_trees sends it: its root, closed, with the violations under it added up.
const tree = (name: string, violationTotal: number) => ({
  node: { node_id: name, name, type: 'Practice', type_label: 'Practice', practice: name, source: null },
  label: name, children: [], rules: [], rule_texts: {}, metrics: [], warnings: [], edge: null, children_left_out: 1, violation_total: violationTotal,
})

async function answered(url: string): Promise<Response> {
  const operation = String(url).split('/').pop()?.replace(/-/g, '_') ?? ''
  const payload: unknown = operation === 'graph_trees' ? { trees: [tree('stories', 3)], files_waiting: [], rebuilt_because: '' }
    : operation === 'graph_changes_after' ? await new Promise(() => undefined)
    : ['join', 'leave', 'choose_sync', 'publish'].includes(operation) ? { version: 0, windows: [] }
    : operation === 'progress' ? [] : operation === 'since_each' ? {} : null
  const text = JSON.stringify(payload)
  return { ok: true, status: 200, text: async () => text, json: async () => payload } as Response
}

// The Knowledge Graph pane and the right panel as the guidance page draws them: a press on a count opens the practice's
// violations over every fidelity the guidance panel counts for it.
function GraphAndRightPanel({ panel }: { panel: RightPanel }) {
  const [files] = useState(() => new FilesPage(pageApi, linkTo('checkout-flow'), () => undefined, () => undefined))
  return (
    <>
      <KnowledgeGraphPane practicesOn="stories" patternsOn="" nodeFilter="{}" rulesShownOf={(entry) => entry.rules} nodes={files.nodes} tree={files.tree} session={files.session} paths={[STORY_MAP]} onOpenViolations={(practice) => void panel.openPractice(practice, ['', 'story_map', 'scenarios'])} />
      <RightPanelView panel={panel} files={null} />
    </>
  )
}

const listed = () => within(screen.getByRole('complementary')).getAllByRole('listitem')

describe('Open Violations Window', () => {
  afterEach(cleanup)

  describe('The practice chip shows one count of the violations of every fidelity the Person chose', () => {
    it("Given the Person chose the Discovery and Specification stages and the Stories practice, and the live graph holds 2 violations of the story map's rules and 1 of the scenarios' rules", () => {
      expect(SELECTION.rules.map((collection) => collection.violation_count)).toEqual([0, 2, 1])
    })

    it('When the guidance panel shows the session', () => {
      render(<GuidanceSelectionView selection={SELECTION} onToggle={() => undefined} onOpenViolations={() => undefined} />)
    })

    it("Then the Stories chip shows one count, 3, the violations of the story map's and the scenarios' rules together, and no fidelity is drawn in the guidance panel with a chip or a count of its own", () => {
      const { container } = render(<GuidanceSelectionView selection={SELECTION} onToggle={() => undefined} onOpenViolations={() => undefined} />)
      const chip = container.querySelector('.practice-chip') as HTMLElement
      expect([within(chip).getAllByRole('button', { name: /violations? of/ }).map((button) => button.getAttribute('aria-label')), container.querySelectorAll('.practice-rules, .rules-collection').length])
        .toEqual([['3 violations of Stories: open them in the right panel'], 0])
    })

    it("And the count is inside the Stories chip, beside its name, in the look every count of violations wears", async () => {
      const opened: string[] = []
      const { container } = render(<GuidanceSelectionView selection={SELECTION} onToggle={() => undefined} onOpenViolations={(practice) => opened.push(practice)} />)
      const chip = container.querySelector('.practice-chip') as HTMLElement
      const count = chip.querySelector('.violation-count') as HTMLElement
      fireEvent.click(within(chip).getByRole('button', { name: /^3 violations of Stories/ }))
      expect([chip.textContent, count.textContent, count.className, opened]).toEqual(['Stories33 violations', '33 violations', 'violation-count has-violations', ['stories']])
    })
  })

  describe("A count in the Knowledge Graph opens its practice's violations in the right panel", () => {
    beforeAll(() => {
      vi.stubGlobal('fetch', vi.fn((url: string) => answered(url)))
    })
    afterAll(() => {
      vi.unstubAllGlobals()
    })

    it("Given the Knowledge Graph app counts 3 violations on Stories, 2 of the story map's rules and 1 of the scenarios'", async () => {
      render(<GraphAndRightPanel panel={new RightPanel(pageOf().page)} />)
      expect(await screen.findByRole('button', { name: /^3 violations in stories/ })).toBeTruthy()
    })

    it('When the Person presses the count on Stories in the Knowledge Graph app', async () => {
      render(<GraphAndRightPanel panel={new RightPanel(pageOf().page)} />)
      fireEvent.click(await screen.findByRole('button', { name: /^3 violations in stories/ }))
    })

    it('Then the right panel opens listing the 3 violations of every Stories fidelity the Person chose, each with its rule, file and lines', async () => {
      const { page, asked } = pageOf()
      render(<GraphAndRightPanel panel={new RightPanel(page)} />)
      fireEvent.click(await screen.findByRole('button', { name: /^3 violations in stories/ }))
      await waitFor(() => expect(listed()).toHaveLength(3))
      expect(asked).toEqual([['', 'story_map', 'scenarios']])
      expect(listed().map((item) => item.textContent)).toEqual([
        expect.stringContaining(`${STORY_MAP}:4`),
        expect.stringContaining(`${STORY_MAP}:12`),
        expect.stringContaining(`${SCENARIOS}:7`),
      ])
    })
  })

  describe('Fix on a violation in the right panel sends it to the chat as a comment', () => {
    async function opened() {
      const made = pageOf()
      const panel = new RightPanel(made.page)
      render(<RightPanelView panel={panel} files={made.page} />)
      await panel.openReport('stories', 'story_map')
      return made
    }

    it("Given the right panel lists the story map's violation of epic-has-more-than-one-child on Manage Tickets, and the guidance panel chose a chat for messages", async () => {
      await opened()
      expect(await screen.findAllByRole('button', { name: /^Fix \.context/ })).toHaveLength(2)
    })

    it('When the Person presses Fix on that violation', async () => {
      await opened()
      fireEvent.click(await screen.findByRole('button', { name: `Fix ${STORY_MAP}:4` }))
    })

    it("Then the fix goes to the chosen chat as the session's comments go, a comment on the story map's lines of that rule sent through comments.fix, as the Kanban board's violations report and the Content Viewer's Fix rule send theirs, and the button says Sent to chat", async () => {
      const { fixed } = await opened()
      fireEvent.click(await screen.findByRole('button', { name: `Fix ${STORY_MAP}:4` }))
      expect(await screen.findByText('Sent to chat')).toBeTruthy()
      expect(fixed).toEqual([[STORY_MAP, 'epic-has-more-than-one-child']])
    })
  })

  describe('The right panel tells each file it reads while the report is read', () => {
    const OLD_MAP = 'harness/.context/stories/story-map.md'
    const TOLD = [`Reading 1 of 2 files: ${STORY_MAP}`, `Reading 2 of 2 files: ${OLD_MAP}`]
    const panelHead = () => within(screen.getByRole('complementary')).getByRole('banner')

    it('Given the session lists two files of the Stories story map, *.context/story-map.md* and an older map, *harness/.context/stories/story-map.md*', () => {
      expect(TOLD).toHaveLength(2)
    })

    it("When the Person opens the story map's violations from its count", async () => {
      const panel = new RightPanel(pageOf({ told: TOLD, reading: true }).page)
      render(<RightPanelView panel={panel} files={null} />)
      void panel.openReport('stories', 'story_map')
      expect(await screen.findByRole('complementary')).toBeTruthy()
    })

    it('Then while the session reads the report, the right panel is headed *Violations report* and lists each step the session tells, *Reading 1 of 2 files: .context/story-map.md* then *Reading 2 of 2 files: harness/.context/stories/story-map.md*', async () => {
      const panel = new RightPanel(pageOf({ told: TOLD, reading: true }).page)
      render(<RightPanelView panel={panel} files={null} />)
      void panel.openReport('stories', 'story_map')
      await waitFor(() => expect(screen.getAllByText(TOLD[1]).length).toBeGreaterThan(0))
      expect([panelHead().textContent, screen.getAllByText(TOLD[0]).length > 0]).toEqual([expect.stringContaining('Violations report'), true])
    })

    it('And once the report is read, the right panel is headed with the title the session gives it, *stories story map*', async () => {
      const panel = new RightPanel(pageOf().page)
      render(<RightPanelView panel={panel} files={null} />)
      await panel.openReport('stories', 'story_map')
      expect(await screen.findByRole('complementary', { name: 'Violations of the stories story map rules' })).toBeTruthy()
    })
  })
})
