import { CddNotConnectedError, CddToolError } from '@cdd/cdd-connection'

// The kind the cdd server names a call by that it stopped as it restarted for a repin or an install
// (harness/mcp/tool_calls.py ToolCallStopped), as it names each failure's kind before its words.
const STOPPED_BY_RESTART = /\bToolCallStopped:/

// A call the cdd server cut off before it finished, or stopped answering, or that found no cdd server to answer it: the
// page meets it only while the server restarts, so a read is worth sending again once the server is back.
export function isCutOff(failure: unknown): boolean {
  if (failure instanceof CddNotConnectedError) return true
  return failure instanceof CddToolError && STOPPED_BY_RESTART.test(failure.message)
}
