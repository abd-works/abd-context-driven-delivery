import type { EngineInterface } from 'claude-code'

import { changeTool, type Answered } from './queue-client'

/** One item a bot is created with: its text and its planned steps, each not started. */
export type NewItem = { text: string; steps?: string[] }

/** A bot as one call creates it: its name, its theme, and its items, in order. */
export type NewBot = { name: string; theme: string; items: NewItem[] }

/** Create the bot with its theme and its items in one call; a bot already on the queue gets the items. */
export async function botNew($: EngineInterface, bot: NewBot): Promise<Answered> {
  return changeTool($, 'bot.new', bot)
}

export async function botSetTheme($: EngineInterface, bot: string, theme: string): Promise<Answered> {
  return changeTool($, 'bot.set_theme', { bot, theme })
}

/** Take the bot's done items off, archived, as queue.clear does for the whole queue. */
export async function botClear($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.clear', { bot })
}

/** Take every item of the bot off, done or not, archived, as queue.flush does for the whole queue. */
export async function botFlush($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.flush', { bot })
}

export async function botRemove($: EngineInterface, bot: string): Promise<Answered> {
  return changeTool($, 'bot.remove', { bot })
}
