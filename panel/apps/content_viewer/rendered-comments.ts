import type { CSSProperties } from 'react'

import type { FileCommentData } from '../../../space/session/web/generated/session'
import { STATE_WORDS } from '@comment-box/comment-box-view'

import { BOX_INDENT } from './editor-comments'
import type { CommentLines } from '@guidance-panel/shared/files/file-comments-actions'
import { SOURCE_LINE } from './markdown-page'
import { RENDERED_CALLOUT_BLOCK } from './rendered-callouts'

// Comments on a markdown file's rendered page, as the source view keeps them on its lines: a selection on the page reads
// as the file's lines it was drawn from, by the element that ends each line drawn (markdownPage with numbersLines), and
// each comment shows as a marker by its state at its first line. What a comment is on, and every rule about it, stays
// Python's (Comments); this only reads the page and draws on it.

export const RENDERED_COMMENT_MARKER = 'rendered-comment-marker'
// The room between a line and the comment box under it.
const BOX_GAP = 4

// The page's own line ends, in the order they are drawn; a callout opened in place shows another file's lines, which
// a comment on this file is not on.
function lineEndsOf(page: Element): HTMLElement[] {
  return [...page.querySelectorAll<HTMLElement>(`[${SOURCE_LINE}]`)].filter(end => !end.closest(`.${RENDERED_CALLOUT_BLOCK}`))
}

const lineOf = (end: Element): number => Number(end.getAttribute(SOURCE_LINE))

// Whether any of the selection's text lies after the line end, so the selection reaches into the next line drawn.
function reachesPast(end: HTMLElement, selection: Range): boolean {
  const after = end.ownerDocument.createRange()
  after.setStartAfter(end)
  after.setEnd(selection.endContainer, selection.endOffset)
  return after.toString().trim() !== ''
}

// The file's lines a selection on page was drawn from: from the line its start is on to the line its end is on. A
// selection that ends where a line starts, as a whole paragraph selected does, does not take that line. None when the
// selection is empty or not on the page's own lines.
export function selectedLinesIn(page: Element, selection: Range | null): CommentLines | null {
  if (!selection || selection.collapsed || !page.contains(selection.commonAncestorContainer)) return null
  const ends = lineEndsOf(page)
  const first = ends.find(end => selection.comparePoint(end, 0) >= 0)
  if (!first) return null
  return { start: lineOf(first), end: lineOf(lastLineEnd(ends, selection) ?? first) }
}

// The end of the line the selection ends on: the last line end inside it, unless its text runs on past that end, then
// the next line end after it.
function lastLineEnd(ends: HTMLElement[], selection: Range): HTMLElement | undefined {
  const lastInside = ends.filter(end => selection.comparePoint(end, 0) === 0).at(-1)
  const next = ends.find(end => selection.comparePoint(end, 0) > 0)
  if (!lastInside) return next
  return next && reachesPast(lastInside, selection) ? next : lastInside
}

// The element ending the first line drawn of lines: the line itself, or, when it draws nothing, such as a blank line, the
// next line drawn within them, else the last drawn before them.
function lineEndFor(page: Element, start: number, end: number = start): HTMLElement | undefined {
  const ends = lineEndsOf(page)
  return ends.find(found => lineOf(found) >= start && lineOf(found) <= end) ?? ends.filter(found => lineOf(found) <= start).at(-1)
}

// A marker at the first line of each comment, coloured by its state, with its words on hover; a press opens the comment.
// The markers drawn before are taken away, so the page shows the comments as they are now.
export function markComments(page: Element, comments: FileCommentData[], onOpen: (anchor: string) => void): void {
  for (const marker of page.querySelectorAll(`.${RENDERED_COMMENT_MARKER}`)) marker.remove()
  for (const comment of comments) {
    const end = lineEndFor(page, comment.range.start_line, comment.range.end_line)
    if (!end) continue
    const marker = page.ownerDocument.createElement('button')
    marker.type = 'button'
    marker.className = `${RENDERED_COMMENT_MARKER} is-${comment.state}`
    marker.dataset.anchor = comment.anchor
    marker.title = `${comment.anchor}, ${STATE_WORDS[comment.state]}\n\n${comment.text}`
    marker.setAttribute('aria-label', `Comment ${comment.anchor}, ${STATE_WORDS[comment.state]}`)
    marker.addEventListener('click', event => {
      event.preventDefault()
      event.stopPropagation()
      onOpen(comment.anchor)
    })
    end.before(marker)
  }
}

// Where a comment box sits: under the last of its lines as the page draws it, inside the wrapper around the view.
export function placeUnderLine(page: Element | null, wrapper: HTMLElement | null, lines: CommentLines): CSSProperties {
  const shown = page ? lineEndFor(page, lines.end, lines.end) ?? lineEndFor(page, lines.start, lines.end) : undefined
  if (!shown || !wrapper) return { top: 0, left: BOX_INDENT }
  return { top: shown.getBoundingClientRect().bottom - wrapper.getBoundingClientRect().top + BOX_GAP, left: BOX_INDENT }
}
