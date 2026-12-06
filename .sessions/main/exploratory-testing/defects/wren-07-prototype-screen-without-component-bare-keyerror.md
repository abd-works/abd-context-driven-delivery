# wren-07: a `prototype_screen` fact with no `component` stops the render with a bare `KeyError: 'component'`, naming neither ux.json nor the fact

**Charter:** 8
**Tester:** Wren
**Story:** no scenario covers this. Charter 8 aim "a map missing one of those facts failing without naming it"; the render names its other stops (`UxMapNotFound`, `UxMapUnreadable`, `FixturesNotBuilt`, `ScreenNotOnUxMap`) with the file and what to do.
**Module and class:** `cdd_guidance/practices/ux/model/claude_design/map_configuration.py`, `CanvasConfiguration.prototype_screen` (`fact["component"]`).
**Severity:** misleading message.

## Steps

1. Project `C:\dev\_et\release-2\wren\work\noviews` (copy of `test-area/pml-web`), `ux/ux.json` with a `prototype_screen` that has `file`, `needs`, `head`, `inputs`, `root_class`, `size`, but no `component` (as a person filling in `templates/claude_design/mockup.json` might leave it).
2. Render through the session's Ux `render_story_canvas` (driver `C:\dev\_et\release-2\wren\tools\render.py <project>`; MCP blocked by wren-01, where it would come back to the agent the same way).

## Expected

A refusal like the render's other ones: "ux/ux.json's prototype_screen names no component: name the component the prototype's .dc.html is drawn under, then render again."

## Actual

```
KeyError: 'component'
```
from `map_configuration.py`, in `ProjectStoryCanvas._configured`. Nothing says which file or fact. (By contrast a `file` that is not there gives `FileNotFoundError ... prototype\missing-card.dc.html`, which at least names the file, though not the fact that named it.)

## Tier that should catch it

Unit: a `CanvasConfiguration` spec with a prototype screen fact missing each required field. Today's specs build the fact complete.
