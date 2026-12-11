/** A waiting decision's question, cut into its words and the web addresses it names, so the band draws each address as a
 * link the person opens, where a plain string drew it as text nobody could click (card ce34a8e0f9ae). */

/** A run of the question's words, drawn as they are. */
export type QuestionWords = { words: string }

/** A web address the question names, drawn as a link to it; a link to a design canvas in a question that names a node
 * by its path carries that path (story), and its address opens the canvas's story explorer there. */
export type QuestionLink = { href: string; story?: string }

export type QuestionPart = QuestionWords | QuestionLink

/** An http or https address, up to the first space, quote or bracket that cannot be in it. */
const WEB_ADDRESS = /https?:\/\/[^\s<>"'`()[\]{}]+/g

/** Marks a sentence puts after an address, which belong to the sentence, not to the address. */
const SENTENCE_MARKS = /[.,;:!?]+$/

/** Where a design canvas is published: as an artifact, or in Claude Design. */
const DESIGN_CANVAS = /^https:\/\/claude\.ai\/(?:artifact|design)\//

/** A node a question names by its path, as the canvas's story explorer rows write it (id:sell-books/fill-cart/add-book-to-cart). */
const NODE_PATH = /\bid:([a-z0-9][a-z0-9-]*(?:\/[a-z0-9-]+)*)/i

/** What the band says under a decision that links to a design canvas: a link opens the canvas on its first page, and the
 * person turns on its play mode and opens its story explorer, which a link naming the step's path opens at that step. */
export const DESIGN_CANVAS_HOW_TO = "The design canvas link opens the canvas: switch it to play mode, then open the step's story in its story explorer to walk the step."
export const DESIGN_CANVAS_STORY_HOW_TO = "The design canvas link opens the canvas: switch it to play mode, then open its story explorer, which opens at the step's story."

/** The address that opens a design canvas's story explorer at the node path names: the only kind of name the artifact
 * page passes on to the canvas is a plain one, so the path is written #story~ with ~ for each /. */
export function canvasStoryLink(canvas: string, path: string): string {
  return `${canvas.split('#')[0]}#story~${path.split('/').join('~')}`
}

/** question cut into its words and the addresses it names, in order, leaving out its words before from, such as the
 * title the band already shows above it, but never an address; when it names a node by its path, each design canvas
 * link opens the canvas's story explorer at that node. */
export function questionParts(question: string, from = 0): QuestionPart[] {
  const parts: QuestionPart[] = []
  let at = 0
  for (const found of question.matchAll(WEB_ADDRESS)) {
    const href = found[0].replace(SENTENCE_MARKS, '')
    const start = found.index ?? 0
    pushWords(parts, question, Math.max(at, from), start)
    parts.push({ href })
    at = start + href.length
  }
  pushWords(parts, question, Math.max(at, from), question.length)
  const story = NODE_PATH.exec(question)?.[1]
  return story ? parts.map(part => (isDesignCanvasLink(part) && 'href' in part ? { href: canvasStoryLink(part.href, story), story } : part)) : parts
}

/** The question's words from start to end as a run of parts, when there are any; the first run loses its leading spaces. */
function pushWords(parts: QuestionPart[], question: string, start: number, end: number): void {
  const words = parts.length === 0 ? question.slice(start, end).trimStart() : question.slice(start, end)
  if (end > start && words !== '') parts.push({ words })
}

/** Where a question's words go on past its title, when the question starts with it, spaces and a … ending a title cut
 * short aside, so an opened decision shows the title once; 0 when it does not start with its title. */
export function titleEndIn(question: string, title: string): number {
  const wanted = title.replace(/…$/, '').replace(/\s+/g, '')
  let at = 0
  let matched = 0
  while (at < question.length && matched < wanted.length) {
    if (/\s/.test(question[at]!)) {
      at++
      continue
    }
    if (question[at] !== wanted[matched]) return 0
    at++
    matched++
  }
  return wanted !== '' && matched === wanted.length ? at : 0
}

/** Whether part is a link to a Claude Design canvas. */
export function isDesignCanvasLink(part: QuestionPart): boolean {
  return 'href' in part && DESIGN_CANVAS.test(part.href)
}

/** What the band says under a question with a design canvas link, if it has one: how to reach the step's story there. */
export function canvasHowTo(parts: QuestionPart[]): string | undefined {
  const canvas = parts.find(isDesignCanvasLink)
  if (!canvas) return undefined
  return 'story' in canvas && canvas.story ? DESIGN_CANVAS_STORY_HOW_TO : DESIGN_CANVAS_HOW_TO
}
