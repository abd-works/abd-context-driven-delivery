// The Stories practice's hand-written sub-type (stories-on-the-map.ts): what it decides on the Story Map's own answer that
// no generated part can. Run by the Story UI's vitest (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web).
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { IncrementData } from '@practices/stories/web/generated/model/increment'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import type { ScenarioData } from '@practices/stories/web/generated/model/scenario'
import type { StepData } from '@practices/stories/web/generated/model/step'

import { addedAfter, childKindOf, epicsWithin, newStep, scenariosShownAmong, shownAdding, foldedForFocus, headedBy, holderOf, isOtherKeyword, MAP_NODES, newStoryIn, stepsInOrder, isEpicsOwnLane, storiesOpenedWith, storyAfter, unassignedIn, unfoldedWithIncrement } from './stories-on-the-map'

const epic = (read_path: string, epics: EpicData[] = [], stories: string[] = []): EpicData =>
  ({ read_path, type: 'Epic', epics, stories: stories.map(story => ({ read_path: story, type: 'Story' }) as StoryData) }) as EpicData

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
const MAP = { type: 'StoryMap', epics: [{ ...epic('top', [], ['top/a', 'top/b', 'top/c']), name: 'Top' }], increments: [] } as unknown as StoryMapData
const AS_SAVED = (path: string) => path
const storiesOf = (map: StoryMapData) => map.epics[0]!.stories.map(story => story.read_path)

describe('an edit drawn on the story map at once', () => {
  it('should draw a rename on the node at its path', () => {
    expect(MAP_NODES.renamed('top', 'Sell Books')(MAP, AS_SAVED).epics[0]!.name).toBe('Sell Books')
  })

  it('should draw a move before another node in that node\'s list', () => {
    expect(storiesOf(MAP_NODES.movedBeside('top/c', 'top/a', 'before')(MAP, AS_SAVED))).toEqual(['top/c', 'top/a', 'top/b'])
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

describe('a lane opened', () => {
  it('should open only the epic\'s own stories in its own lane, and every story it holds at any depth in any other', () => {
    const fill = epic('top/fill', [epic('top/fill/pick', [], ['top/fill/pick/one'])], ['top/fill/two'])
    expect([storiesOpenedWith(fill, true), storiesOpenedWith(fill, false)].map(stories => stories.map(each => each.read_path).sort())).toEqual([['top/fill/two'], ['top/fill/pick/one', 'top/fill/two']])
  })
})

describe('a story added beside another in its row', () => {
  const row = epic('top/fill', [], ['top/fill/a', 'top/fill/b'])

  it('should go ahead of the story after it, and last after the last', () => {
    expect([storyAfter(row, { file: '', read_path: 'top/fill/a' })?.read_path, storyAfter(row, { file: '', read_path: 'top/fill/b' })]).toEqual(['top/fill/b', undefined])
  })

  it('should be a story of the row, delivered by the increment whose lane it was added in', () => {
    expect(newStoryIn(row, { file: '', read_path: 'top/fill/b' }, { file: '', read_path: 'in-1' })).toEqual({ parent: 'top/fill', kind: 'story', before: 'top/fill/b', increment: 'in-1' })
  })
})

describe('a step\'s keyword picked', () => {
  it('should be sent only when it is another than the step\'s, whatever its case', () => {
    const step = { keyword: 'Given' } as StepData
    expect([isOtherKeyword(step, 'given'), isOtherKeyword(step, 'When')]).toEqual([false, true])
  })
})

describe('the steps of a scenario as their lines are dragged', () => {
  it('should reorder a step among its scenario\'s steps, and an And line among its own step\'s', () => {
    const and = { read_path: 's/1/and', ands: [] } as unknown as StepData
    const first = { read_path: 's/1', ands: [and] } as unknown as StepData
    const second = { read_path: 's/2', ands: [] } as unknown as StepData
    const [one, two] = stepsInOrder({ steps: [first, second] } as unknown as ScenarioData)
    expect([one!.among, one!.chained, one!.ands[0]!.among, one!.ands[0]!.chained, two!.ands]).toEqual([[first, second], false, [and], true, []])
  })
})

describe('the stories the Unassigned band shows', () => {
  it('should hold a story no increment delivers and leave out one an increment delivers', () => {
    const increments = [{ read_path: 'inc', stories: [{ file: 'map.md', read_path: 'top/one' }] } as unknown as IncrementData]
    const unassigned = unassignedIn(increments)
    expect([unassigned({ read_path: 'top/one' } as StoryData), unassigned({ read_path: 'top/two' } as StoryData)]).toEqual([false, true])
  })
})

describe('the lane of a top epic\'s own stories', () => {
  it('should be the top epic itself, not one of the sub-epics under it', () => {
    expect([isEpicsOwnLane(FILL, FILL), isEpicsOwnLane(FILL, NESTED)]).toEqual([true, false])
  })
})

// Card cb64efdd777e item 6: the Story UI's framing page decided this by testing the word 'Scenario' itself.
describe('the node types the stages chosen in the guidance panel show', () => {
  it('should show scenarios when none are told, as on a page opened on its own', () => {
    expect(scenariosShownAmong([])).toBe(true)
  })

  it('should show no scenarios when the types told hold no scenario kind, as with Discovery alone', () => {
    expect(scenariosShownAmong(['Epic', 'Story', 'SubEpic'])).toBe(false)
  })

  it('should show scenarios when the types told hold a type of the scenario kind', () => {
    expect(scenariosShownAmong(['Epic', 'Scenario', 'Story'])).toBe(true)
  })
})

describe('a node being added, as its parent\'s generated kind declares the child it adds', () => {
  it('should be the Epic child an epic adds, which a person calls a Sub-epic', () => {
    const added = shownAdding({ parent: 'top', kind: 'epic', name: 'Pay', read_path: 'top/pay' }, 'map.md', 'SubEpic')
    expect([added.type, added.type_label]).toEqual(['Epic', 'Sub-epic'])
  })

  it('should be the map\'s own Epic child at the map\'s top', () => {
    expect(shownAdding({ parent: null, kind: 'epic', name: 'Top', read_path: 'top' }, 'map.md', 'StoryMap').type_label).toBe('Epic')
  })

  it('should open a step with the keyword its add names, as Python writes it, held where a Given is', () => {
    const added = shownAdding({ parent: 'scenario', kind: 'step', keyword: 'And', name: 'it shows', read_path: 'scenario/new' }, 'map.md', 'Scenario')
    expect([added.keyword, added.type]).toEqual(['And', 'Given'])
  })

  it('should be refused when the parent\'s kind adds no such child, as a story adds no increment', () => {
    expect(() => childKindOf({ parent: 'story', kind: 'increment' }, 'Story')).toThrow('A Story adds no increment.')
  })

  it('should add a new step with the first keyword the scenario\'s kind adds when none is named', () => {
    expect(newStep({ read_path: 'scenario' } as ScenarioData)).toEqual({ parent: 'scenario', kind: 'step', keyword: 'Given' })
  })
})
