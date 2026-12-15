from types import SimpleNamespace

from expects import equal, expect, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.bdd.model.bdd_model import BddModel
from cdd_guidance.practices.bdd.model.code_spec_model import PythonBddModel
from cdd_guidance.practices.bdd.model.nodes import Context, Description, _holder_arguments, _placed
from harness.graph.change_log import NodeChange
from harness.graph.graph import Graph, Source
from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten

# A describe holding two contexts, each with one `it`, as a node edit reads its holder from a spec file.
_CART = '''\
from mamba import context, description, it


with description("a cart"):
    with context("that has been created"):
        with it("should hold no items"):
            pass  # BDD: SIGNATURE

    with context("with an item added"):
        with it("should hold the item"):
            pass  # BDD: SIGNATURE
'''


# The cart describe's path on the graph, under its spec, which an edit names each block it moves or takes out by.
_CART_PATH = "cart-spec/a-cart"


def _names(holder) -> list:
    return [block.name for block in holder.held_blocks()]


with description("a describe that holds blocks, edited as its format's adapter read it"):
    with before.each:
        spec = PythonBddModel().parse_code(_CART)
        self.cart = spec.descriptions[0]

    with context("that has one of its blocks taken out"):
        with it("should hold the other block alone"):
            self.cart.span_edited(self.cart, "take_out", {"path": f"{_CART_PATH}/that-has-been-created"})
            expect(_names(self.cart)).to(equal(["with an item added"]))

    with context("that has one of its blocks moved before another"):
        with it("should hold the block moved first"):
            self.cart.span_edited(self.cart, "move", {"path": f"{_CART_PATH}/with-an-item-added", "before_path": f"{_CART_PATH}/that-has-been-created"})
            expect(_names(self.cart)).to(equal(["with an item added", "that has been created"]))

    with context("that is given a new context"):
        with it("should hold the new context after every block it held"):
            self.cart.span_edited(self.cart, "new_context", {"name": "with two items added"})
            expect(_names(self.cart)[-1]).to(equal("with two items added"))

    with context("that is given a new it"):
        with it("should hold the new it after every block it held"):
            self.cart.span_edited(self.cart, "new_observation", {"name": "should total nothing"})
            expect(_names(self.cart)[-1]).to(equal("should total nothing"))

    with context("that is asked to take out a block it does not hold"):
        with before.each:
            self.take_out = lambda: self.cart.span_edited(self.cart, "take_out", {"path": f"{_CART_PATH}/with-a-coupon"})

        with it("should refuse, writing nothing"):
            expect(self.take_out).to(raise_error(OwnLinesNotWritten))

        with it("should keep its blocks as they were"):
            expect(self.take_out).to(raise_error(OwnLinesNotWritten))
            expect(_names(self.cart)).to(equal(["that has been created", "with an item added"]))

    with context("that is asked to move a block before one another holder holds"):
        with it("should refuse, writing nothing"):
            edit = {"path": f"{_CART_PATH}/with-an-item-added", "before_path": f"{_CART_PATH}/that-has-been-created/should-hold-no-items"}
            expect(lambda: self.cart.span_edited(self.cart, "move", edit)).to(raise_error(OwnLinesNotWritten))

        with it("should keep its blocks as they were"):
            edit = {"path": f"{_CART_PATH}/with-an-item-added", "before_path": f"{_CART_PATH}/that-has-been-created/should-hold-no-items"}
            expect(lambda: self.cart.span_edited(self.cart, "move", edit)).to(raise_error(OwnLinesNotWritten))
            expect(_names(self.cart)).to(equal(["that has been created", "with an item added"]))

    with context("that makes the edit a change read back from the log names"):
        with it("should move the block the change names before the other it names"):
            change = NodeChange("Context", f"{_CART_PATH}/with-an-item-added", "cart_spec.py", "move_before", {"other": f"{_CART_PATH}/that-has-been-created"})
            self.cart.span_edited(self.cart, "move", _holder_arguments(change))
            expect(_names(self.cart)).to(equal(["with an item added", "that has been created"]))

        with it("should take out the block the change names"):
            change = NodeChange("Context", f"{_CART_PATH}/that-has-been-created", "cart_spec.py", "remove")
            self.cart.span_edited(self.cart, "take_out", _holder_arguments(change))
            expect(_names(self.cart)).to(equal(["with an item added"]))

        with it("should add the block the change names under the holder it was made on"):
            change = NodeChange("Description", _CART_PATH, "cart_spec.py", "new_context", {"name": "with two items added"})
            self.cart.span_edited(self.cart, "new_context", _holder_arguments(change))
            expect(_names(self.cart)[-1]).to(equal("with two items added"))


