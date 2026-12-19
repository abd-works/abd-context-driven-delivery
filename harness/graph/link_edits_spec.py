"""The links of one relation a persistent node's source writes, added, taken out and changed by the one set of
operations the base node gives every kind: each link written on the node's own lines by its format's adapter, and the
relation's edges kept on the knowledge graph as a read of those lines joins them, by the linked node's path. A class card
of Clean Engineering stands for every kind, its card keeping the classes it depends on where it writes its stereotypes
(card 11111d3f4095)."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownOoadClass
from harness.graph.edit_write import EditWrite
from harness.graph.graph import Graph
from harness.graph.practice_reading import PracticeReading
from harness.graph.schema_rules import PracticeSchema
from harness.graph.node_links import LinkNotHeld, LinkNotWritable, LinkRequired, LinkText, RelationNotEditable, WrittenLinks
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL = "shop/.context/shop-model.md"
_CART = "## Cart <<[Book](#book)>> <<[Gone](#gone)>>"
_CARDS = f"""# shop

{_CART}

What a customer fills.

+ total: int

## Book <<Entity>>

What the shop sells.

+ title: str

## Order <<Entity>>

What a customer places.

+ number: int
"""


# What the schema's written: block says the card writes as links, in this spec: each relation where the card writes its
# stereotypes, so a link's place on the card's heading is seen; the classes it depends on recorded back by each.
_WRITTEN = {"dependsOn": WrittenLinks("dependsOn", "stereotypes", back="neededBy"), "concepts": WrittenLinks("concepts", "stereotypes")}
# The same, for a relation a schema lets lead to one node; the spec's schema is made to say so of the base class
# (``_TO_ONE``), since Clean Engineering's lets a class have any number of base classes.
_WRITTEN_TO_ONE = {"baseClass": WrittenLinks("baseClass", "stereotypes")}


def _written_as(links: dict):
    """The schema of the spec's cards, as the practice's reading answers it, writing links."""
    return patch.object(PracticeReading, "links_written_by", lambda reading, node, node_type: dict(links))


class _LinksEdited(MarkdownOoadClass):
    """A class card whose kind names the tool that edits its base class, and says its participants are read."""

    fact_tools = {"baseClass": "set_bases"}
    facts_not_edited = {"participants": "derived: read from the diagrams that name it"}


class _CardsOnGraph:
    """Three class cards read into a knowledge graph of its own, the first standing as a kind whose links are edited."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made())
        self._file = self.root / _MODEL
        self._file.parent.mkdir(parents=True)
        self._file.write_text(_CARDS, encoding="utf-8", newline="\n")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering"], [_MODEL])
        for linked in ("book",):
            self.graph.edges.relate("dependsOn", self.node("cart"), self.node(linked))
            self.graph.edges.relate("neededBy", self.node(linked), self.node("cart"))
        self.card = _LinksEdited("Cart", 1).standing_on(self.node("cart"))

    def node(self, path: str):
        return self.graph.practices.named("clean_engineering").reading.in_graph.node_at_path(path)

    @property
    def heading(self) -> str:
        """The card's own line, which writes its links."""
        return next(line for line in self.text.splitlines() if line.startswith("## Cart"))

    @property
    def text(self) -> str:
        return self._file.read_text(encoding="utf-8")

    def linked(self, relation: str, path: str) -> list[str]:
        return [edge.child.path for edge in self.graph.edges.from_parent(relation, self.node(path))]

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


