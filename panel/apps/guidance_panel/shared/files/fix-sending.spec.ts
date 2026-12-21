// The chat chosen for messages as a page reads it from FixSending, for the operations that name their chat, such as a
// file comment's send. The choice itself is Python's (space/session/fix_sending_spec.py, and the scenarios of Choose Chat
// For Messages in story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/); the panel's
// picker and switch are proved by guidance-page.test.tsx.
import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'
import { FixSendingClientGenerated, type FixSendingData } from '../../../../../space/session/web/generated/fix-sending'

import { chosenChatOf } from './fix-sending'

const CHECKOUT_CHAT = { id: 'checkout-chat', name: 'checkout', is_busy: false, folder: 'C:/dev/shop' }
const NO_SERVER: CddApi = { post: async () => null }

const read = (state: FixSendingData | null) => new FixSendingClientGenerated(NO_SERVER, state)

describe('the chat chosen for messages, as a page reads it', () => {
  it('should be none until FixSending is read', () => {
    expect(chosenChatOf(read(null))).toBe('')
  })

  it('should be none while no chat is chosen or the one chosen is not checking in', () => {
    expect(chosenChatOf(read({ chat: null, chats: [], sends_directly: false, version: 0 }))).toBe('')
  })

  it('should be the chat chosen while it checks in', () => {
    expect(chosenChatOf(read({ chat: CHECKOUT_CHAT, chats: [CHECKOUT_CHAT], sends_directly: false, version: 0 }))).toBe('checkout-chat')
  })
})
