"""A domain model drawing read back from the knowledge graph: a drawio or whiteboard drawn beside a domain model or the
bounded-context map is a map the graph's DDD reading keeps, read once and again only once written since, so a render of
it back to markdown or code takes that map and never parses the drawing, not even as markdown in a render's worker
process. Each class card it draws carries the place of the building block at the card's path in the document beside it;
a card renamed on the drawing alone stands at a path the document does not hold, and carries none."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import RenderRequest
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
_MAP = "src/.context/bounded-context-map.md"
_CONTEXTS = "# Bounded Context Map — Shop\n\n## Sales | custom\n\n### Cart\n"
_INVOICE = "\n### Invoice\n\n#### Invoice <<Aggregate Root>> <<Entity>>\n\n------\n+ amount: int\n"


def _drawing_of(document: str) -> str:
    """The aggregate view drawn from document."""
    return DrawIOBoundedContextMap().render(MarkdownBoundedContextMap().parse(document))


def _renamed_drawing_of(document: str) -> str:
    """The aggregate view drawn from document, with the class Cart renamed Basket on the drawing alone."""
    return _drawing_of(document.replace("#### Cart <<", "#### Basket <<"))


def _cards(drawn) -> list:
    return [oclass for aggregate in drawn.every_aggregate for oclass in aggregate.classes]


def _places(drawn) -> dict:
    """Each class card's name with the place it carries, as a record."""
    return {oclass.name: oclass.node_place.record() if oclass.node_place is not None else None for oclass in _cards(drawn)}


with description("a domain model drawing the knowledge graph read") as self:
    with before.all:
        self.formats = Ddd(fidelity="model").formats

    with context("drawn beside a domain model"):
        with before.all:
            self.fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL, _DRAWING: _drawing_of(_MODEL)})
            self.drawing = self.fixture.root / _DRAWING
            self.drawn = self.formats.drawn_in(self.fixture.practice.reading.graph, [self.drawing])

        with it("should take the map the graph holds of it, though it is a drawing"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.drawing])).to(equal(True))

        with it("should draw the class cards the drawing draws"):
            expect([oclass.name for oclass in _cards(self.drawn)]).to(equal(["Cart"]))

        with it("should place each card at the heading of the building block at its path in the document"):
            expect(_cards(self.drawn)[0].node_place.anchor).to(equal("cart-aggregate-root-entity"))

        with context("handed to a render's worker process"):
            with before.all:
                request = RenderRequest(Format("markdown"), _drawing_of(_MODEL), Format("drawio"))
                self.handed = self.formats.drawn_from_order(self.formats.drawn_order(self.drawn), request)

            with it("should give each card the place the graph gave it, read from the drawing the order carries"):
                expect(_places(self.handed)).to(equal(_places(self.drawn)))

    with context("whose card a person renamed on the drawing alone"):
        with it("should place the card nowhere, since the document holds no class at its path"):
            fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL, _DRAWING: _renamed_drawing_of(_MODEL)})
            drawn = self.formats.drawn_in(fixture.practice.reading.graph, [fixture.root / _DRAWING])
            expect(_places(drawn)).to(equal({"Basket": None}))

    with context("changed since the graph's reading read it in this process"):
        with before.all:
            fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL, _DRAWING: _drawing_of(_MODEL)})
            graph = fixture.practice.reading.graph
            self.formats.drawn_in(graph, [fixture.root / _DRAWING])
            (fixture.root / _DRAWING).write_text(_drawing_of(_MODEL + _INVOICE), encoding="utf-8")
            self.drawn = self.formats.drawn_in(graph, [fixture.root / _DRAWING])

        with it("should take the aggregates the drawing holds now"):
            expect([aggregate.name for aggregate in self.drawn.every_aggregate]).to(equal(["Cart", "Invoice"]))

    with context("a bounded-context map written since the graph's reading read it"):
        with before.all:
            fixture = RuleFixture(Ddd, {_MAP: _CONTEXTS})
            graph = fixture.practice.reading.graph
            self.formats.drawn_in(graph, [fixture.root / _MAP])
            (fixture.root / _MAP).write_text(_CONTEXTS + "\n## Billing | custom\n\n### Invoice\n", encoding="utf-8")
            self.drawn = self.formats.drawn_in(graph, [fixture.root / _MAP])

        with it("should draw the aggregates the map holds now"):
            expect([aggregate.name for aggregate in self.drawn.every_aggregate]).to(equal(["Cart", "Invoice"]))

    with context("drawn beside no document the graph reads"):
        with it("should be read by the render itself"):
            expect(self.formats.draws_from_graph(Format("markdown"), [Path("src/.context/notes.drawio")])).to(equal(False))
