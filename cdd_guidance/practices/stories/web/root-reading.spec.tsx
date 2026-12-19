// The base's reading of the root a page shows whole (@cdd/harness/graph/root-reading, written from
// harness/installation/templates/typescript/harness/graph/root-reading.ts), as the Story UI reads its story map. Kept here,
// where the Story UI's vitest runs it (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web), since
// the template folder holds no examples; the page's own reads, the following and the waits are driven through the page in
// story-map-client.spec.tsx.
import { renderHook, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { type ChangesShown, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import { EditsMadeOnPage, RootsReadBeside, useRootReading, type RootDrawnElsewhere, type RootRead, type RootReadCalls, type RootReadFailures, type RootShown } from '@cdd/harness/graph/root-reading'
import type { NodeChanged } from '@cdd/harness/graph/tree-reading'

// The root a page shows whole, counting the edits made elsewhere it drew on itself; one that cannot draw them answers
// false, so the page reads it whole.
class Root implements RootShown<Root>, RootDrawnElsewhere {
  readonly isSavingAny = false
  readonly session = 'session'
  readonly practice = 'stories'
  readonly drawn: NodeChanged[][] = []
  canDraw = true
  // The version of its file's content it was read at.
  version = 'v1'
  constructor(readonly file: string, public position = 0, readonly editsMade = new EditsMadeOnPage()) {}
  shownWhole(): Record<string, string> { return { [this.file]: this.version } }
  readStarting(): number { return 0 }
  takeOn(read: Root): void { this.version = read.version }
  async drawnElsewhere(changed: readonly NodeChanged[], upTo: number): Promise<boolean> {
    if (!this.canDraw) return false
    this.drawn.push([...changed])
    this.position = upTo
    return true
  }
}

const failuresSaid = () => {
  const said: string[] = []
  const failures: RootReadFailures = {
    onDismissed: () => () => {},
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
  readonly isSavingAny = false
  readonly session = 'session'
  readonly practice = 'stories'
  reads = 0
  // Where the change log stood at the last read.
  private readAt: number
  constructor(readonly file: string, private readonly log: { position: number }, readonly editsMade: EditsMadeOnPage) { this.readAt = log.position }
  get position(): number { return this.readAt }
  readStarting(): number { return 0 }
  takeOn(): void {}
  async show(): Promise<RootBeside> { this.reads++; this.readAt = this.log.position; return this }
}

// The page's one following of the graph, telling every pane joined the nodes an edit changed, at the next position.
// A pane that joins saying the position its content was read at, while the log stands past it, reads its roots again,
// as the page's following (GraphChangesFollowed) has it.
class FollowingTold implements GraphChangesJoined<Changed> {
  readonly joined = new Set<ChangesShown<Changed>>()
  // How often a pane said the files it shows whole changed.
  shownWholeChanges = 0
  constructor(private readonly log: { position: number } = { position: 0 }) {}
  join(shown: ChangesShown<Changed>, after = -1): { leave: () => void } {
    if (after >= 0 && this.log.position > after) void shown.rootsChanged()
    this.joined.add(shown)
    return { leave: () => void this.joined.delete(shown) }
  }
  shownWholeChanged(): void {
    this.shownWholeChanges++
  }
  filesTold(files: string[]): void {
    this.joined.forEach(shown => void shown.filesChanged?.(files))
  }
  told(log: { position: number }, changed: Changed): void {
    log.position++
    this.joined.forEach(shown => void shown.changedAt([changed], { after: log.position - 1, upTo: log.position }))
  }
}

describe('a page following the root it shows whole while it edits roots read beside it', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  // A step added through the map of the scenarios file that holds it is the page's own edit: the story map the page
  // shows is not read again for it, as it was once for every add, rename and remove (card 1fdf43015170).
  it('should not read the root again for an edit the page made through a root read beside it', async () => {
    const log = { position: 3 }
    const following = new FollowingTold()
    let reads = 0
    let shown: Root | null = null
    const reading: RootRead<unknown, Root> = { read: async (_api, file) => { reads++; return (shown ??= new Root(file ?? '', log.position)) }, what: 'the story map', page: 'the Story UI' }
    const { failures } = failuresSaid()
    const calls = callsWith(failures)
    const followed = () => following
    renderHook(() => useRootReading('map.md', calls, reading, followed))
    await vi.advanceTimersByTimeAsync(0)
    const beside = new RootBeside('scenarios.md', log, shown!.editsMade)
    beside.editsMade.made({ first_position: log.position + 1, last_position: log.position + 1 })
    following.told(log, { practice: 'stories', path: 'st-one/sc-first/step-new', path_after: 'st-one/sc-first/step-new' })
    await vi.advanceTimersByTimeAsync(10)
    expect(reads).toBe(1)
  })
  // The change log can tell of an edit before its graph.batch answers, as a rename whose files take a second to write
  // does: while any root of the page is saving, the root shown whole waits for the answer before it weighs the edit.
  it('should not read the root again for an edit told while another root of the page is still saving it', async () => {
    const log = { position: 3 }
    const following = new FollowingTold()
    let reads = 0
    let shown: Root | null = null
    const reading: RootRead<unknown, Root> = { read: async (_api, file) => { reads++; return (shown ??= new Root(file ?? '', log.position)) }, what: 'the story map', page: 'the Story UI' }
    const { failures } = failuresSaid()
    const calls = callsWith(failures)
    const followed = () => following
    renderHook(() => useRootReading('map.md', calls, reading, followed))
    await vi.advanceTimersByTimeAsync(0)
    let answer: (made: { first_position: number; last_position: number }) => void = () => {}
    const saving = shown!.editsMade.saved(() => new Promise<{ first_position: number; last_position: number }>(resolve => { answer = resolve }))
    following.told(log, { practice: 'stories', path: 'st-one/sc-first/step-one', path_after: 'st-one/sc-first/step-renamed' })
    await vi.advanceTimersByTimeAsync(10)
    answer({ first_position: log.position, last_position: log.position })
    await saving
    await vi.advanceTimersByTimeAsync(1_000)
    expect(reads).toBe(1)
  })
})

// Card 407d0ad527b6: the Story UI read its whole story map, 4.5 to 5.4 s on this repository's, for every edit made in
// another pane or by a chat, and again every minute while nothing changed.
describe('a page following the root it shows whole while edits are made elsewhere', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  const opened = async (shownAs: (file: string) => Root) => {
    const log = { position: 3 }
    const following = new FollowingTold(log)
    const read = { count: 0, root: null as Root | null }
    const reading: RootRead<unknown, Root> = { read: async (_api, file) => { read.count++; return (read.root ??= shownAs(file ?? '')) }, what: 'the story map', page: 'the Story UI' }
    const { failures } = failuresSaid()
    const calls = callsWith(failures)
    const followed = () => following
    renderHook(() => useRootReading('map.md', calls, reading, followed))
    await vi.advanceTimersByTimeAsync(0)
    return { log, following, read }
  }
  const renamed = { practice: 'stories', path: 'ep-one/st-one', path_after: 'ep-one/st-renamed' }

  it('should draw an edit made elsewhere on the root it shows, reading the root whole only as it opens', async () => {
    const { log, following, read } = await opened(file => new Root(file, 3))
    following.told(log, renamed)
    await vi.advanceTimersByTimeAsync(10)
    expect([read.count, read.root!.drawn]).toEqual([1, [[renamed]]])
  })

  it('should read the root whole when it cannot draw an edit made elsewhere', async () => {
    const { log, following, read } = await opened(file => Object.assign(new Root(file, 3), { canDraw: false }))
    following.told(log, renamed)
    await vi.advanceTimersByTimeAsync(10)
    expect(read.count).toBe(2)
  })

  it('should read the root no more over a still minute', async () => {
    const { read } = await opened(file => new Root(file, 3))
    await vi.advanceTimersByTimeAsync(5 * 60_000)
    expect(read.count).toBe(1)
  })
})

describe('roots a page reads beside the one it shows whole, each followed at the node a view shows', () => {
  const log = { position: 3 }
  let following: FollowingTold
  let made: Map<string, RootBeside>
  let roots: RootsReadBeside<RootBeside, Changed>
  let page: EditsMadeOnPage
  const followedAt = (file: string, path: string) => roots.followed(file, path, () => {})
  const readsOf = (file: string) => made.get(file)!.reads

  beforeEach(() => {
    vi.useFakeTimers()
    following = new FollowingTold(log)
    made = new Map()
    page = new EditsMadeOnPage()
    roots = new RootsReadBeside<RootBeside, Changed>(file => {
      const root = new RootBeside(file, log, page)
      made.set(file, root)
      return root
    }, following, page)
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

  it('should read no root again for an edit the page made itself through another of its roots', async () => {
    followedAt('one.md', 'st-one')
    await vi.advanceTimersByTimeAsync(0)
    page.made({ first_position: log.position + 1, last_position: log.position + 1 })
    following.told(log, { practice: 'stories', path: 'st-one/sc-first', path_after: 'st-one/sc-first' })
    await vi.advanceTimersByTimeAsync(10)
    expect(readsOf('one.md')).toBe(1)
  })

  it('should read no root again over a still minute', async () => {
    followedAt('one.md', 'st-one')
    followedAt('two.md', 'st-two')
    await vi.advanceTimersByTimeAsync(60_000)
    expect([readsOf('one.md'), readsOf('two.md')]).toEqual([1, 1])
  })

  // From the judge of card 1fdf43015170's later commits (C): a story card opened again read each scenarios file again.
  it('should take the root already read when a view follows it again, reading nothing while the change log stands where it was read', async () => {
    followedAt('one.md', 'st-one').stop()
    await vi.advanceTimersByTimeAsync(0)
    const shown: RootBeside[] = []
    roots.followed('one.md', 'st-one', root => shown.push(root))
    await vi.advanceTimersByTimeAsync(10)
    expect([readsOf('one.md'), shown.map(each => each.file)]).toEqual([1, ['one.md']])
  })

  it('should read a root already read again when a view follows it again once the change log has moved past that read', async () => {
    followedAt('one.md', 'st-one').stop()
    await vi.advanceTimersByTimeAsync(0)
    log.position++
    followedAt('one.md', 'st-one')
    await vi.advanceTimersByTimeAsync(10)
    expect(readsOf('one.md')).toBe(2)
  })

  it('should read no root again once its view stops following it', async () => {
    followedAt('one.md', 'st-one').stop()
    await vi.advanceTimersByTimeAsync(0)
    following.told(log, { practice: 'stories', path: 'st-one', path_after: 'st-one' })
    await vi.advanceTimersByTimeAsync(10)
    expect(readsOf('one.md')).toBe(1)
  })
})

// Card d0f0765cf550: with the Story UI's read every minute gone, a hand edit of its story map's file, which never reaches
// the change log, showed only once something read the whole map again.
describe('a page following a hand edit of the file of the root it shows whole', () => {
  beforeEach(() => vi.useFakeTimers())
  afterEach(() => vi.useRealTimers())

  const opened = async () => {
    const log = { position: 3 }
    const following = new FollowingTold(log)
    const reads: Root[] = []
    const reading: RootRead<unknown, Root> = { read: async (_api, file) => { const root = new Root(file ?? '', log.position); root.version = `v${reads.length + 1}`; reads.push(root); return root }, what: 'the story map', page: 'the Story UI' }
    const { failures } = failuresSaid()
    const calls = callsWith(failures)
    const followed = () => following
    renderHook(() => useRootReading('map.md', calls, reading, followed))
    await vi.advanceTimersByTimeAsync(0)
    return { following, reads }
  }

  it('should give the following the file of its root, at the version it was read at', async () => {
    const { following } = await opened()
    expect([...following.joined].map(shown => shown.shownWhole?.())).toEqual([{ 'map.md': 'v1' }])
  })

  it('should tell the following the files it shows whole changed once its root is read', async () => {
    const { following } = await opened()
    expect(following.shownWholeChanges).toBe(1)
  })

  it('should read the root whole once the following says its file changed', async () => {
    const { following, reads } = await opened()
    following.filesTold(['map.md'])
    await vi.advanceTimersByTimeAsync(10)
    expect(reads.length).toBe(2)
  })

  it('should give the following the version the read again holds, and tell it so', async () => {
    const { following } = await opened()
    following.filesTold(['map.md'])
    await vi.advanceTimersByTimeAsync(10)
    expect([[...following.joined].map(shown => shown.shownWhole?.()), following.shownWholeChanges]).toEqual([[{ 'map.md': 'v2' }], 2])
  })
})
