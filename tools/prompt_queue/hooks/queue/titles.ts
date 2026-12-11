/**
 * The title of a card made from the words the person typed in the queue band, which no agent is there to title: the band
 * shows each card by its title, so none is ever left untitled. Cut as the cdd server cuts a handoff step's words
 * (_title_cut_from in prompt_queue.py): the words on one line, without the mark before them, cut at the last whole word
 * that fits in CUT_TITLE_CHARACTERS and ending with an ellipsis when cut.
 */

/** How long a title cut from the person's words may be, so it reads at a glance on the band. */
const CUT_TITLE_CHARACTERS = 60
/** The mark the queue puts before a card's or a step's words, such as [interruption]. */
const LEADING_MARK = /^\s*\[[^\]]+\]\s*/

/** The title cut from words. */
export function titleCutFrom(words: string): string {
  const line = words.replace(LEADING_MARK, '').split(/\s+/).filter(Boolean).join(' ')
  if (line.length <= CUT_TITLE_CHARACTERS) return line
  const fits = line.slice(0, CUT_TITLE_CHARACTERS + 1)
  const cut = fits.includes(' ') ? fits.slice(0, fits.lastIndexOf(' ')) : line.slice(0, CUT_TITLE_CHARACTERS)
  return `${cut.replace(/[ ,;:.]+$/, '')}…`
}
