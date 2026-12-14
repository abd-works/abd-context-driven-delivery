"""Every edit DDD's node tools make of a domain model, as one table of cases over one bookshop: each edit writes its
lines, and leaves the knowledge graph holding what a read of the document then gives."""

from __future__ import annotations

from expects import contain, equal, expect
from mamba import after, context, description, it

from cdd_guidance.practices.ddd.model.domain_on_graph import Case, DomainOnGraph

CONTEXTS = (
    Case("should add a context nested in another", "ordering", "new_bounded_context", ("Payments", "vendor", "Where money is taken."),
         ("## Payments | vendor\n\n**Part of:** [Ordering](#ordering--custom)\n\nWhere money is taken.\n",)),
    Case("should add a context beside another", "ordering", "new_context_after", ("Shipping", "custom"), ("## Shipping | custom\n\n## Catalogue | custom",)),
    Case("should move a context under another", "catalogue", "move_under", ("ordering",), ("## Catalogue | custom\n\n**Part of:** [Ordering](#ordering--custom)\n",)),
    Case("should remove a context with its aggregates", "catalogue", "remove", (), (), ("## Catalogue", "### Book", "### Shelf")),
    Case("should move an aggregate under another context", "ordering/basket", "move_under", ("catalogue",), ("## Catalogue | custom\n\n### Book",)),
    Case("should add an aggregate with its root", "catalogue", "new_aggregate", ("Author",), ("### Author\n",)),
    Case("should map an aggregate to one of another context", "ordering/basket", "link", ("mappedTo", "catalogue/book"), ("Integrations:\n  - → [Catalogue · Book](#book)\n\nconsumes events:",)),
    Case("should map an aggregate no more", "ordering/order", "unlink", ("mappedTo", "catalogue/book"), (), ("Integrations:", "(#book)")),
    Case("should map an aggregate to another, its pattern kept", "ordering/order", "relink", ("mappedTo", "catalogue/book", "catalogue/shelf"),
         ("  - → [Catalogue · Shelf](#shelf)\n    pattern: customer-supplier\n",), ("(#book)",)),
    Case("should write a mapping's pattern", "ordering/ordering-order-catalogue-book", "edit_field", ("pattern", "conformist"), ("    pattern: conformist\n    crosses: the price\n",), ("customer-supplier",)),
    Case("should set the aggregates an aggregate depends on", "ordering/order", "set_dependencies", (["catalogue/shelf"],), ("  - → [Catalogue · Shelf](#shelf)\n",), ("(#book)",)),
    Case("should set the aggregates a context's aggregates depend on", "ordering", "set_dependencies", (["ordering/basket -> catalogue/book"],),
         ("  - → [Catalogue · Book](#book)\n\nconsumes events:",), ("pattern: customer-supplier",)),
)


def checked(case: Case) -> None:
    """Make case's edit, and check what the document writes and what the graph holds."""
    shop = DomainOnGraph()
    try:
        shop.edited(case.path, case.tool, *case.arguments)
        for written in case.writes:
            expect(shop.text).to(contain(written))
        for gone in case.writes_no_more:
            expect(shop.text).not_to(contain(gone))
        expect(shop.held).to(equal(shop.read_afresh))
    finally:
        shop.removed()


with description("the edits of a domain model") as self:
    with context("of its bounded contexts, its aggregates and what joins them"):
        for case in CONTEXTS:
            with it(case.says):
                checked(case)
