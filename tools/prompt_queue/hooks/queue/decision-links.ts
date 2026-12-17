/** A waiting decision's question, cut into its words and the web addresses it names, so the band draws each address as a
 * link the person opens, where a plain string drew it as text nobody could click (card ce34a8e0f9ae). */

/** A run of the question's words, drawn as they are. */
export type QuestionWords = { words: string }

/** A web address the question names, drawn as a link to it; a link to a design canvas in a question that names a node
 * by its path carries that path (story), and its address opens the canvas's story explorer at that node. */
export type QuestionLink = { href: string; story?: string }

export type QuestionPart = QuestionWords | QuestionLink

/** An http or https address, up to the first space, quote or bracket that cannot be in it. */
const WEB_ADDRESS = /https?:\/\/[^\s<>"'`()[\]{}]+/g

/** Marks a sentence puts after an address, which belong to the sentence, not to the address. */
const SENTENCE_MARKS = /[.,;:!?]+$/

/** Where a design canvas is published: as an artifact, or in Claude Design. */
const DESIGN_CANVAS = /^https:\/\/claude\.ai\/(?:artifact|design)\//

/** A node a question names by its path, as the canvas's story explorer rows write it (id:sell-books/fill-cart/add-book-to-cart):
 * id: in lower case, then every character up to a space, a backtick, an asterisk, an ampersand, a comma or an angle
 * bracket, less the punctuation that ends a sentence or a bracket after it. So a path in backticks or bold, before an
 * entity such as &gt;, or listed with another after a comma ends where it does, and capitals and letters beyond ASCII
 * keep the whole path: its key is the node's. */
const NODE_PATH = /(?<![\p{L}\p{N}_])id:([^\s`*&,<>]*[^\s`*&,<>.;:!?)\]'"])/u

/** What the band says under a decision that links to a design canvas but names no node by its path: the canvas opens on
 * its story explorer, and the person opens the step's story there. A link that names its node opens the
 * explorer at it, so nothing more is said. */
export const DESIGN_CANVAS_HOW_TO = "The design canvas link opens its story explorer: open the step's story there to walk the step."

/** FNV-1a's 64-bit offset basis and prime, and the mask that keeps a product to 64 bits. */
const FNV_OFFSET = 0xcbf29ce484222325n
const FNV_PRIME = 0x100000001b3n
const SIXTY_FOUR_BITS = 0xffffffffffffffffn

/** The name in a design canvas's address that opens its story explorer at the node path names: node~ and the node's key,
 * the 64-bit FNV-1a hash of the path's UTF-8 bytes in base 36. Claude Design passes the canvas an address of at most 128
 * characters, which a step's whole path often passes, so the key stands for it; the explorer works out each node's key
 * the same way, and NodeLink(path).name in story_canvas.py is its Python twin. */
export function nodeLinkName(path: string): string {
  let key = FNV_OFFSET
  for (const byte of utf8BytesOf(path)) key = ((key ^ BigInt(byte)) * FNV_PRIME) & SIXTY_FOUR_BITS
  return `node~${key.toString(36)}`
}

/** The UTF-8 bytes of text, worked out here, as a hooks module has no TextEncoder. */
function utf8BytesOf(text: string): number[] {
  const bytes: number[] = []
  for (const character of text) {
    const code = character.codePointAt(0)!
    if (code < 0x80) bytes.push(code)
    else if (code < 0x800) bytes.push(0xc0 | (code >> 6), 0x80 | (code & 0x3f))
    else if (code < 0x10000) bytes.push(0xe0 | (code >> 12), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f))
    else bytes.push(0xf0 | (code >> 18), 0x80 | ((code >> 12) & 0x3f), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f))
  }
  return bytes
}

/** The address that opens a design canvas's story explorer at the node path names. */
export function canvasNodeLink(canvas: string, path: string): string {
  return `${canvas.split('#')[0]}#${nodeLinkName(path)}`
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
  return story ? parts.map(part => (isDesignCanvasLink(part) && 'href' in part ? { href: canvasNodeLink(part.href, story), story } : part)) : parts
}

/** A section of a long decision starts at a sentence that opens with a short label and a colon ("Problems:", "Safe to keep:"). */
const SECTION_START = /(?<=[.?!])\s+(?=[A-Z][a-z]+(?: [a-z]+){0,3}:\s)/g

/** A numbered point, "(1) ", inside a decision's words. */
const NUMBERED_POINT = /\s+(?=\(\d+\)\s)/g

/** A decision's words laid out to read: a blank line before each labelled section and each numbered point a bullet on a
 * line of its own. A robot writes a decision as one paragraph, and a paragraph of several sections and points cannot be
 * read at a glance, so the person asked for it broken up (2026-12-16). */
export function readableLines(words: string): string {
  return words
    .replace(SECTION_START, '\n\n')
    .replace(NUMBERED_POINT, '\n• ')
    .replace(DASH_POINT, '\n• ')
}

/** A dash point, " - " after the end of a sentence or a label, inside words written on one line. */
const DASH_POINT = /(?<=[.:;])\s+-\s+(?=\S)/g

/** Where a card's or a step's references start: the files, lines and commits it names, which the person reads last. */
const REFERENCES_START = /\s*\bReferences?:\s/

/** A card's or a step's words laid out to read, as a decision's are: a title line, then each section and point on a
 * line of its own, and the references apart, so the band draws them last and dim. A robot writes a card or a step as
 * one paragraph, which the person could not read in the band (2026-12-17). */
export function laidOutText(words: string): { lines: string; references: string | null } {
  const at = words.search(REFERENCES_START)
  if (at < 0) return { lines: readableLines(words), references: null }
  return { lines: readableLines(words.slice(0, at)), references: words.slice(at).trim() }
}

/** The first sentence of a step's words, or its first line when that comes sooner: what a decision's context lists for
 * each step done, since the whole text of several steps buried the question under them. */
export function firstSentence(words: string): string {
  const line = words.split('\n', 1)[0]!.trim()
  return /^.*?[.?!](?=\s|$)/.exec(line)?.[0] ?? line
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

/** What the band says under a question with a design canvas link that names no node, if it has one: how to reach the
 * step's story there; a link that names its node opens at it, with nothing more to say. */
export function canvasHowTo(parts: QuestionPart[]): string | undefined {
  const canvas = parts.find(isDesignCanvasLink)
  if (!canvas || ('story' in canvas && canvas.story)) return undefined
  return DESIGN_CANVAS_HOW_TO
}
