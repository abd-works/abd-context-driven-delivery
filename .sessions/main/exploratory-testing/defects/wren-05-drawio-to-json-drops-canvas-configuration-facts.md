# wren-05: rendering the UX map from draw.io back to JSON drops theme, prototype_screen, production_views and every screen's view, state, prototype and image, though the drawing carries them

**Charter:** 8
**Tester:** Wren
**Story:** no scenario covers this. Promise: `screens-named-on-the-ux-map` (the map names what the screens are drawn with, "so the knowledge graph holds them"), ux module context ("`render(format, content)` converts between" draw.io, whiteboard, HTML, markdown, JSON); charter 8 aim "a map edited in one format losing those facts in another".
**Module and class:** `cdd_guidance/practices/ux/model/drawio/` (the draw.io reader of *DrawioUxMap*): only `json/nodes.py` reads or writes `theme`, `prototype_screen`, `production_views` and `view` (grep finds them in no other format's folder). `UxMap._take_fields` / `_screen_copy` copy them, but the draw.io reading never sets them.
**Severity:** wrong result. A person who edits the map in draw.io and renders it to JSON, as the formats promise, gets a ux.json that draws no screen at all on the canvas (no states, no prototype screen, no views).

## Steps

1. Project `C:\dev\_et\release-2\wren\work\full` (copy of `test-area/pml-web`; nested `ux/ux.json` with `theme: "pml-dark"`, a `prototype_screen`, `production_views` (`src/canvas-views.tsx`, folder `pml`, namespace `Pml`), every screen with `state`, screen `view-cart` with `view: "CartScreen"`). Session `main` open for the chat on the sandbox cdd server (port 9081).
2. MCP `render.render {"guidance":["ux-mockup"],"format":"drawio","paths":["ux/ux.json"]}` -> writes `ux/ux.drawio`. The drawing holds the whole map's JSON, facts included (`grep pml-dark ux/ux.drawio` finds `theme`, `prototype_screen`, `production_views`, `"view": "CartScreen"`).
3. Edit the drawing as a person would: rename the screen `add-line-to-cart` to `add-a-line` (its cell's `value`).
4. MCP `render.render {"guidance":["ux-mockup"],"format":"json","source":"drawio","paths":["ux/ux.drawio"]}`.

## Expected

The JSON the render returns is the map with the one edit: `add-a-line` renamed, and `theme`, `prototype_screen`, `production_views`, the map's name, and every screen's `state`, `prototype`, `image` and `view` as they were.

## Actual

```
"name": "UxMap", "theme": "", "prototype_screen": {}, "production_views": {}
add-a-line: view '', state {}, prototype '', image ''
view-cart:  view '', state {}, prototype '', image ''
```
(Result saved at the sandbox's tool output; reproduce with the steps.) The rename came through; every canvas fact and every screen's state is empty. Written to ux.json, the canvas would draw only the explorer (see wren-03 for how silently).

## Tier that should catch it

Unit: a UX formats spec (`ux_formats_spec.py`) round-tripping a map with the four canvas facts and screen states json -> drawio -> json (and whiteboard, markdown). The round-trip specs use maps with none of these facts.

Question for triage: if formats are meant to be separate sources that keep only shared node identity, the render should at least say which facts the target format does not hold (as render's `migrate` does for files), rather than return them blank.
