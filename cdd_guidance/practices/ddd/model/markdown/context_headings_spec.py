"""A bounded context map's context and aggregate headings hold names only: each node is known by its path, the kebab
case of its context's name and its own, so a heading carries no identity mark, and a rename is written as the new name
alone."""

from expects import contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap

_MAP = (
    "# Shop\n"
    "\n"
    "## Ordering | Sales\n"
    "\n"
    "Takes orders.\n"
    "\n"
    "### Order\n"
    "\n"
    "Keeps its lines priced.\n"
)


def _ordering(context_map):
    return context_map.contexts[0]


with description("a bounded context map whose headings hold names only"):
    with before.all:
        self.map = MarkdownBoundedContextMap().parse(_MAP)

    with context("that is read"):
        with it("should name the context and its owner as the heading writes them"):
            expect((_ordering(self.map).name, _ordering(self.map).owner)).to(equal(("Ordering", "Sales")))

        with it("should name the aggregate as its heading writes it"):
            expect(_ordering(self.map).aggregates[0].name).to(equal("Order"))

    with context("whose context and aggregate are renamed"):
        with before.all:
            renamed = MarkdownBoundedContextMap().parse(_MAP)
            _ordering(renamed).name = "Orders"
            _ordering(renamed).aggregates[0].name = "Purchase"
            self.written = MarkdownBoundedContextMap().render(renamed)

        with it("should write the context's new name alone"):
            expect(self.written).to(contain("## Orders | Sales\n"))

        with it("should write the aggregate's new name alone"):
            expect(self.written).to(contain("### Purchase\n"))

    with context("with an aggregate and a context added"):
        with before.all:
            grown = MarkdownBoundedContextMap().parse(_MAP)
            ordering = _ordering(grown)
            ordering.append_aggregate(ordering.aggregate_type("Invoice", 2))
            grown.append_context(grown.bounded_context_type("Shipping", 2))
            self.written = MarkdownBoundedContextMap().render(grown)

        with it("should write the added aggregate by its name alone"):
            expect(self.written).to(contain("### Invoice\n"))

        with it("should write the added context by its name alone"):
            expect(self.written).to(contain("## Shipping | \n"))

        with it("should write no identity mark"):
            expect(self.written).not_to(contain("<!-- id:"))
