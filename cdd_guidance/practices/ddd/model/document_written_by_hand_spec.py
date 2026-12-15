"""A domain model as a person writes one by hand: a repository inside its root's card, below the root's own members, a
bounded context whose heading names no owner, a property and an operation of one name, and a heading right under the line
above it. The bookshop's Catalogue is written so; each edit is made on a bookshop of its own, and its graph is compared with
a fresh read of the document."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, CODE, CONTEXT_FILES, DOCUMENT, ORDER_PY, DomainOnGraph
from cdd_guidance.practices.ddd.model.served_domain_spec_support import ServedDomain
from harness.graph.persistent_node import OwnLinesNotWritten

_REPOSITORY = "catalogue/book/book-repository"
# The lines of Book's repository, inside its root's card.
_IN_ROOT = "**BookRepository** «Repository»\n\n------\n+ << aggregation >> books: Collection<Book>\n----\n+ load(bookId: BookId): Book\n"
# Seed: Book has a rating beside its price, a block to move its root before.
_WITH_RATING = BOOKSHOP.replace("### Shelf\n", "#### Rating <<Value Object>>\n\n------\n+ stars: int\n\n### Shelf\n")
# Seed: Book is sold, a property and an operation.
_SOLD = BOOKSHOP.replace("+ price: Money\n----\n", "+ price: Money\n+ sold: boolean\n----\n+ sold(price: Money): void\n")
# Seed: what Book reads from Order is written right above Shelf's heading, with no blank line between them.
_NO_BLANK_LINE = BOOKSHOP.replace("### Shelf\n", "Integrations:\n  - → Ordering · Order · Order (by order id)\n    pattern: customer-supplier\n    crosses: the order\n    sync: at each load\n### Shelf\n")


def _edited(*edit: object, text: str = BOOKSHOP) -> DomainOnGraph:
    """The bookshop whose document is text, once edit, a node's path, a tool and its arguments, is made."""
    shop = DomainOnGraph(text=text)
    shop.edited(*edit)
    return shop


def _moved_before(path: str, other: str, text: str) -> DomainOnGraph:
    shop = DomainOnGraph(text=text)
    shop.edited(path, "move_before", shop.tools_of(other))
    return shop


def _differing(edits: list[tuple], text: str = BOOKSHOP) -> list[tuple]:
    """Each of edits that leaves the graph holding other than a fresh read of the document gives."""
    return [edit for edit in edits if (shop := _edited(*edit, text=text)).held != shop.read_afresh or shop.ids != shop.ids_read_afresh]


def _lines_held(shop: DomainOnGraph, path: str) -> list[tuple[str, str]]:
    """Each node at path and under it with the document's line it is held at."""
    lines = shop.text.splitlines()
    held = [node for node in shop.practice.reading.in_graph.nodes() if f"{node.path}/".startswith(f"{path}/")]
    return sorted((f"{node.type} {node.local_name}", lines[node.source.start_line - 1]) for node in held)


