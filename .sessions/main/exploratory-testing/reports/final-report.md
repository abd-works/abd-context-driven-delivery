# Final report — release after v1.2.1, exploratory testing (2026-11-28)

**Scope:** `main` after `v1.2.1`: the seven themes in `coverage-themes.md`, which the person confirmed on 2026-11-28.

**Who did it:**
- Seven tester robots, one per charter in `charters.md`, each in its own sandbox under `C:\dev\_et\after-1-2-1\`.
- Five defect-fixing robots, each owning one area of the code and working on its own branch: Tack, Brush, Patch, Splice and Mender.

Every fixer's branch is merged into `main`.

## Outcome

| | Count |
|---|---|
| Defects reported | 46 |
| Fixed, each with a test seen failing first | 39 |
| Confirmed, but in code no fixer owns | 2 |
| Questions for the person | 5 |

| Theme | Tester | Defects | Fixed | Fixer |
|---|---|---|---|---|
| 1. A project's own patterns on a shared server | Sparky | 8 | 8 | Patch |
| 2. The chat bar when cdd goes down | Bolt | 6 | 4 | Splice, Patch |
| 3. Starting work from the Backlog and the board at once | Widget | 7 | 5 | Mender |
| 4. Deleting a session | Gizmo | 5 | 4 | Tack |
| 5. Board answers for a big board | Pixel | 7 | 6 | Mender, Tack |
| 6. Story canvas and explorer on a real project | Rivet | 7 | 7 | Brush |
| 7. Switching a practice off while work is under way | Cog | 6 | 5 | Tack, Patch |

Each defect file in `defects/` ends with its fixer's triage: severity, cause, fix and commit. Each tester's full account is in `reports/<robot>.md`.

## The worst defects, now fixed

- **Data loss on delete (gizmo-01):** deleting a session whose folder was a junction deleted the folder it pointed to, outside the repository.
- **Delete leftovers published (gizmo-04):** files a delete left behind were committed to main and pushed.
- **Half-started parents (widget-02):** starting a parent could stop halfway, leaving earlier children started and pushed and the failed child's idea where nothing could reach it.
- **Closed parents with open children (widget-06):** a parent with open children could be closed, so each child showed twice.
- **Port taken over (bolt-02):** a chat start stopped another program's web server on the cdd port and took the port.
- **Project pattern hooks (sparky-06):** a hook on a project's own pattern was installed but never ran.
- **One broken pattern (sparky-01):** a pattern that failed to import made every graph call, and the installer, fail.
- **Edits lost on re-render (rivet-04):** re-rendering the story canvas threw away the boards people had moved or added.
- **Fooled screen check (rivet-01):** the screen walk counted a value as shown when it appeared only in the scenario-name bar.
- **Oversized answers (pixel-02, pixel-04, pixel-07):** card tools answered up to 143,039 characters, past MCP's size limit. One spec now checks every card tool's answer, so a new tool cannot send a whole ticket again.
- **Slow board reads (pixel-05):** every board read grew with the square of the board's size. The overview on a board of 147 session folders went from 3.4 s to 0.5 s.
- **Lost practice switches (cog-05):** two practice switches made at once lost one.

## Confirmed, not fixed: no fixer owns the code

- **gizmo-05:** deleting a ticket that works in its own worktree commits and pushes, to origin, files reached through a junction in that worktree. The cause is in `space/kanban/ticket_checkout.py` and `space/repo`.
- **bolt-01:** an app reads "running" whenever any program holds its port, so Open never starts the real board. The cause is in `harness/apps/app.py`.
- **rivet-06, root cause; rivet-02, wording:** the doubled fixtures path and the missing-data message come from the LERN pattern (`cdd_guidance/patterns/lern_domain_driven/`). Brush guarded both from the UX side.
- **pixel-03, the rest:** the overview's progress commands repeat the absolute `session.json` path once per ticket. Shortening them changes what the chat bar sends (`harness/chat-ui`).

## Questions for the person

Each defect file holds the fixer's recommendation. Nothing was changed for these.

- **cog-03:** with every practice off, every practice's commands run. Should action commands be refused while no practice is on, or should the last practice be impossible to switch off?
- **bolt-06:** a health read was handed an answer kept from before a restart. Splice recommends dropping kept answers on restart, and dropping answers about the server's live state after about 30 seconds.
- **widget-01:** a new ticket takes over an existing branch of its name. Mender recommends refusing the name, as session names are refused.
- **widget-04:** `main` accepts child tickets. Mender recommends refusing `main` as a parent.
- **pixel-06:** which call should a robot use to read a big board? Mender recommends extending `board.overview` to name In progress, Done and children by name, and reading card text from the idea files.
- **Raised by Sparky:** a project with no `guidelines` list falls back to CDD's own list, so it also gets `cdd_claude_mod` and `cdd_web_domain_access`, the patterns for building CDD itself.
- **Raised by Tack:** a session holding a nested repository is now deleted with it. Should a delete refuse when that repository has commits that were never pushed?

## Walks for the person

These need a live Claude chat or Claude Design, which the robots could not reach.

- **Chat bar, theme 2:**
  - Press Reconnect while the cdd server is paused.
  - Press the restart button while another chat is open.
  - Open Kanban while another program holds port 8778.
- **Chat bar's Backlog, theme 3:** start an item from the session list in a real chat while the board is open.
- **Story canvas, theme 6:**
  - Play the explorer in Claude Design after a re-render over a canvas you rearranged.
  - Check that names written with `{{...}}` show on cards.

## What the robots learned about where risk stays

- **Many steps saved one at a time:** a board change made of several steps, each saved and pushed on its own, still has nothing that undoes the earlier steps if a later one fails. widget-02 now checks every child first; other paths that do several saves in a row were not tested.
- **`session.json` writes:** format and stage switches read and write the file the way practice switches did before cog-05 was fixed, and were not tested.
- **Project pattern code in other processes:** the hook server keeps a project's old pattern code until it restarts.
- **Session-delete specs:** `session_folder_spec` used to imitate Windows with fakes. The new heavy specs meet real junctions and read-only files.
- **Health reads start test runs:** a health read starts the scheduled heavy and e2e test runs. From a cdd home with no run history, reading health on a project inside this repository would start a run in the real checkout.

## Regression run

**Baseline:** there is none. No e2e run has ever been accepted, so nothing from `v1.2.1` exists to compare with. The scheduled runs in the main checkout keep at most 6 screenshots per sub-epic, too few to compare against.

So every step's screen was judged on its own. On 2026-11-29 the person accepted the three judged runs as their sub-epics' first baselines: maintain-tickets `run-2026-11-28-18-25-06`, steer-ticket-sessions `run-2026-11-28-18-26-29` and work-fidelity-outputs-on-board `run-2026-11-28-18-27-38`. Each sub-epic's `baseline.json` and accepted run are in `.sessions/local/e2e-test-results/` of the main checkout, so the next scheduled run is compared with them.

**Every browser story test passes: 155 of 155.**

| Sub-epic | Tests | Screens judged | Meets the intent | Misses |
|---|---|---|---|---|
| organize-ticket-hierarchy | 16 passed | none taken | | |
| maintain-tickets | 19 passed | 76 | 62 | 14 |
| steer-ticket-sessions | 27 passed | 5 | 5 | 0 |
| work-fidelity-outputs-on-board | 32 passed | 14 | 14 | 0 |
| guide-work-through-practices-on-board | 17 passed | none taken | | |
| see-work-on-session-board | 44 passed | none taken | | |

**The 14 misses are timing, not regressions.**
- **Screenshot taken too early (12):** each is a When step, photographed before its action settled. In three delete steps the pointer still rests on another item. Each next step's screen shows the right result.
- **Files app out of reach (2):** the step opens the Files app, which is outside the browser.

The fix is in the step capture (`space/kanban/app/tests/step-capture.ts`): take the screenshot after the action settles.

**Two things the judge flagged for a look:**
- **The story-map tile lags the validation report** (work-fidelity-outputs-on-board). After a violation is accepted, the report says 0 violations, but the tile stays red for one more step.
- **A refused delete may touch another ticket** (maintain-tickets). After the board refuses to delete `no-such-ticket`, `checkout-flow`'s activity time jumps from "27 days ago" to "just now". The test confirms no folder was removed, but something touched `checkout-flow`.

**Found while running:**
- **Most sub-epics take no screenshots:** three of the six sub-epics' browser tests capture no steps, which breaks the stories rule `every-step-captured`.
- **Screenshot paths too long:** this worktree's screenshot paths pass Windows' 260-character limit, so the comparison could not open them. The runs were judged from copies under `C:\dev\_et\e2e\`.

## Not run

- **Metrics gate:** its script (`metrics_gate.py`) is not in any checkout, so no fixer could run it.
- **Pre-existing failures, unchanged by this round:**
  - `story_map_edits_spec.py` (a missing fixture).
  - Six examples in the board's `tile-client.spec.ts` (commands now carry `format=markdown`).
