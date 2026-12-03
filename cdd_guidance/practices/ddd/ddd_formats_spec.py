"""DDD's formats take a render's model from the knowledge graph whenever the graph's reading holds the whole model the
files write: a domain model document, which the reading keeps as it read it, is rendered into any format from that map,
so the document is read once, by the graph, and not again by the render."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format

_DOCUMENT = "src/.context/domain-model.md"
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
_INVOICE = "\n### Invoice\n\n#### Invoice <<Aggregate Root>> <<Entity>>\n\n------\n+ amount: int\n"


with description("DDD's formats") as self:
    with before.all:
        self.formats = Ddd(fidelity="model").formats

    with context("rendering a domain model document"):
        with it("should take the map the knowledge graph holds of it, into a code format"):
            expect(self.formats.draws_from_graph(Format("python"), [Path(_DOCUMENT)])).to(equal(True))

    with context("rendering code into another code format"):
        with it("should read the code itself, since the graph holds only its building blocks"):
            expect(self.formats.draws_from_graph(Format("typescript"), [Path("src/sales/cart.py")])).to(equal(False))

    with context("rendering a domain model document the graph read"):
        with before.all:
            fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL})
            drawn = GraphDomainMap(fixture.practice.reading).drawn([fixture.root / _DOCUMENT])
            self.from_graph = self.formats.render(RenderRequest(Format("python"), _MODEL, Format("markdown"), drawn=drawn)).content
            self.from_text = self.formats.render(RenderRequest(Format("python"), _MODEL, Format("markdown"))).content

        with it("should write the code its text writes"):
            expect(self.from_graph).to(equal(self.from_text))

    with context("rendering a domain model document changed since the graph's reading read it in this process"):
        with before.all:
            fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL})
            reading = fixture.practice.reading
            GraphDomainMap(reading).drawn([fixture.root / _DOCUMENT])
            (fixture.root / _DOCUMENT).write_text(_MODEL + _INVOICE, encoding="utf-8")
            self.drawn = GraphDomainMap(reading).drawn([fixture.root / _DOCUMENT])

        with it("should take the map the document holds now"):
            expect([aggregate.name for aggregate in self.drawn.every_aggregate]).to(equal(["Cart", "Invoice"]))

    with context("rendering a domain model document the graph read, into markdown"):
        with before.all:
            fixture = RuleFixture(Ddd, {_DOCUMENT: _MODEL})
            reading = fixture.practice.reading
            self.formats.render(RenderRequest(Format("markdown"), _MODEL, Format("markdown"), drawn=GraphDomainMap(reading).drawn([fixture.root / _DOCUMENT])))
            self.held = reading.domain_documents.of(_DOCUMENT)

        with it("should leave the map the reading holds as the document wrote it"):
            expect([part.identity for part in [*self.held.map.every_context, *self.held.map.every_aggregate]]).to(equal(["", ""]))
