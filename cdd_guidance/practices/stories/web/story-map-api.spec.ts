// @vitest-environment jsdom
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { CallingAgain, ReadFailed } from '@cdd/cdd-browser-api'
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

  // Card 15cabd7b3499: once the graph's nodes changed, the poll waits at most 30 s for other calls to let go of the
  // graph, then answers StoryMapCatchingUp rather than the map from before the change.
  describe('that reads the story map while the map catches up with edits', () => {
    const SAID = 'The story map of orders is catching up with edits made to its graph: other calls held the graph for 30 s, so the map made before those edits is not shown; the next read shows the map once they finish.'
    const catchingUpThen = (answers: number): Send => {
      let read = 0
      return async () => (read++ < answers
        ? new Response(JSON.stringify({ error: `cdd story-map.open_in_session failed: StoryMapCatchingUp: ${SAID}`, kind: 'StoryMapCatchingUp' }), { status: 503 })
        : new Response(JSON.stringify({ epics: [] }), { status: 200 }))
    }

    it('should answer no map and show no failure', async () => {
      const failures: string[] = []
      const api = new StoryMapApi(failure => failures.push(failure), catchingUpThen(1), 'project')
      expect([await api.post('/story-map/open-in-session'), failures]).toEqual([null, []])
    })

    it('should say the map is catching up, in the words of the server', async () => {
      const api = new StoryMapApi(() => {}, catchingUpThen(1), 'project')
      await api.post('/story-map/open-in-session')
      expect(api.catchingUp).toBe(SAID)
    })

    // Card d2da51596261: the board's server answers it 503 with its kind; a 503 with none is still the server away.
    it('should take a 503 with no kind as the server being down', async () => {
      const failures: string[] = []
      const api = new StoryMapApi(failure => failures.push(failure), async () => new Response(JSON.stringify({ error: SAID }), { status: 503 }), 'project', CallingAgain.NEVER)
      await api.post('/story-map/open-in-session')
      expect([failures, api.catchingUp]).toEqual([[SERVER_DOWN], null])
    })

    it('should say nothing of it once a read brings the map', async () => {
      const api = new StoryMapApi(() => {}, catchingUpThen(1), 'project')
      await api.post('/story-map/open-in-session')
      await api.post('/story-map/open-in-session')
      expect(api.catchingUp).toBeNull()
    })
  })
  // Card f346f7bd3d15: on a project with no story map the read was refused StoryNodeNotFound, told to the chat as a
  // failure and read again about six times a minute, the page saying "Loading the story map" for ever. The cdd server
  // refuses it as SessionHasNoStoryMap (story_map.py), and the board's server and the guidance page's pass its words on.
  describe('that reads the story map of a session that has no story map', () => {
    const SAID = 'orders has no story map where the session writes its story map'
    const noMap: Send = async () => new Response(JSON.stringify({ error: `cdd story-map.open_in_session failed: SessionHasNoStoryMap: ${SAID}` }), { status: 502 })

    it('should answer no map and tell the chat nothing', async () => {
      const told: string[] = []
      const api = new StoryMapApi(failure => told.push(failure), noMap, 'project', CallingAgain.NEVER)
      expect([await api.post('/story-map/open-in-session'), told]).toEqual([null, []])
    })

    it('should say the session has no story map, in the words of the server', async () => {
      const api = new StoryMapApi(() => {}, noMap, 'project', CallingAgain.NEVER)
      await api.post('/story-map/open-in-session')
      expect(api.notThere).toBe(SAID)
    })
  })

  // Card 17d7688e8ff0: a read the server refused was told to the chat bar as "The edit was not saved", though a read
  // saves nothing.
  describe('that reads the story map and is refused', () => {
    const refusing: Send = async () => new Response(JSON.stringify({ error: 'cdd story-map.open_in_session failed: KeyError: no map' }), { status: 502 })

    it('should tell the chat the map could not be read and that the page reads it again by itself', async () => {
      const told: string[] = []
      const api = new StoryMapApi((_failure, context) => told.push(context), refusing, 'project', CallingAgain.NEVER)
      await api.post('/story-map/open-in-session')
      expect(told[0]).toContain('The story map could not be read; the page reads it again by itself.')
    })

    it('should not say an edit was not saved', async () => {
      const told: string[] = []
      const api = new StoryMapApi((_failure, context) => told.push(context), refusing, 'project', CallingAgain.NEVER)
      await api.post('/story-map/open-in-session')
      expect(told[0]).not.toContain('not saved')
    })
  })

  describe('that edits and is refused', () => {
    it('should tell the chat the edit was not saved', async () => {
      const told: string[] = []
      const api = new StoryMapApi((_failure, context) => told.push(context), async () => new Response(JSON.stringify({ error: 'no story there' }), { status: 400 }), 'project', CallingAgain.NEVER)
      await api.post('/story/x/rename', { name: 'Trace' })
      expect(told[0]).toContain('The edit was not saved')
    })
  })

  // Card 17d7688e8ff0: a read the cdd server's restart cut off kept nothing and lost nothing, so the chat is not told an
  // edit went unsaved; the base's ReadFailed says what it is, and the page makes the read again.
  describe('that reads and is cut off by the cdd server\'s restart', () => {
    const cutOff: Send = async () => new Response(JSON.stringify({ error: 'ToolCallStopped: the server stopped', kind: 'ToolCallStopped' }), { status: 503 })

    it('should be thrown as ReadFailed, telling the chat nothing', async () => {
      const told: string[] = []
      const api = new StoryMapApi((_failure, context) => told.push(context), cutOff, 'project', CallingAgain.NEVER)
      const read = api.post('/session/s1/graph-changes-after', { position: 3 })
      await expect(read).rejects.toBeInstanceOf(ReadFailed)
      expect(told).toEqual([])
    })

    it('should still tell the chat an edit the restart stopped was not saved', async () => {
      const told: string[] = []
      const api = new StoryMapApi((_failure, context) => told.push(context), cutOff, 'project', CallingAgain.NEVER)
      await api.post('/story/x/rename', { name: 'Trace' })
      expect(told[0]).toContain('The edit was not saved')
    })
  })
})
