// Which cards of the story map the Story UI shows open and which lanes and increments it shows folded (map-opened.ts,
// the Stories sub-type): each by the node's path, never its name. Run by the Story UI's vitest
// (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web).
import { act, renderHook } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import { MapOpened, MapOpenedKept, useMapOpened } from './map-opened'

const epic = (read_path: string, epics: EpicData[] = [], stories: string[] = []): EpicData =>
  ({ read_path, type: 'Epic', epics, stories: stories.map(story => ({ read_path: story, type: 'Story' }) as StoryData) }) as EpicData

const NONE = new MapOpened(new Set(), new Set(), false)

describe('a card of the story map opened', () => {
  it('should show it open with the cards it opens with', () => {
    const opened = NONE.toggled('top/browse', ['top/browse/one'])
    expect([opened.isOpen('top/browse'), opened.isOpen('top/browse/one')]).toEqual([true, true])
  })

  it('should close only it when it is toggled again', () => {
    const opened = NONE.toggled('top/browse', ['top/browse/one']).toggled('top/browse', [])
    expect([opened.isOpen('top/browse'), opened.isOpen('top/browse/one')]).toEqual([false, true])
  })

  it('should say a list of cards is all open only when every one is', () => {
    const opened = NONE.opening(['a', 'b'])
    expect([opened.allOpen(['a', 'b']), opened.allOpen(['a', 'c']), opened.allOpen([])]).toEqual([true, false, false])
  })

  it('should close every card at once', () => {
    expect(NONE.opening(['a', 'b']).closedAll().allOpen(['a'])).toBe(false)
  })

  it('should leave the folds as they were', () => {
    expect(NONE.folding(['top']).opening(['a']).isFolded('top')).toBe(true)
  })
})

describe('a lane of the story map folded', () => {
  it('should show it folded, then unfolded once toggled again', () => {
    const folded = NONE.foldToggled('top')
    expect([folded.isFolded('top'), folded.foldToggled('top').isFolded('top')]).toEqual([true, false])
  })

  it('should fold only those named when folded alone, unfolding the rest', () => {
    const folded = NONE.folding(['a', 'b']).foldingOnly(['c'])
    expect([folded.isFolded('a'), folded.isFolded('c')]).toEqual([false, true])
  })

  it('should leave the cards opened as they were', () => {
    expect(NONE.opening(['a']).folding(['top']).isOpen('a')).toBe(true)
  })
})

describe('everything on the map shown and folded at once', () => {
  it('should unfold every card and increment, unfold Unassigned and open every story, whatever was folded (Expand All)', () => {
    const was = new MapOpened(new Set(), new Set(['top', 'top/sub', 'inc']), true)
    const shown = was.everythingShown(['top', 'top/sub'], [{ read_path: 'inc' } as IncrementData], ['top/sub/one'])
    expect({ folded: [...shown.folded], unassigned: shown.isUnassignedFolded, opened: [...shown.opened] }).toEqual({ folded: [], unassigned: false, opened: ['top/sub/one'] })
  })

  it('should fold every top epic and close every card (Collapse All)', () => {
    const folded = NONE.opening(['top/sub/one']).everythingFolded([epic('top'), epic('other')])
    expect({ folded: [...folded.folded], opened: [...folded.opened] }).toEqual({ folded: ['top', 'other'], opened: [] })
  })
})

