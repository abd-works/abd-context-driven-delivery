from __future__ import annotations

from expects import equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.session_board_examples import (
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    ORDER_CLASS_TEXT,
    ORDER_FILE,
    ORDER_JUDGED_REPORT,
    ORDER_RULE,
    seed_checkout_flow,
)
from story_test import and_, given, scenario, story, then, when

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT


# Epic: Fold And Mark Code In Source View
# Orders: 0.14.1.3

# Story: Mark Lines A Broken Rule Names
# Actor: Person
with story("Mark Lines A Broken Rule Names"):
    with scenario("Mark the lines a broken rule names"):
        with given("checkout-flow's session holds *order.py*"):
            open_board_project(self)
            seed_checkout_flow(self)
        with and_("checkout-flow's graph found *vocabulary-traces-to-source* broken on lines 12 to 14 of *order.py*"):
            self.project.seed_file(ORDER_FILE, ORDER_CLASS_TEXT)
            self.project.seed_report(CHECKOUT_FLOW, ORDER_JUDGED_REPORT)
        with when("the Person views *order.py* with Rules turned on"):
            self.opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE, rules=True))
        with then("the source view marks lines 12 to 14 with *vocabulary-traces-to-source*: *EmptyCartError should say which cart and why*"):
            marked = [(found["violation"]["rule"], found["violation"]["message"], found["range"]["start_line"], found["range"]["end_line"]) for found in self.opened["violations"]]
            expect([mark for mark in marked if mark[0] == ORDER_RULE[0]]).to(equal([(*ORDER_RULE, 12, 14)]))
    with scenario("Browse a file with Rules off"):
        with given("checkout-flow's session holds *order.py*"):
            open_board_project(self)
            seed_checkout_flow(self)
        with and_("checkout-flow's graph found *vocabulary-traces-to-source* broken on lines 12 to 14 of *order.py*"):
            self.project.seed_report(CHECKOUT_FLOW, ORDER_JUDGED_REPORT)
        with when("the Person views *order.py* with Rules off"):
            self.opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE))
        with then("the source view shows *order.py* with no broken rules, folding only as its language folds"):
            expect([self.opened["folds"], self.opened["violations"]]).to(equal([[], []]))
