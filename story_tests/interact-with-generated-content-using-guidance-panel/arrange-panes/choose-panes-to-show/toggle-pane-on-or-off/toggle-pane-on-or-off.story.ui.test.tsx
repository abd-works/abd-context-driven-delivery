/**
 * Toggle Pane On Or Off, the scenarios the page decides: the guidance panel's pane switches, each pane's own turn-off
 * button, and the error icon, over the pane layout the guidance panel reads and changes (GuidancePanel.turnPaneOn ->
 * Pane.turn_on). Run by the guidance panel app's vitest. The scenario the pane layout decides, two pages of one repo, is
 * in toggle_pane_on_or_off_story.test.py; that a pane turned on stays on for the next page is in harness/panes/panes_spec.py.
 *
 * Story: Toggle Pane On Or Off (.context/story-map.md, Choose Panes To Show).
 */
import { cleanup, fireEvent, screen, waitFor, within } from '@testing-library/react'
import { afterAll, describe, expect, it } from 'vitest'

import type { GuidancePanel } from '../../../../../space/guidance_panel/app/guidance-panel'
import { BOARD, FILE_EXPLORER, GRAPH_FIXES, KNOWLEDGE_GRAPH, PanesServer, STORY_UI, openPage, pane, sharesShown, titlesShown } from '../../guidance-page-panes'

// The switch of the pane titled title in the guidance panel's pane bar.
const switchOf = (title: string): HTMLElement => within(screen.getByRole('group', { name: 'Panes' })).getByRole('button', { name: title })
const isPressed = (title: string): string | null => switchOf(title).getAttribute('aria-pressed')
// The colour of the dot a switch draws for its pane's app, as GuidancePanelView.dc.html draws it: none today.
const dotOf = (title: string): string | null => switchOf(title).querySelector('[data-tone]')?.getAttribute('data-tone') ?? null

