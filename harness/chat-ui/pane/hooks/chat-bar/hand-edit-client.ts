import type { EngineInterface, ToolCallInput } from 'claude-code'

import { shownAsFailure } from '../error-display/failure-client'
import { callToolText } from '../shared/cdd-tool'
import type { ChatBarClient } from './chat-bar-client'

// Claude Code's tools that write a file the agent names as file_path.
const EDIT_TOOLS = new Set(['Edit', 'Write', 'MultiEdit', 'NotebookEdit'])

// Why the session refuses the agent's edit call is about to make (Session.hand_edit_refusal): the file is a practice's
// model file, changed only through the node tools the reason names. Empty for any other call or file, for a chat with
// no session, and when cdd cannot answer, which shows on the failure line rather than stopping every edit.
export async function handEditRefusal($: EngineInterface, chatBar: ChatBarClient, call: ToolCallInput): Promise<string> {
  const path = (call as { file_path?: string }).file_path ?? ''
  const session = chatBar.sessionFile
  if (!EDIT_TOOLS.has(call.tool) || !session || !path) return ''
  try {
    return await callToolText($, 'session.hand_edit_refusal', { session, path })
  } catch (failure) {
    await shownAsFailure($, `Whether ${path} is a practice's model file was not checked`, 'Editing a file, calling session.hand_edit_refusal')(failure)
    return ''
  }
}
