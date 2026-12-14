"""A domain model drawing beside a domain model or the bounded-context map is a render format (CDR 0006): the
knowledge graph reads the document, the fidelity's current format, and holds nothing of the drawing, so a render of the
drawing back to markdown or code reads the drawing from disk while it runs, and keeps nothing of it after."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from harness.graph.rule_fixture import RuleFixture
from harness.markdown.format import Format

_DOCUMENT = "src/.context/domain-model.md"
_DRAWING = "src/.context/domain-model.drawio"
_MODEL = (
    "# Domain Model — Shop\n"
    "\n"
    "## Sales | custom\n"
    "\n"
    "### Cart\n"
    "\n"
    "#### Cart <<Aggregate Root>> <<Entity>>\n"
    "\n"
    "------\n"
    "+ total: int\n"
    "----\n"
    "+ add(item: str): Cart\n"
)


def _drawing_of(document: str) -> str:
    """The aggregate view drawn from document."""
    return DrawIOBoundedContextMap().render(MarkdownBoundedContextMap().parse(document))


with description("a domain model drawing beside a domain model") as self:
    with before.all:
        self.formats = Ddd(fidelity="model").formats

    with context("read into the knowledge graph"):
        with before.all:
            self.fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL, _DRAWING: _drawing_of(_MODEL)})
            self.drawing = self.fixture.root / _DRAWING

        with it("should be read by the render itself, never drawn from the graph"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.drawing])).to(equal(False))

        with it("should give the graph no map of it to draw"):
            expect(self.formats.drawn_in(self.fixture.practice.reading.graph, [self.drawing])).to(equal(None))

        with it("should still draw the domain model from the graph"):
            expect(self.formats.draws_from_graph(Format("drawio"), [self.fixture.root / _DOCUMENT])).to(equal(True))

    with context("drawn beside no document the graph reads"):
        with it("should be read by the render itself"):
            expect(self.formats.draws_from_graph(Format("markdown"), [Path("src/.context/notes.drawio")])).to(equal(False))
