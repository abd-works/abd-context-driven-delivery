// The base's edits of the root a page shows whole (@cdd/harness/graph/root-edits, written from
// harness/installation/templates/typescript/harness/graph/root-edits.ts), as the Story UI edits its story map. Kept here,
// where the Story UI's vitest runs it (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web), since
// the template folder holds no examples; the page's own edits, refusals and Retry are driven through the page in
// story-map-client.spec.tsx.
import { act, renderHook, waitFor } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { NodePlaces } from '@cdd/harness/graph/drawn-edits'
import type { RefusedEntries } from '@cdd/harness/graph/node-view'
import { useRootEdits, useRootPage, type RootEdited, type RootEditsRepeated, type RootPageFailures } from '@cdd/harness/graph/root-edits'
import { EditsMadeOnPage, type RootRead, type RootReadCalls, type RootReadFailures } from '@cdd/harness/graph/root-reading'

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

    // Card cb64efdd777e item 5: the Retry and the repeat once the server answers had one example each, none of a loop.
    it('should keep the failure and its Retry when the Retry fails again, so the edit is not lost', async () => {
      const root = new Root()
      const failures = failuresShown()
      const change = async (): Promise<Root> => { throw new Error('refused') }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { await result.current.retryOf('refused')?.() })
      expect([failures.shown, result.current.retryOf('refused') !== null]).toEqual(['refused', true])
    })

    it('should offer no Retry for a failure that is not the edit\'s', async () => {
      const root = new Root()
      const failures = failuresShown()
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(async () => { throw new Error('refused') }) })
      expect(result.current.retryOf('The story map did not load')).toBeNull()
    })

    it('should keep an edit its call refused, the refusal shown already, for its Retry', async () => {
      const root = new Root()
      const failures = failuresShown()
      let sent = 0
      const change = async () => { sent += 1; if (sent === 1) { failures.fail('A story of that name is there already', ''); return null } return root }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { await result.current.retryOf('A story of that name is there already')?.() })
      expect({ sent, shown: failures.shown }).toEqual({ sent: 2, shown: null })
    })

    it('should repeat on Retry only the edit the page says is left after the failure', async () => {
      const root = new Root()
      const failures = failuresShown()
      const sent: string[] = []
      const moveIntoPlace = async () => { sent.push('move'); return root }
      const leftAfter: RootEditsRepeated<Root> = { ...repeated, repeatedAfter: () => moveIntoPlace }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), leftAfter))
      await act(async () => { await result.current.edit(async () => { sent.push('add'); throw new Error('refused') }) })
      await act(async () => { await result.current.retryOf('refused')?.() })
      expect(sent).toEqual(['add', 'move'])
    })
  })

  describe('with an edit that failed only because the server was away', () => {
    it('should repeat it once the server answers, then take the failure away and offer no repeat again', async () => {
      const root = new Root()
      const failures = failuresShown()
      let sent = 0
      const change = async () => { sent += 1; if (sent === 1) throw new Error('away'); return root }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { result.current.repeatOnceServerAnswers?.(); await Promise.resolve() })
      await act(async () => { await Promise.resolve() })
      expect({ sent, shown: failures.shown, repeat: result.current.repeatOnceServerAnswers }).toEqual({ sent: 2, shown: null, repeat: null })
    })

    it('should still offer the repeat while the server stays away', async () => {
      const root = new Root()
      const failures = failuresShown()
      let sent = 0
      const change = async (): Promise<Root> => { sent += 1; throw new Error('away') }
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(change) })
      await act(async () => { result.current.repeatOnceServerAnswers?.(); await Promise.resolve() })
      expect([sent, result.current.repeatOnceServerAnswers !== null]).toEqual([2, true])
    })

    it('should not repeat by itself an edit that failed for any other reason', async () => {
      const root = new Root()
      const failures = failuresShown()
      const { result } = renderHook(() => useRootEdits(root, callsWith(failures), repeated))
      await act(async () => { await result.current.edit(async () => { throw new Error('refused') }) })
      expect(result.current.repeatOnceServerAnswers).toBeNull()
    })
  })

  describe('with an edit under way', () => {
    it('should hold the page\'s reads while it saves and let them go once the root saves nothing more', async () => {
      const root = new Root()
      const calls = callsWith(failuresShown())
      let during = false
      const { result } = renderHook(() => useRootEdits(root, calls, repeated))
      await act(async () => { await result.current.edit(async () => { during = calls.editing.current; return root }) })
      expect([during, calls.editing.current]).toEqual([true, false])
    })
  })
})

