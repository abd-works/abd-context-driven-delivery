"""A step links a term in words no ``++`` marks underline, as about 397 steps of this repository do. Taking the link off, or
saying the same words without it, leaves the words the step was read with, so its line was kept as read and the edit
answered as made with the link still there."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, OPENED, SCENARIOS, Shop
from space.session.spec_support.spec_folders import SPEC_FOLDERS

LINKED = "*When* the Customer opens the [Cart](../../../.context/domain-model.md#cart-aggregate-root-entity)"
PLAIN = "*When* the Customer opens the Cart"
TEXT = FILES[SCENARIOS].replace(PLAIN, LINKED, 1)


def _edited(tool: str, **arguments) -> Shop:
    shop = Shop({**FILES, SCENARIOS: TEXT})
    shop.call(tool, file=SCENARIOS, read_path=f"{OPENED}/step-1", **arguments)
    return shop


def _classes(shop: Shop) -> list[str]:
    nodes = shop.graph.practices.named("stories").reading.in_graph
    return [edge.child.path for edge in nodes.edge_index.from_parent("names", nodes.node_at_path(f"{OPENED}/step-1"))]


with description("a step whose only link to a class is written without underline marks") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("with the link taken off"):
        with before.all:
            self.shop = _edited("step.unlink", relation="names", target="ordering/cart/cart")

        with it("should say its words on its line without the link, every other line as it was"):
            expect(self.shop.text(SCENARIOS)).to(equal(TEXT.replace(LINKED, PLAIN)))

        with it("should lead to the class no more"):
            expect(_classes(self.shop)).to(equal([]))

    with context("renamed to the same words without the link"):
        with before.all:
            self.shop = _edited("step.rename", name="the Customer opens the Cart")

        with it("should say them on its line without the link, every other line as it was"):
            expect(self.shop.text(SCENARIOS)).to(equal(TEXT.replace(LINKED, PLAIN)))

    with context("given another keyword"):
        with before.all:
            self.shop = _edited("step.edit_keyword", keyword="Given")

        with it("should keep its link"):
            expect(self.shop.text(SCENARIOS)).to(contain(LINKED.replace("When", "Given")))
