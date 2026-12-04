"""A BDD spec whose describe, context and it lines carry identity comments: each block carries the identity its line
names, and a renamed block is written with its identity, so the block a sketch writes and the block its spec code
writes are known as one."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.model.code_spec_model import PythonBddModel, TypeScriptBddModel
from harness.guidance.practice_formats import Written

_PYTHON = '''\
from mamba import context, description, it


with description("a cart"):  # id:de-4k2p9x
    with context("with a book added"):  # id:co-7m3q1z
        with it("should total the book's price"):  # id:ob-2b7c0d
            pass

        with it("should hold one line"):
            pass
'''

_TYPESCRIPT = """\
import { describe, it } from "vitest";

describe("a cart", () => {  // id:de-4k2p9x
  it("should total the book's price", () => {  // id:ob-2b7c0d
  });
});
"""


# Seed: the Python spec a person wrote a test body in, and the TypeScript spec that renames its it, moved into a context.
_PYTHON_WITH_BODY = '''\
from mamba import context, description, it


with description("a cart"):  # id:de-4k2p9x
    with it("should total the book's price"):  # id:ob-2b7c0d
        expect(cart.total).to(equal(12))
'''

_TYPESCRIPT_RENAMED = """\
import { describe, it } from "vitest";

describe("a cart", () => {  // id:de-4k2p9x
  describe("with a book added", () => {
    it("should total the price", () => {  // id:ob-2b7c0d
    });
  });
});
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


with description("a BDD spec whose block lines carry identity comments"):
    with context("written in Python"):
        with before.all:
            self.spec = PythonBddModel().parse(_PYTHON)

        with it("should give each block the identity its line names"):
            expect(_tree(self.spec)).to(equal([
                ("a cart", "de-4k2p9x"), ("with a book added", "co-7m3q1z"),
                ("should total the book's price", "ob-2b7c0d"), ("should hold one line", ""),
            ]))

        with context("whose marked it is renamed"):
            with before.all:
                renamed = PythonBddModel().parse(_PYTHON)
                renamed.descriptions[0].children_in_order()[0].children_in_order()[0].name = "should total the price"
                self.written = PythonBddModel().render(renamed)

            with it("should write the new name with the block's identity"):
                expect(self.written).to(contain('with it("should total the price"):  # id:ob-2b7c0d\n'))

    with context("written in TypeScript"):
        with before.all:
            self.spec = TypeScriptBddModel().parse(_TYPESCRIPT)

        with it("should give each block the identity its line names"):
            expect(_tree(self.spec)).to(equal([("a cart", "de-4k2p9x"), ("should total the book's price", "ob-2b7c0d")]))

    with context("rendered in Python over the file it was written in, from a spec that renames and moves its marked it"):
        with before.all:
            renamed = TypeScriptBddModel().parse(_TYPESCRIPT_RENAMED)
            self.written = PythonBddModel().render(renamed, Written(_PYTHON_WITH_BODY))

        with it("should write the it under its new name, with its identity"):
            expect(self.written).to(contain('with it("should total the price"):  # id:ob-2b7c0d\n'))

        with it("should keep the body the file wrote for it"):
            expect(self.written).to(contain('with it("should total the price"):  # id:ob-2b7c0d\n            expect(cart.total).to(equal(12))\n'))
