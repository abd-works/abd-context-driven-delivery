import { afterEach, describe, expect, it, vi } from 'vitest'

import { BOARD_SERVER_DOWN, BoardApi, type Send } from './board-api'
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

const NOT_CONNECTED = 503
const ONE_MINUTE = 60_000

// The board's server while answers.refusing is set refuses every call but the chosen chat's with status, and otherwise
// answers each with nothing; the chosen chat always takes the failure.
function serverAnsweringWhile(answers: { refusing: boolean }, posted: Posted[], status = 409): Send {
  const refusing = serverRefusing(posted)
  return async (path, init) => {
    if (path === TELL_FAILURE) return refusing(path, init)
    posted.push({ path, body: {} })
    return answers.refusing ? Response.json({ error: REFUSED }, { status }) : new Response('')
  }
}

const failuresSent = (posted: Posted[]) => posted.filter(post => post.path === TELL_FAILURE).map(post => post.body)

// Every failure on the board page goes to the chat chosen for messages, as the guidance page sends its own.
describe('Send A Board Failure To The Chosen Chat', () => {
  afterEach(() => {
    vi.useRealTimers()
  })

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

  // Card 17972337918f: a failure the chat was told of once was never told again, so a fault that came back after the call
  // that failed had answered went silent for good. It ends when the call that failed answers; met again, it is told again.
  describe('with a call that fails, answers, then fails again', () => {
    it('should send the failure to the chat each time it comes back', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const answers = { refusing: true }
      const send = serverAnsweringWhile(answers, posted)
      const api = new BoardApi(store, new PageFailures(store, send, CHAT), send)
      await api.post('/board/show')
      answers.refusing = false
      await api.post('/board/show')
      answers.refusing = true
      await api.post('/board/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect(failuresSent(posted)).toHaveLength(2)
    })

    it('should not send it again when another call answers in between', async () => {
      const posted: Posted[] = []
      const store = new BoardStore()
      const answers = { refusing: true }
      const send = serverAnsweringWhile(answers, posted)
      const api = new BoardApi(store, new PageFailures(store, send, CHAT), send)
      await api.post('/board/show')
      answers.refusing = false
      await api.post('/chats/list')
      answers.refusing = true
      await api.post('/board/show')
      await new Promise(done => setTimeout(done))
      expect(failuresSent(posted)).toHaveLength(1)
    })
  })

  // Card ad1ef258e11e: a failure ended only when the first call that met it answered, so a failure met by a click and
  // then by the board's two-second read went silent when the read answered and failed again.
  describe('with a failure a click met and then the two-second read met', () => {
    it('should send it again when the read answers and fails again', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const answers = { refusing: true }
      const send = serverAnsweringWhile(answers, posted)
      const failures = new PageFailures(store, send, CHAT)
      const clicked = new BoardApi(store, failures, send)
      const read = new BoardApi(store, failures, send, '', false)
      await clicked.post('/board/show')
      await read.post('/board/show')
      answers.refusing = false
      await read.post('/board/show')
      answers.refusing = true
      await read.post('/board/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect(failuresSent(posted)).toHaveLength(2)
    })
  })

  // Card ad1ef258e11e: a call that fails, answers and fails again every few seconds told the chat each time.
  describe('with a call that fails and answers again and again within a minute', () => {
    it('should send the failure to the chat once for its first time and once more when the minute ends', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const answers = { refusing: true }
      const send = serverAnsweringWhile(answers, posted)
      const api = new BoardApi(store, new PageFailures(store, send, CHAT), send)
      for (let cycle = 0; cycle < 5; cycle++) {
        answers.refusing = true
        await api.post('/board/show')
        answers.refusing = false
        await api.post('/board/show')
        await vi.advanceTimersByTimeAsync(4_000)
      }
      const toldWithinTheMinute = failuresSent(posted).length
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect([toldWithinTheMinute, failuresSent(posted).length]).toEqual([1, 2])
    })
  })

  // The failure's toast goes after a few seconds; while its call goes on failing, the failure comes back on the page.
  describe('with a failure whose toast has gone and whose call never answers again', () => {
    it('should show it on the page again when the call fails again', async () => {
      vi.useFakeTimers()
      const store = new BoardStore()
      const send = serverRefusing([])
      const api = new BoardApi(store, new PageFailures(store, send, CHAT), send)
      await api.post('/board/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      const shownAfterItWent = store.state.toasts.length
      await api.post('/board/show')
      expect([shownAfterItWent, store.state.toasts.map(toast => toast.text)]).toEqual([0, [REFUSED]])
    })
  })

  describe('with the cdd server not connected, then answering, then not connected again', () => {
    it('should send the second outage to the chat too', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const answers = { refusing: true }
      const send = serverAnsweringWhile(answers, posted, NOT_CONNECTED)
      const api = new BoardApi(store, new PageFailures(store, send, CHAT), send)
      await api.post('/board/show')
      answers.refusing = false
      await api.post('/chats/list')
      answers.refusing = true
      await api.post('/board/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect(failuresSent(posted)).toHaveLength(2)
    })
  })

  // Issue 279: an install restarts the cdd server and the board's own server; the two-second read cut off by the restart
  // (ToolCallStopped), refused while the server stops (ServerStopping), or finding the board's server not yet answering
  // was shown as a failure and told to the chat, though nothing failed. The call waits and calls again quietly.
  describe.each(['ToolCallStopped', 'ServerStopping', 'CddNotConnected'])('with the cdd server restarting (%s), then answering', kind => {
    const restartingFor = (calls: number, posted: Posted[]): Send => {
      let refused = 0
      return async (path, init) => {
        if (path === TELL_FAILURE) return serverRefusing(posted)(path, init)
        posted.push({ path, body: {} })
        if (refused++ < calls) return Response.json({ error: `cdd board.show failed: ${kind}: restarting for an install`, kind }, { status: NOT_CONNECTED })
        return Response.json({ shown: true })
      }
    }

    it('should tell the chat nothing and show no failure, and answer once the server is back', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const send = restartingFor(2, posted)
      const read = new BoardApi(store, new PageFailures(store, send, CHAT), send, '', false).post('/board/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect([await read, failuresSent(posted), store.state.toasts.filter(toast => toast.isFailure), store.state.serverFailure]).toEqual([{ shown: true }, [], [], null])
    })
  })

  describe("with the board's own server restarting, then answering", () => {
    it('should tell the chat nothing and show no server down, and answer once the server is back', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      let unreachable = 2
      const send: Send = async (path, init) => {
        if (path === TELL_FAILURE) return serverRefusing(posted)(path, init)
        if (unreachable-- > 0) throw new TypeError('Failed to fetch')
        return Response.json({ shown: true })
      }
      const call = new BoardApi(store, new PageFailures(store, send, CHAT), send).post('/fix-sending/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect([await call, failuresSent(posted), store.state.serverFailure]).toEqual([{ shown: true }, [], null])
    })
  })

  // Issue 279 review: the server may have acted on an edit before its connection was cut, so an edit that met no server
  // is not sent again; an answer of a restart kind says nothing was kept, so an edit that met one is.
  describe("with an edit that finds the board's own server not answering", () => {
    it('should send it once and say the server is down', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      let sent = 0
      const send: Send = async (path, init) => {
        if (path === TELL_FAILURE) return serverRefusing(posted)(path, init)
        if (path.endsWith('/remove')) sent++
        throw new TypeError('Failed to fetch')
      }
      const edit = new BoardApi(store, new PageFailures(store, send, CHAT), send).post('/ticket/checkout-flow/remove')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect([await edit, sent, failuresSent(posted).map(told => told.failure)]).toEqual([null, 1, [BOARD_SERVER_DOWN]])
    })
  })

  describe('with an edit cut off by the cdd server restarting, then answering', () => {
    it('should send it again and answer', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      let cutOff = 1
      const send: Send = async (path, init) => {
        if (path === TELL_FAILURE) return serverRefusing(posted)(path, init)
        if (cutOff-- > 0) return Response.json({ error: 'ToolCallStopped: cut off', kind: 'ToolCallStopped' }, { status: NOT_CONNECTED })
        return Response.json({ removed: true })
      }
      const edit = new BoardApi(store, new PageFailures(store, send, CHAT), send).post('/ticket/checkout-flow/remove')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect([await edit, failuresSent(posted)]).toEqual([{ removed: true }, []])
    })
  })

  // Issue 279 review: every poll of the page met the restart and waited on its own, so calls piled up through the wait.
  describe('with two calls that meet the same restart', () => {
    it('should call again together, at the end of one wait', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const send: Send = async (path, init) => {
        if (path === TELL_FAILURE) return serverRefusing(posted)(path, init)
        posted.push({ path, body: {} })
        return Response.json({ error: 'ServerStopping: stopping', kind: 'ServerStopping' }, { status: NOT_CONNECTED })
      }
      const api = new BoardApi(store, new PageFailures(store, send, CHAT), send, '', false)
      const first = api.post('/board/show')
      await vi.advanceTimersByTimeAsync(900)
      const second = api.post('/chats/list')
      await vi.advanceTimersByTimeAsync(100)
      const calledByTheEndOfTheWait = posted.filter(post => post.path.startsWith('/api/')).length
      await vi.advanceTimersByTimeAsync(5 * ONE_MINUTE)
      await Promise.all([first, second])
      expect(calledByTheEndOfTheWait).toBe(4)
    })
  })

  describe('with a call that waits more than eight seconds for the cdd server to restart', () => {
    it('should not say it is still waiting on a busy server', async () => {
      vi.useFakeTimers()
      const store = new BoardStore()
      let restarting = 4
      const send: Send = async path => {
        if (path === TELL_FAILURE) return Response.json({})
        if (restarting-- > 0) return Response.json({ error: 'ServerStopping: stopping', kind: 'ServerStopping' }, { status: NOT_CONNECTED })
        return Response.json({ shown: true })
      }
      const toasts = vi.spyOn(store, 'toast')
      const call = new BoardApi(store, new PageFailures(store, send, CHAT), send).post('/fix-sending/show')
      await vi.advanceTimersByTimeAsync(ONE_MINUTE)
      expect([await call, toasts.mock.calls]).toEqual([{ shown: true }, []])
    })
  })

  describe('with the cdd server restarting for longer than the page waits', () => {
    it('should call again while it waits, then tell the chat once', async () => {
      vi.useFakeTimers()
      const posted: Posted[] = []
      const store = new BoardStore()
      const send = serverAnsweringWhile({ refusing: true }, posted, NOT_CONNECTED)
      const restarting: Send = async (path, init) => {
        if (path === TELL_FAILURE) return send(path, init)
        posted.push({ path, body: {} })
        return Response.json({ error: 'cdd board.show failed: ServerStopping: restarting', kind: 'ServerStopping' }, { status: NOT_CONNECTED })
      }
      const read = new BoardApi(store, new PageFailures(store, restarting, CHAT), restarting, '', false).post('/board/show')
      await vi.advanceTimersByTimeAsync(5 * ONE_MINUTE)
      await read
      const reads = posted.filter(post => post.path.endsWith('/board/show')).length
      expect([reads > 1, failuresSent(posted).length]).toEqual([true, 1])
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
