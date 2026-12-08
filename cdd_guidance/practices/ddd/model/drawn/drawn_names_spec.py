"""A bounded context map drawn in draw.io or on a whiteboard names each context and aggregate by its place under its
parent, as every other format does, and carries no identity: a drawing reads back each context and aggregate at the
path its labels give, so it merges with the document it was drawn from by path."""

import xml.etree.ElementTree as ET
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ddd.model.drawio.drawio_bounded_context_map import DrawIOBoundedContextMap
from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.whiteboard.whiteboard_bounded_context_map import WhiteboardBoundedContextMap

_EXAMPLES = Path(__file__).resolve().parent.parent / "_examples" / "expected"
_MAP = (_EXAMPLES / "bounded-context-map.md").read_text(encoding="utf-8")
_MODEL = (_EXAMPLES / "domain-model.md").read_text(encoding="utf-8")


def _places(drawn) -> list[str]:
    """Each context and aggregate of a map read back, by the labels of its place."""
    contexts = [context.label for context in drawn.every_context]
    aggregates = [f"{aggregate.parent.label}/{aggregate.name}" for aggregate in drawn.every_aggregate]
    return sorted([*contexts, *aggregates])


def _carried(xml) -> dict:
    """The identity field (``cdd_id``) each cell's holder carries, by the cell's id; none for a drawing that names its
    nodes by their places alone."""
    return {cell.get("id"): cell.get("cdd_id") for cell in ET.fromstring(xml).iter() if cell.get("cdd_id")}


with description("a bounded context map drawn from a document"):
    with before.all:
        self.source = MarkdownBoundedContextMap().parse(_MAP)

    with context("in draw.io"):
        with before.all:
            self.xml = DrawIOBoundedContextMap().render(self.source)

        with it("should carry no identity on any cell"):
            expect(_carried(self.xml)).to(equal({}))

        with it("should read back each context and aggregate at the place it was drawn"):
            expect(_places(DrawIOBoundedContextMap().parse(self.xml))).to(equal(_places(self.source)))

    with context("on a whiteboard"):
        with it("should read back each context and aggregate at the place it was drawn"):
            text = WhiteboardBoundedContextMap().render(self.source)
            expect(_places(WhiteboardBoundedContextMap().parse(text))).to(equal(_places(self.source)))


with description("an aggregate view drawn from a domain model"):
    with before.all:
        self.xml = DrawIOBoundedContextMap().render(MarkdownBoundedContextMap().parse(_MODEL))

    with it("should carry no identity on any cell, its contexts' and aggregates' containers included"):
        expect(_carried(self.xml)).to(equal({}))

    with it("should read back the context and aggregate at the place their containers draw"):
        read = DrawIOBoundedContextMap().parse(self.xml)
        expect([(aggregate.parent.name, aggregate.name) for aggregate in read.every_aggregate]).to(
            equal([(aggregate.parent.name, aggregate.name) for aggregate in MarkdownBoundedContextMap().parse(_MODEL).every_aggregate])
        )
