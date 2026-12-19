// Specs of the Story UI framed as a pane of the guidance page, as the Stories sub-type holds it (MapFramed): the stages
// chosen there decide whether a story shows its scenarios (the person, 2026-12-17), and the nodes chosen, opened and
// closed and the graph's edits pass both ways. Card b4ff53a63098, step 15: the app's FramingPage extended MapFramed to
// pass the messages; MapFramed now passes them itself, and the app holds one.
import { describe, expect, it } from 'vitest'

import { FRAMED_CHOSEN, FRAMED_DISMISSED, FRAMED_FAILURE, FRAMED_FILES_CHANGED, FRAMED_LOOK, FRAMED_OPENED, FRAMED_GRAPH_CHANGES, FRAMED_READY, FRAMED_SAID, FRAMED_SCENARIOS_SHOWN, FRAMED_SHOWN_WHOLE, MapFramed } from './map-framed'

const ORIGIN = 'http://127.0.0.1:6173'

// The guidance page's window, keeping what the Story UI posts to it.
function framingWindow() {
  const posted: unknown[] = []
  return { posted, window: { postMessage: (message: unknown) => void posted.push(message) } as unknown as Window }
}

describe('a Story UI framed in the guidance page', () => {
  // The judge's fault 1 on card 1fdf43015170: whether scenarios show is the guidance selection's answer
  // (GuidanceSelection.shows_scenarios), which the guidance page hands down as it is.
  describe('told whether the stages chosen show scenarios', () => {
    const told = (shown: boolean, origin = ORIGIN) => {
      const framing = framingWindow()
      const page = new MapFramed(framing.window, ORIGIN)
      const stop = page.listenOn(window)
      window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_SCENARIOS_SHOWN, shown }, origin }))
      stop()
      return { page, posted: framing.posted }
    }

    it('should ask the guidance page for it once it listens', () => {
      expect(told(true).posted).toEqual([{ cdd: FRAMED_READY }])
    })

    it('should show scenarios until the guidance page says', () => {
      expect(new MapFramed(framingWindow().window, ORIGIN).scenariosShown).toBe(true)
    })

    it('should hold what the guidance page says', () => {
      expect(told(false).page.scenariosShown).toBe(false)
    })

    it('should take nothing from a window of another origin', () => {
      expect(told(false, 'http://elsewhere.test').page.scenariosShown).toBe(true)
    })
  })

  // The judge's fault 8 on card 1fdf43015170: a failure the person dismissed on the guidance panel's error icon.
  describe('told a failure it handed was dismissed', () => {
    it('should tell each follower of the dismissals', () => {
      const page = new MapFramed(framingWindow().window, ORIGIN)
      const stop = page.listenOn(window)
      let dismissed = 0
      page.onDismissed(() => void (dismissed += 1))
      window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_DISMISSED }, origin: ORIGIN }))
      stop()
      expect(dismissed).toBe(1)
    })
  })
})

// Card 1a0d457442ba: the Story UI is a pane synced with the others: a node pressed in it is chosen as in every pane, and
// a node the windows the pane follows chose is chosen in it.
describe('a Story UI framed in the guidance page, choosing nodes', () => {
  it('should hand the guidance page a node a person pressed, and hold it chosen at once', () => {
    const framing = framingWindow()
    const page = new MapFramed(framing.window, ORIGIN)
    page.choose([{ nodeId: 'stories:Story:one', name: 'Add one book' }])
    expect([framing.posted, page.chosen]).toEqual([[{ cdd: FRAMED_CHOSEN, nodes: [{ nodeId: 'stories:Story:one', name: 'Add one book' }] }], ['stories:Story:one']])
  })

  it('should hold the nodes the guidance page hands down chosen, telling each subscriber, and hand nothing back', () => {
    const framing = framingWindow()
    const page = new MapFramed(framing.window, ORIGIN)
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
    new MapFramed(framing.window, ORIGIN).shareOpened(['stories:Story:one'], ['stories:Epic:top'])
    expect(framing.posted).toEqual([{ cdd: FRAMED_OPENED, opened: ['stories:Story:one'], closed: ['stories:Epic:top'] }])
  })

  it('should tell each follower the nodes the guidance page hands down opened and closed, and hand nothing back', () => {
    const framing = framingWindow()
    const page = new MapFramed(framing.window, ORIGIN)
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
    const page = new MapFramed(framingWindow().window, ORIGIN)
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
    const page = new MapFramed(framingWindow().window, ORIGIN)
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

// Card d0f0765cf550: with the Story UI's read every minute gone, a hand edit of its story map's file showed only once
// something read the whole map, since the framed page handed the guidance page's following no file it shows whole.
describe('a Story UI framed in the guidance page, following a hand edit of the files it shows whole', () => {
  const joinedShowing = (files: Record<string, string>) => {
    const framing = framingWindow()
    const page = new MapFramed(framing.window, ORIGIN)
    const told: string[][] = []
    const stop = page.listenOn(window)
    const joined = page.join({ changedAt: async () => {}, rootsChanged: async () => {}, shownWhole: () => files, filesChanged: async (changed) => void told.push(changed) })
    return { framing, page, told, joined, stop }
  }

  it('should hand up the files what joined shows whole, by version, each time they change', () => {
    const { framing, page, joined, stop } = joinedShowing({ 'docs/story-map.md': 'v1' })
    page.shownWholeChanged()
    joined.leave()
    stop()
    expect(framing.posted.filter(message => (message as { cdd: string }).cdd === FRAMED_SHOWN_WHOLE)).toEqual([{ cdd: FRAMED_SHOWN_WHOLE, files: { 'docs/story-map.md': 'v1' } }])
  })

  it('should tell what joined each file it shows whole that the guidance page says changed', () => {
    const { told, joined, stop } = joinedShowing({ 'docs/story-map.md': 'v1' })
    window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_FILES_CHANGED, files: ['docs/story-map.md', 'docs/notes.md'] }, origin: ORIGIN }))
    joined.leave()
    stop()
    expect(told).toEqual([['docs/story-map.md']])
  })

  it('should tell nothing of a file it does not show', () => {
    const { told, joined, stop } = joinedShowing({ 'docs/story-map.md': 'v1' })
    window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_FILES_CHANGED, files: ['docs/notes.md'] }, origin: ORIGIN }))
    joined.leave()
    stop()
    expect(told).toEqual([])
  })
})

describe('a Story UI framed in the guidance page, handing up what it met', () => {
  it('should hand up a failure with what the page was doing', () => {
    const framing = framingWindow()
    new MapFramed(framing.window, ORIGIN).showFailure('The story map did not load', 'Reading the story map')
    expect(framing.posted).toEqual([{ cdd: FRAMED_FAILURE, failure: 'The story map did not load', context: 'Reading the story map' }])
  })

  it('should hand up what it has to say to the person alone', () => {
    const framing = framingWindow()
    new MapFramed(framing.window, ORIGIN).say('Not saved: the story is gone')
    expect(framing.posted).toEqual([{ cdd: FRAMED_SAID, said: 'Not saved: the story is gone' }])
  })
})

describe('a Story UI framed in the guidance page, told its look', () => {
  const toldLook = (look: string) => {
    const page = new MapFramed(framingWindow().window, ORIGIN)
    const stop = page.listenOn(window)
    window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_LOOK, look }, origin: ORIGIN }))
    stop()
    return document.documentElement.dataset.theme
  }

  it('should wear the engineering look', () => {
    expect(toldLook('engineering')).toBe('engineering')
  })

  it('should wear no theme for the light look', () => {
    toldLook('engineering')
    expect(toldLook('light')).toBeUndefined()
  })
})
