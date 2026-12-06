# juno-07 (question): Two concepts whose names differ only in case are kept as two groups, and the rule passes both

- **Charter:** 3 (test data: "two concepts of the same name in different case"). **Tester:** Juno.
- **Story:** Check A Class's Members Are Gathered By Concept; no scenario covers it.
- **Module and class:** `base_class_model.py` `OoadClass.concept_named` (matches by exact name); `rules/gather_members_by_concept.py` (`_check_concept` compares to the bullets with `casefold`, so both pass).
- **Severity:** question.

## Steps

Class Shelf in `C:\dev\_et\release-2\juno\work\model\shop-model.md`: one bullet `- **Stock.**`, then `// Stock` (count, restock) and `// stock` (low_mark, is_low). Render to every format and back twice (`probe.py`); validate (`validate.py model/shop-model.md`).

## Expected (question)

The rule names each concept "as its bullet names the responsibility". `stock` is the bullet Stock under another spelling, so either the two merge into one Stock, or the rule reports the second as a doubled concept, or the one not spelled as the bullet.

## Actual

Every format keeps two concepts, Stock and stock, each grouping its own members, through two trips (draw.io, whiteboard, JSON, Python, TypeScript, sketch). The rule passes the class and both concepts; the judge list does not name `stock` either, because the compare ignores case.
