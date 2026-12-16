"""Link To Other Nodes In Open Practice Explorer: the shared scenarios the Python tiers replay.

Scenarios: link_to_other_nodes_in_open_practice_explorer_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch-files-app-between-files-and-graph.story.shared.py, whose notes follow.

Switch Files App Between Files And Graph: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
switch_files_app_between_files_and_graph_story.test.md and, for what a selected node opens, story_tests/
review-generated-work-in-file-viewer/open-graph-nodes-in-files-app/open_graph_nodes_in_files_app_story.test.md.
Map: .context/story-map.md, (E) Switch Files App Between Files And Graph and (E) Open Graph Nodes In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`space/guidance_panel/app/shared/files/files-graph.spec.ts`), not here, because only the page
shows them: the file bar's Graph button, each tree drawn collapsed, the open file kept open, switching back to the files,
the practice toggles and the chat bar's dots narrowing the graph, files opening below the first, folds opening around the
selected nodes, and the page scrolling to them. The Thens below check what the session answers the page for each: the
practice trees of the files listed, and the lines a selected node covers in each file.
"""

from __future__ import annotations

from expects import equal, expect
from space.kanban.story_test import SharedStories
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

shared_stories = SharedStories("Link To Other Nodes In Open Practice Explorer")


def shared_story_lines(world, name: str) -> list[tuple[str, int, int]]:
    ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, name, [SHARED_STORY]), paths=[SHARED_STORY]))
    return [(found["path"], found["start_line"], found["end_line"]) for found in ranges]


def related_entries(world, step: str, kind: str, paths: list[str] = STEP_LISTED) -> list[dict]:
    """The entries an edge of kind puts below step, in the trees of the files at paths, step's branch opened as the page
    opens it."""
    opened = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, step, paths), paths=paths))
    return [child for child in opened["children"] if (child["edge"] or {}).get("kind") == kind]


