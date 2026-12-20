import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { CddConnection } from '@cdd/cdd-connection'
import { BoardAdapter } from '../../../../web/generated/board'
import { TicketAdapter } from '../../../../web/generated/ticket'
import { BoardOnProject, RunningBoard, ticketOn } from 'test-utils/board-page-support'

import type { Send } from './board-api'
import { ageOf } from '../shared/board-brand'

const WAIT_MILLISECONDS = 10
// The generated route of App.install on the Kanban app, and what the install answers.
const KANBAN_INSTALL = '/app/Kanban/install'
const KANBAN_INSTALLED = { label: 'Kanban', status: 'running', port: 3020, url: 'http://127.0.0.1:3020/', server: { folder: '', command: [] } }
const NPM_FAILED = 'The Kanban install failed: npm error code ENOENT. Run npm install in the board folder.'

let board: BoardOnProject

beforeAll(async () => {
  board = await BoardOnProject.start()
})

beforeEach(() => board.reset())

afterAll(() => board.close())

const until = async (isReady: () => boolean): Promise<void> => {
  while (!isReady()) await new Promise(done => setTimeout(done, WAIT_MILLISECONDS))
}

const toastsOf = (page: { store: { state: { toasts: { text: string }[] } } }): string[] => page.store.state.toasts.map(toast => toast.text)

// A session closed under the name of one still open.
const closedTwinOf = (name: string, title: string) => board.writeSession({ name, title, folder: join('_complete', name) })

