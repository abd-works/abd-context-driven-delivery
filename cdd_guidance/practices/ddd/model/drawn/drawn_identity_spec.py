"""A bounded context map drawn in draw.io or on a whiteboard carries each context's and aggregate's identity, and reads
it back, so a drawing merges with and links to the document it was drawn from by identity, as every other format does:
a draw.io cell carries it as its ``cdd_id``, a whiteboard element's id ends in it."""

from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from harness.drawio import DrawioFile
from harness.whiteboard import Whiteboard
from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap

_EXAMPLES = Path(__file__).resolve().parent.parent / "_examples" / "expected"
_MAP = (
    (_EXAMPLES / "bounded-context-map.md").read_text(encoding="utf-8")
    .replace("## Sales | custom\n", "## Sales | custom <!-- id:bo-sa1e50 -->\n")
    .replace("### ShoppingCart\n", "### ShoppingCart <!-- id:ag-ca7t00 -->\n")
    .replace("## Catalog | bespoke\n", "## Catalog | bespoke <!-- id:bo-ca7a10 -->\n")
    .replace("### Product\n", "### Product <!-- id:ag-pr0d00 -->\n")
)
_MODEL = (
    (_EXAMPLES / "domain-model.md").read_text(encoding="utf-8")
    .replace("## Customer | custom\n", "## Customer | custom <!-- id:bo-cu5700 -->\n")
    .replace("### Customer Profile\n", "### Customer Profile <!-- id:ag-pr0f11 -->\n")
)

_EXPECTED = {
    "Sales | custom": "bo-sa1e50",
    "Sales | custom/ShoppingCart": "ag-ca7t00",
    "Catalog | bespoke": "bo-ca7a10",
    "Catalog | bespoke/Product": "ag-pr0d00",
}


def _identities(drawn):
    """Each context and aggregate of a map read back, by its place, with the identity it carries."""
    contexts = {context.label: context.identity for context in drawn.every_context}
    aggregates = {f"{aggregate.parent.label}/{aggregate.name}": aggregate.identity for aggregate in drawn.every_aggregate}
    return {**contexts, **aggregates}


def _carried(xml):
    """The identity each cell carries, by the cell's id."""
    return {cell.id: cell.identity for cell in DrawioFile.from_text(xml).whole.cells if cell.identity}


with description("a bounded context map whose contexts and aggregates carry identities"):
    with before.all:
        self.source = MarkdownBoundedContextMap().parse(_MAP)

    with context("drawn in draw.io"):
        with before.all:
            self.xml = DrawIOBoundedContextMap().render(self.source)

        with it("should carry each context's identity on its cell"):
            expect(_carried(self.xml)["sales-custom"]).to(equal("bo-sa1e50"))

        with it("should carry each aggregate's identity on its cell"):
            expect(_carried(self.xml)["sales-custom-shoppingcart"]).to(equal("ag-ca7t00"))

        with it("should read back each context and aggregate with the identity it was drawn with"):
            expect(_identities(DrawIOBoundedContextMap().parse(self.xml))).to(equal(_EXPECTED))

    with context("drawn on a whiteboard"):
        with before.all:
            self.text = WhiteboardBoundedContextMap().render(self.source)
            self.ids = {element.id for element in Whiteboard.from_text(self.text).elements}

        with it("should end each context's element id in its identity"):
            expect("context.bo-sa1e50" in self.ids).to(equal(True))

        with it("should end each aggregate's element id in its identity"):
            expect("aggregate.ag-ca7t00" in self.ids).to(equal(True))

        with it("should read back each context and aggregate with the identity it was drawn with"):
            expect(_identities(WhiteboardBoundedContextMap().parse(self.text))).to(equal(_EXPECTED))


with description("an aggregate view whose context and aggregate carry identities"):
    with before.all:
        self.xml = DrawIOBoundedContextMap().render(MarkdownBoundedContextMap().parse(_MODEL))
        self.carried = set(_carried(self.xml).values())

    with it("should carry the context's identity on its container"):
        expect("bo-cu5700" in self.carried).to(equal(True))

    with it("should carry the aggregate's identity on its container"):
        expect("ag-pr0f11" in self.carried).to(equal(True))

    with it("should read back the context and aggregate with the identity their containers carry"):
        read = DrawIOBoundedContextMap().parse(self.xml)
        found = {item.name: item.identity for item in [*read.every_context, *read.every_aggregate]}
        expect((found["Customer"], found["Customer Profile"])).to(equal(("bo-cu5700", "ag-pr0f11")))
