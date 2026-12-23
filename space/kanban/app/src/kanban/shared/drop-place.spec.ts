import { describe, expect, it } from 'vitest'

import { placeOver } from './drop-place'

const card = { left: 100, top: 200, width: 180, height: 80 }

describe('a card dragged over another card', () => {
  it('should be placed from its top edge where the cards stand one under another', () => {
    expect(placeOver({ clientX: 190, clientY: 220 }, card, false)).toEqual({ pixels: 20, share: 0.25 })
  })
  it('should be placed from its left edge where the cards stand side by side', () => {
    expect(placeOver({ clientX: 145, clientY: 270 }, card, true)).toEqual({ pixels: 45, share: 0.25 })
  })
})
