# sable-02: Scoping a production stylesheet to the frame writes an invalid container query for `not`/media-type queries, leaves `dvw`/`svw`/`vmin` measuring the window, and kills `html:has(...) body` rules

**Charter:** 7 (design canvas follows the story tests, fixtures and production views)
**Tester:** Sable
**Story:** no scenario covers this. Rule: `mounted-production-view` and `screen-at-its-own-size` in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md` ("its width media queries as container queries, `vw` as `cqw` ... so nothing reaches the explorer's panel").
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/mounted_view/scope-css.mjs` (`scopeCss`, `containerCss`, the `vw` replace at line 71, `scopeSelector`); the same size conversion is used by *ContainerCss* in `screen_files.py` for ported and app-taken screens.
**Severity:** wrong result (the mounted production view draws differently on the canvas than in the product, silently).

## Steps

1. Run `scopeCss` on this stylesheet (Node, from the build under test):
   ```js
   const m = await import('file:///C:/dev/abd-context-driven-delivery-hardening/build-under-test/cdd_guidance/practices/ux/model/claude_design/mounted_view/scope-css.mjs');
   console.log(m.scopeCss(`@media not all and (min-width: 600px) { .cart { color: blue; } }
   .d { width: 50dvw; height: 100vh; inline-size: 10vmin; }
   html:has(.open) body { overflow: hidden; }`));
   ```
   (Script: `C:\Users\jeffa\AppData\Local\Temp\claude\s\216492171513\scratchpad\sc.mjs`.) The same happens through the real render: `src/cart/cart.css` in `C:\dev\_et\release-2\sable\work\pml-copy`, rendered with `scripts/render_publish.py`, gives `version-2/project/ds/pml/pml.css` with `max-width: 100dvw` left as is.
2. Load the output in Chromium (Playwright) inside a 390px `.canvas-screen` frame in a 1280px window (`scratchpad\pw.py`).

## Expected

- A media query the frame cannot answer as a container query stays a media query (or is translated to a valid container condition); no rule is lost.
- Every viewport-width unit (`dvw`, `svw`, `lvw`, `vmin`/`vmax` along the width) measures the frame, as `vw` does.
- `html:has(.open) body` keeps working: `html` and `body` both map to `.canvas-mount`, so it becomes `.canvas-mount:has(.open)`.

## Actual

- `@media not all and (min-width: 600px)` becomes `@container canvas-screen not all and (min-width: 600px)`; Chromium rejects it and the rule is gone from `document.styleSheets` (the `.n` paragraph stays black, not blue). `@media screen and (max-width: 400px)` also loses its `screen` type (it becomes a container rule that applies in print too).
- `.d { width: 50dvw }` is left as `50dvw`: 640px wide inside a 390px frame. `100vh`, `10vmin` stay window-relative too.
- `html:has(.open) body` becomes `.canvas-mount:has(.open) body`, which matches nothing, since no `body` is inside the wrapper.

## Tier that should catch it

Unit, on `scope-css.mjs` through `mounted_view_spec.py`/`screen_files_spec.py` (pure string conversion), with one heavy check in `mounted_view_heavy_spec.py` that the converted sheet loads with no dropped rules. The heavy spec's stylesheet only has `(min-width: 600px)`, `prefers-reduced-motion`, `vw` and simple selectors.
