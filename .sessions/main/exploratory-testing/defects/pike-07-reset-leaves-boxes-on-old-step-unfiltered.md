# pike-07: After Reset, open class boxes still say "in this step" for a step of a story no longer on show, and an outline step's examples lose their row filter (all 6 rows)

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Read Classes In Class Boxes > Narrow A Class Box's Examples To What Was Picked > "A class box shows the examples of what the Person picked" (row: the outline's example -> that example only). No scenario covers Reset or Play next with boxes open.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html`, `renderVals`: `reset` (and `next`/`go` via Play next) set `g, c, t` but `reset` keeps `state.scope`; `examplesOf` then reads the old step scope, and its row filter (`exampleOf(scope.g, scope.c)` only when `scope.g === st.g`) falls away.
**Severity:** wrong result

## Steps

1. Test data `C:\dev\_et\release-2\pike\work\make_explorer.py` (outline Upgrade by storage, 6 example rows); driver `p9.py`.
2. Pick Upgrade Device, open Upgrade by storage, pick the example huge, click device in "Then the device costs 500". Device's box shows the huge row only, "in this step" (correct).
3. Press Reset.

## Expected

Reset returns the tree to its start (Choose Plan, See the plan catalog), and the open boxes follow it: either their Examples follow the new pick (Choose Plan's step, as Play next does: "No examples of Device in Choose Plan, since this step names none") or the boxes keep the huge row they showed.

## Actual

The tree resets to Choose Plan, Upgrade Device collapsed, while Device's box still heads its Examples "in this step" and now lists all six rows of Upgrade by storage (tiny ... giant) — a step that is no longer on show, of a story now folded away, and no longer narrowed to the row picked. Screenshot `C:\dev\_et\release-2\pike\work\shots\14-after-reset.png`.

(Seen at the same time, cosmetic: in a 360px box the six-column table clips its first header to "scenaric" and wraps "Pixel 1" over two lines.)

## Tier that should catch it

Heavy (`story_explorer_heavy_spec.py` drives the explorer's logic in Node): an example pressing Reset with a box open and an outline row picked.
