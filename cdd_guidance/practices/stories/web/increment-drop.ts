// A story dropped on an increment, kept by hand in the Stories sub-type (layer 5, logic-is-sub-typed-once): which story
// card is dragged, which increment it is held over, and the story a drop on an increment's name bar or card band names.
// Only stories land on an increment; an epic or sub-epic dragged over one lands where its lane showed, so the grid's
// drop surface commits it. What a drop sends (deliver, stop delivering) is the page's edit of the map.
import type React from 'react'
import { useRef, useState } from 'react'
import type { DraggedNode } from '@cdd/harness/graph/sibling-drag'
import type { StoryData } from '@practices/stories/web/generated/model/story'

// A story card's drag handlers, as the base's siblingDragHandlers makes them.
interface CardDrag {
  onDragStart: (drag: React.DragEvent<Element>) => void
  onDragEnd: () => void
}

// The place a story is held over on the band of stories no increment delivers, Unassigned, among the increments' paths.
export const UNASSIGNED_BAND = 'unassigned'

export interface IncrementDrop {
  // The increment a story is held over, its name bar and card band lit as one place; null when none.
  over: string | null
  // A story card's drag handlers, which also say the story dragged and let go of the increment held over at its end.
  cardDragged: <Drag extends CardDrag>(storyId: string, drag: Drag) => Drag
  // An increment's drop handlers: a story dropped on it is handed to take.
  takes: (incrementId: string, take: (story: StoryData) => void) => {
    onDragEnter: () => void
    onDragOver: (drag: React.DragEvent) => void
    onDrop: (drag: React.DragEvent) => void
  }
}

// letGo hands the drag back from the grid's sibling drop surface, so a story taken by an increment is not also moved
// among its siblings; storyNamed finds a story the page draws by its path.
export function useIncrementDrop(
  dragged: DraggedNode<string>,
  letGo: () => void,
  storyNamed: (path: string) => StoryData | undefined,
): IncrementDrop {
  const storyDragged = useRef<string | null>(null)
  const [over, setOver] = useState<string | null>(null)
  const isOtherDrag = () => dragged.kind.current !== null && dragged.kind.current !== 'story'
  const droppedStory = (drop: React.DragEvent<Element>): StoryData | undefined => {
    const path = storyDragged.current ?? drop.dataTransfer?.getData('text/plain') ?? null
    storyDragged.current = null
    letGo()
    return path ? storyNamed(path) : undefined
  }
  return {
    over,
    cardDragged: (storyId, drag) => ({
      ...drag,
      onDragStart: (start: React.DragEvent<Element>) => {
        storyDragged.current = storyId
        drag.onDragStart(start)
      },
      onDragEnd: () => {
        setOver(null)
        drag.onDragEnd()
      },
    }),
    takes: (incrementId, take) => ({
      onDragEnter: () => { if (!isOtherDrag()) setOver(incrementId) },
      onDragOver: (drag: React.DragEvent) => drag.preventDefault(),
      onDrop: (drop: React.DragEvent) => {
        if (isOtherDrag()) return
        drop.preventDefault()
        setOver(null)
        const story = droppedStory(drop)
        if (story) take(story)
      },
    }),
  }
}
