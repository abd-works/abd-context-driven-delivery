from __future__ import annotations

from expects import equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.session_board_examples import (
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    ORDER_CLASS_LINES,
    ORDER_CLASS_TEXT,
    ORDER_FILE,
    ORDER_JUDGED_REPORT,
    seed_checkout_flow,
)
from story_test import and_, but_, given, pending, scenario, story, then, when

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Only the page folds a file as Monaco folds its language; the story's own words say so.
PAGE_FOLDS_ONLY = "only the page folds as Monaco folds the language: panel/apps/guidance_panel/knowledge-graph/knowledge-graph-pane.test.tsx"

# Seed: a markdown file whose # Checkout, on line 1, holds ## Place an order on line 3 and ## Pay on line 6, and whose
# code block on lines 8 to 10 holds a line that reads as a heading.
README = "README.md"
README_TEXT = "# Checkout\n\n## Place an order\nPick the books.\n\n## Pay\n\n```\n# not a heading\n```\nCard or invoice.\n"


# Epic: Fold And Mark Code In Source View
# Orders: 0.14.1.1

# Story: Fold Classes And Operations
# Actor: Person
# | Changed by the person on 2026-11-16 ("native expand collapse for class functions, heading levels in markdown etc like a real IDE"): the source view folds as Monaco folds the file's language, with or without Rules, in place of folds drawn by hand from the session's graph. Only the page folds, so these scenarios have no step in the Python story tiers; `panel/apps/guidance_panel/knowledge-graph/knowledge-graph-pane.test.tsx` holds them.
with story("Fold Classes And Operations"):
    with scenario("Fold the file's class, its operations and their blocks"):
        pending(PAGE_FOLDS_ONLY)
        with given("checkout-flow's session holds *order.py*, its class *Order* on lines 5 to 41, its operation *place* on lines 12 to 14, and the *if* on line 13"):
            raise NotImplementedError
        with when("the Person views *order.py*"):
            raise NotImplementedError
        with then("the source view offers a fold of *Order*, of *place* and of the *if*, each at its first line, as an IDE does"):
            raise NotImplementedError
    with scenario("Fold a markdown file by its headings"):
        with given("checkout-flow's session holds *README.md*, whose *# Checkout* holds *## Place an order* and *## Pay*"):
            open_board_project(self)
            seed_checkout_flow(self)
            self.project.seed_file(README, README_TEXT)
        with when("the Person views *README.md*"):
            opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.file(path=README, folds=True))
            self.sections = [(fold["name"], fold["range"]["start_line"], fold["range"]["end_line"]) for fold in opened["folds"] if fold["kind"] == "section"]
        with then("the source view offers a fold of each heading over its section, *# Checkout* over both of the others"):
            expect(self.sections).to(equal([("checkout", 1, 11), ("place-an-order", 3, 4), ("pay", 6, 11)]))
        with but_("a heading inside a code block folds nothing"):
            expect([name for name, _start, _end in self.sections if name == "not-a-heading"]).to(equal([]))
    with scenario("Fold the file with Folds on and Rules off"):
        with given("checkout-flow's session holds *order.py*"):
            open_board_project(self)
            seed_checkout_flow(self)
        with and_("checkout-flow's graph places the class *Order* on lines 5 to 41 of *order.py*, and found *vocabulary-traces-to-source* broken on lines 12 to 14"):
            self.project.seed_file(ORDER_FILE, ORDER_CLASS_TEXT)
            self.project.seed_report(CHECKOUT_FLOW, ORDER_JUDGED_REPORT)
        with when("the Person views *order.py* with Folds on and Rules off"):
            self.opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE, folds=True))
        with then("the viewer offers a fold of *Order* over lines 5 to 41, and a fold of *place* over lines 12 to 14"):
            folds = [(fold["name"], fold["kind"], fold["range"]["start_line"], fold["range"]["end_line"]) for fold in self.opened["folds"]]
            expect(folds).to(equal([("Order", "class", *ORDER_CLASS_LINES), ("place", "block", 12, 14)]))
        with and_("it marks no broken rule"):
            expect(self.opened["violations"]).to(equal([]))
