"""A persistent node moved under another parent by the one operation the base node gives every kind: its own lines, and
those of every node under it, written under the parent's heading at the place asked for, and the move taken by the
knowledge graph as a read of those lines gives it, each node and each link to it kept. A domain class of a DDD model
document, moved between aggregates, stands for every kind headed in a markdown file (card 5db4edae90fe)."""

import re
import shutil
from pathlib import Path

from expects import be, be_empty, contain, equal, expect, match, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.ddd.model.building_blocks import DomainClass
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext
from harness.graph.change_log import NodeChange
from harness.graph.drawn_again import DrawnAgain
from harness.graph.edit_write import EditWrite
from harness.graph.graph import Graph
from harness.graph.node_move import NodeNotMovable
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL = "shop/.context/domain-model.md"
_OTHER_MODEL = "money/.context/domain-model.md"
_ORDER_CARD = """#### Order <<Aggregate Root>> <<Entity>>

------
+ << composition >> lines: OrderLine
----
+ total(): int
"""
_LINE_CARD = """#### OrderLine <<Value Object>>

------
+ price: int
----
"""
_NOTE_CARD = """#### Note <<Value Object>>

------
+ words: str
----
"""
_BOOK_CARD = """#### Book <<Aggregate Root>> <<Entity>>

------
+ title: str
----
"""
_ORDERING = "# Domain Model\n\n## Ordering | custom\n\n### Order\n\nAn order keeps its lines.\n\n"
_BASKET = "### Basket\n\nWhat is not paid yet.\n\n"
_CATALOG = "## Catalog | custom\n\n### Book\n\nA book on sale.\n\n"
_TEXT = f"{_ORDERING}{_ORDER_CARD}\n{_LINE_CARD}\n{_NOTE_CARD}\n{_BASKET}{_CATALOG}{_BOOK_CARD}"
_OTHER_TEXT = "# Domain Model\n\n## Billing | custom\n\n### Invoice\n\nWhat is owed.\n"


