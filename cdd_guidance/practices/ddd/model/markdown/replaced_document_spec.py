"""A domain model drawn, changed on the drawing, and rendered back into the markdown file it was drawn from: each
context and aggregate still on the drawing takes the words only the file held (``ReplacedDocument``), found by the
identity both carry, so a node renamed on the drawing keeps its sentence and notes."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.replaced_document import ReplacedDocument

_ORDERING = "cx-0rd3r1"
_CART = "ag-c4rt01"


def _model(context_name: str, aggregate_name: str, described: bool = True) -> str:
    """A domain model whose one context and aggregate carry the identities above, under the names given; with the
    sentence under each only when described, as the file holds them and a drawing does not."""
    context_said = "Where a customer fills a cart and checks out an order." if described else ""
    aggregate_said = "A cart holds one line per book." if described else ""
    return f"""# Domain Model — Bookshop

## {context_name} | custom <!-- id:{_ORDERING} -->

{context_said}

### {aggregate_name} <!-- id:{_CART} -->

{aggregate_said}

#### {aggregate_name} <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
----
+ total(): Money
"""


def _drawn_back(drawn_from: str, file: str) -> str:
    """drawn_from drawn in draw.io and rendered back into markdown onto file, as the Render action writes it over the file."""
    ddd = Ddd(fidelity="model")
    drawing = ddd.render("drawio", drawn_from, source="markdown").content
    return ddd.render("markdown", drawing, source="drawio", previous=file).content


def _renamed_onto(file: str) -> str:
    """A map read from a format that holds none of the document's words, whose context and aggregate a person renamed
    there, keeping the identity each carries, given the words of file, which it is written over, then written as markdown."""
    read = MarkdownBoundedContextMap().parse(_model("Checkout", "Basket", described=False))
    ReplacedDocument(MarkdownBoundedContextMap().parse(file), read).give_its_words()
    return read.save()


with description("a domain model rendered from a drawing back onto its markdown file") as self:
    with context("whose aggregate and context a person renamed in the format it was drawn in, keeping the identity each carries"):
        with before.all:
            self.model = _renamed_onto(_model("Ordering", "Cart"))

        with it("should write the aggregate under the name the drawing gives it, with its identity"):
            expect(self.model).to(contain(f"### Basket <!-- id:{_CART} -->"))

        with it("should keep the sentence only the file wrote under the aggregate"):
            expect(self.model).to(contain(f"### Basket <!-- id:{_CART} -->\n\nA cart holds one line per book."))

        with it("should keep the sentence only the file wrote under the context"):
            expect(self.model.split(f"<!-- id:{_ORDERING} -->", 1)[1]).to(contain("Where a customer fills a cart and checks out an order."))

    with context("whose aggregate keeps its name on a drawing, which carries no identity for it"):
        with it("should keep the sentence only the file wrote under it, as before"):
            model = _drawn_back(_model("Ordering", "Cart", described=False), _model("Ordering", "Cart"))
            expect(model).to(contain(f"### Cart <!-- id:{_CART} -->\n\nA cart holds one line per book."))


# A domain model as a person writes it after the template: a `---` rule between its contexts, and a value object with
# properties and no operations, written with no `----` below them (Prism-5).
_SEPARATED = """# Domain Model — Bookshop

## Ordering | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
----
+ total(): Money

---

## Fulfilment | ShipFast

### Shipment

#### Shipment <<Aggregate Root>> <<Entity>>

------
+ shipmentId: ShipmentId
+ << composition >> parcel: Parcel
----
+ dispatch(): TrackingCode

#### Parcel <<Value Object>>

------
+ weight: Weight
"""


with description("a domain model whose contexts a rule separates, with a value object that has no operations") as self:
    with context("read and written again"):
        with it("should write the file as it was"):
            expect(MarkdownBoundedContextMap().parse(_SEPARATED).save()).to(equal(_SEPARATED))

    with context("drawn in draw.io and rendered back onto its file"):
        with it("should write the file as it was"):
            expect(_drawn_back(_SEPARATED, _SEPARATED)).to(equal(_SEPARATED))
