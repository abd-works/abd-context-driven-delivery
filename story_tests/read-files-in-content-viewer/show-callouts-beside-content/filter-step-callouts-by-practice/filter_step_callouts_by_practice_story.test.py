from __future__ import annotations

from expects import equal, expect, have_key

from space.kanban.board_project_examples import open_board_project
from space.kanban.graph_view_examples import (
    STEP_LISTED,
    STEP_STORY,
    STEP_STORY_WHEN_LINE,
    seed_checkout_flow_with_graph_files,
    session_of,
)
from story_test import but_, given, scenario, story, then, when
from space.session.spec_support.guidance_presses import press

STEP_STORY_THEN_LINE = 17


def callouts_by_line(steps: list[dict]) -> dict[int, list[str]]:
    """What each step carries, by the step's line, as the guidance page reads it: the names it invokes, then those it observes."""
    return {step["line"]: [callout["target"]["node"]["name"] for callout in step["callouts"]] for step in steps}


# Epic: Show Callouts Beside Content
# Orders: 0.14.3.3

# Story: Filter Step Callouts By Practice
# Actor: Files App
with story("Filter Step Callouts By Practice"):
    with scenario("A step keeps what it reaches in the files of the practices on"):
        with given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET in ticket_story_examples.py, the examples file Stories declares"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            session_of(self).graph_trees()
        with when("the Person views the shared story test with Clean Engineering turned off"):
            press(session_of(self), "practice", "clean_engineering")
            steps = self.data_of(session_of(self).file(path=STEP_STORY, rules=True, follows_selection=True))["steps"]
            self.reached = callouts_by_line(steps)
        with then("the Then's line carries CHECKOUT_TICKET"):
            expect(self.reached.get(STEP_STORY_THEN_LINE)).to(equal(["CHECKOUT_TICKET"]))
        with but_("the When's line carries nothing, since ticket.py is Clean Engineering's"):
            expect(self.reached).not_to(have_key(STEP_STORY_WHEN_LINE))
