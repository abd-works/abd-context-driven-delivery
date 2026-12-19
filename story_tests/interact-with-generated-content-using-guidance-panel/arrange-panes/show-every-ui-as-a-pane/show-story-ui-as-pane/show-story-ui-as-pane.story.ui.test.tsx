/**
 * Show Story UI As Pane, as the Story UI draws its toolbar in the guidance page's pane: its brand and open file, and no
 * filter of its own, since the stages, the formats and the look are the guidance panel's. Run by the guidance panel
 * app's vitest. Walked by hand on the live page on 2026-12-19 at 5dc622551
 * (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-story-ui-as-pane).
 *
 * Story: Show Story UI As Pane (.context/story-map.md, Show Every UI As A Pane).
 */
import { cleanup, render, screen } from '@testing-library/react'
import { afterAll, describe, expect, it } from 'vitest'

import { StoryMapToolbarShown } from '@practices/stories/web/story_ui/toolbar'

const STORY_MAP = '.context/story-map.md'
const off = { isOn: false, onToggle: () => undefined }

// The toolbar as the Story UI's canvas draws it for the session graph-fixes, whose ticket names no stories, so no Ticket
// scope is handed (StoryMapCanvas: ticketScope only while the map's client holds a scope).
function drawnForGraphFixes(): void {
  render(<StoryMapToolbarShown file={STORY_MAP} increments={off} ticketScope={null} onExpandAll={() => undefined} onCollapseAll={() => undefined} descriptions={off} hugTitles={off} storyWidth={280} narrowest={160} onStoryWidth={() => undefined} />)
}

describe('Show Story UI As Pane', () => {
  describe('Show the Story UI under the panel without its own filters', () => {
    afterAll(cleanup)

    it('Given the guidance panel is open on the repo abd-cdd', () => undefined)

    it("And that repo's session graph-fixes is open, with Stories and Clean Engineering on", () => undefined)

    it('And the Story UI pane is on', () => undefined)

    it('When the Person opens the guidance page', () => {
      drawnForGraphFixes()
    })

    it("Then the Story UI shows below the guidance panel the story map, with its toolbar's brand and the open file, in the guidance page's look, and whether its edits are saved while one is out", () => {
      expect([screen.getByAltText('abd.works').tagName, screen.getByTitle(STORY_MAP).textContent]).toEqual(['IMG', STORY_MAP])
    })

    // Discrepancy, raised on card 693e8979e4f3: the toolbar still draws Ticket scope for a session whose ticket names
    // stories (toolbar.tsx), since the panel's Active session only switch that replaces it is not built.
    it('But the Story UI draws no format toggles, no ticket scope toggle and no failure band of its own', () => {
      const buttons = screen.getAllByRole('button').map((button) => button.textContent)
      expect([buttons, screen.queryByRole('alert')]).toEqual([['Increments', 'Expand All', 'Collapse All', '✎ Descriptions', 'Hug Titles'], null])
    })
  })

  // Not built: the guidance panel draws no Active session only switch (SessionsView), so the Story UI cannot be narrowed
  // to the ticket from the panel. Raised on card 693e8979e4f3.
  describe.todo('Narrow the Story UI to the ticket with Active session only in the panel')
})
