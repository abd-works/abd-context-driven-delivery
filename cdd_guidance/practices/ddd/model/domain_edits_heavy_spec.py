"""Every edit DDD's node tools make of a domain model, one example for each, made alike of one bookshop (``made``): each
writes its lines, and leaves the knowledge graph holding what a read of the document then gives. A heavy spec, since each
example reads the bookshop's files from disk into a knowledge graph of its own and reads them again, about 80 to 130 ms
an example."""

from typing import Any

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, DomainOnGraph


# The bookshop whose Order aggregate holds two roots, Order and Payment, as a document can before the rule is kept.
_TWO_ROOTS = BOOKSHOP.replace("#### Payment <<Entity>>", "#### Payment <<Aggregate Root>> <<Entity>>")


def made(path: str, tool: str, arguments: tuple[Any, ...], writes: tuple[str, ...] = (), writes_no_more: tuple[str, ...] = (), text: str = BOOKSHOP) -> None:
    """Make one edit of the bookshop, its domain model written as text, tool on the node at path with arguments, and
    check that the document then writes each of writes and none of writes_no_more, and that the graph holds what a read
    of it gives."""
    shop = DomainOnGraph(text=text)
    try:
        shop.edited(path, tool, *arguments)
        for written in writes:
            expect(shop.text).to(contain(written))
        for gone in writes_no_more:
            expect(shop.text).not_to(contain(gone))
        expect(shop.held).to(equal(shop.read_afresh))
    finally:
        shop.removed()


def refused(path: str, tool: str, arguments: tuple[Any, ...], names: tuple[str, ...]) -> None:
    """Check that one edit of the bookshop is refused in words that name each of names, with no line written."""
    shop = DomainOnGraph()
    try:
        expect(lambda: shop.edited(path, tool, *arguments)).to(raise_error(ValueError, contain(*names)))
        expect(shop.text).to(equal(BOOKSHOP))
    finally:
        shop.removed()


