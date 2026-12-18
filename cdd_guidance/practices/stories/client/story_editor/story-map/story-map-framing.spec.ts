// Specs of the Story UI framed as a pane of the guidance page: its failures go to that page's error icon, and the stages
// chosen there decide whether a story shows its scenarios (the person, 2026-12-17).
import { describe, expect, it } from 'vitest'

import type { CddApi } from '@cdd/cdd-shared'

import { StoryMapFailures } from './story-map-failures'
import { FRAMED_FAILURE, FRAMED_NODE_TYPES, FRAMED_READY, FramingPage } from './story-map-framing'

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

    it('should show no scenarios while Discovery alone is chosen', () => {
      expect(told(['Epic', 'Story', 'SubEpic']).page.showsScenarios).toBe(false)
    })

    it('should show scenarios while Specification is chosen too', () => {
      expect(told(['Epic', 'Scenario', 'Story']).page.showsScenarios).toBe(true)
    })

    it('should take no node types from a window of another origin', () => {
      expect(told(['Epic'], 'http://elsewhere.test').page.showsScenarios).toBe(true)
    })
  })
})

describe('a Story UI page opened on its own', () => {
  it('should show its own failure and every node type', () => {
    const page = new FramingPage(null, ORIGIN)
    const failures = new StoryMapFailures('', () => chatApi([]), page)
    failures.fail('The story map did not load', 'Reading the story map')
    expect([failures.shown, page.showsScenarios]).toEqual(['The story map did not load', true])
  })
})
