// Specs of the Story UI's failures, framed as it always is as a pane of the guidance page: each goes to that page's error
// icon (the person, 2026-12-17).
import { describe, expect, it } from 'vitest'

import { FRAMED_FAILURE, MapFramed } from '@practices/stories/web'

import { StoryMapFailures } from './story-map-failures'

const ORIGIN = 'http://127.0.0.1:6173'

// The guidance page's window, keeping what the Story UI posts to it.
function framingWindow() {
  const posted: unknown[] = []
  return { posted, window: { postMessage: (message: unknown) => void posted.push(message) } as unknown as Window }
}

describe('a Story UI framed in the guidance page', () => {
  describe('that meets a failure', () => {
    it('should hand it to the guidance page, which lists it on its error icon', () => {
      const framing = framingWindow()
      const failures = new StoryMapFailures('', new MapFramed(framing.window, ORIGIN))
      failures.fail('The story map did not load', 'Reading the story map')
      expect(framing.posted).toEqual([{ cdd: FRAMED_FAILURE, failure: 'The story map did not load', context: 'Reading the story map' }])
    })

    it('should hand a thrown failure on in its own words', () => {
      const framing = framingWindow()
      new StoryMapFailures('', new MapFramed(framing.window, ORIGIN)).failWith(new Error('fetch failed'), 'Saving a story')
      expect(framing.posted).toEqual([{ cdd: FRAMED_FAILURE, failure: 'fetch failed', context: 'Saving a story' }])
    })
  })

})
