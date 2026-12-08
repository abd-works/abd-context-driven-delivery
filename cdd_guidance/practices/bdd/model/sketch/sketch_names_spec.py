"""A BDD sketch names its subject and state headings and its `it` lines by their words alone, and writes them back
with no identity mark, renamed or not."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel

_SKETCH = """\
Fidelity: behavior

## Behavior Driven Development:

### a cart

#### with a book added

```
it should total the book's price
it should hold one line
```
"""


def _tree(spec):
    """Each block's name, each block before the blocks inside it."""
    found = []

    def walk(block):
        found.append(block.name)
        for child in block.children_in_order() if hasattr(block, "children_in_order") else []:
            walk(child)

    for described in spec.descriptions:
        walk(described)
    return found


def _book_price(spec):
    return spec.descriptions[0].children_in_order()[0].children_in_order()[0]


with description("a BDD sketch whose headings and it lines hold names only"):
    with context("that is read"):
        with it("should name each block by its words"):
            expect(_tree(SketchBddModel().parse(_SKETCH))).to(equal(["a cart", "with a book added", "should total the book's price", "should hold one line"]))

    with context("that is written back unchanged"):
        with it("should read back every block it wrote"):
            written = SketchBddModel().render(SketchBddModel().parse(_SKETCH))
            expect(_tree(SketchBddModel().parse(written))).to(equal(_tree(SketchBddModel().parse(_SKETCH))))

    with context("whose it is renamed"):
        with before.all:
            renamed = SketchBddModel().parse(_SKETCH)
            _book_price(renamed).name = "should total the price"
            self.written = SketchBddModel().render(renamed)

        with it("should write the new name with no identity mark"):
            expect(self.written).to(contain("it should total the price\n"))
