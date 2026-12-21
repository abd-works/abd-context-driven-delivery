// Comment In Rendered View, as story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/
// review_files_in_files_app_story.test.md writes it (Review Files With Comments): a selection on a rendered markdown
// page is read as the file's lines it was drawn from, and the comments on the file show at their first lines. What a
// comment is on, and keeping it, is Python's (Comments); the page on its real server is proved by
// comment-in-rendered-view.story.ui_e2e_spec.py beside those scenarios.
import { describe, expect, it } from 'vitest'

import type { FileCommentData } from '../../../space/session/web/generated/session'

import { markdownPage } from './markdown-page'
import { RENDERED_CALLOUT_BLOCK } from './rendered-callouts'
import { RENDERED_COMMENT_MARKER, markComments, selectedLinesIn } from './rendered-comments'

// Seed: a story map as the rendered view draws it, front matter, a heading, a tree of epics and stories, a table and code.
const STORY_MAP = [
  '---', // 1
  'fidelity: [discovery]', // 2
  '---', // 3
  '# Story Map', // 4
  '', // 5
  '(E) Remove Tickets', // 6
  '    (S) Person --> Handle Ticket Deletion', // 7
  '    (S) Person --> Delete Ticket', // 8
  '', // 9
  '| Story | Size |', // 10
  '|---|---|', // 11
  '| Delete Ticket | S |', // 12
  '', // 13
  '```', // 14
  'ticket.delete()', // 15
  '```', // 16
].join('\n')

function drawnPage(): HTMLElement {
  const page = document.createElement('div')
  page.innerHTML = markdownPage(STORY_MAP, [], 1, 0, true)
  document.body.replaceChildren(page)
  return page
}

// The text node holding words, among the page's own text.
function textHolding(page: Element, words: string): Text {
  const walker = document.createTreeWalker(page, NodeFilter.SHOW_TEXT)
  for (let node = walker.nextNode(); node; node = walker.nextNode()) if (node.textContent?.includes(words)) return node as Text
  throw new Error(`no text holds ${words}`)
}

// A selection from the start of from to the end of to, as a person's drag makes it.
function selected(page: Element, from: string, to: string): Range {
  const range = document.createRange()
  const start = textHolding(page, from)
  const end = textHolding(page, to)
  range.setStart(start, start.textContent!.indexOf(from))
  range.setEnd(end, end.textContent!.indexOf(to) + to.length)
  return range
}

const comment = (anchor: string, start: number, end: number, state: FileCommentData['state'] = 'not_sent'): FileCommentData =>
  ({ anchor, path: '.context/story-map.md', text: 'say why', state, range: { start_line: start, end_line: end } }) as unknown as FileCommentData

describe('a rendered markdown page a person comments on', () => {
  describe('with text selected on one line', () => {
    it('should read the selection as that line of the file', () => {
      const page = drawnPage()
      expect(selectedLinesIn(page, selected(page, 'Handle', 'Deletion'))).toEqual({ start: 7, end: 7 })
    })
  })

  describe('with text selected across lines', () => {
    it('should read the selection as the lines it runs from and to', () => {
      const page = drawnPage()
      expect(selectedLinesIn(page, selected(page, 'Remove', 'Delete Ticket'))).toEqual({ start: 6, end: 8 })
    })
  })

  describe('with a whole line selected up to the start of the next', () => {
    it('should not take the next line', () => {
      const page = drawnPage()
      const range = selected(page, 'Handle', 'Deletion')
      const next = textHolding(page, 'Person --> Delete Ticket')
      range.setEnd(next, 0)
      expect(selectedLinesIn(page, range)).toEqual({ start: 7, end: 7 })
    })
  })

  describe('with text selected in a table, a code block and the front matter', () => {
    it('should read a table cell as its row of the file', () => {
      const page = drawnPage()
      const cell = page.querySelectorAll('tbody td')[0]!
      expect(selectedLinesIn(page, selected(cell, 'Delete', 'Ticket'))).toEqual({ start: 12, end: 12 })
    })

    it('should read a line of code as its line of the file', () => {
      const page = drawnPage()
      expect(selectedLinesIn(page, selected(page, 'ticket.delete', 'ticket.delete'))).toEqual({ start: 15, end: 15 })
    })

    it('should read a fact of the front matter as its line of the file', () => {
      const page = drawnPage()
      expect(selectedLinesIn(page, selected(page, 'fidelity', 'discovery'))).toEqual({ start: 2, end: 2 })
    })
  })

  describe('with nothing selected', () => {
    it('should read no lines', () => {
      const page = drawnPage()
      const range = document.createRange()
      range.setStart(textHolding(page, 'Handle'), 0)
      expect(selectedLinesIn(page, range)).toBeNull()
    })
  })

  describe('with text selected in a callout opened in place', () => {
    it("should read no lines, since the callout shows another file's", () => {
      const page = drawnPage()
      const block = document.createElement('div')
      block.className = RENDERED_CALLOUT_BLOCK
      block.innerHTML = markdownPage('Another file', [], 40, 0, true)
      page.append(block)
      expect(selectedLinesIn(page, selected(block, 'Another', 'file'))).toBeNull()
    })
  })

  describe('with comments on the file', () => {
    it('should mark each comment at its first line', () => {
      const page = drawnPage()
      markComments(page, [comment('.context/story-map.md:L7-L8', 7, 8)], () => {})
      const marker = page.querySelector(`.${RENDERED_COMMENT_MARKER}`)
      expect(marker?.parentElement?.textContent).toContain('Handle Ticket Deletion')
    })

    it('should colour each marker by its state', () => {
      const page = drawnPage()
      markComments(page, [comment('.context/story-map.md:L7-L7', 7, 7, 'sent')], () => {})
      expect(page.querySelector(`.${RENDERED_COMMENT_MARKER}`)?.classList.contains('is-sent')).toBe(true)
    })

    it('should mark a comment that starts on a blank line at the next line drawn', () => {
      const page = drawnPage()
      markComments(page, [comment('.context/story-map.md:L5-L6', 5, 6)], () => {})
      expect(page.querySelector(`.${RENDERED_COMMENT_MARKER}`)?.parentElement?.textContent).toContain('Remove Tickets')
    })

    it('should show the comments as they are now, the ones taken away no longer marked', () => {
      const page = drawnPage()
      markComments(page, [comment('a', 6, 6), comment('b', 7, 7)], () => {})
      markComments(page, [comment('b', 7, 7)], () => {})
      expect([...page.querySelectorAll<HTMLElement>(`.${RENDERED_COMMENT_MARKER}`)].map(marker => marker.dataset.anchor)).toEqual(['b'])
    })

    it('should open the comment its marker is pressed on', () => {
      const page = drawnPage()
      const opened: string[] = []
      markComments(page, [comment('.context/story-map.md:L7-L7', 7, 7)], anchor => opened.push(anchor))
      page.querySelector<HTMLElement>(`.${RENDERED_COMMENT_MARKER}`)?.click()
      expect(opened).toEqual(['.context/story-map.md:L7-L7'])
    })
  })
})

describe('a rendered markdown page drawn without line numbers', () => {
  it('should draw no element naming a line, so a callout section and the plain page stay as they were', () => {
    const page = document.createElement('div')
    page.innerHTML = markdownPage(STORY_MAP)
    expect(page.querySelectorAll('[data-source-line]').length).toBe(0)
  })
})