describe('an increment folded and focused on the map', () => {
  const PICKING = epic('top/fill/pick', [], ['top/fill/pick/choose'])
  const MAP = [epic('top', [epic('top/fill', [PICKING]), epic('top/pay')]), epic('ship', [epic('ship/pack', [], ['ship/pack/box'])])]
  const INCREMENTS = [{ read_path: 'first' }, { read_path: 'later' }] as IncrementData[]
  const delivered = (story: StoryData) => story.read_path === 'top/fill/pick/choose'

  it('should fold an unfolded increment alone', () => {
    const folded = NONE.incrementToggled(MAP, 'first', delivered)
    expect([folded.isFolded('first'), folded.isFolded('top')]).toEqual([true, false])
  })

  it('should unfold a folded increment with the lanes holding its stories', () => {
    const unfolded = NONE.folding(['first', 'top', 'top/fill/pick', 'ship']).incrementToggled(MAP, 'first', delivered)
    expect(['first', 'top', 'top/fill/pick', 'ship'].map(path => unfolded.isFolded(path))).toEqual([false, false, false, true])
  })

  it('should fold, when focused, every other increment, Unassigned among them, and each lane holding none of its stories', () => {
    const focused = NONE.incrementFocused(MAP, INCREMENTS, 'first', delivered)
    expect([focused.isUnassignedFolded, ...['later', 'first', 'top', 'top/pay', 'ship'].map(path => focused.isFolded(path))]).toEqual([true, true, false, false, true, true])
  })

  // From the judge of card 1fdf43015170's later commits: the band of stories no increment delivers is no node, so its
  // fold is kept apart from the paths of the nodes folded.
  it('should fold the Unassigned band apart from every node path', () => {
    const folded = NONE.unassignedToggled(MAP, delivered)
    expect([folded.isUnassignedFolded, folded.isFolded('unassigned'), [...folded.folded]]).toEqual([true, false, []])
  })

  it('should unfold the Unassigned band alone, every other fold as it was', () => {
    const unfolded = new MapOpened(new Set(), new Set(['top']), true).unfoldingUnassigned()
    expect([unfolded.isUnassignedFolded, unfolded.isFolded('top')]).toEqual([false, true])
  })

  it('should unfold the Unassigned band with the lanes holding the stories it shows', () => {
    const unfolded = new MapOpened(new Set(), new Set(['top', 'top/fill/pick', 'ship']), true).unassignedToggled(MAP, delivered)
    expect([unfolded.isUnassignedFolded, ...['top', 'top/fill/pick', 'ship'].map(path => unfolded.isFolded(path))]).toEqual([false, false, false, true])
  })

  it('should fold, when Unassigned is focused, every increment and each lane holding none of its stories', () => {
    const focused = NONE.unassignedFocused(MAP, INCREMENTS, delivered)
    expect([focused.isUnassignedFolded, ...['first', 'later', 'top', 'top/pay', 'ship'].map(path => focused.isFolded(path))]).toEqual([false, true, true, false, true, true])
  })
})

describe('a folded lane a node lands in', () => {
  const BEFORE = [epic('top', [epic('top/fill', [], ['top/fill/one'])])]
  const AFTER = [epic('top', [epic('top/fill', [], ['top/fill/one', 'top/fill/two'])])]

  it('should unfold with every lane above it', () => {
    const landed = NONE.folding(['top', 'top/fill']).landed(BEFORE, AFTER)
    expect([landed.isFolded('top'), landed.isFolded('top/fill')]).toEqual([false, false])
  })

  it('should stay folded when it gained nothing', () => {
    expect(NONE.folding(['top']).landed(AFTER, AFTER).isFolded('top')).toBe(true)
  })

  it('should stay folded on a map read for the first time', () => {
    expect(NONE.folding(['top']).landed(null, AFTER).isFolded('top')).toBe(true)
  })

  it('should stay folded when its lane is new on the map', () => {
    expect(NONE.folding(['ship']).landed(BEFORE, [...AFTER, epic('ship', [], ['ship/one'])]).isFolded('ship')).toBe(true)
  })
})

// Card 1a0d457442ba: a node chosen in a pane the Story UI follows shows, with every lane above it unfolded.
describe('a node of the story map chosen in another pane', () => {
  const MAP = [epic('top', [epic('top/fill', [], ['top/fill/one'])]), epic('ship', [], ['ship/one'])]

  it('should unfold every lane above it', () => {
    const shown = NONE.folding(['top', 'top/fill']).showing(MAP, ['top/fill/one'])
    expect([shown.isFolded('top'), shown.isFolded('top/fill')]).toEqual([false, false])
  })

  it('should leave every other lane as it was', () => {
    expect(NONE.folding(['ship']).showing(MAP, ['top/fill/one']).isFolded('ship')).toBe(true)
  })

  it('should leave a lane chosen itself folded, as only the lanes above it hide it', () => {
    expect(NONE.folding(['top/fill']).showing(MAP, ['top/fill']).isFolded('top/fill')).toBe(true)
  })

  it('should change nothing when no lane above it is folded', () => {
    const opened = NONE.folding(['ship'])
    expect(opened.showing(MAP, ['top/fill/one'])).toBe(opened)
  })
})

