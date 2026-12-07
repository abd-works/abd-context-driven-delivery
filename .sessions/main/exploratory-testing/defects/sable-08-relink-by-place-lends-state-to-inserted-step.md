# sable-08: When a step is inserted above a linked step, SliceLinks re-links the screen's state to the inserted step by its place, though the linked step still holds the same words

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Promise: module docstring of `cdd_guidance/practices/ux/model/slice_links.py` ("A step is reworded or moved more often than it is deleted ... Each such edge is matched again: to the step carrying the identity the edge recorded, else to the step at the place the edge recorded").
**Module and class:** `cdd_guidance/practices/ux/model/slice_links.py`, `SliceLinks._matched` (line ~109): with no `step_identity` fact it falls straight to `step_place`, and never looks for a step of the same scenario whose words match the old step. `step_address` writes `step_identity` only when the step carries one; steps of a plain scenarios file carry none, so in practice every re-link is by place.
**Severity:** wrong result (the canvas draws the screen state on the wrong step, and the warning reads as a success).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy` (a copy of `test-area/pml-web`), `ux/ux.json` in graph-slice form with a `showsSteps` edge from `view-cart` to the step "the cart shows Line 1 · Atlas at $193/mo, which can be taken off" of scenario *View the cart with a voucher* (`tests/story_tests/choose-lines/view-cart/view_cart_story.test.md`), facts `state {"open": true, "page": "cart"}`, `step_place 2`.
2. In that scenario, insert a step above it, leaving its words alone:
   ```
   *Then* the cart shows the heading "Your cart"
     *And* the cart shows Line 1 · Atlas at $193/mo, which can be taken off
   ```
3. Render: `python C:\dev\_et\release-2\sable\work\scripts\render_warn.py C:/dev/_et/release-2/sable/work/pml-copy` (ProjectStoryCanvas.render with the LERN fixtures; sandbox CDD_HOME, PYTHONUTF8=1).
4. Look up the new child id in the graph (`C:\Users\jeffa\AppData\Local\Temp\claude\s\216492171513\scratchpad\ids.py`).

## Expected

The link follows the step it was drawn for: the Atlas step, whose words did not change, keeps `{"open": true, "page": "cart"}`. When no step matches by identity or words, the link is kept stale and reported for a person to mend, not lent to whatever step now stands at the old place.

## Actual

```
WARNINGS ["Re-linked ux:Screen:ux.json:view-cart from ...View the cart with a voucher:8717761, which the graph no longer holds,
 to ...View the cart with a voucher:10338194, matched by its place, step 3 of scenario 'View the cart with a voucher' ..."]
```
Node `...:10338194` is `MarkdownStep` with text `the cart shows the heading "Your cart"`, the inserted step. `ux.json` is rewritten with the state on that step; the Atlas step has none. The only sign is a "Re-linked" warning that reads as a success.

(Rewording the linked step in place, the step 2 of this test without the inserted line, re-links correctly by place.)

## Tier that should catch it

Unit (`slice_links_spec.py` or the UX graph-slice spec): a scenario with a step inserted above a linked step, the linked step's words unchanged. The specs cover a reworded step at the same place and a deleted story file, never a move where another step takes the old place.
