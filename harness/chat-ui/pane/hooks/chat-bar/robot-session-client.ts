import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import type { TicketData } from '../../../../../space/kanban/web/generated/ticket'

import type { RobotLeavingJson, RobotSessionAskJson } from '../../types'
import { shownAsFailure } from '../error-display/failure-client'
import { callTool } from '../shared/cdd-tool'

// The prompt queue's band asks the chat bar for a robot's session: the + on a robot's line asks for the session list,
// opened for that robot, and switching session per robot on asks for the close choices every robot closes its session
// with, as queue.close_choices_of_robots answered them. The queue is a plugin of its own and only a value's owner writes
// it, so the band keeps its ask and the chat bar reads it, as it reads the queue's failure, and draws its own session
// list or its own close dialog's choices for it: the same list, fields and choices a person uses for the chat's own
// session, with no window of the band's. The chat bar keeps the id of the last ask it answered, so an answered ask
// shows no more, and the choices toggled for the ask it shows.
const robotSessionAsk = atom({ plugin: 'prompt-queue', key: 'robotSessionAsk' } as const, null as RobotSessionAskJson)
const answeredRobotSessionAsk = atom({ plugin: 'cdd-board', key: 'answeredRobotSessionAsk' } as const, 0)
const robotLeaving = atom({ plugin: 'cdd-board', key: 'robotLeaving' } as const, { ask: 0, leaving: [] } as RobotLeavingJson)

// The band's ask the chat bar shows, for display: the robot whose session list is open, empty for none, and the close
// choices offered for every robot's session with those chosen, none while they are not asked for.
export class RobotSessionAskClient {
  constructor(
    private readonly ask: RobotSessionAskJson,
    private readonly toggled: RobotLeavingJson,
  ) {}

  get robot(): string {
    return this.ask?.kind === 'session' ? this.ask.robot : ''
  }

  get isCloseChoicesAsked(): boolean {
    return this.ask?.kind === 'close-choices'
  }

  get closeChoices(): string[] {
    return this.isCloseChoicesAsked ? this.ask!.choices : []
  }

  get closing(): string[] {
    if (!this.isCloseChoicesAsked) return []
    return this.toggled.ask === this.ask!.id ? this.toggled.leaving : this.ask!.chosen
  }
}

// The band's ask not yet answered; null while the chat bar has answered every ask.
async function pendingAsk($: EngineInterface): Promise<RobotSessionAskJson> {
  const [ask, answered] = await Promise.all([read($, robotSessionAsk), read($, answeredRobotSessionAsk)])
  return ask !== null && ask.id > answered ? ask : null
}

export async function currentRobotSessionAsk($: EngineInterface): Promise<RobotSessionAskClient> {
  return new RobotSessionAskClient(await pendingAsk($), await read($, robotLeaving))
}

// The ask is answered, given a session, chosen or cancelled: the list or the choices it opened close.
export async function answerRobotSessionAsk($: EngineInterface): Promise<void> {
  const ask = await read($, robotSessionAsk)
  if (ask !== null) await update($, answeredRobotSessionAsk, answered => Math.max(answered, ask.id))
}

// A ticket ticket.activate opened from the session list the band opened for robot becomes that robot's session, with
// its branch and its own worktree, where the robot's sub-agent starts and works; no chat is started for it.
export async function givenToRobot($: EngineInterface, robot: string, ticket: TicketData): Promise<void> {
  try {
    await callTool($, 'bot.open_session', { chat: await $.session.id(), bot: robot, session_file: ticket.session_path })
    $.ui.toast(`${ticket.name} is ${robot}'s session`)
  } catch (failure) {
    await shownAsFailure($, `${ticket.name} opened but is not ${robot}'s session`, `Giving ${robot} the session ${ticket.name}, calling bot.open_session`)(failure)
  }
}

// A press on one of the close choices turns it on or off; the chosen stay in the order the queue offers them.
export async function toggleRobotLeaving($: EngineInterface, asked: RobotSessionAskClient, choice: string): Promise<void> {
  const ask = await pendingAsk($)
  if (ask === null) return
  const chosen = asked.closing
  const leaving = asked.closeChoices.filter(entry => (entry === choice ? !chosen.includes(entry) : chosen.includes(entry)))
  await update($, robotLeaving, () => ({ ask: ask.id, leaving }))
}

// The close choices confirmed: session per robot is on, and every robot closes its session with what was chosen, as
// the close dialog's choices name the steps.
export async function switchSessionPerRobotOn($: EngineInterface, asked: RobotSessionAskClient): Promise<void> {
  const leaving = asked.closing
  await answerRobotSessionAsk($)
  try {
    await callTool($, 'queue.switch_session_per_robot_on', { chat: await $.session.id(), close_choices: leaving })
    $.ui.toast('Each robot now works in a session of its own')
  } catch (failure) {
    await shownAsFailure($, 'Session per robot was not switched on', `Switching session per robot on, closing with ${leaving.join(', ') || 'nothing'}, calling queue.switch_session_per_robot_on`)(failure)
  }
}
