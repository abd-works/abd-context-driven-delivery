import { CddNotConnectedError, CddToolError } from '@cdd/cdd-connection'

// The kinds the cdd server names a call by that it stopped as it restarted for a repin or an install, as it names each
// failure's kind before its words: cut off while it ran (harness/mcp/tool_calls.py ToolCallStopped), or refused at
// once while the server waited to stop (harness/mcp/stop_gate.py ServerStopping). Neither kept anything.
const STOPPED_BY_RESTART = /\b(ToolCallStopped|ServerStopping):/
// The kind a call is answered by that found no cdd server to answer it, or whose server stopped answering it.
const NOT_CONNECTED = 'CddNotConnected'

// The kind of a call the cdd server cut off before it finished, refused as it stopped, or never answered: the page meets
// it only while the server restarts, so a read is worth sending again once the server is back, and an edit is said not
// saved. None for any other failure.
export function cutOffKindOf(failure: unknown): string | undefined {
  if (failure instanceof CddNotConnectedError) return NOT_CONNECTED
  return failure instanceof CddToolError ? STOPPED_BY_RESTART.exec(failure.message)?.[1] : undefined
}

// The kind the cdd server names a read of the story map by that found its graph held by other calls for the whole of
// the longest wait (StoryMapCatchingUp, shown_maps.py): nothing failed, and the next read brings the map. It is
// answered 503 with this kind, as the board's server answers it (http-exception.ts), so the Story UI says the map is
// catching up instead of telling the chat bar a failure.
const CATCHING_UP = 'StoryMapCatchingUp'

export function catchingUpKindOf(failure: unknown): string | undefined {
  return failure instanceof CddToolError && failure.message.includes(`${CATCHING_UP}: `) ? CATCHING_UP : undefined
}
