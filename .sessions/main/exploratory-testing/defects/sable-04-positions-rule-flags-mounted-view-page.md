# sable-04: positions-hold-no-data flags every mounted production screen's `page` state as example data, the shape the claude_design template itself writes

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rules: `positions-hold-no-data` (`cdd_guidance/practices/ux/rules/canvas_source_rules.py`), `states-on-the-steps` and `position-is-not-data` in `story_canvas.md`; template `cdd_guidance/practices/ux/templates/claude_design/mockup.json` (the mounted screen keeps `"state": {"page": "{{page}}"}` beside `"view"`).
**Module and class:** `canvas_source_rules.py`, *PositionsHoldNoData* and `_is_position` (a value is a position only when it is a boolean or one of the options a ported component's `data-props` give; a mounted view has no such component, so every string fails).
**Severity:** wrong result (a false violation on every mounted screen; the only way out is listing `page` in `position_settings`, which the rule's own message does not mention).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy`: `ux/ux.json` names `production_views` (`src/canvas-views.tsx`) and gives the screens `view-cart` and `apply-voucher` `"view": "CartScreen"` and `"state": {"page": "cart"}`, as the template's mounted screen does. A screen needs a state to be placed at all (`ProjectStoryCanvas.story_screens`).
2. Render (`scripts/render_publish.py`), then run the UX canvas rules over the graph: `python C:\dev\_et\release-2\sable\work\scripts\validate_canvas.py C:/dev/_et/release-2/sable/work/pml-copy`.

## Expected

A page a mounted view opens on is where the screen is, not data, so it passes, as `{"page": "catalog"}` passes on a ported component that offers `catalog` as an option.

## Actual

```
positions-hold-no-data 2
    Screen apply-voucher keeps page as a position, but it holds example data in the story ("cart"); give the value through the scenario's fixtures.
    Screen view-cart keeps page as a position, but it holds example data in the story ("cart"); give the value through the scenario's fixtures.
```
The advice ("give the value through the scenario's fixtures") cannot be followed: the page is not a fixture value.

## Tier that should catch it

Heavy (`canvas_rules_heavy_spec.py`, which already checks this rule on ported screens): a mounted-view screen with a `page` state. Every example of the rule's spec uses a ported component with `data-props` options, so the mounted case was never run.

Severity could also be read as `question`: if mounted screens are meant to list their settings in `position_settings`, the template and the rule's message should say so.
