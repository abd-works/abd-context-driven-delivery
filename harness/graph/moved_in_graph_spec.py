"""A node put in a markdown file taken into the knowledge graph from the line its lines begin on (card 0bf12c332307):
the graph holds the file's nodes at the lines a fresh read of the file names them at, each node holding the new one
ending where that read ends it."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from harness.graph.graph import Graph
from harness.graph.heading_node_lines import HeadingNodeLines
from harness.graph.moved_in_graph import MovedInGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL_FILE = "shop/.context/domain-model.md"
_MODEL = (Path(__file__).resolve().parents[2] / "cdd_guidance/practices/ddd/model/_examples/trip/domain-model.md").read_text(encoding="utf-8")


def _read(root: Path) -> Graph:
    graph = Graph()
    graph.load_files(str(root), ["ddd"], [_MODEL_FILE])
    return graph


def _lines_named(graph: Graph) -> list:
    """Each node of the file the graph holds, by its kind and name, with the lines its source names."""
    nodes = graph.practices.named("ddd").reading.in_graph.nodes()
    return sorted((node.type, node.name, node.source.start_line, node.source.end_line) for node in nodes if node.source is not None and node.source.file == _MODEL_FILE)


with description("a building block put after the last card of its aggregate, before the next bounded context"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "shop" / ".context").mkdir(parents=True)
        (self.root / _MODEL_FILE).write_text(_MODEL, encoding="utf-8")
        self.graph = _read(self.root)
        in_graph = self.graph.practices.named("ddd").reading.in_graph
        last = next(node for node in in_graph.nodes() if node.name == "OrderLine" and node.source is not None and node.source.file == _MODEL_FILE)
        line = HeadingNodeLines(last, self.graph.file_texts).put_after(["#### Discount <<Value Object>>", "", "A price cut on one line.", ""])
        self.added = MovedInGraph(in_graph, _MODEL_FILE).added_at(line, in_graph.edge_index.direct_parent(last))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should take the building block into the graph"):
        expect(self.added.name).to(equal("Discount"))

    with it("should name every node of the file at the lines a read of the file names it at, the bounded context ending on its closing line"):
        expect(_lines_named(self.graph)).to(equal(_lines_named(_read(self.root))))


_CARDS_FILE = "shop/.context/shop-model.md"
# Two class cards: Ledger holds its property by a grouped edge and its operation's parameters by hasParameter edges,
# parts no direct edge places, and the operation returns Entry, the next card.
_CARDS = "# Shop Model\n\n## Ledger\n\nKeeps entries.\n\n------\n+ total: int\n----\n+ post(entry: Entry, at: int): Entry\n\n## Entry\n\nOne line.\n\n------\n+ amount: int\n"


with description("a class card taken off the graph with its parts"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "shop" / ".context").mkdir(parents=True)
        (self.root / _CARDS_FILE).write_text(_CARDS, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering"], [_CARDS_FILE])
        self.in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
        MovedInGraph(self.in_graph, _CARDS_FILE).removed("ledger")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should take off every part written within its lines, those no direct edge places among them"):
        held = sorted((node.type, node.name) for node in self.in_graph.nodes() if node.source is not None and node.source.file == _CARDS_FILE and node.type != "File")
        expect(held).to(equal([("OoadClass", "Entry"), ("Property", "amount")]))


    with it("should keep the file's node while the file holds another card"):
        expect(self.in_graph.file_node(_CARDS_FILE) is not None).to(equal(True))

    with description("that takes off the file's last card too"):
        with before.each:
            MovedInGraph(self.in_graph, _CARDS_FILE).removed("entry")

        with it("should take off the file's node, which a read of a file holding no card makes none of"):
            expect(self.in_graph.file_node(_CARDS_FILE)).to(equal(None))


# The last card's lines taken out of the file first, as a removal by its node tool takes them out (*PersistentNode*
# ``removed``): the card and its property, all on lines taken out, are moved onto the line the lines were taken from,
# the card ending on the line above it (card 987711de48dd).
with description("the file's last class card taken off the graph once its lines are taken out of its file"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "shop" / ".context").mkdir(parents=True)
        (self.root / _CARDS_FILE).write_text(_CARDS, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering"], [_CARDS_FILE])
        self.in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
        entry = next(node for node in self.in_graph.nodes("OoadClass") if node.name == "Entry")
        HeadingNodeLines(entry, self.graph.file_texts).taken_out_with_under()
        MovedInGraph(self.in_graph, _CARDS_FILE).removed("entry")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should take off the property its group holds with it"):
        held = sorted((node.type, node.name) for node in self.in_graph.nodes() if node.source is not None and node.source.file == _CARDS_FILE and node.type in ("OoadClass", "Property"))
        expect(held).to(equal([("OoadClass", "Ledger"), ("Property", "total")]))


def _children_as_read(graph: Graph) -> dict:
    """Each node of the trip model the graph holds, by its kind and name, with its children of the file, by the kind of
    edge each hangs by, in the graph's order."""
    in_graph = graph.practices.named("ddd").reading.in_graph
    held = [node for node in in_graph.nodes() if node.source is not None and node.source.file == _MODEL_FILE]
    return {(node.type, node.name): [(edge.kind, edge.child.name) for edge in in_graph.edge_index.leaving(node) if edge.child.source is not None and edge.child.source.file == _MODEL_FILE] for node in held}


