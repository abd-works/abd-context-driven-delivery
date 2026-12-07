"""The story explorer's class boxes in a real browser: the dock below the explorer, boxes opening to the right, folding,
and a box's width dragged with the mouse. The explorer is rendered from the linked-terms bookshop fixture and run with
the stand-in for Claude Design's runtime (explorer_in_browser.py); story_explorer_heavy_spec.py proves the same logic in
Node, and this proves where the browser draws it.

Scenarios: read_classes_in_class_boxes_story.test.md (Open A Step's Domain Term As Its Class Card, Open More Class Boxes To
The Right, with a chain of associations and a long class name, Fold A Class Box's Sections, Concepts And Members, Drag A Class Box Wider Or Narrower)."""

import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from expects import be_above, be_below, be_true, equal, expect
from mamba import after, before, context, description, it
from playwright.sync_api import sync_playwright

from explorer_in_browser import write_explorer_page
from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import CART_CARD, DOMAIN_MODEL, LINE_CARD, LinkedTermsProject

SHOWN_MILLISECONDS = 5000
# The explorer is never narrower than 1100px; a wider window shows the dock stop at its right-hand edge.
WIDTH = 1600
# A class box in the dock; a row of the story tree is an `sm-box` too.
BOX = ".sm-dock .sm-box"
# A class whose name is far longer than a box is wide, which Line associates, so it opens from Line's box.
LONG_NAME = "SubscriptionWithAVeryLongNameThatKeepsGoingAndGoingPastTheCardWidth"
LONG_CARD = f"ddd:Entity:.context/domain-model.md:{LONG_NAME}"


class LongNamedProject(LinkedTermsProject):
    """The bookshop with a Line that associates a class whose long name has no break in it."""

    domain_model = DOMAIN_MODEL.replace("+ price: Money", f"+ price: Money\n+ << association >> subscription: {LONG_NAME}") + f"""
#### {LONG_NAME} <<Entity>>

A subscription whose name runs past a card's width.

------
+ term: Months
"""

    def relate_members(self) -> "LongNamedProject":
        """The bookshop's member edges, and Line's subscription typed by the long-named class, so Line's box links it."""
        super().relate_members()
        subscription = self.graph.node("ddd:Property:.context/domain-model.md:subscription:Line")
        self.graph.edges.relate("hasType", subscription, self.graph.node(LONG_CARD))
        return self


class ExplorerInBrowser:
    """The bookshop's story explorer open in a headless browser WIDTH wide."""

    def __init__(self, project_kind: type = LinkedTermsProject) -> None:
        self._project = project_kind().relate_members()
        self._folder = Path(tempfile.mkdtemp(prefix="cdd-explorer-e2e-"))
        page_file = write_explorer_page(self._project.explorer(), self._folder, self._project.graph_script())
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch()
        self.page = self._browser.new_page(viewport={"width": WIDTH, "height": 800})
        self.page.goto(page_file.as_uri())
        self.page.wait_for_function("window.__drawn > 0", timeout=SHOWN_MILLISECONDS)

    def open_term(self, card: str) -> None:
        """Click the term naming card in a step of the story tree, as the Person does."""
        self.pick(self.page.locator(f'.sm-panel:not(.sm-dock) .sm-term[data-card="{card}"]').first)
        self.page.locator(f'.sm-card[data-box="{card}"]').wait_for(timeout=SHOWN_MILLISECONDS)

    def open_in_box(self, box: str, card: str) -> None:
        """Click the class card names inside box's box, as the Person follows an association."""
        self.box(box).locator(f'.sm-term[data-card="{card}"]').first.click()
        self.box(card).wait_for(timeout=SHOWN_MILLISECONDS)

    def box(self, card: str):
        return self.page.locator(f'.sm-card[data-box="{card}"]')

    def box_edge(self, card: str):
        return self.page.locator(f'.sm-box-resize[data-card="{card}"]')

    def in_sight(self, card: str) -> bool:
        """Whether card's box lies wholly within the dock's visible width."""
        return self.page.evaluate("""(key) => {
            const dock = document.querySelector('.sm-dock').getBoundingClientRect();
            const card = Array.from(document.querySelectorAll('.sm-card')).find((one) => one.getAttribute('data-box') === key).getBoundingClientRect();
            return card.left >= dock.left - 1 && card.right <= dock.right + 1; }""", card)

    def close_box(self, card: str) -> None:
        self.pick(self.box(card).locator(".sm-card-close"))

    def dock_width(self) -> int:
        return self.page.evaluate("document.querySelector('.sm-dock').clientWidth")

    def box_width(self) -> int:
        return round(self.page.locator(BOX).first.bounding_box()["width"])

    def _redrawn(self, act) -> None:
        """Do act, then wait for the page to draw what it changed, as it does on the next frame."""
        drawn = self.page.evaluate("window.__drawn")
        act()
        self.page.wait_for_function(f"window.__drawn > {drawn}", timeout=SHOWN_MILLISECONDS)

    def pick(self, locator) -> None:
        """Click locator and wait for the page to draw again."""
        self._redrawn(locator.click)

    def drag_edge(self, card: str, by: float) -> None:
        """Drag card's box's right-hand edge by pixels to the right, a negative number to the left."""
        edge = self.box_edge(card).bounding_box()
        start_x, y = edge["x"] + edge["width"] / 2, edge["y"] + 20
        self.page.mouse.move(start_x, y)
        self.page.mouse.down()
        self._redrawn(lambda: self.page.mouse.move(max(1, start_x + by), y, steps=5))
        self.page.mouse.up()

    def close(self) -> None:
        self._browser.close()
        self._playwright.stop()
        self._project.remove()
        shutil.rmtree(self._folder, ignore_errors=True)


