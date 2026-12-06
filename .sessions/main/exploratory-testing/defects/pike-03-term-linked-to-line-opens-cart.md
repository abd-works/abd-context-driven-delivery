# pike-03: A step's term linked to Line opens Cart's box, because the same word links to Cart more often elsewhere

**Charter:** 4 (story explorer class boxes dock, open side by side, and filter examples)
**Tester:** Pike
**Story:** Read Classes In Class Boxes > Open A Step's Domain Term As Its Class Card. No scenario covers one word linked to two classes.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/class_cards.py`, `ClassCards.terms_in` ("A term that names more than one class opens the one it names most often"), and the step group's term map `tp.m` in `explorer.dc.html` (one card per word for the whole step group).
**Severity:** question (the code says this on purpose; the charter asks whether a box ever opens a class other than the one clicked)

## Steps

1. The bookshop fixture `linked_terms_project.py`, unchanged: its Then step writes `*Then* the ++[cart](../../../.context/domain-model.md#line-entity)++ is still empty`, a link to Line. Other steps link cart to Cart. Script: `C:\dev\_et\release-2\pike\work\make_explorer.py`, then `p1.py`.
2. Open the explorer, pick See the plan catalog, click the dotted term cart in "Then the cart is still empty".

## Expected

The link the author wrote is to Line, so the person expects Line's box. The ticket: "Clicking a term opens its class box".

## Actual

Every term cart on the page, that one included, carries `data-card=...:Cart` and opens Cart's box. Line can be reached only by the word line. The link the author wrote is silently overridden by a majority count over all steps.

## Question for the supervisor

Is majority-wins intended over the link the step writes? If so, the step should probably show that its link was overridden (or validation should flag one word linked to two classes); if not, the term should open the class its own link names.

## Tier that should catch it

Unit (`class_cards_spec.py`): the fixture already holds the case; a spec would say which card that step's term opens.
