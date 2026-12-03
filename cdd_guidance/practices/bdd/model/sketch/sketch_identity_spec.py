"""A BDD sketch whose subject and state headings and `it` lines carry identity marks: each block carries the identity its
line names, is named without the mark, and is written back with its identity through a rename, so the block a sketch
writes and the block its spec code writes are known as one."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.model.sketch.sketch_bdd_model import SketchBddModel

_SKETCH = """\
Fidelity: behavior

## Behavior Driven Development:

### a cart <!-- id:de-4k2p9x -->

#### with a book added <!-- id:co-7m3q1z -->

```
it should total the book's price <!-- id:ob-2b7c0d -->
it should hold one line
```
"""


def _tree(spec):
    """Each block as (its name, its identity), each block before the blocks inside it."""
    found = []

    def walk(block):
        found.append((block.name, block.identity))
        for child in block.children_in_order() if hasattr(block, "children_in_order") else []:
            walk(child)

    for described in spec.descriptions:
        walk(described)
    return found


def _book_price(spec):
    return spec.descriptions[0].children_in_order()[0].children_in_order()[0]


with description("a BDD sketch whose headings and it lines carry identity marks"):
    with context("that is read"):
        with before.all:
            self.spec = SketchBddModel().parse(_SKETCH)

        with it("should give each block the identity its line names, and name it without the mark"):
            expect(_tree(self.spec)).to(equal([
                ("a cart", "de-4k2p9x"), ("with a book added", "co-7m3q1z"),
                ("should total the book's price", "ob-2b7c0d"), ("should hold one line", ""),
            ]))

    with context("that is written back unchanged"):
        with before.all:
            self.written = SketchBddModel().render(SketchBddModel().parse(_SKETCH))

        with it("should read back every identity it wrote"):
            expect(_tree(SketchBddModel().parse(self.written))).to(equal(_tree(SketchBddModel().parse(_SKETCH))))

    with context("whose marked it is renamed"):
        with before.all:
            renamed = SketchBddModel().parse(_SKETCH)
            _book_price(renamed).name = "should total the price"
            self.written = SketchBddModel().render(renamed)

        with it("should write the new name with the block's identity"):
            expect(self.written).to(contain("it should total the price <!-- id:ob-2b7c0d -->\n"))
