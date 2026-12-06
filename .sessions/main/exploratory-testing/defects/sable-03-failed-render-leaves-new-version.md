# sable-03: A render that stops with FixturesNotBuilt after a publish still starts a new version folder, a copy of the published one with its old walk

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rules: `stop-when-fixtures-fail` and Steps 4 in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md` ("When the fixtures cannot be built it stops with `FixturesNotBuilt`, rendering nothing"); `ux.render_story_canvas` docstring ("Stops, rendering nothing").
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/project_story_canvas.py`, `ProjectStoryCanvas.render` (line 233 takes `CanvasVersions.working()`, which copies the published version into `version-N+1`, before line 235 builds the fixtures).
**Severity:** misleading message (a folder appears that looks like a rendered, walked version).

## Steps

1. Sandbox `C:\dev\_et\release-2\sable\work\pml-copy` (LERN project, CDD_HOME `C:\dev\_et\release-2\sable\cdd_home`). Render, then record version-2 as published (`scripts/render_publish.py <pml-copy> accept`, which calls `version.publish_at("https://local.invalid/sable/version-2", walk, accepted_misses=...)`; nothing is sent anywhere).
2. Break a shared story so esbuild cannot build it: in `tests/story_tests/choose-lines/view-cart/view-cart.story.shared.ts` change `cart.addLine(PLANS.Atlas);` to `cart.addLine(PLANS.Atlas;`.
3. Render again: `python scripts/render_publish.py C:/dev/_et/release-2/sable/work/pml-copy`.
4. `ls pml-copy/ux/design-canvas` and `diff -rq version-2 version-3`.

## Expected

The render stops with `FixturesNotBuilt` and leaves the design canvas folder as it was: no `version-3`.

## Actual

`FixturesNotBuilt` is raised (good), but `ux/design-canvas/version-3/` now exists, byte-identical to the published `version-2`, including `version-2`'s `walk.md` and its fixtures bundle. It is unpublished, so it reads as a freshly rendered and walked working version; a person or agent picking "the latest unpublished version" to publish would publish the old screens under a new title. When the latest version is unpublished the same render leaves it untouched (checked), so only the after-publish case is hit.

## Tier that should catch it

Unit (`project_story_canvas_spec.py` with a fixtures builder that raises, over a `versions.json` whose latest version is published): assert no new version folder. The unit spec covers FixturesNotBuilt only with an unpublished (or no) version.
