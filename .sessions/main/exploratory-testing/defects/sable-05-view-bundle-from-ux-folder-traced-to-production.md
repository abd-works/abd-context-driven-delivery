# sable-05: A mounted view bundle that imports code from the UX folder is traced to production; screen-files-from-production passes it

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rules: `canvas-holds-only-its-render` and `move-prototype-assets-into-production` in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md` ("A copy kept in the UX folder drifts from production while the canvas goes on showing it, and `screen-files-from-production` reports every screen that loads it"; "never a second bundle built in the UX folder").
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/mounted_view.py` (*MountedViewBundle* records the whole `ds/<folder>` as copied `from` the entry alone) and `screen_sources.py`; the rule *ScreenFilesFromProduction* in `cdd_guidance/practices/ux/rules/canvas_source_rules.py`, which reads only that record.
**Severity:** wrong result (prototype code reaches the canvas as "production" and the rule meant to catch it passes).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy`, `ux/ux.json` `production_views.entry` = `src/canvas-views.tsx`.
2. Add `ux/prototype/banner.ts`: `export const banner = 'Prototype banner from the UX folder';`
3. In `src/canvas-views.tsx` import it (`import { banner } from '../ux/prototype/banner';`) and draw it in `CartScreen`.
4. Render: `python C:\dev\_et\release-2\sable\work\scripts\render_publish.py C:/dev/_et/release-2/sable/work/pml-copy`.
5. Run the rules: `python C:\dev\_et\release-2\sable\work\scripts\validate_canvas.py C:/dev/_et/release-2/sable/work/pml-copy`.

## Expected

`screen-files-from-production` reports the `view-cart` and `apply-voucher` screens as drawn partly by the prototype's `ux/prototype/banner.ts`, or the bundle refuses a module from the UX practice's folder, since that file is not production code.

## Actual

- `version-3/project/ds/pml/pml.js` contains "Prototype banner from the UX folder".
- `screen-sources.json` says only `"ds/pml": {"from": "src/canvas-views.tsx", "kind": "copy"}`; the modules esbuild pulled in are not listed.
- `screen-files-from-production 0`.

## Tier that should catch it

Heavy (`mounted_view_heavy_spec.py` / `canvas_rules_heavy_spec.py`): esbuild's metafile already lists every input of the bundle; a spec with an entry that imports from the UX folder should see the rule fire. Today the rule's specs only hand it a `screen-sources.json` written by hand, never one written by a real bundle.
