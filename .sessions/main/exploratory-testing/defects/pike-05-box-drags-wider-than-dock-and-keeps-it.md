# pike-05: A class box can be dragged wider than the whole dock, its resize edge then lies out of reach, and closing and reopening the box keeps the huge width

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Read Classes In Class Boxes > Drag A Class Box Wider Or Narrower > "Dragging a class box's right-hand edge sets its width" (sets a 240px floor only; no ceiling) and Open More Class Boxes To The Right > "The boxes stop at the story explorer's right-hand edge".
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html`, `Component.startBoxResize` (`Math.max(240, ...)`, no upper bound) and `Component.boxWidth` / `closeBox` (the width in `state.widths` outlives the box).
**Severity:** wrong result (the box can be lost to the side; the person must scroll the dock to find its edge)

## Steps

1. Test data `C:\dev\_et\release-2\pike\work\make_explorer.py`; driver `p6.py`. Window 1600x900.
2. Pick Upgrade Device, click customer then device. Two boxes, 360px each.
3. Drag Customer's right-hand edge 3000px to the right (in practice: drag to the window's edge, scroll, drag again; or one fast drag past the window).
4. Close Customer's box with its ×, then click customer again.

## Expected

A box is "only as wide as a card ... narrow, not the full width of the screen" and may be dragged wider, but no wider than the dock it sits in, so its edge stays within reach and it never pushes every other box out of sight. A box closed and opened again comes back a card's width (or at least within the dock).

## Actual

- After step 3 Customer's box is 3240px wide in a 1600px dock; Device's box moves to x 3256 and the resize edge to x 3248, both out of sight.
- After step 4 the reopened Customer box is again 3240px wide (`state.widths` keeps it), so the oversize box returns every time it is opened in that page.
- Narrowing works and stops at 240px as promised; the dock divider keeps to its 80px floor and window-less-160px ceiling as promised.

Screenshot: `C:\dev\_et\release-2\pike\work\shots\08-box-dragged-very-wide.png`.

## Tier that should catch it

Unit (`story_explorer_heavy_spec.py` already drives `startBoxResize` in Node): one example dragging past the dock's width would show no ceiling. E2E for the edge staying in sight.
