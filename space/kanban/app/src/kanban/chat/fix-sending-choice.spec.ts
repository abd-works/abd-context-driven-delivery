// The chat chosen for every window's messages and Send directly, as the CDD Kanban reads and turns them through
// FixSending (space/session/fix_sending.py), against a fake fix-sending server that answers at once. The choice itself is
// Python's (space/session/fix_sending_spec.py); chat-client.spec.ts sends through a real cdd server.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { ChatData } from '../../../../../../harness/chat/web/generated/chat'

import { BoardApi } from '../board/board-api'
import { BoardPage } from '../board/board-page'
import { PageFailures } from '../board/page-failures'
import { BoardStore } from '../shared/board-store'
import { ChatClient } from './chat-client'

const CHECKOUT_CHAT: ChatData = { id: 'checkout-chat', name: 'checkout', is_busy: false, folder: 'C:/dev/shop' }
const BILLING_CHAT: ChatData = { id: 'billing-chat', name: 'billing', is_busy: true, folder: 'C:/dev/shop' }
// The scenario Hold the chat chosen in every open window: a choice made in another window shows within a second.
const WITHIN_A_SECOND = 1000

type Asked = { path: string; body: Record<string, unknown> }

// FixSending as the cdd server keeps it for every window: the chats checking in, the chat chosen and Send directly.
// Every other route answers null, as a tool that answers nothing does.
class FakeFixSending {
  chats: ChatData[] = [CHECKOUT_CHAT, BILLING_CHAT]
  chosen = ''
  sendsDirectly = false
  readonly asked: Asked[] = []

  readonly send = async (path: string, init?: RequestInit): Promise<Response> => {
    const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {}
    this.asked.push({ path, body })
    if (path === '/api/fix-sending/choose-chat') this.chosen = String(body.chat)
    if (path === '/api/fix-sending/send-directly') this.sendsDirectly = Boolean(body.is_on)
    if (path === '/api/fix-sending/show-after') await this.changedFrom(Number(body.version), init?.signal ?? undefined)
    return new Response(JSON.stringify(path.startsWith('/api/fix-sending/') ? this.state : null), { status: 200 })
  }

  // As FixSending.show_after waits: until where messages go reads other than at version, looking each second, or 25 s.
  private async changedFrom(version: number, signal: AbortSignal | undefined): Promise<void> {
    for (let waited = 0; waited < 25_000 && this.version === version; waited += 1000) {
      await new Promise(resolve => setTimeout(resolve, 1000))
      if (signal?.aborted) throw signal.reason
    }
  }

  private get version(): number {
    return [...JSON.stringify([this.chats, this.chosen, this.sendsDirectly])].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 1_000_003, 1)
  }

  private get state() {
    return { chats: this.chats, chat: this.chats.find(chat => chat.id === this.chosen) ?? null, sends_directly: this.sendsDirectly, version: this.version }
  }

  askedTo(route: string): Asked[] {
    return this.asked.filter(each => each.path === `/api/fix-sending/${route}`)
  }
}

function kanbanOn(server: FakeFixSending): { chat: ChatClient; store: BoardStore } {
  const store = new BoardStore()
  return { chat: new ChatClient(store, new BoardApi(store, new PageFailures(store, server.send, ''), server.send, '')), store }
}

