"""A class model taken from the markdown a person wrote to another format and back, through the adapters one practice
keeps: the Bookshop's three models, each written after `templates/class-model.md`."""

import xml.etree.ElementTree as ET
from pathlib import Path

from expects import be_above, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.json.json_class_model import JsonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.python.python_class_model import PythonCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.typescript.typescript_class_model import TypeScriptCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.whiteboard.whiteboard_class_model import WhiteboardCleanEngineeringModel
from harness.whiteboard import Whiteboard

BOOKSHOP = Path(__file__).resolve().parent / "fixtures" / "bookshop"


def _model(module: str) -> str:
    return (BOOKSHOP / f"{module}-model.md").read_text(encoding="utf-8")


def _card_text(board: str, name: str) -> str:
    """The words on the whiteboard card of the class name, as the board shows them."""
    return next(element.text for element in Whiteboard.from_text(board).shapes if f"**{name}**" in element.text)


def _drawing_card(drawing: str, name: str) -> ET.Element:
    """The cell of the class name's card on a drawing, whose value holds the card's words as HTML."""
    return next(cell for cell in ET.fromstring(drawing).iter("mxCell") if f"<b>{name}</b>" in (cell.get("value") or ""))


def _card_height(drawing: str, name: str) -> float:
    """How tall the class name's card is drawn."""
    return float(_drawing_card(drawing, name).find("mxGeometry").get("height"))


# The concepts Cart's members serve once a person gathered them under concept comments, each with the members it groups;
# the constructor serves none. A member's name is written as each language spells it, so it is compared without case or
# underscores.
CART_CONCEPTS = [("Cart", ["customerid"]), ("Lines", ["lines", "add"]), ("Price", ["total"]), ("Placing the Order", ["checkout"])]


# A Route whose driver a person set apart from the Stops above it with an empty `//` line, so it serves no concept.
ROUTE = """# Transport

### **Route** <<Entity>>

- **Stops.** The Route visits stops.
- **Timing.** The Route takes time.

+ Route(van: str)
------

// Stops
+ stops: list[str]
+ add_stop(stop: str): None

//
+ driver: str

// Timing
+ minutes: int
"""
ROUTE_CONCEPTS = [("Stops", ["stops", "addstop"]), ("Timing", ["minutes"])]


# A Route whose driver and reassign a person set after a `----` between Stops and Timing, outside every group.
ROUTE_APART = """# Transport

### **Route** <<Entity>>

- **Stops.** The Route visits stops.
- **Timing.** The Route takes time.

+ Route(van: str)
------

// Stops
+ stops: list[str]
+ add_stop(stop: str): None
----
+ driver: str
+ reassign(driver: str): None

// Timing
+ minutes: int
"""


def _members_of(model, name: str) -> list:
    """The class name's properties then its operations, each with the concept it serves, in the order the model holds them."""
    oclass = next(oclass for module in model.modules for oclass in module.classes if oclass.name == name)
    return [(member.name.replace("_", "").lower(), member.concept.name if member.concept else None)
            for member in [*oclass.properties, *oclass.operations] if member.name != name]


ROUTE_APART_MEMBERS = [("stops", "Stops"), ("driver", None), ("minutes", "Timing"), ("addstop", "Stops"), ("reassign", None)]


# A Parcel whose Weighing comment a person set apart from its member with a blank line, in each language.
PARCEL = {
    "python": """class Parcel:
    \"\"\"A parcel.\"\"\"

    def __init__(self, id: str) -> None:
        self.id = id

    def name(self) -> str:
        return ""

    # concept: Weighing

    def weigh(self) -> int:
        return 0

    # concept: Labelling
    def print_label(self) -> str:
        return ""
""",
    "typescript": """export class Parcel {
  constructor(public id: string) {}

  name(): string {
    return "";
  }

  // concept: Weighing

  weigh(): number {
    return 0;
  }

  // concept: Labelling
  printLabel(): string {
    return "";
  }
}
""",
}
PARCEL_CONCEPTS = [("Weighing", ["weigh"]), ("Labelling", ["printlabel"])]


