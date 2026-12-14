"""A class model drawing beside a model document is a render format (CDR 0006): the knowledge graph reads the model
document, the fidelity's current format, and holds nothing of the drawing, so a render of the drawing back to markdown
or code reads the drawing from disk while it runs, and keeps nothing of it after."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from harness.graph.rule_fixture import RuleFixture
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


def _drawing_of(document: str) -> str:
    """The class diagram drawn from document, with Order renamed Purchase on the drawing alone."""
    return DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(document.replace("## Order\n", "## Purchase\n")))


with description("a class model drawing beside a model document") as self:
    with before.all:
        self.formats = CleanEngineering(fidelity="model").formats

    with context("read into the knowledge graph"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _SHOP_MODEL, _DRAWING: _drawing_of(_SHOP_MODEL)})
            self.drawing = self.fixture.root / _DRAWING

        with it("should be read by the render itself, never drawn from the graph"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.drawing])).to(equal(False))

        with it("should give the graph no model of it to draw"):
            expect(self.formats.drawn_in(self.fixture.practice.reading.graph, [self.drawing])).to(equal(None))

        with it("should still draw the model document from the graph"):
            expect(self.formats.draws_from_graph(Format("drawio"), [self.fixture.root / _DOCUMENT])).to(equal(True))

    with context("drawn beside no document the graph reads"):
        with it("should be read by the render itself"):
            expect(self.formats.draws_from_graph(Format("markdown"), [Path(".context/notes.drawio")])).to(equal(False))
