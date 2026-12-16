import { describe, expect, it } from 'vitest'

import { BoardApi, type Send } from './board-api'
import { BoardPage } from './board-page'
import { PageFailures } from './page-failures'
import { BoardStore } from '../shared/board-store'

const CHAT = 'ad6c04ab-chat'
// Where a page tells the chat chosen for messages of a failure (FixSending.tell_failure).
const TELL_FAILURE = '/api/fix-sending/tell-failure'
const REFUSED = 'checkout-flow has children'

type Posted = { path: string; body: Record<string, unknown> }

// The board's server as the page reaches it: the chosen chat takes every failure, and every other call is refused.
function serverRefusing(posted: Posted[]): Send {
  return async (path, init) => {
    posted.push({ path, body: init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {} })
    if (path === TELL_FAILURE) return Response.json({ message: '1', kind: 'failure', text: '', sent_at: 0, state: 'waiting', reason: '' })
    return Response.json({ error: REFUSED }, { status: 409 })
  }
}

const failuresSent = (posted: Posted[]) => posted.filter(post => post.path === TELL_FAILURE).map(post => post.body)

// Every failure on the board page goes to the chat chosen for messages, as the guidance page sends its own.
describe('Send A Board Failure To The Chosen Chat', () => {
  describe('with a page a chat opened', () => {
    it('should send a refused call and where it happened to the chosen chat, naming the chat that opened the page', async () => {
      const posted: Posted[] = []
      const store = new BoardStore()
      const send = serverRefusing(posted)
      await new BoardApi(store, new PageFailures(store, send, CHAT), send).post('/ticket/checkout-flow/remove')
      await new Promise(done => setTimeout(done))
      expect(failuresSent(posted)).toEqual([{ failure: REFUSED, context: 'Calling /ticket/checkout-flow/remove from the Kanban board', opened_from: CHAT }])
    })

    it('should show the failure on the page', async () => {
      const store = new BoardStore()
      const send = serverRefusing([])
      await new BoardApi(store, new PageFailures(store, send, CHAT), send).post('/ticket/checkout-flow/remove')
      expect(store.state.toasts.map(toast => toast.text)).toEqual([REFUSED])
    })

    describe("that the board's read every two seconds meets again", () => {
      it('should send the failure to the chat once', async () => {
        const posted: Posted[] = []
        const page = new BoardPage(serverRefusing(posted), CHAT)
        await page.reader.refresh()
        await page.reader.refresh()
        await new Promise(done => setTimeout(done))
        expect(failuresSent(posted)).toHaveLength(1)
      })
    })
  })

  // Card 327a0824dc2a: a board no chat opened told no chat, though the person had chosen one for every window.
  describe('with a page no chat opened', () => {
    it('should send the failure to the chat chosen for messages', async () => {
      const posted: Posted[] = []
      const store = new BoardStore()
      const send = serverRefusing(posted)
      await new BoardApi(store, new PageFailures(store, send, ''), send).post('/ticket/checkout-flow/remove')
      await new Promise(done => setTimeout(done))
      expect(failuresSent(posted)).toEqual([{ failure: REFUSED, context: 'Calling /ticket/checkout-flow/remove from the Kanban board', opened_from: '' }])
    })
  })
})
