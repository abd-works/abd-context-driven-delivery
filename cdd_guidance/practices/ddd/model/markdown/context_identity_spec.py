"""A bounded context map whose context and aggregate headings carry identity marks: each carries the identity its
heading names, is named without the mark, and is written with its identity through a rename, so the context a document
names and the one a drawing draws are known as one."""

from expects import contain, equal, expect, match
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from harness.markdown.identity_mark import IDENTITY_SHAPE

_MAP = (
    "# Shop\n"
    "\n"
    "## Ordering | Sales <!-- id:bo-6t1v8r -->\n"
    "\n"
    "Takes orders.\n"
    "\n"
    "### Order <!-- id:ag-3m9k2w -->\n"
    "\n"
    "Keeps its lines priced.\n"
)


def _ordering(context_map):
    return context_map.contexts[0]


with description("a bounded context map whose context and aggregate headings carry identity marks"):
    with before.all:
        self.map = MarkdownBoundedContextMap().parse(_MAP)

    with context("that is read"):
        with it("should give the context the identity its heading names"):
            expect(_ordering(self.map).identity).to(equal("bo-6t1v8r"))

        with it("should name the context and its owner without the mark"):
            expect((_ordering(self.map).name, _ordering(self.map).owner)).to(equal(("Ordering", "Sales")))

        with it("should give the aggregate the identity its heading names"):
            expect(_ordering(self.map).aggregates[0].identity).to(equal("ag-3m9k2w"))

        with it("should name the aggregate without the mark"):
            expect(_ordering(self.map).aggregates[0].name).to(equal("Order"))

    with context("whose context and aggregate are renamed"):
        with before.all:
            renamed = MarkdownBoundedContextMap().parse(_MAP)
            _ordering(renamed).name = "Orders"
            _ordering(renamed).aggregates[0].name = "Purchase"
            self.written = MarkdownBoundedContextMap().render(renamed)

        with it("should write the context's new name with its identity"):
            expect(self.written).to(contain("## Orders | Sales <!-- id:bo-6t1v8r -->\n"))

        with it("should write the aggregate's new name with its identity"):
            expect(self.written).to(contain("### Purchase <!-- id:ag-3m9k2w -->\n"))

    with context("with an aggregate and a context added"):
        with before.all:
            grown = MarkdownBoundedContextMap().parse(_MAP)
            ordering = _ordering(grown)
            ordering.append_aggregate(ordering.aggregate_type("Invoice", 2))
            grown.append_context(grown.bounded_context_type("Shipping", 2))
            self.written = MarkdownBoundedContextMap().render(grown)
            self.read = MarkdownBoundedContextMap().parse(self.written)

        with it("should write the added aggregate with an identity minted for it"):
            expect(_ordering(self.read).aggregates[1].identity).to(match(IDENTITY_SHAPE))

        with it("should write the added context with an identity minted for it"):
            expect(self.read.contexts[1].identity).to(match(IDENTITY_SHAPE))

        with it("should keep the identity of the aggregate it read"):
            expect(self.written).to(contain("### Order <!-- id:ag-3m9k2w -->\n"))


_UNMARKED = _MAP.replace(" <!-- id:bo-6t1v8r -->", "").replace(" <!-- id:ag-3m9k2w -->", "")


with description("a bounded context map whose headings carry no identity marks"):
    with context("that is written back with an aggregate added"):
        with before.all:
            grown = MarkdownBoundedContextMap().parse(_UNMARKED)
            _ordering(grown).append_aggregate(_ordering(grown).aggregate_type("Invoice", 2))
            self.written = MarkdownBoundedContextMap().render(grown)

        with it("should write the added aggregate without an identity"):
            expect(self.written).not_to(contain("<!-- id:"))

    with context("whose identities are minted once"):
        with before.all:
            self.minted = MarkdownBoundedContextMap().parse(_UNMARKED)
            self.minted.mint_identities()
            self.read = MarkdownBoundedContextMap().parse(MarkdownBoundedContextMap().render(self.minted))

        with it("should write the context with the identity minted for it"):
            expect(_ordering(self.read).identity).to(equal(_ordering(self.minted).identity))

        with it("should write the aggregate with the identity minted for it"):
            expect(_ordering(self.read).aggregates[0].identity).to(equal(_ordering(self.minted).aggregates[0].identity))
