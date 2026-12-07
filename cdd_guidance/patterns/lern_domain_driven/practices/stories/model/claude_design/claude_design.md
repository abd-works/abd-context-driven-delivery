## Overview

LERN's part of the Claude Design channel: the fixtures bundle a canvas screen runs. `LernCanvasFixtures(workspace).build(story_names, out_file)` bundles the shared stories (`*.story.shared.ts`), their example fixtures (`*.examples.ts`), the in-memory domain repositories, and dev mode's seed overlay (`test-utils/seed-overlay/seed-pastes.ts`) into one browser script, `CanvasFixtures`, written to the version's `project/fixtures/canvas-fixtures.js` under the UX practice's root, `<ux root>/design-canvas/`. Node-only modules (`*-node`, lowdb, Node built-ins, vitest) are stubbed, so all generic TypeScript runs in the browser.

---

## The story runtime it needs

The bundle replays each scenario through the project's own step library, `test-utils/story-test/`, by installing a story host that records each scenario's Givens and Whens instead of running them. The LERN pattern ships that runtime as `templates/test-utils/story-test/story-test.ts`; copy it into the step library folder when the project has none. `check` checks the contract (`StoryRuntimeContract` in `story_runtime.py`) and stops with `StoryRuntimeMissing`, a `FixturesNotBuilt`, naming each missing piece; `build` runs it before it writes anything, and the UX practice's `render_story_canvas` runs it before it reads the knowledge graph, so a render that cannot build its fixtures stops at once:

- `story-test.ts` exports `installStoryHost`, `withIdentifiedStory`, and `storyBindings`; with `bindEntered` too (the pattern's runtime has it), a When's screen shows what the When enters.
- The host's `it(name, fn, steps)` is given `{ whens }`, the When steps that Then runs before its body. Without them a screen past an action would show the Givens alone.
- `scenario.identified(identity, outline)` registers a scenario call by the identity its `// id:` comment carries, and the host's `describe(name, fn, place)` is given that identity and an outline row's place. `shareStory.identified(identity)` does the same for a story call, and `withIdentifiedStory(identity, bindings)` plays the story by it. The build writes each identified call that way in the copy of the shared story file it bundles, so the bundle never finds a story or a scenario by its name.
- `repositories.ts` beside it exports `domainRepositories()`, the in-memory repositories the bundle resets and replays onto.

A bundle built without any of these still loads, but its fixtures skip every action and hand the screens nothing, and nobody can tell from the canvas; stopping names what to fix.

## What a screen gets

Every story and scenario is named by the identity its call carries in the shared story file (`shareStory('Order Plan', () => {  // id:st-ordpln`), which the build reads; a scenario call that carries none cannot be loaded. An outline's rows, which its one call runs, are told apart by their place among its rows. Two scenarios written with one name are two scenarios: each plays its own steps.

- **`load(story, scenario, actions, row)`** — By the story's and the scenario's identities, and the row's place (-1 for none): empties every repository and replays that scenario's Givens and its first `actions` Whens through the real story runtime, then binds what the next When enters; resolves to the repositories they filled.
- **`scenarios(story)`** — The scenarios of the story whose identity is `story`, each as `{ id, name, row }`: the identity its call carries, the name it ran under, and an outline row's place (-1 for none), for the screens' picker and the explorer's outline rows.
- **`examples`** — Every example fixture export by name: outline rows, entered and expected values, refusal messages.
- **`pasteFor(path)`** — Dev mode's seed paste for a screen path, its `{unique}` values filled.
- **`repositories()`** — The in-memory repositories, for a screen opened before any fixture loads.

## What the explorer's Test button gets

`build` bundles the same entry a second time, to `canvas-tests.js` beside `canvas-fixtures.js`, as `CanvasTests`: vitest resolves there to `canvas-expect.mjs`, a real `expect` made from `@vitest/expect` and chai, with spies and a faked `Date` on `vi` (any other `vi` call fails by name). It adds about half again to the bundle, so the screens' bundle keeps the no-op `expect` and the story explorer loads the test build only when a reader presses Test.

- **`test(story, scenario, row)`** — By identities and the row's place, as `load`: runs the scenario's Thens as vitest runs them, through a second story host that runs each `beforeEach` and `it` body instead of recording it: each Then from empty stores, after the Givens and the Whens before it. Resolves to each Then, `{ step, place, passed, message }`, place being its place among the scenario's steps, counted from 1, by which the explorer finds the step it checks, the message the failing assertion's own. The screens' bundle refuses with `CanvasBuiltWithoutExpect`, since its `expect` would pass every Then.
- **`canTest`** — True in the test build only.

## Rules

- **`runtime-before-fixtures`** — Give the project the LERN story runtime before building the bundle: when `build` stops with `StoryRuntimeMissing`, copy or merge the pattern's `templates/test-utils/story-test/story-test.ts` into the step library and export `domainRepositories()` from `repositories.ts`, then build again. Never edit the generated entry to get past the check; the screens would draw fixtures without the scenario's actions.

- **`signed-in-from-the-examples`** — A screen that needs the signed-in customer or their cart loads it with the identity the example fixtures sign in with (for example the example customer profile's id), through the repositories' own `load` operations. Do not read repository storage directly.
- **`rebuild-with-the-stories`** — Rebuild the bundle whenever stories, examples, or domain code change, and republish it with the canvas; a stale bundle replays old Givens.
- **`when-names-what-it-enters`** — A When where the Customer enters something names it as the step's third argument, `enters`, the objects it binds by name (`when('the Customer registers valid credentials', register, () => ({ credentials }))`). The When binds them and then acts, so its body reads them through `ctx`; the canvas binds them before the When runs, so the When's screen shows and types what the Customer enters and a press applies them. A scenario then stays written the natural way, with the entry in its When, not moved into a Given.
- **`no-new-fixtures-for-the-canvas`** — The canvas uses the stories' fixtures only. When a screen needs data no scenario sets up, the story is missing a scenario: add it there.
