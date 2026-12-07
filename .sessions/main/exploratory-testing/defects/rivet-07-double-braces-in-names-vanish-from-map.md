# rivet-07 - Double braces in a story, scenario or step name are run as a template expression and vanish from the story map and Stories panels

- **Title:** Text written `{{...}}` in a story name (and in scenario and step text on the Stories panel) is HTML-escaped but not template-escaped, so the canvas's x-dc template evaluates it and the card shows the name with that part missing.
- **Charter:** 6. **Tester:** Rivet
- **Story:** no scenario covers this; it breaks `map-mirrors-drawio` (the card should read as the map names the story).
- **Module and class:** `cdd_guidance/practices/ux/model/claude_design/story_canvas.py` (story cards in `Main.dc.html`, `_context_panel` / `_context_story_lines` for `context/<screen>.dc.html`), via `harness/design_canvas/canvas.py` `Place.card`, which escape HTML only. The explorer is not affected: it carries names as JSON data.
- **Severity:** cosmetic (wrong text on the card; rare in practice, but scenarios about templates, such as `the page shows {{Product}}`, are plausible in this very repository's domain).

## Steps

1. `python C:\dev\_et\after-1-2-1\rivet\scripts\make_lern.py C:/dev/_et/after-1-2-1/rivet/work/lern-odd`, then rename Story Number 06 to `Pay & "Ship" <Fast> {{x}}` in `tests/.context/story-map.md`, its scenario file, its shared story and `ux/ux.json`.
2. `python scripts\render_lern.py C:/dev/_et/after-1-2-1/rivet/work/lern-odd`.
3. Render the map and the panel with the repository's own artboard renderer: `{"jobs":[{"artboard":"<project>/Main.dc.html","props":{}},{"artboard":"<project>/context/story-number-06.dc.html","props":{}}]}` into `node cdd_guidance/practices/ux/model/claude_design/screen_render.cjs`.

## Expected

The card and the panel read `Pay & "Ship" <Fast> {{x}}`.

## Actual

Both read `Pay & "Ship" <Fast>`; the file holds `<span>Pay &amp; &quot;Ship&quot; &lt;Fast&gt; {{x}}</span>` inside the `<x-dc>` template. `&`, quotes and `<` are escaped correctly; a `›` inside a scenario name (`Customer's order › with arrow`) also survives and plays in the explorer.

## Tier that should catch it

Unit (`story_canvas_spec.py`): names in the specs hold no braces.

## Also seen by

## Triage (Brush)

- **Result:** confirmed. **Severity:** cosmetic (low).
- **Reproduced:** in `C:\dev\_et\after-1-2-1\brush\work\lern-odd` (Story Number 06 renamed `Pay & "Ship" <Fast> {{x}}` in the story map, scenario file, shared story and ux.json): `screen_render.cjs` drew the card and the panel as `Pay & "Ship" <Fast>`.
- **Flow:** B for the code (story canvas and card drawing have unit and heavy specs). Failing unit examples first: `design_canvas_spec.py` ("text drawn on a canvas card") and `story_canvas_spec.py` ("rendered with a story whose name holds double braces"). The real Claude Design runtime (`support.js`) is not in the repository, so the check for real used the repository's own artboard renderer, as Rivet did.
- **Fix:** `text_on_canvas(text)` in `harness/design_canvas/canvas.py` escapes HTML and keeps each brace that another follows apart with an empty `<template></template>`, which shows nothing and splits the text, so neither a template engine that scans the source nor one that reads the page's text nodes sees `{{`. `Place.card` and the Stories panel's epic, story, scenario and step lines draw through it. The module card and model say so.
- **After the fix:** the same render reads `Pay & "Ship" <Fast> {{x}}` on the story map's card and in the panels.
- **Left as is:** an attribute cannot hold an element, so the story-level thumbnail's `aria-label` and `alt` (which repeat the story's name) still lose `{{x}}` in the local renderer. Escaping inside attributes depends on how Claude Design's runtime evaluates attribute expressions, which cannot be checked without it.
