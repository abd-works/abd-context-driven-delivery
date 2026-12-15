"""The domain terms a step links to the domain model: each is an edge from the step to the class the link names, and
an example linked by its identity straight after a linked term demonstrates that class. Words after the link that spell
an example's name link nothing (requirement 8b)."""

from expects import be_empty, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopProject, BookshopWorkingCopy
from cdd_guidance.practices.stories.model.term_links import HEADINGS_FACT
_ADD_BOOK = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
# A Clean Engineering class model of the Cart and the Book, which the scenarios' links name instead of the domain model.
_CLASS_MODEL = """# ordering

## Cart <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
----
+ addBook(bookId: BookId, quantity: Quantity): CartLine

## Book <<Aggregate Root>> <<Entity>>

------
+ bookId: BookId
"""
_AS_CLASS_MODEL = {
    "written": {".context/class-model.md": _CLASS_MODEL},
    "rewritten": {_ADD_BOOK: ("domain-model.md#", "class-model.md#")},
}
_CE_BOOK = "clean_engineering:OoadClass:.context/class-model.md:Book"
_CE_CART = "clean_engineering:OoadClass:.context/class-model.md:Cart"
_PACK_ORDER = "story_tests/fulfil-order/pack-order/pack_order_story.test.py"
_BOOK = "ddd:EntityRoot:.context/domain-model.md:Book"
_CART = "ddd:EntityRoot:.context/domain-model.md:Cart"
_ORDER = "ddd:EntityRoot:.context/domain-model.md:Order"
_CART_LINE = "ddd:ValueObject:.context/domain-model.md:CartLine"
# The add-book story's cart table, its group heading linked to the Cart and its lines column to the Cart Line.
_LINKED_CART_TABLE = {_ADD_BOOK: (
    "#### cart\n\n| cart | example | lines | total |",
    "#### [cart](../../../.context/domain-model.md#cart-aggregate-root-entity)\n\n"
    "| cart | example | [lines](../../../.context/domain-model.md#cartline-value-object) | total |",
)}
# The same table with no group heading, its first column's header linked to the Cart and its lines column to the Cart
# Line.
_FIRST_COLUMN_CART_TABLE = {_ADD_BOOK: (
    "| cart | example | lines | total |",
    "| [cart](../../../.context/domain-model.md#cart-aggregate-root-entity) | example | "
    "[lines](../../../.context/domain-model.md#cartline-value-object) | total |",
)}
# The same table with only its lines column's header linked, to the Cart Line.
_LINES_COLUMN_TABLE = {_ADD_BOOK: (
    "| cart | example | lines | total |",
    "| cart | example | [lines](../../../.context/domain-model.md#cartline-value-object) | total |",
)}

# The Order as a card of the class model beside its code, which declares it too, and the same table linked to that card.
_ORDER_CARD = "src/bookshop/.context/class-model.md"
_ORDER_CARD_TEXT = "# src/bookshop\n\n## Order\n\n------\n+ number: str\n----\n+ pack(): None\n"
_ORDER_IN_CODE = "clean_engineering:OoadClass:src/bookshop/order.py:Order"
_ORDER_CART_TABLE = {_ADD_BOOK: (
    "#### cart\n\n| cart | example | lines | total |",
    f"#### [cart](../../../{_ORDER_CARD}#order)\n\n| cart | example | lines | total |",
)}


def _named_by(project: BookshopProject, step) -> list[str]:
    """The ids of the nodes step has a ``names`` edge to."""
    return sorted(edge.child.node_id for edge in project.graph.edges.from_parent("names", step))


def _demonstrated_by(project: BookshopProject, example) -> list[str]:
    return sorted(edge.child.node_id for edge in project.graph.edges.from_parent("demonstrates", example))


