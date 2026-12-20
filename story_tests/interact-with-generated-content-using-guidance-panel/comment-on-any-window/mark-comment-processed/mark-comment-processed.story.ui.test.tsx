/**
 * Mark Comment Processed, the scenarios of how often the guidance page asks for the session's comments (card
 * 992fec96083f): 'Ask for the comments once while none is sent', 'Stop asking for the sent comments once the guidance
 * page closes' and 'Say when the sent comments were not read, and ask again'. The guidance panel's comments are drawn as
 * the guidance page draws them, on a server that counts each ask, on a clock the test moves. Run by the guidance panel
 * app's vitest, which this file's imports reach through the app's aliases.
 *
 * Story: Mark Comment Processed (.context/story-map.md, Comment On Any Window).
 */
import { act, cleanup, render, screen } from '@testing-library/react'
import { afterAll, beforeAll, describe, expect, it, vi } from 'vitest'

import { FilesPage } from '../../../../panel/apps/guidance_panel/shared/files/files-page'
import { linkTo } from '../../../../panel/apps/guidance_panel/shared/files/panel-of-files'
import { SessionCommentsView } from '../../../../panel/apps/guidance_panel/shared/files/session-comments-view'
import { CHECKOUT_FLOW, EMPTY_CART_COMMENT, NOT_ANSWERING, ORDER_FILE, SessionCommentsServer, checkoutChatChosen } from '../session-comments-server'

// How long one wait on the comments is held, and the first wait after an ask that failed (READ_AGAIN_AFTER_FAILURES_MS).
const WAIT_ENDS_AFTER = SessionCommentsServer.WAIT_ENDS_AFTER
const ASKS_AGAIN_AFTER_FAILURE = 2_000

const drawnFor = (server: SessionCommentsServer) => {
  const page = new FilesPage(server, linkTo(CHECKOUT_FLOW), undefined, undefined, checkoutChatChosen(server))
  return { page, ...render(<SessionCommentsView comments={page.sessionComments} onShowList={() => undefined} />) }
}

const waited = (milliseconds: number) => act(() => vi.advanceTimersByTimeAsync(milliseconds))

beforeAll(() => {
  vi.useFakeTimers()
})
afterAll(() => {
  vi.useRealTimers()
})

describe('Mark Comment Processed', () => {
  describe('Ask for the comments once while none is sent', () => {
    const server = new SessionCommentsServer()
    afterAll(cleanup)

    it("Given checkout-flow's comments hold *order.py:L12-L14*, not sent, and none sent", () => {
      server.seed(EMPTY_CART_COMMENT)
      expect(server.commentsOnLines.map((comment) => comment.state)).toEqual(['not_sent'])
    })

    it("When the guidance panel shows checkout-flow's comments", async () => {
      drawnFor(server)
      await waited(0)
      expect(screen.getByLabelText('Comments').textContent).toContain('1 comment not sent')
    })

    it("Then the page asks the cdd server for checkout-flow's comments once, and not again while none is sent", async () => {
      await waited(WAIT_ENDS_AFTER * 3)
      expect(server.shows).toBe(1)
    })
  })

  describe('Stop asking for the sent comments once the guidance page closes', () => {
    const server = new SessionCommentsServer()
    let page: FilesPage
    let closed: () => void = () => undefined
    // How many calls the page had made when it closed.
    let callsWhenClosed = 0
    afterAll(cleanup)

    it("Given checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*", () => {
      server.seed({ ...EMPTY_CART_COMMENT, state: 'sent' })
      expect(server.commentsOnLines.map((comment) => comment.state)).toEqual(['sent'])
    })

    it("Given the guidance panel waits on checkout-flow's comments with one ask held open while one is sent", async () => {
      server.holdNextWait()
      const drawn = drawnFor(server)
      page = drawn.page
      closed = drawn.unmount
      // order.py, which the comment is on, is shown, so a read of it that the held ask's answer started would be seen.
      await page.open(ORDER_FILE)
      await waited(0)
      // One ask read them, and one waits on them, held by the server.
      expect(server.shows).toBe(2)
    })

    it('When the Person closes the guidance page while an ask is still on its way', async () => {
      closed()
      callsWhenClosed = server.calls.length
      await waited(WAIT_ENDS_AFTER)
      expect(server.shows).toBe(2)
    })

    it("Then the page asks the cdd server for checkout-flow's comments no more, even after that ask answers", async () => {
      // The chat processes the comment, and the held ask answers with it.
      server.process(EMPTY_CART_COMMENT.anchor)
      server.letWaitGo()
      await waited(WAIT_ENDS_AFTER * 3)
      // No ask for the comments and no wait on them follows the close.
      expect(server.shows).toBe(2)
    })

    it("And checkout-flow's comments stay as they were before the page closed, and nothing more is read", () => {
      // The answer of the ask let go is dropped: the comments are kept as they were read before the close.
      expect(page.sessionComments.every.map((comment) => comment.state)).toEqual(['sent'])
      // No call at all follows the close: no read of order.py, which the answer would have started, nor anything else.
      expect(server.calls.slice(callsWhenClosed)).toEqual([])
      // Nothing is drawn of the answer: the page is closed.
      expect(screen.queryByLabelText('Comments')).toBeNull()
    })
  })

  describe('Say when the sent comments were not read, and ask again', () => {
    const server = new SessionCommentsServer()
    let page: FilesPage
    afterAll(cleanup)

    it("Given checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*", async () => {
      server.seed({ ...EMPTY_CART_COMMENT, state: 'sent' })
      page = drawnFor(server).page
      await waited(0)
      expect(page.sessionComments.every.map((comment) => comment.state)).toEqual(['sent'])
    })

    it("And the cdd server does not answer the next ask for checkout-flow's comments", () => {
      server.refuseNextShow()
    })

    it("When the guidance panel asks for checkout-flow's comments again", async () => {
      // The wait held open ends, and the ask that ends it is refused.
      await waited(WAIT_ENDS_AFTER)
      expect(server.shows).toBe(2)
    })

    it("Then the page says *The session's comments were not read*, with the server's reason", () => {
      expect(page.state.failures.map((each) => each.failure)).toContain(`The session's comments were not read: ${NOT_ANSWERING}`)
    })

    it('And once the chat has processed the comment and the server answers again, the guidance panel shows it processed', async () => {
      server.process(EMPTY_CART_COMMENT.anchor)
      await waited(ASKS_AGAIN_AFTER_FAILURE)
      expect(screen.getByRole('button', { name: /Clear processed/ }).textContent).toBe('Clear processed (1)')
    })
  })
})
