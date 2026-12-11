import { atom, read, update } from 'claude-code'
import type { EngineInterface, McpToolResult } from 'claude-code'
import { BAND_PERF } from './band-perf'

import type { QueueJson, RobotSessionJson } from '../../types'
import { titleCutFrom } from './titles'

// The cdd servers a chat may hold, first choice first: a dev-lane worktree's own .mcp.json names cdd, the dev lane's
// server, which outranks the cdd plugin's; elsewhere the plugin declares it, and Claude Code names a plugin's server
// plugin:{plugin}:{server}.
export const SERVERS = ['cdd', 'plugin:cdd:cdd']

// The cdd server that answered last, asked first next time, kept in the chat's state so a reload asks it first too.
const answeringServer = atom({ plugin: 'prompt-queue', key: 'answeringServer' } as const, '')

/** A tool of the prompt queue the cdd server failed on, named by tool; the message is the server's own text. */
export class QueueCallFailed extends Error {
  constructor(readonly tool: string, message: string) {
    super(message)
  }
}

/** What a call that changes or creates something answers: only that it worked, with the ids of what it created. */
export type Answered = { ok: true; id?: string; ids?: string[] }

/** The one place the mod calls the cdd server for this chat's queue: tool, such as item.done, on this chat's queue, its
 * answer read as JSON. A reply flagged isError, one that is not JSON, or a call no server answers is a QueueCallFailed
 * naming the tool and carrying the server's own text. */
export async function callTool<T>($: EngineInterface, tool: string, args: Record<string, unknown> = {}): Promise<T> {
  const chat = await $.session.id()
  const result = await answerOf($, tool, { chat, ...args, chat_folder: await $.session.root(), conversation_id: chat })
  const text = result.content[0]?.text ?? ''
  if (result.isError) {
    throw new QueueCallFailed(tool, text || `${tool} failed`)
  }
  try {
    return JSON.parse(text) as T
  } catch {
    throw new QueueCallFailed(tool, text || `${tool} sent back nothing`)
  }
}

/** tool, a call that changes the queue, answered only with success: anything else it answers is a QueueCallFailed. */
export async function changeTool($: EngineInterface, tool: string, args: Record<string, unknown> = {}): Promise<Answered> {
  const answered = await callTool<Partial<Answered>>($, tool, args)
  if (answered?.ok !== true) {
    throw new QueueCallFailed(tool, `${tool} answered something that is not success: ${JSON.stringify(answered).slice(0, 200)}`)
  }
  return answered as Answered
}

/** Call tool on the first cdd server the chat holds that answers, the one that answered last first. */
export async function callCddServer($: EngineInterface, tool: string, args: Record<string, unknown>): Promise<McpToolResult> {
  let failure: unknown = new QueueCallFailed(tool, 'this chat holds no cdd server')
  const answered = await read($, answeringServer)
  for (const server of answered ? [answered, ...SERVERS.filter(other => other !== answered)] : SERVERS) {
    try {
      const result = await BAND_PERF.timed(`${server}:${tool}`, () => $.mcp.call(server, tool, args))
      if (server !== answered) await update($, answeringServer, () => server)
      return result
    } catch (unreached) {
      failure = unreached
    }
  }
  throw failure
}

/** callCddServer for one of the queue's tools: a call no server answers is a QueueCallFailed naming tool. */
async function answerOf($: EngineInterface, tool: string, args: Record<string, unknown>): Promise<McpToolResult> {
  try {
    return await callCddServer($, tool, args)
  } catch (unreached) {
    throw unreached instanceof QueueCallFailed ? unreached : new QueueCallFailed(tool, unreached instanceof Error ? unreached.message : String(unreached))
  }
}

/** The whole queue, every card with its steps, for the band to draw: the only call that answers it. */
export async function queueShowWhole($: EngineInterface): Promise<QueueJson> {
  return callTool<QueueJson>($, 'queue.show_whole')
}