# The code spec and the realization that draws it, as a joined spec's nodes are read from one and placed in the other.
_SPEC_FILE = "harness/graph/cart_spec.py"
_REALIZATION_FILE = ".context/cart-bdd-realization.md"


# A fidelity that writes every file, with markdown switched on.
_WITH_MARKDOWN = SimpleNamespace(declared=SimpleNamespace(includes=lambda file: True), session_output=SimpleNamespace(chosen_formats=("markdown", "python")))


class _InMarkdownToo(Context):
    """A context whose session has markdown on for the fidelity that writes its spec."""

    fidelities_writing = (_WITH_MARKDOWN,)


with description("a block of a spec a realization draws, on the knowledge graph"):
    with before.each:
        spec = BddModel(Graph())
        self.cart = Description("a cart")
        self.created = Context("that has been created")
        self.cart.contexts.append(self.created)
        spec.descriptions.append(self.cart)
        spec.source = Source(_SPEC_FILE, 1, 9)
        self.cart.source = Source(_SPEC_FILE, 4, 9)
        self.created.source = Source(_REALIZATION_FILE, 9, 13)

    with context("that is placed at new lines of the file it is read from"):
        with it("should take them as its own lines"):
            _placed(self.cart, _SPEC_FILE, 5, 10)
            expect((self.cart.source.start_line, self.cart.source.end_line, self.cart.line, self.cart.end_line)).to(equal((5, 10, 5, 10)))

    with context("that is placed at lines of another file"):
        with it("should take them as its place in that file's format, its own lines as they were"):
            _placed(self.cart, _REALIZATION_FILE, 7, 13)
            place = self.cart.places["markdown"]
            expect((place.file, place.line, place.end_line, self.cart.source.start_line)).to(equal((_REALIZATION_FILE, 7, 13, 4)))

    with context("that only the realization draws, given an edit in code"):
        with it("should have nothing to write there until development writes it"):
            expect(self.created.written_in("python", "take_out", {"path": "cart-spec/a-cart/that-has-been-created"})).to(equal(True))

    with context("whose lines are read again in a file its spec has no place in"):
        with it("should keep the lines it has"):
            self.created.lines_read_again(Location(".context/basket-bdd-realization.md", 1, 3))
            expect((self.created.source.start_line, self.created.source.end_line)).to(equal((9, 13)))

    with context("whose lines are read again in a file the graph places it at no line of"):
        with it("should read nothing there, refusing nothing, since only an edit of it is refused"):
            _placed(self.cart, _REALIZATION_FILE, 0, 0)
            expect(self.cart.lines_read_again(Location(_REALIZATION_FILE, 0, 0))).to(equal(None))


with description("a context of a spec in code, markdown being on for the fidelity that writes it"):
    with before.each:
        self.spec = BddModel(Graph())
        self.cart = Description("a cart")
        self.created = _InMarkdownToo("that has been created")
        self.cart.contexts.append(self.created)
        self.spec.descriptions.append(self.cart)
        self.spec.source = Source(_SPEC_FILE, 1, 9)
        self.cart.source = Source(_SPEC_FILE, 4, 9)
        self.created.source = Source(_SPEC_FILE, 5, 9)
        self.renamed = NodeChange("Context", "cart-spec/a-cart/that-has-been-created", _SPEC_FILE, "rename", {"name": "that is full"})

    with context("that no realization draws"):
        # Change 2022 of 2026-12-14: an edit of a spec no realization draws failed in markdown, and every later spec
        # edit waited behind it (issue #233).
        with it("should leave markdown nothing to write of a context added to it"):
            expect(self.created.written_in("markdown", "new_context", {"name": "with an item added"})).to(equal(True))

        with it("should leave markdown nothing to write of its new name"):
            expect(self.created.lines_written_in("markdown", self.renamed)).to(equal(True))

    with context("whose describe a realization draws, and not yet the context"):
        with before.each:
            _placed(self.cart, _REALIZATION_FILE, 7, 13)

        with it("should fail in markdown for a context added to it"):
            expect(self.created.written_in("markdown", "new_context", {"name": "with an item added"})).to(equal(False))

        with it("should fail in markdown for its new name"):
            expect(self.created.lines_written_in("markdown", self.renamed)).to(equal(False))