# A Shelf whose Stock concept a person wrote a second time as stock: one concept, written in two spellings.
SHELF = """# Store

### **Shelf** <<Entity>>

- **Stock.** The Shelf counts what it holds.
- **Placing.** The Shelf sits in an aisle.

+ Shelf(aisle: str)
------

// Stock
+ count: int
+ restock(amount: int): None

// Placing
+ aisle: str

// stock
+ low_mark: int
+ is_low(): bool
"""
# Each concept of the Shelf with the members it groups, whichever order a format writes them in within the group.
SHELF_CONCEPTS = [("Stock", ["count", "islow", "lowmark", "restock"]), ("Placing", ["aisle"])]


def _groups_of(model, name: str) -> list:
    """Each concept of the class name in model, with the names of the members it groups in alphabetical order."""
    return [(concept, sorted(members)) for concept, members in _concepts_of(model, name)]
SHELF_PYTHON = """class Shelf:
    \"\"\"A shelf.\"\"\"

    def __init__(self, aisle: str) -> None:
        self.aisle = aisle

    # concept: Stock
    def restock(self, amount: int) -> None:
        pass

    # concept: stock
    def is_low(self) -> bool:
        return False
"""

def _concepts_of(model, name: str) -> list:
    """Each concept of the class name in model, with the names of the members it groups."""
    oclass = next(oclass for module in model.modules for oclass in module.classes if oclass.name == name)
    return [(concept.name, [member.name.replace("_", "").lower() for member in concept.members]) for concept in oclass.concepts]


def _class_headings(markdown: str) -> list:
    """The class each card heading names, in file order; a group heading, which names no stereotype, names no class."""
    headings = [line for line in markdown.splitlines() if line.startswith(("## ", "### **")) and "<<" in line]
    return [line.split("**")[1] if "**" in line else line.lstrip("# ").split(" ")[0] for line in headings]


