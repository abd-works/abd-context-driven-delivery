"""A domain model drawing beside a domain model or the bounded-context map is a render format (CDR 0006): the
knowledge graph reads the document, the fidelity's current format, and holds nothing of the drawing, so a render of the
drawing back to markdown or code reads the drawing from disk while it runs, and keeps nothing of it after."""

import xml.etree.ElementTree as ET
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap
from harness.graph.rule_fixture import RuleFixture
from harness.markdown.format import Format
from harness.guidance.practice_formats import Written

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


def _links_drawn(fixture: RuleFixture, document: str) -> list[str]:
    """Where each box of the drawing of document leads, as the graph of fixture draws it."""
    path = fixture.root / document
    drawn = GraphDomainMap(fixture.practice.reading).drawn([path])
    text = DrawIOBoundedContextMap().render(drawn, Written(folder=path.parent))
    return sorted(box.get("link") for box in ET.fromstring(text).iter("UserObject") if box.get("link"))


with description("a domain model whose block another domain model describes too") as self:
    with before.all:
        self.other = "src/.context/other-domain-model.md"
        self.fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL, self.other: _MODEL})

    with it("should be drawn with each box leading to its own heading, whichever document the block keeps its place in"):
        links = {document: _links_drawn(self.fixture, document) for document in (_DOCUMENT, self.other)}
        expect(links).to(equal({document: [f"{Path(document).name}#cart-aggregate-root-entity"] for document in (_DOCUMENT, self.other)}))

    with it("should be drawn saying the path of its one aggregate"):
        paths = [aggregate.node_path for document in (_DOCUMENT, self.other) for aggregate in GraphDomainMap(self.fixture.practice.reading).drawn([self.fixture.root / document]).every_aggregate]
        expect(paths).to(equal(["sales/cart"] * 2))
