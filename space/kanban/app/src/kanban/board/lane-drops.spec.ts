import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { BoardOnProject, ticketOn } from 'test-utils/board-page-support'

import type { BacklogItemClient } from '../backlog-item/backlog-item-client'
import type { BoardPage } from './board-page'

const OVERLAYS = { bot: 'Overlays' }

let board: BoardOnProject
let page: BoardPage

beforeAll(async () => {
  board = await BoardOnProject.start()
})

beforeEach(async () => {
  board.reset()
  board.writeSession({ name: 'move-me', title: 'Move me', tags: ['bot:Patterns', 'urgent', 'bot:History'] })
  board.write('.sessions/_backlog/overlay-tests.md', '# Overlay tests\n\nTags: bot:Patterns, urgent\n\nAn idea.\n')
  page = (await board.page()).page
})

afterAll(() => board.close())

const itemOn = (title: string): BacklogItemClient => page.board.backlogItems.find(item => item.title === title)!
const placeOf = (name: string) => {
  const { client } = page.board.tickets.find(ticket => ticket.client.name === name)!
  return [client.column.name, client.tags]
}

describe('Divide Board Into Swimlanes', () => {
  describe("a ticket dropped in another bot's lane", () => {
    it('should have that bot in place of every bot it had, in the same column', async () => {
      await ticketOn(page, 'move-me').drops.dropInStage('Discovery', false, true, OVERLAYS)
      await page.reader.refresh()
      expect(placeOf('move-me')).toEqual(['Discovery', ['urgent', 'bot:Overlays']])
    })

    it('should change its column and its bot together', async () => {
      await ticketOn(page, 'move-me').drops.dropInStage('Specification', false, true, OVERLAYS)
      await page.reader.refresh()
      expect(placeOf('move-me')).toEqual(['Specification', ['urgent', 'bot:Overlays']])
    })

    it('should have its bot back when its move is refused', async () => {
      await page.botLanes.moveTicket(ticketOn(page, 'move-me'), OVERLAYS, () => Promise.resolve(null))
      await page.reader.refresh()
      expect(placeOf('move-me')).toEqual(['Discovery', ['urgent', 'bot:Patterns']])
    })

    it('should have no bot in the lane with none', async () => {
      await ticketOn(page, 'move-me').drops.dropInStage('Discovery', false, true, { bot: null })
      await page.reader.refresh()
      expect(placeOf('move-me')).toEqual(['Discovery', ['urgent']])
    })

    it('should be an item of that bot when it was dropped on the Backlog', async () => {
      await ticketOn(page, 'move-me').drops.dropOn('Backlog', OVERLAYS)
      expect(itemOn('Move me').tags).toEqual(['bot:Overlays'])
    })

    it('should have that bot in Complete', async () => {
      await ticketOn(page, 'move-me').drops.dropOn('Complete', OVERLAYS)
      await page.reader.refresh()
      expect(placeOf('move-me')).toEqual(['Complete', ['urgent', 'bot:Overlays']])
    })
  })

  describe("a ticket in Complete dropped in another bot's lane there", () => {
    it('should stay closed and have that bot', async () => {
      const closed = page.board.tickets.find(ticket => ticket.client.name === 'shipped-work')!
      await closed.drops.dropOn('Complete', OVERLAYS)
      await page.reader.refresh()
      expect(placeOf('shipped-work')).toEqual(['Complete', ['bot:Overlays']])
    })
  })

  describe('an open ticket dropped on Complete in another lane', () => {
    it('should keep its bot until the person closes it', async () => {
      board.openWorktree('move-me')
      page = (await board.page()).page
      await ticketOn(page, 'move-me').drops.dropOn('Complete', OVERLAYS)
      const asked = ticketOn(page, 'move-me').client.tags
      await page.activation.confirm()
      expect([asked, placeOf('move-me')]).toEqual([['bot:Patterns', 'urgent', 'bot:History'], ['Complete', ['urgent', 'bot:Overlays']]])
    })
  })

  describe("a backlog item dropped in another bot's lane", () => {
    it('should have that bot in place of its own', async () => {
      await itemOn('Overlay tests').giveTo(OVERLAYS)
      await page.reader.refresh()
      expect(itemOn('Overlay tests').tags).toEqual(['urgent', 'bot:Overlays'])
    })

    it('should start as a ticket of that bot once the person chose its folder', async () => {
      await page.roots.openToStart(itemOn('Overlay tests'), OVERLAYS)
      const asked = itemOn('Overlay tests').tags
      await page.roots.use()
      expect([asked, placeOf('overlay-tests')]).toEqual([['bot:Patterns', 'urgent'], ['Discovery', ['urgent', 'bot:Overlays']]])
    })

    it('should have the bot of the card it was dropped beside', async () => {
      await itemOn('Search the catalog').take(itemOn('Overlay tests'), 'after', { bot: null })
      await page.reader.refresh()
      expect(itemOn('Overlay tests').tags).toEqual(['urgent'])
    })
  })
})
