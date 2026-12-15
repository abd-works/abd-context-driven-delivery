"""A class model drawn as a Draw.io class diagram and read back from it."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path

from expects import equal, expect, have_len
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.base_class_model import CleanEngineeringModel, Module, OoadClass
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.drawio.scanners._drawio_base import DrawioScanner
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from harness.guidance.practice_formats import Written
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _shop() -> CleanEngineeringModel:
    lines = Property(name="lines", type_hint="List[OrderLine]")
    lines.stereotype = "composition"
    lines.arrow.derive()
    order = OoadClass(name="Order", sequential_order=1)
    order.properties = [Property(name="number", type_hint="str"), lines]
    order.operations = [Operation.from_signature("add_line(product: str, quantity: int): OrderLine")]
    line = OoadClass(name="OrderLine", sequential_order=2)
    line.properties = [Property(name="quantity", type_hint="int")]
    model = CleanEngineeringModel(name="Shop", sequential_order=1)
    module = Module(name="sales", sequential_order=1)
    module.classes = [order, line]
    model.modules = [module]
    return model


def _payments() -> CleanEngineeringModel:
    """One payment base with three kinds of payment that derive from it."""
    payment = OoadClass(name="Payment", sequential_order=1)
    payment.properties = [Property(name="amount", type_hint="int")]
    kinds = [OoadClass(name=name, sequential_order=order) for order, name in enumerate(("CardPayment", "CashPayment", "VoucherPayment"), 2)]
    for kind in kinds:
        kind.bases = ["Payment"]
    module = Module(name="billing", sequential_order=1)
    module.classes = [payment] + kinds
    model = CleanEngineeringModel(name="Billing", sequential_order=1)
    model.modules = [module]
    return model


def _class(model, name):
    return next(oclass for module in model.modules for oclass in module.classes if oclass.name == name)


def _inheritance_edges(rendered: str):
    return [cell for cell in ET.fromstring(rendered).iter("mxCell") if cell.get("edge") == "1" and "endArrow=block" in cell.get("style", "")]


def _entry_anchor(edge) -> str:
    return re.search(r"entryX=[^;]+;entryY=[^;]+", edge.get("style")).group(0)


with description("a class model drawn as a Draw.io class diagram"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with context("that is read back"):
        with before.each:
            channel = DrawIOCleanEngineeringModel()
            self.parsed = channel.parse(channel.render(_shop()))

        with it("should keep the module name"):
            expect([module.name for module in self.parsed.modules]).to(equal(["sales"]))

        with it("should keep both classes in their order"):
            expect([oclass.name for oclass in self.parsed.modules[0].classes]).to(equal(["Order", "OrderLine"]))

        with it("should keep each typed property"):
            order = _class(self.parsed, "Order")
            expect([(prop.name, prop.type_hint) for prop in order.properties]).to(
                equal([("number", "str"), ("lines", "List[OrderLine]")])
            )

        with it("should keep the operation with its parameters and return type"):
            add_line = _class(self.parsed, "Order").operations[0]
            expect((add_line.name, [parameter.save() for parameter in add_line.parameters], add_line.return_type)).to(
                equal(("add_line", ["product: str", "quantity: int"], "OrderLine"))
            )

        with it("should keep the composition on the property that holds the lines"):
            relationship = _class(self.parsed, "Order").properties[1].relationship
            expect((relationship.target, relationship.kind)).to(equal(("OrderLine", "composition")))

        with it("should keep the part's own property"):
            expect([prop.name for prop in _class(self.parsed, "OrderLine").properties]).to(equal(["quantity"]))

    with context("that is loaded from a file"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.path = Path(SPEC_FOLDERS.made()) / "shop.drawio"
            self.path.write_text(DrawIOCleanEngineeringModel().render(_shop()), encoding="utf-8")
            self.loaded = DrawIOCleanEngineeringModel().parse(self.path.read_text(encoding="utf-8"))

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should read the classes the file shows"):
            expect([oclass.name for oclass in self.loaded.modules[0].classes]).to(equal(["Order", "OrderLine"]))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


with description("a class model where several classes derive from one base"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with context("that is drawn"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            self.rendered = DrawIOCleanEngineeringModel().render(_payments())
            self.path = Path(SPEC_FOLDERS.made()) / "billing.drawio"
            self.path.write_text(self.rendered, encoding="utf-8")

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should draw one inheritance arrow for each derived class"):
            expect(sorted(edge.get("source") for edge in _inheritance_edges(self.rendered))).to(
                equal(["billing--cardpayment", "billing--cashpayment", "billing--voucherpayment"])
            )

        with it("should end every inheritance arrow at one point on the base"):
            expect({_entry_anchor(edge) for edge in _inheritance_edges(self.rendered)}).to(have_len(1))

        with it("should pass the overlap and anchor layout rules with the shared line"):
            report = DrawioScanner(scan_root=self.path.parent).run_report([str(self.path)])
            rules = [item["rule"] for item in report["violations"]]
            expect([rule for rule in rules if rule in ("edges-do-not-overlap-edges", "distinct-anchor-points")]).to(equal([]))

    with context("that is read back"):
        with before.each:
            channel = DrawIOCleanEngineeringModel()
            self.parsed = channel.parse(channel.render(_payments()))

        with it("should give each derived class its base exactly"):
            expect({name: _class(self.parsed, name).bases for name in ("CardPayment", "CashPayment", "VoucherPayment")}).to(
                equal({"CardPayment": ["Payment"], "CashPayment": ["Payment"], "VoucherPayment": ["Payment"]})
            )

        with it("should give the base no base of its own"):
            expect(_class(self.parsed, "Payment").bases).to(equal([]))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


_ORDERS_MODEL = """# Orders

