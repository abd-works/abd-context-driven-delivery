// The Story UI's grid of the story map (column-layout.ts, hierarchy-grid.tsx): which row each part of the map is drawn in,
// and the cell a story card takes in its column. Run by the Story UI's vitest
// (panel/apps/story_ui: npx vitest run ../../../cdd_guidance/practices/stories/web).
import { render } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import type { EpicData } from '@practices/stories/web/generated/model/epic'

import { hierarchyRows, type ColumnLayout } from './column-layout'
import { storyColumns } from './hierarchy-grid'

const laidOut = (subEpicRows: number, subEpicRow: [string, number][] = []): ColumnLayout =>
  ({ epicCols: new Map(), subEpicCols: new Map(), storyCol: new Map(), totalCols: 1, subEpicRows, subEpicRow: new Map(subEpicRow) })

describe('the rows of the story map', () => {
  describe('with no sub-epic nested under another', () => {
    it('should draw the epics, the sub-epics and then the story cards in the map view', () => {
      const rows = hierarchyRows(laidOut(1), false)
      expect([rows.epics, rows.subEpics, rows.spine]).toEqual([1, 2, 3])
    })

    it('should draw the Unassigned name bar over its cards, then each increment\'s name bar over its cards, in the increments view', () => {
      const rows = hierarchyRows(laidOut(1), true)
      expect([rows.unassignedLabel, rows.spine, rows.incrementLabel(0), rows.incrementCards(0), rows.incrementLabel(1), rows.addIncrement(2)]).toEqual([3, 4, 5, 6, 7, 9])
    })
  })

  describe('with a sub-epic nested under another', () => {
    it('should draw the nested sub-epic in the row under its holder and move every row below down by one', () => {
      const rows = hierarchyRows(laidOut(2, [['outer', 1], ['inner', 2]]), true)
      const sub = (read_path: string) => ({ read_path }) as EpicData
      expect([rows.subEpicOf(sub('outer')), rows.subEpicOf(sub('inner')), rows.nestedRows, rows.spine, rows.incrementLabel(0)]).toEqual([2, 3, 1, 5, 6])
    })
  })
})

describe('the story cards\' columns', () => {
  const columns = (hugTitles: boolean, widths: [string, number][] = []) =>
    storyColumns({ storyCol: new Map([['a', 2], ['b', 3]]), widths: new Map(widths), hugTitles, setWidth: () => {} })

  it('should draw a story\'s card in its column, cut off once its column was sized', () => {
    const { container } = render(<div>{columns(false, [['a', 120]]).cell({ read_path: 'a', name: 'Add one book' }, 'spine', 3, 'card')}</div>)
    const cell = container.querySelector('.story-cell') as HTMLElement
    expect([cell.dataset.rowType, cell.style.gridRow, cell.style.gridColumn, cell.classList.contains('clipped')]).toEqual(['spine', '3', '2', true])
  })

  it('should keep the width of each hidden story whose column was not sized, and none while titles are hugged', () => {
    const stories = [{ read_path: 'a' }, { read_path: 'b' }]
    expect([columns(false, [['a', 120]]).keptWidths(stories, 5).length, columns(true).keptWidths(stories, 5).length]).toEqual([1, 0])
  })
})