def related_under(world, step: str, kind: str, paths: list[str] = STEP_LISTED) -> list[str]:
    """The names of the entries an edge of kind puts below step."""
    return [node_sent(child)["name"] for child in related_entries(world, step, kind, paths)]


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting a scenario in a Python story test spans its whole function")
def _(s):
    @s.given("the Files app shows the Stories tree of Remove Tickets' shared story test")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the scenario a ticket is deleted")
    def _(world):
        world.lines = shared_story_lines(world, "a ticket is deleted")

    @s.then("the shared story test opens at lines 7 to 15, its decorator through the last line of its function")
    def _(world):
        expect(world.lines).to(equal([(SHARED_STORY, 7, 15)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting a step in a Python story test spans its whole function")
def _(s):
    @s.given("the Files app shows the Stories tree of Remove Tickets' shared story test")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the Given step a ticket on the board")
    def _(world):
        world.lines = shared_story_lines(world, "given a ticket on the board")

    @s.then("the shared story test opens at lines 9 to 11, the Given's decorator through its function")
    def _(world):
        expect(world.lines).to(equal([(SHARED_STORY, 9, 11)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting a scenario opens only its own lines, not the examples module its example comes from")
def _(s):
    @s.given("the Files app shows the Stories tree of Delete Ticket's story test, whose Then observes CHECKOUT_TICKET from the examples module")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the scenario a ticket on the board is deleted")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "a ticket on the board is deleted", STEP_LISTED), paths=STEP_LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("only the story test opens, at lines 7 to 19, its decorator through its Then")
    def _(world):
        expect(world.lines).to(equal([(STEP_STORY, 7, 19)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting a step whose words its scenario's name holds opens only the step's function")
def _(s):
    @s.given("the Files app shows the Stories tree of Delete Ticket's story test, whose scenario a ticket on the board is deleted holds the words of its Given a ticket on the board")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the Given step a ticket on the board")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "given a ticket on the board", STEP_LISTED), paths=STEP_LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("only the story test opens, at lines 9 to 11, the Given's decorator through its function")
    def _(world):
        expect(world.lines).to(equal([(STEP_STORY, STEP_STORY_GIVEN_LINE, STEP_STORY_GIVEN_LINE + 2)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting a story in a Python story test spans its scenarios")
def _(s):
    @s.given("the Files app shows the Stories tree of Remove Tickets' shared story test")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the story Delete Ticket")
    def _(world):
        world.lines = shared_story_lines(world, "Delete Ticket")

    @s.then("the shared story test opens at lines 7 to 22, its first scenario through its last")
    def _(world):
        expect(world.lines).to(equal([(SHARED_STORY, 7, 22)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting a step opens its scenarios file at the step's line")
def _(s):
    @s.given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the Given step a ticket on the board")
    def _(world):
        listed = [STORY_MAP, SCENARIOS]
        # Delete Ticket holds the scenarios of its story tests too, each with a Given of the same words; the Person selects
        # the one its scenarios file holds.
        given = next(node_sent(entry)["node_id"] for entry, _above in opened_entries(world, listed) if node_sent(entry)["name"] == "given a ticket on the board" and f":{SCENARIOS}:" in node_sent(entry)["node_id"])
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=given, paths=listed))
        world.lines = [(found["path"], found["start_line"]) for found in ranges]

    @s.then("the scenarios file opens at the Given's own line")
    def _(world):
        expect(world.lines).to(equal([(SCENARIOS, SCENARIOS_GIVEN_LINE)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "A step in a Python story test invokes only the code it tests, never the test's own functions")
def _(s):
    @s.given("the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Given calls its seed ticket_on_board, whose When calls Ticket.delete, and whose Then calls the file's own helper ticket_left")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens the Given, the When and the Then")
    def _(world):
        world.given = related_under(world, "given a ticket on the board", "invokes")
        world.when = related_under(world, "when the Person deletes it", "invokes")
        world.then = related_under(world, STEP_STORY_THEN, "invokes")

    @s.then("the When shows an invokes group holding delete, Ticket's operation in Clean Engineering")
    def _(world):
        expect(world.when).to(equal(["delete"]))

    @s.then("the Given and the Then show no invokes group, since the seed and the helper are the story test's own code")
    def _(world):
        expect((world.given, world.then)).to(equal(([], [])))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting an operation a step invokes opens just that operation")
def _(s):
    @s.given("the Files app shows the Stories tree of Delete Ticket's Python shared story test, its When opened to the invokes group holding delete")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.invoked = related_entries(world, "when the Person deletes it", "invokes")
        expect([node_sent(entry)["name"] for entry in world.invoked]).to(equal(["delete"]))

    @s.when("the Person selects delete")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_sent(world.invoked[0])["node_id"], paths=STEP_LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("ticket.py opens at lines 8 to 9, delete's own lines, and the shared story test, whose When invokes it, does not open")
    def _(world):
        expect(world.lines).to(equal([(TICKET_CODE, 8, 9)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "Selecting an example a step observes opens its definition")
def _(s):
    @s.given("the Files app shows the Stories tree of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET, imported from ticket_story_examples.py")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        expect(related_under(world, STEP_STORY_THEN, "observes")).to(equal(["CHECKOUT_TICKET"]))

    @s.when("the Person selects CHECKOUT_TICKET in the Then's observes group")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "CHECKOUT_TICKET", STEP_LISTED), paths=STEP_LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("ticket_story_examples.py opens at line 5, where CHECKOUT_TICKET is defined, and the shared story test, whose Then observes it, does not open")
    def _(world):
        expect(world.lines).to(equal([(TICKET_EXAMPLES, TICKET_EXAMPLES_CONSTANT_LINE, TICKET_EXAMPLES_CONSTANT_LINE)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "A story test's callouts sit on the step that invokes them")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose docstring names the class Ticket")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).graph_trees(paths=STEP_LISTED)

    @s.when("the Person views the shared story test")
    def _(world):
        world.steps = world.data_of(session_of(world).file(path=STEP_STORY, rules=True))["steps"]

    @s.then("the line of the When that calls Ticket.delete carries a callout titled Ticket.delete, but the Given's line, calling only its seed, and the docstring's line carry none")
    def _(world):
        found = [(callout["line"], callout["title"], callout["target"]["node"]["source"]["file"]) for step in world.steps for callout in step["callouts"] if callout["kind"] == "call"]
        expect(found).to(equal([(STEP_STORY_WHEN_CALL_LINE, "Ticket.delete", TICKET_CODE)]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "A step in a with-block Python story test invokes the operation its block calls")
def _(s):
    @s.given("the Files app shows the Stories tree of Archive Ticket's Python story test, whose `with when` block calls Ticket.delete on an object it holds")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens the When")
    def _(world):
        world.when = related_under(world, "when the Person archives it", "invokes", WITH_LISTED)

    @s.then("the When shows an invokes group holding delete")
    def _(world):
        expect(world.when).to(equal(["delete"]))


@shared_stories.scenario("Link To Other Nodes In Open Practice Explorer", "A step's invokes are not judged while the session reads no Clean Engineering")
def _(s):
    @s.given("checkout-flow works with Clean Engineering off, and Archive Ticket's Python story test's `with when` block calls Ticket.delete")
    def _(world):
        seed_checkout_flow_with_graph_files(world, CHECKOUT_FLOW_READING_NO_CODE)

    @s.when("the Person views the story test with the rules the whole working copy breaks")
    def _(world):
        world.violations = world.data_of(session_of(world).file(path=WITH_STORY, cross_file=True))["violations"]

    @s.then("the When carries no conforms-to-schema finding, since no operation is read for it to invoke")
    def _(world):
        found = [found["violation"]["message"] for found in world.violations if found["violation"]["rule"] == "conforms-to-schema"]
        expect([message for message in found if "'when the Person archives it'" in message]).to(equal([]))
