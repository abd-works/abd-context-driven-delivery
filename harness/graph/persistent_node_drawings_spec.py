"""A persistent node's edit drawn in the drawing beside its file, and the node's place in a format besides the file its
tools named it by (card b3e79d76700a)."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.graph.change_log import NodeChange
from harness.graph.drawn_again import DrawnAgain
from harness.graph.file_texts import FileTexts
from harness.graph.location import Location
from harness.graph.removal_places import RemovalPlaces
from harness.graph.spec_support import DrawingFormats, DrawnModel, GraphOfModel
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.markdown.format import Format

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices
from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode  # noqa: E402


class _GraphNode:
    """The node of the knowledge graph a persistent node stands on: its path, and where it is written by format."""

    def __init__(self, path: str, places: dict[str, Location]) -> None:
        self.path = path
        self.places = places


class _Graph(GraphOfModel):
    """The graph a node persists on: the model it holds of the node's file, and the text it keeps of each file."""

    def __init__(self, model: DrawnModel) -> None:
        super().__init__(model)
        self.file_texts = FileTexts()


def _node(graph: _Graph, formats: DrawingFormats, drawn: tuple[Path, Path] | None, standing: _GraphNode) -> OoadNode:
    """A class node of the file cart.md that persists on graph, drawn by formats in the drawing drawn beside it, standing
    on standing."""
    kind = type("DrawnNode", (OoadNode,), {
        "persisted_on": property(lambda self: graph),
        "_practice": property(lambda self: type("Practice", (), {"formats": formats})()),
        "change_file": property(lambda self: "cart.md"),
        "_drawn_in": lambda self, format: drawn,
    })
    node = kind("Cart", 1)
    node.__dict__["_stands_on"] = standing
    return node


def _renamed(kept: dict | None) -> NodeChange:
    """A rename of the node at m/order, keeping what the drawing drew before it, when kept is given."""
    return NodeChange("Cart", "m/order", "cart.md", "rename", written_at=RemovalPlaces(drawings={"drawio": kept} if kept else {}))


with description("a persistent node drawn in the drawing beside its file") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        self.file, self.drawing = self.root / "cart.md", self.root / "cart.drawio"
        self.file.write_text("# Cart\n", encoding="utf-8")
        self.formats = DrawingFormats()
        self.graph = _Graph(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        DrawnAgain(self.graph.file_texts, self.drawing, Format("drawio")).drawn_from_graph(self.formats, self.graph, [self.file])
        self.kept = DrawnAgain(self.graph.file_texts, self.drawing, Format("drawio")).before(self.formats, self.graph, self.file, self.root, "m/order").said()
        self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))

    with context("that is renamed, its change keeping what the drawing drew before"):
        with before.each:
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/purchase", {}))
            self.written = node._drawn_renamed("drawio", _renamed(self.kept))

        with it("should say it drew the rename"):
            expect(self.written).to(equal(True))

        with it("should give the renamed node's cell its new id"):
            expect(self.drawing.read_text(encoding="utf-8")).to(contain('id="n--purchase"'))

    with context("that is renamed, its change keeping nothing of the drawing"):
        with it("should not draw it, since it cannot tell the node's cells apart"):
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/purchase", {}))
            expect(node._drawn_renamed("drawio", _renamed(None))).to(equal(False))

    with context("with no drawing beside its file"):
        with it("should pass, having nothing to draw"):
            node = _node(self.graph, self.formats, None, _GraphNode("m/purchase", {}))
            expect(node._drawn_renamed("drawio", _renamed(self.kept))).to(equal(True))


with description("a persistent node's place in a format besides the file its tools named it by") as self:
    with before.each:
        self.graph = _Graph(DrawnModel())

    with context("written in another file of the format"):
        with it("should be its place in that file"):
            card = Location("cart-model.md", 4, 9)
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"python": Location("cart.py", 1, 20), "markdown": card}))
            expect(node._other_place_in("markdown")).to(equal(card))

    with context("written in the format only in the file its tools named it by"):
        with it("should be none"):
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"markdown": Location("cart.md", 1, 3)}))
            expect(node._other_place_in("markdown")).to(equal(None))

    with context("written in no file of the format"):
        with it("should be none"):
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"markdown": Location("cart.md", 1, 3)}))
            expect(node._other_place_in("drawio")).to(equal(None))
