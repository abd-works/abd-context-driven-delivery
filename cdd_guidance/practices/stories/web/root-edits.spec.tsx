// The base's edits of the root a page shows whole (@cdd/harness/graph/root-edits, written from
// harness/installation/templates/typescript/harness/graph/root-edits.ts), as the Story UI edits its story map. Kept here,
// where the Story UI's vitest runs it (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web), since
// the template folder holds no examples; the page's own edits and refusals are driven through the page in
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

// Failures said as a pane says them, handed on to the page that frames it: the page itself keeps none shown.
const failuresSaid = () => {
  const said: string[] = []
  const failures: RootReadFailures = {
    onDismissed: () => () => {},
    fail: (reason) => void said.push(reason),
    failWith: (thrown) => void said.push((thrown as Error).message),
  }
  return { said, failures }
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
    it('should say what was thrown, with the page it was made in', async () => {
      const root = new Root()
      const { said, failures } = failuresSaid()
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(async () => { throw new Error('refused') }) })
      expect(said).toEqual(['refused'])
    })
  })

  describe('with an edit that failed only because the server was away', () => {
    it('should repeat it once the server answers, then offer no repeat again', async () => {
      const root = new Root()
      const { failures } = failuresSaid()
      let sent = 0
      const change = async () => { sent += 1; if (sent === 1) throw new Error('away'); return root }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { result.current.repeatOnceServerAnswers?.(); await Promise.resolve() })
      await act(async () => { await Promise.resolve() })
      expect({ sent, shows: root.shows, repeat: result.current.repeatOnceServerAnswers }).toEqual({ sent: 2, shows: 1, repeat: null })
    })

    // Card 1fdf43015170: the edit was kept only with a failure the page showed itself, which a pane never does, so a
    // pane's edit the api refused while the server was away was never repeated; it is kept with the api's refusal.
    it('should repeat an edit its call refused, as the api says, though the page shows no failure itself', async () => {
      const root = new Root()
      const { failures } = failuresSaid()
      const calls = callsWith(failures)
      let sent = 0
      const change = async () => { sent += 1; if (sent === 1) { calls.refusal.current = 'away'; return null } return root }
      const { result } = renderHook(() => useRootEdits(root, calls, repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { result.current.repeatOnceServerAnswers?.(); await Promise.resolve() })
      expect(sent).toBe(2)
    })

    it('should repeat only the edit the page says is left after the failure', async () => {
      const root = new Root()
      const { failures } = failuresSaid()
      const sent: string[] = []
      const moveIntoPlace = async () => { sent.push('move'); return root }
      const leftAfter: RootEditsRepeated<Root> = { ...repeated, repeatedAfter: () => moveIntoPlace }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), leftAfter))
      await act(async () => { await result.current.edit(async () => { sent.push('add'); throw new Error('away') }) })
      await act(async () => { result.current.repeatOnceServerAnswers?.(); await Promise.resolve() })
      expect(sent).toEqual(['add', 'move'])
    })

    it('should still offer the repeat while the server stays away', async () => {
      const root = new Root()
      const { failures } = failuresSaid()
      let sent = 0
      const change = async (): Promise<Root> => { sent += 1; throw new Error('away') }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { result.current.repeatOnceServerAnswers?.(); await Promise.resolve() })
      expect([sent, result.current.repeatOnceServerAnswers !== null]).toEqual([2, true])
    })

    it('should not repeat by itself an edit that failed for any other reason', async () => {
      const root = new Root()
      const { failures } = failuresSaid()
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(async () => { throw new Error('refused') }) })
      expect(result.current.repeatOnceServerAnswers).toBeNull()
    })
  })

  describe('with an edit under way', () => {
    it('should hold the page\'s reads while it saves and let them go once the root saves nothing more', async () => {
      const root = new Root()
      const calls = callsWith(failuresSaid().failures)
      let during = false
      const { result } = renderHook(() => useRootEdits(root, calls, repeated))
      await act(async () => { await result.current.edit(async () => { during = calls.editing.current; return root }) })
      expect([during, calls.editing.current]).toEqual([true, false])
    })
  })
})
