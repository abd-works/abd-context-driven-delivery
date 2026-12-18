// Which drop on the story map moves which node where (map-drops.ts, the Stories sub-type): the lists a node is dragged
// among, whether an epic or sub-epic may land inside another, and the move a drop on an edge sends, made on the map the
// page edits. The map is faked as the moves it is asked for; each move's edits through graph.batch are specified beside
// the client (story-map-client.spec.ts, root-shown-whole.spec.tsx).
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import { EPIC_LIST_KEY, MapDrops } from '@practices/stories/web/map-drops'
import type { StoryMapClient } from '@practices/stories/web/story-map-client'
import { node, story } from './story-map-spec-support'

const epic = (path: string, epics: EpicData[] = [], stories = [] as EpicData['stories']): EpicData => ({ ...node(path, path, 'Epic'), epics, stories }) as EpicData
// Two top epics; the first holds a sub-epic with two stories and a nested sub-epic under it.
const NESTED = epic('ep-nested')
const SUB = epic('ep-sub', [NESTED], [story('st-one', 'One'), story('st-two', 'Two')])
const FIRST = epic('ep-first', [SUB])
const SECOND = epic('ep-second')
const drops = new MapDrops([FIRST, SECOND])
// A lane of a kind Python lets no epic, sub-epic or story move under (the generated NodeKind's movableUnder), as the top of
// the map is.
const TOP_OF_MAP = { ...epic('ep-top-of-map', [], [story('st-three', 'Three')]), type: 'StoryMap' } as EpicData
const dropsBesideTop = new MapDrops([FIRST, TOP_OF_MAP])

// The moves made on the map, each named by its operation and the paths it was given.
const movesMade = async (move: ((map: StoryMapClient) => Promise<StoryMapClient | null>) | undefined) => {
  const made: string[][] = []
  const paths = (nodes: { read_path: string }[]) => nodes.map(each => each.read_path).join(',')
  const map = {
    moveInto: async (dragged: { read_path: string }, siblings: { read_path: string }[], before?: { read_path: string }) => { made.push(['moveInto', dragged.read_path, paths(siblings), before?.read_path ?? '']); return null },
    moveUnder: async (dragged: { read_path: string }, holder: { read_path: string }) => { made.push(['moveUnder', dragged.read_path, holder.read_path]); return null },
    reorder: async (siblings: { read_path: string }[], order: string[]) => { made.push(['reorder', paths(siblings), order.join(',')]); return null },
  } as unknown as StoryMapClient
  await move?.(map)
  return made
}

describe('the lists a node on the story map is dragged among', () => {
  it('should drag a story among the stories of its lane', () => {
    expect(drops.storyPathsOf('ep-sub')).toEqual(['st-one', 'st-two'])
  })

  it('should drag a sub-epic among the sub-epics of the epic or sub-epic holding it', () => {
    expect(drops.subEpicPathsOf('ep-sub')).toEqual(['ep-nested'])
  })

  it('should drag a top epic among the top epics', () => {
    expect(drops.epicPaths()).toEqual(['ep-first', 'ep-second'])
  })

  it('should find a story the page draws by its path, at any depth', () => {
    expect(drops.storyAt('st-two')?.name).toBe('Two')
  })
})

describe('an epic or sub-epic dragged over another, landing inside it', () => {
  it('should let a sub-epic land inside another epic', () => {
    expect(drops.acceptsInside('ep-nested', SECOND)).toBe(true)
  })

  it('should not let an epic land inside an epic under it', () => {
    expect(drops.acceptsInside('ep-first', SUB)).toBe(false)
  })

  it('should not let a story land inside an epic', () => {
    expect(drops.acceptsInside('st-one', SECOND)).toBe(false)
  })

  it('should not let a sub-epic land inside a node Python lets no sub-epic move under', () => {
    expect(dropsBesideTop.acceptsInside('ep-nested', TOP_OF_MAP)).toBe(false)
  })
})

describe('what a drag of each kind may drop on', () => {
  it('should let only a story drop in a lane that holds no story yet', () => {
    expect([drops.landsInEmptyLane('story'), drops.landsInEmptyLane('sub-epic'), drops.landsInEmptyLane(null)]).toEqual([true, false, false])
  })

  it('should never show a story dragged over a lane as landing inside it, as an epic or sub-epic does', () => {
    expect([drops.landsInside('story'), drops.landsInside('sub-epic'), drops.landsInside(undefined)]).toEqual([false, true, true])
  })
})

describe('the move a drop on the story map sends', () => {
  it('should move a story dropped before another into its lane, before that story', async () => {
    expect(await movesMade(drops.moveOf('story', 'st-two', { listKey: 'ep-sub', beforeId: 'st-one' }))).toEqual([['moveInto', 'st-two', 'st-one,st-two', 'st-one']])
  })

  it('should move a story dropped at the end of its lane last in it', async () => {
    expect(await movesMade(drops.moveOf('story', 'st-one', { listKey: 'ep-sub', beforeId: null }))).toEqual([['moveInto', 'st-one', 'st-one,st-two', '']])
  })

  it('should send no move for a story the page does not draw', () => {
    expect(drops.moveOf('story', 'st-gone', { listKey: 'ep-sub', beforeId: null })).toBeUndefined()
  })

  it('should move an epic dropped last inside another under it', async () => {
    expect(await movesMade(drops.moveOf('sub-epic', 'ep-nested', { listKey: 'ep-second', beforeId: null }))).toEqual([['moveUnder', 'ep-nested', 'ep-second']])
  })

  it('should send no move for a story dropped into a lane Python lets no story move under', () => {
    expect(dropsBesideTop.moveOf('story', 'st-one', { listKey: 'ep-top-of-map', beforeId: 'st-three' })).toBeUndefined()
  })

  it('should send no move for a sub-epic dropped among the sub-epics of a node Python lets none move under', () => {
    expect(dropsBesideTop.moveOf('sub-epic', 'ep-sub', { listKey: 'ep-top-of-map', beforeId: null })).toBeUndefined()
  })

  it('should send no move for an epic dropped inside an epic under it', () => {
    expect(drops.moveOf('epic', 'ep-first', { listKey: 'ep-sub', beforeId: null })).toBeUndefined()
  })

  it('should move a sub-epic dropped before another among the sub-epics of that holder', async () => {
    expect(await movesMade(drops.moveOf('sub-epic', 'ep-sub', { listKey: 'ep-first', beforeId: 'ep-sub' }))).toEqual([['moveInto', 'ep-sub', 'ep-sub', '']])
  })

  it('should reorder the top epics for an epic dropped among them', async () => {
    expect(await movesMade(drops.moveOf('epic', 'ep-second', { listKey: EPIC_LIST_KEY, beforeId: 'ep-first' }))).toEqual([['reorder', 'ep-first,ep-second', 'ep-second,ep-first']])
  })
})
