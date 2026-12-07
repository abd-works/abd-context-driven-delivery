"""The aggregates a bounded-context map reads from a class model whose classes name no place: a repository joins the
root its operations return, never a class its own name spells."""

from expects import equal, expect
from mamba import description, it

from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap


def aggregates_read_from(code: str) -> dict[str, list[tuple[str, list[str]]]]:
    """Each aggregate the map reads from code, with each class it holds and that class's stereotypes."""
    model = PythonCleanEngineeringModel().parse(code, "shop/cart.py")
    found = MarkdownBoundedContextMap().read_class_model(model)
    return {aggregate.name: [(oclass.name, oclass.stereotypes) for oclass in aggregate.classes] for aggregate in found.every_aggregate}


_BASKET = "class Basket:\n    def total(self) -> int:\n        return 1\n\n\n"
_CART = "class Cart:\n    def total(self) -> int:\n        return 1\n\n\n"


with description("a bounded-context map read from a class model whose classes name no place"):
    with it("should hold a repository in the aggregate of the root its operations return, whatever the repository is called"):
        code = _BASKET + "class CartRepository:\n    def load(self, id: str) -> Basket:\n        return Basket()\n"
        expect(aggregates_read_from(code)).to(equal({"Basket": [("Basket", ["Aggregate Root", "Entity"]), ("CartRepository", ["Repository"])]}))

    with it("should hold a repository that returns no class of the model in an aggregate of its own, though its name spells a class"):
        code = _CART + "class CartRepository:\n    def count(self) -> int:\n        return 0\n"
        expect(aggregates_read_from(code)).to(equal({"Cart": [("Cart", [])], "CartRepository": [("CartRepository", ["Repository"])]}))
