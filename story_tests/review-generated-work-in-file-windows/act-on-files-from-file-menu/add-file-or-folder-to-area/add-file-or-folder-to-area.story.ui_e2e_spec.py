"""Add File Or Folder To Area in a real browser, on the Files app served for real (files_app_browser.FilesStack): the twin
of ``space/guidance_panel/app/shared/files/file-menu.spec.ts``, which stubs the Files server. Here the file menu's Add to area
reaches the real cdd server, which reads the file into the session's real knowledge graph and keeps its nodes in
session.json.

Scenarios: act_on_files_from_file_menu_story.test.md, in act-on-files-from-file-menu."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from files_app_browser import GRAPH_READ_MILLISECONDS, SHOP_WORK, SHOWN_MILLISECONDS, STORY_MAP_FIDELITIES, FilesStack, all_files, folders_opened_to, menu_choice

PAY = "sell-books/fill-cart/pay"
SCENARIOS_FILE = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
PRIMARY, IMPACTED, DEPENDED_ON = "Primary area of change", "Areas impacted", "Areas depended on"


with description("Story: Add File Or Folder To Area") as self:
    with before.all:
        self.stack = FilesStack.on_a_shop()
        self.page = self.stack.open(SHOP_WORK, STORY_MAP_FIDELITIES)
        all_files(self.page)

    with after.all:
        self.stack.close()

    def entry_of(self, path: str):
        """The file bar's entry of the file or folder at path, its folders opened to it."""
        # A folder at the top of the project is listed from the start.
        if "/" in path:
            folders_opened_to(self.page, path)
        entry = self.page.locator(f'button.file-entry[title="{path}"], button.file-folder[title="{path}"]').first
        entry.wait_for(timeout=SHOWN_MILLISECONDS)
        return entry

    def added(self, path: str, area: str, said: str) -> None:
        """path added to area from its file menu, once the page says said."""
        self.entry_of(path).click(button="right")
        menu_choice(self.page, "Add to area").hover()
        self.page.get_by_role("menu", name="Add to area").get_by_role("menuitem", name=area).click()
        self.page.get_by_text(said, exact=True).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)

    def area(self, key: str) -> dict:
        record = self.stack.project / ".sessions" / SHOP_WORK / "session.json"
        return json.loads(record.read_text(encoding="utf-8")).get("filter", {}).get(key, {})

    with context("Scenario: Add a file to an area"):
        with before.all:
            # Given the session's areas impacted hold the story Pay, and shop/cart.py declares the class Cart
            # When the Person opens the file menu on shop/cart.py
            self.entry_of("shop/cart.py").click(button="right")
            menu_choice(self.page, "Add to area").hover()
            self.offered = self.page.get_by_role("menu", name="Add to area").get_by_role("menuitem").all_inner_texts()
            self.page.locator(".file-menu-backdrop").click(position={"x": 1500, "y": 850})
            # When the Person adds shop/cart.py to the areas impacted
            self.added("shop/cart.py", IMPACTED, "Cart added to Areas impacted")

        with it("Then the menu offers Add to area, with the three areas in that order"):
            expect(self.offered).to(equal([PRIMARY, IMPACTED, DEPENDED_ON]))

        with it("Then the areas impacted hold Pay, then Cart at shop/cart"):
            expect(self.area("areas_impacted")).to(equal({"stories": [PAY], "clean_engineering": ["shop/cart"]}))

        with context("Scenario: Keep what the area already holds once"):
            with it("Then the areas impacted hold Cart once, and the page says Cart is already in Areas impacted"):
                self.added("shop/cart.py", IMPACTED, "Cart is already in Areas impacted")
                expect(self.area("areas_impacted")["clean_engineering"]).to(equal(["shop/cart"]))

    with context("Scenario Outline: Add what a file or folder holds"):
        with before.all:
            # When the Person adds each file or folder to the primary area of change
            for path, said in (
                ("shop", "shop added to Primary area of change"),
                ("shop/orders.py", "Order and Refund added to Primary area of change"),
                (SCENARIOS_FILE, "Add one book added to Primary area of change"),
                (".context/story-map.md", "Sell Books added to Primary area of change"),
            ):
                self.added(path, PRIMARY, said)

        with it("Then the area holds the package, both classes, the scenario and the epic, and nothing under them on its own"):
            expect(self.area("primary_area_of_change")).to(equal({
                "clean_engineering": ["shop", "shop/order", "shop/refund"],
                "stories": ["sell-books/fill-cart/add-book/add-one-book", "sell-books"],
            }))

    with context("Scenario: Add a file the graph has not read yet"):
        with before.all:
            # Given the class Returns was written into shop/returns.py after the knowledge graph was last read
            (self.stack.project / "shop" / "returns.py").write_text("class Returns:\n    def take(self) -> bool:\n        return True\n", encoding="utf-8")
            self.added("shop/returns.py", DEPENDED_ON, "Returns added to Areas depended on")

        with it("Then the area holds the class Returns, at shop/returns"):
            expect(self.area("areas_depended_on")).to(equal({"clean_engineering": ["shop/returns"]}))

    with context("Scenario: Refuse a file the graph reads nothing from"):
        with before.all:
            self.held_before = self.area("areas_depended_on")
            self.added("docs/notes.md", DEPENDED_ON, "docs/notes.md was not added to Areas depended on: the knowledge graph reads nothing from it")

        with it("Then the areas depended on hold what they held before"):
            expect(self.area("areas_depended_on")).to(equal(self.held_before))

    with context("Scenario: Refuse a file deleted since it was listed"):
        with before.all:
            # Given shop/old_cart.py was deleted after the Files app listed it
            self.held_before = self.area("areas_impacted")
            entry = self.entry_of("shop/old_cart.py")
            (self.stack.project / "shop" / "old_cart.py").unlink()
            entry.click(button="right")
            menu_choice(self.page, "Add to area").hover()
            self.page.get_by_role("menu", name="Add to area").get_by_role("menuitem", name=IMPACTED).click()
            self.told = self.page.locator(".toast, .failure-band").filter(has_text="shop/old_cart.py was not added to Areas impacted").first
            self.told.wait_for(timeout=GRAPH_READ_MILLISECONDS)

        with it("Then the page says the file is not there"):
            expect("nothing at shop/old_cart.py" in self.told.inner_text()).to(equal(True))

        with it("Then the areas impacted hold what they held before"):
            expect(self.area("areas_impacted")).to(equal(self.held_before))
