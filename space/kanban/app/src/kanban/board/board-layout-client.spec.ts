import { beforeEach, describe, expect, it } from 'vitest'

import { BoardStore } from '../shared/board-store'
import { BoardLayoutClient } from './board-layout-client'

let store: BoardStore
let layout: BoardLayoutClient

beforeEach(() => {
  store = new BoardStore()
  layout = new BoardLayoutClient(store)
})

describe('Collapse Columns And Lanes', () => {
  it('should start with every column and lane expanded', () => {
    expect([store.state.closedColumns, store.state.closedLanes]).toEqual([[], []])
  })

  it('should collapse each column on its own, and expand it again', () => {
    layout.toggleColumn('Backlog')
    layout.toggleColumn('Discovery')
    layout.toggleColumn('Backlog')
    expect(store.state.closedColumns).toEqual(['Discovery'])
  })

  it('should collapse a lane and leave the columns as they are', () => {
    layout.toggleLane('Lead')
    expect([store.state.closedColumns, store.state.closedLanes]).toEqual([[], ['Lead']])
  })
})
