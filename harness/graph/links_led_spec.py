"""A node a node tool renames or moves, and every node under it, keeps every link that reaches it: each link held in
another file, of any practice, is led to the node's new path in the same edit, through its holder's own link edit, so
no file is left naming a path nobody is at (the person, 2026-12-15: "when you delete a step you need to remove any edges
to that step, regardless of the practice it's in, same for a move and add", and "it's not about those nodes, it's EVERY
NODE"). Before card 553fc9c6c837 each practice led them its own way, and some not at all."""

import json
import re
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import DETAILS, FILES as SHOP_FILES, SCENARIO, TOOLSETS as UX_TOOLSETS, ShopProject  # noqa: E402
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE as SHOP_MAP  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_UX = "cdd_guidance.practices.ux.model.nodes"
_DDD = "cdd_guidance.practices.ddd.model"
_SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
_UX_FILE = "ux/ux.json"
_MODEL = ".context/domain-model.md"
_STORY = "sell-books/fill-cart/add-book-to-cart"
_ADD_ONE, _ADD_TWO = f"{_STORY}/add-one-book", f"{_STORY}/add-two-books"
_PUT = "sell-books/fill-cart/put-book-in-cart"
_MODEL_TEXT = """# Domain Model

## Ordering | custom

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
+ << composition >> lines: CartLine[]
----
+ addBook(bookId: BookId): CartLine

#### CartLine <<Value Object>>

------
+ quantity: int
"""
_CART_LINE = "[CartLine](../../../.context/domain-model.md#cartline-value-object)"
_FILES = {
    MAP_FILE: "# (E) Sell Books\n## (E) Fill Cart\n### (S) Customer --> Add Book To Cart\n",
    _MODEL: _MODEL_TEXT,
    _SCENARIOS: (
        "# Sub-epic: Fill Cart\n\n## Story: Add Book To Cart\n\n"
        f"### Scenario: Add one book\n\n*Given* an empty cart\n*When* the Customer adds a book\n*Then* the cart holds one {_CART_LINE}\n\n"
        "### Scenario: Add two books\n\n*Given* an empty cart\n*When* the Customer adds two books\n*Then* the cart holds two lines\n"
    ),
    _UX_FILE: json.dumps({"name": "shop", "screens": [{
        "type": "Screen", "name": "Cart", "slug": "cart", "regions": [],
        "story_keys": [f"[Add Book To Cart](#{_STORY})"],
        "scenario_keys": [f"[Add Book To Cart › Add one book](#{_ADD_ONE})", f"[Add Book To Cart › Add two books](#{_ADD_TWO})"],
    }]}, indent=2),
}
_TOOLSETS = (
    f"{_UX}:Screen",
    f"{_DDD}.building_blocks:DomainClass",
    f"{_DDD}.nodes:Aggregate",
    f"{_DDD}.nodes:BoundedContext",
)


def _paths_linked(text: str) -> list[str]:
    """The path each link of text names, in its order."""
    return re.findall(r"\]\(#([^)]*)\)", text)


with description("a node a node tool renames or moves") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with description("a story a UX screen links, and its scenarios under it, renamed on the story map"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("story.rename", file=MAP_FILE, read_path=_STORY, name="Put Book In Cart")
            self.ux = self.project.text_of(_UX_FILE)

        with it("should lead the screen's links to the story and to each scenario under it to their new paths"):
            expect(_paths_linked(self.ux)).to(equal([_PUT, f"{_PUT}/add-one-book", f"{_PUT}/add-two-books"]))

        with it("should give each link the story's new name"):
            expect(json.loads(self.ux)["screens"][0]["scenario_keys"][1]).to(equal(f"[Put Book In Cart › Add two books](#{_PUT}/add-two-books)"))

    with description("a scenario a UX screen links, renamed in its scenarios file"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("scenario.rename", file=_SCENARIOS, read_path=_ADD_ONE, name="Add a single book")
            self.ux = self.project.text_of(_UX_FILE)

        with it("should lead the screen's link to the scenario to its new path, its sibling's as it was"):
            expect(_paths_linked(self.ux)).to(equal([_STORY, f"{_STORY}/add-a-single-book", _ADD_TWO]))

    with description("a DDD class a scenario's step links, renamed in the domain model"):
        with before.all:
            self.project = BoardsProject(_FILES, shown_first=_SCENARIOS, toolsets=_TOOLSETS)
            self.project.call_from_chat("domain-class.rename", file=_MODEL, read_path="ordering/cart/cart-line", name="CartItem")
            self.scenarios = self.project.text_of(_SCENARIOS)

        with it("should lead the step's link to the class's new heading"):
            expect(self.scenarios).to(contain("domain-model.md#cartitem-value-object)"))

    with description("a UX screen a nav component and a transition link, renamed in the same map"):
        with before.all:
            self.project = ShopProject()
            self.project.server.invoke("screen.rename", {"file": SHOP_MAP, "read_path": DETAILS, "name": "Book Page"})
            self.map = json.loads((self.project.root / SHOP_MAP).read_text(encoding="utf-8"))

        with it("should lead the nav component's link to the screen's new path"):
            expect([nav.get("destinations") for nav in self.map["nav_components"] if nav["name"] == "Top Nav"]).to(equal([[{"path": "book-list"}, {"path": "book-page"}]]))

    with description("a step whose removal gives the steps after it a new place, a UX screen linking those steps"):
        with before.all:
            scenarios = next(file for file in SHOP_FILES if file.endswith("_story.test.md"))
            self.project = BoardsProject(SHOP_FILES, shown_first=scenarios, toolsets=UX_TOOLSETS[:-2])
            self.project.call_from_chat("step.remove", file=scenarios, read_path=f"{SCENARIO}/step-1")
            self.map = self.project.text_of(SHOP_MAP)

        with it("should lead each link to a step after it to the step's new place"):
            expect(sorted(set(path.rsplit("/", 1)[-1] for path in _paths_linked(self.map) if path.startswith(f"{SCENARIO}/step")))).to(equal(["step-1", "step-2", "step-3", "step-4"]))

        with it("should lead the When of the screen's pair from step-2 to step-1"):
            expect(self.map).to(contain(f"(#{SCENARIO}/step-1)"))