// The base's page of a root shown whole (useRootPage): the root read, its edits, and what the failure band offers, the
// same for every practice's page; the Story UI's (useStoryMapPage) is only its reads, edits and calls.
describe('a page of a root shown whole with a failure shown', () => {
  class PageRoot extends Root {
    readonly file = 'map.md'
    readonly position = 0
    readonly session = 'session'
    readonly practice = 'stories'
    readonly editsMade = new EditsMadeOnPage()
    readonly places = { following: () => () => {} } as unknown as NodePlaces
    readStarting(): number { return 0 }
    override async show(): Promise<PageRoot> { this.shows += 1; return this }
  }
  const repeatedOnPage: RootEditsRepeated<PageRoot> = { page: 'the page', repeatedAfter: (_thrown, change) => change, isServerAway: () => false }

  const pageCalls = () => {
    const said = { sent: 0, letGo: 0 }
    const listeners = new Set<() => void>()
    const failures: RootPageFailures & { shown: string | null } = {
      ...failuresShown(),
      fix: null,
      isSentByHand: false,
      subscribe: (listener) => { listeners.add(listener); return () => void listeners.delete(listener) },
      sendShownToChat: async () => { said.sent += 1 },
    }
    failures.fail = (reason) => { failures.shown = reason; listeners.forEach(each => each()) }
    failures.failWith = (thrown) => failures.fail((thrown as Error).message, '')
    failures.dismiss = () => { failures.shown = null; listeners.forEach(each => each()) }
    const refusedEntries = { namedBy: () => () => {}, letGo: () => { said.letGo += 1 } } as unknown as RefusedEntries
    return { said, failures, calls: { ...callsWith(failures), failures, refusedEntries } }
  }

  it('should offer reading the root again as the Retry of a read that failed', async () => {
    const { calls } = pageCalls()
    let reads = 0
    const reading: RootRead<{ catchingUp: string | null }, PageRoot> = { read: async () => { reads += 1; if (reads === 1) throw new Error('fetch failed'); return new PageRoot() }, what: 'the map', page: 'the page' }
    const { result } = renderHook(() => useRootPage('map.md', calls, reading, repeatedOnPage, null))
    await waitFor(() => expect(result.current.retry).not.toBeNull())
    await act(async () => { result.current.retry?.() })
    await waitFor(() => expect(reads).toBe(2))
  })

  it('should let go of what the person typed in every refused edit once the failure is dismissed', async () => {
    const { said, calls } = pageCalls()
    const reading: RootRead<{ catchingUp: string | null }, PageRoot> = { read: async () => new PageRoot(), what: 'the map', page: 'the page' }
    const { result } = renderHook(() => useRootPage('map.md', calls, reading, repeatedOnPage, null))
    act(() => { calls.failures.fail('refused', ''); result.current.dismissFailure() })
    expect([said.letGo, calls.failures.shown]).toEqual([1, null])
  })

  it('should send the failure shown to the chat again', async () => {
    const { said, calls } = pageCalls()
    const reading: RootRead<{ catchingUp: string | null }, PageRoot> = { read: async () => new PageRoot(), what: 'the map', page: 'the page' }
    const { result } = renderHook(() => useRootPage('map.md', calls, reading, repeatedOnPage, null))
    act(() => { result.current.sendToChat() })
    expect(said.sent).toBe(1)
  })
})
