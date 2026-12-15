"""BehaviorHierarchyModel: the behavior fidelity's markdown, an indented behavior hierarchy, read and written."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.model.behavior_hierarchy import BehaviorHierarchyModel

_HIERARCHY = """\
a cart
  it should start empty
  that holds line items
    it should place an order
    with a discount code
      it should take the discount off
"""


with description("a behavior hierarchy") as self:
    with context("that has been read"):
        with before.all:
            self.spec = BehaviorHierarchyModel().parse(_HIERARCHY)
            self.cart = self.spec.descriptions[0]

        with it("should hold each subject at the margin as a describe"):
            expect([block.name for block in self.spec.descriptions]).to(equal(["a cart"]))

        with it("should hold an it one level under the subject as the subject's own observation"):
            expect([observation.name for observation in self.cart.observations]).to(equal(["should start empty"]))

        with it("should hold each indented state as a context nested in the block above it"):
            holds = self.cart.contexts[0]
            expect((holds.name, holds.contexts[0].name)).to(equal(("that holds line items", "with a discount code")))

        with it("should place each node at the line that writes it"):
            discount = self.cart.contexts[0].contexts[0]
            expect((self.cart.line, discount.line, discount.observations[0].line)).to(equal((1, 5, 6)))

    with context("that has been rendered"):
        with it("should write what was read"):
            spec = BehaviorHierarchyModel().parse(_HIERARCHY)
            expect(BehaviorHierarchyModel().render(spec)).to(equal(_HIERARCHY))
