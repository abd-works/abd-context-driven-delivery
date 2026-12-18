// Which cards of the story map the Story UI shows open and which lanes and increments it shows folded (map-opened.ts,
// the Stories sub-type): each by the node's path, never its name. Run by the Story UI's vitest
// (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web).
import { act, renderHook } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { StoryData } from '@practices/stories/web/generated/model/story'

import { MapOpened, foldsKeptInBrowser, useMapOpened, type FoldsKept } from './map-opened'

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

describe('the folds of a story map file kept in the browser', () => {
  const kept = (file: string) => {
    const read = foldsKeptInBrowser(file).read()
    return [[...read.folded], read.unassignedFolded]
  }

  it('should read none for a file never folded', () => {
    window.localStorage.clear()
    expect(kept('a.md')).toEqual([[], false])
  })

  it('should read the folds kept for that file alone', () => {
    window.localStorage.clear()
    foldsKeptInBrowser('a.md').keep({ folded: new Set(['top']), unassignedFolded: true })
    expect([kept('a.md'), kept('b.md')]).toEqual([[['top'], true], [[], false]])
  })

  it('should refuse folds that are not a list of node paths, naming them', () => {
    window.localStorage.clear()
    window.localStorage.setItem('story-map-folds:a.md', '{"top": 1}')
    expect(() => foldsKeptInBrowser('a.md').read()).toThrow(/not a list of node paths/)
  })
})

describe('the cards open on the map of a file the page shows', () => {
  const keptNowhere = (): FoldsKept => ({ read: () => ({ folded: new Set(), unassignedFolded: false }), keep: () => {} })

  it('should open no card of the file left when the page turns to another file', () => {
    const { result, rerender } = renderHook(({ file }) => useMapOpened(file, [], keptNowhere), { initialProps: { file: 'a.md' } })
    act(() => result.current.change(was => was.opening(['top/browse'])))
    rerender({ file: 'b.md' })
    expect(result.current.opened.isOpen('top/browse')).toBe(false)
  })
})
