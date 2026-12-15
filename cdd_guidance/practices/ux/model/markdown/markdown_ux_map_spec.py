"""BDD spec for MarkdownUxMap - the scope, notes, and invariants channel."""

import sys
from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.markdown.nodes import MarkdownUxMap
from cdd_guidance.practices.ux.model.ux_map import UxMap


def _under(text: str, heading: str) -> list:
    """The lines of text under heading, up to the next heading."""
    lines = text.splitlines()
    at = lines.index(f"## {heading}") + 1
    return lines[at:next((index for index in range(at, len(lines)) if lines[index].startswith("## ")), len(lines))]


with description("a UX map's context written as markdown"):
    with before.each:
        self.source = UxMap.create(name="notes")
        self.source.scope = "Place New Order"
        self.source.context.notes = ["Keep chrome shared across tabs", "Cart opens from every screen"]
        self.source.context.invariants = ["Tab states are separate screens"]
        self.rendered = MarkdownUxMap.create().render(self.source)

    with it("should write the scope, the invariants, and the notes"):
        expect(self.rendered).to(contain(
            "Scope: Place New Order", "- Tab states are separate screens", "- Keep chrome shared across tabs"
        ))

    with context("that is read back"):
        with before.each:
            self.parsed = MarkdownUxMap.create().parse(self.rendered)

        with it("should read back the scope"):
            expect(self.parsed.scope).to(equal("Place New Order"))

        with it("should read back the notes"):
            expect(self.parsed.context.notes).to(equal(self.source.context.notes))

        with it("should read back the invariants"):
            expect(self.parsed.context.invariants).to(equal(self.source.context.invariants))

    with context("that a person wrote as plain lines"):
        with before.each:
            self.parsed = MarkdownUxMap.create().parse("Cart opens from every screen\n\nTabs share chrome\n")

        with it("should read each line as a note"):
            expect(self.parsed.context.notes).to(equal(["Cart opens from every screen", "Tabs share chrome"]))

    with context("that a context file is written with the context's invariants and notes"):
        with before.each:
            held = "# UX context\n\nScope: Place New Order\n\n## Invariants\n- Tabs share chrome\n\n## Notes\n- Cart opens from every screen\n\nAsk the shop about returns\n"
            self.written = MarkdownUxMap.create().context_written(held, ["Prices show in one currency"], ["Search is on every page", "Cart opens from every screen"])

        with it("should write the invariants and notes in place of those the file held"):
            parsed = MarkdownUxMap.create().parse(self.written).context
            expect((parsed.invariants, parsed.notes[:2])).to(equal((["Prices show in one currency"], ["Search is on every page", "Cart opens from every screen"])))

        with it("should keep every other line of the file"):
            expect(self.written.splitlines()).to(contain("# UX context", "Scope: Place New Order", "Ask the shop about returns"))

    with context("that a context file with a plain line between its bullets is written with no invariants"):
        with before.each:
            held = "# UX context\n\n## Invariants\n- Tabs share chrome\nAsk the shop about tabs\n- Prices show in one currency\n\n## Notes\n- Cart opens from every screen\n"
            self.written = MarkdownUxMap.create().context_written(held, [], ["Search is on every page"])

        with it("should keep the plain line under the Invariants heading, with no bullet beside it"):
            expect(_under(self.written, "Invariants")).to(equal(["Ask the shop about tabs", ""]))

        with it("should write the notes in place of those the file held"):
            expect(_under(self.written, "Notes")).to(equal(["- Search is on every page"]))
