import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { CALL_AGAIN_MS, FilesApi, RESTART_MS } from './files-api'

// The Files app's server as fetch reaches it: away for the first calls, as while the cdd server restarts, then
// answering every call with the file it read.
function serverAwayFor(calls: number): string[] {
  const posted: string[] = []
  vi.stubGlobal('fetch', async (url: string) => {
    posted.push(url)
    if (posted.length <= calls) throw new TypeError('Failed to fetch')
    return new Response(JSON.stringify({ path: 'src/order.py' }), { status: 200 })
  })
  return posted
}

describe('a Files app call to its server', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => {
    vi.useRealTimers()
    vi.unstubAllGlobals()
  })

  describe('that reads a file while the server restarts', () => {
    it('should be called again once the server answers, answering the file', async () => {
      serverAwayFor(2)
      const read = new FilesApi('project').post('/session/main/file', { path: 'src/order.py' })
      await vi.advanceTimersByTimeAsync(2 * CALL_AGAIN_MS)
      expect(await read).toEqual({ path: 'src/order.py' })
    })
  })

  describe('that lists a folder while the server restarts', () => {
    it('should be called again once the server answers', async () => {
      const posted = serverAwayFor(1)
      const read = new FilesApi('project').post('/session/main/folder-files', { folder: 'src' })
      await vi.advanceTimersByTimeAsync(CALL_AGAIN_MS)
      await read
      expect(posted).toHaveLength(2)
    })
  })

  describe('that reads a file while the server stays away longer than a restart takes', () => {
    it('should fail with what fetch said', async () => {
      serverAwayFor(Number.POSITIVE_INFINITY)
      const read = new FilesApi('project').post('/session/main/file', { path: 'src/order.py' })
      const failed = expect(read).rejects.toThrow('Failed to fetch')
      await vi.advanceTimersByTimeAsync(RESTART_MS + CALL_AGAIN_MS)
      await failed
    })
  })

  describe('that writes while the server is away', () => {
    it('should fail at once, since the write may have reached the server before it stopped', async () => {
      const posted = serverAwayFor(1)
      await expect(new FilesApi('project').post('/session/main/write-file', { path: 'src/order.py', text: '' })).rejects.toThrow('Failed to fetch')
      expect(posted).toHaveLength(1)
    })
  })

  describe('that reads a file the server refuses', () => {
    it('should fail at once with the refusal, which a second call would answer the same', async () => {
      const posted: string[] = []
      vi.stubGlobal('fetch', async (url: string) => {
        posted.push(url)
        return new Response(JSON.stringify({ error: 'src/gone.py is not there' }), { status: 400 })
      })
      await expect(new FilesApi('project').post('/session/main/file', { path: 'src/gone.py' })).rejects.toThrow('src/gone.py is not there')
      expect(posted).toHaveLength(1)
    })
  })
})
