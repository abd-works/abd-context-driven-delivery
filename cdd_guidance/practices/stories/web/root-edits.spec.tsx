// The base's edits of the root a page shows whole (@cdd/harness/graph/root-edits, written from
// harness/installation/templates/typescript/harness/graph/root-edits.ts), as the Story UI edits its story map. Kept here,
// where the Story UI's vitest runs it (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web), since
// the template folder holds no examples; the page's own edits, refusals and Retry are driven through the page in
// story-map-client.spec.tsx.
import { act, renderHook } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import { useRootEdits, type RootEdited, type RootEditsRepeated } from '@cdd/harness/graph/root-edits'
import type { RootReadCalls, RootReadFailures } from '@cdd/harness/graph/root-reading'

class Root implements RootEdited<Root> {
  readonly isSavingAny = false
  shows = 0
  async show(): Promise<Root> { this.shows += 1; return this }
  takeOn(): void {}
}

const failuresShown = () => {
  const failures: RootReadFailures & { shown: string | null } = {
    shown: null,
    dismiss: () => { failures.shown = null },
    fail: (reason) => { failures.shown = reason },
    failWith: (thrown) => { failures.shown = (thrown as Error).message },
  }
  return failures
}

const callsWith = (failures: RootReadFailures): RootReadCalls<{ catchingUp: string | null }> => ({
  api: { catchingUp: null },
  failures,
  editing: { current: false },
  refusal: { current: null },
  serverAnswered: { current: () => {} },
})

const repeated: RootEditsRepeated<Root> = { page: 'the Story UI', repeatedAfter: (_thrown, change) => change, isServerAway: (failure) => failure === 'away' }

describe('a page editing the root it shows whole', () => {
  describe('with an edit that failed', () => {
    it('should offer a Retry that shows the root again and repeats the edit, then takes the failure away', async () => {
      const root = new Root()
      const failures = failuresShown()
      const calls = callsWith(failures)
      let sent = 0
      const change = async () => { sent += 1; if (sent === 1) throw new Error('refused'); return root }
      const { result } = renderHook(() => useRootEdits(root, calls, repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { await result.current.retryOf('refused')?.() })
      expect({ sent, shows: root.shows, shown: failures.shown }).toEqual({ sent: 2, shows: 1, shown: null })
    })

    it('should repeat it by itself once the server answers, when it failed only because the server was away', async () => {
      const root = new Root()
      const failures = failuresShown()
      const calls = callsWith(failures)
      const change = async () => { throw new Error('away') }
      const { result } = renderHook(() => useRootEdits(root, calls, repeated))
      await act(async () => { await result.current.edit(change) })
      expect(result.current.repeatOnceServerAnswers).not.toBeNull()
    })
  })
})
