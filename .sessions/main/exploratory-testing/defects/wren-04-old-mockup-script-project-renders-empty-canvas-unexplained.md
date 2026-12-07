# wren-04: a project that still has its old `mockup.py` script and no map facts renders a canvas with no screens, and neither the render nor the guidance says how to move the script to the map

**Charter:** 8
**Tester:** Wren
**Story:** no scenario covers this. Theme 8 evidence: "the project script `mockup.py` became the UX map `mockup.json`" (1a4b82826, e10975918).
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/project_story_canvas.py` `RenderedStoryCanvas.summary` (says nothing when the map names no prototype screen and no production views); `cdd_guidance/practices/ux/ux.md` and `model/claude_design/story_canvas.md` (no word `mockup.py` anywhere in the guidance).
**Severity:** misleading message (question for the supervisor: is a migration hint intended?).

## Steps

1. Project `C:\dev\_et\release-2\wren\work\script`: copy of `test-area/pml-web`, `ux/ux.json` with screens holding states and story links but no `theme`, `prototype_screen`, `production_views` or `view`, plus `ux/mockup.py` (an old project script building a `StoryScreen`).
2. Render through the session's Ux `render_story_canvas` (driver `C:\dev\_et\release-2\wren\tools\render.py <project>`; MCP path blocked by wren-01).

## Expected

The person who used to run `mockup.py` learns why the canvas is empty and what to do: the summary (or a refusal) says the UX map names no `prototype_screen` and no `production_views`, so no screen is drawn, and points at `templates/claude_design/mockup.json` to move what `mockup.py` built onto the map. Ideally it notices `mockup.py` beside `ux.json`.

## Actual

```
Rendered 45 canvas files into ...\work\script\ux\design-canvas\version-1.
Walk: ...\walk.md (25 value(s) the screens leave out ...).
  - Display Plans › See the plan catalog › (screen did not render)
  ... (one per scenario)
Publish it as a new canvas titled exactly 'ux-mockup.version-1' ...
```
`project/screens/` holds only `explorer.dc.html`. It still offers to publish the empty canvas. `mockup.py` is never mentioned; grep finds no `mockup.py` in `cdd_guidance/` or `harness/`.

## Tier that should catch it

Unit: a `project_story_canvas_spec.py` example rendering a map with screens but no configuration facts, checking the summary names the missing facts. Related to wren-03 (same silent drop in `CanvasConfiguration.screens`), but the person here has a script and no facts at all, the upgrade path theme 8 was about.