with description("the edits of a domain model") as self:
    # The first read loads the practice's guidance and schema; it is made here once, so no example pays for it.
    with before.all:
        DomainOnGraph().removed()

    with context("of its bounded contexts, its aggregates and what joins them"):
        with it("should add a context nested in another"):
            made("ordering", "new_bounded_context", ("Payments", "vendor", "Where money is taken."),
                 ("## Payments | vendor\n\n**Part of:** [Ordering](#ordering--custom)\n\nWhere money is taken.\n",))

        with it("should add a context beside another"):
            made("ordering", "new_context_after", ("Shipping", "custom"), ("## Shipping | custom\n\n## Catalogue | custom",))

        with it("should move a context under another"):
            made("catalogue", "move_under", ("ordering",), ("## Catalogue | custom\n\n**Part of:** [Ordering](#ordering--custom)\n",))

        with it("should remove a context with its aggregates"):
            made("catalogue", "remove", (), (), ("## Catalogue", "### Book", "### Shelf"))

        with it("should move an aggregate under another context"):
            made("ordering/basket", "move_under", ("catalogue",), ("## Catalogue | custom\n\n### Book",))

        with it("should add an aggregate with its root"):
            made("catalogue", "new_aggregate", ("Author", "An author writes books.", "Author"),
                 ("### Author\n\nAn author writes books.\n\n#### Author <<Aggregate Root>> <<Entity>>\n",))

        with it("should map an aggregate to one of another context"):
            made("ordering/basket", "link", ("mappedTo", "catalogue/book"), ("Integrations:\n  - → [Catalogue · Book](#book)\n\nconsumes events:",))

        with it("should map an aggregate no more"):
            made("ordering/order", "unlink", ("mappedTo", "catalogue/book"), (), ("Integrations:", "(#book)"))

        with it("should map an aggregate to another, its pattern kept"):
            made("ordering/order", "relink", ("mappedTo", "catalogue/book", "catalogue/shelf"),
                 ("  - → [Catalogue · Shelf](#shelf)\n    pattern: customer-supplier\n",), ("(#book)",))

        with it("should write a mapping's pattern"):
            made("ordering/ordering-order-catalogue-book", "edit_field", ("pattern", "conformist"), ("    pattern: conformist\n    crosses: the price\n",), ("customer-supplier",))

        with it("should set the aggregates an aggregate depends on"):
            made("ordering/order", "set_dependencies", (["catalogue/shelf"],), ("  - → [Catalogue · Shelf](#shelf)\n",), ("(#book)",))

        with it("should set the aggregates a context's aggregates depend on"):
            made("ordering", "set_dependencies", (["ordering/basket -> catalogue/book"],),
                 ("  - → [Catalogue · Book](#book)\n\nconsumes events:",), ("pattern: customer-supplier",))

    with context("of the building blocks an aggregate holds"):
        with it("should give an aggregate its first root"):
            made("catalogue/shelf", "new_entity_root", ("Shelf", "shelfId: ShelfId", "A place books stand."), ("#### Shelf <<Aggregate Root>> <<Entity>>\n\nA place books stand.\n\n------\n+ shelfId: ShelfId\n",))

        with it("should add an entity just before another block"):
            made("ordering/order", "new_entity", ("Parcel", "parcelId: ParcelId", "", "ordering/order/payment"), ("#### Parcel <<Entity>>\n\n------\n+ parcelId: ParcelId\n\n#### Payment",))

        with it("should add a value object"):
            made("ordering/order", "new_value_object", ("Discount",), ("#### Discount <<Value Object>>\n",))

        with it("should add the repository that keeps the root"):
            made("catalogue/book", "new_repository", ("BookRepository",), ("#### BookRepository <<Repository>>\n\n------\n+ << aggregation >> books: Collection<Book>\n----\n+ load(bookId: BookId): Book\n",))

        with it("should add a factory that creates the root"):
            made("catalogue/book", "new_factory", ("BookFactory",), ("#### BookFactory <<Factory>>\n", "+ create(): Book\n"))

        with it("should add a specification that judges an entity"):
            made("ordering/order", "new_specification", ("PaidInFull", "ordering/order/payment"), ("#### PaidInFull <<Specification>>\n", "+ isSatisfiedBy(payment: Payment): boolean\n"))

        with it("should add a domain service that works on two aggregates"):
            made("ordering/order", "new_domain_service", ("Pricing", ["ordering/order", "catalogue/book"]), ("#### Pricing <<Domain Service>>\n", "+ pricing(order: Order, book: Book): void\n"))

        with it("should move a value object to another aggregate"):
            made("ordering/order/order-line", "move_under", ("ordering/basket",), ("+ empty(): void\n\n#### OrderLine <<Value Object>>\n",))

        with it("should rename a root with the repository called after it"):
            made("ordering/order/order", "rename", ("Purchase",), ("#### Purchase <<Aggregate Root>>", "#### PurchaseRepository <<Repository>>", "+ create(title: Title): Purchase"), ("OrderRepository",))

        with it("should make another entity the root, the old one kept as an entity"):
            made("ordering/order", "change_root", ("ordering/order/payment",), ("#### Payment <<Aggregate Root>> <<Entity>>\n", "#### Order <<Entity>>\n", "#### PaymentRepository <<Repository>>\n", "+ load(paymentId: PaymentId): Payment\n"), ("OrderRepository",))

        with it("should make an entity a value object"):
            made("ordering/order/payment", "set_stereotypes", (["Value Object"],), ("#### Payment <<Value Object>>\n",))

        with it("should make a value object an entity"):
            made("ordering/order/order-line", "set_stereotypes", (["Entity"],), ("#### OrderLine <<Entity>>\n",))

        with it("should write the identity of an entity first"):
            made("ordering/order/payment", "set_identity", ("paymentId: PaymentId",), ("------\n+ paymentId: PaymentId\n+ amount: Money\n",))

        with it("should give an entity another identity in place of the one it had"):
            made("ordering/basket/basket", "set_identity", ("customer: CustomerId",), ("+ customer: CustomerId\n",), ("basketId",))

        with it("should associate an entity with another aggregate root"):
            made("ordering/order/payment", "link", ("associates", "ordering/basket/basket"), ("+ << association >> basket: Basket\n",))

        with it("should associate an entity with another in place of one"):
            made("ordering/order/order", "relink", ("associates", "ordering/order/payment", "ordering/basket/basket"), ("+ << association >> basket: Basket\n",), ("payment: Payment",))

        with it("should associate an entity with another no more"):
            made("ordering/order/order", "unlink", ("associates", "ordering/order/payment"), (), ("payment: Payment",))

        with it("should set the root a factory creates"):
            made("ordering/order/order-factory", "relink", ("creates", "ordering/order/order", "ordering/basket/basket"), ("+ create(title: Title): Basket\n",))

        with it("should set what a specification judges"):
            made("ordering/order/big-order", "relink", ("judges", "ordering/order/order", "ordering/order/payment"), ("+ isSatisfiedBy(payment: Payment): boolean\n",))

        with it("should have a domain service work on another aggregate"):
            made("ordering/order/checkout", "link", ("worksOn", "catalogue/book"), ("+ checkOut(order: Order, book: Book): void\n",))

        with it("should have a domain service work on an aggregate no more"):
            made("ordering/order/checkout", "unlink", ("worksOn", "ordering/order"), ("+ checkOut(): void\n",))

        with it("should write a rule an operation keeps, as any class does"):
            made("ordering/order/order", "new_invariant", ("ordering/order/order/place", "An order is placed once"), ("+ place(): OrderPlaced\n\t// An order is placed once\n",))

        with it("should gather its members by the concepts they serve, as any class does"):
            made("ordering/order/order", "new_concept", ("Payment", ["ordering/order/order/payment"], "Order"), ("// Order\n+ orderId: OrderId\n", "// Payment\n+ << association >> payment: Payment\n"))

    with context("of an aggregate that holds two roots"):
        with it("should keep the root it names and make the other an entity"):
            made("ordering/order", "change_root", ("ordering/order/payment",), ("#### Payment <<Aggregate Root>> <<Entity>>\n", "#### Order <<Entity>>\n"), ("#### Order <<Aggregate Root>>",), text=_TWO_ROOTS)

        with it("should have its repository keep the root it names, called after it"):
            made("ordering/order", "change_root", ("ordering/order/payment",), ("#### PaymentRepository <<Repository>>\n", "+ load(paymentId: PaymentId): Payment\n"), ("OrderRepository",), text=_TWO_ROOTS)

    with context("that would break a rule of the aggregate"):
        with it("should refuse a second root, naming the one there and the tool that changes it"):
            refused("ordering/order", "new_entity_root", ("Invoice",), ("ordering/order/order", "aggregate.change_root"))

        with it("should refuse an entity marked as a second root"):
            refused("ordering/order/payment", "set_stereotypes", (["Aggregate Root", "Entity"],), ("ordering/order/order", "aggregate.change_root"))

        with it("should refuse to remove the only root while other blocks are in the aggregate"):
            refused("ordering/order/order", "remove", (), ("ordering/order/order-repository", "aggregate.change_root"))

        with it("should refuse to make the only root an entity"):
            refused("ordering/order/order", "set_stereotypes", (["Entity"],), ("aggregate.change_root",))

        with it("should refuse a second repository"):
            refused("ordering/order", "new_repository", ("ArchiveRepository",), ("ordering/order/order-repository",))

        with it("should refuse a repository with no root to keep"):
            refused("catalogue/shelf", "new_repository", ("ShelfRepository",), ("aggregate.new_entity_root",))

        with it("should refuse a repository that keeps an entity inside the aggregate"):
            refused("ordering/order/order-repository", "relink", ("accesses", "ordering/order/order", "ordering/order/payment"), ("ordering/order/payment",))

        with it("should refuse an association with an entity inside another aggregate, naming its root"):
            refused("ordering/basket/basket", "link", ("associates", "ordering/order/payment"), ("ordering/order/order",))

        with it("should refuse a value object an identity"):
            refused("ordering/order/order-line", "set_identity", ("lineId: LineId",), ("only an entity has an identity",))

        with it("should refuse an integration inside one context"):
            refused("ordering/basket", "link", ("mappedTo", "ordering/order"), ("crosses a bounded context",))

    with context("of its domain events"):
        with it("should add an event its aggregate publishes, with its payload"):
            made("catalogue/book", "new_domain_event", ("BookRepriced", ["bookId: BookId"]), ("#### BookRepriced <<Domain Event>>\n\n------\n+ bookId: BookId\n", "emits events:\n  - BookRepriced\n", "- BookRepriced: emitted by [Book](#book); consumed by"))

        with it("should rename an event wherever the document names it"):
            made("ordering/order/order-placed", "rename", ("OrderTaken",), ("#### OrderTaken <<Domain Event>>", "+ place(): OrderTaken", "emits events:\n  - OrderTaken", "consumes events:\n  - OrderTaken", "- OrderTaken: emitted by [Order](#order); consumed by [Basket](#basket)"), ("OrderPlaced",))

        with it("should remove an event wherever the document lists it"):
            made("ordering/order/order-placed", "remove", (), (), ("emits events:", "consumes events:", "#### OrderPlaced", "## Event Map"))

        with it("should have another aggregate react to an event"):
            made("ordering/order/order-placed", "link", ("consumers", "catalogue/book"), ("consumed by [Basket](#basket), [Book](#book)", "+ reprice(price: Money): void\n\nconsumes events:\n  - OrderPlaced\n"))

        with it("should have an aggregate react to an event no more"):
            made("ordering/order/order-placed", "unlink", ("consumers", "ordering/basket"), (), ("[Basket](#basket)", "consumes events:"))

        with it("should have another aggregate publish an event"):
            made("ordering/order/order-placed", "move_under", ("catalogue/book",), ("- OrderPlaced: emitted by [Book](#book); consumed by [Basket](#basket)", "emits events:\n  - OrderPlaced\n"))

        with it("should set the payload of an event"):
            made("ordering/order/order-placed", "set_payload", (["orderId: OrderId", "total: Money"],), ("+ orderId: OrderId\n+ total: Money\n\nIntegrations:",))