with description("Story: Open A Step's Domain Term As Its Class Card") as self:
    with before.all:
        self.explorer = ExplorerInBrowser()
        self.explorer.open_term(CART_CARD)
        self.dock = self.explorer.page.locator(".sm-dock").bounding_box()
        self.tree = self.explorer.page.locator(".sm-panel:not(.sm-dock)").first.bounding_box()

    with after.all:
        self.explorer.close()

    with context("Scenario: A step's domain term opens its class box docked below the story explorer"):
        with it("Then Cart's class box opens in the dock below the story tree"):
            expect(self.dock["y"]).to(be_above(self.tree["y"] + self.tree["height"] - 1))

        with it("And the box is 360px wide"):
            expect(self.explorer.box_width()).to(equal(360))


with description("Story: Open A Step's Domain Term As Its Class Card, the class its own link names") as self:
    with before.all:
        self.explorer = ExplorerInBrowser()
        self.line_cart = self.explorer.page.locator(f'.sm-panel:not(.sm-dock) .sm-term[data-card="{LINE_CARD}"]', has_text="cart")
        self.explorer.pick(self.line_cart.first)
        self.explorer.box(LINE_CARD).wait_for(timeout=SHOWN_MILLISECONDS)

    with after.all:
        self.explorer.close()

    with context("Scenario: A step's term opens the class its own link names, though other steps link the word elsewhere"):
        with it("Then the cart a step links to Line opens Line's class box, and no box of Cart"):
            expect((self.explorer.box(LINE_CARD).count(), self.explorer.box(CART_CARD).count())).to(equal((1, 0)))

        with it("And the word said again in a step without a link is no term: the group of Thens holds four terms, not five"):
            terms = self.explorer.page.locator('.sm-panel:not(.sm-dock) .sm-row', has_text="no longer an empty cart").first.locator(".sm-term")
            expect(terms.count()).to(equal(4))


with description("Story: Open More Class Boxes To The Right") as self:
    with before.all:
        self.explorer = ExplorerInBrowser()
        self.explorer.open_term(CART_CARD)
        self.explorer.open_term(LINE_CARD)

    with after.all:
        self.explorer.close()

    with context("Scenario: Another term opens the next class box to the right"):
        with it("Then Line's class box opens to the right of Cart's, in line with it"):
            cart, line = self.explorer.box(CART_CARD).bounding_box(), self.explorer.box(LINE_CARD).bounding_box()
            expect((line["x"] > cart["x"] + cart["width"] - 1, round(line["y"]) == round(cart["y"]))).to(equal((True, True)))

    with context("Scenario: The boxes stop at the story explorer's right-hand edge"):
        with before.all:
            self.explorer.drag_edge(CART_CARD, WIDTH)

        with it("Then the boxes scroll inside the dock"):
            expect(self.explorer.page.evaluate("(() => { const dock = document.querySelector('.sm-dock'); return dock.scrollWidth > dock.clientWidth; })()")).to(be_true)

        with it("And the page stays as wide as the story explorer"):
            expect(self.explorer.page.evaluate("document.documentElement.scrollWidth")).to(equal(WIDTH))


