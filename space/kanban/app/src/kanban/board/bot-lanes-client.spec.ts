import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { BoardOnProject, ticketOn } from 'test-utils/board-page-support'

import type { TicketClient } from '../ticket/ticket-client'
import type { BotLane } from './bot-lanes-client'
import type { BoardPage } from './board-page'

let board: BoardOnProject
let page: BoardPage

// One read of the board serves every example: none changes the project, only whether the page shows the lanes.
beforeAll(async () => {
  board = await BoardOnProject.start()
  board.reset()
  board.writeSession({ name: 'checkout-flow', title: 'Checkout flow', tags: ['urgent', 'bot:Patterns'] })
  board.writeSession({ name: 'gift-cards', title: 'Gift cards', parent: 'checkout-flow' })
  board.writeSession({ name: 'gift-wrap', title: 'Gift wrap', parent: 'checkout-flow', tags: ['bot:History'] })
  board.writeSession({ name: 'returns', title: 'Returns', parent: 'checkout-flow', pulledOut: true })
  board.writeSession({ name: 'billing-report', title: 'Billing report', tags: ['bot:History'] })
  board.writeSession({ name: 'move-me', title: 'Move me', tags: ['bot: '] })
  board.write('.sessions/_backlog/hand-out-cards.md', '# Hand out cards\n\nTags: bot:lead\n')
  board.write('.sessions/_backlog/overlay-tests.md', '# Overlay tests\n\nTags: bot:Overlays, urgent\n\nAn idea.\n')
  board.write('.sessions/_backlog/checkout-ideas.md', '# Checkout ideas\n\nTags: bot:Patterns\n')
  page = (await board.page()).page
})

beforeEach(() => page.store.change({ hasBotLanes: true }))

afterAll(() => board.close())

const laneNamed = (name: string): BotLane => {
  const lane = page.botLanes.lanes.find(shown => shown.name === name)
  if (!lane) throw new Error(`The board shows no lane ${name}`)
  return lane
}
const childOf = (parent: string, name: string): TicketClient => ticketOn(page, parent).childTickets.find(child => child.client.name === name)!
const givenBy = (ticket: TicketClient, keepsParent = true) => Object.fromEntries(page.botLanes.lanes.map(lane => [lane.name, lane.givenTo(ticket, keepsParent)]))

describe('Divide Board Into Swimlanes', () => {
  describe('the lanes of the board', () => {
    it('should be one for each bot by name, then the one with no bot, then those with nothing in the Backlog, then the lead whatever its capitals', () => {
      expect(page.botLanes.lanes.map(lane => lane.name)).toEqual(['Overlays', 'Patterns', 'No bot', 'History', 'lead'])
    })

    it('should each show the tickets tagged with their bot', () => {
      const shown = laneNamed('History').ticketsOf(page.board.tickets)
      expect(shown.map(ticket => ticket.client.name)).toEqual(['billing-report'])
    })

    it('should show a ticket whose tag names no bot in the lane with no bot', () => {
      expect(laneNamed('No bot').ticketsOf([ticketOn(page, 'move-me')])).toHaveLength(1)
    })

    it('should show each backlog item in the lane of the bot its Tags line names, and one with none in the lane with no bot', () => {
      expect(laneNamed('Overlays').itemsOf(page.board.backlogItems).map(item => item.title)).toEqual(['Overlay tests'])
      expect(laneNamed('No bot').itemsOf(page.board.backlogItems).map(item => item.title)).toEqual(['Search the catalog'])
    })

    it("should show a child pulled out with no bot of its own in its parent's lane", () => {
      expect(laneNamed('Patterns').ticketsOf([ticketOn(page, 'returns')])).toHaveLength(1)
    })
  })

  describe('a dragged ticket', () => {
    it('should be given the bot of each lane but its own', () => {
      expect(givenBy(ticketOn(page, 'billing-report'))).toEqual({ History: null, Overlays: { bot: 'Overlays' }, Patterns: { bot: 'Patterns' }, 'No bot': { bot: null }, lead: { bot: 'lead' } })
    })

    it("should keep no tag of its own in its parent's lane when it is a child with none", () => {
      expect(givenBy(childOf('checkout-flow', 'gift-cards')).Patterns).toBeNull()
    })

    it("should be given its parent's bot in that lane when it is a child of another bot", () => {
      expect(givenBy(childOf('checkout-flow', 'gift-wrap')).Patterns).toEqual({ bot: 'Patterns' })
    })

    it("should be given its lane's bot when it leaves its parent for good", () => {
      expect(givenBy(childOf('checkout-flow', 'gift-cards'), false).Patterns).toEqual({ bot: 'Patterns' })
    })

    // Without a tag of its own a child shows in its parent's lane, so the lane with no bot cannot keep it.
    it('should be refused by the lane with no bot while it keeps a parent that has a bot', () => {
      const child = childOf('checkout-flow', 'gift-cards')
      expect([laneNamed('No bot').takes(child, true), laneNamed('No bot').takes(child, false)]).toEqual([false, true])
    })

    it("should be given the bot of another lane's card", () => {
      expect(page.botLanes.laneOf(ticketOn(page, 'checkout-flow')).givenTo(ticketOn(page, 'billing-report'), true)).toEqual({ bot: 'Patterns' })
    })

    it('should keep its bot wherever it goes with the lanes off', () => {
      page.store.change({ hasBotLanes: false })
      expect(page.botLanes.laneOf(ticketOn(page, 'checkout-flow')).givenTo(ticketOn(page, 'billing-report'), true)).toBeNull()
    })
  })

  describe('a dragged backlog item', () => {
    it('should be given the bot of each lane but its own', () => {
      const [item] = laneNamed('Overlays').itemsOf(page.board.backlogItems)
      expect([laneNamed('Overlays').givenToItem(item), laneNamed('Patterns').givenToItem(item), laneNamed('No bot').givenToItem(item)]).toEqual([null, { bot: 'Patterns' }, { bot: null }])
    })
  })

  describe('the switch', () => {
    afterEach(() => vi.unstubAllGlobals())

    it('should be off until the person turns it on', () => {
      expect(board.unreadPage().page.botLanes.isOn).toBe(false)
    })

    it('should be remembered by the browser', () => {
      const kept = new Map<string, string>()
      vi.stubGlobal('localStorage', { getItem: (key: string) => kept.get(key) ?? null, setItem: (key: string, text: string) => void kept.set(key, text) })
      board.unreadPage().page.layout.toggleBotLanes()
      expect(board.unreadPage().page.botLanes.isOn).toBe(true)
    })
  })
})