with description("a class model rendered to markdown") as self:
    with before.each:
        self.practice = CleanEngineering(fidelity="model")

    with context("by a practice that rendered another model to markdown before"):
        with before.each:
            other = CleanEngineering(fidelity="model")
            ordering = other.render("python", _model("ordering"), source="markdown").content
            drawing = other.render("drawio", _model("fulfilment"), source="markdown").content
            self.practice.render("markdown", ordering, source="python")
            self.second = self.practice.render("markdown", drawing, source="drawio").content

        with it("should name the second model's own classes, none of the first's"):
            expect(_class_headings(self.second)).to(equal(["Shipment", "ExpressShipment"]))

        with it("should keep the base the second model's class extends"):
            expect(self.second).to(contain("**ExpressShipment** <<Entity>> : Shipment"))

    with context("from its drawing, over the markdown the drawing was made from"):
        with before.each:
            self.written = _model("ordering")
            drawing = self.practice.render("drawio", self.written, source="markdown").content
            self.back = self.practice.render("markdown", drawing, source="drawio", previous=self.written).content

        with it("should write the file as the person wrote it: front matter, descriptions, group headings, notes and calls"):
            expect(self.back).to(equal(self.written))

    with context("whose members a person gathered under concept comments"):
        with before.each:
            # Cart's members in one section for each concept, its properties then its operations, with no ---- between.
            self.written = _model("ordering").replace(
                "------\n+ customer_id: str\n", "------\n\n// Cart\n+ customer_id: str\n", 1).replace(
                "+ << composition >> lines: list[CartLine]", "\n// Lines\n+ << composition >> lines: list[CartLine]", 1).replace(
                "----\n+ add(book: Book, quantity: int): CartLine", "+ add(book: Book, quantity: int): CartLine", 1).replace(
                "+ total(): int\n", "\n// Price\n+ total(): int\n", 1).replace(
                "+ check_out(payment: Payment): Order", "\n// Placing the Order\n+ check_out(payment: Payment): Order", 1)

        with it("should write the comments back from its drawing, over the markdown the drawing was made from"):
            drawing = self.practice.render("drawio", self.written, source="markdown").content
            expect(self.practice.render("markdown", drawing, source="drawio", previous=self.written).content).to(equal(self.written))

        with it("should write the comments back from its drawing alone"):
            drawing = self.practice.render("drawio", self.written, source="markdown").content
            expect(self.practice.render("markdown", drawing, source="drawio").content).to(
                contain("// Lines\n+ << composition >> lines: list[CartLine]\n+ add(book: Book, quantity: int): CartLine"))

        with it("should write the comments back from its whiteboard"):
            board = self.practice.render("claude_artifact", self.written, source="markdown").content
            expect(self.practice.render("markdown", board, source="claude_artifact", previous=self.written).content).to(equal(self.written))

        with it("should write the comments back from its code"):
            code = self.practice.render("python", self.written, source="markdown").content
            back = self.practice.render("markdown", code, source="python").content
            expect(back).to(contain("// Lines\n+ << composition >> lines: list[CartLine]\n+ add(book: Book, quantity: int): CartLine"))
            expect(back).to(contain("// Price\n+ total(): int"))

        with it("should write the comments back from its TypeScript"):
            code = self.practice.render("typescript", self.written, source="markdown").content
            back = self.practice.render("markdown", code, source="typescript").content
            expect(back).to(contain("// Lines\n+ << composition >> lines: CartLine[]\n+ add(book: Book, quantity: number): CartLine"))
            expect(back).to(contain("// Price\n+ total(): number"))

        with it("should write the comments back from its JSON"):
            record = self.practice.render("json", self.written, source="markdown").content
            back = self.practice.render("markdown", record, source="json").content
            expect(back).to(contain("// Lines\n+ << composition >> lines: list[CartLine]\n+ add(book: Book, quantity: int): CartLine"))

        with it("should write the comments back from its sketch"):
            sketch = self.practice.render("sketch", self.written, source="markdown").content
            back = self.practice.render("markdown", sketch, source="sketch").content
            expect(back).to(contain("// Lines\n+ << composition >> lines\n+ add(book, quantity): CartLine"))

        with it("should write the comments back when the markdown is written again"):
            expect(self.practice.render("markdown", self.written, source="markdown").content).to(equal(self.written))

        with it("should draw each concept once on its whiteboard card, its properties then its operations, with no dashes between them"):
            board = self.practice.render("claude_artifact", self.written, source="markdown").content
            card = _card_text(board, "Cart")
            expect([card.count(f"concept: {name}") for name in ("Cart", "Lines", "Price", "Placing the Order")]).to(equal([1, 1, 1, 1]))
            expect(card).to(contain("// concept: Lines\n+ lines: list[CartLine]\n+ add(book: Book, quantity: int): CartLine"))
            expect(card).not_to(contain("– – –\n+ add"))

        with it("should put a blank line before each concept on its whiteboard card"):
            card = _card_text(self.practice.render("claude_artifact", self.written, source="markdown").content, "Cart")
            expect([card.count(f"\n\n// concept: {name}\n") for name in ("Cart", "Lines", "Price", "Placing the Order")]).to(equal([1, 1, 1, 1]))

        with it("should part each concept of its properties from the one above it with a blank line on its drawing"):
            card = _drawing_card(self.practice.render("drawio", self.written, source="markdown").content, "Cart").get("value")
            expect(card).to(contain("// concept: Cart<br/>+ customer_id: str<br/><br/>// concept: Lines<br/>+ lines: list[CartLine]"))

        with it("should part each concept of its operations from the one above it with a blank line on its drawing"):
            card = _drawing_card(self.practice.render("drawio", self.written, source="markdown").content, "Cart").get("value")
            expect(card).to(contain("CartLine<br/><br/>// concept: Price<br/>+ total(): int<br/><br/>// concept: Placing the Order<br/>+ check_out"))

        with it("should draw its drawing's card tall enough for the concept lines and the blank lines between them"):
            plain = _card_height(self.practice.render("drawio", _model("ordering"), source="markdown").content, "Cart")
            expect(_card_height(self.practice.render("drawio", self.written, source="markdown").content, "Cart")).to(be_above(plain))

        with it("should tell the properties from the operations, each with its concept, when its whiteboard's cards are read"):
            board = self.practice.render("claude_artifact", self.written, source="markdown").content
            cart = next(oclass for module in WhiteboardCleanEngineeringModel().parse(board).modules for oclass in module.classes if oclass.name == "Cart")
            expect([(prop.name, prop.concept.name) for prop in cart.properties]).to(equal([("customer_id", "Cart"), ("lines", "Lines")]))
            expect([(op.name, op.concept.name) for op in cart.operations if op.name != "Cart"]).to(
                equal([("add", "Lines"), ("total", "Price"), ("check_out", "Placing the Order")]))

        with it("should hold Cart's concepts, grouping the same members, in each format read back"):
            read = {
                "drawio": DrawIOCleanEngineeringModel, "claude_artifact": WhiteboardCleanEngineeringModel, "json": JsonCleanEngineeringModel,
                "python": PythonCleanEngineeringModel, "typescript": TypeScriptCleanEngineeringModel,
            }
            held = {name: _concepts_of(model().parse(self.practice.render(name, self.written, source="markdown").content), "Cart")
                    for name, model in read.items()}
            expect(held).to(equal({name: CART_CONCEPTS for name in read}))

    with context("whose class's members all serve one concept"):
        with before.each:
            self.written = _model("ordering").replace("------\n+ customer_id: str\n", "------\n// Cart\n+ customer_id: str\n", 1).replace(
                "----\n+ add(book: Book, quantity: int): CartLine", "+ add(book: Book, quantity: int): CartLine", 1)

        with it("should draw no concept on its whiteboard card"):
            board = self.practice.render("claude_artifact", self.written, source="markdown").content
            expect(_card_text(board, "Cart")).not_to(contain("concept:"))

        with it("should draw no concept on its drawing"):
            expect(self.practice.render("drawio", self.written, source="markdown").content).not_to(contain("concept: Cart"))

        with it("should write no concept comment in its code"):
            expect(self.practice.render("python", self.written, source="markdown").content).not_to(contain("concept: Cart"))

        with it("should write the file as the person wrote it from its drawing, which draws no concept"):
            drawing = self.practice.render("drawio", self.written, source="markdown").content
            expect(self.practice.render("markdown", drawing, source="drawio").content).to(equal(self.written))

        with it("should write the file as the person wrote it from its whiteboard, which draws no concept"):
            board = self.practice.render("claude_artifact", self.written, source="markdown").content
            expect(self.practice.render("markdown", board, source="claude_artifact").content).to(equal(self.written))

    with context("whose member a person set apart under an empty concept line between two groups"):
        with before.each:
            self.written = ROUTE

        with it("should read the member as serving no concept"):
            expect(_concepts_of(MarkdownCleanEngineeringModel().parse(self.written), "Route")).to(equal(ROUTE_CONCEPTS))

        with it("should hold the same concepts in each format read back"):
            formats = ("drawio", "claude_artifact", "json", "python", "typescript", "sketch")
            held = {
                name: _concepts_of(MarkdownCleanEngineeringModel().parse(self.practice.render(
                    "markdown", self.practice.render(name, self.written, source="markdown").content, source=name).content), "Route")
                for name in formats
            }
            expect(held).to(equal({name: ROUTE_CONCEPTS for name in formats}))

    with context("whose members a person set after a ---- between two groups, outside every group"):
        with before.each:
            self.written = ROUTE_APART

        with it("should read the members as serving no concept, where they are written"):
            expect(_members_of(MarkdownCleanEngineeringModel().parse(self.written), "Route")).to(equal(ROUTE_APART_MEMBERS))

        with it("should keep them where they are written, serving no concept, in each format read back"):
            formats = ("drawio", "claude_artifact", "json", "python", "typescript", "sketch")
            held = {
                name: _members_of(MarkdownCleanEngineeringModel().parse(self.practice.render(
                    "markdown", self.practice.render(name, self.written, source="markdown").content, source=name).content), "Route")
                for name in formats
            }
            expect(held).to(equal({name: ROUTE_APART_MEMBERS for name in formats}))

    with context("whose card writes one concept twice, in spellings that differ only in case"):
        with before.each:
            self.written = SHELF

        with it("should read both spellings as one concept, under the spelling written first"):
            expect(_groups_of(MarkdownCleanEngineeringModel().parse(self.written), "Shelf")).to(equal(SHELF_CONCEPTS))

        with it("should hold the one concept in each format read back"):
            formats = ("drawio", "claude_artifact", "json", "python", "typescript", "sketch")
            held = {
                name: _groups_of(MarkdownCleanEngineeringModel().parse(self.practice.render(
                    "markdown", self.practice.render(name, self.written, source="markdown").content, source=name).content), "Shelf")
                for name in formats
            }
            expect(held).to(equal({name: SHELF_CONCEPTS for name in formats}))

    with context("whose card was written before concepts, with its notes at the start of the line under their members"):
        with before.each:
            self.written = _model("ordering").replace("\n\t// ", "\n// ")

        with it("should write the card back from its code with its ---- and no concept"):
            for language in ("python", "typescript", "json"):
                code = self.practice.render(language, self.written, source="markdown").content
                back = self.practice.render("markdown", code, source=language).content
                cart = back[back.index("Cart <<Aggregate Root>>"):back.index("CartLine <<")]
                expect((language, "----" in cart, "\n// " in cart)).to(equal((language, True, False)))

    with context("from its whiteboard, over the markdown the whiteboard was made from"):
        with before.each:
            self.written = _model("fulfilment")
            board = self.practice.render("claude_artifact", self.written, source="markdown").content
            self.back = self.practice.render("markdown", board, source="claude_artifact", previous=self.written).content

        with it("should write the file as the person wrote it"):
            expect(self.back).to(equal(self.written))

    with context("from its drawing, where a person added an operation to one class"):
        with before.each:
            self.written = _model("fulfilment")
            drawing = self.practice.render("drawio", self.written, source="markdown").content
            # The drawing keeps the markdown it was drawn from ahead of its cards, so the person's change is made on the
            # card, the last place the operation is written.
            head, _, tail = drawing.rpartition("+ dispatch(): None")
            changed = f"{head}+ dispatch(): None&lt;br&gt;+ recall(): None{tail}"
            self.changed = changed != drawing
            self.back = self.practice.render("markdown", changed, source="drawio", previous=self.written).content

        with it("should write the added operation on its class"):
            expect(self.back).to(contain("+ recall(): None"))

        with it("should keep the note and the call the drawing does not hold on the operations it had"):
            expect(self.back).to(contain("+ dispatch(): None\n\t// an order whose payment is not authorised is refused\n\t-> Order.total"))

        with it("should keep the front matter and the module's description"):
            expect(self.back).to(contain("---\nfidelity: [model]"))
            expect(self.back).to(contain("The parcels the shop sends for paid orders."))

    with context("from the Python it was rendered to"):
        with before.each:
            self.written = _model("ordering")
            python = self.practice.render("python", self.written, source="markdown").content
            self.back = self.practice.render("markdown", python, source="python").content

        with it("should keep the relationship written on a property"):
            expect(self.back).to(contain("+ << composition >> lines: list[CartLine]"))
            expect(self.back).to(contain("+ << association >> book: Book"))

        with it("should keep the note under a property"):
            expect(self.back).to(contain("+ customer_id: str\n\t// who is filling the cart"))

        with it("should keep the class each call is made on, and the note under the operation"):
            expect(self.back).to(contain("+ add(book: Book, quantity: int): CartLine\n\t// a book out of stock is refused\n\t-> Book.is_in_stock"))

        with it("should write the constructor with its own parameters, and no __init__ operation"):
            expect(self.back).to(contain("+ Cart(customer_id: str)\n"))
            expect(self.back).not_to(contain("__init__"))

    with context("from the Python it was rendered to, over the markdown the Python was made from"):
        with before.each:
            self.written = _model("ordering")
            python = self.practice.render("python", self.written, source="markdown").content
            self.back = self.practice.render("markdown", python, source="python", previous=self.written).content

        with it("should write the file as the person wrote it"):
            expect(self.back).to(equal(self.written))


