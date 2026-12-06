# wren-03: a screen that names a `view` on a map with no `production_views` is silently drawn as the prototype, or left off the canvas, and nothing names the missing fact

**Charter:** 8
**Tester:** Wren
**Story:** no scenario covers this. Promise: `screens-named-on-the-ux-map` (`story_canvas.md`): a screen's `view` is "the production view of that entry the screen mounts in place of the prototype"; charter 8 aim "a map missing one of those facts failing without naming it".
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/map_configuration.py`, `CanvasConfiguration.screens`: `if view and bundle is not None: mount ... elif not self.ux_map.prototype_screen: continue`. A view with no bundle falls through with no warning; `RenderedStoryCanvas.summary` / `warnings` (`project_story_canvas.py`) carry nothing about it.
**Severity:** wrong result (the canvas shows the prototype where the map says production) and misleading message.

## Steps

Project `C:\dev\_et\release-2\wren\work\noviews` (copy of `test-area/pml-web`; each screen given `"state": {"page": "<slug>"}`; screen `view-cart` has `"view": "CartScreen"`; the map has `"theme": "pml-dark"` and no `production_views`). Render through the session's Ux `render_story_canvas` (driver `C:\dev\_et\release-2\wren\tools\render.py <project>`; the MCP path is blocked by wren-01).

A. Map with no `prototype_screen` either:
   - Summary: `Rendered 45 canvas files`, then a miss per scenario `(screen did not render)`; `walk.md`: `(screen did not render: the canvas holds no screens/display-plans.dc.html)`. `project/screens/` holds only `explorer.dc.html`.

B. Add the full project's `prototype_screen` (component `plan-card`), still no `production_views`:
   - `screens/view-cart.dc.html` draws `<dc-import name="plan-card" ...>`, the prototype. No warning that `CartScreen` was not mounted.

## Expected

The render names the gap, in its summary and `warnings`, e.g. "screen view-cart names view CartScreen, but the UX map names no production_views to mount it from; add production_views (entry, folder, namespace) to ux.json", and in case A also "the UX map names no prototype_screen, so the N screens with no view are not drawn". Better still, stop before writing a version, as other missing inputs do (*UxMapNotFound*, *FixturesNotBuilt*).

## Actual

A: every screen missing, reported only as dozens of "(screen did not render ... holds no screens/<slug>.dc.html)" lines, which point at the version, not at the map.
B: the view is ignored without a word; the walk compares the prototype and reports its misses as if production had been drawn.

## Tier that should catch it

Unit: `project_story_canvas_spec.py` / a `CanvasConfiguration` spec with a map whose screen names a `view` and whose map has no `production_views` (with and without `prototype_screen`), checking the summary's warnings. The existing specs give every view a bundle.
