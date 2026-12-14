import type { EngineInterface } from 'claude-code'

import { changeTool, type Answered } from './queue-client'

// Each action changes step number step, counted from 1, of the item whose id is item; a step of 0 is the step the
// item's pointer stands on. Each answers only that it worked.

/** Where a step moves to: step number step goes to place place among its item's steps, both counted from 1. */
export type StepMove = { step: number; place: number }

export async function itemStepMove($: EngineInterface, item: string, move: StepMove): Promise<Answered> {
  return changeTool($, 'item-step.move', { item, step: move.step, place: move.place })
}

/** Change the step's text, keeping its place and its state. */
export async function itemStepEdit($: EngineInterface, item: string, step: number, text: string): Promise<Answered> {
  return changeTool($, 'item-step.edit', { item, step, text })
}

export async function itemStepRemove($: EngineInterface, item: string, step: number): Promise<Answered> {
  return changeTool($, 'item-step.remove', { item, step })
}

export async function itemStepBack($: EngineInterface, item: string, step: number = 0): Promise<Answered> {
  return changeTool($, 'item-step.back', { item, step })
}

/** The step is done, and the first step not done, when not started, is the one worked. */
export async function itemStepDone($: EngineInterface, item: string, step: number = 0): Promise<Answered> {
  return changeTool($, 'item-step.done', { item, step })
}

/** The person's tick of a human step, one the cdd server names in the item's human_steps: it is done and the next is worked. */
export async function itemStepReviewDone($: EngineInterface, item: string, step: number = 0): Promise<Answered> {
  return changeTool($, 'item-step.review_done', { item, step })
}
