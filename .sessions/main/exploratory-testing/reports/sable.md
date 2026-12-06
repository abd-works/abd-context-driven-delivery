# Sable - charter 7: the design canvas is built from the story tests, fixtures and production views, and follows their changes

**Build:** `main` at `16e09201d` (`C:\dev\abd-context-driven-delivery-hardening\build-under-test`), read and run only. **Sandbox:** `C:\dev\_et\release-2\sable\work`, `CDD_HOME=C:\dev\_et\release-2\sable\cdd_home`, ports 9071-9074. Notes of every try: `C:\dev\_et\release-2\sable\work\notes.md`. Nothing was published outside the sandbox: every `publish_at` used a `https://local.invalid/sable/...` address and only wrote `versions.json`.

## What I tested

The canvas was rendered in-process through `ProjectStoryCanvas(...).render()` with `LernDomainDriven().canvas_fixtures(root)`, the same pipeline `ux.render_story_canvas` runs on MCP (the MCP path itself was blocked by wren-01 when I started). The UX rules were run through `SchemaRuleRun` over the graph.

- **Test data** (`work/pml-copy`, a copy of `test-area/pml-web` in its own git repository). The copy holds only markdown stories and `ux.json`, so I added a small LERN project:
  - the story runtime (`test-utils/story-test/story-test.ts`, `repositories.ts`);
  - a Cart domain;
  - two shared stories: View Cart, and Apply Voucher (a three-row outline plus an unknown code);
  - a production `CartView` with `cart.css`;
  - `src/canvas-views.tsx` with `canvasRoutes` and `canvasNavigation`;
  - `production_views`, with a `view` and `state` on two screens.
- **Fixtures bundle:**
  - a bare copy with no runtime;
  - a syntax error in a shared story;
  - a Given that throws;
  - a scenario with no shared story;
  - a fixture value changed.
- **Mounted production views:**
  - the bundle and `screen-sources.json`;
  - an import from the UX folder;
  - CSS scoping probed with `not`, media types, `dvw`/`vmin`, `html:has()` and `@keyframes`.
- **Screen walk:**
  - a step's words changed;
  - an example table row changed;
  - typed input values;
  - missing values.
- **Publish refusal and versions:**
  - `publish_at` with misses, with accepted misses, with an empty walk and with a stale walk;
  - a later render after a publish;
  - a failed render after a publish.
- **SliceLinks:** `ux.json` converted to the graph-slice form, with a state on one step. Then:
  - the step reworded;
  - a step inserted above it;
  - its scenario renamed;
  - its story file moved and moved back.
- **The canvas in Chromium** through Playwright on port 9071, to check thumbnails and network requests.

## What works

- A bare copy stops with *StoryRuntimeMissing*, which names both missing files.
- The walk follows changes to step words, example table rows and fixture values.
- A syntax error stops with *FixturesNotBuilt* and leaves an unpublished version untouched.
- A published version is never changed by a later render; the render goes to the next version.
- `publish_at` refuses when the walk it is handed has misses.
- Basic CSS scoping works: rules are scoped to `.canvas-mount`, `vw` becomes `cqw`, and width media queries become container queries.
- SliceLinks handles two cases correctly:
  - A step reworded in place is re-linked by its place, the state is kept, and `ux.json` is rewritten with the new id.
  - A renamed scenario leaves the link stale and reports it.
- `every-scenario-has-a-state` reports a scenario that has no screen state.

## Defects

| File | Card | Severity | In short |
|---|---|---|---|
| `sable-01-scenario-without-fixture-walks-clean.md` | 931b2afe9c6c | wrong result | A scenario with no fixture, or a Given that throws, walks clean. The screen stays on "Loading the scenario..." and can still be published. |
| `sable-02-scoped-css-drops-or-misses-rules.md` | 36948da536b9 | wrong result | Scoped CSS drops `not` and media-type queries, leaves `dvw`/`vmin` relative to the window, and kills `html:has()` body rules. `@keyframes` are left unscoped. |
| `sable-03-failed-render-leaves-new-version.md` | 3903535e40fe | wrong result | A render stopped by *FixturesNotBuilt* after a publish still creates version-N+1, holding the old walk. |
| `sable-04-positions-rule-flags-mounted-view-page.md` | 92bb0bc185ec | wrong result | `positions-hold-no-data` flags the `page` state of every mounted screen, the shape the template itself writes. |
| `sable-05-view-bundle-from-ux-folder-traced-to-production.md` | d23b4f6723f6 | wrong result | Prototype code imported from the UX folder is bundled, traced to production, and passes `screen-files-from-production`. |
| `sable-06-missing-screenshot-drawn-as-broken-image.md` | 594aab2b2658 | misleading message | A screenshot the version does not hold is drawn as a broken image (41 requests answered 404). Nothing reports it, and `ux/shots` is never copied into the version. |
| `sable-07-publish-at-trusts-any-walk.md` | c5cb5ee857b7 | wrong result | `publish_at` trusts whatever walk it is handed: an empty walk publishes a version whose `walk.md` lists 96 misses. |
| `sable-08-relink-by-place-lends-state-to-inserted-step.md` | 11b493237a08 | wrong result | A step inserted above a linked step takes the screen's state by place, though the linked step kept its words. |
| `sable-09-moved-story-file-drops-screen-states-for-good.md` | d4a274ef47ff | wrong result | A story file moved to another folder counts as deleted. Its states are dropped from `ux.json` for good, and moving the file back does not restore them. |

All nine cards are assigned to Lathe.

## Seen but not filed

- **Typed input values.** The walk does not read an input's value as text, so a When step that types "ALL10" reports ALL10 as missing.
- **Fixture source.** `screen-sources.json` records the fixtures as coming "from tests/.context", not from the shared story files that built them.
- **The render writes source files.**
  - It rewrites `ux/ux.json`, which sable-09 makes dangerous.
  - It writes the project's `.context/graph.json`.
  - The summary mentions neither.

## Confusing

- **No browser run.** The Claude Design runtime (`support.js`) is not in a version, so a `.dc.html` page cannot run on its own in a browser. It shows raw `{{...}}` text and fails with "Cannot read properties of undefined (reading 'Fragment')". Screens can only be checked through `screen_render.cjs`, the walk's own renderer, so the walk and the check share their blind spots.
- **First action never compared.** The walk skips each scenario's first action (`opens`). A wrong value on the opening screen is never compared.
- **No publish tool.** No MCP operation records a publish. An agent has to write Python to call `publish_at`, and the story test itself calls it with an empty walk (sable-07).
- **No step identities.** Steps of a plain scenarios file carry no `step_identity`, so every re-link falls back to place (sable-08).

## Not reached

- `ux.render_story_canvas` through a real cdd server on MCP (blocked by wren-01 at the start, and not retried).
- `accepted_misses` in `keep_one` mode.
- Two renders running at the same time.
- A real Claude Design import of a version.
- Prototype (ported component) screens mixed with mounted screens in one map. Wren covered part of this.

## Where the risk still is

- **SliceLinks.** It writes back to the source `ux.json` on every render, and matches by place with no check of the step's words. Ordinary edits (inserting a step, moving a folder) silently move or lose hand-written screen states.
- **The publish gate.** The publish refusal is the only gate between a broken canvas and a published one, and it can be passed in three ways:
  - with no fixture (sable-01);
  - with any walk object (sable-07);
  - with a missing screenshot (sable-06).
- **CSS scoping.** It is a text rewrite with known gaps (sable-02). Real production stylesheets with modern queries are likely to break the mounted screens in ways the walk, which checks text only, does not see.
