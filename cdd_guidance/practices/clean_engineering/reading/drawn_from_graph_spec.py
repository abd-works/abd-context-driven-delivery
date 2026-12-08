"""A class model drawing read back from the knowledge graph: a drawio or whiteboard drawn beside a model document is a
model the graph's Clean Engineering reading keeps, read once and again only once written since, so a render of it back
to markdown or code takes that model and never parses the drawing. Each class it draws carries the place of the node
written at the card of the same path in the document beside it; a class renamed on the drawing alone is at no path the
document holds, so it carries none."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format

_DOCUMENT = ".context/shop-model.md"
_DRAWING = ".context/shop-model.drawio"
_SHOP_MODEL = (
    "# sales\n"
    "\n"
    "## Order\n"
    "\n"
    "------\n"
    "+ number: str\n"
    "----\n"
    "+ add_line(product: str): None\n"
    "\n"
    "## OrderLine\n"
    "\n"
    "------\n"
    "+ quantity: int\n"
)
_INVOICE = "\n## Invoice\n\n------\n+ amount: int\n"


def _drawing_of(document: str) -> str:
    """The class diagram drawn from document, with Order renamed Purchase on the drawing alone."""
    return DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(document.replace("## Order\n", "## Purchase\n")))


def _names(model) -> list:
    return [oclass.name for oclass in model.every_class()]


def _places(model) -> dict:
    """Each class's name with the place it carries, as a record."""
    return {oclass.name: oclass.node_place.record() if oclass.node_place is not None else None for oclass in model.every_class()}


with description("a class model drawing the knowledge graph read") as self:
    with before.all:
        self.formats = CleanEngineering(fidelity="model").formats

    with context("drawn beside a model document"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _SHOP_MODEL, _DRAWING: _drawing_of(_SHOP_MODEL)})
            self.drawing = self.fixture.root / _DRAWING
            self.drawn = self.formats.drawn_in(self.fixture.practice.reading.graph, [self.drawing])

        with it("should take the class model the graph holds of it, though it is a drawing"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.drawing])).to(equal(True))

        with it("should draw the classes the drawing draws"):
            expect(_names(self.drawn)).to(equal(["Purchase", "OrderLine"]))

        with it("should place each class at the heading of the card at its path in the document beside it"):
            expect(self.drawn.every_class()[1].node_place.anchor).to(equal("orderline"))

        with it("should give a class renamed on the drawing alone no place"):
            expect(self.drawn.every_class()[0].node_place).to(equal(None))

        with context("handed to a render's worker process"):
            with before.all:
                request = RenderRequest(Format("markdown"), _drawing_of(_SHOP_MODEL), Format("drawio"))
                self.handed = self.formats.drawn_from_order(self.formats.drawn_order(self.drawn), request)

            with it("should give each class the place the graph gave it, read from the drawing the order carries"):
                expect(_places(self.handed)).to(equal(_places(self.drawn)))

    with context("changed since the graph's reading read it in this process"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _SHOP_MODEL, _DRAWING: _drawing_of(_SHOP_MODEL)})
            graph = fixture.practice.reading.graph
            self.formats.drawn_in(graph, [fixture.root / _DRAWING])
            (fixture.root / _DRAWING).write_text(_drawing_of(_SHOP_MODEL + _INVOICE), encoding="utf-8")
            self.drawn = self.formats.drawn_in(graph, [fixture.root / _DRAWING])

        with it("should take the classes the drawing holds now"):
            expect(_names(self.drawn)).to(equal(["Purchase", "OrderLine", "Invoice"]))

    with context("drawn beside no document the graph reads"):
        with it("should be read by the render itself"):
            expect(self.formats.draws_from_graph(Format("markdown"), [Path(".context/notes.drawio")])).to(equal(False))
