// A card's bot is its tag of this form, such as bot:Patterns, as space/session/bot_tag.py keeps it.
const BOT_TAG = 'bot:'

// The bot the first tag naming one names; null when none does.
export const namedBot = (tags: string[]): string | null => tags.map(tag => (tag.startsWith(BOT_TAG) ? tag.slice(BOT_TAG.length).trim() : '')).find(Boolean) ?? null

// The tags with bot as the one bot they name, after every other tag; with none when bot is null.
export const withBot = (tags: string[], bot: string | null): string[] => [...tags.filter(tag => !tag.startsWith(BOT_TAG)), ...(bot ? [`${BOT_TAG}${bot}`] : [])]

// The bot a drop in a lane gives the card, none when its bot is null.
export type GivenBot = { bot: string | null }
