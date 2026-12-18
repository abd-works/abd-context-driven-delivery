from __future__ import annotations

from expects import contain, equal, expect
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import (
    CHECKOUT_FLOW_READING_NO_CODE,
    STORY_MAP,
    STEP_STORY_THEN,
    SCENARIOS,
    SCENARIOS_GIVEN_LINE,
    SHARED_STORY,
    STEP_LISTED,
    STEP_STORY,
    STEP_STORY_GIVEN_LINE,
    STEP_STORY_WHEN_CALL_LINE,
    TICKET_EXAMPLES,
    TICKET_EXAMPLES_CONSTANT_LINE,
    TICKET_CODE,
    WITH_LISTED,
    WITH_STORY,
    node_id_of,
    opened_entries,
    seed_checkout_flow_with_graph_files,
    session_of,
)

from space.kanban.practice_explorer_examples import open_board_project
from story_test import and_, background, but_, given, pending, scenario, story, then, when


def related_entries(world, step: str, kind: str, paths: list[str] = STEP_LISTED) -> list[dict]:
    """The entries an edge of kind puts below step, in the trees of the files at paths, step's branch opened as the page
    opens it."""
    opened = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, step, paths), paths=paths))
    return [child for child in opened["children"] if (child["edge"] or {}).get("kind") == kind]


def related_under(world, step: str, kind: str, paths: list[str] = STEP_LISTED) -> list[str]:
    """The names of the entries an edge of kind puts below step."""
    return [node_sent(child)["name"] for child in related_entries(world, step, kind, paths)]


# Epic: Explore Content With Practice Explorer
# Orders: 0.10.0.2

