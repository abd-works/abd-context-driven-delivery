# Pike — charter 4: story explorer class boxes dock, open side by side, and filter examples

**Build under test:** `C:\dev\abd-context-driven-delivery-hardening\build-under-test` (main at 16e09201d), read only.
**Sandbox:** `C:\dev\_et\release-2\pike\work` (CDD_HOME `C:\dev\_et\release-2\pike\cdd_home`), page served on 127.0.0.1:9041.
**Notes, scripts and screenshots:** `C:\dev\_et\release-2\pike\work\notes.md`, `make_explorer.py`, `drive.py`, `p1.py` ... `p10.py`, `shots\`.

## How it was run

- Test data (`make_explorer.py`): the Paradise linked-terms fixture (`linked_terms_project.py`: Cart, Line, Choose Plan with Pick a cart) plus a chain of 9 classes linked by 8 associations (Customer -> Account -> Wallet -> Voucher -> Plan -> Device -> Carrier -> Network -> Tower), a story Upgrade Device with a two-row device table and a scenario outline of 6 examples (one with a very long name), and a class with a very long name and member.
- The graph was read with the build's `Graph.load_working_copy`, the explorer rendered with `GraphCanvas(...).canvas().files()` (the canvas path the heavy and e2e specs use), and run in headless Chromium through the e2e spec's own runtime stand-in (`explorer_in_browser.py`), driven with Playwright at 1600x900 and 1600x700.
- `CanvasFixtures` is not part of the stand-in, so outline rows would not show; I added a stand-in `CanvasFixtures.scenarios` that names rows `"<outline>: <row>"`, as the canvas fixtures bundle names them. Everything else ran unchanged.
- No cdd server was needed: the explorer page is static and reads `graph.js`. `ux.render_story_canvas` itself was not called (wren-01 reports it failing on MCP).

## Defects (all assigned to Lathe, UX)

| File | Card | Severity | In short |
|---|---|---|---|
| `pike-01-association-chain-stops-after-one-hop.md` | 9f70fc670395 | wrong result | Cards exist only for classes a step names and their direct associates; Account's box shows Wallet but cannot open it. Following associations stops after one hop. |
| `pike-02-long-class-name-pushes-close-out-of-box.md` | 3ff46bddb08d | cosmetic | A long class name sets the box's content to 543px in a 360px box; the × is out of sight. |
| `pike-03-term-linked-to-line-opens-cart.md` | 6505aac06a4b | question | A step's term the markdown links to Line opens Cart, because the word links to Cart more often elsewhere. |
| `pike-04-new-box-opens-out-of-sight.md` | f5a8a4bfb0bd | misleading | Once the dock is full, a new box opens past the edge and the dock does not scroll to it; the click seems to do nothing. |
| `pike-05-box-drags-wider-than-dock-and-keeps-it.md` | 39bd590fd654 | wrong result | A box drags to any width (3240px in a 1600px dock), its edge goes out of reach, and reopening keeps the width. |
| `pike-06-story-examples-miss-rows-not-beside-a-term.md` | 5869d2ffbdc4 | wrong result | A story's example row not written beside a linked term never shows; a Then naming new phone shows old phone "in this step". |
| `pike-07-reset-leaves-boxes-on-old-step-unfiltered.md` | 350d7db16296 | wrong result | After Reset, open boxes still say "in this step" for a step no longer on show, and show all 6 outline rows. |

Worst: pike-06 (the Examples section names the wrong step's example under "in this step") and pike-01 (the charter's main walk, following associations, stops at the second box).

## What worked as promised

- The dock opens below the tree and the screen (tree bottom 650, dock top 660 at 900px high; 450/460 at 700px), never among the stories; the page stays as wide as the window with 7 boxes (the dock scrolls, scrollWidth 2584).
- Boxes open 360px wide, the next to the right; opening a class already open keeps one box in place; × closes one box, the last × closes the dock.
- Box edge drag: +140px gives 500px and moves its neighbours; the floor of 240px holds. Dock divider: +100px gives 340px; floor 80px and ceiling window-less-160px hold.
- Sections read Language, Examples, Model in that order; folding Examples folds it in that box only.
- Example filtering on the 6-row outline: the scenario shows all 6 rows; each row picked shows only that row ("for medium", "for huge", the long-named row); an outline step with a row on show shows only that row "in this step"; Play next moves boxes to the new step.
- The In scope only filter empties a box whose class the step does not use, saying so.

## Confusing, not reported

- Every open box follows the latest pick: a Customer box opened from Upgrade Device reads "No examples of Customer in Choose Plan" once Choose Plan is picked. This matches "Examples are filtered by what was clicked", but a person may expect each box to keep the story it came from.
- Customer's box lists all six rows of Upgrade by storage because the outline's When names customer (the outline's rows are added for every class its steps name, as `example_tables.py` says).
- With the filter on, Account's Examples say "in Upgrade Device, since this step names none" while its Model says "No member of Account used in this step": two scopes in one box.
- A six-column outline table in a 360px box clips its first header to "scenaric" (noted inside pike-07).
- My own test data first wrote operations with no `----` divider; the DDD reader then reads no operations at all, silently. That is the documented format, but nothing warns.

## Not reached, and where the risk still is

- The real Claude Design runtime: everything ran in the e2e stand-in. Differences in its event handling (pointer capture during drags, `sc-for` redraws, scroll position kept across redraws) are untested; pike-04 and pike-05 may look different there.
- `CanvasFixtures` was stubbed; whether the real fixtures bundle names outline rows `"<outline>: <row>"` for every outline (and placeholders `${...}`) is not checked here, and if not, the row filter fails silently.
- A step that links two different classes with the same word (pike-03), terms that invoke operations rather than link (`invokes`), and classes from Clean Engineering models (`participants`) rather than DDD were not driven in the browser.
- Starting from a linked hash (`#story=...&step=...`) or a saved localStorage link with boxes open, and two browser tabs, were not tried.
- Touch input and windows narrower than the explorer's 1100px minimum were not tried.
