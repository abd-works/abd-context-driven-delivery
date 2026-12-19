// The node of the story map chosen (map-chosen.ts, the Stories sub-type): a node a person presses in the Story UI is
// handed to the pane by the id the graph holds it at, and a node the windows the pane follows chose is chosen here by its
// path, with every lane above it unfolded (card 1a0d457442ba). Run by the Story UI's vitest
// (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web).
import { act, renderHook } from '@testing-library/react'
import type { ReactNode } from 'react'
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'
import type { StoryData } from '@practices/stories/web/generated/model/story'
import type { StoryMapData } from '@practices/stories/web/generated/model/story-map'

import { useMapChosen } from './map-chosen'
import type { FramedNode } from './map-framed'
import { MapOpened } from './map-opened'
import { PageFramingContext, type PageFraming } from './story-map-shown'

const STORY = { read_path: 'top/fill/one', practice: 'stories', path: 'top/fill/one', type: 'Story', name: 'Add one book', node_id: 'stories:Story:one' } as StoryData
const FILL = { read_path: 'top/fill', type: 'SubEpic', name: 'Fill Cart', node_id: 'stories:SubEpic:fill', epics: [], stories: [STORY] } as unknown as EpicData
const TOP = { read_path: 'top', type: 'Epic', name: 'Sell Books', node_id: 'stories:Epic:top', epics: [FILL], stories: [] } as unknown as EpicData
const MAP = { read_path: 'story-map', type: 'StoryMap', file: 'map.md', epics: [TOP], increments: [] } as unknown as StoryMapData

// The guidance page framing the Story UI: what the Story UI handed up, and the nodes the pane hands down.
class Frame implements PageFraming {
  chosen: readonly string[] = []
  handedUp: FramedNode[][] = []
  private readonly listeners = new Set<() => void>()
  say(): void {}
  shareOpened(): void {}
  onOpened(): () => void {
    return () => {}
  }
  choose(nodes: FramedNode[]): void {
    this.handedUp.push(nodes)
  }
  subscribe = (listener: () => void) => {
    this.listeners.add(listener)
    return () => void this.listeners.delete(listener)
  }
  handDown(nodeIds: string[]): void {
    this.chosen = nodeIds
    for (const listener of this.listeners) listener()
  }
}

function chosenOn(frame: Frame, folded: string[] = []) {
  let opened = new MapOpened(new Set(), new Set(folded), false)
  const change = (changed: (was: MapOpened) => MapOpened) => void (opened = changed(opened))
  const wrapper = ({ children }: { children: ReactNode }) => <PageFramingContext.Provider value={frame}>{children}</PageFramingContext.Provider>
  const hook = renderHook(() => useMapChosen(MAP, MAP.epics, change), { wrapper })
  return { hook, opened: () => opened }
}

describe('a node of the story map a person presses', () => {
  // Card db4eb3ba1918: a node pressed as a rename of it lands is held by an id the graph no longer holds, and the pane
  // follows it by where it stands.
  it('should be handed to the pane by the id the graph holds it at, with its name and where it stands', () => {
    const frame = new Frame()
    chosenOn(frame).hook.result.current.choose('top/fill/one')
    expect(frame.handedUp).toEqual([[{ nodeId: 'stories:Story:one', name: 'Add one book', place: { practice: 'stories', path: 'top/fill/one' } }]])
  })

  it('should hand nothing up for a node the graph holds no id for, such as one being added', () => {
    const frame = new Frame()
    chosenOn(frame).hook.result.current.choose('top/new')
    expect(frame.handedUp).toEqual([])
  })
})

describe('a node chosen in a window the pane follows', () => {
  it('should be chosen here by its path', () => {
    const frame = new Frame()
    const { hook } = chosenOn(frame)
    act(() => frame.handDown(['stories:Story:one']))
    expect([hook.result.current.isChosen('top/fill/one'), hook.result.current.isChosen('top/fill')]).toEqual([true, false])
  })

  it('should unfold every lane above it', () => {
    const frame = new Frame()
    const { opened } = chosenOn(frame, ['top', 'top/fill'])
    act(() => frame.handDown(['stories:Story:one']))
    expect([opened().isFolded('top'), opened().isFolded('top/fill')]).toEqual([false, false])
  })

  it('should leave the lanes as they are when the map is drawn again with it chosen, so a lane folded since stays folded', () => {
    const frame = new Frame()
    frame.chosen = ['stories:Story:one']
    expect(chosenOn(frame, ['top']).opened().isFolded('top')).toBe(true)
  })
})
