"""Every edit DDD's node tools make of a domain model, one example for each, made alike of one bookshop (``made``): each
writes its lines, and leaves the knowledge graph holding what a read of the document then gives."""

from typing import Any

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import DomainOnGraph


def made(path: str, tool: str, arguments: tuple[Any, ...], writes: tuple[str, ...] = (), writes_no_more: tuple[str, ...] = ()) -> None:
    """Make one edit of the bookshop, tool on the node at path with arguments, and check that the document then writes
    each of writes and none of writes_no_more, and that the graph holds what a read of it gives."""
    shop = DomainOnGraph()
    try:
        shop.edited(path, tool, *arguments)
        for written in writes:
            expect(shop.text).to(contain(written))
        for gone in writes_no_more:
            expect(shop.text).not_to(contain(gone))
        expect(shop.held).to(equal(shop.read_afresh))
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