with description("a class model rendered to code") as self:
    with before.each:
        self.practice = CleanEngineering(fidelity="model")

    with context("in TypeScript, from a model written with Python's types"):
        with before.each:
            self.typescript = self.practice.render("typescript", _model("ordering"), source="markdown").content

        with it("should spell a list as TypeScript's array"):
            expect(self.typescript).to(contain("  lines: CartLine[];"))

        with it("should spell a parameter's type and name as TypeScript does"):
            expect(self.typescript).to(contain("  add(book: Book, quantity: number): CartLine {"))

        with it("should call an operation by the name the file itself gives it"):
            expect(self.typescript).to(contain("    Book.isInStock();"))

    with context("in Python, from the TypeScript the model was rendered to"):
        with before.each:
            typescript = self.practice.render("typescript", _model("ordering"), source="markdown").content
            self.python = self.practice.render("python", typescript, source="typescript").content

        with it("should spell TypeScript's types as Python's"):
            expect(self.python).to(contain("    def authorise(self) -> bool:"))
            expect(self.python).to(contain("    lines: list[CartLine]"))

        with it("should keep the relationship written on a property"):
            expect(self.python).to(contain("    # << composition >>\n    lines: list[CartLine]"))

    with context("a second time, through the markdown its code was rendered to"):
        with before.each:
            self.trips = {}
            for language in ("python", "typescript"):
                text = _model("ordering")
                for _trip in (1, 2):
                    code = self.practice.render(language, text, source="markdown").content
                    text = self.practice.render("markdown", code, source=language).content
                self.trips[language] = code

        with it("should declare every class of the model in Python"):
            expect(self.trips["python"]).to(contain("class Cart:", "class CartLine:", "class Order:", "class Payment:"))

        with it("should declare every class of the model in TypeScript"):
            expect(self.trips["typescript"]).to(contain("class Cart ", "class CartLine ", "class Order ", "class Payment "))

        with it("should write no class heading as a comment"):
            expect(self.trips["python"] + self.trips["typescript"]).not_to(contain("=== ##"))

    with context("read from code whose concept comments name one concept in spellings that differ only in case"):
        with it("should read both spellings as one concept"):
            expect(_concepts_of(PythonCleanEngineeringModel().parse(SHELF_PYTHON), "Shelf")).to(
                equal([("Stock", ["restock", "islow"])]))

    with context("read from code whose concept comment a person set apart from its member with a blank line"):
        with before.each:
            self.models = {
                "python": PythonCleanEngineeringModel().parse(PARCEL["python"]),
                "typescript": TypeScriptCleanEngineeringModel().parse(PARCEL["typescript"]),
            }

        with it("should group the member under the concept the comment names, and keep the class's other concepts"):
            expect({language: _concepts_of(model, "Parcel") for language, model in self.models.items()}).to(
                equal({"python": PARCEL_CONCEPTS, "typescript": PARCEL_CONCEPTS}))

        with it("should write both concepts in the markdown rendered from it"):
            written = {language: _concepts_of(MarkdownCleanEngineeringModel().parse(
                self.practice.render("markdown", PARCEL[language], source=language).content), "Parcel") for language in PARCEL}
            expect(written).to(equal({"python": PARCEL_CONCEPTS, "typescript": PARCEL_CONCEPTS}))
