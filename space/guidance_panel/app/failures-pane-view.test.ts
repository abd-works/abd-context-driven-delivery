import { describe, expect, it } from 'vitest'

import { newestTone } from './failures-pane-view'
import type { ShownPageFailure } from './knowledge-graph/graph/graph-failures'
import type { ShownFailure } from './shared/files/failure-fixes'

const pageFailure = (met: number, fixStage: string): ShownPageFailure => ({ failure: `page ${met}`, count: 1, met, fixStage })

const filesFailure = (met: number, state: string, fix: ShownFailure['fix'] = 'sent'): ShownFailure => ({
  failure: `files ${met}`,
  count: 1,
  met,
  context: '',
  kind: '',
  isOnProblemLine: false,
  isFixable: true,
  described: null,
  fix,
  note: '',
  reported: state ? { failure: `files ${met}`, state, root_cause: '', note: '' } : null,
})

describe('the error icon colour', () => {
  describe('with a fixed failure of the files met before a page failure the chat is fixing', () => {
    it('should be yellow, the page failure being the newest', () => {
      expect(newestTone([pageFailure(2, 'fixing')], [filesFailure(1, 'fixed')])).toBe('yellow')
    })
  })

  describe('with a page failure nobody sent met before a failure of the files the chat fixed', () => {
    it('should be green, the failure of the files being the newest', () => {
      expect(newestTone([pageFailure(1, '')], [filesFailure(2, 'fixed')])).toBe('green')
    })
  })

  describe('with a failure of the files sent to the chat, which has reported nothing yet', () => {
    it('should be yellow', () => {
      expect(newestTone([], [filesFailure(1, '')])).toBe('yellow')
    })
  })

  describe('with no failure', () => {
    it('should be red, the colour the icon takes for the next one', () => {
      expect(newestTone([], [])).toBe('red')
    })
  })
})