with description("a domain model a person wrote by hand"):
    with context("with a repository written inside its root's card"):
        with before.all:
            edits = [
                (_REPOSITORY, "new_member", "+ find(title: Title): Book"),
                (_REPOSITORY, "rename", "BookStore"),
                (_REPOSITORY, "edit_description", "Where every book is kept."),
                (_REPOSITORY, "remove"),
                ("catalogue/book/book", "rename", "Volume"),
                ("catalogue/book/book", "new_member", "+ title: Title"),
                ("catalogue/book", "rename", "Volumes"),
                ("catalogue/book", "move_under", "ordering"),
            ]
            self.moved = _moved_before("catalogue/book/rating", "catalogue/book/book", _WITH_RATING)
            self.renamed = _edited("catalogue/book/book", "rename", "Volume")
            self.written = [
                _edited(_REPOSITORY, "new_member", "+ find(title: Title): Book").text,
                _edited(_REPOSITORY, "rename_member", f"{_REPOSITORY}/load", "open").text,
                _edited(_REPOSITORY, "remove_member", f"{_REPOSITORY}/books").text,
            ]
            self.differing = _differing(edits)

        with it("should hold it and each of its members at their own lines"):
            expect(_lines_held(DomainOnGraph(), _REPOSITORY)).to(equal([("Operation load", "+ load(bookId: BookId): Book"), ("Property books", "+ << aggregation >> books: Collection<Book>"), ("Repository book-repository", "**BookRepository** «Repository»")]))

        with it("should write a member added, renamed or removed on its own lines alone"):
            load = "+ load(bookId: BookId): Book\n"
            expect(self.written).to(equal([
                BOOKSHOP.replace(load, f"{load}+ find(title: Title): Book\n"),
                BOOKSHOP.replace(load, load.replace("load", "open")),
                BOOKSHOP.replace("+ << aggregation >> books: Collection<Book>\n", ""),
            ]))

        with it("should take out its own lines alone once removed"):
            expect(_edited(_REPOSITORY, "remove").text).to(equal(BOOKSHOP.replace(f"{_IN_ROOT}\n", "")))

        with it("should be called after its root once the root is renamed"):
            expect(("#### Volume <<Aggregate Root>> <<Entity>>\n" in self.renamed.text, _IN_ROOT.replace("Book>", "Volume>").replace("BookRepository", "VolumeRepository").replace("): Book", "): Volume") in self.renamed.text)).to(equal((True, True)))

        with it("should keep the description it is given under its own line"):
            text = _edited(_REPOSITORY, "edit_description", "Where every book is kept.").text
            expect(text).to(equal(BOOKSHOP.replace("**BookRepository** «Repository»\n", "**BookRepository** «Repository»\n\nWhere every book is kept.\n")))

        with it("should go with its root when the root is moved before another block"):
            book = BOOKSHOP.partition("#### Book <<")[2].partition("### Shelf")[0]
            expect(self.moved.text).to(contain(f"### Book\n\n#### Rating <<Value Object>>\n\n------\n+ stars: int\n\n#### Book <<{book}### Shelf"))
            self.moved.edited("catalogue/book/book", "move_before", self.moved.tools_of("catalogue/book/rating"))
            expect((self.moved.text, self.moved.held)).to(equal((_WITH_RATING, self.moved.read_afresh)))

        with it("should refuse a stereotype, a base or a place among the blocks that its line cannot say, writing no line"):
            shop = DomainOnGraph(text=_WITH_RATING)
            edits = [(_REPOSITORY, "set_stereotypes", ["Repository", "System"]), (_REPOSITORY, "set_bases", ["Store"]), (_REPOSITORY, "move_before", shop.tools_of("catalogue/book/rating")), ("catalogue/book/rating", "move_before", shop.tools_of(_REPOSITORY))]
            refused = []
            for edit in edits:
                try:
                    shop.edited(*edit)
                except OwnLinesNotWritten:
                    refused.append(edit)
            expect((refused, shop.text)).to(equal((edits, _WITH_RATING)))

        with it("should leave the knowledge graph holding what a fresh read of the document gives after each edit"):
            expect(self.differing).to(be_empty)

    with context("with a bounded context whose heading names no owner"):
        with before.all:
            edits = [
                ("catalogue", "rename", "Shop Window"),
                ("catalogue", "move_under", "ordering"),
                ("catalogue", "edit_description", "What is on sale."),
                ("catalogue", "new_aggregate", "Offer"),
                ("catalogue", "new_bounded_context", "Delivery"),
                ("catalogue", "remove"),
            ]
            self.headings = [
                [line for line in _edited(*edit).text.splitlines() if line.startswith("## ")]
                for edit in [("catalogue", "rename", "Shop Window"), ("catalogue", "move_under", "ordering"), ("catalogue", "new_context_after", "Delivery")]
            ]
            self.differing = _differing(edits)

        with it("should write its heading with its name alone once renamed, nested or added"):
            expect(self.headings).to(equal([
                ["## Ordering | custom", "## Shop Window", "## Event Map"],
                ["## Ordering | custom", "## Catalogue", "## Event Map"],
                ["## Ordering | custom", "## Catalogue", "## Delivery", "## Event Map"],
            ]))

        with it("should leave the knowledge graph holding what a fresh read of the document gives after each edit"):
            expect(self.differing).to(be_empty)

    with context("with a property and an operation of one name on a card"):
        with before.all:
            edits = [("catalogue/book/book", "new_member", "+ title: Title"), ("catalogue/book", "rename", "Volumes"), ("catalogue", "rename", "Shop Window")]
            self.differing = _differing(edits, _SOLD)

        with it("should hold each at the line that declares it"):
            held = _lines_held(DomainOnGraph(text=_SOLD), "catalogue/book/book/sold")
            expect(held).to(equal([("Operation sold", "+ sold(price: Money): void"), ("Property sold", "+ sold: boolean")]))

        with it("should leave the knowledge graph holding what a fresh read of the document gives after each edit"):
            expect(self.differing).to(be_empty)

    with context("with an aggregate whose last line has no blank line before the next heading"):
        with before.all:
            self.shop = _moved_before("catalogue/shelf", "catalogue/book", _NO_BLANK_LINE)

        with it("should keep every line when the next aggregate is moved before it"):
            before_the_move, after_the_move = ([line for line in text.splitlines() if line.strip()] for text in (_NO_BLANK_LINE, self.shop.text))
            book, shelf, ends = (before_the_move.index(line) for line in ("### Book", "### Shelf", "## Event Map"))
            expect(after_the_move).to(equal([*before_the_move[:book], *before_the_move[shelf:ends], *before_the_move[book:shelf], *before_the_move[ends:]]))
            expect(self.shop.held).to(equal(self.shop.read_afresh))

    with context("changed above a block whose code is read again alone, as a push that changes both leaves them"):
        with before.all:
            self.shop = ServedDomain({DOCUMENT: BOOKSHOP, CODE: ORDER_PY, **CONTEXT_FILES})
            self.document = self.shop.root / DOCUMENT
            self.words = self.document.read_text(encoding="utf-8").replace("\n", "\n\nWords added.\n", 1)
            self.document.write_text(self.words, encoding="utf-8", newline="\n")
            self.shop.graph.refresh([str(self.shop.root / CODE)])

        with after.all:
            projects_closed()

        with it("should be read with that code, so an edit of the block's card is written on the card"):
            expect(self.shop.refusal("domain-class.edit_description", file=DOCUMENT, read_path="ordering/order/order", description="What a shopper buys.")).to(equal(""))
            text = self.document.read_text(encoding="utf-8")
            expect(("Words added." in text, "What a shopper buys." in text.partition("#### Order ")[2].partition("####")[0])).to(equal((True, True)))
