# rivet-03 - A screen the UX map links to a scenario (not a story) gets no Stories panel beside it

- **Title:** A prototype screen whose UX-map screen names only `scenario_names` (or `step_names`) is placed on the Screens page with no read-only Stories board beside it.
- **Charter:** 6. **Tester:** Rivet
- **Story:** breaks the rule `story-panel-beside-the-screen` in `cdd_guidance/practices/ux/model/claude_design/story_canvas.md` ("Each screen's page also holds a separate, read-only Stories board to the right of the screen"). No story test scenario covers it.
- **Module and class:** `cdd_guidance/practices/ux/model/claude_design/story_canvas.py`, `ClaudeDesignStoryMap._stories_shown_on` (reads only `screen.story_links`) and `_add_context_panel` (returns when that is empty).
- **Severity:** wrong result (the screen's board shows no place in the story map; cosmetic for the reader, but the rule is broken silently).

## Steps

1. Build `work/lern` with `C:\dev\_et\after-1-2-1\rivet\scripts\make_lern.py`, then edit `work/lern/ux/ux.json` so screen `story-number-04` has `"story_names": []` and `"scenario_names": ["Story Number 04 › Customer orders the Plan03 plan"]`.
2. `python C:\dev\_et\after-1-2-1\rivet\scripts\render_lern.py C:/dev/_et/after-1-2-1/rivet/work/lern`
3. List `work/lern/ux/design-canvas/version-1/project/context/` and the boards of `canvas.json`.

## Expected

`context/story-number-04.dc.html`, placed beside `screens/story-number-04.dc.html`, with Story Number 04 opened to the scenario the screen shows.

## Actual

`context/` holds a panel for every other screen (01, 02, 05 ... 45) but none for 04; `canvas.json` has 44 screen boards and 43 "Stories" boards. The explorer still plays Story 04's first scenario on that screen, so the screen does serve the story.

The same screen also gets no thumbnail under Story Number 04 on the story map (`Main.dc.html` links thumbnails for 01, 02, 05 ... but none for 04; opened through Playwright, the card has an empty space where the others read "No screenshot"), so the explorer cannot be reached from that story's card (`one-thumbnail-per-story`, `only-thumbnails-link`).

## Tier that should catch it

Unit (`story_canvas_spec.py`): every spec screen links its story through `show_story`; none links a scenario or step alone.

## Also seen by

## Triage (Brush)

- **Result:** confirmed. **Severity:** wrong result (medium: the screen plays, but its board shows no place in the story map and the story's card has no way into the explorer).
- **Reproduced:** in `C:\dev\_et\after-1-2-1\brush\work\lern3` (Rivet's `make_lern.py`, screen `story-number-04` linked to `Story Number 04 › Customer orders the Plan03 plan` only): no `context/story-number-04.dc.html`, 43 Stories boards for 44 screens, no thumbnail under Story Number 04.
- **Cause:** `ClaudeDesignStoryMap._stories_shown_on` read only the screen's story links, and `ClaudeDesignStory.shown_screens` took step screens and story screens but never scenario screens.
- **Flow:** B (the canvas render is a known area: `project_story_canvas_heavy_spec.py` and `story_explorer_heavy_spec.py` render it for real). Two failing unit examples first in `story_canvas_spec.py` ("rendered with a screen that serves only a scenario of a story").
- **Fix:** `ClaudeDesignStory` answers every screen that shows it through a step, a scenario or the story itself (`_served_screens`, `is_shown_on`); `shown_screens` takes a scenario's screen at the scenario's first step, so its thumbnail opens the explorer there; `_stories_shown_on` asks each story of the map whether a screen prototyping the artboard shows it, and the panel holds the stories themselves rather than their names. `story_canvas.md` (`story-panel-beside-the-screen`, `one-thumbnail-per-story`) says so.
- **After the fix:** the same render writes `context/story-number-04.dc.html` opened on Story Number 04, 44 Stories boards, and a thumbnail under Story Number 04 captioned `Customer orders the Plan03 plan › the "Plan03" plan is in the catalog`. A screen linked by a step alone now also gets its panel.
