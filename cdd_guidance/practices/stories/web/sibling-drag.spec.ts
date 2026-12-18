// The base's reordering of a node among its siblings by dragging it (@cdd/harness/graph/sibling-drag, written from
// harness/installation/templates/typescript/harness/graph/sibling-drag.ts), as the Story UI's lanes and cards use it.
// Kept here, where the Story UI's vitest runs it (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web),
// since the template folder holds no examples.
import type React from 'react'
import { describe, expect, it } from 'vitest'

import { dropCommitted, insertedBefore, movedInList, siblingDragHandlers, type DragPlaces, type DraggedNode, type DropEdge, type DropEdgeShown } from '@cdd/harness/graph/sibling-drag'

const dragEvent = () => ({ preventDefault: () => {}, target: null, dataTransfer: { dropEffect: '', setData: () => {} } }) as unknown as React.DragEvent<Element>

const dragged = (): DraggedNode => ({ id: { current: null }, kind: { current: null }, landsOnTarget: { current: false } })

const shownEdges = () => {
  const said: string[] = []
  const shown: DropEdgeShown = {
    dropEdgeRef: { current: null },
    start: (kind, id) => said.push(`start ${kind} ${id}`),
    end: () => said.push('end'),
    setEdge: (listKey, beforeId) => { shown.dropEdgeRef.current = { listKey, beforeId }; said.push(`edge ${listKey} ${beforeId}`) },
    clearEdge: () => { shown.dropEdgeRef.current = null; said.push('no edge') },
  }
  return { shown, said }
}

const places: DragPlaces = { beforeIdAt: (_e, _ids, target) => target, startedOnControl: () => false, hideNativeImage: () => {}, overDropInside: () => false }

describe('the order a drop gives siblings', () => {
  it('should put the node dropped before the edge it lands on, and last on no edge', () => {
    expect([insertedBefore(['a', 'b', 'c'], 'c', 'a'), insertedBefore(['a', 'b', 'c'], 'a', null), insertedBefore(['a', 'b'], 'x', 'b')]).toEqual([['c', 'a', 'b'], ['b', 'c', 'a'], ['a', 'x', 'b']])
  })

  it('should leave the order as it was for a node dropped before itself', () => {
    expect(insertedBefore(['a', 'b', 'c'], 'b', 'b')).toEqual(['a', 'b', 'c'])
  })
})

describe('a node dragged among its siblings', () => {
  const list = (kind: string, id: string) => ({ kind, id, listKey: 'lane', ids: () => ['a', 'b'] })

  it('should show the edge it would land on over a sibling of its kind', () => {
    const node = dragged(); const { shown, said } = shownEdges()
    siblingDragHandlers(node, list('story', 'a'), shown, places).onDragStart(dragEvent())
    siblingDragHandlers(node, list('story', 'b'), shown, places).onDragOver(dragEvent())
    expect(said).toEqual(['start story a', 'edge lane b'])
  })

  it('should show no edge over a node of another kind', () => {
    const node = dragged(); const { shown, said } = shownEdges()
    siblingDragHandlers(node, list('story', 'a'), shown, places).onDragStart(dragEvent())
    siblingDragHandlers(node, list('epic', 'b'), shown, places).onDragOver(dragEvent())
    expect(said).toEqual(['start story a', 'no edge'])
  })

  describe('that is released', () => {
    const released = (overTarget: boolean) => {
      const node = dragged(); const { shown } = shownEdges(); const moves: string[] = []
      siblingDragHandlers(node, list('story', 'a'), shown, places).onDragStart(dragEvent())
      if (overTarget) siblingDragHandlers(node, list('story', 'b'), shown, places).onDragOver(dragEvent())
      const surface = dropCommitted(node, shown, (kind: string, id: string, edge: DropEdge) => moves.push(`${kind} ${id} before ${edge.beforeId}`))
      surface.handlers.onDragOver(dragEvent())
      surface.handlers.onDragEnd()
      return moves
    }

    it('should move it once to the edge it was last over', () => {
      expect(released(true)).toEqual(['story a before b'])
    })

    it('should move nothing when it was over no place it may land', () => {
      expect(released(false)).toEqual([])
    })
  })
})

describe('a list of siblings drawn while a node is dragged (movedInList)', () => {
  const lane = { listKey: 'lane', kind: 'card' }
  const dragging = (originListKey: string, dropEdge: DropEdge | null) => ({ dragState: { kind: 'card', id: 'b', originListKey }, dropEdge })

  it('should show the node dragged where it would land in the list the edge names', () => {
    expect(movedInList(['a', 'b', 'c'], lane, dragging('lane', { listKey: 'lane', beforeId: 'a' }))).toEqual(['b', 'a', 'c'])
  })

  it('should leave the list as it is while the edge is the node\'s own place', () => {
    expect(movedInList(['a', 'b', 'c'], lane, dragging('lane', { listKey: 'lane', beforeId: 'b' }))).toEqual(['a', 'b', 'c'])
  })

  it('should take the node out of the list it left while it would land in another', () => {
    expect(movedInList(['a', 'b', 'c'], lane, dragging('lane', { listKey: 'other', beforeId: null }))).toEqual(['a', 'c'])
  })

  it('should put a node dragged in from another list where it would land', () => {
    expect(movedInList(['a', 'c'], lane, dragging('other', { listKey: 'lane', beforeId: null }))).toEqual(['a', 'c', 'b'])
  })

  it('should leave a list of another kind as it is', () => {
    expect(movedInList(['a', 'b'], { listKey: 'lane', kind: 'lane' }, dragging('lane', { listKey: 'lane', beforeId: 'a' }))).toEqual(['a', 'b'])
  })
})
