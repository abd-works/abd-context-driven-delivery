import type { EngineInterface, ModelCompleteResult, SessionMessage } from 'claude-code'

// The most characters of the conversation a completion is given when the app has no turn to fork: the newest messages
// up to this, so a long chat still fits one request, and the newest messages are the ones a draft is most about.
const MOST_CONVERSATION_CHARACTERS = 60_000
// The reply's token cap for a completion standing in for a fork: room for a plan of many cards with their steps.
const REPLY_TOKENS = 8_192

/**
 * The model answers prompt over this conversation. A fork of the main thread comes first, since the prompt cache serves
 * it. The app answers a fork `nothing-to-fork` when it holds no finished turn of this conversation to share: a new or
 * side session before its first turn has ended, or after /clear. Then a completion on the session's model answers
 * instead, given the conversation's messages as text, so every caller still gets an answer that reads what was said.
 */
export async function askOverConversation($: EngineInterface, prompt: string): Promise<ModelCompleteResult> {
  const forked = await $.model.fork({ prompt })
  if (forked.isAnswered || forked.reason !== 'nothing-to-fork') {
    return forked
  }
  return $.model.complete({
    model: await $.session.model(),
    maxTokens: REPLY_TOKENS,
    system: conversationText(await $.session.messages()),
    prompt,
  })
}

/** The conversation as a completion reads it: who said what, oldest first, the newest messages that fit. */
function conversationText(messages: readonly SessionMessage[]): string {
  const said: string[] = []
  let length = 0
  for (const message of [...messages].reverse()) {
    if (message.text.trim() === '') continue
    const line = `${message.role === 'user' ? 'Person' : 'Agent'}: ${message.text.trim()}`
    if (length + line.length > MOST_CONVERSATION_CHARACTERS) break
    said.unshift(line)
    length += line.length
  }
  return ['This chat so far, which the request below is about:', ...said].join('\n\n')
}
