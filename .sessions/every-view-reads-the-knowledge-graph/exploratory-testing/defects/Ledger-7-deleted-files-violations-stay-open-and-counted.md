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
