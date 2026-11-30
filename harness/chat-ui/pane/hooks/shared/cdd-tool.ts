import type { EngineInterface } from 'claude-code'

import { reasonOf } from './reason'

// The cdd plugin declares the server, and Claude Code names a plugin's server plugin:{plugin}:{server}.
export const SERVER = 'plugin:cdd:cdd'

// The arguments a cdd tool takes, each by the name its Python operation gives it.
export type ToolArguments = { readonly [argument: string]: unknown }

// A cdd tool answered with isError, or with no JSON. tool names it; the message is the server's own text. A call that
// cannot reach cdd at all, which is still connecting or down, throws the host's own failure instead.
export class CddToolFailed extends Error {
  constructor(
    readonly tool: string,
    reason: string,
  ) {
    super(reason)
  }
}

// Claude Code itself failed the call, before any cdd tool answered: the chat's connection to the cdd server (server, as
// /mcp lists it) is down, still connecting, or reconnecting after the server stopped answering. The message is Claude
// Code's own text, such as "{} is not iterable", which says nothing of cdd, so a caller that shows it names the server.
export class CddNotAnswering extends Error {
  constructor(
    readonly server: string,
    reason: string,
  ) {
    super(reason)
  }
}

// A cdd tool that did not finish in the server's wait answers so, flagged still_running in its data, and keeps its
// outcome for the next identical call: the server is up and busy, as while it restarts behind a running call. It is a
// CddToolFailed carrying that sentence, so a caller that shows failures shows it, and one that can wait, waits.
export class CddToolStillRunning extends CddToolFailed {}

// The one place this mod calls cdd: a reply that is not JSON, or one flagged isError, is a CddToolFailed carrying the
// server's own text. Every call names the folder the chat works in now as chat_folder, so the server reads the sessions
// of that folder's branch and worktree, not of the folder the chat connected from, and names the chat as
// conversation_id, so the server answers with the session this chat has open, as it does for the agent's own calls.
export async function callTool<T>($: EngineInterface, tool: string, args: ToolArguments): Promise<T> {
  return replyOf<T>(tool, await callToolText($, tool, args))
}

// What tool answered, read as JSON; an answer that is not JSON, such as the error text the cdd server sends when the
// call failed, is a CddToolFailed carrying that text.
export function replyOf<T>(tool: string, text: string): T {
  try {
    return JSON.parse(text) as T
  } catch {
    throw new CddToolFailed(tool, text || `${tool} sent back nothing`)
  }
}

// What tool answered, read as a JSON list; JSON that is not a list is a CddToolFailed carrying the server's text, so a
// caller that walks the list never meets an object.
export function listReplyOf<T>(tool: string, text: string): T[] {
  const reply = replyOf<unknown>(tool, text)
  if (!Array.isArray(reply)) throw new CddToolFailed(tool, text)
  return reply as T[]
}

// A tool that answers in prose, such as repos.open, read as its text; one flagged isError is a CddToolFailed, and a call
// Claude Code failed before cdd answered is a CddNotAnswering.
export async function callToolText($: EngineInterface, tool: string, args: ToolArguments): Promise<string> {
  const sent = { ...args, chat_folder: await $.session.root(), conversation_id: await $.session.id() }
  const result = await $.mcp.call(SERVER, tool, sent).catch((failure: unknown) => {
    throw new CddNotAnswering(SERVER, reasonOf(failure))
  })
  const text = result.content[0]?.text ?? ''
  if (result.isError) throw new CddToolFailed(tool, text || `${tool} failed`)
  const stillRunning = stillRunningOf(result as { structuredContent?: StillRunningData }, text)
  if (stillRunning) throw new CddToolStillRunning(tool, stillRunning.message ?? text)
  return text
}

type StillRunningData = { still_running?: { message?: string } }

// The server flags a call still running in structuredContent; a chat that shows the data in place of the text hands it
// over as the text instead, the flag then sitting in the text's JSON.
function stillRunningOf(result: { structuredContent?: StillRunningData }, text: string): { message?: string } | undefined {
  if (result.structuredContent?.still_running) return result.structuredContent.still_running
  if (!text.startsWith('{')) return undefined
  try {
    return (JSON.parse(text) as StillRunningData | null)?.still_running
  } catch {
    return undefined
  }
}