def _shown_under(project: BookshopProject, class_id: str, example) -> list[str]:
    """The headings of example's table that link it to the class class_id, as the class's ``demonstratedThrough``
    edge to it keeps them."""
    model = project.graph.practices.named("ddd").reading.in_graph.node(class_id)
    edges = [edge for edge in project.graph.edges.from_parent("demonstratedThrough", model) if edge.child is example]
    return [heading for edge in edges for heading in edge.facts.get(HEADINGS_FACT, [])]


with description("a step that links a domain term to its heading in the domain model") as self:
    with before.all:
        self.project = BookshopProject((".context", "story_tests"), ("stories", "ddd"))

    with context("that is written in a markdown scenarios file"):
        with before.all:
            self.when = self.project.node_named("When", "when the Customer adds ++Book++ ++Tiny Tales++ to the ++Cart++", _ADD_BOOK)[0]

        with it("should name each class its links name"):
            expect(_named_by(self.project, self.when)).to(equal([_BOOK, _CART]))

        with it("should be named by the class in turn"):
            book = self.project.graph.practices.named("ddd").reading.in_graph.node(_BOOK)
            expect([edge.child.node_id for edge in self.project.graph.edges.from_parent("namedBy", book)]).to(contain(self.when.node_id))

        with it("should have the example linked straight after a linked term demonstrate that term's class"):
            tiny_tales = self.project.node_named("Example", "Tiny Tales", _ADD_BOOK)[0]
            expect(_demonstrated_by(self.project, tiny_tales)).to(equal([_BOOK]))

    with context("that is written in a story test in code"):
        with before.all:
            self.given = [node for node in self.project.stories.nodes("Given") if node.source.file == _PACK_ORDER and "paid order" in node.name][0]

        with it("should name the class its link names"):
            expect(_named_by(self.project, self.given)).to(equal([_ORDER]))

        with it("should have no example demonstrate that class by the words its text writes after the link"):
            paid_order = self.project.node_named("Example", "paid_order", _PACK_ORDER)[0]
            expect(_demonstrated_by(self.project, paid_order)).to(be_empty)

    with context("that writes an example's name straight after a linked term, without linking the name"):
        with before.all:
            self.unlinked = BookshopWorkingCopy(("stories", "ddd"), rewritten={_ADD_BOOK: ("++[Tiny Tales](#fill-cart/add-books/add-book-to-cart/tiny-tales)++", "++Tiny Tales++")})

        with it("should have that example demonstrate no class"):
            tiny_tales = self.unlinked.node_named("Example", "Tiny Tales", _ADD_BOOK)[0]
            expect(_demonstrated_by(self.unlinked, tiny_tales)).to(be_empty)

    with context("that links to a Clean Engineering class model rather than the domain model"):
        with before.all:
            self.clean = BookshopWorkingCopy(("stories", "clean_engineering"), written=_AS_CLASS_MODEL["written"], rewritten=_AS_CLASS_MODEL["rewritten"])
            self.clean_when = self.clean.node_named("When", "when the Customer adds ++Book++ ++Tiny Tales++ to the ++Cart++", _ADD_BOOK)[0]

        with it("should name each class of the class model its links name"):
            expect(_named_by(self.clean, self.clean_when)).to(equal([_CE_BOOK, _CE_CART]))

        with it("should not report the terms it links as unlinked"):
            expect([found for found in self.clean.findings("domain-terms-link-to-model") if "Tiny Tales" in found]).to(be_empty)

    with context("whose link names a heading the domain model does not hold"):
        with before.all:
            scenarios = self.project.root / _ADD_BOOK
            scenarios.write_text(scenarios.read_text(encoding="utf-8").replace("#cart-aggregate-root-entity", "#basket-aggregate-root-entity"), encoding="utf-8")
            self.project.graph.refresh([_ADD_BOOK])
            self.when = self.project.node_named("When", "when the Customer adds ++Book++ ++Tiny Tales++ to the ++Cart++", _ADD_BOOK)[0]

        with it("should name no class for that link"):
            expect(_named_by(self.project, self.when)).to(equal([_BOOK]))

    # CDR 0005, section 4: a refresh of the domain model alone reads none of the scenario files that link to it, so only
    # a linker that walks the steps it kept, as well as the nodes it read now, joins them to the classes read again.
    with context("in a scenarios file kept by a refresh of the domain model, whose linked heading has moved"):
        with before.all:
            self.moved = BookshopProject((".context", "story_tests"), ("stories", "ddd"))
            model = self.moved.root / ".context/domain-model.md"
            model.write_text(model.read_text(encoding="utf-8").replace("#### Cart <<Aggregate Root>>", "A cart holds the books chosen.\n\n#### Cart <<Aggregate Root>>"), encoding="utf-8")
            self.moved.graph.refresh([".context/domain-model.md"])
            self.kept_when = self.moved.node_named("When", "when the Customer adds ++Book++ ++Tiny Tales++ to the ++Cart++", _ADD_BOOK)[0]

        with it("should name each class its links name, read again at its new line"):
            expect(_named_by(self.moved, self.kept_when)).to(equal([_BOOK, _CART]))

