# wren-02: a prototype screen's `needs` and the production views' `folder` naming the same ds folder merge silently, and screen-sources.json traces the prototype's files to the view entry

**Charter:** 8
**Tester:** Wren
**Story:** no scenario covers this. Promise: `screen-sources.json` records where each file of a screen comes from (`story_canvas.md` step 4, *ScreenSources*); `screens-named-on-the-ux-map`.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/project_story_canvas.py` `ProjectStoryCanvas._write_screens` (records each markup's `sources()` one after another into one map keyed by path); `map_configuration.py` *CanvasConfiguration* (no check that `prototype_screen.needs` targets and `production_views.folder` differ).
**Severity:** misleading message (wrong trace); could become wrong result when both write a file of the same name.

## Steps

1. Project `C:\dev\_et\release-2\wren\work\full` (copy of `test-area/pml-web`), `ux/ux.json` with:
   - `"prototype_screen": {"component": "plan-card", "file": "prototype/plan-card.dc.html", "needs": {"ds/pml": "prototype/ds"}, ...}` (`prototype/ds/tokens.css`)
   - `"production_views": {"entry": "src/canvas-views.tsx", "folder": "pml", "namespace": "Pml"}`
   - screen `view-cart` with `"view": "CartScreen"`.
2. Render the canvas through the session's Ux `render_story_canvas` (the MCP path is blocked by wren-01; driver `C:\dev\_et\release-2\wren\tools\render.py <project>`).
3. Read `ux/design-canvas/version-1/project/ds/pml/` and `project/screen-sources.json`.

## Expected

Either the render refuses, naming both facts, because two sources write `ds/pml`; or `screen-sources.json` traces each file to where it came from: `ds/pml/tokens.css` to `prototype/ds/tokens.css`, `ds/pml/pml.js` to the build of `src/canvas-views.tsx`.

## Actual

`ds/pml/` holds `tokens.css` and `pml.js` together, and `screen-sources.json` keeps one entry for the whole folder, the last written:

```json
"ds/pml": { "from": "src/canvas-views.tsx", "kind": "copy" }
```

The prototype's copy of `prototype/ds` is gone from the record, and the bundle is called a `copy`. No warning in the summary.

## Tier that should catch it

Unit: a *CanvasConfiguration* / *ScreenSources* spec with a prototype whose `needs` names the folder `production_views` builds into. No spec combines both facts on one map.

## Also seen by

- Wren (same root, second shape): in `C:\dev\_et\release-2\wren\work\slice` (the same map kept as the graph's slice), after removing the only screen's `view` and rendering again into the same unpublished version-1, `project/ds/pml/pml.js` (the production bundle) is left in the version though no screen loads it, and `screen-sources.json` now says `"ds/pml": {"from": "prototype/ds", "kind": "copy"}`, so the stale bundle is traced to the prototype's folder.
