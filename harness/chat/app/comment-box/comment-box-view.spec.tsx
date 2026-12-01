// The comment box on its own, as every page uses it: the Files app on lines of a file, the board on a violation and on a
// ticket. The box only collects words and shows a comment's state; what a comment is on and whether it reached the chat
// are Python's, proved by the story tests of each page (Review Files In Files App, Comment On Report Violation, Comment
// On Ticket). Here the page's operations are a fake that keeps each call in order.
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { createElement } from 'react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import { CommentableView, CommentCardView, CommentComposerView, type CommentComposing, type CommentHandling, type ShownComment } from './comment-box-view'

// What a page was asked to do with its comments, in order.
class FakeComments implements CommentComposing, CommentHandling {
  readonly calls: string[] = []

  async add(text: string) {
    this.calls.push(`add ${text}`)
  }
  async addAndSend(text: string) {
    this.calls.push(`add and send ${text}`)
  }
  async edit(anchor: string, text: string) {
    this.calls.push(`edit ${anchor} ${text}`)
  }
  async editAndSend(anchor: string, text: string) {
    this.calls.push(`edit and send ${anchor} ${text}`)
  }
  async send(anchor: string) {
    this.calls.push(`send ${anchor}`)
  }
  async remove(anchor: string) {
    this.calls.push(`remove ${anchor}`)
  }
}

// Seed: the comment a person wrote on checkout-flow's ticket, as a page hands it to the box.
const ON_TICKET: ShownComment = { anchor: 'ticket checkout-flow', text: 'Split out the refunds', state: 'not_sent' }
const SENT_ON_TICKET: ShownComment = { ...ON_TICKET, state: 'sent' }
// Interaction: the words a person types.
const WORDS = 'Rename it to Place Order'

const settle = () => new Promise(resolve => setTimeout(resolve, 0))
const comment = () => screen.getByRole('textbox', { name: 'Comment' })
const type = (words: string) => fireEvent.change(comment(), { target: { value: words } })
const press = (key: string, shiftKey = false) => fireEvent.keyDown(comment(), { key, shiftKey })
const button = (name: string) => screen.getByRole('button', { name }) as HTMLButtonElement

afterEach(cleanup)

describe('a comment box', () => {
  let comments: FakeComments
  let closed: number

  beforeEach(() => {
    comments = new FakeComments()
    closed = 0
  })

  describe('that is new', () => {
    beforeEach(() => {
      render(createElement(CommentComposerView, { heading: 'Comment on line 12', actions: comments, onDone: () => (closed += 1) }))
    })

    it('should head the box with what the comment is on', () => {
      expect(screen.getByText('Comment on line 12')).toBeTruthy()
    })

    it('should keep Add and send and Add off while nothing is written', () => {
      expect([button('Add and send').disabled, button('Add').disabled]).toEqual([true, true])
    })

    it('should keep nothing when Enter is pressed on no words', async () => {
      press('Enter')
      await settle()
      expect(comments.calls).toEqual([])
    })

    describe('with words written', () => {
      beforeEach(() => type(WORDS))

      it('should keep the words and send them to the chat when Enter is pressed', async () => {
        press('Enter')
        await settle()
        expect([comments.calls, closed]).toEqual([[`add and send ${WORDS}`], 1])
      })

      it('should start a new line, keeping nothing, when Shift+Enter is pressed', async () => {
        press('Enter', true)
        await settle()
        expect(comments.calls).toEqual([])
      })

      it('should keep the words without sending them when Add is pressed', async () => {
        fireEvent.click(button('Add'))
        await settle()
        expect([comments.calls, closed]).toEqual([[`add ${WORDS}`], 1])
      })

      it('should keep and send the words when Add and send is pressed', async () => {
        fireEvent.click(button('Add and send'))
        await settle()
        expect(comments.calls).toEqual([`add and send ${WORDS}`])
      })

      it('should close without keeping anything when Escape is pressed', async () => {
        press('Escape')
        await settle()
        expect([comments.calls, closed]).toEqual([[], 1])
      })
    })
  })

  describe('that is open on a comment not sent', () => {
    beforeEach(() => {
      render(createElement(CommentCardView, { comment: ON_TICKET, actions: comments, onClose: () => (closed += 1) }))
    })

    it('should show what the comment is on and that it is not sent', () => {
      expect([screen.getByText('ticket checkout-flow').textContent, screen.getByText('not sent').textContent]).toEqual(['ticket checkout-flow', 'not sent'])
    })

    it('should send the comment as it is when Enter is pressed on unchanged words', async () => {
      press('Enter')
      await settle()
      expect([comments.calls, closed]).toEqual([['send ticket checkout-flow'], 1])
    })

    it('should send it when Send is pressed', async () => {
      fireEvent.click(button('Send'))
      await settle()
      expect(comments.calls).toEqual(['send ticket checkout-flow'])
    })

    it('should keep Save off until the words change', () => {
      expect(button('Save').disabled).toBe(true)
    })

    it('should delete it when Delete is pressed', async () => {
      fireEvent.click(button('Delete'))
      await settle()
      expect([comments.calls, closed]).toEqual([['remove ticket checkout-flow'], 1])
    })

    describe('with its words changed', () => {
      beforeEach(() => type(WORDS))

      it('should save the new words without sending them when Save is pressed', async () => {
        fireEvent.click(button('Save'))
        await settle()
        expect(comments.calls).toEqual([`edit ticket checkout-flow ${WORDS}`])
      })

      it('should save and send the new words when Enter is pressed', async () => {
        press('Enter')
        await settle()
        expect(comments.calls).toEqual([`edit and send ticket checkout-flow ${WORDS}`])
      })
    })
  })

  describe('that is open on a comment already sent', () => {
    beforeEach(() => {
      render(createElement(CommentCardView, { comment: SENT_ON_TICKET, actions: comments, onClose: () => (closed += 1) }))
    })

    it('should offer no Send', () => {
      expect(screen.queryByRole('button', { name: 'Send' })).toBeNull()
    })

    it('should close, sending nothing again, when Enter is pressed on unchanged words', async () => {
      press('Enter')
      await settle()
      expect([comments.calls, closed]).toEqual([[], 1])
    })
  })
})

