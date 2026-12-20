import type { ChatBarClient } from './chat-bar-client'

// One format chip beside the action button: a format the selected fidelities offer, by its name, whether it is on, and
// how many of them offer it.
export type FormatChoice = { label: string; is_chosen: boolean; offered: number }

// The format chips beside the action button: each format the selected fidelities offer, on or not, as the session's
// formats hold them (ChatBarClient.formatChoices), the same chips the Files app shows.
export type FormatChips = { choices: FormatChoice[] }

export function currentFormatChips(chatBar: ChatBarClient): FormatChips {
  return { choices: chatBar.formatChoices }
}
