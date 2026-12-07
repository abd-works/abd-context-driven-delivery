# pike-04: Once the dock is full, a newly opened class box opens past the right-hand edge and the dock does not scroll to it; the click seems to do nothing

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Read Classes In Class Boxes > Open More Class Boxes To The Right > "The boxes stop at the story explorer's right-hand edge" (says the boxes scroll inside the dock; says nothing about showing the box just opened).
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html`, `Component.openBox` and `componentDidUpdate` (scrolls only the picked step into view, never the dock).
**Severity:** misleading (the person clicks a term and sees no change)

## Steps

1. Test data from `C:\dev\_et\release-2\pike\work\make_explorer.py`; driver `p5.py`. Window 1600x900; boxes are 360px, so four fit.
2. Pick Upgrade Device; click the terms customer, device, subscription; inside the boxes click Account and Carrier (5 boxes, the 5th already partly hidden).
3. Pick Choose Plan and click the term cart.

## Expected

Cart's box opens to the right and the person sees it: the dock scrolls to bring the new box into view. Likewise, clicking a term whose box is already open but scrolled out of sight should bring that box into view; today "opening Cart again leaves one Cart box where it is", which, when it is out of sight, also looks like nothing happened.

## Actual

`scrollLeft` stays 0; Cart's box is at x 1848 in a 1600px dock, wholly out of sight, and Carrier's is cut off at the edge. Nothing on screen changes except the Examples headings of the visible boxes. No scrollbar is visible in the dock in the screenshot either, so the person has no sign that more boxes lie to the right.

Screenshot: `C:\dev\_et\release-2\pike\work\shots\07-new-box-offscreen.png`.

## Tier that should catch it

E2E (`read-classes-in-class-boxes.story.ui_e2e_spec.py`): its overflow example opens many boxes but checks only that the page stays as wide as the explorer, not that the box just opened is visible.
