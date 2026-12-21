import { CddNotReadError } from '@cdd/cdd-shared'
import type { FixSending } from '../../../../../space/session/web/generated/fix-sending'

// What the page says when a message has no chat to go to, in the words FixSending refuses a send with
// (space/session/fix_sending.py ChatNotChosenRefused).
export const NO_CHAT_CHOSEN = 'Pick the chat to send to in the chat list first.'

// The id of the chat chosen for every window's messages, as the guidance panel last read FixSending; empty while none is
// chosen, the one chosen is not checking in, or FixSending is not read yet. A page sends its messages through
// FixSending.send, which reads the choice in Python; only the operations that name their chat, such as a file comment's
// send, are handed this id.
export function chosenChatOf(fixSending: FixSending): string {
  try {
    return fixSending.chat?.id ?? ''
  } catch (notRead) {
    if (notRead instanceof CddNotReadError) return ''
    throw notRead
  }
}
