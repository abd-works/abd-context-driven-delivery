"""MarkdownBoundedContextMap's one section: the one bounded context or aggregate a section of the DDD document writes,
read as a read of the whole document reads it and rendered as a whole render writes it, so a node edit renders that one
node through the document's adapter and writes only the lines the edit changed."""

from pathlib import Path

from expects import be_none, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.ddd.model.markdown.nodes import MarkdownBoundedContextMap
from cdd_guidance.practices.ddd.model.nodes import Aggregate, BoundedContext

_TRIP = Path(__file__).resolve().parents[1] / "_examples" / "trip"
_MAP = (_TRIP / "bounded-context-map.md").read_text(encoding="utf-8").splitlines()
_MODEL = (_TRIP / "domain-model.md").read_text(encoding="utf-8").splitlines()


def _section(lines: list[str], heading: str, ends: str) -> list[str]:
    """The lines from heading up to the first line after it that starts with ends."""
    start = lines.index(heading)
    end = next((at for at in range(start + 1, len(lines)) if lines[at].startswith(ends)), len(lines))
    return lines[start:end]


with description("MarkdownBoundedContextMap's one section"):
    with description("an aggregate of the bounded context map"):
        with before.each:
            self.lines = _section(_MAP, "### Order", "## ")
            self.read = MarkdownBoundedContextMap().section_read(self.lines)

        with it("reads the aggregate its section writes"):
            expect((type(self.read), self.read.name, self.read.root.name)).to(equal((Aggregate, "Order", "Order")))

        with it("renders the section as the file writes it"):
            expect(MarkdownBoundedContextMap().section_rendered(self.read)).to(equal(self.lines))

        with it("renders a rename on the heading alone"):
            before_render = MarkdownBoundedContextMap().section_rendered(self.read)
            self.read.name = "Purchase"
            changed = [(was, now) for was, now in zip(before_render, MarkdownBoundedContextMap().section_rendered(self.read)) if was != now]
            expect(changed).to(equal([("### Order", "### Purchase")]))

        with it("renders what it keeps true under its heading, above its root line"):
            self.read.description = "An order keeps its lines and its total together."
            expect(MarkdownBoundedContextMap().section_rendered(self.read)[:5]).to(equal(["### Order", "", "An order keeps its lines and its total together.", "", "Order - what a Customer asked for"]))

    with description("a bounded context of the domain model"):
        with before.each:
            self.lines = _section(_MODEL, "## Ordering | custom", "## ")
            self.read = MarkdownBoundedContextMap().section_read(self.lines)

        with it("reads the context with its aggregates"):
            expect((type(self.read), self.read.label, [aggregate.name for aggregate in self.read.aggregates])).to(equal((BoundedContext, "Ordering | custom", ["Order"])))

        with it("renders a rename on the heading alone"):
            before_render = MarkdownBoundedContextMap().section_rendered(self.read)
            self.read.name = "Sales"
            changed = [(was, now) for was, now in zip(before_render, MarkdownBoundedContextMap().section_rendered(self.read)) if was != now]
            expect(changed).to(equal([("## Ordering | custom", "## Sales | custom")]))

    with description("lines that head no section"):
        with it("reads no node"):
            expect(MarkdownBoundedContextMap().section_read(["#### Order <<Aggregate Root>> <<Entity>>"])).to(be_none)
