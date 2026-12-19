import { execFileSync } from 'node:child_process'
import { join } from 'node:path'

import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { BoardOnProject, ticketOn, type Asked } from 'test-utils/board-page-support'
import { writeInto } from 'test-utils/fixture-repo'

import { closingHeading, losesWork } from './activation-client'

// checkout-flow is the active ticket; billing-report is the one a person activates.
const ACTIVE = 'checkout-flow'
const CHOSEN = 'billing-report'

let board: BoardOnProject

beforeAll(async () => {
  board = await BoardOnProject.start()
  board.addOrigin()
})

beforeEach(() => board.reset())

afterAll(() => board.close())

const activatePosts = (asked: Asked[]) => asked.filter(request => request.path === `/api/ticket/${CHOSEN}/activate`)

// One press opens the ticket in its own worktree: there is nothing to ask first, because no chat moves between folders.
describe('Activate Ticket', () => {
  describe('Open a ticket in its own worktree', () => {
    async function activated() {
      const { page, asked } = await board.page()
      await page.activation.activate(ticketOn(page, CHOSEN))
      return { page, asked, opened: board.openedChats() }
    }

    it('should send the ticket alone, with no choices', async () => {
      const { asked } = await activated()
      expect(activatePosts(asked).map(request => request.body)).toEqual([{}])
    })

    it('should open no dialog', async () => {
      const { page } = await activated()
      expect(page.store.state.closing).toBeNull()
    })

    it('should select the ticket', async () => {
      const { page } = await activated()
      expect(page.store.state.selected).toBe(ticketOn(page, CHOSEN).address)
    })

    // With no chat working in its worktree yet, Activate starts one there, so the person is left with the ticket's chat.
    it('should start a new chat on its worktree', async () => {
      const { page, opened } = await activated()
      expect(opened.map(link => new URL(link).searchParams.get('folder'))).toEqual([ticketOn(page, CHOSEN).client.worktree])
    })

    it("should show the ticket's chat as opening", async () => {
      const { page } = await activated()
      expect(page.chat.opening.isOpeningFor(CHOSEN)).toBe(true)
    })

    it('should ask the person to confirm the new chat in the Claude app', async () => {
      const { page } = await activated()
      expect(page.store.state.toasts.at(-1)?.text).toBe(`Confirm the folder and send in the Claude app to start the chat of ${CHOSEN}`)
    })
  })

  describe('Work on the ticket from a chat in its worktree', () => {
    async function activated() {
      const { page } = await board.page()
      await board.connectChat(page, 'other-chat')
      const worktree = board.openWorktree(CHOSEN)
      await board.chat('ticket-chat', 'abd · first words', worktree).checkIn()
      await page.chat.readChoice()
      await page.reader.refresh()
      await page.activation.activate(ticketOn(page, CHOSEN))
      return page
    }

    it("should send the board's commands to that chat", async () => {
      expect((await activated()).store.state.targetChat).toBe('ticket-chat')
    })

    it('should say its chat is chosen', async () => {
      expect((await activated()).store.state.toasts.at(-1)?.text).toMatch(/^Billing report is open in its worktree .* · its chat is chosen$/)
    })
  })
})

// The active ticket works on a branch of its own in its own worktree, so closing it can commit and push that branch.
describe('Close Active Session', () => {
  async function closing() {
    board.openWorktree(ACTIVE)
    const { page, asked } = await board.page()
    await page.activation.startClosing(ticketOn(page, ACTIVE))
    return { page, asked }
  }

  it('should ask what to do with its work', async () => {
    const { page } = await closing()
    expect(closingHeading(page.store.state.closing!)).toBe('Close session Checkout flow')
  })

  it('should offer what closing can do with its branch and worktree', async () => {
    const { page } = await closing()
    expect(page.store.state.closing?.offeredLeaving).toEqual(['handoff', 'commit', 'push', 'merge', 'delete_branch', 'delete_worktree'])
  })

  it('should send what a person has ticked', async () => {
    const { page, asked } = await closing()
    page.activation.toggleLeaving('handoff')
    await page.activation.confirm()
    expect(asked.find(request => request.path === `/api/ticket/${ACTIVE}/close`)?.body).toEqual({ leaving: ['handoff'] })
  })

  it('should select the ticket in Complete', async () => {
    const { page } = await closing()
    await page.activation.confirm()
    expect(page.store.state.selected).toBe('Complete/checkout-flow')
  })

  // A ticket open in its own worktree closes from the main board too, while no chat working on it is chosen.
  describe('that is open in its worktree with no chat of its own chosen', () => {
    async function pressed() {
      board.openWorktree(CHOSEN)
      const { page } = await board.page()
      await ticketOn(page, CHOSEN).chatPrompts.startClose()
      return page
    }

    it('should say the ticket is open', async () => {
      board.openWorktree(CHOSEN)
      const { page } = await board.page()
      expect(ticketOn(page, CHOSEN).client.isOpen).toBe(true)
    })

    it('should ask what to do with its work', async () => {
      expect(closingHeading((await pressed()).store.state.closing!)).toBe('Close session Billing report')
    })
  })

  // Python closes it and places it in one call, so a close it refuses leaves the ticket open where it was.
  describe('that a person dropped it above a closed card', () => {
    async function closedAbove() {
      board.openWorktree(ACTIVE)
      const { page, asked } = await board.page()
      const shipped = page.board.tickets.find(ticket => ticket.client.name === 'shipped-work')!
      await ticketOn(page, ACTIVE).drops.dropAbove(shipped)
      page.activation.toggleLeaving('handoff')
      const leaving = page.store.state.closing!.leaving
      await page.activation.confirm()
      const sent = asked.filter(request => request.path.startsWith(`/api/ticket/${ACTIVE}/`) && !request.path.endsWith('/close-choices'))
      return { sent: sent.map(request => [request.path, request.body]), leaving }
    }

    it('should close it above that card in one call, with what the person ticked', async () => {
      const { sent, leaving } = await closedAbove()
      expect(sent).toEqual([[`/api/ticket/${ACTIVE}/move-before`, { other: 'shipped-work', leaving }]])
    })
  })

  describe('that a person has cancelled', () => {
    async function cancelled() {
      const { page, asked } = await closing()
      page.activation.cancel()
      return { page, asked }
    }

    it('should close the dialog', async () => {
      const { page } = await cancelled()
      expect(page.store.state.closing).toBeNull()
    })

    it('should send nothing', async () => {
      const { asked } = await cancelled()
      expect(asked.filter(request => request.path === `/api/ticket/${ACTIVE}/close`)).toEqual([])
    })
  })
})

