"""BDD's formats take a render's spec from the knowledge graph: a spec file the graph's BDD reading read is rendered from
the describe tree the reading keeps of it, so the render does not parse the file again."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.bdd.bdd import Bdd
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format

_SPEC = "src/cart/cart_spec.py"
_CART_SPEC = '''\
from mamba import context, description, it


with description("a cart"):
    with context("with a book added"):
        with it("should total the book's price"):
            expect(cart.total).to(equal(12))
'''


with description("BDD's formats") as self:
    with before.all:
        self.formats = Bdd(fidelity="behavior").formats
        self.fixture = RuleFixture(Bdd, {_SPEC: _CART_SPEC})
        self.reading = self.fixture.practice.reading

    with context("rendering a spec file the graph read"):
        with it("should take the describe tree the knowledge graph holds of it"):
            expect(self.formats.draws_from_graph(Format("typescript"), [self.fixture.root / _SPEC])).to(equal(True))

        with it("should write what its text writes"):
            drawn = self.formats.drawn_in(self.reading.graph, [self.fixture.root / _SPEC])
            from_graph = self.formats.render(RenderRequest(Format("typescript"), _CART_SPEC, Format("python"), drawn=drawn)).content
            from_text = self.formats.render(RenderRequest(Format("typescript"), _CART_SPEC, Format("python"))).content
            expect(from_graph).to(equal(from_text))

    with context("rendering a file that is no spec"):
        with it("should read the file itself"):
            expect(self.formats.draws_from_graph(Format("typescript"), [Path("src/cart/cart.py")])).to(equal(False))

    with context("rendering a spec changed since the graph's reading read it in this process"):
        with before.all:
            fixture = RuleFixture(Bdd, {_SPEC: _CART_SPEC})
            self.formats.drawn_in(fixture.practice.reading.graph, [fixture.root / _SPEC])
            (fixture.root / _SPEC).write_text(_CART_SPEC + '\n        with it("should hold one line"):\n            pass\n', encoding="utf-8")
            self.drawn = self.formats.drawn_in(fixture.practice.reading.graph, [fixture.root / _SPEC])

        with it("should take the describe tree the file holds now"):
            context_block = self.drawn.descriptions[0].children_in_order()[0]
            expect([child.name for child in context_block.children_in_order()]).to(equal(["should total the book's price", "should hold one line"]))
