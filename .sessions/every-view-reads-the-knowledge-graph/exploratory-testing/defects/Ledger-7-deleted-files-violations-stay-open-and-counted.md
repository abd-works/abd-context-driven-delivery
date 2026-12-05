# Ledger-7: after a file is deleted, the board still counts and offers Fix on every violation the last report found in it, and says the report is not out of date

- **Charter:** 5, The board reads the graph (card b541aa2bcfcd)
- **Tester:** Ledger
- **Story:** Work Fidelity Outputs On Board > Validate Fidelity Outputs On Board; coverage theme 5 risk "judged findings on a node later deleted". No scenario covers a report whose file is gone.
- **Module and class:** `space/kanban/report.py` *Report* (`violation_count`, `is_out_of_date` from *SavedGraphStanding*), *ReportedViolation.fix*; `space/kanban/ticket.py` `TicketWork.violations` reads the latest report as it was saved.
- **Severity:** misleading message

## Steps

Sandbox clone of 834b670f4, own server on 48105, own CDD_HOME; main's stories-scenarios validated (report `.sessions/main/validation-reports/stories-scenarios-20261204T172512.md`, 376 violations).

1. `ticket.violations {"ticket":"main"}`: 34 of the violations are in `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-fidelity-outputs-on-board/review_fidelity_outputs_on_board_story.test.md`.
2. `git rm` that file and commit it in the clone.
3. `ticket.violations {"ticket":"main"}` again; `ticket.show {"ticket":"main"}`.

## Expected

The board says the report no longer matches the files: the violations in a file that is gone are marked as pointing at nothing, or left out of the count, or the report is flagged out of date (`is_out_of_date`) so the stage head asks for a new validate. A Fix should not send an agent to change a file that does not exist.

## Actual

`violation_count` stays 376, the 34 violations on the deleted file are listed as before, `is_out_of_date: false`, stories-scenarios stays in state `violations` with 376. Each one's Fix still reads:

```
1. story_tests/.../review_fidelity_outputs_on_board_story.test.md:14: Example 'STORY_MAP' has no retrievedUsing relationship ...
Change each file so the content marked > follows the rule ...
```

The rule line also shows an empty rule body, `conforms-to-schema: `, since no fidelity describes that graph rule.

## Tier that should catch it

Unit: `report_within_spec.py` and the kanban report specs read a saved report against files that are still there; no example deletes or renames a file the report names.

## Triage (Sparky, card 8db5b8b9d36f)

**Status:** confirmed. **Severity:** misleading message. A Fix sent an agent to change a file that is not there, and the stage head counted violations that no longer exist.

Reproduced at unit tier (`kanban_tools_spec`): a ticket whose story map report names `docs/map.md`, read once by the board and then deleted, kept `violation_count` 2 and listed both violations with their Fix.

**Cause:**
- `ReportFile.report` listed every graph hit and judged finding without asking whether its file was still there.
- The board's progress cache keyed the counts on the report's version alone (the report, its saved graph, the reports folder and the accepted violations). Deleting a file changes none of those, so the old count stayed.

**Fix (space/kanban):**
- A violation whose file was deleted since the validate is left out of the report's rules and its count. The report says how many it left out as `gone_count`, so none is offered to fix.
- The counts' cache key now also names the files the report's violations name that are gone. The named files are kept in the progress cache under the report's version (`NAMED_FILES`), so a board read only checks whether each one is still there and does not open the saved graph again.
- Out of scope, as the coordinator set it: the after-edit check and graph refresh on deletes (Gauge, 0cd461d3ecf9).

**Board app:** `gone_count` reaches the app's generated report types with the next install. The report panel does not word it yet.

**Tests:**
- Unit, `space/kanban/kanban_tools_spec.py`, "with the file its report names deleted since": the count is gone, no rules are left to fix, and `gone_count` is 2. It was red before the fix.
- The board fixtures now write the files their reports name (`ProjectTools.save_graph`, `write_judged_files`), as a real validate finds them.
