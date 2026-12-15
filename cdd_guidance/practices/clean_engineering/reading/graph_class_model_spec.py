"""A class diagram drawn from the knowledge graph: the class model the graph holds of the files rendered, each class
carrying the place its node gives it, which its card links to. A model document draws the class model the graph's own
reading holds for it, each class tied to its node by its place in the document, never by its name; code draws the
classes its nodes hold. A model read from text, which no node made, draws no link."""

import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import WhiteboardCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import Written

_DOCUMENT = ".context/shop-model.md"
_SHOP_MODEL = """# Shop model

## sales

### Order <<Aggregate Root>>

------
+ number: str
----
+ add_line(product: str): None

### OrderLine <<Entity>>

------
+ quantity: int
"""
_CODE = "shop/order.py"
_ORDER_CODE = '''class Order:
    """An order a customer places."""

    def __init__(self, number: str) -> None:
        self.number = number

    def add_line(self, product: str) -> None:
        self.product = product
'''

_DESCRIBED_CODE = '''class Line:
    """One product on an order."""

    def __init__(self, product: str) -> None:
        self.product = product


class Order:
    """An order a customer places."""

    def __init__(self, number: str) -> None:
        self.number = number
        self._lines = []

    def add_line(self, product: str) -> Line:
        """Add a line for product."""
        line = Line(product)
        self._lines.append(line)
        return line

    @staticmethod
    def create(number: str) -> "Order":
        return Order(number)
'''


def _linked_by_name(text: str) -> dict:
    """Each linked class card's name with the link it carries."""
    from cdd_guidance.practices.clean_engineering.model.drawio.page.drawio_page import class_name_in

    return {class_name_in(holder.attrib.get("label", "")): holder.attrib.get("link", "") for holder in ET.fromstring(text).iter("UserObject") if holder.attrib.get("link")}


def _class_names(model) -> list:
    return [oclass.name for module in model.modules for oclass in module.classes]