with description("Story: Open More Class Boxes To The Right, along a chain of associations") as self:
    with before.all:
        self.explorer = ExplorerInBrowser(LongNamedProject)
        self.explorer.open_term(CART_CARD)
        self.explorer.open_in_box(CART_CARD, LINE_CARD)
        self.explorer.open_in_box(LINE_CARD, LONG_CARD)
        self.long = self.explorer.box(LONG_CARD)

    with after.all:
        self.explorer.close()

    with context("Scenario: A class two associations from the step opens its own box"):
        with it("Then Subscription's class box opens to the right of Line's"):
            line, long = self.explorer.box(LINE_CARD).bounding_box(), self.long.bounding_box()
            expect(long["x"]).to(be_above(line["x"] + line["width"] - 1))

    with context("Scenario: A box whose class has a long name keeps its close mark in sight"):
        with it("Then the box's close mark lies inside the box"):
            box, close = self.long.bounding_box(), self.long.locator(".sm-card-close").bounding_box()
            expect(close["x"] + close["width"]).to(be_below(box["x"] + box["width"] + 1))

        with it("And the name wraps inside the box, which does not scroll sideways"):
            expect(self.long.evaluate("(card) => card.scrollWidth <= card.clientWidth")).to(be_true)


with description("Story: Open More Class Boxes To The Right, past the dock's edge") as self:
    with before.all:
        self.explorer = ExplorerInBrowser()
        self.explorer.open_term(CART_CARD)
        self.explorer.drag_edge(CART_CARD, 1100)
        self.explorer.open_term(LINE_CARD)

    with after.all:
        self.explorer.close()

    with context("Scenario: A box opened past the dock's edge scrolls into sight"):
        with it("Then the dock scrolls to show Line's box"):
            expect(self.explorer.in_sight(LINE_CARD)).to(be_true)

        with it("And opening Cart again scrolls back to its box, where it is"):
            self.explorer.open_term(CART_CARD)
            expect((self.explorer.in_sight(CART_CARD), self.explorer.page.locator(BOX).count())).to(equal((True, 2)))


with description("Story: Fold A Class Box's Sections, Concepts And Members") as self:
    with before.all:
        self.explorer = ExplorerInBrowser()
        self.explorer.open_term(CART_CARD)
        self.cart = self.explorer.box(CART_CARD)

    with after.all:
        self.explorer.close()

    with context("Scenario: A class box's section folds and unfolds by its heading"):
        with it("Then picking the Examples heading folds it, marked ▸, and picking it again opens it, marked ▾"):
            heading = self.cart.locator(f'.sm-card-section[data-card="examples {CART_CARD}"]')
            self.explorer.pick(heading)
            folded = heading.inner_text()
            self.explorer.pick(heading)
            expect((folded.startswith("▸"), heading.inner_text().startswith("▾"))).to(equal((True, True)))

    with context("Scenario: A member starts folded to its line and unfolds to the notes under it"):
        with it("Then a member with lines under it starts folded, and picking it shows them"):
            member = self.cart.locator(".sm-member", has_text="▸").first
            before_count = self.cart.locator(".sm-member-detail").count()
            self.explorer.pick(member)
            expect((before_count, self.cart.locator(".sm-member-detail").count())).to(equal((0, 1)))

    with context("Scenario: A concept of the model folds and unfolds by its heading"):
        with it("Then picking a concept's heading hides its members"):
            members = self.cart.locator(".sm-member").count()
            self.explorer.pick(self.cart.locator(".sm-concept").first)
            expect(self.cart.locator(".sm-member").count()).to(be_below(members))


with description("Story: Drag A Class Box Wider Or Narrower") as self:
    with before.all:
        self.explorer = ExplorerInBrowser()
        self.explorer.open_term(CART_CARD)

    with after.all:
        self.explorer.close()

    with context("Scenario: Dragging a class box's right-hand edge sets its width"):
        with it("Then dragging the edge 140px right makes the box 140px wider"):
            width = self.explorer.box_width()
            self.explorer.drag_edge(CART_CARD, 140)
            expect(self.explorer.box_width() - width).to(equal(140))

        with it("And dragging it far left stops at 240px"):
            self.explorer.drag_edge(CART_CARD, -WIDTH)
            expect(self.explorer.box_width()).to(equal(240))

    with context("Scenario: Dragging a class box's edge past the dock stops at the dock's width"):
        with it("Then the box is no wider than the dock, its edge in sight"):
            self.explorer.drag_edge(CART_CARD, 3 * WIDTH)
            edge = self.explorer.box_edge(CART_CARD).bounding_box()
            expect((self.explorer.box_width() <= self.explorer.dock_width(), edge["x"] + edge["width"] <= WIDTH)).to(equal((True, True)))

        with it("And a box closed and opened again comes back 360px wide"):
            self.explorer.close_box(CART_CARD)
            self.explorer.open_term(CART_CARD)
            expect(self.explorer.box_width()).to(equal(360))
