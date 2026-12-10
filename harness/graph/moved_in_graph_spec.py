"""A node put in a markdown file taken into the knowledge graph from the line its lines begin on (card 0bf12c332307):
the graph holds the file's nodes at the lines a fresh read of the file names them at, each node holding the new one
ending where that read ends it."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.graph.heading_node_lines import HeadingNodeLines
from harness.graph.moved_in_graph import MovedInGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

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
        self.root = Path(tempfile.mkdtemp())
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
        self.root = Path(tempfile.mkdtemp())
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
