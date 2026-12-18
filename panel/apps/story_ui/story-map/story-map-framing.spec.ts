// Specs of the Story UI framed as a pane of the guidance page: its failures go to that page's error icon, and the stages
// chosen there decide whether a story shows its scenarios (the person, 2026-12-17).
import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'

import { StoryMapFailures } from './story-map-failures'
import { FRAMED_CHOSEN, FRAMED_FAILURE, FRAMED_OPENED, FRAMED_GRAPH_CHANGES, FRAMED_NODE_TYPES, FRAMED_READY, FramingPage } from './story-map-framing'

const ORIGIN = 'http://127.0.0.1:6173'

// The guidance page's window, keeping what the Story UI posts to it.
function framingWindow() {
  const posted: unknown[] = []
  return { posted, window: { postMessage: (message: unknown) => void posted.push(message) } as unknown as Window }
}

// A chat api that keeps the calls made on it, so a spec sees whether the chat was told.
function chatApi(calls: string[]): CddApi {
  return new Proxy({}, { get: (_api, name) => (...sent: unknown[]) => { calls.push(String(name)); void sent; return Promise.resolve({}) } }) as CddApi
}

describe('a Story UI framed in the guidance page', () => {
  describe('that meets a failure', () => {
    it('should hand it to the guidance page, show none itself and tell no chat', () => {
      const framing = framingWindow()
      const calls: string[] = []
      const failures = new StoryMapFailures('', () => chatApi(calls), new FramingPage(framing.window, ORIGIN))
      failures.fail('The story map did not load', 'Reading the story map')
      expect([framing.posted, failures.shown, calls]).toEqual([[{ cdd: FRAMED_FAILURE, failure: 'The story map did not load', context: 'Reading the story map' }], null, []])
    })
  })

  describe('told the node types the stages chosen show', () => {
    const told = (types: string[], origin = ORIGIN) => {
      const framing = framingWindow()
      const page = new FramingPage(framing.window, ORIGIN)
      page.listenOn(window)
      window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_NODE_TYPES, types }, origin }))
      return { page, posted: framing.posted }
    }

    it('should ask the guidance page for them once it listens', () => {
      expect(told([]).posted).toEqual([{ cdd: FRAMED_READY }])
    })

    it('should hold the node types the guidance page shows', () => {
      expect(told(['Epic', 'Story', 'SubEpic']).page.typesShown).toEqual(['Epic', 'Story', 'SubEpic'])
    })

    it('should take no node types from a window of another origin', () => {
      expect(told(['Epic'], 'http://elsewhere.test').page.typesShown).toEqual([])
    })
  })
})

// Card 1a0d457442ba: the Story UI is a pane synced with the others: a node pressed in it is chosen as in every pane, and
// a node the windows the pane follows chose is chosen in it.
describe('a Story UI framed in the guidance page, choosing nodes', () => {
  it('should hand the guidance page a node a person pressed, and hold it chosen at once', () => {
    const framing = framingWindow()
    const page = new FramingPage(framing.window, ORIGIN)
    page.choose([{ nodeId: 'stories:Story:one', name: 'Add one book' }])
    expect([framing.posted, page.chosen]).toEqual([[{ cdd: FRAMED_CHOSEN, nodes: [{ nodeId: 'stories:Story:one', name: 'Add one book' }] }], ['stories:Story:one']])
  })

  it('should hold the nodes the guidance page hands down chosen, telling each subscriber, and hand nothing back', () => {
    const framing = framingWindow()
    const page = new FramingPage(framing.window, ORIGIN)
    const stop = page.listenOn(window)
    let told = 0
    page.subscribe(() => void (told += 1))
    window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_CHOSEN, nodes: [{ nodeId: 'stories:Story:two', name: '' }] }, origin: ORIGIN }))
    stop()
    expect([page.chosen, told, framing.posted]).toEqual([['stories:Story:two'], 1, [{ cdd: FRAMED_READY }]])
  })
})

