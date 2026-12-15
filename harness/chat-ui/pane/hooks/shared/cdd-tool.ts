import { atom, read, update } from 'claude-code'
import type { EngineInterface } from 'claude-code'

import { reasonOf } from './reason'

// The cdd plugin declares the server, and Claude Code names a plugin's server plugin:{plugin}:{server}.
export const SERVER = 'plugin:cdd:cdd'
// The chat's own cdd entry, from the project's .mcp.json, which /mcp lists as cdd beside the plugin's server. Both reach
// the one cdd server; the bar calls it only when the plugin's server holds no tools, as after a restart (chat a2fe5559).
export const PROJECT_SERVER = 'cdd'
// What Claude Code answers a call to a server that holds no such tool, connected or not.
export const NO_TOOL = 'no connected MCP tool'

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

// The cdd server refused a call because the chat names no project it can work on: the folder the chat works in is one
// of the desktop app's spare folders, where a chat waits before the person opens it in a project, or none. The bar calls
// cdd no more from that folder, so a waiting chat costs the server one refused call, not one every second.
export class CddChatHasNoProject extends CddToolFailed {}

// How the cdd server's failure text starts when it refuses a call for naming no project: the failure's kind.
const PROJECT_NOT_NAMED = 'ProjectNotNamed:'
// How the cdd server's failure text starts when a restart for a repin or an install cut the call off while it ran. The
// server kept nothing of it and asks for the call again once it is back, so the mod calls again after a wait, each wait
// longer than the one before, and shows the failure only when the last try is cut off too (issue 195).
const CUT_OFF_BY_RESTART = 'ToolCallStopped:'
export const CUT_OFF_TRIES = 5
export const CUT_OFF_FIRST_WAIT_MILLISECONDS = 2_000
// Atom projectRefusal, declared in pane/types/index.d.ts and kept in this file: the folder cdd refused this chat's calls
// from as naming no project, and the server's words.
const projectRefusal = atom({ plugin: 'cdd-board', key: 'projectRefusal' } as const, null as { root: string; reason: string } | null)

// The chat may have moved to its project, as the desktop app moves a chat out of its spare folder when the person sends
// its first prompt: the next call asks cdd again.
export async function forgetProjectRefusal($: EngineInterface): Promise<void> {
  await update($, projectRefusal, () => null)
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
  const root = await $.session.root()
  const refused = await read($, projectRefusal)
  if (refused && refused.root === root) throw new CddChatHasNoProject(tool, refused.reason)
  const sent = { ...args, chat_folder: root, conversation_id: await $.session.id() }
  const result = await answerAfterRestarts($, tool, sent)
  const text = result.content[0]?.text ?? ''
  if (result.isError && text.startsWith(PROJECT_NOT_NAMED)) {
    await update($, projectRefusal, () => ({ root, reason: text }))
    throw new CddChatHasNoProject(tool, text)
  }
  if (result.isError) throw new CddToolFailed(tool, text || `${tool} failed`)
  const stillRunning = stillRunningOf(result as { structuredContent?: StillRunningData }, text)
  if (stillRunning) throw new CddToolStillRunning(tool, stillRunning.message ?? text)
  return text
}

type McpResult = Awaited<ReturnType<EngineInterface['mcp']['call']>>

// tool's answer, called again after a wait while a restart of the cdd server cuts it off, up to CUT_OFF_TRIES tries;
// the last try's answer, cut off or not, is the one the caller reads.
async function answerAfterRestarts($: EngineInterface, tool: string, sent: ToolArguments): Promise<McpResult> {
  let wait = CUT_OFF_FIRST_WAIT_MILLISECONDS
  for (let tries = 1; ; tries += 1) {
    const result = await answerOf($, tool, sent)
    if (tries >= CUT_OFF_TRIES || !isCutOffByRestart(result)) return result
    await $.clock.sleep(wait)
    wait *= 2
  }
}

function isCutOffByRestart(result: McpResult): boolean {
  return result.isError === true && (result.content[0]?.text ?? '').startsWith(CUT_OFF_BY_RESTART)
}

// The plugin's server's answer to tool, or, when it holds no such tool and the chat's project cdd entry does, that
// entry's answer; otherwise the plugin's server's own failure, so the bar says what Claude Code said.
async function answerOf($: EngineInterface, tool: string, sent: ToolArguments): Promise<McpResult> {
  let failure: unknown = null
  const result = await $.mcp.call(SERVER, tool, sent).catch((thrown: unknown) => {
    failure = thrown
    return null
  })
  const said = result === null ? reasonOf(failure) : result.isError ? result.content[0]?.text ?? '' : ''
  if (said.includes(NO_TOOL) && (await projectServerHolds($, tool))) {
    return $.mcp.call(PROJECT_SERVER, tool, sent).catch((thrown: unknown) => {
      throw new CddNotAnswering(PROJECT_SERVER, reasonOf(thrown))
    })
  }
  if (result === null) throw new CddNotAnswering(SERVER, said)
  return result
}

// Whether the chat's project cdd entry holds tool, as Claude Code lists its tools: mcp__cdd__ and the tool's name, with
// each character an MCP tool name cannot carry, such as the dot, written as an underscore.
async function projectServerHolds($: EngineInterface, tool: string): Promise<boolean> {
  const named = (name: string) => name.replace(/[^A-Za-z0-9_-]/g, '_')
  const wanted = named(`mcp__${PROJECT_SERVER}__${tool}`)
  return (await $.tool.list()).some(listed => named(listed.name) === wanted)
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