class _DomainModelOnGraph:
    """A domain model document read into a knowledge graph of its own, beside another model's document."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made())
        for file, text in ((_MODEL, _TEXT), (_OTHER_MODEL, _OTHER_TEXT)):
            (self.root / file).parent.mkdir(parents=True)
            (self.root / file).write_text(text, encoding="utf-8", newline="\n")
        self.practice = self._read()

    @property
    def graph(self) -> Graph:
        return self.practice.reading.in_graph.graph

    def _read(self):
        graph = Graph()
        graph.load_files(str(self.root), ["ddd"], [_MODEL, _OTHER_MODEL])
        return graph.practices.named("ddd")

    def node(self, path: str):
        return self.practice.reading.in_graph.node_at_path(path)

    def card(self, path: str):
        return DomainClass.from_graph_node(self.node(path), self.practice)

    def aggregate(self, path: str):
        return Aggregate.from_graph_node(self.node(path), self.practice)

    def bounded_context(self, path: str):
        return BoundedContext.from_graph_node(self.node(path), self.practice)

    @property
    def text(self) -> str:
        return (self.root / _MODEL).read_text(encoding="utf-8")

    def drawn(self, file: str) -> str:
        """The drawing of the model the graph now holds, drawn in file beside the document."""
        drawing = (self.root / _MODEL).with_name(file)
        DrawnAgain(self.graph.render_stamps, drawing, Format("drawio")).drawn_from_graph(self.practice.formats, self.graph, [self.root / _MODEL])
        return drawing.read_text(encoding="utf-8")

    @property
    def drawing(self) -> str:
        return (self.root / _MODEL).with_suffix(".drawio").read_text(encoding="utf-8")

    @property
    def held(self) -> list:
        return _said(self.practice)

    @property
    def read_afresh(self) -> list:
        return _said(self._read())

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _said(practice) -> list:
    """Every node the graph holds of practice, at its path, its lines and its facts, and every edge, each node's
    children in their order."""
    in_graph = practice.reading.in_graph
    nodes = sorted((node.path, node.type, node.node_id, node.source.file, node.source.start_line, node.source.end_line, str(node.facts)) for node in in_graph.nodes() if node.source is not None)
    edges = [(node.path, kind, [edge.child.path for edge in in_graph.edge_index.from_parent(kind, node)]) for node in in_graph.nodes() for kind in in_graph.edge_index.kinds]
    return [*nodes, *sorted(edge for edge in edges if edge[2])]


def _cells(drawing: str) -> list[str]:
    """The id of each cell of drawing, in no order."""
    return sorted(re.findall(r'<(?:mxCell|UserObject|object)\b[^>]*?\bid="([^"]+)"', drawing))


def _refusal(edit) -> str:
    """What the refusal edit raises says."""
    try:
        edit()
    except NodeNotMovable as refused:
        return str(refused)
    return ""


with description("a persistent node moved under another parent"):
    with before.each:
        self.on = _DomainModelOnGraph()

    with after.each:
        self.on.removed()

    with context("that holds no node yet"):
        with before.each:
            self.line = self.on.node("ordering/order/order-line")
            self.typed = self.on.node("ordering/order/order/lines")
            self.on.card("ordering/order/order-line").moved_under(self.on.aggregate("ordering/basket"))

        with it("should write its lines under the parent's heading, every other line as it was"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_ORDER_CARD}\n{_NOTE_CARD}\n{_BASKET}{_LINE_CARD}\n{_CATALOG}{_BOOK_CARD}"))

        with it("should be the same node, at its path under the parent"):
            expect(self.on.node("ordering/basket/order-line")).to(be(self.line))

        with it("should keep each link from another node to it"):
            edges = self.on.practice.reading.in_graph.edge_index.from_parent("hasType", self.typed)
            expect([edge.child for edge in edges]).to(equal([self.line]))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("just before a node the parent holds"):
        with before.each:
            self.on.card("ordering/order/order-line").moved_under(self.on.aggregate("catalog/book"), before="catalog/book/book")

        with it("should write its lines just before that node's heading"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_ORDER_CARD}\n{_NOTE_CARD}\n{_BASKET}{_CATALOG}{_LINE_CARD}\n{_BOOK_CARD}"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("whose lines end the file"):
        with before.each:
            self.on.card("ordering/order/order-line").moved_under(self.on.aggregate("catalog/book"))

        with it("should write its lines last, parted by a blank line, the file ending as it did"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_ORDER_CARD}\n{_NOTE_CARD}\n{_BASKET}{_CATALOG}{_BOOK_CARD}\n{_LINE_CARD}"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("from the end of the file"):
        with before.each:
            self.on.card("catalog/book/book").moved_under(self.on.aggregate("ordering/basket"))

        with it("should write its lines under the parent, the file ending as it did"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_ORDER_CARD}\n{_LINE_CARD}\n{_NOTE_CARD}\n{_BASKET}{_BOOK_CARD}\n{_CATALOG}".rstrip("\n") + "\n"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("that is the parent it has, to its last place"):
        with before.each:
            self.on.card("ordering/order/order-line").moved_under(self.on.aggregate("ordering/order"))

        with it("should write its lines after those of every node the parent holds"):
            expect(self.on.text).to(equal(f"{_ORDERING}{_ORDER_CARD}\n{_NOTE_CARD}\n{_LINE_CARD}\n{_BASKET}{_CATALOG}{_BOOK_CARD}"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.held).to(equal(self.on.read_afresh))

    with context("that is the parent it has, where it is last already"):
        with it("should leave the file as it was"):
            self.on.card("ordering/order/note").moved_under(self.on.aggregate("ordering/order"))
            expect(self.on.text).to(equal(_TEXT))


with description("a persistent node that cannot move where it is asked to"):
    with before.each:
        self.on = _DomainModelOnGraph()
        self.line = self.on.card("ordering/order/order-line")

    with after.each:
        self.on.removed()

    with context("under a parent its practice's schema puts no node of its kind under"):
        with it("should refuse the move, naming the kind that holds it"):
            expect(_refusal(lambda: self.line.moved_under(self.on.bounded_context("catalog")))).to(contain("Aggregate"))

        with it("should write no line"):
            _refusal(lambda: self.line.moved_under(self.on.bounded_context("catalog")))
            expect(self.on.text).to(equal(_TEXT))

    with context("before a node the parent does not hold"):
        with it("should refuse the move, naming the nodes the parent holds"):
            expect(_refusal(lambda: self.line.moved_under(self.on.aggregate("catalog/book"), before="ordering/order/note"))).to(contain("catalog/book/book"))

    with context("before itself"):
        with it("should refuse the move"):
            expect(_refusal(lambda: self.line.moved_under(self.on.aggregate("ordering/order"), before="ordering/order/order-line"))).not_to(be_empty)

    with context("under a parent written in another file"):
        with it("should refuse the move, naming both files"):
            said = _refusal(lambda: self.line.moved_under(self.on.aggregate("billing/invoice")))
            expect(said).to(contain(_MODEL, _OTHER_MODEL))

    with context("under a parent that holds a node of its name"):
        with it("should refuse the move, naming the node there"):
            self.on.card("ordering/order/note").moved_under(self.on.aggregate("ordering/basket"))
            self.on.card("catalog/book/book").rename("Note")
            expect(lambda: self.on.card("catalog/book/note").moved_under(self.on.aggregate("ordering/basket"))).to(raise_error(NodeNotMovable, contain("ordering/basket/note")))

    # Card 2f2d22bae63b: a move whose kind never says the path it gives would be made unchecked, so it is refused.
    with context("by a move its kind says no path of"):
        with it("should refuse the move, saying the path it would take cannot be told"):
            expect(lambda: self.line.path_moved_to("move_aside", {"to": "ordering/basket"})).to(raise_error(NodeNotMovable, contain("move_aside", "cannot be told")))


with description("the drawing beside the file of a node moved under another parent"):
    with before.each:
        self.on = _DomainModelOnGraph()
        self.on.drawn("domain-model.drawio")
        self.line, basket = self.on.card("ordering/order/order-line"), self.on.aggregate("ordering/basket")
        # A person placed the cell of a node that stays.
        self.placed = re.sub(r'(id="ordering-custom-order--note"[^>]*>\s*(?:<mxCell[^>]*>\s*)?<mxGeometry x=")[^"]*', r"\g<1>395", self.on.drawing)
        self.on.graph.render_stamps.write((self.on.root / _MODEL).with_suffix(".drawio"), self.placed)
        self.change = self.line._with_places_kept(NodeChange("DomainClass", "ordering/order/order-line", _MODEL, "move_under", {"parent": "ordering/basket"}))
        self.line.moved_under(basket)

    with after.each:
        self.on.removed()

    with it("should hold the cells a render of the moved model gives, and none under an id the node had before"):
        self.line.lines_written_in("drawio", self.change)
        expect(_cells(self.on.drawing)).to(equal(_cells(self.on.drawn("fresh.drawio"))))

    with it("should keep each other node's cell where the person placed it"):
        self.line.lines_written_in("drawio", self.change)
        expect(self.on.drawing).to(match(r'(?s).*id="ordering-custom-order--note"[^>]*>\s*(?:<mxCell[^>]*>\s*)?<mxGeometry x="395"'))

    with it("should be drawn again for a change that kept nothing of it"):
        expect(self.line.lines_written_in("drawio", NodeChange("DomainClass", "ordering/order/order-line", _MODEL, "move_under", {"parent": "ordering/basket"}))).to(equal(True))


with description("the formats a move under another parent is written in"):
    with before.each:
        self.on = _DomainModelOnGraph()
        self.card = self.on.card("ordering/order/order-line")

    with after.each:
        self.on.removed()

    with it("should have its own markdown file write it as it is made"):
        expect(self.card.writes_edit_in("markdown", "move_under")).to(equal(EditWrite.OWN_LINES))

    with it("should have each drawing draw it again"):
        expect(self.card.writes_edit_in("drawio", "move_under")).to(equal(EditWrite.DRAWN_AGAIN))

    with it("should have code write nothing of a block no code declares"):
        expect(self.card.writes_edit_in("python", "move_under")).to(equal(EditWrite.NOTHING))