// A story map of one lane holding a story, and one increment, each with the id the graph holds it at; the session's
// pages' cards and folds as its read answers them.
const KEPT_MAP = (pages: StoryMapData['pages_open_nodes'] = []): StoryMapData => ({
  read_path: 'story-map', type: 'StoryMap', file: 'map.md', pages_open_nodes: pages,
  epics: [{ ...epic('top', [], ['top/browse']), node_id: 'stories:Epic:top', stories: [{ read_path: 'top/browse', type: 'Story', node_id: 'stories:Story:browse' } as StoryData] }],
  increments: [{ read_path: 'increments/built', type: 'Increment', node_id: 'stories:Increment:built' } as IncrementData],
}) as unknown as StoryMapData
const PAGES = (cards: string[], lanes: string[], lanesClosedEntries: string[] = [], named = ['story-ui', 'story-ui-lanes']): StoryMapData['pages_open_nodes'] => [
  { page: named[0], open_nodes: [], open_node_ids: cards, closed_nodes: [], closed_node_ids: [], open_entries: [], closed_entries: [] },
  { page: named[1], open_nodes: [], open_node_ids: [], closed_nodes: [], closed_node_ids: lanes, open_entries: [], closed_entries: lanesClosedEntries },
]
const PAUSE = 5
const paused = () => new Promise(resolve => setTimeout(resolve, PAUSE * 4))

// A session that keeps what it is sent, the entries that are no node only when some are sent.
function session() {
  const sent: unknown[][] = []
  return { sent, graphNodesShown: async (page: string, opened: string[], closed: string[], openedEntries?: string[], closedEntries?: string[]) =>
    void sent.push(openedEntries || closedEntries ? [page, opened, closed, openedEntries, closedEntries] : [page, opened, closed]) }
}

// The folds an earlier Story UI left in the browser, for map.md alone, and the files whose folds were removed.
function leftInBrowser(folded: string[] | null, unassignedFolded = false) {
  const left = { removedOf: [] as string[], read: (file: string) => (file === 'map.md' && folded ? { folded: new Set(folded), unassignedFolded } : null), removed: (file: string) => void left.removedOf.push(file) }
  return left
}

describe('the cards and folds of a story map kept by the session', () => {
  it('should take the cards open and the lanes folded from the map\'s read, by the ids the graph holds them at', () => {
    const taken = new MapOpenedKept(session, () => {}, PAUSE).taken(KEPT_MAP(PAGES(['stories:Story:browse'], ['stories:Epic:top', 'stories:Increment:built'])), NONE, leftInBrowser(null))!
    expect([[...taken.opened], [...taken.folded].sort()]).toEqual([['top/browse'], ['increments/built', 'top']])
  })

  it('should take them from the first read alone, the page holding them after', () => {
    const kept = new MapOpenedKept(session, () => {}, PAUSE)
    kept.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))
    expect(kept.taken(KEPT_MAP(PAGES(['stories:Story:browse'], [])), NONE, leftInBrowser(null))).toBeNull()
  })

  it('should take nothing from a map read that names no page, so nothing is sent', async () => {
    const kept = session()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE)
    opened.sent(KEPT_MAP(), NONE, NONE.folding(['top']))
    await paused()
    expect([opened.taken(KEPT_MAP(), NONE, leftInBrowser(null)), kept.sent]).toEqual([null, []])
  })

  it('should send a card opened and a lane folded once the person pauses, each on its own page', async () => {
    const kept = session()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE)
    const taken = opened.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))!
    opened.sent(KEPT_MAP(), taken, taken.opening(['top/browse']).folding(['top']))
    await paused()
    expect(kept.sent.sort()).toEqual([['story-ui', ['stories:Story:browse'], []], ['story-ui-lanes', [], ['stories:Epic:top']]])
  })

  it('should send a lane unfolded as opened on the lanes\' page', async () => {
    const kept = session()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE)
    const taken = opened.taken(KEPT_MAP(PAGES([], ['stories:Epic:top'])), NONE, leftInBrowser(null))!
    opened.sent(KEPT_MAP(), taken, taken.unfolding(['top']))
    await paused()
    expect(kept.sent).toEqual([['story-ui-lanes', ['stories:Epic:top'], []]])
  })
})

