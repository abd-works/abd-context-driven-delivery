"""An aggregate added with its root in one call (bounded-context.new_aggregate) and an aggregate moved to another
bounded context (aggregate.move_under) on the bookshop: each edit is made once for its context, so each example only
reads what it wrote, in the domain model, in each bounded context's own file when the contexts have one, in the draw.io
and whiteboard drawings, and on the knowledge graph."""

import html
import time

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import DOCUMENT, ORDER_PY, DomainOnGraph
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap
from cdd_guidance.practices.ddd.reading.graph_domain_map import GraphDomainMap

# A node edit answers within its target (mcp-fail-loud.md): 5 s for one edit.
_EDIT_TARGET_S = 5.0
_AUTHOR = ("Author", "An author writes books.", "Author", "authorId: AuthorId")
_ORDERING_FILE = "ordering/.context/bounded-context.md"
_CATALOGUE_FILE = "catalogue/.context/bounded-context.md"


class _EditedShop:
    """The bookshop once one tool edited the node at path, with each bounded context's own file and Order's code beside
    the domain model when with_context_files, how long the edit took, and both drawings drawn again from the model the
    graph then holds, and what it refused, if it refused."""

    def __init__(self, path: str, tool: str, *arguments: str, with_context_files: bool = False) -> None:
        self.shop = DomainOnGraph(code=ORDER_PY if with_context_files else "")
        self.shop.practice
        started, self.refusal = time.perf_counter(), ""
        try:
            self.shop.edited(path, tool, *arguments)
        except Exception as refused:  # noqa: BLE001 - every refusal a tool gives, such as OwnLinesNotWritten
            # An example then fails on what is missing, and its refusal is there to read.
            self.refusal = f"{type(refused).__name__}: {refused}"
        self.took = time.perf_counter() - started
        self.drawn = GraphDomainMap(self.shop.practice.reading).drawn([self.shop.root / DOCUMENT])
        # A card's label is escaped twice in the drawing's XML; read as its text.
        self.drawio = html.unescape(html.unescape(DrawIOBoundedContextMap().render(self.drawn)))
        self.whiteboard = WhiteboardBoundedContextMap().render(self.drawn)

    def file(self, name: str) -> str:
        return (self.shop.root / name).read_text(encoding="utf-8")

    def section(self, context_name: str) -> str:
        """The domain model's lines under the heading of the context called context_name, up to the next context's."""
        text = self.shop.text
        start = text.index(f"## {context_name} | custom")
        end = text.find("\n## ", start + 1)
        return text[start:end if end != -1 else len(text)]

    def held(self, path: str, kind: str) -> bool:
        node = self.shop.node(path)
        return node is not None and node.type == kind

    def drawn_in(self, context_name: str) -> list[str]:
        return [aggregate.name for each in self.drawn.contexts if each.name == context_name for aggregate in each.aggregates]


with description("an aggregate added with its root and moved to another bounded context"):
    with context("with an aggregate added with its root to a bounded context"):
        with before.all:
            self.edited = _EditedShop("catalogue", "new_aggregate", *_AUTHOR)

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading and its root's card under the context"):
            expect(self.edited.section("Catalogue")).to(contain("### Author\n\nAn author writes books.\n\n#### Author <<Aggregate Root>> <<Entity>>\n"))

        with it("should give its root the identity named in the call"):
            expect(self.edited.shop.text).to(contain("#### Author <<Aggregate Root>> <<Entity>>\n\n------\n+ authorId: AuthorId\n"))

        with it("should hold the aggregate and its root on the knowledge graph"):
            expect([self.edited.held("catalogue/author", "Aggregate"), self.edited.held("catalogue/author/author", "EntityRoot")]).to(equal([True, True]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw the aggregate in the draw.io drawing"):
            expect(self.edited.drawio).to(contain("Author"))

        with it("should draw the aggregate on the whiteboard"):
            expect(self.edited.whiteboard).to(contain('"text": "Author"'))

    with context("with an identity given for an aggregate added with no root"):
        with before.all:
            self.edited = _EditedShop("catalogue", "new_aggregate", "Author", "An author writes books.", "", "authorId: AuthorId")

        with after.all:
            self.edited.shop.removed()

        with it("should refuse it, naming the identity that has no root to name"):
            expect(self.edited.refusal).to(contain("AggregateRuleBroken", "authorId: AuthorId"))

    with context("with an aggregate added to a bounded context that has its own file"):
        with before.all:
            self.edited = _EditedShop("catalogue", "new_aggregate", *_AUTHOR, with_context_files=True)

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading and its root's card in the domain model"):
            expect(self.edited.section("Catalogue")).to(contain("### Author\n\nAn author writes books.\n\n#### Author <<Aggregate Root>> <<Entity>>\n"))

        with it("should name it in the context's own file"):
            expect(self.edited.file(_CATALOGUE_FILE)).to(contain("- [Shelf](../../.context/domain-model.md#shelf)\n- [Author](../../.context/domain-model.md#author)\n"))

        with it("should hold the aggregate under the context on the knowledge graph"):
            expect(self.edited.held("catalogue/author", "Aggregate")).to(equal(True))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

    with context("with an aggregate moved to another bounded context"):
        with before.all:
            self.edited = _EditedShop("ordering/basket", "move_under", "catalogue")

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading under the other context"):
            expect([self.edited.section("Catalogue").count("\n### Basket\n"), self.edited.section("Ordering").count("\n### Basket\n")]).to(equal([1, 0]))

        with it("should hold it under the other context on the knowledge graph"):
            expect([self.edited.held("catalogue/basket", "Aggregate"), self.edited.shop.node("ordering/basket")]).to(equal([True, None]))

        with it("should leave the knowledge graph holding what a read of the document gives"):
            expect(self.edited.shop.held).to(equal(self.edited.shop.read_afresh))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))

        with it("should draw it in the other context on the whiteboard"):
            expect([self.edited.drawn_in("Catalogue").count("Basket"), self.edited.whiteboard.count('"text": "Basket"')]).to(equal([1, 1]))

    with context("with an aggregate moved to a bounded context that has its own file"):
        with before.all:
            self.edited = _EditedShop("ordering/basket", "move_under", "catalogue", with_context_files=True)

        with after.all:
            self.edited.shop.removed()

        with it("should write its heading under the other context in the domain model"):
            expect([self.edited.section("Catalogue").count("\n### Basket\n"), self.edited.section("Ordering").count("\n### Basket\n")]).to(equal([1, 0]))

        with it("should take it off the file of the context it left"):
            expect(self.edited.file(_ORDERING_FILE)).not_to(contain("[Basket]"))

        with it("should name it in the file of the context it moved to"):
            expect(self.edited.file(_CATALOGUE_FILE)).to(contain("- [Basket](../../.context/domain-model.md#basket)\n"))

        with it("should hold it under the other context on the knowledge graph"):
            expect([self.edited.held("catalogue/basket", "Aggregate"), self.edited.shop.node("ordering/basket")]).to(equal([True, None]))

        with it("should answer within the target of one node edit"):
            expect(self.edited.took).to(be_below(_EDIT_TARGET_S))
