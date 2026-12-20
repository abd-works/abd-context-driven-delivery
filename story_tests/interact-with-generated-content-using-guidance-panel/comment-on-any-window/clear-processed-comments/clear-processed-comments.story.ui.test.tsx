/**
 * Clear Processed Comments, 'Clear the processed comments, keeping the rest' (card 992fec96083f): the guidance panel's
 * comments drawn as the guidance page draws them, and its Clear processed pressed. The markers every pane draws are drawn
 * from the session's comments the page holds (SessionComments.every), so the Thens read those. Run by the guidance panel
 * app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Clear Processed Comments (.context/story-map.md, Comment On Any Window).
 */
import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { SessionCommentsView } from '../../../../panel/apps/guidance_panel/shared/files/session-comments-view'
import { CHECKOUT_FLOW, EMPTY_CART_COMMENT, type HeldOnLines, ORDER_FILE, SessionCommentsServer, checkoutChatChosen } from '../session-comments-server'

// Interaction: a comment on order.py's lines start to end, in state.
const commentOn = (start: number, end: number, state: HeldOnLines['state']): HeldOnLines => {
  const anchor = `${ORDER_FILE}:L${start}-L${end}`
  return { ...EMPTY_CART_COMMENT, anchor, state, range: { ...EMPTY_CART_COMMENT.range, start_line: start, end_line: end, anchor } }
}

const shownStates = (page: FilesPage) => page.sessionComments.every.map((comment) => [comment.anchor, comment.state])

describe('Clear Processed Comments', () => {
  describe('Clear the processed comments, keeping the rest', () => {
    const server = new SessionCommentsServer()
    let page: FilesPage

    beforeAll(() => {
      page = new FilesPage(server, linkTo(CHECKOUT_FLOW), undefined, undefined, checkoutChatChosen(server))
    })
    afterAll(cleanup)

    it("Given checkout-flow's file comments hold *order.py:L12-L14* processed, *order.py:L30-L31* sent, and *order.py:L40-L41* not sent", async () => {
      server.seed(commentOn(12, 14, 'processed'), commentOn(30, 31, 'sent'), commentOn(40, 41, 'not_sent'))
      render(<SessionCommentsView comments={page.sessionComments} onShowList={() => undefined} />)
      expect(await within(screen.getByLabelText('Comments')).findByRole('button', { name: 'Clear processed (1)' })).toBeTruthy()
    })

    it("When the Person clears checkout-flow's processed comments from the guidance panel", async () => {
      fireEvent.click(within(screen.getByLabelText('Comments')).getByRole('button', { name: 'Clear processed (1)' }))
      await waitFor(() => expect(server.commentsOnLines.length).toBe(2))
    })

    it('Then no comment marker shows beside line 12', async () => {
      await waitFor(() => expect(shownStates(page).map(([anchor]) => anchor)).not.toContain(`${ORDER_FILE}:L12-L14`))
    })

    it('And the markers beside lines 30 and 40 still show, sent and not sent', () => {
      expect([shownStates(page), (within(screen.getByLabelText('Comments')).getByRole('button', { name: 'Clear processed' }) as HTMLButtonElement).disabled]).toEqual([
        [
          [`${ORDER_FILE}:L30-L31`, 'sent'],
          [`${ORDER_FILE}:L40-L41`, 'not_sent'],
        ],
        true,
      ])
    })
  })
})