**Module:** `src`

## Order <<Aggregate Root>>

+ Order(lines: list[OrderLine])
------
+ number: str
+ << composition >> lines: list[OrderLine]
+ history: list[OrderLine]
+ total: Money
+ seller: Seller
+ << association >> bookId: BookId
----
+ total(): Money
+ cancel(reason: str): OrderCancelled

## OrderLine <<Value Object>>

+ OrderLine(title: str, price: Money)
------
+ title: str
+ price: Money
----

## Seller <<Entity>>

+ Seller(name: str)
------
+ name: str
----
"""


def _cards(markdown: str) -> str:
    """The class cards of a class model's markdown, without the title and module lines above them."""
    return markdown[markdown.index("## "):].strip()


def _property_lines(markdown: str, class_name: str) -> list:
    card = markdown[markdown.index(f"## {class_name}"):]
    return [line for line in card.split("------", 1)[1].split("----", 1)[0].splitlines() if line.strip()]


with description("a class model written in markdown"):
    with context("that is read and written again"):
        with before.each:
            self.written = MarkdownCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(_ORDERS_MODEL))

        with it("should write every class card as it was written, adding no relationship"):
            expect(_cards(self.written)).to(equal(_cards(_ORDERS_MODEL)))

    with context("that is drawn as a Draw.io class diagram and written back as markdown"):
        with before.each:
            drawn = DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(_ORDERS_MODEL))
            self.back = MarkdownCleanEngineeringModel().render(DrawIOCleanEngineeringModel().parse(drawn))

        with it("should bring back each property of the class that holds the relationship as it was written"):
            expect(_property_lines(self.back, "Order")).to(equal(_property_lines(_ORDERS_MODEL, "Order")))

        with it("should add no relationship to a property whose type is no class of the model"):
            expect(_property_lines(self.back, "OrderLine")).to(equal(["+ title: str", "+ price: Money"]))

        with it("should bring back every class card as it was written"):
            expect(_cards(self.back)).to(equal(_cards(_ORDERS_MODEL)))


_SHOP_MODEL = """# Shop model

## sales

### Order <<Aggregate Root>>

------
+ number: str

### OrderLine <<Entity>>

------
+ quantity: int
"""


def _linked_by_name(text: str) -> dict:
    """Each linked class card's name with the link it carries."""
    from cdd_guidance.practices.clean_engineering.model.drawio.page.drawio_page import class_name_in

    return {class_name_in(holder.attrib.get("label", "")): holder.attrib.get("link", "") for holder in ET.fromstring(text).iter("UserObject") if holder.attrib.get("link")}


