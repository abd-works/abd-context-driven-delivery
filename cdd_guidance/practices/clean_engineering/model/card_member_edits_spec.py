"""A member taken off or renamed on the card of a class code declares, while the code's format is not active: the
graph takes it from the card alone, and the class warns that its code differs from its card until the code is
generated again (*FidelitiesDisagree* ``code``), clearing the warning once the two declare the member alike (card
e19e5643a53d)."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel, MarkdownOoadClass
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from harness.graph.location import Location
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.fidelities_disagree import FIDELITIES_DISAGREE_FACT, FidelitiesDisagree

_MODEL = "shop/.context/shop-model.md"
_CODE = "shop/ledger.py"
_FILES = {
    "shop/.context/module-context.md": "# shop\n",
    _MODEL: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n+ close(): None\n",
    _CODE: "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n",
}


def _ledger_by_its_card() -> tuple[object, object]:
    """The class Ledger code declares, its tools naming it by its card, and the graph's node of it."""
    fixture = practice_from_files(_FILES)
    node = next(node for node in fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Ledger")
    return OoadClass.from_graph_node(node, fixture.practice, _MODEL), node


def _record(node: object) -> object:
    """The member record of the class at node."""
    edges = node.practice.reading.in_graph.edge_index.leaving(node)
    return next(edge.child for edge in edges if edge.child.name == "record")


with description("a member of a class code declares, edited on the class's card alone"):
    with description("that took off a member the code declares"):
        with before.all:
            self.card, self.node = _ledger_by_its_card()
            self.card._card_member_edited("remove_member", {"named_before": {"member": "record"}})
            self.card._card_compared_with_code("remove_member", {"named_before": {"member": "record"}})

        with it("should keep the member on the class, read from its code"):
            expect(_record(self.node).source.file).to(equal(_CODE))

        with it("should give the member no line on the card"):
            expect([place.file for place in _record(self.node).places.values()]).to(equal([_CODE]))

        with it("should warn that the code keeps the class otherwise than its card"):
            expect(self.node.data.get(FIDELITIES_DISAGREE_FACT)).to(equal({"code": _CODE}))

    with description("that names a member the card and the code both declare"):
        with before.all:
            self.card, self.node = _ledger_by_its_card()
            FidelitiesDisagree(self.node).raised("code", _CODE)
            self.card._card_compared_with_code("rename_member", {"named_before": {"member": "entry"}, "name": "record"})

        with it("should clear the warning, once the two declare it alike"):
            expect(self.node.data.get(FIDELITIES_DISAGREE_FACT)).to(equal(None))


def _member(node: object, name: str) -> object:
    """The member of the class at node called name."""
    return next(edge.child for edge in node.practice.reading.in_graph.edge_index.leaving(node) if edge.child.name == name)


with description("a member added on the card of a class code declares, then rendered in its code"):
    with before.all:
        self.card, self.node = _ledger_by_its_card()
        # The card as the edit wrote it, and the code as its format renders the member the card declares, close.
        texts = self.card.persisted_on.file_texts
        texts.write(self.card._source_root / _MODEL, _FILES[_MODEL].splitlines(keepends=True))
        code = self.card._source_root / _CODE
        rendered = _FILES[_CODE] + "\n    def close(self) -> None:\n        raise NotImplementedError\n"
        texts.write(code, rendered.splitlines(keepends=True))
        # The class's lines end on the member's, as the render's lines written over the class's leave them.
        self.node.source.end_line = len(rendered.splitlines())
        self.card.rendered_at(Location(_CODE, 1), "new_member", {"declaration": "close(): None"})

    with it("should read the member from the code"):
        expect(_member(self.node, "close").source.file).to(equal(_CODE))

    with it("should place the member on its card line too"):
        expect(sorted(place.file for place in _member(self.node, "close").places.values())).to(equal([_MODEL, _CODE]))


# The card names the class's constructor by the class's name, which the code does not declare until a property added in
# code makes its format render one.
_CONSTRUCTED = {
    "shop/.context/module-context.md": "# shop\n",
    _MODEL: "# shop\n\n## Ledger\n\n------\n+ owner: str\n----\n+ Ledger(owner: str)\n",
    _CODE: "class Ledger:\n    owner: str\n",
}


with description("a constructor its card names, once the code that declares the class renders one"):
    with before.all:
        # Kept, since its folder goes when it does.
        self.fixture = practice_from_files(_CONSTRUCTED)
        node = next(node for node in self.fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Ledger")
        self.node = node
        code = OoadClass.from_graph_node(node, self.fixture.practice, _CODE)
        rendered = _CONSTRUCTED[_CODE] + "\n    def __init__(self, owner: str) -> None:\n        self.owner = owner\n"
        code.persisted_on.file_texts.write(code._source_root / _CODE, rendered.splitlines(keepends=True))
        node.source.end_line = len(rendered.splitlines())
        code._members_read_again(MovedInGraph(node.practice.reading.in_graph, _CODE), {})

    with it("should hold one constructor, the code's"):
        held = [edge.child for edge in self.node.practice.reading.in_graph.edge_index.leaving(self.node) if edge.child.type == "Operation"]
        expect([(member.name, member.source.file) for member in held]).to(equal([("__init__", _CODE)]))

    with it("should place the code's constructor on the card's line for it too"):
        expect(sorted(place.file for place in _member(self.node, "__init__").places.values())).to(equal([_MODEL, _CODE]))


# Card 31664f1306fc: ooad-class.new_member put dropped_once() at the top of CheckoutGraph's card, above its concepts,
# while its code put it last among the class's public operations.
_GROUPED_CARD = ["## Order", "", "What a buyer asks for.", "", "------", "// Lines", "+ lines: list[Line]", "+ add(line: Line): None",
                 "// Paying", "+ pay(amount: int): None", "- _charged(amount: int): None"]


def _card_added(declaration: str) -> list[str]:
    """The card of a class whose members serve concepts, rendered again once a member declaration writes is added on it."""
    card = MarkdownOoadClass("Order", 1)
    read = card.span_read(_GROUPED_CARD, MarkdownCleanEngineeringModel)
    card.span_edited(read, "new_member", {"declaration": declaration})
    return card.span_render(read)


with description("a member added on the card of a class whose members serve concepts, naming no concept"):
    with it("should write the operation's line last among the operations, outside every group"):
        after = _card_added("refund(): None")
        expect(after[after.index("// Paying"):]).to(equal(["// Paying", "+ pay(amount: int): None", "- _charged(amount: int): None", "", "//", "+ refund(): None"]))

    with it("should write the property's line last among the properties, outside every group"):
        after = _card_added("paid: bool")
        expect(after[after.index("// Lines"):after.index("// Paying")]).to(equal(["// Lines", "+ lines: list[Line]", "+ add(line: Line): None", "", "//", "+ paid: bool", ""]))


_ORDER_CODE = "shop/order.py"
_ORDER = {
    "shop/.context/module-context.md": "# shop\n",
    _MODEL: "# shop\n\n## Order\n\n------\n// Lines\n+ add(line: str): None\n// Paying\n+ pay(amount: int): None\n// Sending\n+ send(): None\n+ refund(): None\n",
    _ORDER_CODE: "class Order:\n    def add(self, line: str) -> None:\n        pass\n\n    def pay(self, amount: int) -> None:\n        pass\n\n"
                 "    def send(self) -> None:\n        pass\n\n    def refund(self) -> None:\n        pass\n",
}


with description("a member grouped under a concept on the card of a class code declares, then written in its code"):
    with before.all:
        # Kept, since its folder goes when it does.
        self.fixture = practice_from_files(_ORDER)
        node = next(node for node in self.fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Order")
        card = OoadClass.from_graph_node(node, self.fixture.practice, _MODEL)
        card.group_member("shop/order/paying", "shop/order/refund")
        # The code as the change log writes the edit there once the card took it.
        arguments = {"concept": "shop/order/paying", "member": "shop/order/refund", "named_before": {"member": "refund"}}
        self.written = card._span_rendered("python", node.places["python"], "group_member", arguments, logged=True)
        self.code = (card._source_root / _ORDER_CODE).read_text(encoding="utf-8").splitlines()

    with it("should write the edit in the code"):
        expect(self.written).to(equal(True))

    with it("should declare the member after the last operation of its group"):
        expect([line.strip() for line in self.code if line.strip().startswith("def ")]).to(
            equal(["def add(self, line: str) -> None:", "def pay(self, amount: int) -> None:", "def refund(self) -> None:", "def send(self) -> None:"]))
