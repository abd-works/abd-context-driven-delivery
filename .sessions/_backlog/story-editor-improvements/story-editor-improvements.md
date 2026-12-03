# Story Editor Improvements

Part 2 of Integrate Stories With The Canvas Explorer, split off on 2026-11-30: playing a story's UI steps on its screen, test results kept with the canvas, and editing the story map from the canvas and the Story UI editor. Part 1, running the Thens on the canvas and a Test button with pass or fail on each scenario, is a card on the chat of the ticket cached-knowledge-graph-that-filters-never-rebuild; the backlog item itself was deleted, and its full plan is in git at commit 96e283b7d.

## Epic: Build Design Canvas Screens

### Story: Play A Story's UI Steps On A Screen <!-- id:st-85ww3c -->
- Build a small `page` facade over the DOM (`getByRole`, `getByLabel`, `click`, `fill`, `expect(locator)`), with `@testing-library/dom` underneath, and alias `@playwright/test` to it at bundle time.
- The hard part: Playwright files seed through `*-node` repositories and `startMyParadise`, so they must be split before their UI steps can run alone. That may change how those files are written, which needs its own decision.
- The same driver solves typing scenario values into a mounted screen (Type Scenario Values Into A Mounted Screen, [Sync Design Canvas With Production](sync-design-canvas-with-production.md)), so build it once.
- A detached screen is tested against the same story as production.

### Story: Package End-To-End Results With The Canvas <!-- id:st-k0e6tt -->
- Read the end-to-end JSON at package time into a `results.json`, tied to the bundle hash of the run. End-to-end output exists at `.sessions/<release>/e2e-test-results`; `scripts/end-to-end.mjs` takes 20 to 30 minutes per sub-epic, so it cannot sit behind a button.

### Story: Label Stale Test Results <!-- id:st-0erwtk -->
- A result is stale when the bundle hash differs from the run's, and is labelled so.

## Epic: Connect Sessions Across Channels And Apps

### Feature: Change Stories From Canvas And Story UI

**Done means.** A story added in story-ui appears on the next map refresh, and edits from the canvas and from story-ui end in the same story code.

**Decision first: the source of truth.** LERN loads stories from TypeScript story code, the canvas rule `map-mirrors-drawio` says the latest drawio wins, and story-ui keeps its own Mongo copy. Recommend story code; it changes `map-mirrors-drawio` and needs a CDR. A canvas sends commands ("add story X under Y"), never a diff of the picture: the Stories practice does not sync an edited diagram back into the story map. A published canvas has no network, so it cannot call story-ui directly.

**What exists.** `abd-works/story-ui` (React 19, Express, MongoDB, zod): more than 30 REST operations to add, remove, reorder and move epics, stories, increments, scenarios, steps and examples, behind a `StoryMapRepository` interface; dependency-free drag and drop; 171 tests reported green on 2026-08-05; no comments.

### Story: Refresh Map Artboard From A Data File <!-- id:st-5l2j8y -->
- Draw `Main.dc.html` from a `project/data/story-map.json`, so an update publishes one data file instead of a whole new version. Cards drawn by `sc-for` cannot be dragged one at a time in the editor; decide whether people hand-edit the map.

### Story: Save Story Map To Story Files <!-- id:st-j4m9i8 -->
- Add a `StoryMapRepository` adapter over the CDD story graph in place of Mongo, mapping between the two schemas (story-ui uses node ids and increments; CDD uses `Step` nodes and `ands`). A story added in story-ui appears on the next map refresh.

### Story: Comment On A Story In Story UI <!-- id:st-ziw08u -->
- Add comments to story-ui, keyed by the same nodes the canvas comments name. Requested 2026-11-10 ("native claude markup panel"): a comment goes straight to Claude for processing; later reuse it for a class editor and a realization editor.

### Story: Rearrange Stories Inside The Canvas <!-- id:st-b76e2o -->
- Mount story-ui's `StoryHierarchyView` in the canvas, only after Phase 0 of [Sync Design Canvas With Production](sync-design-canvas-with-production.md). Needs a transport standing in for REST (the `db` capability is the candidate, unverified) and React 19 on 18. Do not rebuild drag and drop by hand in `.dc.html`.

## Epic: Author Story Maps

### Story: Place Notes On The Story Map
- A person places notes anywhere on the Story UI editor's map, as on a canvas, beside the nodes they are about.