with description("a class diagram drawn from the knowledge graph in the folder that holds its model document") as self:
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.rule_fixture import RuleFixture

        fixture = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_MODEL})
        drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / ".context/shop-model.md"])
        self.text = DrawIOCleanEngineeringModel().render(drawn, Written(folder=fixture.root / ".context"))
        self.links = _linked_by_name(self.text)

    with it("should link a class card to its class's heading in the model document beside the diagram"):
        expect(self.links["Order"]).to(equal("shop-model.md#order-aggregate-root"))

    with it("should leave a class drawn from text, which no node of the graph made, unlinked"):
        text = DrawIOCleanEngineeringModel().render(_shop(), Written(folder=Path(SPEC_FOLDERS.made())))
        expect(_linked_by_name(text)).to(equal({}))

    with it("should read a linked card back as its class"):
        read = DrawIOCleanEngineeringModel().parse(self.text)
        expect([oclass.name for module in read.modules for oclass in module.classes]).to(equal(["Order", "OrderLine"]))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


# The shop's model with an order holding its lines, so its diagram draws an arrow between the two classes.
_SHOP_WITH_LINES = _SHOP_MODEL.replace("+ number: str\n", "+ number: str\n---<<holds>>--> OrderLine\n")


def _arrow_ids(text: str) -> list[str]:
    return [cell.get("id") for cell in ET.fromstring(text).iter("mxCell") if cell.get("edge") == "1"]


# Card 6c328cb97f39: the cells of a drawing before an edit are found by drawing the model onto the drawing as it is, so
# each arrow keeps its route; an arrow kept from the drawing has to say the nodes it joins as one routed anew does, or a
# rename finds no cell to pair it with and the drawing keeps the old arrow beside the new.
with description("a class diagram drawn from the knowledge graph again over itself") as self:
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.drawn_ids import DrawnPaths
        from harness.graph.rule_fixture import RuleFixture

        fixture = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_WITH_LINES})
        drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / ".context/shop-model.md"])
        channel = DrawIOCleanEngineeringModel()
        channel.keep_positioning = True
        with DrawnPaths.gathering() as first_said:
            first = channel.render(drawn, Written(folder=fixture.root / ".context"))
        self.first_said = dict(first_said)
        with DrawnPaths.gathering() as said:
            self.again = channel.render(drawn, Written(previous=first, folder=fixture.root / ".context"))
        self.said = dict(said)
        self.first_arrows = _arrow_ids(first)

    with it("should keep each arrow the drawing holds"):
        expect((len(self.first_arrows), _arrow_ids(self.again))).to(equal((1, self.first_arrows)))

    with it("should say the nodes each kept arrow joins, as the render that routed it said them"):
        expect({arrow: self.said.get(arrow) for arrow in self.first_arrows}).to(equal({arrow: self.first_said[arrow] for arrow in self.first_arrows}))


# Card 19075971dc24: render.render of space/session/practices/.context/practices-model.md over its drawing wrote the
# arrows of PracticeSessionOutput, which holds its fidelity outputs and creates them, twice under one id.
_SHOP_HOLDING_AND_CREATING_LINES = _SHOP_MODEL.replace("+ number: str\n", "+ number: str\n+ << composition >> lines: list[OrderLine]\n---<<creates>>--> OrderLine\n")


with description("a class diagram drawn from the knowledge graph again over itself, where one class relates to another twice") as self:
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.rule_fixture import RuleFixture

        fixture = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_HOLDING_AND_CREATING_LINES})
        drawn = GraphClassModel(fixture.practice.reading).drawn([fixture.root / ".context/shop-model.md"])
        channel = DrawIOCleanEngineeringModel()
        channel.keep_positioning = True
        first = channel.render(drawn, Written(folder=fixture.root / ".context"))
        self.first_arrows = _arrow_ids(first)
        self.again = channel.render(drawn, Written(previous=first, folder=fixture.root / ".context"))

    with it("should keep the arrow between the two once, under its id"):
        expect(_arrow_ids(self.again)).to(equal(self.first_arrows))


