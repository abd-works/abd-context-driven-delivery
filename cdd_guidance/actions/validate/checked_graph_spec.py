"""BDD spec — the graph a validate call checks: the checkout's graph, loaded from its saved file and checked at the files
the call names, its nodes there written beside the call's reports and read back through SavedGraph.from_file."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.actions.validate.checked_fidelity import CheckedFidelity
from cdd_guidance.actions.validate.checked_graph import CheckedGraph, NamedToCheck
from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.throwaway_project import ThrowawayProject

# A class one of whose operations takes more parameters than the limit, and one that loads with no identity in hand.
_OVER_LIMIT = "class Cart:\n    def add(self, title, author, price, count, shelf, shop, day):\n        return title\n"
_WITHIN_LIMIT = "class Till:\n    def ring(self, cart):\n        return cart\n"


class CheckedShop:
    """A throwaway project of shop/cart.py, over the limit, and shop/till.py, within it, whose session's graph a validate
    call of practice's fidelity checks at paths."""

    def __init__(self, paths: list[str], files: dict[str, str] | None = None, practice: str = "clean_engineering", fidelity: str = "code") -> None:
        self.throwaway = ThrowawayProject()
        for name, text in (files or {"shop/cart.py": _OVER_LIMIT, "shop/till.py": _WITHIN_LIMIT}).items():
            (self.throwaway.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.throwaway.root / name).write_text(text, encoding="utf-8")
        self.session = ToolCall(project=self.throwaway.root).session
        self._checked = (practice, fidelity, paths)

    def checked(self) -> CheckedGraph:
        practice, fidelity, paths = self._checked
        guidance = self.session.practices[practice].guidance.fidelities.entries[fidelity]
        return CheckedGraph(self.session, [CheckedFidelity(self.session, guidance, in_areas=False)], NamedToCheck(paths=paths))

    def close(self) -> None:
        self.throwaway.close()


with description("a validate call's checked graph"):
    # Card 23b4b00b0916 and the person, 2026-12-16: one graph per checkout, loaded from its json, which a validate checks
    # at the files it names, never a graph file the call names.
    with context("that checks the session's graph at the files it names"):
        with before.all:
            self.shop = CheckedShop(["shop/cart.py"])
            self.saved = self.shop.session.graph.saved_file.path
            self.graph = self.shop.checked()
            self.files, self.rules = self.graph.files, [violation.rule for violation in self.graph.violations()]
            self.locations = sorted({violation.location for violation in self.graph.violations()})

        with after.all:
            self.shop.close()

        with it("should write what it checked beside the call's reports, not read the file the graph is saved in"):
            expect(self.files).not_to(equal([self.saved]))

        with it("should report what the check found broken"):
            expect(self.rules).to(contain("limit-operation-parameters"))

        with it("should report only what it found at the files it names"):
            expect(self.locations).to(equal(["shop/cart.py"]))

    with context("that checks a graph one of whose violations a person accepted"):
        with before.all:
            self.shop = CheckedShop(["shop/cart.py"])
            self.graph = self.shop.checked()
            self.accepted = next(violation for violation in self.graph.found() if violation.rule == "limit-operation-parameters")
            self.graph.session.accepted_violations.accept(self.accepted)

        with after.all:
            self.shop.close()

        with it("should leave the accepted violation out of the violations it reports"):
            expect([violation.rule for violation in self.graph.violations()]).not_to(contain("limit-operation-parameters"))

        with it("should name the accepted violation as accepted"):
            expect(self.graph.accepted()).to(equal([self.accepted]))

        with it("should still find it, so the session's history never records it as fixed"):
            expect([violation.rule for violation in self.graph.found()]).to(contain("limit-operation-parameters"))

        with it("should report it again once the acceptance is taken back"):
            self.graph.session.accepted_violations.reopen(self.accepted)
            expect([violation.rule for violation in self.graph.violations()]).to(contain("limit-operation-parameters"))


_STORY_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n"
_UNPLACED = (
    "# Sub-epic: Take Orders\n\n"
    "## Story: Gift Order\n\n#### Scenario: Gift one book\n\n*Given* a Customer\n*When* the Customer gifts a book\n*Then* the gift is sent\n\n"
    "## Story: Wrap Order\n\n#### Scenario: Wrap one book\n\n*Given* a Customer\n*When* the Customer wraps a book\n*Then* the book is wrapped\n"
)
_SCENARIOS = "story_tests/sell-books/take-orders/take_orders_story.test.md"


with description("a validate call's checked graph in a session that links its stories"):
    with before.all:
        self.shop = CheckedShop([_SCENARIOS], {".context/story-map.md": _STORY_MAP, _SCENARIOS: _UNPLACED}, practice="stories", fidelity="scenarios")
        session = self.shop.session
        session.graph.reads.open_files([self.shop.throwaway.root / _SCENARIOS])
        gift = next(node for node in session.graph.practices.named("stories").reading.in_graph.nodes("Story") if node.name == "Gift Order")
        session.keep_text(f"## Story: [Gift Order](#{gift.path})\n")
        self.found = self.shop.checked().found()

    with after.all:
        self.shop.close()

    with it("should keep a violation on a story it links"):
        expect(any("Gift Order" in violation.described for violation in self.found)).to(equal(True))

    with it("should leave out a violation on a story map node outside those stories, another increment's work"):
        expect(any("Wrap Order" in violation.described for violation in self.found)).to(equal(False))
