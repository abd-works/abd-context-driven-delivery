// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { CALL_AGAIN_MS, SERVER_DOWN, StoryMapApi, type Send } from './story-map-api'

type Posted = { path: string }

// A board server that is away for the first calls, as while app.open or cdd.restart starts it again, then answers.
const awayFor = (calls: number, posted: Posted[]): Send => async (path) => {
  posted.push({ path })
  if (posted.length <= calls) throw new TypeError('Failed to fetch')
  return new Response(JSON.stringify({ epics: [] }), { status: 200 })
}

describe('a Story UI call to the board server', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  describe('that reads the story map while the board server is starting again', () => {
    it('should be called again once the server answers, with no failure shown', async () => {
      const failures: string[] = []
      const posted: Posted[] = []
      const api = new StoryMapApi(failure => failures.push(failure), awayFor(1, posted), 'project')
      const read = api.post('/story-map/open-in-session')
      await vi.advanceTimersByTimeAsync(CALL_AGAIN_MS)
      expect([await read, failures]).toEqual([{ epics: [] }, []])
    })
  })

  describe('that edits while the board server is away', () => {
    it('should show the failure, since the edit may have reached the server before it stopped', async () => {
      const failures: string[] = []
      const api = new StoryMapApi(failure => failures.push(failure), awayFor(1, []), 'project')
      await api.post('/story/x/rename', { name: 'Trace' })
      expect(failures).toEqual([SERVER_DOWN])
    })
  })
})