def _card_place(text: str, name: str) -> tuple:
    """Where the card of the class called name stands on the drawing text, and its id."""
    from cdd_guidance.practices.clean_engineering.model.drawio.page.drawio_page import class_name_in

    for holder in ET.fromstring(text).iter("UserObject"):
        if class_name_in(holder.attrib.get("label", "")) == name:
            geometry = next(holder.iter("mxGeometry"))
            return holder.get("id"), geometry.get("x"), geometry.get("y")
    return None


def _arrow_ends(text: str) -> list:
    return [(cell.get("id"), cell.get("source"), cell.get("target")) for cell in ET.fromstring(text).iter("mxCell") if cell.get("edge") == "1"]


# Card 4dbe24d09be7: a rename is drawn onto the drawing as it is, told the id the drawing gives each cell before it, so
# the renamed class's card, which the drawing holds under the id its old name gave it, keeps its place and its arrows
# their routes: laid out anew, the class with the most arrows on tools-model.drawio routed its 23 arrows again, 50 s.
with description("a class diagram drawn from the knowledge graph over itself once a class it draws is renamed") as self:
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.drawn_ids import DrawnKeys, DrawnPaths
        from harness.graph.rule_fixture import RuleFixture

        fixture = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_WITH_LINES})
        channel = DrawIOCleanEngineeringModel()
        channel.keep_positioning = True
        with DrawnPaths.gathering() as said:
            self.first = channel.render(GraphClassModel(fixture.practice.reading).drawn([fixture.root / ".context/shop-model.md"]), Written(folder=fixture.root / ".context"))
        order = _card_place(self.first, "Order")[0]
        was = said[order][0]
        now = "/".join([*was.split("/")[:-1], "purchase"])
        renamed = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_WITH_LINES.replace("### Order <<", "### Purchase <<")})
        drawn = GraphClassModel(renamed.practice.reading).drawn([renamed.root / ".context/shop-model.md"])
        with DrawnPaths.held(DrawnKeys(tuple(said), dict(said)).renamed(was, now)):
            self.again = DrawIOCleanEngineeringModel().render(drawn, Written(previous=self.first, folder=renamed.root / ".context"))

    with it("should draw the renamed class's card where the drawing placed its card under its old name"):
        expect(_card_place(self.again, "Purchase")[1:]).to(equal(_card_place(self.first, "Order")[1:]))

    with it("should keep the arrow that joins it, under its id, joining the card by the id it has now"):
        arrow, _source, target = _arrow_ends(self.first)[0]
        expect(_arrow_ends(self.again)).to(equal([(arrow, _card_place(self.again, "Purchase")[0], target)]))


# Card 31d9b81ec20e: a render made only for the ids before a rename routed every arrow the drawing did not hold yet, 65 s
# for the 44 arrows tools-model.drawio lacked, before the edit was answered; the render written after it routes them.
with description("a class diagram drawn from the knowledge graph over a drawing that lacks one of its arrows, only to say the ids of its cells") as self:
    with before.all:
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
        from cdd_guidance.practices.clean_engineering.reading.graph_class_model import GraphClassModel
        from harness.graph.drawn_ids import DrawnPaths
        from harness.graph.rule_fixture import RuleFixture

        lacking = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_MODEL})
        channel = DrawIOCleanEngineeringModel()
        channel.keep_positioning = True
        first = channel.render(GraphClassModel(lacking.practice.reading).drawn([lacking.root / ".context/shop-model.md"]), Written(folder=lacking.root / ".context"))
        related = RuleFixture(CleanEngineering, {".context/shop-model.md": _SHOP_WITH_LINES})
        drawn = GraphClassModel(related.practice.reading).drawn([related.root / ".context/shop-model.md"])
        with DrawnPaths.gathering() as said, DrawnPaths.saying_ids_only():
            self.ids_only = channel.render(drawn, Written(previous=first, folder=related.root / ".context"))
        self.said = dict(said)
        self.arrow = next(cell for cell in ET.fromstring(self.ids_only).iter("mxCell") if cell.get("edge") == "1")

    with it("should say the nodes the arrow it lacked joins"):
        expect(len(self.said[self.arrow.get("id")])).to(equal(3))

    with it("should draw that arrow unrouted, its ends anchored at no side of either card"):
        expect(("exitX" in self.arrow.get("style", ""), list(self.arrow.iter("mxPoint")))).to(equal((False, [])))


