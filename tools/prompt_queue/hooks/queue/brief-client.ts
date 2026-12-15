import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { BriefLevelJson, RobotBriefJson } from '../../types'
import { callTool, QueueCallFailed } from './queue-client'

// The robots' instructions robot-brief.show_whole last answered, while the person has them open; null while closed.
const shownBrief = atom({ plugin: 'prompt-queue', key: 'shownBrief' } as const, null as RobotBriefJson | null)
// What failed the last call of the robots' instructions, shown beside them; empty when it worked.
const briefFailure = atom({ plugin: 'prompt-queue', key: 'briefFailure' } as const, '')

/** One level of the robots' instructions as the band draws it: its name and the file it is kept in, empty for a level
 * kept nowhere. */
export class BriefLevelClient {
  readonly name: string
  readonly path: string

  constructor(level: BriefLevelJson) {
    this.name = level.name
    this.path = level.path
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

/** The robots' instructions as the band draws them now, from what the cdd server last answered. */
export async function currentRobotBrief($: EngineInterface): Promise<RobotBriefClient> {
  const shown = await read($, shownBrief)
  const failure = await read($, briefFailure)
  return new RobotBriefClient(shown !== null || failure !== '', (shown?.levels ?? []).map(level => new BriefLevelClient(level)), failure)
}

/** Open the robots' instructions, as the cdd server answers them, or close them. */
export async function toggleRobotBrief($: EngineInterface): Promise<void> {
  if ((await currentRobotBrief($)).isOpen) {
    await update($, shownBrief, () => null)
    await update($, briefFailure, () => '')
    return
  }
  try {
    const shown = await callTool<RobotBriefJson>($, 'robot-brief.show_whole')
    await update($, shownBrief, () => shown)
    await update($, briefFailure, () => '')
  } catch (thrown) {
    await update($, shownBrief, () => null)
    await update($, briefFailure, () => reasonOf(thrown))
  }
}

/** Open a level's file in this chat's chat bar file viewer (robot-brief.open), where the person reads and edits it: the
 * cdd server creates the file when it is not there yet, and a file the viewer would refuse is refused here, shown beside
 * the levels. */
export async function openBriefLevel($: EngineInterface, level: BriefLevelClient): Promise<void> {
  await tried($, () => callTool($, 'robot-brief.open', { level: level.name }))
}

/** Join the robots' brief again (robot-brief.join), so a robot started next reads the levels as their files hold them now. */
export async function joinBrief($: EngineInterface): Promise<void> {
  await tried($, () => robotBriefJoin($))
}

/** Write the brief a robot reads before its first card (robot-brief.join): the standing rules, then the global, project
 * and session instructions. Answers the whole path of the file, which the hand-out names. */
export async function robotBriefJoin($: EngineInterface): Promise<string> {
  return (await callTool<{ path: string }>($, 'robot-brief.join')).path
}

/** Run a call of the robots' instructions, showing what failed beside them, or clearing the last failure. */
async function tried($: EngineInterface, call: () => Promise<unknown>): Promise<void> {
  try {
    await call()
    await update($, briefFailure, () => '')
  } catch (thrown) {
    await update($, briefFailure, () => reasonOf(thrown))
  }
}

/** What failed, naming the tool the cdd server failed on. */
function reasonOf(thrown: unknown): string {
  if (thrown instanceof QueueCallFailed) return `${thrown.tool} failed: ${thrown.message}`
  return thrown instanceof Error ? thrown.message : String(thrown)
}
