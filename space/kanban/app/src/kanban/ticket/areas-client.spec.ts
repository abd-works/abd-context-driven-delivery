import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { BoardOnProject, ticketOn } from 'test-utils/board-page-support'

import type { BoardPage } from '../board/board-page'

// checkout-flow is the fixture's active ticket. Seed: the map and the payment class its areas name nodes of.
const TICKET = 'checkout-flow'
const STORY_MAP = '# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Customer --> Add Book\n\n## (E) Check Out\n\n### (S) Customer --> Pay\n\n### (S) Customer --> Show Receipt\n'
const FILL_CART = 'sell-books/fill-cart'
const PAY = 'sell-books/check-out/pay'
const SHOW_RECEIPT = 'sell-books/check-out/show-receipt'
const PAYMENT = 'shop/payment'

let board: BoardOnProject

beforeAll(async () => {
  board = await BoardOnProject.start()
})

beforeEach(async () => {
  await board.reset()
  board.write('.context/story-map.md', STORY_MAP)
  board.write('shop/__init__.py', '')
  board.write('shop/payment.py', 'class Payment:\n    def charge(self, amount: int) -> bool:\n        return amount > 0\n')
})

afterAll(() => board.close())

const shown = (page: BoardPage) => page.store.state.rootChoice?.areas ?? null
const namesIn = (page: BoardPage, area: string) => shown(page)?.nodes[area]?.map(node => [node.name, node.path])

// Seed: checkout-flow with Fill Cart as its primary area of change, Pay as an area impacted and the payment class as an
// area depended on, its areas open.
async function opened() {
  const { page } = await board.page()
  const session = ticketOn(page, TICKET).sessionClient
  // The graph is read before an area is set, since a path no node is at is refused.
  await session.matchingNodes('Pay')
  await session.setArea('primary_area_of_change', 'stories', [FILL_CART])
  await session.setArea('areas_impacted', 'stories', [PAY])
  await session.setArea('areas_depended_on', 'clean_engineering', [PAYMENT])
  await page.roots.openFor(ticketOn(page, TICKET))
  return page
}

describe('Choose Ticket Workpath And Areas', () => {
  describe("with a ticket's areas open", () => {
    it('should show the primary area of change, then the areas impacted, then the areas depended on', async () => {
      expect(Object.keys(shown(await opened())!.nodes)).toEqual(['primary_area_of_change', 'areas_impacted', 'areas_depended_on'])
    })

    it('should show each node by its name and path', async () => {
      const page = await opened()
      expect([namesIn(page, 'primary_area_of_change'), namesIn(page, 'areas_impacted'), namesIn(page, 'areas_depended_on')]).toEqual([[['Fill Cart', FILL_CART]], [['Pay', PAY]], [['Payment', PAYMENT]]])
    })

    describe('that a person looks for a node to add to the areas impacted', () => {
      async function found(text: string) {
        const page = await opened()
        page.areas.startFinding('areas_impacted')
        page.areas.type(text)
        await page.areas.find()
        return page
      }

      it('should offer the nodes whose name holds the text', async () => {
        expect(shown(await found('receipt'))?.finding?.found?.map(node => node.path)).toEqual([SHOW_RECEIPT])
      })

      it('should not offer one the area already holds', async () => {
        expect(shown(await found('pay'))?.finding?.found?.map(node => node.path)).toEqual([PAYMENT])
      })

      describe('and adds', () => {
        async function added() {
          const page = await found('receipt')
          await page.areas.add('areas_impacted', shown(page)!.finding!.found![0]!)
          return page
        }

        it('should show it after those the area held', async () => {
          expect(namesIn(await added(), 'areas_impacted')).toEqual([['Pay', PAY], ['Show Receipt', SHOW_RECEIPT]])
        })

        it("should keep it in the ticket's session", async () => {
          const page = await added()
          expect((await ticketOn(page, TICKET).sessionClient.areas())?.areas_impacted).toEqual({ stories: [PAY, SHOW_RECEIPT] })
        })

        it('should offer it no more', async () => {
          expect(shown(await added())?.finding?.found).toEqual([])
        })

        describe('and takes out again', () => {
          it('should show only those the area held before', async () => {
            const page = await added()
            await page.areas.takeOut('areas_impacted', shown(page)!.nodes.areas_impacted![1]!)
            expect(namesIn(page, 'areas_impacted')).toEqual([['Pay', PAY]])
          })
        })
      })
    })

    describe('that a person asks the chat to set up', () => {
      async function asked() {
        const page = await opened()
        const chat = await board.connectChat(page)
        await page.areas.setUpWithChat()
        return { page, chat }
      }

      it("should fill the chat's prompt, for the person to send", async () => {
        expect((await (await asked()).chat.checkIn())[0]?.kind).toBe('fill')
      })

      it('should close the dialog', async () => {
        expect((await asked()).page.store.state.rootChoice).toBeNull()
      })
    })
  })

  describe("with a ticket's areas holding a story renamed since", () => {
    it('should show its path with no name, so a person can take it out', async () => {
      const page = await opened()
      board.write('.context/story-map.md', STORY_MAP.replace('--> Pay', '--> Pay By Card'))
      await page.areas.read()
      expect(namesIn(page, 'areas_impacted')).toEqual([['', PAY]])
    })
  })
})