describe('something a person comments on', () => {
  let comments: FakeComments
  const shown = () => screen.getByText('checkout-flow')
  const menuItem = (name: string) => screen.getByRole('menuitem', { name })
  const draw = (props: Record<string, unknown>) =>
    render(createElement(CommentableView, { target: { heading: 'Comment on ticket checkout-flow' }, composing: comments, handling: comments, ...props }, createElement('span', null, 'checkout-flow')))

  beforeEach(() => {
    comments = new FakeComments()
  })

  describe('with no comment on it', () => {
    beforeEach(() => draw({}))

    it('should show no marker', () => {
      expect(screen.queryByRole('button', { name: /^Comment,/ })).toBeNull()
    })

    it('should offer Add comment when right-clicked', () => {
      fireEvent.contextMenu(shown())
      expect(menuItem('Add comment')).toBeTruthy()
    })

    it('should open a new comment box headed with what it is when Add comment is chosen', () => {
      fireEvent.contextMenu(shown())
      fireEvent.click(menuItem('Add comment'))
      expect(screen.getByRole('group', { name: 'New comment' }).textContent).toContain('Comment on ticket checkout-flow')
    })

    it('should keep and send what is written in the box', async () => {
      fireEvent.contextMenu(shown())
      fireEvent.click(menuItem('Add comment'))
      type(WORDS)
      press('Enter')
      await settle()
      expect(comments.calls).toEqual([`add and send ${WORDS}`])
    })
  })

  describe('with a comment sent', () => {
    beforeEach(() => draw({ target: { heading: 'Comment on ticket checkout-flow', comment: SENT_ON_TICKET } }))

    it("should show a marker by the comment's state", () => {
      expect(button('Comment, sent').className).toContain('is-sent')
    })

    it('should open the comment when its marker is pressed', () => {
      fireEvent.click(button('Comment, sent'))
      expect(screen.getByRole('group', { name: 'Comment on ticket checkout-flow' })).toBeTruthy()
    })

    it('should offer Open comment beside Add comment when right-clicked', () => {
      fireEvent.contextMenu(shown())
      expect(screen.getAllByRole('menuitem').map(item => item.textContent)).toEqual(['Add comment', 'Open comment'])
    })
  })

  describe('that is off', () => {
    it('should open no menu when right-clicked', () => {
      draw({ disabled: true })
      fireEvent.contextMenu(shown())
      expect(screen.queryByRole('menu')).toBeNull()
    })
  })
})