// Card 1a0d457442ba: while the Story UI and another pane are synced, a node opened or closed in one is opened or closed
// in the other, both ways, through the pane's window.
describe('a Story UI framed in the guidance page, opening and closing nodes', () => {
  it('should hand the guidance page the nodes a person opened and closed', () => {
    const framing = framingWindow()
    new FramingPage(framing.window, ORIGIN).shareOpened(['stories:Story:one'], ['stories:Epic:top'])
    expect(framing.posted).toEqual([{ cdd: FRAMED_OPENED, opened: ['stories:Story:one'], closed: ['stories:Epic:top'] }])
  })

  it('should tell each follower the nodes the guidance page hands down opened and closed, and hand nothing back', () => {
    const framing = framingWindow()
    const page = new FramingPage(framing.window, ORIGIN)
    const stop = page.listenOn(window)
    const followed: unknown[] = []
    page.onOpened((opened, closed) => void followed.push([opened, closed]))
    window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_OPENED, opened: ['stories:Story:two'], closed: [] }, origin: ORIGIN }))
    stop()
    expect([followed, framing.posted]).toEqual([[[['stories:Story:two'], []]], [{ cdd: FRAMED_READY }]])
  })
})

// Card 17d7688e8ff0, B2: the Story UI framed in the Graph app takes the edits of the session's graph from the page's one
// following of it, so it holds no call of its own open and reads no map every two seconds.
describe('a Story UI framed in the Graph app, told the edits of its graph', () => {
  const told = (data: unknown, origin = ORIGIN) => {
    const page = new FramingPage(framingWindow().window, ORIGIN)
    const heard: string[] = []
    const stop = page.listenOn(window)
    const joined = page.join({ changedAt: async (changed, span) => void heard.push(`${changed.map(node => node.path).join(',')} ${span.after}-${span.upTo}`), rootsChanged: async () => void heard.push('roots') })
    window.dispatchEvent(new MessageEvent('message', { data, origin }))
    joined.leave()
    stop()
    return heard
  }

  it('should tell what it joined each node changed, with the positions of the change log', () => {
    expect(told({ cdd: FRAMED_GRAPH_CHANGES, changed: [{ practice: 'stories', path: 'sell-books', path_after: 'sell-books' }], span: { after: 7, upTo: 8 } })).toEqual(['sell-books 7-8'])
  })

  it('should tell it every root changed when the log cannot say which nodes changed', () => {
    expect(told({ cdd: FRAMED_GRAPH_CHANGES, changed: null, span: null })).toEqual(['roots'])
  })

  it('should take no edits from a window of another origin', () => {
    expect(told({ cdd: FRAMED_GRAPH_CHANGES, changed: null, span: null }, 'http://elsewhere.test')).toEqual([])
  })

  // F1 of the seventh judge of card 17d7688e8ff0: the Story UI joins once its map's read answered, so an edit the framing
  // page told of while the read was out was told to nothing on the page and showed only at the minute's read.
  const joinedAfter = (data: unknown, after: number) => {
    const page = new FramingPage(framingWindow().window, ORIGIN)
    const heard: string[] = []
    const stop = page.listenOn(window)
    window.dispatchEvent(new MessageEvent('message', { data, origin: ORIGIN }))
    const joined = page.join({ changedAt: async () => void heard.push('changed'), rootsChanged: async () => void heard.push('roots') }, after)
    joined.leave()
    stop()
    return heard
  }

  it('should have what joins read its roots again for an edit told before it joined, past the position its map was read at', () => {
    expect(joinedAfter({ cdd: FRAMED_GRAPH_CHANGES, changed: [{ practice: 'stories', path: 'sell-books', path_after: 'sell-books' }], span: { after: 7, upTo: 8 } }, 7)).toEqual(['roots'])
  })

  it('should tell what joins nothing for an edit its map was read past', () => {
    expect(joinedAfter({ cdd: FRAMED_GRAPH_CHANGES, changed: [{ practice: 'stories', path: 'sell-books', path_after: 'sell-books' }], span: { after: 7, upTo: 8 } }, 8)).toEqual([])
  })
})

