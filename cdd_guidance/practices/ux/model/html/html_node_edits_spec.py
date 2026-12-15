"""A node of a UX map edited in a mockup's HTML page: the node's record in the document the page carries rendered alone
through the adapter before and after the edit, then each part of the page drawn from the map, such as a screen's
markup, the explorer tree and the transitions, drawn again where the edit changed it; only the lines the edit changed
written, and the knowledge graph holding what a fresh read of the page holds."""

import inspect
from pathlib import Path
from unittest.mock import patch

from expects import be_true, contain, equal, expect, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import SCREEN_REFERENCE_KINDS, Screen
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.edge import NAMED_ON_FACT
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.graph.rule_fixture import RuleFixture
from harness.graph.write_failures import EditNotSaved

_PAGE_FILE = "ux/ordering.html"
_MAP = JsonUxMap().parse((Path(__file__).resolve().parents[1] / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8"))
_PAGE = HtmlUxMap().copy_of(_MAP).save()
_LINES = _PAGE.splitlines()
# The graph reads a UX map only from the current format of its fidelity (CDR 0006), ux.json unless the project says
# otherwise, so this project makes the mockup's HTML page the mockup's current format.
_CONFIG = '{"formats": {"ux.mockup": {"current": "html"}}}\n'


def _project(page: str) -> dict[str, str]:
    """The project's files: the mockup page, and the config that makes the page the mockup's current format."""
    return {_PAGE_FILE: page, ".context/config.json": _CONFIG}


class _EditedPage:
    """The ordering map's mockup page in a project of its own, read into the knowledge graph by the UX practice."""

    def __init__(self) -> None:
        self.fixture = RuleFixture(Ux, _project(_PAGE))
        self.nodes = self.fixture.practice.reading.in_graph

    def node(self, node_type: str, name: str):
        return next(node for node in self.nodes.nodes() if node.type == node_type and node.name == name)

    @property
    def text(self) -> str:
        return (self.fixture.root / _PAGE_FILE).read_text(encoding="utf-8")

    @property
    def lines(self) -> list[str]:
        return self.text.splitlines()

    @property
    def read_back(self):
        return HtmlUxMap().parse(self.text)

    def as_whole_render(self) -> bool:
        """Whether the page is as a render of the whole map it now carries writes it: each part drawn from its screens,
        such as their markup, the explorer tree and the transitions, drawn again where the edit changed it."""
        return self.text == HtmlUxMap().copy_of(self.read_back).save()

    def lines_changed(self) -> int:
        """How many lines of the page the edit wrote over, the page as long as it was."""
        return sum(was != line for was, line in zip(_LINES, self.lines))

    def as_fresh_read(self) -> bool:
        """Whether the graph holds each node, and each reference to a screen, where a fresh read of the page holds it."""
        fresh = RuleFixture(Ux, _project(self.text)).practice.reading.in_graph
        held = lambda nodes: sorted((node.type, node.path, node.source.start_line, node.source.end_line) for node in nodes.nodes())
        referred = lambda nodes: sorted(
            (edge.kind, edge.parent.path, edge.child.path, tuple(edge.facts.get(NAMED_ON_FACT, [])))
            for kind in SCREEN_REFERENCE_KINDS for edge in nodes.edge_index.of(kind)
        )
        return (held(self.nodes), referred(self.nodes)) == (held(fresh), referred(fresh))


with description("a node of a UX map edited in a mockup's HTML page"):
    with context("a screen renamed"):
        with before.all:
            self.page = _EditedPage()
            inspect.unwrap(Screen.rename)(self.page.node("Screen", "Cart"), "Basket")

        with it("should carry the new name in the page's map"):
            expect([screen.name for screen in self.page.read_back.screens]).to(equal(["Catalog", "Basket", "Cart - Saved"]))

        with it("should show the transition to the screen under its new name"):
            expect(self.page.text).to(contain('{"from": "Catalog", "to": "Basket", "trigger": "opens cart"}'))

        with it("should keep every other line, the page written over only where the rename changed it"):
            expect(len(self.page.lines)).to(equal(len(_LINES)))

        with it("should write the page as a render of the whole map writes it"):
            expect(self.page.as_whole_render()).to(be_true)

        with it("should leave the graph as a fresh read of the page holds it"):
            expect(self.page.as_fresh_read()).to(be_true)

    with context("a control's label edited"):
        with before.all:
            self.page = _EditedPage()
            self.page.node("Control", "Browse").field_edited("label", "See all")

        with it("should show the control with its new label"):
            expect(self.page.text).to(contain(">See all<"))

        with it("should write only the control's line in the page's map and its screen's markup, the explorer tree and the transitions left as they were"):
            expect(self.page.lines_changed()).to(equal(2))

        with it("should write the page as a render of the whole map writes it"):
            expect(self.page.as_whole_render()).to(be_true)

        with it("should leave the graph as a fresh read of the page holds it"):
            expect(self.page.as_fresh_read()).to(be_true)

    with context("a control removed"):
        with before.all:
            self.page = _EditedPage()
            self.page.node("Control", "Browse").removed()

        with it("should take the control out of the page's map"):
            expect([control.name for control in self.page.read_back.screens[0].regions[0].controls]).to(equal(["Products"]))

        with it("should write the page as a render of the whole map writes it"):
            expect(self.page.as_whole_render()).to(be_true)

        with it("should leave the graph as a fresh read of the page holds it"):
            expect(self.page.as_fresh_read()).to(be_true)

    with context("a screen moved before another"):
        with before.all:
            self.page = _EditedPage()
            self.page.node("Screen", "Cart - Saved").moved_before(self.page.node("Screen", "Catalog"))

        with it("should show the screen first"):
            expect([screen.name for screen in self.page.read_back.screens]).to(equal(["Cart - Saved", "Catalog", "Cart"]))

        with it("should write the page as a render of the whole map writes it"):
            expect(self.page.as_whole_render()).to(be_true)

        with it("should leave the graph as a fresh read of the page holds it"):
            expect(self.page.as_fresh_read()).to(be_true)

    with context("a screen added through the map's tool"):
        with before.all:
            self.page = _EditedPage()
            self.page.node("UxMap", "ordering").new_screen("Checkout")

        with it("should show the screen last"):
            expect([screen.name for screen in self.page.read_back.screens]).to(equal(["Catalog", "Cart", "Cart - Saved", "Checkout"]))

        with it("should write the page as a render of the whole map writes it"):
            expect(self.page.as_whole_render()).to(be_true)

        with it("should leave the graph as a fresh read of the page holds it"):
            expect(self.page.as_fresh_read()).to(be_true)

    with context("a screen another screen is the chrome of removed"):
        with before.all:
            self.page = _EditedPage()

        with it("should be refused, since the other would refer to no screen"):
            expect(lambda: self.page.node("Screen", "Cart").removed()).to(raise_error(OwnLinesNotWritten))

        with it("should leave the page as it was"):
            expect(self.page.lines).to(equal(_LINES))

    with context("the map's context renamed"):
        with before.all:
            self.page = _EditedPage()
            self.page.node("UxContext", "context").rename("Order Notes")

        with it("should carry the new name in the page's map"):
            expect(self.page.read_back.context.name).to(equal("Order Notes"))

        with it("should leave the graph as a fresh read of the page holds it"):
            expect(self.page.as_fresh_read()).to(be_true)

    with context("the map's context removed"):
        with before.all:
            self.page = _EditedPage()
            self.page.node("UxContext", "context").remove()

        with it("should carry neither notes nor invariants in the page's map"):
            expect((self.page.read_back.context.notes, self.page.read_back.context.invariants)).to(equal(([], [])))

    with context("the map's context removed on a disk that refuses the write of the page"):
        with before.all:
            self.page = _EditedPage()
            self.lists = [self.page.node("UxContext", "context").get_fact(each) for each in ("notes", "invariants")]
            with patch.object(self.page.nodes.graph.file_texts, "write", side_effect=PermissionError(13, "Permission denied", _PAGE_FILE)):
                expect(lambda: self.page.node("UxContext", "context").remove()).to(raise_error(EditNotSaved, contain(_PAGE_FILE)))

        with it("should leave both its lists in the page and on the graph, and no change in the log"):
            held = [self.page.node("UxContext", "context").get_fact(each) for each in ("notes", "invariants")]
            expect((self.page.text, held, self.page.nodes.graph.changes.after(0))).to(equal((_PAGE, self.lists, [])))
