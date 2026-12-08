"""Render File As A Page in a real browser, on the Files app served for real (files_app_browser.FilesStack).

Scenarios: read_files_in_source_view_story.test.md, in read-files-in-source-view."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import OrderingMap
from files_app_browser import README, README_TEXT, SHOWN_MILLISECONDS, FilesStack
from space.kanban.graph_view_examples import BOARD_CODE


# Seed: one file of each form the page renders, beside board.py, and the text each reads.
RENDERED_FILES = {
    README: README_TEXT,
    str(Path(BOARD_CODE).with_name("page.html").as_posix()): "<h1>Checkout</h1><script>parent.hacked = 1</script>",
    str(Path(BOARD_CODE).with_name("cart.svg").as_posix()): '<svg xmlns="http://www.w3.org/2000/svg"><circle r="4"/><script>alert(1)</script></svg>',
    str(Path(BOARD_CODE).with_name("cart.json").as_posix()): '{"items":[1,2]}',
    str(Path(BOARD_CODE).with_name("broken.json").as_posix()): '{"items":',
}


# Seed: a UX mockup as the UX mockup fidelity writes it (HtmlUxMap, the ordering map of the UX format specs): Catalog,
# Cart and Cart - Saved screens, its Browse button going to the Cart, its Story Demo scripts named from
# /practices/ux/story-demo, and the story module and object module it names from its own folder, here beside it.
MOCKUP = str(Path(BOARD_CODE).with_name("ordering.html").as_posix())


MOCKUP_STORIES = str(Path(BOARD_CODE).with_name("stories").as_posix()) + "/place_order.js"


MOCKUP_OBJECTS = str(Path(BOARD_CODE).with_name("domain").as_posix()) + "/order.js"


MOCKUP_STORIES_TEXT = """import { scenario, story } from "/practices/ux/story-demo/play-dual-runner/story-test-core.js";
export function createBrowseProductCatalogStory(_mode) {
  story("Browse Product Catalog", () => {
    scenario("Products are listed", ({ given, expose }) => {
      let catalog = null;
      given("the catalog lists Products", () => { catalog = { products: [{ name: "Tiny Tales" }] }; });
      expose(() => ({ catalog }));
    });
  });
}
"""


MOCKUP_OBJECTS_TEXT = "export class Order {}\n"


def _seed_mockup(project: Path) -> None:
    (project / MOCKUP).write_text(HtmlUxMap.create().render(OrderingMap().build(UxMap.create())), encoding="utf-8")
    for path, text in ((MOCKUP_STORIES, MOCKUP_STORIES_TEXT), (MOCKUP_OBJECTS, MOCKUP_OBJECTS_TEXT)):
        (project / path).parent.mkdir(parents=True, exist_ok=True)
        (project / path).write_text(text, encoding="utf-8")


def _pressed(page, name: str) -> str | None:
    return page.get_by_role("button", name=name, exact=True).get_attribute("aria-pressed")


with description("Story: Render File As A Page") as self:
    with before.all:
        self.stack = FilesStack()
        for path, text in RENDERED_FILES.items():
            (self.stack.project / path).write_text(text, encoding="utf-8")

    with after.all:
        self.stack.close()

    with context("Scenario: Render a markdown file as the page it describes"):
        with before.all:
            self.page = self.stack.viewing(README)

        with after.all:
            self.page.close()

        with it("Then the Files app shows Checkout rendered as a heading, not as # Checkout"):
            heading = self.page.locator(".file-rendered").get_by_role("heading", name="Checkout", level=1)
            heading.wait_for(timeout=SHOWN_MILLISECONDS)
            expect((heading.count(), self.page.get_by_text("# Checkout").count())).to(equal((1, 0)))

        with it("And its Rendered toggle is pressed and its Source toggle is not"):
            expect((_pressed(self.page, "Rendered"), _pressed(self.page, "Source"))).to(equal(("true", "false")))

        with it("And a link to a file that is not there keeps the Files app where it is, README.md the one open file"):
            self.page.locator(".file-rendered a", has_text="cart").click()
            expect(self.page.locator("section.open-file").evaluate_all("files => files.map(file => file.getAttribute('aria-label'))")).to(equal([README]))

    with context("Scenario: Render each format the page can draw"):
        with before.all:
            self.pages = []

        with after.all:
            for page in self.pages:
                page.close()

        with it("Then page.html shows in a frame apart from the Files app, Checkout as its heading, its script reaching nothing outside it"):
            page = self.stack.viewing("space/kanban/page.html")
            self.pages.append(page)
            page.frame_locator("iframe.rendered-html").get_by_role("heading", name="Checkout").wait_for(timeout=SHOWN_MILLISECONDS)
            expect(page.evaluate("window.hacked === undefined")).to(equal(True))

        with it("And cart.svg shows its circle and no script"):
            page = self.stack.viewing("space/kanban/cart.svg")
            self.pages.append(page)
            drawing = page.locator(".file-rendered.rendered-svg")
            drawing.locator("circle").wait_for(state="attached", timeout=SHOWN_MILLISECONDS)
            expect(drawing.locator("script").count()).to(equal(0))

        with it('And cart.json is laid out two spaces to a level, "items": [ on its second line'):
            page = self.stack.viewing("space/kanban/cart.json")
            self.pages.append(page)
            laid_out = page.locator(".file-rendered.rendered-json pre")
            laid_out.wait_for(timeout=SHOWN_MILLISECONDS)
            expect(laid_out.inner_text().split(chr(10))[1]).to(equal('  "items": ['))

        with it("And broken.json shows its text and says it is not valid JSON"):
            page = self.stack.viewing("space/kanban/broken.json")
            self.pages.append(page)
            problem = page.locator(".rendered-problem")
            problem.wait_for(timeout=SHOWN_MILLISECONDS)
            expect((problem.inner_text().startswith("Not valid JSON"), page.locator(".file-rendered.rendered-json pre").inner_text())).to(equal((True, '{"items":')))

    with context("Scenario: Walk a generated UX mockup in its frame"):
        with before.all:
            _seed_mockup(self.stack.project)
            self.page = self.stack.viewing(MOCKUP)
            self.mockup = self.page.frame_locator("iframe.rendered-html")
            self.mockup.locator("#explorer-tree li").first.wait_for(timeout=SHOWN_MILLISECONDS)

        with after.all:
            self.page.close()

        with it("Then the Site Map Explorer lists the mockup's screens, which its Story Demo scripts drew"):
            expect([label.strip() for label in self.mockup.locator("#explorer-tree > li > .node-label").all_inner_texts()]).to(equal(["catalog", "cart", "cart-saved"]))

        with it("And pressing Browse <all> on the Catalog shows the Cart, by the page's own script"):
            self.mockup.get_by_role("button", name="Browse <all>").click()
            self.mockup.get_by_role("heading", name="Cart", exact=True).wait_for(timeout=SHOWN_MILLISECONDS)
            expect(self.mockup.locator(".screen:not([hidden]) h2").all_inner_texts()).to(equal(["Cart"]))

        with it("And pressing + zooms the mockup to 110%"):
            self.mockup.get_by_role("button", name="Zoom in").click()
            expect(self.mockup.get_by_role("button", name="Reset zoom").inner_text()).to(equal("110%"))

        with it("And Play next plays the story module the mockup names from its own folder, the Catalog's Products listing Tiny Tales"):
            self.mockup.get_by_role("button", name="Play next").click()
            products = self.mockup.locator('[data-bound-field="catalog.products"] [data-name]')
            products.first.wait_for(state="attached", timeout=SHOWN_MILLISECONDS)
            expect(products.evaluate_all("items => items.map(item => item.textContent.trim())")).to(equal(["Tiny Tales"]))

        with it("But nothing the mockup runs reaches the Files app, whose frame gives it no origin"):
            expect((self.page.locator("iframe.rendered-html").get_attribute("sandbox"), self.page.evaluate("window.hacked === undefined"))).to(equal(("allow-scripts", True)))
