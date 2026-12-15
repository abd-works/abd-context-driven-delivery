"""BDD spec for MarkdownUxMap - the scope, notes, and invariants channel."""

import json
import sys
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.markdown.nodes import MarkdownUxMap
from cdd_guidance.practices.ux.model.nodes import ContextNameNotWritten
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.rule_fixture import RuleFixture

_CONTEXT_FILE = "ux/.context/ux-context.md"
# A context file a person wrote: bullets, a plain line under Notes, and a bullet under a heading of their own, each a note.
_HAND_WRITTEN = ("# UX context\n\nScope: Place New Order\n\n## Invariants\n- Tabs share chrome\n\n## Notes\n- Cart opens from every screen\n\n"
                 "Ask the shop about returns\n\n## Later\n- Gift cards\n")
# The graph reads a UX map only from the current format of a fidelity (CDR 0006), so this project makes markdown the
# information architecture's.
_CONFIG = json.dumps({"formats": {"ux.ia": {"current": "markdown"}}})


class _ContextAlone:
    """A project whose one UX map is the context file text, read into the knowledge graph by the UX practice."""

    def __init__(self, text: str = _HAND_WRITTEN) -> None:
        self.fixture = RuleFixture(Ux, {_CONTEXT_FILE: text, ".context/config.json": _CONFIG})
        self.nodes = self.fixture.practice.reading.in_graph

    @property
    def context(self):
        return next(iter(self.nodes.nodes("UxContext")))

    @property
    def text(self) -> str:
        return (self.fixture.root / _CONTEXT_FILE).read_text(encoding="utf-8")

    @property
    def logged(self) -> list:
        return [change.operation for change in self.nodes.graph.changes.after(0)]

    @property
    def held(self) -> list:
        """Each node of the map on the graph, by its path and the last line it is on, with its notes and invariants."""
        return sorted((node.path, node.source.end_line, node.get_fact("notes"), node.get_fact("invariants")) for kind in ("UxMap", "UxContext") for node in self.nodes.nodes(kind))

    @property
    def read_again(self) -> list:
        return _ContextAlone(self.text).held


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

    with context("that is the one file the map is kept in, its context renamed"):
        with before.all:
            self.alone = _ContextAlone()
            self.before = self.alone.held

        with it("should refuse the rename, naming the file that writes no name"):
            expect(lambda: self.alone.context.rename("Order Notes")).to(raise_error(ContextNameNotWritten, contain(_CONTEXT_FILE, "context")))

        with it("should leave the file, the graph and the change log as they were"):
            expect((self.alone.text, self.alone.held, self.alone.logged)).to(equal((_HAND_WRITTEN, self.before, [])))

    with context("that is the one file the map is kept in, its notes edited"):
        with before.all:
            self.alone = _ContextAlone()
            self.alone.context.edit_field("notes", '["Ask the shop about returns", "Gift cards", "Search is on every page"]')

        with it("should hold on the graph what a read of the file again gives"):
            expect(self.alone.held).to(equal(self.alone.read_again))

        with it("should keep every line the edit did not change"):
            expect(self.alone.text.splitlines()).to(contain("- Tabs share chrome", "Ask the shop about returns", "- Gift cards", "- Search is on every page"))

    with context("that is the one file the map is kept in, its notes put in another order"):
        with before.all:
            self.alone = _ContextAlone()
            self.alone.context.edit_field("notes", '["Gift cards", "Cart opens from every screen"]')

        with it("should hold on the graph what a read of the file again gives"):
            expect(self.alone.held).to(equal(self.alone.read_again))

    with context("that is the one file the map is kept in, its context removed"):
        with before.all:
            self.alone = _ContextAlone()
            self.alone.context.remove()

        with it("should hold no note or invariant on the graph, as a read of the file again does"):
            context = self.alone.context
            expect((context.get_fact("notes"), context.get_fact("invariants"), self.alone.held)).to(equal(([], [], self.alone.read_again)))

        with it("should keep the file's title, scope and headings"):
            expect([line for line in self.alone.text.splitlines() if line]).to(equal(["# UX context", "Scope: Place New Order", "## Invariants", "## Notes", "## Later"]))

        with it("should keep one change in the log"):
            expect(len(self.alone.logged)).to(equal(1))
