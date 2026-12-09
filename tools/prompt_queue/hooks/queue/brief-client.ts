import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { BriefLevelJson, RobotBriefJson } from '../../types'
import { callTool, changeTool, QueueCallFailed } from './queue-client'

// The robots' instructions robot-brief.show_whole last answered, while the person has them open; null while closed.
const shownBrief = atom({ plugin: 'prompt-queue', key: 'shownBrief' } as const, null as RobotBriefJson | null)
// The levels the person opened, each showing its box.
const openBriefLevels = atom({ plugin: 'prompt-queue', key: 'openBriefLevels' } as const, [] as string[])
// What the person typed in each level's box and has not saved yet, by the level's name.
const briefDrafts = atom({ plugin: 'prompt-queue', key: 'briefDrafts' } as const, {} as Record<string, string>)
// What failed the last call of the robots' instructions, shown in their area; empty when it worked.
const briefFailure = atom({ plugin: 'prompt-queue', key: 'briefFailure' } as const, '')

/** One level of the robots' instructions as the band draws it: its name, the file it is kept in (empty for a level kept
 * nowhere), its text, whether the person opened it and the text in its box, typed or saved. */
export class BriefLevelClient {
  readonly name: string
  readonly path: string
  readonly text: string
  readonly isOpen: boolean
  readonly boxText: string

  constructor(level: BriefLevelJson, isOpen: boolean, draft: string | undefined) {
    this.name = level.name
    this.path = level.path
    this.text = level.text
    this.isOpen = isOpen
    this.boxText = draft ?? level.text
  }

  /** The level's name as its button reads it, such as Global. */
  get title(): string {
    return this.name.charAt(0).toUpperCase() + this.name.slice(1)
  }

  get isKept(): boolean {
    return this.path !== ''
  }
}

/** The robots' instructions as the band draws them: whether the person opened them, each level, and what failed last. */
export class RobotBriefClient {
  constructor(readonly isOpen: boolean, readonly levels: BriefLevelClient[], readonly failure: string) {}
}

/** The robots' instructions as the band draws them now, from what the cdd server last answered and the person's boxes. */
export async function currentRobotBrief($: EngineInterface): Promise<RobotBriefClient> {
  const shown = await read($, shownBrief)
  const opened = await read($, openBriefLevels)
  const drafts = await read($, briefDrafts)
  const levels = (shown?.levels ?? []).map(level => new BriefLevelClient(level, opened.includes(level.name), drafts[level.name]))
  return new RobotBriefClient(shown !== null || (await read($, briefFailure)) !== '', levels, await read($, briefFailure))
}

/** Open the robots' instructions, as the cdd server answers them, or close them. */
export async function toggleRobotBrief($: EngineInterface): Promise<void> {
  if ((await currentRobotBrief($)).isOpen) {
    await update($, shownBrief, () => null)
    await update($, briefFailure, () => '')
    return
  }
  await showBrief($)
}

/** Open a level's box, or fold it. */
export async function toggleBriefLevel($: EngineInterface, level: BriefLevelClient): Promise<void> {
  await update($, openBriefLevels, opened => (opened.includes(level.name) ? opened.filter(name => name !== level.name) : [...opened, level.name]))
}

/** Keep what the person typed in a level's box until it is saved. */
export async function typeBriefLevel($: EngineInterface, level: BriefLevelClient, text: string): Promise<void> {
  await update($, briefDrafts, drafts => ({ ...drafts, [level.name]: text }))
}

/** Save text as the level's instructions (robot-brief.edit), then show the instructions as the cdd server keeps them. */
export async function editBriefLevel($: EngineInterface, level: BriefLevelClient, text: string): Promise<void> {
  try {
    await changeTool($, 'robot-brief.edit', { level: level.name, text })
  } catch (thrown) {
    await update($, briefFailure, () => reasonOf(thrown))
    return
  }
  await update($, briefDrafts, drafts => Object.fromEntries(Object.entries(drafts).filter(([name]) => name !== level.name)))
  await showBrief($)
}

/** Write the brief a robot reads before its first card (robot-brief.join): the standing rules, then the global, project
 * and session instructions. Answers the whole path of the file, which the hand-out names. */
export async function robotBriefJoin($: EngineInterface): Promise<string> {
  return (await callTool<{ path: string }>($, 'robot-brief.join')).path
}

async function showBrief($: EngineInterface): Promise<void> {
  try {
    const shown = await callTool<RobotBriefJson>($, 'robot-brief.show_whole')
    await update($, shownBrief, () => shown)
    await update($, briefFailure, () => '')
  } catch (thrown) {
    await update($, shownBrief, () => null)
    await update($, briefFailure, () => reasonOf(thrown))
  }
}

/** What failed, naming the tool the cdd server failed on. */
function reasonOf(thrown: unknown): string {
  if (thrown instanceof QueueCallFailed) return `${thrown.tool} failed: ${thrown.message}`
  return thrown instanceof Error ? thrown.message : String(thrown)
}
