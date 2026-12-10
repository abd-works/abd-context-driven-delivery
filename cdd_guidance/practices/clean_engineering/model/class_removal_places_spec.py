"""Where a class code declares and a model document's card describes is written, kept with its removal's change while
the class is still on the graph (``PersistentNode._with_places_kept``), so a format that writes the removal later, the
card among them, finds the file it takes the class out of (card 7022039e02d6)."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from harness.graph.change_log import NodeChange

_MODEL = "shop/.context/shop-model.md"
_CODE = "shop/ledger.py"
_FILES = {
    "shop/.context/module-context.md": "# shop\n",
    _MODEL: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n",
    _CODE: "class Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n",
}


with description("the removal of a class code declares and its card describes, its tools naming it by its code"):
    with before.all:
        fixture = practice_from_files(_FILES)
        node = next(node for node in fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Ledger")
        ledger = OoadClass.from_graph_node(node, fixture.practice, _CODE)
        self.kept = ledger._with_places_kept(NodeChange("OoadClass", node.path, _CODE, "remove")).written_at

    with it("should keep the card that describes the class, by its format"):
        expect(self.kept.cards).to(equal({"markdown": _MODEL}))

    with it("should keep the code that declares it"):
        expect(self.kept.code).to(equal({"python": [_CODE]}))
