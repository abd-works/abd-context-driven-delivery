# juno-01: Rendering markdown back from a drawing or whiteboard crashes when a member loses its concept

- **Charter:** 3 (concept groups survive every format). **Tester:** Juno.
- **Story:** Check A Class's Members Are Gathered By Concept (`story_tests/deliver-work-with-context-guidance/check-artifacts-against-rules/`); the round trip promised by Clean Engineering model Guidance, "every format keeps the sections ... and read it back". No scenario covers a member whose concept is gone in the other format.
- **Module and class:** `cdd_guidance/practices/clean_engineering/model/base_class_model.py`, `OoadClass._gather_as` line 206: `mine.concept.release(mine)`. `Concept` (concept.py) only has `_release`.
- **Severity:** blocks work (render fails; nothing is written).

## Steps

Sandbox venv over build-under-test (16e09201d), `CDD_HOME` throwaway, `PYTHONUTF8=1`.

```python
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
md = open("C:/dev/_et/release-2/juno/work/model/shop-model.md", encoding="utf-8").read()   # class Voucher has one concept, // Redeeming
p = CleanEngineering(fidelity="model")
drawing = p.render("drawio", md, source="markdown").content
p.render("markdown", drawing, source="drawio")          # AttributeError
```

Same with `whiteboard`, and with `json` on the second trip (json -> markdown -> json -> markdown). A minimal card triggers it:

```
### **Voucher** <<Entity>>
+ Voucher(code: str)
------

// Redeeming
+ code: str
+ redeem(): bool
```

## Expected

The markdown is written; a class whose members serve one concept writes no concept line (Guidance, model: "A class whose members serve one concept writes no concept line at all"), so Voucher comes back with no `// Redeeming` line (or keeps it, from the markdown the drawing carries), never a crash.

## Actual

```
File ".../base_class_model.py", line 206, in _gather_as
    mine.concept.release(mine)
AttributeError: 'Concept' object has no attribute 'release'. Did you mean: '_release'?
```

The branch `elif mine.concept is not None` runs whenever the format's own model (here the markdown the drawing carries) gives a member a concept the source model does not: a single-concept class, or a person deleting a `concept:` comment on the drawing or board. Any such edit makes the whole render fail.

## Tier that should catch it

Unit: `class_model_trip_spec.py` covers "whose class's members all serve one concept" only rendering markdown -> drawio/whiteboard/python, never back to markdown, and every back-trip it has keeps the same concepts on both sides, so the `elif` branch never ran.
