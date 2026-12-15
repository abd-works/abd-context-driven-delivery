"""Clean Engineering's formats take a render's model from the knowledge graph whenever the graph's reading holds the
whole model the files write: a model document, which the reading keeps as it read it, and code, whose classes, members,
signatures and relationships the reading keeps, are rendered into any format from that model, so the files are read
once, by the graph, and not again by the render."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DOCUMENT = "shop/.context/shop-model.md"
_MODEL = """# Shop model

**Module:** `shop`

## sales

### Order <<Aggregate Root>>

+ Order(number: str)
------
+ number: str
+ lines: list[OrderLine]

### OrderLine <<Entity>>

------
+ quantity: int
"""
_CODE = "class Order:\n    def total(self) -> int:\n        return 0\n"


with description("Clean Engineering's formats") as self:
    with before.all:
        self.formats = CleanEngineering(fidelity="model").formats

    with context("rendering a model document"):
        with it("should take the model the knowledge graph holds of it, into a code format"):
            expect(self.formats.draws_from_graph(Format("python"), [Path(_DOCUMENT)])).to(equal(True))

        with it("should take the model the knowledge graph holds of it, into another document format"):
            expect(self.formats.draws_from_graph(Format("json"), [Path(_DOCUMENT)])).to(equal(True))

    with context("rendering code into another code format"):
        with it("should take the class model the knowledge graph holds of the code, its members, signatures and relationships"):
            expect(self.formats.draws_from_graph(Format("typescript"), [Path("shop/order.py")])).to(equal(True))

    with context("rendering a model document the graph read"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _MODEL, "shop/order.py": _CODE})
            drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / _DOCUMENT])
            self.from_graph = self.formats.render(RenderRequest(Format("python"), _MODEL, Format("markdown"), drawn=drawn)).content
            self.from_text = self.formats.render(RenderRequest(Format("python"), _MODEL, Format("markdown"))).content

        with it("should write the code its text writes"):
            expect(self.from_graph).to(equal(self.from_text))

    with context("rendering the code of a session whose graph was opened by names"):
        with before.all:
            folder = SPEC_FOLDERS.temporary()
            root = Path(folder.name).resolve()
            (root / "shop").mkdir()
            (root / "shop" / "order.py").write_text(_CODE, encoding="utf-8")
            graph = Graph(PRACTICE_CATALOGUE.create_all())
            graph.reads.open_names(root)
            practice = graph.practices.of(CleanEngineering)
            with patch.object(CleanEngineering, "session", SimpleNamespace(work_root=root, graph=graph, checkout=SimpleNamespace(root=root))):
                self.rendered = practice.formats.render(RenderRequest(Format("typescript"), source=Format("python"))).content
            folder.cleanup()

        with it("should write the classes of its files, which the graph reads for it"):
            expect(str(self.rendered)).to(contain("class Order"))

    # The heavy tier, 2026-12-03: a refresh a chat's call asks for is read in a worker process, which hands the server
    # the document's nodes but not the model it read, so the model the server held was the one it read first.
    with context("rendering a model document changed since the graph's reading read it in this process"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _MODEL})
            (fixture.root / _DOCUMENT).write_text(_MODEL.replace("+ quantity: int", "+ quantity: int\n\n### Invoice <<Entity>>\n\n------\n+ total: int"), encoding="utf-8")
            drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / _DOCUMENT])
            self.classes = [oclass.name for oclass in drawn.every_class()]

        with it("should take the model the document holds now"):
            expect(self.classes).to(equal(["Order", "OrderLine", "Invoice"]))
