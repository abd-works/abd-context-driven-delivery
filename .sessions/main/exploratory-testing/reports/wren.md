# Wren: charter 8, the UX map in the graph's JSON format renders a whole canvas with no project script

**Build:** `16e09201d` (`C:\dev\abd-context-driven-delivery-hardening\build-under-test`, unchanged).
**Sandbox:** `C:\dev\_et\release-2\wren\work`, `CDD_HOME=C:\dev\_et\release-2\wren\cdd_home`, cdd server on port 9081. Notes: `C:\dev\_et\release-2\wren\work\notes.md`. Drivers: `C:\dev\_et\release-2\wren\tools\` (`call.py` for MCP calls, `render.py` for the session's own Ux, `to_slice.py`, `make_projects.py`).

## What I tested

Four projects, each a copy of `test-area/pml-web` (story map, 7 Choose Lines scenario files, ux.json) with the LERN story runtime from the heavy spec and one shared story:

- `full`: every fact (`theme`, `prototype_screen` with a real DC component, `production_views` with a TSX entry, `view` on `view-cart`), no script.
- `noviews`: a screen `view` but no `production_views` (first with no `prototype_screen`, then with one).
- `script`: the old `ux/mockup.py` and no facts.
- `slice`: `full`'s map rewritten as the graph's slice (`UxGraphSlice.text_of`).

Flows: `ux.render_story_canvas` through the cdd server; since that is blocked (wren-01), the same operation on the session's own Ux in-process. Re-render after editing facts in the slice. `render.render` json -> drawio -> json through MCP with a draw.io edit in between. `render.answer_board_comment` through MCP on a version whose link I recorded locally (nothing published), before and after editing the scenario file on disk. Malformed facts (no `component`, a missing prototype file).

Worked: the facts reach the canvas (theme on every `dc-import` and mount, `view-cart` mounted through `Pml.CanvasMount`); the slice keeps all four facts and renders the same screens as the nested map; edits to the slice are followed on the next render (no stale graph there); the render writes ux.json back unchanged apart from a trailing newline.

## Defects

| File | Card | Severity | Owner |
|---|---|---|---|
| wren-01-render-story-canvas-outside-session-on-mcp.md | 1b51dbffbe1f | blocks work | Lathe |
| wren-02-prototype-needs-and-production-views-share-ds-folder.md | 03c9ea6be638 | misleading (wrong trace; stale bundle left) | Lathe |
| wren-03-screen-view-without-production-views-dropped-silently.md | f1ef93853a55 | wrong result | Lathe |
| wren-04-old-mockup-script-project-renders-empty-canvas-unexplained.md | 97046fd24ff3 | misleading / question | Lathe |
| wren-05-drawio-to-json-drops-canvas-configuration-facts.md | 9f81cdab9959 | wrong result | Lathe |
| wren-06-canvas-comment-answered-from-stale-graph.md | 629df207b4a5 | wrong result | Forge |
| wren-07-prototype-screen-without-component-bare-keyerror.md | 3f811ff25bc6 | misleading | Lathe |

Worst: **wren-01**. The operation theme 8 is built around can never run on MCP: the server's `Ux` is never given a session, so every call says `UxOutsideSession`, and the comment answer (wren-06) tells the agent to call it. **wren-05** next: editing the map in draw.io and rendering it back empties every canvas fact and every screen state. **wren-06**: comments on a canvas are answered from the graph as it was, and the wording the published canvas shows is refused once the graph catches up.

## Confusing

- A missing fact never names itself: a map short of `production_views` or `prototype_screen` produces dozens of "(screen did not render ... holds no screens/<slug>.dc.html)" lines that point at the version, not the map (wren-03, wren-04).
- The UX nodes' file on the graph is `ux/ux.json` (from the project root), not `ux.json` (from the UX root); `UxGraphSlice.text_of("ux.json")` quietly returns an empty slice, which, written back, would erase the map. I hit it with my own driver; any caller that guesses the name the same way would too.
- The docstring of `render_story_canvas` and the board-comment answer both present it as the one call; there is no other way to name a session for it (`{"session": ...}` is refused).

## Not reached, still at risk

- Whiteboard and markdown round trips of the four facts (only draw.io tried; the code reads the facts in the json format only, so expect the same as wren-05).
- Two chats rendering the same canvas at once, or a render while another call refreshes the graph.
- Opening the rendered canvas in a browser (Playwright) to see the theme and mount really draw; the walk ran in Node only.
- A render after a real publish (new version made, changed-files list), and `keep_one`.
- Production views with `tsconfig` paths and CSS; a prototype whose `needs` is a single file rather than a folder.
- Everything past wren-01 was run in-process with the session's Ux; once wren-01 is fixed, rerun the three projects through MCP, since the server path may differ (graph made current by the call, long-call reporting).
