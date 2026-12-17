import type { NextFunction, Request, Response } from 'express'
import { describe, expect, it } from 'vitest'

import { CddNotConnectedError, CddToolError } from '@cdd/cdd-connection'

import { answerFailure } from './http-exception'

const SAID = 'The story map of orders is catching up with edits made to its graph: other calls held the graph for 30 s.'

// The status and the body a failure is answered with.
const answered = (failure: Error): { status: number; body: unknown } => {
  const sent = { status: 0, body: undefined as unknown }
  const response = { status: (status: number) => { sent.status = status; return response }, json: (body: unknown) => { sent.body = body; return response } } as unknown as Response
  answerFailure(failure, {} as Request, response, (() => undefined) as NextFunction)
  return sent
}

// Card d2da51596261: the Story UI's poll of the session's map is answered StoryMapCatchingUp while other calls hold the
// graph past its longest wait; nothing failed, so it is no bad gateway, and the page knows it by its kind.
describe('A failure the board server answers', () => {
  describe('that is the story map catching up with edits', () => {
    const failure = new CddToolError('story-map.open_in_session', `StoryMapCatchingUp: ${SAID}`)

    it('should be answered as the service not available yet', () => {
      expect(answered(failure).status).toBe(503)
    })

    it('should say it in the same words, with its kind', () => {
      expect(answered(failure).body).toEqual({ error: failure.message, kind: 'StoryMapCatchingUp' })
    })
  })

  // Issue 279: the board's two-second read cut off by the cdd server restarting for an install was answered 502, so the
  // page showed it as a failure and told the chat. A call refused or cut off by a restart failed nothing.
  describe.each([
    ['ToolCallStopped', 'board.show was cut off before it finished, because the cdd server restarted for a repin or an install.'],
    ['ServerStopping', 'The cdd server is stopping for a restart and takes no new call.'],
  ])('that is the cdd server restarting (%s)', (kind, said) => {
    const failure = new CddToolError('board.show', `${kind}: ${said}`)

    it('should be answered as the service not available yet', () => {
      expect(answered(failure).status).toBe(503)
    })

    it('should say it in the same words, with its kind', () => {
      expect(answered(failure).body).toEqual({ error: failure.message, kind })
    })
  })

  // Issue 279 review: while an install has the cdd server fully stopped, the board's server cannot reach it at all; that
  // is the longest part of a restart, so the page must know it by its kind too.
  describe('that is the cdd server not connected', () => {
    const failure = new CddNotConnectedError('the connection closed')

    it('should be answered as the service not available yet, with its kind', () => {
      expect(answered(failure)).toEqual({ status: 503, body: { error: failure.message, kind: 'CddNotConnected' } })
    })
  })

  describe('that is any other failure of a tool', () => {
    it('should be answered as a bad gateway, with no kind', () => {
      expect(answered(new CddToolError('story-map.open_in_session', 'KeyError: epic'))).toEqual({ status: 502, body: { error: 'cdd story-map.open_in_session failed: KeyError: epic' } })
    })
  })
})
