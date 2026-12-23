type Pointer = { clientX: number; clientY: number }
type Box = { left: number; top: number; width: number; height: number }

// How far the pointer is into a card from the edge its earlier neighbour stands at, in pixels and as a share of the
// card: its left edge where cards stand side by side, else its top edge.
export function placeOver(pointer: Pointer, card: Box, isSideBySide: boolean): { pixels: number; share: number } {
  const pixels = isSideBySide ? pointer.clientX - card.left : pointer.clientY - card.top
  return { pixels, share: pixels / Math.max(isSideBySide ? card.width : card.height, 1) }
}
