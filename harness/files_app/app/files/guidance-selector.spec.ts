// How the Files page follows the session's guidance selection when reads of it fail. A read fails for a moment whenever
// the cdd server restarts or an app is rebuilt, so the page tells the chat only when the reads keep failing, as the chat
// bar's own follower does (harness/chat-ui/pane/hooks/chat-bar/guidance-client.ts).
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { GuidanceSelectionData } from '@cdd/space/session/session'

import type { FilesPage } from './files-page'
import { GuidanceSelector } from './guidance-selector'

const SELECTION = { version: 1, stages: [], practices: [], formats: [] } as unknown as GuidanceSelectionData

// The page the selector belongs to, holding only what following uses: the session's reads, the notices a failure is
// told through, the store it draws into, and the files it shows once a selection is drawn. Each read of the selection
// answers from the list given, in order, failing where the list holds an Error; once the list runs out it never answers,
// as the session's waiting read does while nothing changes.
class FollowedPage {
  readonly failures: string[] = []
  readonly store = { state: { guidance: null as GuidanceSelectionData | null }, change: (_: unknown) => undefined }
  readonly notices = { fail: (message: string) => this.failures.push(message) }
  readonly session = { guidanceSelection: () => this.next(), guidanceSelectionAfter: () => this.next() }

  constructor(private readonly answers: Array<GuidanceSelectionData | Error>) {}

  async showSelected(): Promise<void> {}

  private next(): Promise<GuidanceSelectionData> {
    const answer = this.answers.shift()
    if (answer === undefined) return new Promise(() => {})
    return answer instanceof Error ? Promise.reject(answer) : Promise.resolve(answer)
  }
}

const failedReads = (count: number) => Array.from({ length: count }, () => new Error('Failed to fetch'))

describe('GuidanceSelector following the selection', () => {
  let stop: () => void = () => {}

  beforeEach(() => {
    vi.useFakeTimers()
  })

  afterEach(() => {
    stop()
    vi.useRealTimers()
  })

  const followed = (answers: Array<GuidanceSelectionData | Error>) => {
    const page = new FollowedPage(answers)
    stop = new GuidanceSelector(page as unknown as FilesPage).follow()
    return page
  }

  describe('with one read failing and the next answering', () => {
    it('should tell no failure', async () => {
      const page = followed([...failedReads(1), SELECTION])

      await vi.advanceTimersByTimeAsync(5_000)

      expect(page.failures).toEqual([])
    })
  })

  describe('with ten reads failing in a row', () => {
    it('should tell one failure', async () => {
      const page = followed(failedReads(30))

      await vi.advanceTimersByTimeAsync(30_000)

      expect(page.failures).toEqual(["The Files app has not read the session's guidance selection for ten tries: Failed to fetch"])
    })
  })

  describe('with nine reads failing, one answering, then nine failing again', () => {
    it('should tell no failure', async () => {
      const page = followed([...failedReads(9), SELECTION, ...failedReads(9)])

      await vi.advanceTimersByTimeAsync(30_000)

      expect(page.failures).toEqual([])
    })
  })
})
