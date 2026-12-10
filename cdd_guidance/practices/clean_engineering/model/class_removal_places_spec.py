"""Where a class code declares and a model document's card describes is written, kept with its removal's change while
the class is still on the graph (``PersistentNode._with_places_kept``), so a format that writes the removal later, the
card among them, finds the file it takes the class out of (card 7022039e02d6)."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from pathlib import Path

from harness.graph.change_log import NodeChange
from harness.graph.moved_in_graph import MovedInGraph

_MODEL = "shop/.context/shop-model.md"
_CODE = "shop/ledger.py"
_FILES = {
    "shop/.context/module-context.md": "# shop\n",
    _MODEL: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n",
    _CODE: "class Entry:\n    amount: int\n\n\nclass Ledger:\n    def record(self, entry: str) -> str:\n        return entry\n",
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


def _graph_now(graph: object) -> list:
    """Each node the graph reads from the code, by its kind, name and lines, with the kinds and names of its children."""
    nodes = graph.practices.named("clean_engineering").reading.in_graph
    held = [node for node in nodes.nodes() if node.source is not None and node.source.file == _CODE and node.type != "File"]
    return sorted((node.type, node.name, node.source.start_line, node.source.end_line, sorted((edge.kind, edge.child.name) for edge in nodes.edge_index.leaving(node))) for node in held)


with description("a class taken off the graph, then out of the code that declares it"):
    with before.all:
        # Kept, since its folder goes when it does.
        self.fixture = fixture = practice_from_files(_FILES)
        self.graph = fixture.practice.reading.graph
        node = next(node for node in fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Ledger")
        ledger = OoadClass.from_graph_node(node, fixture.practice, _CODE)
        change = ledger._with_places_kept(NodeChange("OoadClass", node.path, _CODE, "remove", practice="clean_engineering"))
        MovedInGraph(fixture.practice.reading.in_graph, _CODE).removed(node.path)
        self.written = OoadClass.removed_from_code(self.graph, change, "python")
        self.root = Path(fixture.practice.reading.in_graph.source_root)

    with it("should write the removal"):
        expect(self.written).to(equal(True))

    with it("should take the class's declaration out of the code, with the blank lines parting it from the class above"):
        expect("".join(self.graph.file_texts.of(self.root / _CODE)).splitlines()).to(equal(["class Entry:", "    amount: int"]))

    with it("should hold what a fresh read of the code holds"):
        held = _graph_now(self.graph)
        self.graph.reads.refresh([str(self.root / _CODE)], apart=False, checks=False)
        expect(held).to(equal(_graph_now(self.graph)))


with description("a class code declares and its card describes, renamed by its tools naming it by its code"):
    with before.all:
        fixture = practice_from_files(_FILES)
        node = next(node for node in fixture.practice.reading.in_graph.nodes("OoadClass") if node.name == "Ledger")
        ledger = OoadClass.from_graph_node(node, fixture.practice, _CODE)
        ledger.name = "Journal"
        self.written = ledger._place_renamed("markdown", NodeChange("OoadClass", node.path, _CODE, "rename", {"name": "Journal"}, node_name="Ledger"))
        self.card = "".join(fixture.practice.reading.graph.file_texts.of(Path(fixture.practice.reading.in_graph.source_root) / _MODEL))

    with it("should write the rename on the card"):
        expect(self.written).to(equal(True))

    with it("should write the new name on the card's heading, every other line as it was"):
        expect(self.card.splitlines()).to(equal(_FILES[_MODEL].replace("## Ledger", "## Journal").splitlines()))
