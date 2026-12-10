# Proposal: UX mockup guidance (claude_design) that makes an agent draw the screen

Date: 2026-12-10. Read: `cdd_guidance/practices/ux/ux.md` (mockup), `model/claude_design/story_canvas.md`, `claude_design.md`, `screen_walk.py`, `screen_artboard.py`, `rules/canvas_rules.py`, `rules/canvas_source_rules.py`, `harness/.context/ux/corrections.log`, the guidance page's `ux.json` and `GuidancePage.dc.html` (read only).

## What the canvas actually holds

- `GuidancePage.dc.html` keeps a table `STEP_SCENES` keyed by step id. Each scene is a list of panes, and each pane is `lines` of sentences (`["billing-report is open in its own worktree", 0, ""]`). `ux.json` step_states only pick a scene: `{"act": "none"}` or `{"act": "st-70d3c487-1"}`.
- The page has no `fromFixture(` and no call to `go(`: nothing it draws comes from the stories' fixtures, and pressing anything on it never moves the explorer.
- `walk.md` for version 4 shows Thens with nothing in Found and nothing in Missing (`Then the status row shows the failure icon in red beside the app icons`): the walk checked nothing there and reported no miss.

## 1. Why the guidance did not stop it

1. **The walk checks words, and only some words.** `StepValues` takes quoted text, amounts, codes, phones and example values; a Then with none (most Thens about icons, colours, open panes, selection) yields nothing to look for, so it passes silently. Where it does look, writing the step's sentence into a pane satisfies it. `every-action-changes-the-screen` compares text before and after an action, so a pane whose sentence changes per step passes that too.
2. **`every-scenario-has-a-state` rewards writing the scenario's name into the artboard.** `EveryScenarioHasAState` passes a scenario when `artboard.names(scenario.name)` finds the name in the artboard's text. That is word matching (against `graph-identity.md`) and it teaches exactly the fault: the table of names is the cheapest way to pass.
3. **Nothing says what a state is.** `states-on-the-steps` says where states live (`ux.json` step_states) and `positions-hold-no-data` says a position holds no example data, but no rule says the state is drawn product UI. `stop-when-fixtures-fail` allows "per-scenario states by hand" with the person's agreement and says nothing about what those states must look like, so a lookup table of sentences is within the letter. A position like `act` that only indexes a hand-written scene table defeats `positions-hold-no-data`.
4. **The guidance pushes toward production that does not exist.** `screen-files-from-production` reports every prototype file as a finding, `mounted-production-view` says to mount the production view "when the product already has" one, and step 10 says the screen is "the product's own markup". In a redesign or a new system the existing views are the old design, and the new ones are not built, so the agent is told its prototype is wrong and drifts to placeholders or old views rather than drawing the new design.
5. **The screen-to-explorer direction is not checked.** `explorer-drives-the-screen` describes `go` and "a press on the screen moves on to the next group", but `screen-follows-scenario` only checks that `go` is declared in `data-props` and that `props.scenario` and `props.step` are read. A screen that never calls `go`, like the guidance page, passes.
6. **No one looks at the screen.** Every check is on text. Nothing makes the agent or the person look at a rendered picture of a step before publishing, so a page made of sentences is never seen as one.
7. **The guidance is too long to find the essentials.** `story_canvas.md` is about 51 KB, and ux.md step 10 is one paragraph of a dozen instructions. The one fact that matters most (a state is the screen drawn as the step leaves it) was not in either until today, and there is no worked example of a right and a wrong state.

## 2. Proposed rules and changes

### New rules, ux.md, mockup Rules (beside `state-is-the-screen-not-the-steps`)

- **`prototype-first-while-the-design-moves`** — When the work is a new system, or a refactor that changes what the screens are, draw every screen with the prototype the UX map names (`prototype_screen`), and leave `production_views` empty and every screen's `view` blank until the front end for that design is built (`ux-front-end-code`). The views already in production show the old design, so mounting them shows the reader something the work is replacing, and judging the new screens against them pulls the design back to the old one.
- **`explorer-and-screen-move-together`** — The story explorer and the screen move as one: selecting a story, scenario, step group or example in the explorer puts the screen in that step's state, and acting on the screen (a press, a typed value, a link) calls `props.go` so the explorer selects the step group the action leads to. A screen that only follows the explorer reads like a slideshow, and one whose controls do nothing leaves the reader unable to tell whether the design supports the action.
- **`state-is-drawn-in-the-screens-regions`** — Each state changes the screen's own regions and controls, the ones the UX map names, and the controls a step links to in `step_keys` carry the state the step describes (`data-state="failed"` on the failure icon, an open sheet, a selected row). A state that adds a text panel, caption or note the product does not have is not a state, because the walk and the reader then see a description of the screen instead of the screen.
- **`look-at-the-screens-before-publish`** — Before publishing, open the walk's screenshots for the last step group of every scenario and say in the render summary what each shows; show the person a sample. Text checks pass a page of sentences; one look does not.

### Changes to existing rules

