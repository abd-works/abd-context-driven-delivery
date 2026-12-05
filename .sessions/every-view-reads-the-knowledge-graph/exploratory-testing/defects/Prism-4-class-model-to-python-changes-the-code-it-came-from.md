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