// Card cb64efdd777e, the judge's fold faults: the band of stories no increment delivers, which is no node, and a map read
// by its file are kept by the session too, and survive a reload, another browser and a restart.
describe('the Unassigned band folded on a story map kept by the session', () => {
  it('should take it folded from the map\'s read, as an entry of the lanes\' page that is no node', () => {
    const taken = new MapOpenedKept(session, () => {}, PAUSE).taken(KEPT_MAP(PAGES([], [], ['unassigned'])), NONE, leftInBrowser(null))!
    expect(taken.isUnassignedFolded).toBe(true)
  })

  it('should send it folded on the lanes\' page once the person pauses', async () => {
    const kept = session()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE)
    const taken = opened.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))!
    opened.sent(KEPT_MAP(), taken, taken.foldingOnly(taken.folded, true))
    await paused()
    expect(kept.sent).toEqual([['story-ui-lanes', [], [], [], ['unassigned']]])
  })
})

describe('the cards and folds of a map read by its file', () => {
  const FILE_PAGES = ['story-ui--map-md', 'story-ui-lanes--map-md']

  it('should be sent on the pages the session named for its file', async () => {
    const kept = session()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE)
    const taken = opened.taken(KEPT_MAP(PAGES([], [], [], FILE_PAGES)), NONE, leftInBrowser(null))!
    opened.sent(KEPT_MAP(), taken, taken.opening(['top/browse']).folding(['top']))
    await paused()
    expect(kept.sent.sort()).toEqual([['story-ui--map-md', ['stories:Story:browse'], []], ['story-ui-lanes--map-md', [], ['stories:Epic:top']]])
  })
})

describe('the folds an earlier Story UI left in the browser', () => {
  it('should be shown and sent to the session at once on the first read the session holds nothing for', async () => {
    const kept = session()
    const taken = new MapOpenedKept(() => kept, () => {}, PAUSE).taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(['top'], true))!
    await Promise.resolve()
    expect([[...taken.folded], taken.isUnassignedFolded, kept.sent]).toEqual([['top'], true, [['story-ui-lanes', [], ['stories:Epic:top'], [], ['unassigned']]]])
  })

  it('should be removed from the browser once the session kept them, for the file read alone', async () => {
    const left = leftInBrowser(['top'])
    new MapOpenedKept(session, () => {}, PAUSE).taken(KEPT_MAP(PAGES([], [])), NONE, left)
    await paused()
    expect(left.removedOf).toEqual(['map.md'])
  })

  it('should stay in the browser when the session refused them', async () => {
    const left = leftInBrowser(['top'])
    const refusing = { graphNodesShown: async () => { throw new Error('away') } }
    new MapOpenedKept(() => refusing, () => {}, PAUSE).taken(KEPT_MAP(PAGES([], [])), NONE, left)
    await paused()
    expect(left.removedOf).toEqual([])
  })

  // Card cb64efdd777e, the second judging's fault A: a copy left in the browser once the session answered for its map
  // would come back the day the person undid every fold the session held.
  it('should not be carried when the session holds the page\'s folds already, and be removed from the browser', () => {
    const left = leftInBrowser(['top'])
    const taken = new MapOpenedKept(session, () => {}, PAUSE).taken(KEPT_MAP(PAGES([], ['stories:Increment:built'])), NONE, left)!
    expect([[...taken.folded], left.removedOf]).toEqual([['increments/built'], ['map.md']])
  })

  it('should be removed from the browser when the session holds nothing and the browser held nothing to carry', () => {
    const left = leftInBrowser(null)
    new MapOpenedKept(session, () => {}, PAUSE).taken(KEPT_MAP(PAGES([], [])), NONE, left)
    expect(left.removedOf).toEqual(['map.md'])
  })
})

