from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import STORY_MAP, GuidancePageProject, write_checkout_flow
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Work In A Session
# The panel's three buttons and the panes drawing each answer is proven in guidance-page.test.tsx; the steps here make the
# calls the page makes.

ORDER = "src/order.py"


def open_at_discovery() -> GuidancePageProject:
    """checkout-flow with Stories and Clean Engineering on and only Discovery chosen: its story map, which Discovery
    writes, and src/order.py, which it does not."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    page.press("practice", "ddd")
    page.press("practice", "clean_engineering")
    page.write(ORDER, "class Order:\n    def count(self) -> int:\n        return 0\n")
    return page


# Story: List Session Files
# Actor: Person
with story("List Session Files"):
    with scenario("Start on Session files in every pane"):
        with given("nobody chose which files checkout-flow's panes show, and only Discovery is chosen"):
            self.page = open_at_discovery()
        with when("the Person opens the guidance page"):
            self.files = self.page.files_listed()
            self.shown = self.page.nodes_drawn()
        with then("the guidance panel shows Session files chosen"):
            expect(self.page.guidance()["files_shown"]).to(equal("session"))
        with and_("the File Explorer lists the story map, which Discovery writes"):
            expect(self.files).to(contain(STORY_MAP))
        with but_("not src/order.py, which it does not"):
            expect(self.files).not_to(contain(ORDER))
        with and_("the Knowledge Graph app does not show the class Order"):
            expect([name for _, name in self.shown]).not_to(contain("Order"))

    with scenario("Show all files in every pane"):
        with given("only Discovery is chosen, so neither pane shows src/order.py"):
            self.page = open_at_discovery()
        with when("the Person presses All files in the guidance panel"):
            self.page.press("files", "all")
            self.files = self.page.files_listed()
            self.shown = self.page.nodes_drawn()
        with then("the File Explorer lists src/order.py and the story map"):
            expect(self.files).to(contain(ORDER, STORY_MAP))
        with and_("the Knowledge Graph app shows the class Order"):
            expect([name for _, name in self.shown]).to(contain("Order"))

    with scenario("Keep the files chosen after a reload"):
        with given("the Person chose All files in the guidance panel"):
            self.page = open_at_discovery()
            self.page.press("files", "all")
        with when("the Person loads the page again"):
            self.guidance = self.page.guidance()
        with then("the guidance panel shows All files chosen"):
            expect(self.guidance["files_shown"]).to(equal("all"))
