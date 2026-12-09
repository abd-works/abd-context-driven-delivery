from expects import equal, expect, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.bdd.model.code_spec_model import PythonBddModel
from cdd_guidance.practices.bdd.model.nodes import _holder_arguments
from harness.graph.change_log import NodeChange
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
        with it("should refuse, writing nothing"):
            expect(lambda: self.cart.span_edited(self.cart, "take_out", {"path": f"{_CART_PATH}/with-a-coupon"})).to(raise_error(OwnLinesNotWritten))

    with context("that is asked to move a block before one another holder holds"):
        with it("should refuse, writing nothing"):
            edit = {"path": f"{_CART_PATH}/with-an-item-added", "before_path": f"{_CART_PATH}/that-has-been-created/should-hold-no-items"}
            expect(lambda: self.cart.span_edited(self.cart, "move", edit)).to(raise_error(OwnLinesNotWritten))

        with it("should keep its blocks as they were"):
            edit = {"path": f"{_CART_PATH}/with-an-item-added", "before_path": f"{_CART_PATH}/that-has-been-created/should-hold-no-items"}
            try:
                self.cart.span_edited(self.cart, "move", edit)
            except OwnLinesNotWritten:
                pass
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
