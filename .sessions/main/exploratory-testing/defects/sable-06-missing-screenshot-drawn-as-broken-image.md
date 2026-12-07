# sable-06: A thumbnail whose screenshot the version does not hold is drawn as a broken image, not "No screenshot", and nothing reports it

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rules: `thumbnails-need-screenshots`, `one-thumbnail-per-story` and `each-version-carries-its-files` in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md`.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/story_canvas.py`, `_blank` (line ~512: `size_of` answers None for a file the version does not hold, so the missing image counts as a real one) and the thumbnail at line ~347; `harness/design_canvas/canvas.py` `Place.thumbnail`.
**Severity:** misleading message (the map shows 41 broken image frames; the summary says nothing).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy`, a copy of `test-area/pml-web`, whose `ux/ux.json` names an `image` for every screen (`shots/display-plans.jpg`, ...) and holds no `shots` folder anywhere (and a version holds none after a render).
2. Render (`python C:\dev\_et\release-2\sable\work\scripts\render_publish.py C:/dev/_et/release-2/sable/work/pml-copy`).
3. Serve the version on port 9071 and open `Main.dc.html` in Chromium through Playwright (`C:\Users\jeffa\AppData\Local\Temp\claude\s\216492171513\scratchpad\open.py`).
4. Also put `ux/shots/view-cart.jpg` beside `ux.json` and render again.

## Expected

A story whose screenshot the version does not hold shows the *No screenshot* thumbnail, and the render summary says which screens have no screenshot, as `thumbnails-need-screenshots` asks ("say so when you publish"). A screenshot kept beside the UX map is copied into the version (`each-version-carries-its-files`) or the summary says where it is expected.

## Actual

- `Main.dc.html` has `<img src="shots/....jpg">` for every story; the browser gets 41 × `404 /shots/<slug>.jpg`.
- The render summary and `walk.md` do not mention it.
- `ux/shots/view-cart.jpg` beside the map is not copied into `version-3/project/shots/`; nothing says where a screenshot has to be put for the version to carry it.

## Tier that should catch it

Unit (`story_canvas_spec.py`): a screen whose `image` the project folder does not hold should draw *No screenshot*. The specs give images that exist or none at all.