describe('Display Board', () => {
  describe('Display Connected Status', () => {
    it('should show a band when the board read answers that cdd is not connected', async () => {
      // The project folder is there, so the connection gets as far as starting cdd's connect script, with a Python that
      // is not on this machine: a folder that is not there is refused before cdd is asked, as its own failure.
      const python = process.env.CDD_PYTHON
      process.env.CDD_PYTHON = 'no-such-python-for-the-board-page'
      const lost = new CddConnection(tmpdir())
      const unreachable = await RunningBoard.on(lost)
      const { page } = unreachable.unreadPage()
      await page.reader.refresh()
      await unreachable.close()
      await lost.close()
      if (python === undefined) delete process.env.CDD_PYTHON
      else process.env.CDD_PYTHON = python
      expect(page.store.state.serverFailure).toContain('The cdd server is not connected')
    })

    it('should drop the band when cdd answers again', async () => {
      const { page } = await board.page()
      page.store.change({ serverFailure: 'lost' })
      await page.reader.refresh()
      expect(page.store.state.serverFailure).toBeNull()
    })

    it('should read the board once to find that out', async () => {
      const { page, asked } = await board.page()
      page.store.change({ serverFailure: 'lost' })
      await page.reader.refresh()
      expect(asked).toHaveLength(1)
    })

    it('should drop the band when the chat list answers, because the chats are read through cdd', async () => {
      const { page } = await board.page()
      page.store.change({ serverFailure: 'lost' })
      await page.chat.readChoice()
      expect(page.store.state.serverFailure).toBeNull()
    })

    describe('with a tool failing', () => {
      async function failed() {
        board.write('.sessions/_board.json', '{not json')
        const { page } = board.unreadPage()
        await page.reader.refresh()
        return page
      }

      it('should show no band', async () => {
        expect((await failed()).store.state.serverFailure).toBeNull()
      })

      it('should show a toast', async () => {
        // One ticket's unreadable session.json no longer fails the board's read, so the failing tool is the read of the
        // board's own file, which the failure names.
        const [toast, ...others] = toastsOf(await failed())
        expect([toast, others]).toEqual([expect.stringMatching(/^cdd board\.show failed: JsonFileUnreadable: .*[\\/]\.sessions[\\/]_board\.json is not a readable JSON object \(Expecting property name/), []])
      })
    })

    // Update installs the board again through Python's App.install, which really runs npm install and build in the board's
    // own folder, so the page's half is shown here with the install's answer given to the page; app_spec.py covers the
    // install itself.
    describe('that a person has pressed Update', () => {
      const updated = async (answer: Response) => {
        const installs: string[] = []
        const { page } = board.unreadPage(send => (path, init) => {
          if (!path.endsWith(KANBAN_INSTALL)) return send(path, init)
          installs.push(path)
          return Promise.resolve(answer.clone())
        })
        await page.reader.refresh()
        await page.update()
        return { page, installs }
      }
      const installed = () => new Response(JSON.stringify(KANBAN_INSTALLED), { status: 200 })
      const failed = () => new Response(JSON.stringify({ error: NPM_FAILED }), { status: 500 })

      it('should install the Kanban app through its generated client', async () => {
        expect((await updated(installed())).installs).toEqual([`/api${KANBAN_INSTALL}`])
      })

      it('should load the page again from the new build', async () => {
        expect((await updated(installed())).page.store.state.isNewBuild).toBe(true)
      })

      describe('with an install that fails', () => {
        it('should say in a toast why it failed', async () => {
          expect(toastsOf((await updated(failed())).page).at(-1)).toBe(NPM_FAILED)
        })

        it('should keep the page it has', async () => {
          expect((await updated(failed())).page.store.state.isNewBuild).toBe(false)
        })
      })
    })

    it('should show the band when the server itself does not answer', async () => {
      const stopped = await RunningBoard.on(board.project.cdd)
      await stopped.close()
      const { page } = stopped.unreadPage()
      await page.reader.refresh()
      expect(page.store.state.serverFailure).toContain('not answering')
    })
  })

  describe('Refresh Board After Tool Calls', () => {
    it('should keep the newer board when an older read answers late', async () => {
      const held: (() => void)[] = []
      const holding =
        (send: Send): Send =>
        async (path, init) => {
          const answer = await send(path, init)
          await new Promise<void>(release => held.push(release))
          return answer
        }
      const { page } = board.unreadPage(holding)
      const older = page.reader.refresh()
      await until(() => held.length === 1)
      await new TicketAdapter(board.project.cdd, 'move-me').moveTo('Discovery', true)
      const newer = page.reader.refresh()
      await until(() => held.length === 2)
      held[1]!()
      await newer
      held[0]!()
      await older
      expect(ticketOn(page, 'move-me').client.isDone).toBe(true)
    })
  })

  describe('Announce Ticket Changes', () => {
    it('should name the new column of a ticket that moves', async () => {
      const { page } = await board.page()
      await new TicketAdapter(board.project.cdd, 'move-me').moveTo('Discovery', true)
      await page.reader.refresh()
      expect(toastsOf(page)).toEqual(['Move me moved to Discovery · Done'])
    })

    it('should name a fidelity that is done', async () => {
      const { page } = await board.page()
      board.logOn('billing-report', 'generate /work stories story_map markdown stories', 'validate Stories story_map')
      await page.reader.refresh()
      expect(toastsOf(page)).toEqual(['stories-story-map done on billing-report'])
    })

    it('should say a ticket moved to the Backlog', async () => {
      const { page } = await board.page()
      await new TicketAdapter(board.project.cdd, 'back-to-backlog').movePrevious()
      await page.reader.refresh()
      expect(toastsOf(page)).toEqual(['Back to backlog moved to Backlog'])
    })

    it('should raise nothing on each read of a session open and closed under one name', async () => {
      closedTwinOf('billing-report', 'Billing report')
      const { page } = await board.page()
      await page.reader.refresh()
      expect(page.store.state.toasts).toEqual([])
    })

    it('should raise nothing on the first read', async () => {
      const { page } = board.unreadPage()
      await page.reader.refresh()
      expect(page.store.state.toasts).toEqual([])
    })
  })
})

describe('Arrange Board And Details', () => {
  describe('Resize Board And Details', () => {
    it('should give the board the height a drag asks for', () => {
      const { page } = board.unreadPage()
      page.layout.setBoardHeight(300, 900)
      expect(page.store.state.boardHeight).toBe(300)
    })

    it('should not let a drag close the board', () => {
      const { page } = board.unreadPage()
      page.layout.setBoardHeight(10, 900)
      expect(page.store.state.boardHeight).toBe(160)
    })

    it('should not let a drag close the details', () => {
      const { page } = board.unreadPage()
      page.layout.setBoardHeight(5000, 900)
      expect(page.store.state.boardHeight).toBe(650)
    })
  })

  describe('Expand Board Or Details', () => {
    it('should open with the board over the whole page', () => {
      const { page } = board.unreadPage()
      expect(page.store.state.expandedRegion).toBe('board')
    })

    it('should bring the details back when the board is collapsed', () => {
      const { page } = board.unreadPage()
      page.layout.toggleRegion('board')
      expect(page.store.state.expandedRegion).toBeNull()
    })

    it('should give the board the page again on a second press', () => {
      const { page } = board.unreadPage()
      page.layout.toggleRegion('board')
      page.layout.toggleRegion('board')
      expect(page.store.state.expandedRegion).toBe('board')
    })
  })
})

describe('Set Stage WIP Limit', () => {
  it('should save a whole number', async () => {
    const { page } = await board.page()
    await page.board.stageNamed('Discovery')!.submitWipLimit('4')
    const saved = await new BoardAdapter(board.project.cdd).show()
    expect(saved.columns.find(column => column.name === 'Discovery')?.wip_limit).toBe(4)
  })

  it('should read the board again', async () => {
    const { page } = await board.page()
    await page.board.stageNamed('Discovery')!.submitWipLimit('4')
    expect(page.board.stageNamed('Discovery')?.wipLimit).toBe(4)
  })

  it('should change nothing for a limit that is not a number', async () => {
    const { page, asked } = await board.page()
    await page.board.stageNamed('Discovery')!.submitWipLimit('many')
    expect(asked).toEqual([])
  })

  it('should send the header the server asks of a page on this machine', async () => {
    const { page } = await board.page()
    await page.board.stageNamed('Discovery')!.submitWipLimit('4')
    expect(page.store.state.toasts).toEqual([])
  })
})

describe('Display Ticket Details', () => {
  it('should show the active ticket with no card pressed', async () => {
    const { page } = await board.page()
    expect(page.board.selectedTicket?.client.name).toBe('checkout-flow')
  })

  it('should show main, the default session, with no other ticket opened', async () => {
    await board.activate(null)
    const { page } = await board.page()
    expect(page.board.selectedTicket?.client.name).toBe('main')
  })

  it('should tell a closed session from an open one of the same name', async () => {
    closedTwinOf('billing-report', 'Billing report')
    const { page } = await board.page()
    page.store.change({ selected: 'Complete/billing-report' })
    expect(page.board.selectedTicket?.client.column.name).toBe('Complete')
  })
})

describe('Display Ticket Card', () => {
  const HOUR = 3_600_000
  const STAMP = '2026-11-01T10:00:00Z'

  it('should say one hour in the singular', () => {
    expect(ageOf(Date.parse(STAMP) + HOUR, STAMP)).toBe('1 hour ago')
  })

  it('should say how many hours ago its ticket was worked on', () => {
    expect(ageOf(Date.parse(STAMP) + 13 * HOUR, STAMP)).toBe('13 hours ago')
  })

  it('should say a ticket with no activity has none', () => {
    expect(ageOf(Date.parse(STAMP), '')).toBe('no activity yet')
  })
})
