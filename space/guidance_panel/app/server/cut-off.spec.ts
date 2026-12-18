import { describe, expect, it } from 'vitest'

import { CddNotConnectedError, CddToolError } from '@cdd/cdd-connection'

import { catchingUpKindOf, isCutOff } from './cut-off'

// A call the cdd server cut off by restarting, for a repin or an install, is answered to the page as cut off (HTTP 503
// with the cut-off header), so the page sends a read again once the server is back instead of meeting no answer (issue 267).
describe('A failure of a call the Graph app passed to the cdd server', () => {
  it('should be cut off when the cdd server stopped the call as it restarted', () => {
    expect(isCutOff(new CddToolError('session.guidance_selection_after', 'ToolCallStopped: session.guidance_selection_after was cut off before it finished, because the cdd server restarted for a repin or an install.'))).toBe(true)
  })

  it('should be cut off when the cdd server stopped answering or did not answer', () => {
    expect(isCutOff(new CddNotConnectedError('the cdd server stopped while answering, as when a repin restarts it'))).toBe(true)
  })

  it('should not be cut off when the tool itself failed', () => {
    expect(isCutOff(new CddToolError('graph.source', 'KeyError: no node at that path'))).toBe(false)
  })
})

// Card 17d7688e8ff0: the Story UI framed in the Graph app read its map through this server, which answered a map
// catching up with edits as an unknown failure (HTTP 500, no kind), so the Story UI told the chat bar a failure
// instead of saying the map is catching up. The board's server names the kind (http-exception.ts); this one does too.
describe('A failure of a read of the story map while its graph is held by other calls', () => {
  it('should name the kind the Story UI knows it by', () => {
    expect(catchingUpKindOf(new CddToolError('story-map.open_in_session', 'StoryMapCatchingUp: The story map of graph-fixes is catching up with edits made to its graph.'))).toBe('StoryMapCatchingUp')
  })

  it('should name no kind when the tool itself failed', () => {
    expect(catchingUpKindOf(new CddToolError('story-map.open_in_session', 'KeyError: no map'))).toBeUndefined()
  })
})