describe('The chat chosen for messages, as the CDD Kanban reads it', () => {
  describe('with a chat chosen in another window', () => {
    async function read() {
      const server = new FakeFixSending()
      server.chosen = BILLING_CHAT.id
      const kanban = kanbanOn(server)
      await kanban.chat.readChoice()
      return kanban.store.state
    }

    it('should list the chats checking in', async () => {
      expect((await read()).chats.map(chat => chat.id)).toEqual(['checkout-chat', 'billing-chat'])
    })

    it('should show the chat FixSending keeps as the chat chosen', async () => {
      expect((await read()).targetChat).toBe('billing-chat')
    })
  })

  describe('with the chat chosen no longer checking in', () => {
    it('should show no chat chosen', async () => {
      const server = new FakeFixSending()
      const kanban = kanbanOn(server)
      server.chosen = BILLING_CHAT.id
      await kanban.chat.readChoice()
      server.chats = [CHECKOUT_CHAT]
      await kanban.chat.readChoice()
      expect(kanban.store.state.targetChat).toBeNull()
    })
  })

  describe('that a person chooses a chat in', () => {
    async function chosen() {
      const server = new FakeFixSending()
      const kanban = kanbanOn(server)
      await kanban.chat.readChoice()
      await kanban.chat.choose(BILLING_CHAT.id)
      return { server, state: kanban.store.state }
    }

    it("should keep the choice in FixSending, for every window", async () => {
      expect((await chosen()).server.askedTo('choose-chat').map(each => each.body)).toEqual([{ chat: 'billing-chat' }])
    })

    it('should show the chat chosen', async () => {
      expect((await chosen()).state.targetChat).toBe('billing-chat')
    })
  })

  describe('with Send directly turned on in another window', () => {
    it('should show the switch on', async () => {
      const server = new FakeFixSending()
      server.sendsDirectly = true
      const kanban = kanbanOn(server)
      await kanban.chat.readChoice()
      expect(kanban.store.state.sendsDirectly).toBe(true)
    })
  })

  describe("that a person turns Send directly on in", () => {
    async function turned() {
      const server = new FakeFixSending()
      const kanban = kanbanOn(server)
      await kanban.chat.readChoice()
      await kanban.chat.sendDirectly(true)
      return { server, state: kanban.store.state }
    }

    it("should turn FixSending's switch, for every window", async () => {
      expect((await turned()).server.askedTo('send-directly').map(each => each.body)).toEqual([{ is_on: true }])
    })

    it('should show the switch on', async () => {
      expect((await turned()).state.sendsDirectly).toBe(true)
    })
  })
})

describe('The CDD Kanban, open beside the guidance panel', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  describe('with a chat chosen in the guidance panel', () => {
    it('should show it in its chat picker within a second, with no press', async () => {
      const server = new FakeFixSending()
      server.chosen = CHECKOUT_CHAT.id
      const page = new BoardPage(server.send, '')
      const stop = page.start()
      await vi.advanceTimersByTimeAsync(0)
      server.chosen = BILLING_CHAT.id
      await vi.advanceTimersByTimeAsync(WITHIN_A_SECOND)
      stop()
      expect(page.store.state.targetChat).toBe('billing-chat')
    })

    it('should show it at once on opening, before any timer fires', async () => {
      const server = new FakeFixSending()
      server.chosen = BILLING_CHAT.id
      const page = new BoardPage(server.send, '')
      const stop = page.start()
      await vi.advanceTimersByTimeAsync(0)
      stop()
      expect(page.store.state.targetChat).toBe('billing-chat')
    })

    // Card 3950cfa1e48b: the page read FixSending every 500 ms; it holds one wait on it instead.
    it('should read it once, then hold one wait on it while nothing changes', async () => {
      const server = new FakeFixSending()
      const page = new BoardPage(server.send, '')
      const stop = page.start()
      await vi.advanceTimersByTimeAsync(4000)
      stop()
      expect([server.askedTo('show').length, server.askedTo('show-after').length]).toEqual([0, 2])
    })
  })

  describe('that has been closed', () => {
    it('should read FixSending no more', async () => {
      const server = new FakeFixSending()
      const stop = new BoardPage(server.send, '').start()
      await vi.advanceTimersByTimeAsync(WITHIN_A_SECOND)
      stop()
      const readsAtClose = server.askedTo('show-after').length
      await vi.advanceTimersByTimeAsync(30_000)
      expect(server.askedTo('show-after').length).toBe(readsAtClose)
    })
  })

  describe('with its page hidden', () => {
    afterEach(() => vi.unstubAllGlobals())

    it('should read FixSending once, and hold no wait on it until the page is shown', async () => {
      vi.stubGlobal('document', { visibilityState: 'hidden', addEventListener: () => undefined, removeEventListener: () => undefined })
      const server = new FakeFixSending()
      const stop = new BoardPage(server.send, '').start()
      await vi.advanceTimersByTimeAsync(30_000)
      stop()
      expect([server.askedTo('show').length, server.askedTo('show-after').length]).toEqual([0, 1])
    })
  })
})