/** Queue the words the person typed as a new card, titled by its words (titleCutFrom), with its steps when it has any. */
export async function queueNewItem($: EngineInterface, text: string, steps: string[] = []): Promise<Answered> {
  const title = titleCutFrom(text)
  return changeTool($, 'queue.new_item', steps.length ? { text, title, steps } : { text, title })
}

export async function queueSwitchOn($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.switch_on')
}

export async function queueSwitchOff($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.switch_off')
}

export async function queueSwitchSubAgentModeOn($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.switch_sub_agent_mode_on')
}

export async function queueSwitchSubAgentModeOff($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.switch_sub_agent_mode_off')
}

/** What the chat bar's close choices offer as the person switches session per robot on: every step closing a ticket
 * can take, and those every robot's session closes with now. */
export async function queueCloseChoicesOfRobots($: EngineInterface): Promise<{ choices: string[]; chosen: string[] }> {
  return callTool<{ choices: string[]; chosen: string[] }>($, 'queue.close_choices_of_robots')
}

/** Robots work in the lead's checkout again; each keeps its session and the close choices for when it is switched on. */
export async function queueSwitchSessionPerRobotOff($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.switch_session_per_robot_off')
}

/** A robot's done session closed as the close dialog closes one, with leaving, the close choices for robots, asking
 * nothing: ticket.close answers the closed ticket, which the band does not read. */
export async function ticketClose($: EngineInterface, ticket: string, leaving: string[]): Promise<void> {
  await callTool<object>($, 'ticket.close', { ticket, leaving })
}

/** The person's Accept all at the top of the band: every review waiting on the queue is approved, as queue.accept_reviews does. */
export async function queueAcceptReviews($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.accept_reviews')
}

export async function queueFlush($: EngineInterface): Promise<Answered> {
  return changeTool($, 'queue.flush')
}

/** The person's full-run request: a card on the lead asking for the whole of each tier in tiers. */
export async function queueAskFullRun($: EngineInterface, tiers: string[]): Promise<Answered> {
  return changeTool($, 'queue.ask_full_run', { tiers })
}

export async function queueSendToChat($: EngineInterface, items: string[], toChat: string): Promise<Answered> {
  return changeTool($, 'queue.send_to_chat', { items, to_chat: toChat })
}

/** A card as queue.hand_out names it: its id and text, and, for a card to hand out, the bot it goes to. */
export type HandOutCard = { id: string; text: string; bot?: string }

/** A card to hand out: its bot, and, with session per robot on, its bot's session, branch and worktree. */
export type HandedCard = Required<HandOutCard> & Partial<RobotSessionJson>

/** What queue.hand_out answers: the open cards on no bot, which stop every hand-out until each is given a bot; the bots
 * still working the card they were handed, the lead among them while it holds its own card; the cards to hand out, at
 * most four robots running at once; and the lead's own small card, which no robot is handed, none while the lead holds
 * the card it was handed. */
export type HandOut = { unassigned: HandOutCard[]; working: string[]; cards: HandedCard[]; lead: HandOutCard | null }

/** What the lead hands out next in sub-agent mode, as the cdd server's queue decides it from the card each robot was
 * last handed. */
export async function queueHandOut($: EngineInterface, handed: Record<string, string>): Promise<HandOut> {
  return callTool<HandOut>($, 'queue.hand_out', { handed })
}

export async function queueIsOnlyTalk($: EngineInterface, message: string): Promise<boolean> {
  return (await callTool<{ is_only_talk: boolean }>($, 'queue.is_only_talk', { message })).is_only_talk
}

/** The chats connected now, as chats.list answers them; it takes no chat, since it lists every chat. */
export async function chatsList<T>($: EngineInterface): Promise<T[]> {
  const result = await answerOf($, 'chats.list', {})
  const listed = result.content[0]?.text ?? '[]'
  if (result.isError) {
    throw new QueueCallFailed('chats.list', listed)
  }
  return JSON.parse(listed) as T[]
}
