// Where the board page reaches its server: every call is a POST under /api, where only the generated routes of the CDD
// domain answer.
export const API_ROOT = '/api'

// The kinds of a tool's error that say the cdd server is restarting, for a repin or an install, though nothing failed:
// a call refused while the server stops (ServerStopping in restart_gate.py), or cut off before it finished, keeping
// nothing (ToolCallStopped in tool_calls.py). The board's server answers each 503 with its kind (http-exception.ts),
// and the page waits and calls again quietly (board-api.ts) rather than showing a failure.
export const RESTARTING_KINDS = ['ServerStopping', 'ToolCallStopped']
