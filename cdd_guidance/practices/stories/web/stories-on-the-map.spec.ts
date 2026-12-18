// The Stories practice's hand-written sub-type (stories-on-the-map.ts): what it decides on the Story Map's own answer that
// no generated part can. Run by the Story UI's vitest (cdd_guidance/practices/stories/client/story_editor: npx vitest run).
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import { addedAfter, epicsWithin, foldedForFocus, headedBy, holderOf, movedBefore, movedInOrder, renamed, unfoldedWithIncrement } from './stories-on-the-map'

const epic = (read_path: string, epics: EpicData[] = [], stories: string[] = []): EpicData =>
  ({ read_path, epics, stories: stories.map(story => ({ read_path: story }) as StoryData) }) as EpicData

// A top epic with two sub-epics, the first holding a sub-epic of its own.
const NESTED = epic('top/fill/pick')
const FILL = epic('top/fill', [NESTED])
const PAY = epic('top/pay')
const TOP = epic('top', [FILL, PAY])
// The same, with stories of its own, drawn in a lane of its own ahead of its sub-epics.
const TOP_WITH_STORIES = epic('top', [FILL, PAY], ['top/browse'])

describe('a lane of the story map', () => {
  it('should be held by the epic it sits under, at any depth', () => {
    expect([holderOf(TOP, FILL), holderOf(TOP, NESTED), holderOf(TOP, TOP)].map(each => each.read_path)).toEqual(['top', 'top/fill', 'top'])
  })

  it('should list every epic nested under an epic, at any depth', () => {
    expect(epicsWithin(TOP).map(each => each.read_path)).toEqual(['top/fill', 'top/fill/pick', 'top/pay'])
  })

  it("should head its holder's row when it is the top epic's own lane or the first sub-epic of an epic with no lane of its own", () => {
    expect([headedBy(TOP, TOP), headedBy(TOP, FILL), headedBy(TOP, NESTED)].map(each => each?.read_path)).toEqual(['top', 'top', 'top/fill'])
  })

  it('should head no row when it follows another lane', () => {
    expect([headedBy(TOP, PAY), headedBy(TOP_WITH_STORIES, FILL)]).toEqual([undefined, undefined])
  })

  it('should take a sub-epic added after it under its holder, before the lane after it', () => {
    expect([addedAfter(TOP, FILL), addedAfter(TOP, PAY)]).toEqual([{ parent: 'top', kind: 'epic', before: 'top/pay' }, { parent: 'top', kind: 'epic', before: undefined }])
  })
})

// A map of one epic holding three stories, and no increments.
const MAP = { epics: [{ ...epic('top', [], ['top/a', 'top/b', 'top/c']), name: 'Top' }], increments: [] } as unknown as StoryMapData
const AS_SAVED = (path: string) => path
const storiesOf = (map: StoryMapData) => map.epics[0]!.stories.map(story => story.read_path)

describe('an edit drawn on the story map at once', () => {
  it('should draw a rename on the node at its path', () => {
    expect(renamed('top', 'Sell Books')(MAP, AS_SAVED).epics[0]!.name).toBe('Sell Books')
  })

  it('should draw a move before another node in that node\'s list', () => {
    expect(storiesOf(movedBefore('top/c', 'top/a')(MAP, AS_SAVED))).toEqual(['top/c', 'top/a', 'top/b'])
  })
})

describe('an order a drag gives siblings', () => {
  it('should name the node moved and the one now after it', () => {
    expect([movedInOrder(['a', 'b', 'c'], ['c', 'a', 'b']), movedInOrder(['a', 'b', 'c'], ['b', 'c', 'a'])]).toEqual([{ moved: 'c', before: 'a' }, { moved: 'a', before: undefined }])
  })

  it('should name no node for an order that moves none', () => {
    expect(movedInOrder(['a', 'b'], ['a', 'b'])).toBeUndefined()
  })
})

describe('an increment folded and focused on the map', () => {
  // A map whose increment delivers only the story of the nested sub-epic, beside an epic it delivers nothing of.
  const PICKING = epic('top/fill/pick', [], ['top/fill/pick/choose'])
  const MAP = [epic('top', [epic('top/fill', [PICKING]), PAY]), epic('ship', [epic('ship/pack', [], ['ship/pack/box'])])]
  const delivered = (story: StoryData) => story.read_path === 'top/fill/pick/choose'

  it('should unfold, with it, each epic holding a story it delivers and each lane under it that holds one', () => {
    expect(unfoldedWithIncrement(MAP, delivered)).toEqual(['top', 'top/fill/pick'])
  })

  it('should fold, when focused, the other increments, each epic holding none of its stories, and each empty lane of the epics that do', () => {
    expect(foldedForFocus(MAP, ['unassigned', 'later'], delivered)).toEqual(['unassigned', 'later', 'top/fill', 'top/pay', 'ship', 'ship/pack'])
  })
})
