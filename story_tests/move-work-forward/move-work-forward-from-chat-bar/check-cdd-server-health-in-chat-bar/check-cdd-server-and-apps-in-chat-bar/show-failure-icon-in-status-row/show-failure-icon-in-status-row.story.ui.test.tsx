/**
 * Show Failure Icon In Status Row, page tier: the failure icon as the page draws it today, the guidance panel's error
 * icon over the page's one list of failures, beside the failure dashboard it opens (failure-icon-page.tsx says why these
 * stand for the chat bar's). A step the page does not draw yet is checked to fail for the reason named, with notYetDrawn.
 * Run by the guidance panel app's vitest.
 *
 * Story: Show Failure Icon In Status Row (.context/story-map.md, Check CDD Server And Apps In Chat Bar).
 */
import { act, fireEvent, screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ChatFixing, NO_PANE_OF_FAILURE, NO_PULSE, dashboard, drawnFor, expectRowWith, failureIcon, failures, fixesRead, noFailureIcon, notYetDrawn, raised, readingFixes, rows, statusRowSays } from '../failure-icon-page'

const STORY_UI_FAILED = 'The Story UI did not open'
const PRESSING_STORY_UI = 'Pressing the Story UI on the health panel'
const FILE_EXPLORER_FAILED = 'The File Explorer did not load'

const tooltip = () => within(screen.getByTestId('status-row')).getByRole('tooltip')
const paneOf = (failure: string) => (failures.shown.find((shown) => shown.failure === failure) as unknown as { pane?: string })?.pane

describe('Show Failure Icon In Status Row', () => {
  describe('Show a failure nobody sent to be fixed as a red icon', () => {
    drawnFor(new ChatFixing())

    it('Given the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel"', async () => {
      await raised(STORY_UI_FAILED, PRESSING_STORY_UI)
    })

    it('But nobody has sent the failure to the chat to be fixed', () => {
      expect(failures.shown.map((shown) => [shown.failure, shown.fixStage])).toEqual([[STORY_UI_FAILED, '']])
    })

    it('When the chat bar shows its status row', () => {
      expect(screen.getByTestId('status-row')).not.toBeNull()
    })

    it('Then the failure icon shows in red in the top right corner of the screen, with no words beside it', () => {
      expect([failureIcon().dataset.tone, statusRowSays()]).toEqual(['red', '▲'])
    })

    it('And the dot before the Story UI in the pane bar shows red too', async () => {
      await notYetDrawn(NO_PANE_OF_FAILURE, () => expect(paneOf(STORY_UI_FAILED)).toBe('Story UI'))
    })

    it('But no ++failure dashboard++ shows until the Person opens it', () => {
      expect(dashboard()).toBeNull()
    })

    it('When the Person points at the ++failure icon++', async () => {
      await act(async () => fireEvent.mouseEnter(failureIcon()))
    })

    it('Then the failure icon\'s tooltip says "The Story UI did not open"', () => {
      expect(tooltip().textContent).toBe(STORY_UI_FAILED)
    })
  })

  describe('Show a failure the chat is fixing as a yellow icon', () => {
    drawnFor(new ChatFixing().fixing(STORY_UI_FAILED, 'fixing'))

    it('Given the chat bar holds the failure "The Story UI did not open" with the context "Pressing the Story UI on the health panel"', async () => {
      readingFixes()
      await raised(STORY_UI_FAILED, PRESSING_STORY_UI)
    })

    it('And the chat reports it is fixing the failure', async () => {
      await fixesRead()
      expect(failures.shown.map((shown) => shown.fixStage)).toEqual(['fixing'])
    })

    it('When the chat bar shows its status row', () => {
      expect(screen.getByTestId('status-row')).not.toBeNull()
    })

    it('Then the failure icon shows in yellow in the top right corner of the screen, with no words beside it', () => {
      expect([failureIcon().dataset.tone, statusRowSays()]).toEqual(['yellow', '▲'])
    })

    it('And the dot before the Story UI in the pane bar shows yellow too', async () => {
      await notYetDrawn(NO_PANE_OF_FAILURE, () => expect(paneOf(STORY_UI_FAILED)).toBe('Story UI'))
    })

    it('When the Person points at the ++failure icon++', async () => {
      await act(async () => fireEvent.mouseEnter(failureIcon()))
    })

    it('Then the failure icon\'s tooltip says "The Story UI did not open"', () => {
      expect(tooltip().textContent).toBe(STORY_UI_FAILED)
    })
  })

  describe('Pulse the failure icon and change its colour when a new failure happens', () => {
    drawnFor(new ChatFixing().fixing(STORY_UI_FAILED, 'fixing'))
    let pulsedOnTheNewFailure = false

    it('Given the failure icon shows in yellow in the top right corner of the screen while the chat fixes "The Story UI did not open"', async () => {
      readingFixes()
      await raised(STORY_UI_FAILED, PRESSING_STORY_UI)
      await fixesRead()
      expect(failureIcon().dataset.tone).toBe('yellow')
    })

    it('When the Person opens the File Explorer and it fails with the failure "The File Explorer did not load"', async () => {
      await raised(FILE_EXPLORER_FAILED, 'Reading the File Explorer')
      pulsedOnTheNewFailure = failureIcon().classList.contains('is-pulsing')
    })

    it('Then the failure icon pulses', async () => {
      await notYetDrawn(NO_PULSE, () => expect(pulsedOnTheNewFailure).toBe(true))
    })

    it('And it changes from yellow to red, still with no words beside it', () => {
      expect([failureIcon().dataset.tone, statusRowSays()]).toEqual(['red', '▲'])
    })

    it('And the dot before the File Explorer in the pane bar shows red', async () => {
      await notYetDrawn(NO_PANE_OF_FAILURE, () => expect(paneOf(FILE_EXPLORER_FAILED)).toBe('File Explorer'))
    })

    it('When the Person opens the ++failure dashboard++ from the ++failure icon++', async () => {
      await act(async () => fireEvent.click(failureIcon()))
    })

    it('Then the failure icon stops pulsing', async () => {
      await notYetDrawn(NO_PULSE, () => expect([pulsedOnTheNewFailure, failureIcon().classList.contains('is-pulsing')]).toEqual([true, false]))
    })

    it('And the ++failure dashboard++ lists "The File Explorer did not load" on top with the red ▲ raised icon, above "The Story UI did not open" with the yellow ⋯ fixing icon', () => {
      const [top, below] = rows()
      expectRowWith(top, 'red', '▲ raised', FILE_EXPLORER_FAILED)
      expectRowWith(below, 'yellow', '⋯ fixing', STORY_UI_FAILED)
    })
  })

  describe('The failure icon goes once the chat bar holds no failure', () => {
    drawnFor(new ChatFixing())

    it('Given the chat bar holds one ++failure++, "The Story UI did not open", nobody has sent to the chat to be fixed', async () => {
      await raised(STORY_UI_FAILED)
      expect(failures.shown.map((shown) => [shown.failure, shown.fixStage])).toEqual([[STORY_UI_FAILED, '']])
    })

    it('And the ++failure icon++ shows in red in the top right corner of the screen', () => {
      expect(failureIcon().dataset.tone).toBe('red')
    })

    it('When the Person dismisses the ++failure++', async () => {
      await act(async () => fireEvent.click(failureIcon()))
      await act(async () => fireEvent.click(within(dashboard() as HTMLElement).getByRole('button', { name: 'Dismiss this failure' })))
    })

    it('Then no ++failure icon++ shows in the status row', () => {
      expect([noFailureIcon(), statusRowSays()]).toEqual([null, ''])
    })
  })
})
