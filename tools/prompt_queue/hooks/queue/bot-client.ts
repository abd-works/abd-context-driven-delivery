import type { EngineInterface } from 'claude-code'

import { changeTool, type Answered, type ReviewsAccepted } from './queue-client'

/** One item a bot is created with: its text, its title and its planned steps, each not started. */
export type NewItem = { text: string; title: string; steps?: string[] }

/** A bot as one call creates it: its name, its theme, and its items, in order. */
export type NewBot = { name: string; theme: string; items: NewItem[] }

/** Create the bot with its theme and its items in one call; a bot already on the queue gets the items. */
export async function botNew($: EngineInterface, bot: NewBot): Promise<Answered> {
  return changeTool($, 'bot.new', bot)
}

export async function botSetTheme($: EngineInterface, bot: string, theme: string): Promise<Answered> {
  return changeTool($, 'bot.set_theme', { bot, theme })
}

/** Give the bot its kind, strategic or tactical, as the agent its sub-agent was started as. */
export async function botSetKind($: EngineInterface, bot: string, kind: string): Promise<Answered> {
  return changeTool($, 'bot.set_kind', { bot, kind })
}

/** Rename the bot: its items and its theme move to name; a name another bot has is refused by the cdd server. */
export async function botRename($: EngineInterface, bot: string, name: string): Promise<Answered> {
  return changeTool($, 'bot.rename', { bot, name })
}

/** Take the bot's done items off, archived, as queue.flush does for the whole queue; its open items stay. */
export async function botFlush($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.flush', { bot })
}

/** The person's Accept all on the bot's line: every review waiting on its cards is approved, as bot.accept_reviews does. */
export async function botAcceptReviews($: EngineInterface, bot: string): Promise<ReviewsAccepted> {
  return (await changeTool($, 'bot.accept_reviews', { bot })) as ReviewsAccepted
}

/** The bot's done session is closed: it has no session, so with session per robot on it starts again only once given one. */
export async function botLeaveSession($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.leave_session', { bot })
}

export async function botRemove($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.remove', { bot })
}

/** Keep one run of the bot's sub-agent agent on card: the tokens it has used and the seconds it has run. The cdd server
 * reads the run from that sub-agent's transcript into the session's run log. */
export async function botRecordRun($: EngineInterface, bot: string, card: string, tokens: number, seconds: number, agent: string): Promise<Answered> {
  return changeTool($, 'bot.record_run', { bot, card, tokens, seconds, agent })
}

/** The person's pause on the bot's line: it is handed no card and checked on by nobody until the person starts it. */
export async function botPause($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.pause', { bot })
}

/** The person's start on a paused bot's line: the next hand-out hands it its card at the step that card stands at. */
export async function botStart($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.start', { bot })
}