with description("a persistent node whose kind declares the relations its source writes as links") as self:
    with before.each:
        self.on = _CardsOnGraph()
        self.written = _written_as(_WRITTEN)
        self.written.start()

    with after.each:
        self.written.stop()
        self.on.removed()

    with context("that is linked to a node by the node's path"):
        with before.each:
            self.on.card.linked("dependsOn", "order")

        with it("should write the link after those it writes, every other line as it was"):
            expect(self.on.text).to(equal(_CARDS.replace(_CART, f"{_CART} <<[Order](#order)>>")))

        with it("should hold the link in the relation's fact on the graph"):
            expect(self.on.node("cart").get_fact("stereotypes")).to(contain("[Order](#order)"))

        with it("should lead to the node on the graph, after those it led to"):
            expect(self.on.linked("dependsOn", "cart")).to(equal(["book", "order"]))

        with it("should be recorded back by the node"):
            expect(self.on.linked("neededBy", "order")).to(equal(["cart"]))

    with context("that is linked to a node by a whole markdown link"):
        with it("should write the link as it is given"):
            self.on.card.linked("dependsOn", "[the order](#order)")
            expect(self.on.heading).to(equal(f"{_CART} <<[the order](#order)>>"))

    with context("that is linked to a node it links already"):
        with before.each:
            self.on.card.linked("dependsOn", "book")

        with it("should leave the file as it was"):
            expect(self.on.text).to(equal(_CARDS))

        with it("should lead to the node once"):
            expect(self.on.linked("dependsOn", "cart")).to(equal(["book"]))

    with context("that has a link taken out"):
        with before.each:
            self.on.card.unlinked("dependsOn", "book")

        with it("should take the link off its own lines, every other line as it was"):
            expect(self.on.text).to(equal(_CARDS.replace(" <<[Book](#book)>>", "")))

        with it("should lead to the node no more"):
            expect(self.on.linked("dependsOn", "cart")).to(be_empty)

        with it("should be recorded back by the node no more"):
            expect(self.on.linked("neededBy", "book")).to(be_empty)

    with context("that has a link to a path no node is at taken out"):
        with it("should take it off its own lines"):
            self.on.card.unlinked("dependsOn", "gone")
            expect(self.on.heading).to(equal("## Cart <<[Book](#book)>>"))

    with context("that has a link put in another's place"):
        with before.each:
            self.on.card.relinked("dependsOn", "book", "order")

        with it("should write the new link where the old one was"):
            expect(self.on.heading).to(equal("## Cart <<[Order](#order)>> <<[Gone](#gone)>>"))

        with it("should lead to the new node and no more to the old"):
            expect(self.on.linked("dependsOn", "cart")).to(equal(["order"]))

        with it("should be recorded back by the new node alone"):
            expect((self.on.linked("neededBy", "order"), self.on.linked("neededBy", "book"))).to(equal((["cart"], [])))

    with context("that is linked again, as its change log replays an edit its file holds"):
        with it("should hold the edit already"):
            read = MarkdownOoadClass("Cart", 1)
            read.stereotypes = ["[Order](#order)"]
            expect(self.on.card.span_holds_edit(read, "link", {"relation": "dependsOn", "target": "order"})).to(equal(True))

    with context("that is linked where its graph cannot hold the link"):
        with it("should refuse a path no node is at"):
            expect(lambda: self.on.card.linked("dependsOn", "nowhere")).to(raise_error(LinkNotWritable, contain("no node is at 'nowhere'")))

        with it("should refuse a node of a type the schema does not allow, naming those it does"):
            expect(lambda: self.on.card.linked("concepts", "order")).to(raise_error(LinkNotWritable, contain("links concepts to a Concept, and order is a Class")))

        with it("should leave the file as it was"):
            try:
                self.on.card.linked("dependsOn", "nowhere")
            except LinkNotWritable:
                pass
            expect(self.on.text).to(equal(_CARDS))

    with context("that is asked to take out a link it does not hold"):
        with it("should name the links it holds"):
            expect(lambda: self.on.card.unlinked("dependsOn", "order")).to(raise_error(LinkNotHeld, contain("[Book](#book), [Gone](#gone)")))

    with context("that is asked to put a link in the place of one it does not hold"):
        with it("should refuse it"):
            expect(lambda: self.on.card.relinked("dependsOn", "order", "book")).to(raise_error(LinkNotHeld))

    with context("that is asked for a relation its kind does not declare"):
        with it("should name the relations it edits"):
            expect(lambda: self.on.card.linked("colours", "book")).to(raise_error(RelationNotEditable, contain("dependsOn")))

        with it("should name the tool that edits it, when one does"):
            expect(lambda: self.on.card.linked("baseClass", "book")).to(raise_error(RelationNotEditable, contain("set_bases")))

        with it("should say where the relation comes from, when it is worked out from the source"):
            expect(lambda: self.on.card.unlinked("participants", "book")).to(raise_error(RelationNotEditable, contain("derived: read from the diagrams that name it")))

    with it("should have a link edit drawn again in each drawing"):
        expect([self.on.card.writes_edit_in("drawio", edit) for edit in ("link", "unlink", "relink")]).to(equal([EditWrite.DRAWN_AGAIN] * 3))

    with it("should have a link edit rendered in its own file"):
        expect(self.on.card.writes_edit_in("markdown", "link")).to(equal(EditWrite.RENDERED))

    with context("that is linked to a second node by a relation its schema lets lead to one"):
        with before.each:
            self.on.card.unlinked("dependsOn", "gone")
            self.written.stop()
            self.written = _written_as(_WRITTEN_TO_ONE)
            self.written.start()
            self.to_one = patch.object(PracticeSchema, "leads_to_one", lambda _schema, _node_type, relation: relation == "baseClass")
            self.to_one.start()
            self.one = MarkdownOoadClass("Cart", 1).standing_on(self.on.node("cart"))

        with after.each:
            self.to_one.stop()

        with it("should refuse it, naming the node it leads to and saying to relink it"):
            expect(lambda: self.one.linked("baseClass", "order")).to(raise_error(LinkNotWritable, contain("[Book](#book)", "lets it lead to one", "relink it")))

        with it("should let the other node take its place"):
            self.one.relinked("baseClass", "book", "order")
            expect(self.on.heading).to(equal("## Cart <<[Order](#order)>>"))

    with context("that has a link taken out of a relation the schema requires it to have"):
        with before.each:
            self.required = patch.object(PracticeSchema, "requires", lambda _schema, _node, relation: relation == "dependsOn")
            self.required.start()

        with after.each:
            self.required.stop()

        with it("should be left to lead to the others"):
            self.on.card.linked("dependsOn", "order")
            self.on.card.unlinked("dependsOn", "book")
            expect(self.on.linked("dependsOn", "cart")).to(equal(["order"]))

        with it("should refuse the last, naming the edit that leads it to another instead, the file as it was"):
            expect(lambda: self.on.card.unlinked("dependsOn", "book")).to(raise_error(LinkRequired, contain("the clean_engineering schema requires one", "ooad-class.relink", '"old": "book"')))
            expect(self.on.text).to(equal(_CARDS))


with description("the text of a link a format writes"):
    with it("should name the path its target holds"):
        expect(LinkText("[Order](#shop/order)").path).to(equal("shop/order"))

    with it("should name a path given alone"):
        expect(LinkText("shop/order").path).to(equal("shop/order"))

    with it("should name itself when it is no link to a path"):
        expect(LinkText("[Order](orders.md)").path).to(equal("[Order](orders.md)"))
