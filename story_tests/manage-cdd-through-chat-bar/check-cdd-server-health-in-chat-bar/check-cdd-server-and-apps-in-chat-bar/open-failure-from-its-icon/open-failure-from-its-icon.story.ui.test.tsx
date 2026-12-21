/**
 * Open Failure From Its Icon, page tier: the failure dashboard as the page draws it today, the failure list the guidance
 * panel's error icon opens, over the page's one list of failures (failure-icon-page.tsx says why these stand for the chat
 * bar's). A step the page does not draw yet is checked to fail for the reason named, with notYetDrawn. Run by the
 * guidance panel app's vitest.
 *
 * Story: Open Failure From Its Icon (.context/story-map.md, Check CDD Server And Apps In Chat Bar).
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { act, fireEvent, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { ChatFixing, NO_FIX_SAID, NO_PULSE, NO_ROW_CONTEXT, NO_ROW_STATUS, dashboard, drawnFor, expectRowWith, failureIcon, failures, fixesRead, notYetDrawn, raised, readingFixes, rowOf, rows, statusRowSays } from '../failure-icon-page'

const STORY_UI_FAILED = 'The Story UI did not open'
const PRESSING_STORY_UI = 'Pressing the Story UI on the health panel'
const FILE_EXPLORER_FAILED = 'The File Explorer did not load'
const READING_FILE_EXPLORER = 'Reading the File Explorer'
const PORT_HELD = "the Story UI's start script names a port another app holds"
const FIX_NOT_REACHED = 'The fix did not reach the chat'
const TOO_LONG = "The Story UI did not open: its start script names port 5173, which the Board's server holds, so the Story UI stopped before it answered"

// The stylesheet the failure list's rows are drawn with, read as the browser reads it.
const bandStyles = readFileSync(join(__dirname, '../../../../../../panel/apps/guidance_panel/shared/files/failure-band.css'), 'utf8')

const openFromIcon = () => act(async () => fireEvent.click(failureIcon()))
const sendOf = (row: HTMLElement) => within(row).getByRole('button', { name: 'Send' })
const contextBeneath = (row: HTMLElement, context: string) => within(row).getByText(context)

describe('Open Failure From Its Icon', () => {
  describe('Open the failure dashboard from the failure icon', () => {
    drawnFor(new ChatFixing())

    it('Given the chat bar holds the ++failure++ "The Story UI did not open" with the context "Pressing the Story UI on the health panel"', async () => {
      await raised(STORY_UI_FAILED, PRESSING_STORY_UI)
    })

    it('But nobody has sent it to the chat to be fixed', () => {
      expect(failures.shown.map((shown) => shown.fixStage)).toEqual([''])
    })

    it('When the Person opens the ++failure dashboard++ from its ++failure icon++', async () => {
      await openFromIcon()
    })

    it('Then the ++failure dashboard++ opens on the right, listing every failure the chat bar holds, one row each, the most recent on top', () => {
      expect([dashboard()?.className, rows().length]).toEqual(['failures-pane', 1])
    })

    it('And the failure\'s row shows the red ▲ raised icon and the failure\'s full text "The Story UI did not open"', () => {
      expectRowWith(rowOf(STORY_UI_FAILED), 'red', '▲ raised', STORY_UI_FAILED)
    })

    it('And the row shows the context "Pressing the Story UI on the health panel" beneath it', async () => {
      await notYetDrawn(NO_ROW_CONTEXT, () => contextBeneath(rowOf(STORY_UI_FAILED), PRESSING_STORY_UI))
    })

    it('And the row\'s status says not sent, and the row offers Send', async () => {
      await notYetDrawn(NO_ROW_STATUS, () => [within(rowOf(STORY_UI_FAILED)).getByText(/not sent/i), sendOf(rowOf(STORY_UI_FAILED))])
    })
  })

  describe('A failure the chat is fixing shows its root cause in its row', () => {
    drawnFor(new ChatFixing().fixing(STORY_UI_FAILED, 'fixing', PORT_HELD))

    it('Given the chat bar holds the ++failure++ "The Story UI did not open" with the context "Pressing the Story UI on the health panel"', async () => {
      readingFixes()
      await raised(STORY_UI_FAILED, PRESSING_STORY_UI)
    })

    it('And the chat reports the ++fix stage++ fixing, with the root cause "the Story UI\'s start script names a port another app holds"', async () => {
      await fixesRead()
      expect(failures.shown.map((shown) => shown.fixStage)).toEqual(['fixing'])
    })

    it('When the Person opens the ++failure dashboard++ from its ++failure icon++', async () => {
      await openFromIcon()
    })

    it('Then the failure\'s row in the ++failure dashboard++ shows the yellow ⋯ fixing icon and the failure\'s full text "The Story UI did not open"', () => {
      expectRowWith(rowOf(STORY_UI_FAILED), 'yellow', '⋯ fixing', STORY_UI_FAILED)
    })

    it('And the row\'s status says The chat is fixing this.', async () => {
      await notYetDrawn(NO_FIX_SAID, () => within(rowOf(STORY_UI_FAILED)).getByText('The chat is fixing this.'))
    })

    it('And the row shows Root cause: the Story UI\'s start script names a port another app holds, and the context "Pressing the Story UI on the health panel"', async () => {
      await notYetDrawn(NO_FIX_SAID, () => [within(rowOf(STORY_UI_FAILED)).getByText(`Root cause: ${PORT_HELD}`), contextBeneath(rowOf(STORY_UI_FAILED), PRESSING_STORY_UI)])
    })

    it('But the row does not offer Send, since the failure was sent to the chat', () => {
      expect(within(rowOf(STORY_UI_FAILED)).queryByRole('button', { name: 'Send' })).toBeNull()
    })
  })

  describe('Close the failure dashboard from its icon', () => {
    drawnFor(new ChatFixing())

    it('Given the ++failure dashboard++ is open on the right, listing "The Story UI did not open"', async () => {
      await raised(STORY_UI_FAILED)
      await openFromIcon()
      expect(rows().map((row) => row.textContent)).toEqual([expect.stringContaining(STORY_UI_FAILED)])
    })

    it('When the Person closes the ++failure dashboard++ from the ++failure icon++', async () => {
      await openFromIcon()
    })

    it('Then the failure dashboard no longer shows', () => {
      expect(dashboard()).toBeNull()
    })

    it('And the failure icon still shows in red, with no words beside it', () => {
      expect([failureIcon().dataset.tone, statusRowSays()]).toEqual(['red', '▲'])
    })
  })

  describe('A newer failure goes on top of the failure dashboard', () => {
    drawnFor(new ChatFixing())

    it('Given the chat bar holds the ++failure++ "The Story UI did not open", not sent to the chat', async () => {
      await raised(STORY_UI_FAILED)
    })

    it('When the Person opens the File Explorer and it fails with the failure "The File Explorer did not load", with the context "Reading the File Explorer"', async () => {
      await raised(FILE_EXPLORER_FAILED, READING_FILE_EXPLORER)
    })

    it('Then the ++failure icon++ shows red, with no words beside it', () => {
      expect([failureIcon().dataset.tone, statusRowSays()]).toEqual(['red', '▲'])
    })

    it('And no ++failure dashboard++ opens until the Person opens it', () => {
      expect(dashboard()).toBeNull()
    })

    it('When the Person opens the ++failure dashboard++ from its ++failure icon++', async () => {
      await openFromIcon()
    })

    it('Then the top row of the ++failure dashboard++ shows the red ▲ raised icon and the full text "The File Explorer did not load", with the context "Reading the File Explorer"', async () => {
      expectRowWith(rows()[0], 'red', '▲ raised', FILE_EXPLORER_FAILED)
      await notYetDrawn(NO_ROW_CONTEXT, () => contextBeneath(rows()[0], READING_FILE_EXPLORER))
    })

    it('And the row below it shows the red ▲ raised icon and "The Story UI did not open"', () => {
      expectRowWith(rows()[1], 'red', '▲ raised', STORY_UI_FAILED)
    })
  })

  describe('A new failure goes on top of the open failure dashboard', () => {
    drawnFor(new ChatFixing())

    it('Given the ++failure dashboard++ is open on the right, listing "The Story UI did not open"', async () => {
      await raised(STORY_UI_FAILED)
      await openFromIcon()
      expect(rows().length).toBe(1)
    })

    it('When the Person opens the File Explorer and it fails with the failure "The File Explorer did not load", with the context "Reading the File Explorer"', async () => {
      await raised(FILE_EXPLORER_FAILED, READING_FILE_EXPLORER)
    })

    it('Then the ++failure dashboard++ stays open, its top row showing the red ▲ raised icon and the full text "The File Explorer did not load", with the context "Reading the File Explorer"', async () => {
      expectRowWith(rows()[0], 'red', '▲ raised', FILE_EXPLORER_FAILED)
      await notYetDrawn(NO_ROW_CONTEXT, () => contextBeneath(rows()[0], READING_FILE_EXPLORER))
    })

    it('And the row below it shows "The Story UI did not open"', () => {
      expect(within(rows()[1]).getByText(STORY_UI_FAILED)).not.toBeNull()
    })

    it('And the ++failure icon++ pulses in red', async () => {
      expect(failureIcon().dataset.tone).toBe('red')
      await notYetDrawn(NO_PULSE, () => expect(failureIcon().classList.contains('is-pulsing')).toBe(true))
    })
  })

  describe('Open the failure dashboard while its icon pulses', () => {
    drawnFor(new ChatFixing())

    it('Given the Person sent "The Story UI did not open" to the chat from its row and the chat did not take the prompt', async () => {
      await raised(STORY_UI_FAILED)
      await openFromIcon()
      await notYetDrawn(NO_ROW_STATUS, () => sendOf(rowOf(STORY_UI_FAILED)))
      await openFromIcon()
    })

    it('And the ++failure icon++ pulses with the new failure "The fix did not reach the chat"', async () => {
      await raised(FIX_NOT_REACHED)
      await notYetDrawn(NO_PULSE, () => expect(failureIcon().classList.contains('is-pulsing')).toBe(true))
    })

    it('When the Person opens the ++failure dashboard++ from its ++failure icon++', async () => {
      await openFromIcon()
    })

    it('Then the top row of the ++failure dashboard++ shows the red ▲ raised icon and the full text "The fix did not reach the chat"', () => {
      expectRowWith(rows()[0], 'red', '▲ raised', FIX_NOT_REACHED)
    })

    it('And the row below it shows "The Story UI did not open"', () => {
      expect(within(rows()[1]).getByText(STORY_UI_FAILED)).not.toBeNull()
    })
  })

  describe('Send a failure to the chat from its row', () => {
    const chat = new ChatFixing()
    drawnFor(chat)
    let toldBeforeSend = 0

    it('Given the ++failure dashboard++ is open, listing "The Story UI did not open" with the context "Pressing the Story UI on the health panel"', async () => {
      await raised(STORY_UI_FAILED, PRESSING_STORY_UI)
      await openFromIcon()
      await notYetDrawn(NO_ROW_CONTEXT, () => contextBeneath(rowOf(STORY_UI_FAILED), PRESSING_STORY_UI))
    })

    it('And its row shows the red ▲ raised icon, its status says not sent, and the row offers Send', async () => {
      expectRowWith(rowOf(STORY_UI_FAILED), 'red', '▲ raised', STORY_UI_FAILED)
      await notYetDrawn(NO_ROW_STATUS, () => [within(rowOf(STORY_UI_FAILED)).getByText(/not sent/i), sendOf(rowOf(STORY_UI_FAILED))])
    })

    it('When the Person sends the ++failure++ to the chat from its row', async () => {
      toldBeforeSend = chat.told.length
      await notYetDrawn(NO_ROW_STATUS, () => act(async () => fireEvent.click(sendOf(rowOf(STORY_UI_FAILED)))))
    })

    it('Then the chat is sent "The Story UI did not open" with its context, to be fixed', async () => {
      await notYetDrawn(NO_ROW_STATUS, () => expect(chat.told.slice(toldBeforeSend)).toEqual([{ failure: STORY_UI_FAILED, context: PRESSING_STORY_UI }]))
    })

    it('And the row\'s status says sent to the chat, and its icon turns to the yellow ⋯ fixing icon', async () => {
      await notYetDrawn(NO_ROW_STATUS, () => [within(rowOf(STORY_UI_FAILED)).getByText(/sent to the chat/i), expectRowWith(rowOf(STORY_UI_FAILED), 'yellow', '⋯ fixing', STORY_UI_FAILED)])
    })

    it('But the row no longer offers Send', async () => {
      // Sent from its row, and no Send left on it: today nothing is sent from a row, so the first half fails.
      await notYetDrawn(NO_ROW_STATUS, () => expect([chat.told.length > toldBeforeSend, within(rowOf(STORY_UI_FAILED)).queryByRole('button', { name: 'Send' })]).toEqual([true, null]))
    })
  })

  const OUTLINE = [{ example: 'raised', failure: STORY_UI_FAILED, fixStage: 'not sent to the chat', colour: 'red', icon: '▲ raised' }]

  describe.each(OUTLINE)("Each failure's row shows the icon of how far its fix has come: $example", ({ failure, fixStage, colour, icon }) => {
    drawnFor(new ChatFixing())

    it(`Given the chat bar holds the ++failure++ "${failure}", and its ++fix stage++ is ${fixStage}`, async () => {
      await raised(failure)
      expect(failures.shown.map((shown) => shown.fixStage)).toEqual([''])
    })

    it('When the Person opens the ++failure dashboard++ from its ++failure icon++', async () => {
      await openFromIcon()
    })

    it(`Then the failure's row shows the ${colour} ${icon} icon and the failure's full text "${failure}"`, () => {
      expectRowWith(rowOf(failure), colour, icon, failure)
    })
  })

  describe('A failure too long for one line shows its whole words in its row', () => {
    drawnFor(new ChatFixing())

    it('Given the chat bar holds the ++failure++ "The Story UI did not open: its start script names port 5173, which the Board\'s server holds, so the Story UI stopped before it answered" with the context "Pressing the Story UI on the health panel"', async () => {
      await raised(TOO_LONG, PRESSING_STORY_UI)
    })

    it('When the Person opens the ++failure dashboard++ from its ++failure icon++', async () => {
      await openFromIcon()
    })

    it('Then the failure\'s row shows the failure\'s whole words, "The Story UI did not open: its start script names port 5173, which the Board\'s server holds, so the Story UI stopped before it answered", carried on over as many lines as they need', () => {
      const words = within(rowOf(TOO_LONG)).getByText(TOO_LONG)
      expect([words.textContent, words.className, /\.failure-fix-failure\s*\{[^}]*white-space:\s*pre-wrap/.test(bandStyles)]).toEqual([TOO_LONG, 'failure-fix-failure', true])
    })

    it('And the context "Pressing the Story UI on the health panel" shows beneath them', async () => {
      await notYetDrawn(NO_ROW_CONTEXT, () => contextBeneath(rowOf(TOO_LONG), PRESSING_STORY_UI))
    })
  })
})