// Card 1a0d457442ba: while the Story UI and another pane are synced, a node opened or closed in one is opened or closed
// in the other, both ways: a story or scenario by its card, an epic or sub-epic by its lane, folded as closed.
describe('the cards and folds of a story map shared with the panes synced with it', () => {
  // What shares the map's opens and closes with the panes, keeping each change handed to it and the follower it is given.
  const sharing = () => {
    const shared: [string[], string[]][] = []
    let follower: (opened: string[], closed: string[]) => void = () => {}
    return { shared, follow: (opened: string[], closed: string[]) => follower(opened, closed), shareOpened: (opened: string[], closed: string[]) => void shared.push([opened, closed]), onOpened: (given: typeof follower) => ((follower = given), () => {}) }
  }

  it('should hand on a story card opened and an epic lane folded, as nodes opened and closed', async () => {
    const panes = sharing()
    const opened = new MapOpenedKept(session, () => {}, PAUSE, panes, PAUSE)
    const taken = opened.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))!
    opened.sent(KEPT_MAP(), taken, taken.opening(['top/browse']).folding(['top']))
    await paused()
    expect(panes.shared).toEqual(expect.arrayContaining([[['stories:Story:browse'], []], [[], ['stories:Epic:top']]]))
    expect(panes.shared).toHaveLength(2)
  })

  it('should hand on neither an epic card opened nor an increment folded, which are no node opened or closed', async () => {
    const panes = sharing()
    const opened = new MapOpenedKept(session, () => {}, PAUSE, panes, PAUSE)
    const taken = opened.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))!
    opened.sent(KEPT_MAP(), taken, taken.opening(['top']).folding(['increments/built']))
    await paused()
    expect(panes.shared).toEqual([])
  })

  it('should open the card of a story and fold the lane of an epic another pane opened and closed', () => {
    const opened = new MapOpenedKept(session, () => {}, PAUSE, sharing())
    const taken = opened.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))!
    const followed = opened.followed(KEPT_MAP(), ['stories:Story:browse'], ['stories:Epic:top'])!(taken)
    expect([followed.isOpen('top/browse'), followed.isFolded('top'), followed.isOpen('top')]).toEqual([true, true, false])
  })

  it('should send on to neither the session nor the panes what it followed', async () => {
    const kept = session()
    const panes = sharing()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE, panes)
    const taken = opened.taken(KEPT_MAP(PAGES([], [])), NONE, leftInBrowser(null))!
    const followed = opened.followed(KEPT_MAP(), ['stories:Story:browse'], ['stories:Epic:top'])!(taken)
    opened.sent(KEPT_MAP(), taken, followed)
    await paused()
    expect([kept.sent, panes.shared]).toEqual([[], []])
  })

  // The lead, card 1fdf43015170: a story the Knowledge Graph opens also unfolds the Story UI lane that hides it.
  it('should unfold the lanes that hide a story another pane opened, handing nothing back', async () => {
    const kept = session()
    const panes = sharing()
    const opened = new MapOpenedKept(() => kept, () => {}, PAUSE, panes)
    const taken = opened.taken(KEPT_MAP(PAGES([], ['stories:Epic:top'])), NONE, leftInBrowser(null))!
    const followed = opened.followed(KEPT_MAP(), ['stories:Story:browse'], [])!(taken)
    opened.sent(KEPT_MAP(), taken, followed)
    await paused()
    expect([followed.isOpen('top/browse'), followed.isFolded('top'), kept.sent, panes.shared]).toEqual([true, false, [], []])
  })

  it('should show on the page what another pane opened and closed', async () => {
    const panes = sharing()
    const map = { file: 'map.md', shown: KEPT_MAP(PAGES([], [])), openNodesSent: session }
    const { result } = renderHook(() => useMapOpened(map, [], () => {}, leftInBrowser(null), PAUSE, panes))
    await act(paused)
    act(() => panes.follow(['stories:Story:browse'], []))
    expect(result.current.opened.isOpen('top/browse')).toBe(true)
  })
})

describe('the cards open on the map of a file the page shows', () => {
  const mapOf = (file: string, shown = KEPT_MAP()) => ({ file, shown, openNodesSent: session })

  it('should open no card of the file left when the page turns to another file', () => {
    const { result, rerender } = renderHook(({ map }) => useMapOpened(map, [], () => {}, leftInBrowser(null), PAUSE), { initialProps: { map: mapOf('a.md') } })
    act(() => result.current.change(was => was.opening(['top/browse'])))
    rerender({ map: mapOf('b.md') })
    expect(result.current.opened.isOpen('top/browse')).toBe(false)
  })

  it('should show the cards and folds the map\'s read answered, sending none of them back', async () => {
    const kept = session()
    const map = { file: 'map.md', shown: KEPT_MAP(PAGES(['stories:Story:browse'], ['stories:Epic:top'])), openNodesSent: () => kept }
    const { result } = renderHook(() => useMapOpened(map, [], () => {}, leftInBrowser(null), PAUSE))
    await act(paused)
    expect([result.current.opened.isOpen('top/browse'), result.current.opened.isFolded('top'), kept.sent]).toEqual([true, true, []])
  })
})