def _module_page_after_another(first: str, module: str) -> str:
    """first, a one-page drawing, with its page named for module, as a module's drawing names it, and a copy of the page
    in front of it under the name and id a render gives a page it names for no module, every card on the copy moved, as
    an earlier render left a "CleanEngineering Model" page in front of tools-model.drawio's "tools" page."""
    document = ET.fromstring(first)
    page = document.find("diagram")
    other = ET.fromstring(ET.tostring(page, encoding="unicode"))
    page.set("name", module)
    page.set("id", f"page-{module}")
    for geometry in other.iter("mxGeometry"):
        if geometry.get("x") is not None and geometry.get("relative") != "1":
            geometry.set("x", str(int(float(geometry.get("x"))) + 2000))
    document.insert(0, other)
    return ET.tostring(document, encoding="unicode")


# Card 738d3fbb5159: tools-model.drawio held a page an earlier render left, "CleanEngineering Model", in front of its
# module's page, "tools": a drawing of more than one page was drawn on a page of the render's own name, which the earlier
# page's id matched, with the places of every page's cards read as one, so each render was drawn onto the first page.
with description("a class diagram of one module drawn over a drawing whose page for the module comes after another page") as self:
    with before.all:
        from harness.guidance.kept_document import KeptDocument
        from harness.markdown.format import Format

        channel = DrawIOCleanEngineeringModel()
        channel.keep_positioning = True
        self.previous = _module_page_after_another(channel.render(_shop()), "sales")
        self.again = DrawIOCleanEngineeringModel().render(_shop(), Written(previous=self.previous))
        self.written = ET.fromstring(KeptDocument(Format("drawio")).onto(self.previous, self.again).text)

    with it("should draw the module on the page named for it"):
        expect([(page.get("name"), page.get("id")) for page in ET.fromstring(self.again).iter("diagram")]).to(equal([("sales", "page-sales")]))

    with it("should keep each card where the module's page placed it"):
        module_page = ET.tostring(ET.fromstring(self.previous).findall("diagram")[1], encoding="unicode")
        expect(_card_place(self.again, "Order")).to(equal(_card_place(f"<mxfile>{module_page}</mxfile>", "Order")))

    with it("should leave the other page as it was, in front of the module's page"):
        other, written = ET.fromstring(self.previous).find("diagram"), self.written.find("diagram")
        other.tail = written.tail = None
        expect(ET.tostring(written, encoding="unicode")).to(equal(ET.tostring(other, encoding="unicode")))

    with it("should write the drawing with its two pages in their order"):
        expect([page.get("name") for page in self.written.findall("diagram")]).to(equal(["CleanEngineering Model", "sales"]))


_BILLING = """# billing

## Invoice

------
+ number: str
----
+ send(): None
---<<reads>>--> Payment

## Payment

------
+ << composition >> invoice: Invoice
----

## Receipt

------
+ number: str
----
"""
# A base of another module with the arrow to it, as an earlier render drew them on the page.
_BASE_CARD = '<mxCell id="records--document" value="&lt;b&gt;Document&lt;/b&gt;" vertex="1" parent="1"><mxGeometry x="900" y="40" width="200" height="80" as="geometry" /></mxCell>'
_TO_BASE = '<mxCell id="{number}" value="" style="endArrow=block;endFill=0;" edge="1" source="billing--invoice" target="records--document" parent="1"><mxGeometry relative="1" as="geometry" /></mxCell>'

_TO_RECEIPT = '<mxCell id="{number}" value="send" style="dashed=1;endArrow=open;exitX=0.5;exitY=1.0;" edge="1" source="billing--invoice" target="billing--receipt" parent="1"><mxGeometry relative="1" as="geometry"><Array as="points"><mxPoint x="70" y="300" /></Array></mxGeometry></mxCell>'


