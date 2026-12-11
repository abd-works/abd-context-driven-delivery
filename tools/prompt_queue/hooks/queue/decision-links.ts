/** A waiting decision's question, cut into its words and the web addresses it names, so the band draws each address as a
 * link the person opens, where a plain string drew it as text nobody could click (card ce34a8e0f9ae). */

/** A run of the question's words, drawn as they are. */
export type QuestionWords = { words: string }

/** A web address the question names, drawn as a link to it. */
export type QuestionLink = { href: string }

export type QuestionPart = QuestionWords | QuestionLink

/** An http or https address, up to the first space, quote or bracket that cannot be in it. */
const WEB_ADDRESS = /https?:\/\/[^\s<>"'`()[\]{}]+/g

/** Marks a sentence puts after an address, which belong to the sentence, not to the address. */
const SENTENCE_MARKS = /[.,;:!?]+$/

/** Where Claude Design keeps a canvas: a link there opens the canvas, never one story's walk in it. */
const DESIGN_CANVAS = /^https:\/\/claude\.ai\/design\//

/** What the band says under a decision that links to a design canvas: a link opens the canvas, and the person reaches
 * the step's story through the canvas's own play mode and story explorer, since no address opens one story's walk. */
export const DESIGN_CANVAS_HOW_TO = "The design canvas link opens the canvas: switch it to play mode, then open the step's story in its story explorer to walk the step."

/** question cut into its words and the addresses it names, in order. */
export function questionParts(question: string): QuestionPart[] {
  const parts: QuestionPart[] = []
  let from = 0
  for (const found of question.matchAll(WEB_ADDRESS)) {
    const href = found[0].replace(SENTENCE_MARKS, '')
    const at = found.index ?? 0
    if (at > from) parts.push({ words: question.slice(from, at) })
    parts.push({ href })
    from = at + href.length
  }
  if (from < question.length) parts.push({ words: question.slice(from) })
  return parts
}

/** Whether part is a link to a Claude Design canvas. */
export function isDesignCanvasLink(part: QuestionPart): boolean {
  return 'href' in part && DESIGN_CANVAS.test(part.href)
}