// Opens the page on server, with the session graph-fixes open in it, as the first Given of every scenario here says.
async function openOn(server: PanesServer): Promise<GuidancePanel> {
  const { panel } = openPage(server)
  await panel.open()
  expect(panel.session?.name).toBe(GRAPH_FIXES.name)
  return panel
}

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Toggle Pane On Or Off', () => {
  describe('Turn a pane on from the panel', () => {
    const server = new PanesServer([pane(BOARD, 'CDD Kanban', true), pane(STORY_UI, 'Story UI', true), pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true), pane(FILE_EXPLORER, 'File Explorer', false)])
    afterAll(cleanup)

    it('Given the guidance panel is open on the repo abd-cdd', async () => {
      await openOn(server)
    })

    it("And that repo's session graph-fixes is open, with Stories and Clean Engineering on", () => {
      expect(server.project).toBe(GRAPH_FIXES.root)
    })

    it('And the board pane is on', async () => {
      await waitFor(() => expect(isPressed('CDD Kanban')).toBe('true'))
    })

    it('And the Story UI is on', () => {
      expect(isPressed('Story UI')).toBe('true')
    })

    it('And the Knowledge Graph app is on', () => {
      expect(isPressed('Knowledge Graph')).toBe('true')
    })

    it('And the File Explorer is off', () => {
      expect([isPressed('File Explorer'), titlesShown()]).toEqual(['false', ['CDD Kanban', 'Story UI', 'Knowledge Graph']])
    })

    it('When the Person turns the File Explorer pane on in the guidance panel', () => {
      fireEvent.click(switchOf('File Explorer'))
    })

    it('Then the File Explorer shows at the end of the row, after the Knowledge Graph app, the four panes each taking an equal share of the row', async () => {
      await waitFor(() => expect(titlesShown()).toEqual(['CDD Kanban', 'Story UI', 'Knowledge Graph', 'File Explorer']))
      expect(sharesShown()).toEqual([0.25, 0.25, 0.25, 0.25])
    })

    it('And the pane layout keeps the File Explorer on, so it is on when the guidance page opens next time', () => {
      expect([server.turnedOn(FILE_EXPLORER), isPressed('File Explorer')]).toEqual([[true], 'true'])
    })
  })

  describe('Turn a pane off from its title', () => {
    const server = new PanesServer([pane(BOARD, 'CDD Kanban', true, true, 0.4), pane(STORY_UI, 'Story UI', true, true, 0.3), pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true, true, 0.3)])
    afterAll(cleanup)

    it('Given the guidance panel is open on the repo abd-cdd', async () => {
      await openOn(server)
    })

    it("And that repo's session graph-fixes is open, with Stories and Clean Engineering on", () => {
      expect(server.project).toBe(GRAPH_FIXES.root)
    })

    it('And the board pane is on, first', async () => {
      await waitFor(() => expect(titlesShown()[0]).toBe('CDD Kanban'))
    })

    it('And the Story UI is on, second', () => {
      expect(titlesShown()[1]).toBe('Story UI')
    })

    it('And the Knowledge Graph app is on, third', () => {
      expect(titlesShown()[2]).toBe('Knowledge Graph')
    })

    it('When the Person turns the Story UI pane off from its own title', () => {
      fireEvent.click(screen.getByRole('button', { name: 'Turn off Story UI' }))
    })

    it('Then the Story UI leaves the row, and its switch in the guidance panel shows it off', async () => {
      await waitFor(() => expect(titlesShown()).toEqual(['CDD Kanban', 'Knowledge Graph']))
      expect([isPressed('Story UI'), server.turnedOn(STORY_UI)]).toEqual(['false', [false]])
    })

    // Fails on today's code: the pane layout keeps no share of the row (PaneData has none) and every pane is drawn at
    // the same share (.pane { flex: 1 1 0 } in guidance-page.css).
    it('And the board takes 4/7 of the row and the Knowledge Graph app 3/7, keeping their proportion', () => {
      expect(sharesShown()).toEqual([0.571, 0.429])
    })
  })

  // Fails on today's code: the pane switches draw no dot for their pane's app, and the guidance panel reads no app's
  // health (GuidancePanelView.dc.html draws the dot from the status row's app health).
  describe("Show a pane's app starting, then running", () => {
    const server = new PanesServer([pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', false)])
    afterAll(cleanup)

    it("Given the guidance panel is open on the repo abd-cdd, with that repo's session graph-fixes open", async () => {
      await openOn(server)
    })

    it('And the Knowledge Graph app pane is off, and its app is not running', async () => {
      await waitFor(() => expect(isPressed('Knowledge Graph')).toBe('false'))
    })

    it('When the Person turns the Knowledge Graph app pane on in the guidance panel', () => {
      fireEvent.click(switchOf('Knowledge Graph'))
    })

    it("Then the Knowledge Graph app's entry in the pane bar shows a yellow dot, saying its app is starting", async () => {
      await waitFor(() => expect(isPressed('Knowledge Graph')).toBe('true'))
      expect([dotOf('Knowledge Graph'), switchOf('Knowledge Graph').title]).toEqual(['yellow', expect.stringContaining('is starting')])
    })

    it('When the Knowledge Graph app finishes starting', () => {
      server.apps.set(KNOWLEDGE_GRAPH, 'running')
    })

    it("Then the Knowledge Graph app's entry shows a green dot, saying its app is running, and its pane shows the graph", async () => {
      await waitFor(() => expect([dotOf('Knowledge Graph'), switchOf('Knowledge Graph').title]).toEqual(['green', expect.stringContaining('is running')]))
      expect(titlesShown()).toEqual(['Knowledge Graph'])
    })
  })

  // Fails on today's code, for the reason the scenario before says.
  describe("Show a pane's app that fails to start", () => {
    const server = new PanesServer([pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', false)])
    afterAll(cleanup)

    it("Given the guidance panel is open on the repo abd-cdd, with that repo's session graph-fixes open", async () => {
      await openOn(server)
    })

    it('And the Knowledge Graph app pane is off, and its app is not running', async () => {
      await waitFor(() => expect(isPressed('Knowledge Graph')).toBe('false'))
    })

    it("And the Knowledge Graph app's start script names a port another app holds", () => {
      server.apps.set(KNOWLEDGE_GRAPH, 'port held')
    })

    it('When the Person turns the Knowledge Graph app pane on in the guidance panel', () => {
      fireEvent.click(switchOf('Knowledge Graph'))
    })

    it("Then the Knowledge Graph app's entry in the pane bar shows a yellow dot, saying its app is starting", async () => {
      await waitFor(() => expect(isPressed('Knowledge Graph')).toBe('true'))
      expect([dotOf('Knowledge Graph'), switchOf('Knowledge Graph').title]).toEqual(['yellow', expect.stringContaining('is starting')])
    })

    it('When the Knowledge Graph app fails to start', () => {
      server.apps.set(KNOWLEDGE_GRAPH, 'did not start')
    })

    it("Then the Knowledge Graph app's entry shows a red dot, saying its app did not start", async () => {
      await waitFor(() => expect([dotOf('Knowledge Graph'), switchOf('Knowledge Graph').title]).toEqual(['red', expect.stringContaining('did not')]))
    })

    it('And the status row shows the failure icon in red, holding the failure "The Knowledge Graph app did not start"', async () => {
      const icon = await screen.findByRole('button', { name: /^Failures:/ })
      expect([icon.getAttribute('data-tone'), icon.getAttribute('aria-label')]).toEqual(['red', expect.stringContaining('The Knowledge Graph app did not start')])
    })
  })

  describe('Keep a pane whose UI the page does not have yet off', () => {
    const server = new PanesServer([pane(BOARD, 'CDD Kanban', false, false), pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true)])
    afterAll(cleanup)

    it("Given the guidance panel is open on the repo abd-cdd, with that repo's session graph-fixes open", async () => {
      await openOn(server)
    })

    it("And the CDD Kanban's UI is not in the guidance page's app yet", async () => {
      await waitFor(() => expect(titlesShown()).toEqual(['Knowledge Graph']))
      expect(server.panes.find(({ kind }) => kind === BOARD)?.is_in_app).toBe(false)
    })

    it('When the Person tries to turn the CDD Kanban pane on in the guidance panel', () => {
      fireEvent.click(switchOf('CDD Kanban'))
    })

    it("Then the CDD Kanban's switch is dimmed, saying its UI is not in this application yet", () => {
      expect([(switchOf('CDD Kanban') as HTMLButtonElement).disabled, switchOf('CDD Kanban').title]).toEqual([true, 'CDD Kanban: not in this application yet'])
    })

    it('But the pane layout is not asked to turn the CDD Kanban on, and the CDD Kanban does not show', () => {
      expect([server.turnedOn(BOARD), isPressed('CDD Kanban'), titlesShown()]).toEqual([[], 'false', ['Knowledge Graph']])
    })
  })

  describe('Leave a pane as it was when CDD does not turn it on', () => {
    const server = new PanesServer([pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true), pane(FILE_EXPLORER, 'File Explorer', false)])
    afterAll(cleanup)

    it("Given the guidance panel is open on the repo abd-cdd, with that repo's session graph-fixes open", async () => {
      await openOn(server)
    })

    it('And the File Explorer pane is off', async () => {
      await waitFor(() => expect(isPressed('File Explorer')).toBe('false'))
    })

    it('But CDD does not answer when a pane is turned on', () => {
      server.failing.add(`/pane/${FILE_EXPLORER}/turn-on`)
    })

    it('When the Person turns the File Explorer pane on in the guidance panel', () => {
      fireEvent.click(switchOf('File Explorer'))
    })

    it("Then the File Explorer's switch stays off, and the File Explorer does not show", async () => {
      await waitFor(() => expect(server.turnedOn(FILE_EXPLORER)).toEqual([true]))
      expect([isPressed('File Explorer'), titlesShown()]).toEqual(['false', ['Knowledge Graph']])
    })

    it('And the error icon of the guidance panel holds the failure "Turning the file-explorer pane on failed"', async () => {
      await waitFor(() => expect(screen.getByRole('button', { name: /^Failures:/ }).getAttribute('aria-label')).toContain('Turning the file-explorer pane on failed'))
    })
  })
})
