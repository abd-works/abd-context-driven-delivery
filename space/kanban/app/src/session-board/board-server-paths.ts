// Where the board page reaches its server: every call is a POST under /api, where only the generated routes of the CDD
// domain answer.
export const API_ROOT = '/api'

// The kind the board's server gives a call it could not take to the cdd server at all, as while an install has it
// stopped (CddNotConnectedError).
export const CDD_NOT_CONNECTED = 'CddNotConnected'

// The kinds of a failure that say the cdd server is restarting, for a repin or an install, though nothing failed:
// a call refused while the server stops (ServerStopping in restart_gate.py), cut off before it finished, keeping
// nothing (ToolCallStopped in tool_calls.py), or not taken to the server while it is stopped (CDD_NOT_CONNECTED).
// None kept anything, so any call is safe to send again. The board's server answers each 503 with its kind
// (http-exception.ts), and the page waits and calls again quietly (board-api.ts) rather than showing a failure.
export const RESTARTING_KINDS = ['ServerStopping', 'ToolCallStopped', CDD_NOT_CONNECTED]
