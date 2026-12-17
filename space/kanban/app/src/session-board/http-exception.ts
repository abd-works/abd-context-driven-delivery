import type { NextFunction, Request, Response } from 'express'
import { ZodError } from 'zod'

import { CddNotConnectedError, CddToolError } from '@cdd/cdd-connection'
import { CddCallRefused, CddRequestError } from '@cdd/cdd-shared'

import { CDD_NOT_CONNECTED, RESTARTING_KINDS } from './board-server-paths'

const BAD_REQUEST = 400
const INTERNAL_ERROR = 500
const BAD_GATEWAY = 502
const SERVICE_UNAVAILABLE = 503

export class HttpException extends Error {
  constructor(
    readonly status: number,
    message: string,
  ) {
    super(message)
    this.name = 'HttpException'
  }
}

// The kinds of a tool's error that say the cdd server is not ready to answer yet, though nothing failed: the story map
// catching up with edits while other calls hold its graph (StoryMapCatchingUp, shown_maps.py), or the server restarting
// (RESTARTING_KINDS). Each is answered 503, with its kind, so the page knows it by that kind, rather than showing a failure.
const NOT_READY_YET = ['StoryMapCatchingUp', ...RESTARTING_KINDS]

const notReadyKindOf = (failure: unknown): string | undefined => {
  if (failure instanceof CddNotConnectedError) return CDD_NOT_CONNECTED
  return failure instanceof CddToolError ? NOT_READY_YET.find(kind => failure.message.includes(`${kind}: `)) : undefined
}

const statusOf = (failure: unknown): number => {
  if (failure instanceof HttpException) return failure.status
  if (notReadyKindOf(failure)) return SERVICE_UNAVAILABLE
  if (failure instanceof ZodError || failure instanceof CddRequestError || failure instanceof CddCallRefused) return BAD_REQUEST
  if (failure instanceof CddToolError) return BAD_GATEWAY
  return INTERNAL_ERROR
}

// The one place a failure becomes a reply, so every route fails the same way and the page shows what went wrong.
// Express knows an error handler by its four parameters, so it takes all four though it reads two.
export function answerFailure(failure: Error, _request: Request, response: Response, _next: NextFunction): void {
  const kind = notReadyKindOf(failure)
  response.status(statusOf(failure)).json(kind ? { error: failure.message, kind } : { error: failure.message })
}