// Deleting a worktree or a branch without a commit takes the work nobody committed with it, so the Close dialog warns
// while those are the choices made, and the toast after the close names the files that went.
describe('Protect Work When Closing Session', () => {
  async function closing() {
    const worktree = board.openWorktree(ACTIVE)
    writeInto(join(worktree, 'notes.txt'), 'A note nobody committed.\n')
    const { page } = await board.page()
    await page.activation.startClosing(ticketOn(page, ACTIVE))
    return page
  }

  it('should hold the files in its worktree that nobody committed', async () => {
    expect((await closing()).store.state.closing?.unsavedWork).toEqual(['notes.txt'])
  })

  it('should hold the warning that deleting the worktree without a commit loses them', async () => {
    expect((await closing()).store.state.closing?.warning).toContain("Deleting checkout-flow's worktree or branch without a commit loses the work")
  })

  it('should not warn while nothing that removes the worktree is chosen', async () => {
    expect(losesWork((await closing()).store.state.closing!)).toBe(false)
  })

  it('should warn once deleting the worktree is chosen', async () => {
    const page = await closing()
    page.activation.toggleLeaving('delete_worktree')
    expect(losesWork(page.store.state.closing!)).toBe(true)
  })

  it('should warn once deleting the branch is chosen', async () => {
    const page = await closing()
    page.activation.toggleLeaving('delete_branch')
    expect(losesWork(page.store.state.closing!)).toBe(true)
  })

  it('should not warn once committing is chosen as well', async () => {
    const page = await closing()
    page.activation.toggleLeaving('delete_worktree')
    page.activation.toggleLeaving('commit')
    expect(losesWork(page.store.state.closing!)).toBe(false)
  })

  describe('that is closed deleting only its worktree', () => {
    it('should name the files whose work went with the worktree', async () => {
      const page = await closing()
      page.activation.toggleLeaving('delete_worktree')
      await page.activation.confirm()
      expect(page.store.state.toasts.at(-1)?.text).toBe('Checkout flow: worktree deleted · uncommitted work lost in notes.txt · Session Checkout flow closed')
    })
  })

  // What CDD writes into a session's folder as it saves, validates and logs an edit is no one's work, whatever the
  // repository's .gitignore holds.
  describe('in a repository whose .gitignore ignores none of the files CDD writes', () => {
    function worktreeHoldingOnlyWhatCddWrote(): void {
      const worktree = board.openWorktree(ACTIVE)
      writeInto(join(worktree, '.gitignore'), '')
      execFileSync('git', ['commit', '-q', '-m', 'Ignore nothing', '--', '.gitignore'], { cwd: worktree })
      const work = join(worktree, '.sessions', ACTIVE)
      for (const written of ['graph.json', 'graph.json.lock', 'session.json.lock', 'edited-graph.json', 'change-log.jsonl', 'progress-cache.json', join('validation-reports', 'scenarios-20261101T100000.json'), join('.context', 'checked-graphs', 'scenarios-20261101T100000', 'graph.json'), join('logs', 'dispatch.debug')]) {
        writeInto(join(work, written), '{}\n')
      }
    }

    it('should hold no unsaved work after a save, a validate and a logged edit', async () => {
      worktreeHoldingOnlyWhatCddWrote()
      const { page } = await board.page()
      await page.activation.startClosing(ticketOn(page, ACTIVE))
      expect(page.store.state.closing?.unsavedWork).toEqual([])
    })

    it('should not warn even with deleting the worktree chosen', async () => {
      worktreeHoldingOnlyWhatCddWrote()
      const { page } = await board.page()
      await page.activation.startClosing(ticketOn(page, ACTIVE))
      page.activation.toggleLeaving('delete_worktree')
      expect(losesWork(page.store.state.closing!)).toBe(false)
    })
  })

  describe('with a worktree that holds nothing uncommitted', () => {
    it('should not warn even with deleting the worktree chosen', async () => {
      board.openWorktree(ACTIVE)
      const { page } = await board.page()
      await page.activation.startClosing(ticketOn(page, ACTIVE))
      page.activation.toggleLeaving('delete_worktree')
      expect(losesWork(page.store.state.closing!)).toBe(false)
    })
  })
})
