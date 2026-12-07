# sable-09: Moving a story file to another folder drops every screen state linked to its steps, as if the file were deleted, and the render rewrites ux.json without them, so moving it back does not restore them

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Promise: module docstring of `cdd_guidance/practices/ux/model/slice_links.py` ("A link to a step whose story file is deleted is **dropped**. Any other link is **stale**: kept in the slice under its old id with every fact it keeps, so ... a person can mend it").
**Module and class:** `cdd_guidance/practices/ux/model/slice_links.py`, `SliceLinks._deleted_story_file` (line ~124): a story file missing at its old path counts as deleted, with no look for the same story or scenario at another path; then the render writes the slice back to `ux/ux.json` (`UxGraphSlice`), so the edge and its `state` are gone from the source.
**Severity:** wrong result (screen states, written by hand, are lost on an ordinary move or folder rename; the warning says the file "is deleted").

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy` (a copy of `test-area/pml-web`, its own git repository). `ux/ux.json` in graph-slice form holds a `showsSteps` edge from `view-cart` to a step of *View the cart with a voucher* in `tests/story_tests/choose-lines/view-cart/view_cart_story.test.md`, state `{"open": true, "page": "cart"}` (copy kept at `C:\Users\jeffa\AppData\Local\Temp\claude\s\216492171513\scratchpad\ux-before-move.json`).
2. Move the file, unchanged: `git -C pml-copy mv tests/story_tests/choose-lines/view-cart/view_cart_story.test.md tests/story_tests/choose-lines/cart-view/view_cart_story.test.md`.
3. Render: `python C:\dev\_et\release-2\sable\work\scripts\render_warn.py C:/dev/_et/release-2/sable/work/pml-copy` (ProjectStoryCanvas.render, sandbox CDD_HOME, PYTHONUTF8=1).
4. Move the file back and render again.

## Expected

The same scenario and step, at the file's new path, keep the link and its state (re-linked, and reported as re-linked); or, when the render cannot tell, the link is kept **stale** so a person can mend it. A file that git records as moved is not deleted.

## Actual

```
WARNINGS ["Dropped the link from ux:Screen:ux.json:view-cart to stories:Then:story_tests/choose-lines/view-cart/view_cart_story.test.md:View the cart with a voucher:10338194: its story's file story_tests/choose-lines/view-cart/view_cart_story.test.md is deleted."]
EDGES []
```
`ux/ux.json` no longer holds the edge or the state, and `view-cart.dc.html` no longer has `"open": true`. After moving the file back: `WARNINGS []`, `EDGES []`; the state is gone for good unless the person restores `ux.json` from git.

## Tier that should catch it

Unit (`slice_links_spec.py`): a story file moved to another folder with its scenario and step unchanged. The specs only delete a story file, so "missing at its old path" and "deleted" were never told apart.
