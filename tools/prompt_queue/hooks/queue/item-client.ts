import type { EngineInterface } from 'claude-code'

import type { PromptStep } from '../../types'
import { changeTool, type Answered } from './queue-client'
import { titleCutFrom } from './titles'

// Each action changes the item whose id is item on this chat's queue, and answers only that it worked.

export async function itemEdit($: EngineInterface, item: string, text: string): Promise<Answered> {
  return changeTool($, 'item.edit', { item, text })
}

export async function itemDone($: EngineInterface, item: string): Promise<Answered> {
  return changeTool($, 'item.done', { item })
}

export async function itemReopen($: EngineInterface, item: string): Promise<Answered> {
  return changeTool($, 'item.reopen', { item })
}

export async function itemMove($: EngineInterface, item: string, to: number): Promise<Answered> {
  return changeTool($, 'item.move', { item, to })
}

export async function itemRemove($: EngineInterface, item: string): Promise<Answered> {
  return changeTool($, 'item.remove', { item })
}

export async function itemAssign($: EngineInterface, item: string, bot: string): Promise<Answered> {
  return changeTool($, 'item.assign', { item, bot })
}

/** File the words the person typed under item as an interruption, titled by its words (titleCutFrom). */
export async function itemAddInterruption($: EngineInterface, item: string, text: string): Promise<Answered> {
  return changeTool($, 'item.add_interruption', { item, text, title: titleCutFrom(text) })
}

/** Add text as the item's last step, not started, every other step keeping its state; a done item opens again. */
export async function itemAddStep($: EngineInterface, item: string, text: string): Promise<Answered> {
  return changeTool($, 'item.add_step', { item, text })
}

/** How the cdd server handled the person's answer to a decision: the review step approved and ticked, ticked with
 * the choice the person made of those its question lists (its words answered with it), closed with a new card for the
 * further work it asks (its id answered with it), or the card's own decision answered, as Item.answer answers it. */
export type AnswerOutcome = 'approved' | 'choice made' | 'sent back' | 'answered'
export type AnswerHandled = { outcome: AnswerOutcome; id?: string; choice?: string }

/** The person's answer to the decision on the item's step, 0 for the item's own: kept with its date, and off the
 * decisions waiting at once. Answers how it came out. */
export async function itemAnswer($: EngineInterface, item: string, step: number, answer: string): Promise<Answered & AnswerHandled> {
  const answered = await changeTool($, 'item.answer', { item, step, answer })
  return answered as Answered & AnswerHandled
}

export async function itemSplit($: EngineInterface, item: string): Promise<Answered> {
  return changeTool($, 'item.split', { item })
}

/** An image or document pasted in a queued draft: its file name, its media type, and its bytes in base64. */
export type PastedFile = { filename: string; mediaType: string; data: string }

export async function itemAttach($: EngineInterface, item: string, pasted: PastedFile): Promise<Answered> {
  return changeTool($, 'item.attach', { item, filename: pasted.filename, media_type: pasted.mediaType, data: pasted.data })
}

export async function itemSetSteps($: EngineInterface, item: string, steps: PromptStep[]): Promise<Answered> {
  return changeTool($, 'item.set_steps', { item, steps })
}

/** The person's press on the card's title: open, its whole text shown under it, or closed to the title; the server keeps it. */
export async function itemSetOpen($: EngineInterface, item: string, isOpen: boolean): Promise<Answered> {
  return changeTool($, 'item.set_open', { item, is_open: isOpen })
}

/** The person's press on the title of the decision waiting at the item's step, 0 for its own: open to its whole
 * question, or closed to its title; the server keeps it. */
export async function itemSetDecisionOpen($: EngineInterface, item: string, step: number, isOpen: boolean): Promise<Answered> {
  return changeTool($, 'item.set_decision_open', { item, step, is_open: isOpen })
}