# A value object hangs under its aggregate by an owns edge, its root by a root edge: moved before the root, it takes the
# place among the aggregate's owned classes, and among the nodes its file holds, that a read of the file gives it, the
# value object's members with it (card 600be26ce4d8).
with description("a building block moved before its aggregate's root, which hangs under the aggregate by another kind of edge"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "shop" / ".context").mkdir(parents=True)
        (self.root / _MODEL_FILE).write_text(_MODEL, encoding="utf-8")
        self.graph = _read(self.root)
        ddd = self.graph.practices.named("ddd")
        held = {node.type: node for node in ddd.reading.in_graph.nodes() if node.name in ("OrderLine", "Order") and node.source.file == _MODEL_FILE}
        line = DomainClass.from_graph_node(held["ValueObject"], ddd, _MODEL_FILE)
        line.move_before(DomainClass.from_graph_node(held["EntityRoot"], ddd, _MODEL_FILE))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should hold every node's children of the file in the order a read of the file gives them"):
        expect(_children_as_read(self.graph)).to(equal(_children_as_read(_read(self.root))))


# Issue 203: a class's members read again from its code walked every node of the practice once for each member line,
# twice for each member added, and dropped each member it read again with an edge drop of its own.
_LEDGER_CODE = "shop/ledger.py"
_LEDGER = "class Ledger:\n    def post(self, entry: str) -> str:\n        return entry\n\n    def total(self) -> int:\n        return 0\n"
_LEDGER_GROWN = _LEDGER + "\n    def close(self) -> None:\n        return None\n"
_OTHER_NODES = 600


with description("a class's members read again from its code, in a practice of many other nodes"):
    with before.each:
        from cdd_guidance.practices.clean_engineering.model.base_class_model import _MEMBER_KINDS
        from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
        from harness.graph.graph import PracticeNodes

        fixture = practice_from_files({"shop/.context/module-context.md": "# shop\n", _LEDGER_CODE: _LEDGER})
        self.in_graph = fixture.practice.reading.in_graph
        for at in range(_OTHER_NODES):
            self.in_graph.add_file("Operation", f"other/step{at}.py")
        ledger = next(node for node in self.in_graph.nodes("OoadClass") if node.name == "Ledger")
        root = Path(self.in_graph.source_root)
        ledger.practice.reading.graph.file_texts.write(root / _LEDGER_CODE, _LEDGER_GROWN.splitlines(keepends=True))
        ledger.source.end_line = len(_LEDGER_GROWN.splitlines())
        self.walks = []
        every = PracticeNodes.nodes
        PracticeNodes.nodes = lambda part, type=None: (self.walks.append(part) if type is None else None, every(part, type))[1]
        try:
            MovedInGraph(self.in_graph, _LEDGER_CODE).parts_read_again(ledger, _MEMBER_KINDS)
        finally:
            PracticeNodes.nodes = every
        self.members = sorted(edge.child.name for edge in self.in_graph.edge_index.leaving(ledger) if edge.child.type == "Operation")

    with it("should hold every member the code now declares"):
        expect(self.members).to(equal(["close", "post", "total"]))

    with it("should walk no node of the practice but the class's own"):
        expect(self.walks).to(equal([]))


# Card 0addf4996dae: a dev lane's first call after a restart replayed the Change Log and stood in
# MovedInGraph._read_here_under for over ten minutes, its memory growing, every other graph call waiting behind it: a part
# that leads back to itself, as an operation with no direct parent that calls itself does, was walked again each time.
with description("a class's parts read again when one part leads back to itself"):
    with before.each:
        from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
        from harness.graph.edge import EdgeType

        fixture = practice_from_files({"shop/.context/module-context.md": "# shop\n", _LEDGER_CODE: _LEDGER})
        in_graph = fixture.practice.reading.in_graph
        index = in_graph.edge_index
        ledger = next(node for node in in_graph.nodes("OoadClass") if node.name == "Ledger")
        post = next(edge.child for edge in index.leaving(ledger) if edge.child.name == "post")
        index.drop(lambda edge: edge.child is post and edge.display == "direct")
        calls = EdgeType("invokes", 9, "relationship")
        index.record(calls, ledger, post)
        index.record(calls, post, post)
        moved = MovedInGraph(in_graph, _LEDGER_CODE)
        walked = []
        every = moved._parts_of
        moved._parts_of = lambda node: (walked.append(node), every(node), _stop_past(walked))[1]
        self.found = [node.name for node in moved._read_here_under(ledger)]

    with it("should walk each part once"):
        expect(sorted(self.found)).to(equal(sorted(set(self.found))))


# More walks than the class has nodes mean the walk came back to a node it walked; the spec stops it there.
_WALKS_HELD = 50


def _stop_past(walked: list) -> None:
    if len(walked) > _WALKS_HELD:
        raise RecursionError(f"the walk passed {_WALKS_HELD} parts: it came back to a part it walked")
