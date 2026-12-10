"""The lines of code that name a DDD building block, which a rename of the block writes its new name on: each line
another class's code names the class the block is, as the edges to that class keep them, a property's type among them
(card a024c20c511e, from Dash)."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from cdd_guidance.practices.ddd.rules.rule_examples import ddd_fixture

_CODE = "ordering/order/order.py"
# An order holds its lines by a property typed by the value object and calls an operation of it.
_ORDER = (
    "@aggregate_root\n@entity\nclass Order:\n    lines: OrderLine\n\n    def total(self) -> int:\n        return OrderLine.price()\n\n\n"
    "@value_object\nclass OrderLine:\n    price: int\n"
)


with description("a building block code declares, named by other classes' code"):
    with before.all:
        # Kept, since its folder goes when it does.
        self.fixture = ddd_fixture({_CODE: _ORDER})
        ddd = self.fixture.practice
        node = next(node for node in ddd.reading.in_graph.nodes() if node.name == "OrderLine" and node.type == "ValueObject")
        self.block = DomainClass.from_graph_node(node, ddd, _CODE)

    with it("should name the line of the property its type names it on, and the line that calls it"):
        expect({file.name: sorted(lines) for file, lines in self.block.code_references_in("python").items()}).to(equal({"order.py": [4, 7]}))
