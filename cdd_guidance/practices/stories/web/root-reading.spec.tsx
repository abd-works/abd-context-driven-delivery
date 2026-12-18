// The base's reading of the root a page shows whole (@cdd/harness/graph/root-reading, written from
// harness/installation/templates/typescript/harness/graph/root-reading.ts), as the Story UI reads its story map. Kept here,
// where the Story UI's vitest runs it (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web), since
// the template folder holds no examples; the page's own reads, the following and the waits are driven through the page in
// story-map-client.spec.tsx.
import { renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { ChangesMadeHere, type ChangesShown, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import { RootsReadBeside, useRootReading, type RootRead, type RootReadCalls, type RootReadFailures, type RootShown } from '@cdd/harness/graph/root-reading'

class Root implements RootShown<Root> {
  readonly madeHere = new ChangesMadeHere()
  readonly isSavingAny = false
  readonly session = 'session'
  readonly practice = 'stories'
  constructor(readonly file: string, readonly position = 0) {}
  readStarting(): number { return 0 }
  takeOn(): void {}
}

const failuresSaid = () => {
  const said: string[] = []
  const failures: RootReadFailures = {
    shown: null,
    dismiss: () => {},
    fail: (reason, context) => void said.push(`${context}: ${reason}`),
    failWith: (thrown, context) => void said.push(`${context}: ${(thrown as Error).message}`),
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

describe('a page reading the root it shows whole', () => {
  it('should read the root of the file its link names once as it opens, and hand it to the page', async () => {
    const asked: (string | null)[] = []
    const reading: RootRead<unknown, Root> = { read: async (_api, file) => { asked.push(file); return new Root(file ?? '') }, what: 'the story map', page: 'the Story UI' }
    const { failures } = failuresSaid()
    const calls = callsWith(failures)
    const { result } = renderHook(() => useRootReading('map.md', calls, reading, null))
    await waitFor(() => expect(result.current.root?.file).toBe('map.md'))
    expect(asked).toEqual(['map.md'])
  })

  it('should say the page was opening the root when its first read fails', async () => {
    const reading: RootRead<unknown, Root> = { read: async () => { throw new Error('fetch failed') }, what: 'the story map', page: 'the Story UI' }
    const { said, failures } = failuresSaid()
    const calls = callsWith(failures)
    renderHook(() => useRootReading(null, calls, reading, null))
    await waitFor(() => expect(said).toEqual(['Opening the story map in the Story UI: fetch failed']))
  })
})

// A root read beside the page's, which reads itself again through its own tool, counting each read; it stands at the
// position the change log has reached.
type Changed = { practice: string; path: string; path_after: string | null }
class RootBeside implements RootShown<RootBeside> {
  readonly madeHere = new ChangesMadeHere()
  readonly isSavingAny = false
  readonly session = 'session'
  readonly practice = 'stories'
  reads = 0
  constructor(readonly file: string, private readonly log: { position: number }) {}
  get position(): number { return this.log.position }
  readStarting(): number { return 0 }
  takeOn(): void {}
  async show(): Promise<RootBeside> { this.reads++; return this }
}

// The page's one following of the graph, telling every pane joined the nodes an edit changed, at the next position.
class FollowingTold implements GraphChangesJoined<Changed> {
  readonly joined = new Set<ChangesShown<Changed>>()
  join(shown: ChangesShown<Changed>): { leave: () => void } {
    this.joined.add(shown)
    return { leave: () => void this.joined.delete(shown) }
  }
  told(log: { position: number }, changed: Changed): void {
    log.position++
    this.joined.forEach(shown => void shown.changedAt([changed], { after: log.position - 1, upTo: log.position }))
  }
}

describe('roots a page reads beside the one it shows whole, each followed at the node a view shows', () => {
  const log = { position: 3 }
  let following: FollowingTold
  let made: Map<string, RootBeside>
  let roots: RootsReadBeside<RootBeside, Changed>
  const followedAt = (file: string, path: string) => roots.followed(file, path, () => {})
  const readsOf = (file: string) => made.get(file)!.reads

  beforeEach(() => {
    vi.useFakeTimers()
    following = new FollowingTold()
    made = new Map()
    roots = new RootsReadBeside<RootBeside, Changed>(file => {
      const root = new RootBeside(file, log)
      made.set(file, root)
      return root
    }, following)
  })
  afterEach(() => vi.useRealTimers())

  it('should read each root once as a view follows it', async () => {
    followedAt('one.md', 'st-one')
    followedAt('two.md', 'st-two')
    await vi.advanceTimersByTimeAsync(0)
    expect([readsOf('one.md'), readsOf('two.md')]).toEqual([1, 1])
  })

  it('should read again only the root that shows the node an edit made elsewhere changed', async () => {
    followedAt('one.md', 'st-one')
    followedAt('two.md', 'st-two')
    await vi.advanceTimersByTimeAsync(0)
    following.told(log, { practice: 'stories', path: 'st-one/sc-first', path_after: 'st-one/sc-first' })
    await vi.advanceTimersByTimeAsync(10)
    expect([readsOf('one.md'), readsOf('two.md')]).toEqual([2, 1])
  })

  it('should read no root again over a still minute', async () => {
    followedAt('one.md', 'st-one')
    followedAt('two.md', 'st-two')
    await vi.advanceTimersByTimeAsync(60_000)
    expect([readsOf('one.md'), readsOf('two.md')]).toEqual([1, 1])
  })

  it('should read no root again once its view stops following it', async () => {
    followedAt('one.md', 'st-one').stop()
    await vi.advanceTimersByTimeAsync(0)
    following.told(log, { practice: 'stories', path: 'st-one', path_after: 'st-one' })
    await vi.advanceTimersByTimeAsync(10)
    expect(readsOf('one.md')).toBe(1)
  })
})
