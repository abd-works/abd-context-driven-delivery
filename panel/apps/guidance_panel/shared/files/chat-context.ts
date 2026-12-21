import type { FixSendingClientGenerated } from '../../../../../space/session/web/generated/fix-sending'
import type { SessionClientGenerated } from '../../../../../space/session/web/generated/session'

import type { FilesNotices } from './files-notices'
import { chosenChatOf, NO_CHAT_CHOSEN } from './fix-sending'
import { reasonOf } from '@cdd/cdd-page-failures'

// The context of the chat chosen for messages (FixSending): a file, or lines of it, the session puts in that chat's prompt
// box, to go with the person's next prompt, as Claude's own file viewer does.
export class ChatContext {
  constructor(
    private readonly session: SessionClientGenerated,
    private readonly fixSending: FixSendingClientGenerated,
    private readonly notices: FilesNotices,
  ) {}

  async add(path: string, lines?: { start: number; end: number }): Promise<void> {
    const name = path.split('/').at(-1) ?? path
    const chat = chosenChatOf(this.fixSending)
    if (!chat) return this.notices.toast(NO_CHAT_CHOSEN)
    try {
      await this.session.addToChatContext(chat, path, lines?.start, lines?.end)
      this.notices.toast(`${name} added to the chat's context`)
    } catch (failure) {
      this.notices.fail(`${name} was not added to the chat's context: ${reasonOf(failure)}`, `Adding ${path} to the chat's context`)
    }
  }
}
