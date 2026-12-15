"""BDD spec for StepPaths - the join from each act a screen's interaction keeps to the path of the When step it carries
out, written from the UX map into a ported page's script, so the page keys its step actions by the step's path and a
rename the node tools write into the UX map reaches the page on the next render."""

import json
import sys
from pathlib import Path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

import cdd_guidance.practices  # noqa: F401  (registers the practices with PRACTICE_CATALOGUE)
from cdd_guidance.practices.ux.model.claude_design.step_paths import StepPaths
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SCENARIO = "sell-books/fill-cart/add-book-to-cart/add-one-book"
_OTHER = "sell-books/fill-cart/add-book-to-cart/add-two-books"


def _interaction(name: str, scenario: str, act: str, example_states: dict = None) -> dict:
    return {"type": "Interaction", "name": name, "trigger": name, "effect": "", "destination": None,
            "pair": {"when": f"[Add Book To Cart › Add one book › {name}](#{scenario}/step-2)",
                     "thens": [f"[Add Book To Cart › Add one book › the cart holds it](#{scenario}/step-3)"]},
            "state": {"act": act}, **({"examples": example_states} if example_states else {})}


_UX_MAP = {"name": "shop", "screens": [
    {"type": "Screen", "name": "Cart", "slug": "cart", "shows_scenarios": [f"[Add Book To Cart › Add one book](#{_SCENARIO})"],
     "regions": [{"type": "Region", "name": "Book", "controls": [
         {"type": "Control", "name": "Add", "interactions": [_interaction("the Customer adds two", _OTHER, "add-two")]}]}],
     "interactions": [_interaction("the Customer adds a book", _SCENARIO, "add-one", {"row-1": {"act": "add-one-row"}})]},
]}

_PAGE = "\n".join([
    "<script>",
    "const GIVEN_ACTIONS = " + json.dumps({_SCENARIO: [["reset"]], "sell-books/old-name/gone-scenario": [["reset"]]}) + ";",
    "const STEP_ACTIONS = " + json.dumps({f"{_SCENARIO}/step-2": [["reset"]], f"{_OTHER}/step-2": [["reset"]],
                                          "sell-books/old-name/gone-scenario/step-2": [["reset"]]}) + ";",
    "const STEP_PATHS = {};",
    "</script>",
])


with description("the paths of the When steps a page's acts carry out"):
    with before.each:
        self.paths = StepPaths.from_map(JsonUxMap.create().parse(json.dumps(_UX_MAP)))
        self.written = self.paths.written_into(_PAGE)

    with it("should join each act a screen's interaction keeps to the path of its When"):
        expect(self.written).to(contain(f'"add-one": "{_SCENARIO}/step-2"'))

    with it("should join each act a control's interaction keeps to the path of its When"):
        expect(self.written).to(contain(f'"add-two": "{_OTHER}/step-2"'))

    with it("should join the act an outline row keeps to the path of its interaction's When"):
        expect(self.written).to(contain(f'"add-one-row": "{_SCENARIO}/step-2"'))

    with it("should leave a page whose script holds no step paths line as it was"):
        expect(self.paths.written_into("<p>no script</p>")).to(equal("<p>no script</p>"))

    with context("with a page keyed by the paths its acts' Whens had before their story was renamed"):
        with before.each:
            renamed = "sell-books/fill-cart/put-book-in-cart/add-one-book"
            page = "\n".join([
                "const GIVEN_ACTIONS = " + json.dumps({renamed: [["givens"]]}) + ";",
                "const STEP_ACTIONS = " + json.dumps({f"{renamed}/step-2": [["adds"]]}) + ";",
                "const STEP_PATHS = " + json.dumps({"add-one": f"{renamed}/step-2"}) + ";"])
            self.rekeyed = self.paths.written_into(page)

        with it("should key the step's actions by the path the UX map links its When by now"):
            expect(self.rekeyed).to(contain("const STEP_ACTIONS = " + json.dumps({f"{_SCENARIO}/step-2": [["adds"]]}) + ";"))

        with it("should key the scenario's Givens by the path the UX map links its When's scenario by now"):
            expect(self.rekeyed).to(contain("const GIVEN_ACTIONS = " + json.dumps({_SCENARIO: [["givens"]]}) + ";"))

        with it("should leave nothing stale"):
            expect(self.paths.stale_in(self.rekeyed)).to(be_empty)

    with it("should name each step the page keys actions by that no interaction of the UX map carries out"):
        expect(self.paths.stale_in(_PAGE)).to(contain("STEP_ACTIONS sell-books/old-name/gone-scenario/step-2"))

    with it("should name each scenario the page keys Givens by that no screen of the UX map links"):
        expect(self.paths.stale_in(_PAGE)).to(contain("GIVEN_ACTIONS sell-books/old-name/gone-scenario"))

    with it("should hold a scenario the page keys Givens by that a screen links as current"):
        expect(self.paths.stale_in(_PAGE)).not_to(contain(f"GIVEN_ACTIONS {_SCENARIO}"))

    with it("should name nothing on a page that keys no actions"):
        expect(self.paths.stale_in("<p>no script</p>")).to(be_empty)

    with context("with a page and a folder holding another, copied into a canvas version"):
        with before.each:
            self.folder = SPEC_FOLDERS.temporary()
            project = Path(self.folder.name)
            self.page = project / "screens" / "GuidancePage.dc.html"
            self.view = project / "screens" / "guidance-page" / "PaneView.dc.html"
            for path, text in ((self.page, _PAGE), (self.view, "<p>no tokens</p>")):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
            self.copies = [self.page, project / "screens" / "guidance-page"]
            self.wrote = self.paths.write_into(self.copies)

        with after.each:
            self.folder.cleanup()

        with it("should write the step paths line into the copied page"):
            expect(self.page.read_text(encoding="utf-8")).to(equal(self.written))

        with it("should answer only the pages it wrote"):
            expect(self.wrote).to(equal([self.page]))

        with it("should name the stale keys of every copied page by the page"):
            expect(self.paths.stale_in_pages(self.copies)).to(equal([
                "GuidancePage.dc.html keys GIVEN_ACTIONS sell-books/old-name/gone-scenario, which the UX map no longer links",
                "GuidancePage.dc.html keys STEP_ACTIONS sell-books/old-name/gone-scenario/step-2, which the UX map no longer links"]))
