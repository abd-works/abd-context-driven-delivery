# rivet-06 - A relative project root makes the LERN fixtures build look for its script at a doubled path

- **Title:** `ProjectStoryCanvas` with a relative `project_root` (such as `work/lern`) stops with *FixturesNotBuilt* because node is started in the workspace with the build script's path relative to the old directory: `Cannot find module '...\work\lern\work\lern\.temp\canvas-fixtures\build-canvas-fixtures.mjs'`.
- **Charter:** 6. **Tester:** Rivet
- **Story:** no scenario covers this. The mockup template (`cdd_guidance/practices/ux/templates/claude_design/mockup.py`) writes `project_root = Path("{{project root}}")`, which invites a relative path.
- **Module and class:** `cdd_guidance/patterns/lern_domain_driven/practices/stories/model/claude_design/fixtures.py`, `LernCanvasFixtures.build` (`subprocess.run(["node", str(script), str(entry), str(out)], cwd=self.workspace)` with `script` and `entry` relative to the caller's directory).
- **Severity:** misleading message (the error blames the fixtures bundle; the real cause is the relative root). Low: an absolute root works.

## Steps

1. Build the project: `python C:\dev\_et\after-1-2-1\rivet\scripts\make_lern.py C:\dev\_et\after-1-2-1\rivet\work\lern`.
2. From `C:\dev\_et\after-1-2-1\rivet`, with `PYTHONUTF8=1`: `python scripts\render_lern.py work/lern` (`ProjectStoryCanvas(project_root=Path("work/lern"), ..., fixtures=LernDomainDriven().canvas_fixtures(Path("work/lern")))`).

## Expected

The canvas renders as it does with `C:/dev/_et/after-1-2-1/rivet/work/lern` (46 files), or the root is refused up front as not absolute.

## Actual

```
FixturesNotBuilt: The canvas fixtures bundle (work\lern\ux\design-canvas\version-1\project\fixtures\canvas-fixtures.js) could not be built, so the story canvas is not rendered:
CalledProcessError: ... Error: Cannot find module 'C:\dev\_et\after-1-2-1\rivet\work\lern\work\lern\.temp\canvas-fixtures\build-canvas-fixtures.mjs'
```

An empty `version-1/project/fixtures/` folder is left behind.

## Tier that should catch it

Unit (`fixtures_spec.py`) or the heavy `project_story_canvas_heavy_spec.py`: both pass absolute temp folders only.

## Also seen by

## Triage (Brush)

- **Result:** confirmed. **Severity:** misleading message (low: an absolute root works).
- **Reproduced:** from `C:\dev\_et\after-1-2-1\brush`, `render_lern.py work/lern2` stopped with `FixturesNotBuilt ... Cannot find module '...\work\lern2\work\lern2\.temp\canvas-fixtures\build-canvas-fixtures.mjs'`.
- **Cause:** `LernCanvasFixtures.build` (`cdd_guidance/patterns/lern_domain_driven/practices/stories/model/claude_design/fixtures.py`) starts node in its workspace with the script and entry paths relative to the caller's folder. That file belongs to the LERN pattern, which I do not own: **the root fix (resolving `self.workspace`, or the script and entry paths, before `subprocess.run`) goes to the person to assign.**
- **Flow:** B (`ProjectStoryCanvas` is a known area with unit and heavy specs). Failing unit example first in `project_story_canvas_spec.py`.
- **Fix in my files:** `ProjectStoryCanvas` refuses a relative `project_root` up front with `ProjectRootNotAbsolute`, naming the root and its absolute form, before anything is built (so no empty `fixtures/` folder is left either); the mockup template (`cdd_guidance/practices/ux/templates/claude_design/mockup.py`) now writes `Path("{{project root}}").resolve()`, so it no longer invites a relative root.
- **After the fix:** the same command stops at once with `ProjectRootNotAbsolute: The project's root work\lern2 is relative; give the story canvas and the pattern's fixtures builder the absolute root (C:\dev\_et\after-1-2-1\brush\work\lern2), such as Path(...).resolve().`