def _cell(drawing: str, words: str) -> tuple:
    """The arrow of drawing that says words: the cards it joins, its style and its route."""
    edge = next(cell for cell in ET.fromstring(drawing).iter("mxCell") if cell.get("edge") == "1" and cell.get("value") == words)
    return edge.get("source"), edge.get("target"), edge.get("style"), [tuple(point.attrib.values()) for point in edge.iter("mxPoint")]


def _drawn_over(card: str, drawing: str = "") -> str:
    """The class diagram of card saved onto drawing."""
    from harness.guidance.kept_document import KeptDocument
    from harness.guidance.rewritten_lines import RewrittenLines
    from harness.markdown.format import Format

    with RewrittenLines.gathering() as taken_off:
        channel = DrawIOCleanEngineeringModel()
        channel.keep_positioning = True
        drawn = channel.render(MarkdownCleanEngineeringModel().parse(card), Written(previous=drawing or None))
    return KeptDocument(Format("drawio"), rewritten=tuple(taken_off)).onto(drawing, drawn).text if drawing else drawn


def _with_base(drawing: str) -> str:
    """drawing with the base's card and the arrow to it, numbered after its own arrows."""
    number = max([int(arrow) for arrow in _arrow_ids(drawing)], default=10) + 1
    return drawing.replace("</root>", f"{_BASE_CARD}{_TO_BASE.format(number=number)}</root>")


def _joined(drawing: str) -> list:
    """The classes each arrow of drawing joins."""
    return sorted((source.split("--")[-1], target.split("--")[-1]) for _, source, target in _arrow_ends(drawing))


# Card 1d425694db9c: drawing the repository's 42 class drawings again took off 44 arrows whose class still names the other.
with description("a class diagram drawn over the drawing an earlier render left") as self:
    with context("whose class has since come to be held by the class it reads"):
        with before.all:
            earlier = _drawn_over(_BILLING.replace("+ << composition >> invoice: Invoice\n", "+ amount: int\n"))
            self.drawing = _drawn_over(_BILLING, earlier)

        with it("should keep the arrow from the class, which still says it reads the other, beside the new one"):
            expect(_joined(self.drawing)).to(equal([("invoice", "payment"), ("payment", "invoice")]))

        with it("should draw the two no second time when drawn again"):
            expect(_joined(_drawn_over(_BILLING, self.drawing))).to(equal([("invoice", "payment"), ("payment", "invoice")]))

    with context("that holds an arrow to a base of another module"):
        with before.all:
            self.card = _BILLING.replace("## Invoice", "## Invoice : Document")
            self.earlier = _with_base(_drawn_over(self.card))

        with it("should keep it when the class names a relationship the drawing lacks, the two arrows under numbers of their own"):
            now = _drawn_over(f"{self.card}---<<settles>>--> Payment\n", self.earlier)
            expect((_joined(now), len(set(_arrow_ids(now))))).to(equal(([("invoice", "document"), ("payment", "invoice"), ("receipt", "payment")], 3)))

        with it("should take it off once the class extends the base no more"):
            expect(_joined(_drawn_over(_BILLING, self.earlier))).to(equal([("payment", "invoice")]))

    # Sessions to SessionsRead on session-model.drawio, drawn for `+ read_apart(): SessionsRead` when a render still drew
    # an arrow for a class's first use in an operation, went with the next edit of the model.
    with context("that holds an arrow for the operation that gives the other class"):
        with before.all:
            self.card = _BILLING.replace("+ send(): None", "+ send(): Receipt")
            drawn = _drawn_over(self.card)
            number = max(int(arrow) for arrow in _arrow_ids(drawn)) + 1
            self.earlier = drawn.replace("</root>", f'{_TO_RECEIPT.format(number=number)}</root>')

        with it("should keep the arrow, its words and its route, while the operation gives it"):
            expect(_cell(_drawn_over(self.card, self.earlier), "send")).to(equal(_cell(self.earlier, "send")))

        with it("should take it off once the operation gives it no more"):
            expect(_joined(_drawn_over(_BILLING, self.earlier))).to(equal([("payment", "invoice")]))