with description("a class diagram drawn from the knowledge graph") as self:
    with context("of a model document"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _SHOP_MODEL})
            self.drawn = GraphClassModel(self.fixture.practice.reading).drawn([self.fixture.root / _DOCUMENT])
            self.text = DrawIOCleanEngineeringModel().render(self.drawn, Written(folder=self.fixture.root / ".context"))
            self.links = _linked_by_name(self.text)

        with it("should draw the classes the document describes, as the graph's reading holds them"):
            expect(_class_names(self.drawn)).to(equal(["Order", "OrderLine"]))

        with it("should link a class card to the heading its node is written at in the document"):
            expect(self.links["Order"]).to(equal("shop-model.md#order-aggregate-root"))

        with it("should link each other class card to its own heading"):
            expect(self.links["OrderLine"]).to(equal("shop-model.md#orderline-entity"))

    with context("of a model document written after the reading last read its documents"):
        with before.all:
            # A graph built in a worker process, as the cdd server's are, reads its documents there: the reading in the
            # server read them once, before this one was written.
            self.fixture = RuleFixture(CleanEngineering, {_CODE: _ORDER_CODE})
            reading = self.fixture.practice.reading
            reading.model_documents.model_of(_DOCUMENT)
            (self.fixture.root / _DOCUMENT).parent.mkdir(parents=True, exist_ok=True)
            (self.fixture.root / _DOCUMENT).write_text(_SHOP_MODEL, encoding="utf-8")
            self.drawn = GraphClassModel(reading).drawn([self.fixture.root / _DOCUMENT])

        with it("should draw every class the document describes, as it is now"):
            expect(_class_names(self.drawn)).to(equal(["Order", "OrderLine"]))

    with context("of code a model document also describes, its card at the path of the code's class"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_CODE: _ORDER_CODE, "shop/.context/shop-model.md": _SHOP_MODEL})
            self.drawn = GraphClassModel(self.fixture.practice.reading).drawn([self.fixture.root / _CODE])
            self.links = _linked_by_name(DrawIOCleanEngineeringModel().render(self.drawn, Written(folder=self.fixture.root / "shop")))

        with it("should draw the classes the code declares"):
            expect(_class_names(self.drawn)).to(equal(["Order"]))

        with it("should link a class card to the heading of the model document that describes it"):
            expect(self.links["Order"]).to(equal(".context/shop-model.md#order-aggregate-root"))

    with context("of a model document whose class another document, read first, describes too"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_CODE: _ORDER_CODE, "shop/.context/a-model.md": _SHOP_MODEL, "shop/.context/b-model.md": _SHOP_MODEL})
            self.reading = self.fixture.practice.reading

        with it("should link the class's card in each document to its heading there"):
            for document in ("a-model.md", "b-model.md"):
                drawn = GraphClassModel(self.reading).drawn([self.fixture.root / "shop/.context" / document])
                links = _linked_by_name(DrawIOCleanEngineeringModel().render(drawn, Written(folder=self.fixture.root / "shop/.context")))
                expect(links["Order"]).to(equal(f"{document}#order-aggregate-root"))

        with it("should say of the class in each the path of its one node"):
            paths = {GraphClassModel(self.reading).drawn([self.fixture.root / "shop/.context" / document]).every_class()[0].node_path for document in ("a-model.md", "b-model.md")}
            expect(paths).to(equal({next(node.path for node in self.reading.in_graph.nodes("OoadClass") if node.name == "Order")}))

    with context("of code no model document describes"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_CODE: _ORDER_CODE})
            self.drawn = GraphClassModel(self.fixture.practice.reading).drawn([self.fixture.root / _CODE])
            self.links = _linked_by_name(DrawIOCleanEngineeringModel().render(self.drawn, Written(folder=self.fixture.root / "shop")))

        with it("should link a class card to the code it is declared in"):
            expect(self.links["Order"]).to(equal("order.py"))

    with context("of code whose classes say what they are for and what their operations call"):
        with before.all:
            fixture = RuleFixture(CleanEngineering, {_CODE: _DESCRIBED_CODE})
            drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / _CODE])
            self.order = next(oclass for oclass in drawn.every_class() if oclass.name == "Order")
            self.operations = {operation.name: operation for operation in self.order.operations}

        with it("should draw what the class is for, as its code says it"):
            expect(self.order.intent).to(equal("An order a customer places."))

        with it("should draw what an operation does, as its code says it"):
            expect(self.operations["add_line"].description).to(equal("Add a line for product."))

        with it("should draw what an operation calls"):
            expect(self.operations["add_line"].callees).to(equal(["Line", "append"]))

        with it("should draw an operation that belongs to the class, not to an instance, as static"):
            expect(self.operations["create"].is_static).to(equal(True))

        with it("should draw an operation's statements, as its code writes them, so a render into another language translates them"):
            expect(self.operations["add_line"].body.text).to(equal("line = Line(product)\nself._lines.append(line)\nreturn line"))

        with it("should draw an operation's statements in the language its code is written in"):
            from cdd_guidance.practices.source_code.code_body import PYTHON

            expect(self.operations["add_line"].body.language is PYTHON).to(equal(True))

    with context("of files the graph holds no class of"):
        with it("should draw nothing"):
            fixture = RuleFixture(CleanEngineering, {_CODE: _ORDER_CODE})
            expect(GraphClassModel(fixture.practice.reading).drawn([fixture.root / "shop/notes.md"])).to(equal(None))

    with context("read from text, which no node of the graph made"):
        with it("should draw no link"):
            text = DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(_SHOP_MODEL), Written(folder=None))
            expect(_linked_by_name(text)).to(equal({}))

    with context("with a class no node of the graph is written at"):
        with it("should say the render drew that class without a link"):
            from harness.guidance.link_target import LinkTarget
            from harness.guidance.practice_formats import RenderRequest
            from harness.markdown.format import Format

            drawn = MarkdownCleanEngineeringModel().parse(_SHOP_MODEL)
            drawn.every_class()[0].node_place = LinkTarget(Path("shop-model.md"), "order-aggregate-root", 5)
            fidelity = CleanEngineering(fidelity="model").fidelities.current
            rendered = RenderRequest(Format("drawio"), "", Format("markdown"), fidelity=fidelity, drawn=drawn).render()
            expect(rendered.unlinked).to(equal("Drawn without links: OrderLine. No node of the knowledge graph is written where each is, and every link comes from the graph."))

    with context("of module cards, drawn as a modules view"):
        with before.all:
            card = "# shop\n\n- **Purpose:** take orders\n- **Seam (terms):** Order\n- **Dependencies (one-way):** none\n"
            self.fixture = RuleFixture(CleanEngineering, {"shop/.context/module-context.md": card, _CODE: _ORDER_CODE})
            self.drawn = GraphClassModel(self.fixture.practice.reading).drawn([self.fixture.root / "shop/.context/module-context.md"])
            self.text = DrawIOCleanEngineeringModel().render(self.drawn, Written(folder=self.fixture.root))
            subprocess.run(["git", "init", "-q", "-b", "main", str(self.fixture.root)], check=True)
            subprocess.run(["git", "-C", str(self.fixture.root), "remote", "add", "origin", "https://github.com/org/shop.git"], check=True)
            self.board = WhiteboardCleanEngineeringModel().render(self.drawn, Written(folder=self.fixture.root))

        with it("should link each module's box to the module card its folder's node is described in"):
            expect('link="shop/.context/module-context.md"' in self.text).to(equal(True))

        with it("should end each module's words on a board with a link to its module card where the checkout's origin shows it"):
            expect("[module-context.md](https://github.com/org/shop/blob/main/shop/.context/module-context.md#L1)" in self.board).to(equal(True))

        with context("whose heading names the module otherwise than its folder"):
            with it("should still link the module's box to its card, tied to its folder's node by the card's place, never by the name"):
                card = "# Shop ordering\n\n- **Purpose:** take orders\n- **Seam (terms):** Order\n- **Dependencies (one-way):** none\n"
                fixture = RuleFixture(CleanEngineering, {"shop/.context/module-context.md": card, _CODE: _ORDER_CODE})
                drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / "shop/.context/module-context.md"])
                expect('link="shop/.context/module-context.md"' in DrawIOCleanEngineeringModel().render(drawn, Written(folder=fixture.root))).to(equal(True))

        with context("of a folder no node of the graph is read from"):
            with before.all:
                shop = "# shop\n\n- **Purpose:** take orders\n- **Seam (terms):** Order\n- **Dependencies (one-way):** none\n"
                lost = "# lost\n\n- **Purpose:** nothing\n- **Seam (terms):** Nothing\n- **Dependencies (one-way):** none\n"
                fixture = RuleFixture(CleanEngineering, {"shop/.context/module-context.md": shop, _CODE: _ORDER_CODE})
                (fixture.root / "lost/.context").mkdir(parents=True)
                (fixture.root / "lost/.context/module-context.md").write_text(lost, encoding="utf-8")
                cards = [fixture.root / "shop/.context/module-context.md", fixture.root / "lost/.context/module-context.md"]
                self.lost_drawn = GraphClassModel(fixture.practice.reading).drawn(cards)

            with it("should draw the module without a link"):
                expect([module.name for module in self.lost_drawn.modules if module.node_place is None]).to(equal(["lost"]))

            with it("should say the render drew that module without a link"):
                from harness.guidance.practice_formats import RenderRequest
                from harness.markdown.format import Format

                fidelity = CleanEngineering(fidelity="modules").fidelities.current
                rendered = RenderRequest(Format("drawio"), "", Format("markdown"), fidelity=fidelity, drawn=self.lost_drawn).render()
                expect(rendered.unlinked).to(equal("Drawn without links: lost. No node of the knowledge graph is written where each is, and every link comes from the graph."))
