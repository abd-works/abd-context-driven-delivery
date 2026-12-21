from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect

from guidance_page_project import STORY_MAP, GuidancePageProject, write_checkout_flow
from story_test import and_, given, pending, scenario, story, then, when

# Epic: Track And Sync Changes In Git
# The panel's button and the panes drawing each answer is proven in guidance-page.test.tsx; the steps here make the calls
# the page makes. The Story UI and the Story Explorer are no panes of the page yet, so their steps wait for them.

ORDER = "src/order.py"
CART = "src/cart.py"
STORY_UI_NOT_NARROWED = (
    "Not built: the Story UI reads the stage's node types from the guidance page (FramingPage) but not the files the panel "
    "chooses, so with Changes on it still draws every story; the Story Explorer is no pane of the page."
)


def open_with_changes() -> GuidancePageProject:
    """checkout-flow with Stories and Clean Engineering on in every stage, src/order.py and the story map changed since its
    last commit, and src/stock.py unchanged."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    page.press("practice", "ddd")
    page.press("practice", "clean_engineering")
    page.press("stage", "discovery")
    for path, name in ((ORDER, "Order"), ("src/stock.py", "Stock")):
        page.write(path, f"class {name}:\n    def count(self) -> int:\n        return 0\n")
    page.commit()
    page.write(ORDER, "class Order:\n    def count(self) -> int:\n        return 1\n")
    page.write(STORY_MAP, "# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Customer --> Add Book\n\n### (S) Customer --> Remove Book\n")
    return page


# Story: View Changes In Panel
# Actor: Person
with story("View Changes In Panel"):
    with scenario("The panel counts the session's changed files"):
        with given("the session checkout-flow changed src/order.py and .context/story-map.md since its last commit"):
            self.page = open_with_changes()
        with when("the guidance panel shows the session checkout-flow"):
            self.guidance = self.page.guidance()
        with then("its Changes button shows 2, the number of files changed since the last commit"):
            expect(self.guidance["change_count"]).to(equal(2))

    with scenario("Show only the changes in every pane"):
        with given("the session checkout-flow changed src/order.py and .context/story-map.md since its last commit"):
            self.page = open_with_changes()
        with when("the Person presses Changes on the guidance panel"):
            self.guidance = self.page.press("files", "changes")
            self.files = self.page.files_listed()
            self.shown = self.page.nodes_drawn()
        with then("the File Explorer lists only src/order.py and .context/story-map.md"):
            expect(self.files).to(equal([STORY_MAP, ORDER]))
        with and_("the Story UI and the Story Explorer show only the stories whose lines changed"):
            pending(STORY_UI_NOT_NARROWED)
        with and_("the Changes button shows it is on"):
            expect(self.guidance["files_shown"]).to(equal("changes"))
        with and_("the Knowledge Graph app shows only the nodes of the changed files"):
            names = [name for _, name in self.shown]
            expect([name for name in ("Add Book", "Remove Book", "Stock") if name in names]).to(equal(["Add Book", "Remove Book"]))

    with scenario("Show everything again"):
        with given("the Person turned Changes on"):
            self.page = open_with_changes()
            self.page.press("files", "changes")
        with when("the Person presses Changes again"):
            self.page.press("files", "changes")
            self.files = self.page.files_listed()
            self.shown = self.page.nodes_drawn()
        with then("every pane shows all its content again"):
            expect(("src/stock.py" in self.files, "Stock" in [name for _, name in self.shown])).to(equal((True, True)))

    with scenario("The count follows each new change"):
        with given("the guidance panel shows 2 changed files and waits for the next change"):
            self.page = open_with_changes()
            self.drawn = self.page.guidance()
        with when("the chat writes src/cart.py lines 3 to 8"):
            self.page.write(CART, "class Cart:\n    def total(self) -> int:\n        return 0\n")
            self.answered = self.page.guidance_after(self.drawn)
        with then("the Changes button shows 3"):
            expect(self.answered["change_count"]).to(equal(3))
