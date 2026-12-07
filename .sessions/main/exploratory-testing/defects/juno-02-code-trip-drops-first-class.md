# juno-02: A second round trip through Python or TypeScript drops the model's first class

- **Charter:** 3 (concept groups survive every format). **Tester:** Juno.
- **Story:** no scenario covers a second trip markdown -> code -> markdown -> code -> markdown. Clean Engineering model Guidance promises every format holds the same classes.
- **Module and class:** markdown written from code: `cdd_guidance/practices/clean_engineering/model/markdown/markdown_class_model.py` (writes an empty `# ` title and each class as `## Name <<Stereotype>>`); code written from that markdown: `python/python_class_model.py`, `typescript/typescript_class_model.py` turn the first `## Name <<...>>` into a heading comment `# === ## Cart <<Aggregate Root>> ===`.
- **Severity:** wrong result (a whole class, all its members and concepts, is silently lost).

## Steps

Sandbox venv over build-under-test (16e09201d), `CDD_HOME` throwaway, `PYTHONUTF8=1`. Uses the shipped fixture, no concepts needed:

```python
from pathlib import Path
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
md = Path("cdd_guidance/practices/clean_engineering/model/fixtures/bookshop/ordering-model.md").read_text(encoding="utf-8")
p = CleanEngineering(fidelity="model")
text = md
for trip in (1, 2):
    code = p.render("python", text, source="markdown").content     # or "typescript"
    text = p.render("markdown", code, source="python").content
    print(code)
```

Script: `C:\dev\_et\release-2\juno\work\firstclass.py`.

## Expected

Trip 2 code holds Cart, CartLine, Order, Payment, as trip 1 does.

## Actual

```
python 1 code classes: ['Cart', 'CartLine', 'Order', 'Payment'] | md headings: ['# ', '## Cart <<Aggregate Root>>', ...]
python 2 code classes: ['CartLine', 'Order', 'Payment'] | md headings: ['# ', '## CartLine <<Value Object>>', ...]
```

Trip 2's Python starts with `# === ## Cart <<Aggregate Root>> ===` and the Cart's description as a comment: the first class became a group heading. TypeScript the same (`// === ## Cart ... ===`). In the charter's model the first class, Voucher, goes the same way, with every member.

Also seen: markdown written from code loses the front matter, the module's name (`# ` left empty), its `**Module:**` line and its group headings.

## Tier that should catch it

Unit: `class_model_trip_spec.py` only goes markdown -> code -> markdown once, and checks for `contain(...)` fragments, so a class lost on a later trip never shows.

## Also seen by

- Juno (code first): a Python or TypeScript file holding one class, rendered to markdown and back to the same language, comes back with no class at all, only `# === ## Invoice ===` and its description as comments (`C:\dev\_et\release-2\juno\work\codeedges.py`, cases C1-C7, "code again read: []"). Rendering it with `previous=` the person's own file gives the same comment-only text, so the person's class, bodies and `# concept:` comments are gone from the rendered content.