- **`screen-files-from-production`** (ux.md): add at the start: "This rule applies once the UX map says the design is built (`"design": "production"` in `ux.json`); while it says `"design": "prototype"`, the default, prototype files are expected and are not reported." Reason: the rule otherwise tells the agent its correct prototype is a defect. Code: `ScreenFilesFromProduction.check` returns nothing while the map's `design` is `prototype`.
- **`mounted-production-view`** (story_canvas.md, Prototype screens): change the opening to "When the UX map says the design is built (`"design": "production"`) and the product has a production view for the screen, mount that view…", and add "In a redesign, the existing view is the old design: draw the prototype (`prototype-first-while-the-design-moves`)."
- **`every-scenario-has-a-state`** (ux.md and `EveryScenarioHasAState`): replace the name match with links. A scenario has a state when the screen loads fixtures (`fromFixture`) or when `ux.json` keeps a `step_states` entry linked by path to a step of that scenario. Reason: a name match passes a list of scenario names and breaks on a rename.
- **`stop-when-fixtures-fail`** (story_canvas.md) and ux.md step 10: where hand-written states are allowed, add "each hand-written state is a set of the screen's own settings and data (which pane is open, which item is selected, the failure the status row shows, its colour), the same kind of value `fromFixture` returns, never text to print. The screen draws it with the same markup it draws a fixture with." Reason: today the permission has no shape, so a sentence table fits it.
- **`positions-hold-no-data`**: add "A position that selects a hand-written scene by a step's id is example data, reported as such." Reason: `act: st-70d3c487-1` hides a scene table behind a position.
- **`screen-follows-scenario`** (`ScreenFollowsScenario`): also require that the logic calls `props.go` (or `this.props.go`) at least once; report a screen that declares `go` and never calls it.

### The walk (`walk-before-publish`, `screen_walk.py`)

What it should fail:
- **Step echo.** A step group whose drawn text holds a step's sentence: after removing the step's quoted values and its keyword, 70% or more of the step's remaining words appear in order in one text block of the screen. Report `Story › Scenario › step: the screen writes the step's sentence instead of drawing it`, and `publish_at` refuses it (no accept by name).
- **Unchecked Then.** A Then that yields no value and links no control is reported as `not checked`, not left blank, and `publish_at` refuses while any remain. Fix by linking the Then to the control or region that shows it in `ux.json` (`step_keys`), with the state it shows.

What it should check instead:
- **Controls in their state.** For each Then linked to a control or region on the UX map, the element for that control (`data-control="<control path>"`) is drawn and visible, and its `data-state` equals the state the UX map gives at that step (red failure icon: control `failure-icon`, state `failed`). This checks the UI, not the words.
- **Acting moves the explorer.** For each When linked to a control, the walk presses that control in the explorer and checks the explorer moved to the next step group and the screen equals what selecting that group directly draws (`explorer-and-screen-move-together`). A control that does not move it is reported by name.
- **Screenshots.** Save one screenshot per step group into the version's `walk/` folder and link each from `walk.md`, so `look-at-the-screens-before-publish` has something to look at.

### ux.md step 10: shorten and lead with the essentials

Open step 10 with four short lines before the rest: (1) a state is the product screen at that step, drawn from fixtures; (2) prototype first while the design moves; (3) explorer and screen move each other; (4) walk, look at the screenshots, then publish. Add one worked example to `story_canvas.md` showing a wrong state (a pane with "the status row shows the failure icon in red") beside the right one (the chat bar with the icon drawn red, `data-state="failed"`).

## 3. Other large areas of error, ranked

1. **Hand-written state tables at scale.** One page, 400+ step states, no fixtures, written in one pass by an agent. Nothing caps or samples them, so one wrong pattern is repeated hundreds of times before anyone sees it. Proposal: when states are hand-written, render and show the person the first scenario's screens before writing the rest.
2. **Silent passes in the walk.** A blank Found and Missing reads as passing. Every check that finds nothing to check must say so (`not checked`), across the walk and the canvas rules (`ported_canvas` returning `None` also makes every canvas rule find nothing without a word).
3. **Word matching in canvas rules.** `EveryScenarioHasAState` (`artboard.names`) and the walk's text search both join by words. Each place should join by path and control identity, as `graph-identity.md` requires.
4. **Production pressure in a redesign.** Besides the rules above, `story_canvas.md` keeps `move-prototype-assets-into-production` and `production-beside-prototype`, which assume production is the target now. Gate both on `"design": "production"`.
5. **Scope and hand-drawn artboards (two corrections today).** Widening `scope` to every epic and hand-drawing a GuidancePanel artboard both came from not following "screens go through `ux.json`, drawn by `render_story_canvas`". A canvas rule should report an artboard on the canvas that no screen of the UX map names.
6. **`explorer-is-also-a-window` mixes fidelities.** It asks the mockup to build a production pane view wired to `Session.select`. In a prototype-first design that belongs in `ux-front-end-code`; at mockup, the canvas explorer and the screen syncing through `go` is enough. Move it, or gate it on `"design": "production"`.
7. **Guidance length.** `story_canvas.md` at 51 KB means the agent reads the mechanics (bundles, React shims, container queries) and misses the purpose. Split it: a short "what a canvas must show" page that is always given, and the mechanics given only when a step needs them.
