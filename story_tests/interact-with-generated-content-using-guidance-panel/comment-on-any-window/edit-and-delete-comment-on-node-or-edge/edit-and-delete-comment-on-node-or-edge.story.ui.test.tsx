/**
 * Edit And Delete Comment On Node Or Edge, "Open the session's comments in the right panel from the guidance panel's
 * comment count" (card 992fec96083f; the person, 2026-12-16: "clicking a comment text --> show the comments list in the
 * side panel"): the guidance panel's comments and the right panel drawn as the guidance page draws them, and the words of
 * the comment count pressed. Run by the guidance panel app's vitest, which this file's imports reach through the app's
 * aliases.
 *
 * Story: Edit And Delete Comment On Node Or Edge (.context/story-map.md, Comment On Any Window).
 */
import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'

import { RightPanel } from '../../../../space/guidance_panel/app/right-panel'
import { RightPanelView } from '../../../../space/guidance_panel/app/right-panel-view'
import { FilesPage } from '../../../../space/guidance_panel/app/shared/files/files-page'
import { linkTo } from '../../../../space/guidance_panel/app/shared/files/panel-of-files'
import { SessionCommentsView } from '../../../../space/guidance_panel/app/shared/files/session-comments-view'
import { ADD_BOOK_TO_CART, ADD_BOOK_TO_CART_ABOUT, CHECKOUT_FLOW, EMPTY_CART_COMMENT, SessionCommentsServer, SPLIT_BY_PAYMENT } from '../session-comments-server'

// The right panel's list of the session's comments, each item's text as drawn.
const listed = () => within(screen.getByRole('complementary', { name: "The session's comments" })).getAllByRole('listitem').map((item) => item.textContent)

describe('Edit And Delete Comment On Node Or Edge', () => {
  describe("Open the session's comments in the right panel from the guidance panel's comment count", () => {
    const server = new SessionCommentsServer()
    let page: FilesPage
    let panel: RightPanel

    beforeAll(() => {
      page = new FilesPage(server, linkTo(CHECKOUT_FLOW))
      panel = new RightPanel(page)
    })
    afterAll(cleanup)

    it("Given checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer and not sent, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph and processed", async () => {
      server.seed(EMPTY_CART_COMMENT, { anchor: ADD_BOOK_TO_CART, text: SPLIT_BY_PAYMENT, state: 'processed', subject: { anchor: ADD_BOOK_TO_CART, about: ADD_BOOK_TO_CART_ABOUT } })
      render(
        <>
          <SessionCommentsView comments={page.sessionComments} onShowList={() => panel.showComments()} />
          <RightPanelView panel={panel} files={page} />
        </>,
      )
      expect(await within(screen.getByLabelText('Comments')).findByRole('button', { name: /1 comment not sent/ })).toBeTruthy()
    })

    it("When the Person presses the words of the guidance panel's comment count", () => {
      fireEvent.click(within(screen.getByLabelText('Comments')).getByRole('button', { name: /1 comment not sent/ }))
    })

    it("Then the right panel lists checkout-flow's comments, *order.py:L12-L14* not sent and *split this by payment* on *Add Book To Cart* processed, each with what it is on and its state", () => {
      expect(listed()).toEqual([
        `${EMPTY_CART_COMMENT.anchor} — not sent${EMPTY_CART_COMMENT.text}`,
        `${ADD_BOOK_TO_CART_ABOUT} — processed${SPLIT_BY_PAYMENT}`,
      ])
    })
  })
})