with description("an examples table whose headings link a domain term to its heading in the domain model") as self:
    with context("with its group heading linked to the Cart and a column header linked to the Cart Line"):
        with before.all:
            self.project = BookshopWorkingCopy(("stories", "ddd"), rewritten=_LINKED_CART_TABLE)
            self.row = self.project.node_named("Example", "cart with Tiny Tales", _ADD_BOOK)[0]

        # Card 786ec81ea814: a table is the examples of one class, so the class a column's header links names what
        # that column holds, and no row of the table is an example of it.
        with it("should have each row of the table demonstrate the class its group heading's link names alone"):
            expect(_demonstrated_by(self.project, self.row)).to(equal([_CART]))

        with it("should keep on the class's edge to the row the group heading that links it"):
            expect(_shown_under(self.project, _CART, self.row)).to(equal(["cart"]))

    with context("with its group heading linked to the card of a class its code declares too"):
        with before.all:
            self.in_both = BookshopWorkingCopy(
                ("stories", "clean_engineering"), rewritten=_ORDER_CART_TABLE, removed=("src/bookshop/order.ts",), written={_ORDER_CARD: _ORDER_CARD_TEXT}
            )
            self.row = self.in_both.node_named("Example", "cart with Tiny Tales", _ADD_BOOK)[0]

        with it("should have each row of the table demonstrate the class, read from its code"):
            expect(_demonstrated_by(self.in_both, self.row)).to(equal([_ORDER_IN_CODE]))

    with context("with no group heading linked, its first column's header linked to the Cart and another to the Cart Line"):
        with before.all:
            self.project = BookshopWorkingCopy(("stories", "ddd"), rewritten=_FIRST_COLUMN_CART_TABLE)
            self.row = self.project.node_named("Example", "cart with Tiny Tales", _ADD_BOOK)[0]

        with it("should have each row of the table demonstrate the class its first column's header links alone"):
            expect(_demonstrated_by(self.project, self.row)).to(equal([_CART]))

        with it("should keep on the class's edge to the row the first column's header that links it"):
            expect(_shown_under(self.project, _CART, self.row)).to(equal(["cart"]))

    with context("with only a column's header linked, not its first column's"):
        with before.all:
            self.project = BookshopWorkingCopy(("stories", "ddd"), rewritten=_LINES_COLUMN_TABLE)
            self.row = self.project.node_named("Example", "cart with Tiny Tales", _ADD_BOOK)[0]

        with it("should have no row of the table demonstrate the class that column's header links"):
            expect(_demonstrated_by(self.project, self.row)).to(be_empty)

    with context("with headings that name a class by their words alone"):
        with before.all:
            self.project = BookshopWorkingCopy(("stories", "ddd"))
            self.row = self.project.node_named("Example", "cart with Tiny Tales", _ADD_BOOK)[0]

        with it("should have no row of the table demonstrate the class its heading's words name"):
            expect(_demonstrated_by(self.project, self.row)).to(be_empty)
