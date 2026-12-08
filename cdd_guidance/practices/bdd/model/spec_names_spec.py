"""A BDD spec names each describe, context and it block by its words alone: a block's path is the names of the blocks
it sits in, then its own, so no line carries an identity comment, and a block renamed in another format is a new block
at a new path."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.model.code_spec_model import PythonBddModel, TypeScriptBddModel
from harness.guidance.practice_formats import Written

_PYTHON = '''\
from mamba import context, description, it


with description("a cart"):
    with context("with a book added"):
        with it("should total the book's price"):
            pass

        with it("should hold one line"):
            pass
'''

_TYPESCRIPT = """\
import { describe, it } from "vitest";

describe("a cart", () => {
  it("should total the book's price", () => {
  });
});
"""

# Seed: the Python spec a person wrote a test body in.
_PYTHON_WITH_BODY = '''\
from mamba import context, description, it


with description("a cart"):
    with it("should total the book's price"):
        expect(cart.total).to(equal(12))
'''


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


with description("a BDD spec whose blocks are named by their words"):
    with context("written in Python"):
        with before.all:
            self.spec = PythonBddModel().parse(_PYTHON)

        with it("should name each block by its words"):
            expect(_tree(self.spec)).to(equal(["a cart", "with a book added", "should total the book's price", "should hold one line"]))

    with context("rendered in Python from TypeScript"):
        with before.all:
            self.written = PythonBddModel().render(TypeScriptBddModel().parse(_TYPESCRIPT))

        with it("should write each block's line with no identity comment"):
            expect(self.written).to(contain('with it("should total the book\'s price"):\n'))

    with context("rendered in Python over the file it was written in, from a spec that holds the same it at its path"):
        with before.all:
            self.written = PythonBddModel().render(TypeScriptBddModel().parse(_TYPESCRIPT), Written(_PYTHON_WITH_BODY))

        with it("should keep the body the file wrote for it"):
            expect(self.written).to(contain('with it("should total the book\'s price"):\n        expect(cart.total).to(equal(12))\n'))
