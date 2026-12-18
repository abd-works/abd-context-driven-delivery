/**
 * Show Panes Left To Right, the scenarios the page decides: the row of panes below the guidance panel, drawn by
 * PanesView from the pane layout the guidance panel reads (GuidancePanel.readPanes -> PaneLayout.show). Run by the
 * guidance panel app's vitest. The scenarios the pane layout decides are in show_panes_left_to_right_story.test.py.
 *
 * Story: Show Panes Left To Right (.context/story-map.md, Lay Out Panes Under Guidance Panel).
 */
import { cleanup, screen, waitFor } from '@testing-library/react'
import { afterAll, describe, expect, it } from 'vitest'

import type { GuidancePanel } from '../../../../../space/guidance_panel/app/guidance-panel'
import type { GraphFailures } from '../../../../../space/guidance_panel/app/knowledge-graph/graph/graph-failures'
import { CONTENT_VIEWER, FILE_EXPLORER, GRAPH_FIXES, KNOWLEDGE_GRAPH, NODE_EDITOR, PanesServer, REPO, STORY_UI, openPage, pane, sharesShown, titlesShown } from '../../guidance-page-panes'

// One scenario's steps share the page they draw, each step an it, so the Knowledge Graph reads the story and scenario
// from the describes and each step from its it.
describe('Show Panes Left To Right', () => {
  describe('Lay out the panes that are on in their order', () => {
    const server = new PanesServer([])
    let panel: GuidancePanel
    afterAll(cleanup)

    it('Given the guidance panel is open on the repo abd-cdd', () => {
      expect(server.project).toBe(REPO)
    })

    it("And that repo's session graph-fixes is open, with Stories and Clean Engineering on", () => {
      expect(server.sessionOpen).toBe(GRAPH_FIXES)
    })

    it('And the Story UI pane is on, first', () => {
      server.panes = [pane(STORY_UI, 'Story UI', true, true, 0.4)]
    })

    it('And the Knowledge Graph app is on, second', () => {
      server.panes = [...server.panes, pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true, true, 0.3)]
    })

    it('And the File Explorer is on, third', () => {
      server.panes = [...server.panes, pane(FILE_EXPLORER, 'File Explorer', true, true, 0.3)]
    })

    it('When the Person opens the guidance page', async () => {
      ;({ panel } = openPage(server))
      await panel.open()
      expect(panel.session?.name).toBe(GRAPH_FIXES.name)
    })

    it('Then the Story UI, the Knowledge Graph app and the File Explorer show below the guidance panel from left to right', async () => {
      await waitFor(() => expect(titlesShown()).toEqual(['Story UI', 'Knowledge Graph', 'File Explorer']))
    })

    // Each pane's share is its width as the pane layout answers it (PaneLayout.width_of), drawn as its flex grow (PaneView).
    it('And the Story UI takes 0.4 of the row, the Knowledge Graph app 0.3 and the File Explorer 0.3', () => {
      expect(sharesShown()).toEqual([0.4, 0.3, 0.3])
    })
  })

  describe('Share the row among the panes still on', () => {
    const server = new PanesServer([])
    let panel: GuidancePanel
    afterAll(cleanup)

    it('Given the guidance panel is open on the repo abd-cdd', () => {
      expect(server.project).toBe(REPO)
    })

    it("And that repo's session graph-fixes is open, with Stories and Clean Engineering on", () => {
      expect(server.sessionOpen).toBe(GRAPH_FIXES)
    })

    it('And the Story UI pane is on, at 0.4 of the row', () => {
      server.panes = [pane(STORY_UI, 'Story UI', true, true, 0.4)]
    })

    it('And the Knowledge Graph app is on, at 0.3 of the row', () => {
      server.panes = [...server.panes, pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true, true, 0.3)]
    })

    it('And the File Explorer, the Content Viewer and the Node Editor are off', () => {
      server.panes = [...server.panes, pane(FILE_EXPLORER, 'File Explorer', false, true, 0.3), pane(CONTENT_VIEWER, 'Content Viewer', false), pane(NODE_EDITOR, 'Node Editor', false)]
    })

    it('When the Person opens the guidance page', async () => {
      ;({ panel } = openPage(server))
      await panel.open()
      await waitFor(() => expect(titlesShown()).toEqual(['Story UI', 'Knowledge Graph']))
    })

    // Fails on today's code, for the reason the scenario before says.
    it('Then the Story UI takes 4/7 of the row and the Knowledge Graph app 3/7, keeping their proportion of 0.4 to 0.3', () => {
      expect(sharesShown()).toEqual([0.571, 0.429])
    })
  })

  describe('Show no pane while the panes cannot be read', () => {
    const server = new PanesServer([pane(KNOWLEDGE_GRAPH, 'Knowledge Graph', true)])
    let panel: GuidancePanel
    let failures: GraphFailures
    afterAll(cleanup)

    it("Given the guidance panel is open on the repo abd-cdd, with that repo's session graph-fixes open", () => {
      expect([server.project, server.sessionOpen]).toEqual([REPO, GRAPH_FIXES])
    })

    it('But CDD does not answer the read of the pane layout', () => {
      server.failing.add('/pane-layout/show')
    })

    it('When the Person opens the guidance page', async () => {
      ;({ panel, failures } = openPage(server))
      await panel.open()
      expect(panel.session?.name).toBe(GRAPH_FIXES.name)
    })

    it('Then no pane shows below the guidance panel', () => {
      expect(titlesShown()).toEqual([])
    })

    it('And the space below the panel does not say that every pane is off', () => {
      expect(screen.queryByText(/Every pane is off/)).toBeNull()
    })

    it('And the error icon of the guidance panel holds the failure "Reading the panes failed"', async () => {
      await waitFor(() => expect(screen.getByRole('button', { name: /^Failures:/ }).getAttribute('aria-label')).toContain('Reading the panes failed'))
      expect(failures.shown.map(({ failure }) => failure)).toEqual(['Reading the panes failed: CDD did not answer'])
    })
  })
})
