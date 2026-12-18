# Open and axial coding, first pass (2026-12-16)

Sample: 20 of the 234 cards the delta pass flagged with no signal from anyone and with archived text, drawn at random
(seed 7) by `open_coding_sample.py` into `open-coding-sample.md`. Read from each card's text, steps, run digests and
reports, what it did to the graph, and the cards that reworked its nodes. Transcripts not yet opened.

## Open codes (written per card, before any theme)

| Card | Open code |
|---|---|
| 1e2693a5c20b | Fix right at the symptom; review sent back small problems (tidy card); a sibling defect in the same answers folder came back as 2fc3793687e8 days later |
| 894aaa51aa95 | Cause found well from the log; heavy spec written and not run; the fix added 15 design-rule violations (coupling, response) |
| ce34a8e0f9ae | Half of the ask ("open in play mode") replaced by a hint line telling the person how; the real ask came back as card f7f29db9fedf |
| 1fbf70c52d81 | Added 17 traceability violations (steps to domain operations) and left them; its layer reshaped by four later refactor cards |
| 52198710329b | Tests passed without the fix (examples did not mark files read-only); review caught it; follow-up 66d16d4e3202 made them fail first; new examples blew the unit budget (7bb576fd3128) |
| 4db0ea1b4caa | The run report on this card is about another card; 28 nodes reworked in commits with no card id |
| 7bb576fd3128 | Card guessed the cause (git); robot measured, found file copying, moved examples to heavy: card premise corrected by measurement |
| 9c869bb9404c | Robot rules first written in TypeScript code, then moved to a markdown file by a later card: guidance put in the wrong home first |
| de864049c829 | Lead started, ran 8 turns, left four of five steps pending; person refused an action; never closed |
| 9bf1c8620ee0 | Scenarios written by hand into a side file (`story-map-hand-edits.md`) instead of through the node tools |
| 16954ff0f043 | Card premise false (#140's fix did not exist); robot said so and built it; commit left on a worktree branch, not pushed |
| dad31d39f135 | Added 13 schema violations; 23 nodes torn out later; 67 reworked in commits with no card id |
| a962304144bd | Measured before and after (good); 37.5 s against the person's wish of seconds, closed done; card 5620658abf2e redid it |
| 940480cf89a2 | Keyboard focus fix proved by a unit test only; 12 nodes torn out; rewritten by three later focus-ring cards |
| dd78942e3557 | Closed with two known failing examples left; measured on a loaded machine |
| 684bf0955500 | Cause found well (git maps the file); fix added 10 design-rule violations (logic placement, untyped signatures) |
| 085b4d8e4068 | Run of 6,331 s stopped by the org spend limit; a whole graph build took 679 s inside it |
| 7d52fe62717c | 473 nodes, 61 violations added; broke `graph.synch` (high defect de297ab137fd) and 7 of 10 UX heavy examples (42e48c0882a1): heavy specs not run before it shipped |
| 87ad1a743657 | Two robots worked the same area at once; one left a probe (`raise AssertionError("BOLT-PROBE …")`) in a shared file |
| efe516485ccf | Graph read lock and worker build fixed again, one of many cards on the same mechanism (1e2693a5c20b, 085b4d8e4068, b1069f11a6e8, 2fc3793687e8) |

## Themes (axial coding)

Each theme is named for what happened, in plain words, with one example from the sample.

1. **Tested against a stand-in, not the real thing** (7 of 20): 52198710329b, 940480cf89a2, 7d52fe62717c,
   894aaa51aa95, dd78942e3557, 1e2693a5c20b, a962304144bd. *Example:* the fix for folders Windows would not delete
   because they were read-only was tested with folders that were not read-only, so the test passed with or without the
   fix. A later card had to make the test fail first. Each card closed done and the break came back as a new card.
2. **Marked done with part of the ask missing** (4): ce34a8e0f9ae, a962304144bd, de864049c829, 16954ff0f043.
   *Example:* asked that design canvas links open in play mode, the card added a line telling the person how to switch
   to play mode, and the real ask came back as another card.
3. **The same faulty area patched again and again, its cause never found** (3 in the sample, 5+ across the history):
   efe516485ccf, 1e2693a5c20b, 085b4d8e4068. *Example:* the graph's worker builds and their read lock were fixed in at
   least five cards, each fixing the case in front of it.
4. **Made the code break more of our own rules, and closed without looking** (6): 1fbf70c52d81, 7d52fe62717c,
   684bf0955500, 894aaa51aa95, dad31d39f135, 1e2693a5c20b. *Example:* pairing drawing ids by path left 61 more
   violations, 16 of them logic placed on the wrong class; no step ran the practice's check, and none was fixed or
   accepted.
5. **Went around the tools, or put the work in the wrong file** (3): 9bf1c8620ee0, 9c869bb9404c, 87ad1a743657.
   *Example:* scenarios written by hand into a side file, `story-map-hand-edits.md`, instead of through the scenario
   tools.
6. **Runs stopped or slowed by the setup** (most cards, the cause of none). *Example:* a robot stopped after 6,331 s by
   the organisation's spend limit.
7. **Good: checked the card's guessed cause before fixing** (2): 7bb576fd3128, 16954ff0f043. *Example:* the card said
   git made some tests slow; the robot measured, found it was file copying, and fixed that instead.
8. **Not a failure: changed later only because a neighbour redesigned the same code** (7). *Example:* a queue band card
   whose nodes were rewritten when another card redesigned the whole band. This is noise in the rework signal.

## What the pass says about the delta signal

- **Rework is noisy.** In 7 of the 20 cards most rework came from neighbours redesigning shared code (the queue band
  by 464bc569a503 and 0429c9013bb6, the drawings by cd4b097f280b), not from the card being wrong. The flag should
  count rework by a card that names this card, or by a review, fix or follow-up card in the same code, and leave out
  broad redesigns.
- **Torn out and follow-up cards are the strong signals.** Every card in theme 1 has a later card that names the
  defect it left.
- **Not saturated.** New codes still appeared in the last five cards (spend limit, parallel robots). Keep reading
  until 20 cards in a row add none.

## Against the four themes the reading set out to explain

| Earlier theme | What this pass finds |
|---|---|
| Premature completion | Themes 1 and 2: 9 of 20 cards. Most often the proof stopped short of the real boundary, not that the work was skipped. |
| Ignoring architecture context | Themes 4 and 5: design rules broken and left; work outside the tools |
| Slow brittle processes needing a human | Theme 3 and 6: one mechanism fixed piecemeal; long runs and refusals |
| Ignoring UX instructions | 940480cf89a2 and ce34a8e0f9ae: UI proved without walking it; part of a UI ask swapped |
