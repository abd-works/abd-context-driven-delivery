# Prism-4: Rendering a class model back onto the Python it was drawn from changes the code: the class docstring stops being one, a dataclass gains an __init__, and every line turns CRLF

- **Charter:** 2, Renders keep what files hold (card 1d2d439aa2d5)
- **Tester:** Prism
- **Story:** Render Artifacts Into Other Formats > Render Onto File Already There ("every line the ... file held is still in it"; render description: "A code file already there is never replaced: it takes the new shape ... and keeps every line it held"); Take Class Model To Another Format And Back ("Bring a class model back from Python ... no class holds an `__init__` operation").
- **Module and class:** `cdd_guidance/actions/render/reshaped_code.py` / `rendered_code.py` (`RenderedCode.save`), and the Clean Engineering Python adapter's `reshape` (`cdd_guidance/practices/clean_engineering/model/`) that places the model's properties and constructor into the existing file.
- **Severity:** wrong result (a no-change trip edits working code; the docstring change alters runtime behaviour, `Cart.__doc__` becomes `None`)

## Steps

Sandbox server 48102, clone at 834b670f4, main session.

1. Write `shop/ordering/ordering.py` (LF line endings): a module docstring, `TAX_RATE`, an `@dataclass class CartLine` with a docstring, fields `book_id: str`, `quantity: int` and `subtotal(price)`; a `class Cart` whose first statement is its docstring `"""A customer's cart."""`, an `__init__(self, customer_id)` setting `self.customer_id` and `self.lines: list[CartLine] = []`, and `add`, `total`, `_helper_not_public` with bodies. (Copy kept at `C:\dev\_hardening\every-view\renders\ordering.orig.py`.)
2. `render.render {"guidance":"clean-engineering-model","format":"markdown","paths":"shop/ordering/ordering.py"}` -> saves `shop/ordering/.context/ordering-model.md` (correct).
3. Without touching the markdown, `render.render {"guidance":"clean-engineering-model","format":"python","paths":"shop/ordering/.context/ordering-model.md"}`.
4. `diff ordering.orig.py shop/ordering/ordering.py`; `python -c "import shop.ordering.ordering as o; print(o.Cart.__doc__)"`.

## Expected

The model was read from this very file and nothing changed, so the file stays as it was, byte for byte; `migrate` is empty.

## Actual

`migrate: []`, but the file changed:

```python
@dataclass
class CartLine:
    ...
    def __init__(self, book_id: str, quantity: int) -> None:   # added to a dataclass
        self.book_id = book_id
        self.quantity = quantity


class Cart:
    customer_id: str          # inserted above the docstring
    lines: list[CartLine]

    """A customer's cart."""  # no longer the class docstring: Cart.__doc__ is None
```

- Every line of the file is rewritten with CRLF endings (the file was LF), so `git diff` shows the whole file changed.
- A second render gives the same file (stable after the first damage).
- The model markdown writes the dataclass constructor as `+ CartLine(book_id: str, quantity: int)`, read from the dataclass fields, and the Python render writes it back as an explicit `__init__`, so a dataclass's generated constructor is turned into a hand-written one.

## Tier that should catch it

Unit: `reshaped_code_spec.py` and `class_model_trip_spec.py` trip models the render itself wrote. None trips hand-written code with a class docstring, a dataclass, or LF endings back onto itself and asks for the bytes to be unchanged.

## Also seen (Prism): line endings on every render

Every render writes CRLF on Windows whatever the file held. A tiny LF story map in a folder with no git (`C:\dev\_hardening\every-view\renders\plain`) rendered to draw.io and back came back identical except every line now CRLF. In a checkout with `core.autocrlf=true` git hides this, so it matters only for LF files outside such a checkout; the docstring and dataclass changes above are the real harm.

## Triage and fix (Bolt, card 6cfbb497606c)

- **Status:** confirmed. **Severity:** wrong result (a trip with no change edits working code; `Cart.__doc__` became `None`).
- **Reproduced** at unit tier with `C:\dev\_hardening\every-view\renders\ordering.orig.py`: the model read from it, rendered back to Python and reshaped onto it, added `CartLine.__init__`; with Cart's two properties in the model (as the server's reading has them) it also declared `customer_id: str` and `lines: list[CartLine]` above Cart's docstring.
- **Root cause, four parts:**
  1. `CodeOutline` (`cdd_guidance/actions/render/reshaped_code.py`) counted as a class's properties only those declared in its body outside its operations, so the fields `__init__` assigns looked missing and were declared again.
  2. A property the class lacked went in at `owner.body - 1`, right below the `class` line, above a docstring.
  3. A dataclass's fields read as its constructor (`+ CartLine(book_id, quantity)`), and the render writes that back as an `__init__` the file "lacks".
  4. Line endings: `RenderedCode.save` wrote with `write_text`, which on Windows turns every `\n` into CRLF.
- **Fix:** `reshaped_code.py`: a class holds every field `ClassSourceFacts.held_fields` gives (declared ones and those its constructor assigns); a property it lacks is declared below its docstring (`_docstring_end`); a Python class decorated `@dataclass` gets no constructor from the render. `rendered_code.py`: a file already there is written back with the line ending it had (`_line_ending_of`); a new file keeps the machine's own.
- **Tests:** `cdd_guidance/actions/render/reshaped_code_spec.py`, "a hand-written Python module rendered back from the class model read from it" (5 examples, red before); `cdd_guidance/actions/render/rendered_code_spec.py`, "that a person wrote a file of with one kind of line ending, rendered again" (LF stays LF, CRLF stays CRLF).
- **Checked:** the trip on `ordering.orig.py` now leaves it identical, nothing added or kept.
- **Not changed:** the "Also seen" line endings of other renders (markdown and draw.io through `rendered_file.py`, `rendered_canvas.py`) still write the machine's line ending; same fix would apply there if wanted.

## Follow-up (Bolt, card 95c9434b40a7)

- The "Also seen" line endings are fixed too: markdown documents, drawings, boards, section files and canvas files a render writes over keep their LF or CRLF (`kept_line_ending.write_keeping_line_ending`, used by `rendered_file.py`, `rendered_canvas.py` and `rendered_code.py`). Test: `cdd_guidance/actions/render/kept_line_ending_spec.py` (LF examples red before).
