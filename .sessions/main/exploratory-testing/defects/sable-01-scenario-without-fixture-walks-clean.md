# sable-01: A scenario the fixtures bundle has no fixture for walks clean, so the canvas publishes a screen stuck on "Loading the scenario…"

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rules broken: `stop-when-fixtures-fail` ("the walk keeps every warning the screens give ... tell the person which story has no fixture") and `walk-before-publish` in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md`.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/screen_walk.py` (*StoryCanvasWalk*, *ScreenWalkReport*); `fixture_screen.py` line 95 (the fixture bar's `.catch` puts the load error into `state.source`, on the bar the walk does not read); LERN `canvas-fixtures.ts` `load()` throws `Canvas fixtures: no scenario "…" in story "…"` without `console.warn`.
**Severity:** wrong result (a publish goes through over a screen that draws nothing).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy`: a LERN project whose `View Cart` story has a shared story (`tests/story_tests/choose-lines/view-cart/view-cart.story.shared.ts`) with two scenarios, a production view `CartScreen` mounted on the `view-cart` screen (`ux/ux.json` `production_views` + `view`).
2. Add a scenario to the markdown only, `tests/story_tests/choose-lines/view-cart/view_cart_story.test.md`:
   ```
   #### Scenario: View an empty cart
   *Given* the ++cart++ holds no lines
   *When* the **Customer** views the cart
   *Then* the cart shows no lines
     *And* a line can be added
   ```
3. Render: `python C:\dev\_et\release-2\sable\work\scripts\render_publish.py C:/dev/_et/release-2/sable/work/pml-copy` (ProjectStoryCanvas(...).render(), as `ux.render_story_canvas` runs it; CDD_HOME sandboxed).
4. Render the screen at that scenario through the walk's renderer: `echo '{"jobs":[{"artboard":".../version-1/project/screens/view-cart.dc.html","props":{"story":"View Cart","scenario":"View an empty cart","stepIndex":1,"step":""}}]}' | node cdd_guidance/practices/ux/model/claude_design/screen_render.cjs`

## Expected

The walk names the scenario as having no fixture (a warning in `walk.md` and the render summary, like the story-level `Canvas fixtures: story "…" not loaded`), and `publish_at` refuses, or at least the summary tells the person this scenario's screen draws nothing.

## Actual

- The screen draws only `Loading the scenario…` at every step group (the load error goes to the fixture bar, which the walk skips).
- `walk.md` lists the four steps of *View Cart › View an empty cart* with nothing found and nothing missing; the summary has no warning for it, only the story-level "not loaded" warnings.
- So `publish_at` has nothing to refuse for that scenario. The same happens to *View the cart from the order checklist* (only its quoted value shows as a miss, which reads as "the screen leaves out one value", not "the screen draws nothing").
- The single When of each scenario is also never compared (it is treated as the action that opens the screen), so "screen stays as it was" cannot catch it either.

## Tier that should catch it

Heavy (`screen_walk_heavy_spec.py` or `project_story_canvas_heavy_spec.py`): a markdown scenario with no shared scenario beside one that has one. The heavy specs only render projects whose every markdown scenario has a shared scenario, and the story-level warning path is the only "no fixture" case they cover.

## Also seen by

- Sable (same root, a second way in): a shared scenario whose Given throws (`throw new Error('seed exploded')` in *View Cart › View the cart with several lines*) renders as `Loading the scenario…`; the error text never reaches `walk.md` or the summary's warnings, only the values as "missing". A scenario of that kind that names no value would walk clean, like the one above.
- Sable, after running the UX rules on the same canvas: validate's `every-scenario-has-a-state` does name *View the cart from the order checklist* and *View an empty cart* ("has no state or fixture for"), so the gap is in the walk and `publish_at`, which do not refuse what validate reports. The throwing-Given case passes `every-scenario-has-a-state` too (the bundle names the scenario), so only the walk could catch it.