# Story: Link To Other Nodes In Open Practice Explorer
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Link To Other Nodes In Open Practice Explorer"):
    with scenario("Selecting a step opens its scenarios file at the step's line"):
        with given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the Given step a ticket on the board"):
            listed = [STORY_MAP, SCENARIOS]
            # Delete Ticket holds the scenarios of its story tests too, each with a Given of the same words; the Person selects
            # the one its scenarios file holds.
            given = next(node_sent(entry)["node_id"] for entry, _above in opened_entries(self, listed) if node_sent(entry)["name"] == "given a ticket on the board" and f":{SCENARIOS}:" in node_sent(entry)["node_id"])
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=given, paths=listed))
            self.lines = [(found["path"], found["start_line"]) for found in ranges]
        with then("the scenarios file opens at the Given's own line"):
            expect(self.lines).to(equal([(SCENARIOS, SCENARIOS_GIVEN_LINE)]))
    with scenario("Selecting a scenario in a Python story test spans its whole function"):
        with given("the Files app shows the Stories tree of Remove Tickets' shared story test"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the scenario a ticket is deleted"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "a ticket is deleted", [SHARED_STORY]), paths=[SHARED_STORY]))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("the shared story test opens at lines 7 to 15, its decorator through the last line of its function"):
            expect(self.lines).to(equal([(SHARED_STORY, 7, 15)]))
    with scenario("Selecting a step in a Python story test spans its whole function"):
        with given("the Files app shows the Stories tree of Remove Tickets' shared story test"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the Given step a ticket on the board"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "given a ticket on the board", [SHARED_STORY]), paths=[SHARED_STORY]))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("the shared story test opens at lines 9 to 11, the Given's decorator through its function"):
            expect(self.lines).to(equal([(SHARED_STORY, 9, 11)]))
    with scenario("Selecting a scenario opens only its own lines, not the examples module its example comes from"):
        with given("the Files app shows the Stories tree of Delete Ticket's story test, whose Then observes CHECKOUT_TICKET from the examples module"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the scenario a ticket on the board is deleted"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "a ticket on the board is deleted", STEP_LISTED), paths=STEP_LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("only the story test opens, at lines 7 to 19, its decorator through its Then"):
            expect(self.lines).to(equal([(STEP_STORY, 7, 19)]))
    with scenario("Selecting a step whose words its scenario's name holds opens only the step's function"):
        with given("the Files app shows the Stories tree of Delete Ticket's story test, whose scenario a ticket on the board is deleted holds the words of its Given a ticket on the board"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the Given step a ticket on the board"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "given a ticket on the board", STEP_LISTED), paths=STEP_LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("only the story test opens, at lines 9 to 11, the Given's decorator through its function"):
            expect(self.lines).to(equal([(STEP_STORY, STEP_STORY_GIVEN_LINE, STEP_STORY_GIVEN_LINE + 2)]))
    with scenario("Selecting a story in a Python story test spans its scenarios"):
        with given("the Files app shows the Stories tree of Remove Tickets' shared story test"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person selects the story Delete Ticket"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "Delete Ticket", [SHARED_STORY]), paths=[SHARED_STORY]))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("the shared story test opens at lines 7 to 22, its first scenario through its last"):
            expect(self.lines).to(equal([(SHARED_STORY, 7, 22)]))
    with scenario("A step in a Python story test invokes only the code it tests, never the test's own functions"):
        with given("the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Given calls its seed ticket_on_board, whose When calls Ticket.delete, and whose Then calls the file's own helper ticket_left"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens the Given, the When and the Then"):
            self.given = related_under(self, "given a ticket on the board", "invokes")
            self.when = related_under(self, "when the Person deletes it", "invokes")
            self.then = related_under(self, STEP_STORY_THEN, "invokes")
        with then("the When shows an invokes group holding delete, Ticket's operation in Clean Engineering"):
            expect(self.when).to(equal(["delete"]))
        with but_("the Given and the Then show no invokes group, since the seed and the helper are the story test's own code"):
            expect((self.given, self.then)).to(equal(([], [])))
    with scenario("Selecting an operation a step invokes opens just that operation"):
        with given("the Files app shows the Stories tree of Delete Ticket's Python shared story test, its When opened to the invokes group holding delete"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            self.invoked = related_entries(self, "when the Person deletes it", "invokes")
            expect([node_sent(entry)["name"] for entry in self.invoked]).to(equal(["delete"]))
        with when("the Person selects delete"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_sent(self.invoked[0])["node_id"], paths=STEP_LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("ticket.py opens at lines 8 to 9, delete's own lines"):
            expect(self.lines).to(contain((TICKET_CODE, 8, 9)))
        with but_("the shared story test, whose When invokes delete, does not open"):
            expect(self.lines).to(equal([(TICKET_CODE, 8, 9)]))
    with scenario("Selecting an example a step observes opens its definition"):
        with given("the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET, imported from ticket_story_examples.py"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            expect(related_under(self, STEP_STORY_THEN, "observes")).to(equal(["CHECKOUT_TICKET"]))
        with when("the Person selects CHECKOUT_TICKET in the Then's observes group"):
            ranges = self.data_of(session_of(self).graph_node_ranges(node_id=node_id_of(self, "CHECKOUT_TICKET", STEP_LISTED), paths=STEP_LISTED))
            self.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]
        with then("ticket_story_examples.py opens at line 5, where CHECKOUT_TICKET is defined"):
            expect(self.lines).to(contain((TICKET_EXAMPLES, TICKET_EXAMPLES_CONSTANT_LINE, TICKET_EXAMPLES_CONSTANT_LINE)))
        with but_("the shared story test, whose Then observes it, does not open"):
            expect([path for path, _start, _end in self.lines]).to(equal([TICKET_EXAMPLES]))
    with scenario("A story test's callouts sit on the step that invokes them"):
        with given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose docstring names the class Ticket"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
            session_of(self).graph_trees(paths=STEP_LISTED)
        with when("the Person views the shared story test"):
            steps = self.data_of(session_of(self).file(path=STEP_STORY, rules=True))["steps"]
            self.callouts = [(callout["line"], callout["title"], callout["target"]["node"]["source"]["file"]) for step in steps for callout in step["callouts"] if callout["kind"] == "call"]
        with then("the line of the When that calls Ticket.delete carries a callout titled Ticket.delete, the operation it invokes"):
            expect(self.callouts).to(contain((STEP_STORY_WHEN_CALL_LINE, "Ticket.delete", TICKET_CODE)))
        with but_("the Given's line, calling only its seed, and the docstring's line carry none"):
            expect(self.callouts).to(equal([(STEP_STORY_WHEN_CALL_LINE, "Ticket.delete", TICKET_CODE)]))
    with scenario("A step in a with-block Python story test invokes the operation its block calls"):
        with given("the Files app shows the Stories tree of Archive Ticket's Python story test, whose `with when` block calls Ticket.delete on an object it holds"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self)
        with when("the Person opens the When"):
            self.when = related_under(self, "when the Person archives it", "invokes", WITH_LISTED)
        with then("the When shows an invokes group holding delete"):
            expect(self.when).to(equal(["delete"]))
    with scenario("A step's invokes are not judged while the session reads no Clean Engineering"):
        with given("checkout-flow works with Clean Engineering off, and Archive Ticket's Python story test's `with when` block calls Ticket.delete"):
            open_board_project(self)
            seed_checkout_flow_with_graph_files(self, CHECKOUT_FLOW_READING_NO_CODE)
        with when("the Person views the story test with the rules the whole working copy breaks"):
            self.violations = self.data_of(session_of(self).file(path=WITH_STORY, cross_file=True))["violations"]
        with then("the When carries no conforms-to-schema finding, since no operation is read for it to invoke"):
            found = [found["violation"]["message"] for found in self.violations if found["violation"]["rule"] == "conforms-to-schema"]
            expect([message for message in found if "'when the Person archives it'" in message]).to(equal([]))
