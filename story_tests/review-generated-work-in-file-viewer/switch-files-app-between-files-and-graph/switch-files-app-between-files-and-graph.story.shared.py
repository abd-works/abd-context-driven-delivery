"""Switch Files App Between Files And Graph: the shared scenarios the Python tiers replay.

Scenarios: story_tests/review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/
switch_files_app_between_files_and_graph_story.test.md and, for what a selected node opens, story_tests/
review-generated-work-in-file-viewer/open-graph-nodes-in-files-app/open_graph_nodes_in_files_app_story.test.md.
Map: .context/story-map.md, (E) Switch Files App Between Files And Graph and (E) Open Graph Nodes In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`harness/files_app/app/files/files-graph.spec.ts`), not here, because only the page
shows them: the file bar's Graph button, each tree drawn collapsed, the open file kept open, switching back to the files,
the practice toggles and the chat bar's dots narrowing the graph, files opening below the first, folds opening around the
selected nodes, and the page scrolling to them. The Thens below check what the session answers the page for each: the
practice trees of the files listed, and the lines a selected node covers in each file.
"""

from __future__ import annotations

from expects import contain, equal, expect

from space.kanban.story_test import SharedStories
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import (
    opened_entries,
    opened_entry_named,
    CHECKOUT_FLOW_READING_NO_CODE,
    LISTED,
    STORY_MAP,
    STEP_STORY_THEN,
    STORY_MAP_TEXT,
    RESTORE_TEST,
    SCENARIOS,
    SCENARIOS_GIVEN_LINE,
    SCENARIOS_THEN_LINE,
    KANBAN_MODEL,
    SHARED_STORY,
    STEP_LISTED,
    STEP_STORY,
    STEP_STORY_GIVEN_LINE,
    STEP_STORY_WHEN_CALL_LINE,
    STEP_STORY_WHEN_LINE,
    TICKET_EXAMPLES,
    TICKET_EXAMPLES_CONSTANT_LINE,
    STORY_MAP_DRAWIO,
    CODE_ONLY_SCENARIOS,
    seed_story_map_drawing,
    STORY_TEST,
    TICKET_CODE,
    WITH_LISTED,
    WITH_STORY,
    node_id_of,
    seed_checkout_flow_with_graph_files,
    session_of,
)

shared_stories = SharedStories("Switch Files App Between Files And Graph")

def names_in(world, paths: list[str]) -> list[str]:
    """Every node's name in the trees answered for paths, each branch opened as the page opens it."""
    return [node_sent(entry)["name"] for entry, _above in opened_entries(world, paths)]


def names_above(world, name: str, paths: list[str]) -> list[str]:
    """The names of the nodes above the node named name in the trees answered for paths, from its tree's root down."""
    return opened_entry_named(world, name, paths)[1]


def shared_story_lines(world, name: str) -> list[tuple[str, int, int]]:
    ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, name, [SHARED_STORY]), paths=[SHARED_STORY]))
    return [(found["path"], found["start_line"], found["end_line"]) for found in ranges]


# --- Open Story Test Lines From Graph Nodes -----------------------------------------------------------------------


def related_entries(world, step: str, kind: str, paths: list[str] = STEP_LISTED) -> list[dict]:
    """The entries an edge of kind puts below step, in the trees of the files at paths, step's branch opened as the page
    opens it."""
    opened = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, step, paths), paths=paths))
    return [child for child in opened["children"] if (child["edge"] or {}).get("kind") == kind]


def related_under(world, step: str, kind: str, paths: list[str] = STEP_LISTED) -> list[str]:
    """The names of the entries an edge of kind puts below step."""
    return [node_sent(child)["name"] for child in related_entries(world, step, kind, paths)]


READING_NOTE = "notes/reading.md"
READING_NOTE_TEXT = "See the [plain note](plain.md).\n"
PLAIN_NOTE = "notes/plain.md"
MISLINKED_NOTE = "notes/mislinked.md"
MISLINKED_NOTE_TEXT = "See the [swimlane](../space/kanban/.context/kanban-model.md#no-such-heading).\n"
# Seed: a note at the project's top that links to a file not there.
GONE_LINK_NOTE = "gone-link.md"
GONE_LINK_NOTE_TEXT = "See [what was here](nowhere/gone.md).\n"
# Interaction: the files the page lists with Clean Engineering turned off, and with it on.
STORIES_LISTED = [STORY_MAP, SCENARIOS]
STORIES_AND_CODE_LISTED = [STORY_MAP, SCENARIOS, TICKET_CODE, KANBAN_MODEL]
STEP_STORY_THEN_LINE = 17


def shown_callouts_of(world, path: str, paths: list[str] | None) -> list[tuple[int, str]]:
    """Each callout session.file answers for path with the files at paths listed: its line and the file it opens."""
    found = world.data_of(session_of(world).file(path=path, paths=paths))["callouts"]
    return [(callout["line"], callout["section"]["path"]) for callout in found]


def reached_by_steps(world, paths: list[str] | None = STEP_LISTED, node_filter: dict | None = None) -> dict[int, list[str]]:
    """What each step of Delete Ticket's shared story test carries, by the step's line, as session.file answers it for
    the files at paths and node_filter: the names it invokes, then those it observes."""
    steps = world.data_of(session_of(world).file(path=STEP_STORY, rules=True, paths=paths, node_filter=node_filter))["steps"]
    return {step["line"]: [callout["target"]["node"]["name"] for callout in step["callouts"]] for step in steps}


def seed_step_story_graph(world) -> None:
    """Seed: checkout-flow's files, and its graph read from Delete Ticket's shared story test and the code it reaches."""
    seed_checkout_flow_with_graph_files(world)
    session_of(world).graph_trees(paths=STEP_LISTED)


@shared_stories.scenario("Switch Files App To Graph View", "The graph view shows the practice trees of the listed files")  # id:st-7jtwfl id:sc-eo19y1
def _(s):
    @s.given("the Files app lists checkout-flow's Stories and Clean Engineering files")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, LISTED)

    @s.then("the file bar shows the Stories and Clean Engineering practice trees")
    def _(world):
        expect(world.names).to(contain("stories", "clean_engineering", "Delete Ticket", "Ticket", "Board"))


# --- Read Story Map Into Stories Tree -----------------------------------------------------------------------------


@shared_stories.scenario("Read Story Map Into Stories Tree", "The Stories tree holds the project's story map")  # id:st-a3qaea id:sc-2m2qhe
def _(s):
    @s.given("the project's .context holds checkout-flow's story map, and an old story map is left in harness/.context/stories")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, [STORY_MAP])

    @s.then("the Stories tree holds Delete Ticket, and none of the old story map's epics")
    def _(world):
        expect(("Delete Ticket" in world.names, "Run Old Layout" in world.names)).to(equal((True, False)))


@shared_stories.scenario("Read Story Map Into Stories Tree", "The Stories tree holds a story listed only by its story test in code")  # id:st-a3qaea id:sc-ebb9az
def _(s):
    @s.given("the Files app lists only the code formats, so of the Stories files only Delete Ticket's and Restore Ticket's story tests")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        # Delete Ticket's story tests in code are its with-block test and Remove Tickets' shared story test, which both
        # write a ticket is deleted; the session's whole graph places that scenario's Python in the shared one.
        world.names = names_in(world, [STORY_TEST, SHARED_STORY, RESTORE_TEST])

    @s.then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket from the story test's folders, with its scenario")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket", "a ticket is deleted"))

    @s.then("it holds Restore Ticket too, which has a story test but is not on the markdown map yet")
    def _(world):
        expect("Restore Ticket" in world.names).to(equal(True))


@shared_stories.scenario("Read Story Map Into Stories Tree", "A story map listed with a code story test keeps every epic of the map")  # id:st-a3qaea id:sc-jb896t
def _(s):
    @s.given("checkout-flow's story map holds Manage Tickets and Plan Releases, with Plan Releases' story Cut Release")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(STORY_MAP, STORY_MAP_TEXT + "(E) Plan Releases\n    (S) Person --> Cut Release\n")

    @s.and_("the Files app lists the story map with Delete Ticket's and Restore Ticket's story tests")
    def _(world):
        world.listed = [STORY_MAP, STORY_TEST, SHARED_STORY, RESTORE_TEST]

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, world.listed)

    @s.then("the Stories tree holds Manage Tickets and Plan Releases, with Cut Release, read from the story map")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Plan Releases", "Cut Release"))

    @s.then("Delete Ticket is the story map's story, holding the scenario its story test holds")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "Delete Ticket", world.listed), paths=world.listed))
        expect([found["path"] for found in ranges]).to(equal([STORY_MAP, STORY_TEST, SHARED_STORY]))

    @s.then("Restore Ticket, which only its story test holds, sits under Manage Tickets and Remove Tickets")
    def _(world):
        expect((names_above(world, "Restore Ticket", world.listed), world.names.count("Restore Ticket"))).to(equal((["stories", "Manage Tickets", "Remove Tickets"], 1)))


@shared_stories.scenario("Read Story Map Into Stories Tree", "A story map listed in markdown and drawio is read once, from its markdown")  # id:st-a3qaea id:sc-sd6uh3
def _(s):
    @s.given("the Files app lists checkout-flow's story map in markdown and in drawio")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(".context/story-map.drawio", world.project.root.joinpath(STORY_MAP).read_text(encoding="utf-8").replace("Manage Tickets", "Manage Tickets In Drawio"))

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, [STORY_MAP, ".context/story-map.drawio"])

    @s.then("the Stories tree holds Delete Ticket once, from the markdown")
    def _(world):
        expect((world.names.count("Delete Ticket"), "Manage Tickets In Drawio" in world.names)).to(equal((1, False)))


@shared_stories.scenario("Read Story Map Into Stories Tree", "The Stories tree holds a story's scenarios listed in markdown")  # id:st-a3qaea id:sc-fvylh4
def _(s):
    @s.given("the Files app lists only the markdown formats: checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, [STORY_MAP, SCENARIOS])

    @s.then("Delete Ticket holds its scenario and its steps from the scenarios file")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted", "given a ticket on the board"))


@shared_stories.scenario("Read Story Map Into Stories Tree", "A story map listed with only markdown chosen holds no scenario only code holds")  # id:st-a3qaea id:sc-itphfl
def _(s):
    @s.given("the Files app chooses only the markdown formats and lists checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).guidance.select(None, None, ["markdown"])

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, [STORY_MAP, SCENARIOS])

    @s.then("Delete Ticket holds the scenario its markdown holds")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted"))

    @s.then("none of the scenarios only its story tests in code hold")
    def _(world):
        expect([name for name in CODE_ONLY_SCENARIOS if name in world.names]).to(equal([]))


@shared_stories.scenario("Read Story Map Into Stories Tree", "A story map listed with only the diagram chosen holds the map alone")  # id:st-a3qaea id:sc-5azgvp
def _(s):
    @s.given("checkout-flow's story map is drawn in drawio beside its markdown")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        seed_story_map_drawing(world)

    @s.and_("the Files app chooses only the diagram formats and lists the story map's drawio")
    def _(world):
        session_of(world).guidance.select(None, None, ["diagram"])

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, [STORY_MAP_DRAWIO])

    @s.then("the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket")
    def _(world):
        expect(world.names).to(contain("Manage Tickets", "Remove Tickets", "Delete Ticket"))

    @s.then("holds no scenario")
    def _(world):
        expect([name for name in ("a ticket is deleted", *CODE_ONLY_SCENARIOS) if name in world.names]).to(equal([]))


@shared_stories.scenario("Read Story Map Into Stories Tree", "A story map listed with code chosen holds its scenarios and its story tests")  # id:st-a3qaea id:sc-uc9fbg
def _(s):
    @s.given("the Files app chooses the markdown and code formats and lists checkout-flow's story map, Delete Ticket's scenarios and its story tests in code")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        # The scenarios and the story tests are the Specification and Implementation stages' fidelities, which offer code.
        session_of(world).guidance.select(["specification", "implementation"], None, ["markdown", "code"])
        world.listed = [STORY_MAP, SCENARIOS, STORY_TEST, SHARED_STORY, STEP_STORY]

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, world.listed)

    @s.then("Delete Ticket holds the scenario its markdown holds and the scenarios only its story tests in code hold")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted", *CODE_ONLY_SCENARIOS))


@shared_stories.scenario("Read Story Map Into Stories Tree", "A story listed only by its story map holds its scenarios")  # id:st-a3qaea id:sc-62ywuw
def _(s):
    @s.given("the Files app lists only checkout-flow's story map, .context/story-map.md")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.but_("not Delete Ticket's scenarios file under story_tests")
    def _(world):
        pass

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.names = names_in(world, [STORY_MAP])

    @s.then("Delete Ticket holds its scenario and its steps, read from its scenarios file")
    def _(world):
        expect(world.names).to(contain("Delete Ticket", "a ticket is deleted", "given a ticket on the board"))


# --- Filter Graph Like The File List ------------------------------------------------------------------------------


@shared_stories.scenario("Filter Graph Like The File List", "The Changed button keeps only the nodes of changed files")  # id:st-vy5r3e id:sc-k5gyj0
def _(s):
    @s.given("the Files app shows checkout-flow's graph with Clean Engineering on")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person narrows the files to those the branch changed, so the file bar lists only ticket.py of the code")
    def _(world):
        world.names = names_in(world, [TICKET_CODE])

    @s.then("the Clean Engineering tree holds Ticket and its operations, but not Board")
    def _(world):
        expect(("Ticket" in world.names, "activate" in world.names, "Board" in world.names)).to(equal((True, True, False)))


# --- Open Several Files From Graph Nodes --------------------------------------------------------------------------


@shared_stories.scenario("Open Story Test Lines From Graph Nodes", "Selecting a scenario in a Python story test spans its whole function")  # id:st-ya7ijb id:sc-ew7ksq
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


@shared_stories.scenario("Open Story Test Lines From Graph Nodes", "Selecting a step in a Python story test spans its whole function")  # id:st-ya7ijb id:sc-b82e3x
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


@shared_stories.scenario("Open Story Test Lines From Graph Nodes", "Selecting a scenario opens only its own lines, not the examples module its example comes from")  # id:st-ya7ijb id:sc-wtg4hn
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


@shared_stories.scenario("Open Story Test Lines From Graph Nodes", "Selecting a step whose words its scenario's name holds opens only the step's function")  # id:st-ya7ijb id:sc-pxs3tl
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


@shared_stories.scenario("Open Story Test Lines From Graph Nodes", "Selecting a story in a Python story test spans its scenarios")  # id:st-ya7ijb id:sc-l7qovj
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


@shared_stories.scenario("Open Story Test Lines From Graph Nodes", "Selecting a step opens its scenarios file at the step's line")  # id:st-ya7ijb id:sc-70tz95
def _(s):
    @s.given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the Given step a ticket on the board")
    def _(world):
        listed = [STORY_MAP, SCENARIOS]
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "given a ticket on the board", listed), paths=listed))
        world.lines = [(found["path"], found["start_line"]) for found in ranges]

    @s.then("the scenarios file opens at the Given's own line")
    def _(world):
        expect(world.lines).to(equal([(SCENARIOS, SCENARIOS_GIVEN_LINE)]))


# --- Open Story Scenarios Across Files ----------------------------------------------------------------------------


@shared_stories.scenario("Follow Story Steps To Code", "A step in a Python story test invokes only the code it tests, never the test's own functions")  # id:st-ckycct id:sc-doq0ew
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


@shared_stories.scenario("Follow Story Steps To Code", "Selecting an operation a step invokes opens just that operation")  # id:st-ckycct id:sc-ibfoxj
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


@shared_stories.scenario("Follow Story Steps To Code", "Selecting an example a step observes opens its definition")  # id:st-ckycct id:sc-ycdzzl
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


@shared_stories.scenario("Follow Story Steps To Code", "A story test's callouts sit on the step that invokes them")  # id:st-ckycct id:sc-edq4tx
def _(s):
    @s.given("the Files app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose docstring names the class Ticket")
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


@shared_stories.scenario("Follow Story Steps To Code", "A step in a with-block Python story test invokes the operation its block calls")  # id:st-ckycct id:sc-a1ml09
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


@shared_stories.scenario("Follow Story Steps To Code", "A step's invokes are not judged while the session reads no Clean Engineering")  # id:st-ckycct id:sc-53q4xp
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


# --- Show Rules Story Tests Break ---------------------------------------------------------------------------------


@shared_stories.scenario("Filter Callouts Like The Graph", "A practice turned off leaves out the callouts into its files")  # id:st-fszg88 id:sc-5tug8d
def _(s):
    @s.given("Delete Ticket's Given links the ticket to space/kanban/ticket.py and its Then links the board to the kanban's class model, both files of Clean Engineering")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the scenarios file with Clean Engineering turned off, then on again")
    def _(world):
        world.turned_off = shown_callouts_of(world, SCENARIOS, STORIES_LISTED)
        world.turned_on = shown_callouts_of(world, SCENARIOS, STORIES_AND_CODE_LISTED)

    @s.then("with it off, the scenarios file carries no callout")
    def _(world):
        expect(world.turned_off).to(equal([]))

    @s.then("with it on again, line 7 carries its callout into ticket.py and line 9 its callout into the class model")
    def _(world):
        expect(world.turned_on).to(equal([(SCENARIOS_GIVEN_LINE, TICKET_CODE), (SCENARIOS_THEN_LINE, KANBAN_MODEL)]))


@shared_stories.scenario("Filter Callouts Like The Graph", "A callout into a file no practice declares shows whatever is turned off")  # id:st-fszg88 id:sc-vpz2r8
def _(s):
    @s.given("a note, notes/reading.md, links to notes/plain.md, and no fidelity declares either")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(READING_NOTE, READING_NOTE_TEXT)
        world.project.seed_file(PLAIN_NOTE, "# Plain\n")

    @s.when("the Person views notes/reading.md with every practice turned off, so no file is listed")
    def _(world):
        world.callouts = shown_callouts_of(world, READING_NOTE, [])

    @s.then("line 1 carries its callout into notes/plain.md")
    def _(world):
        expect(world.callouts).to(equal([(1, PLAIN_NOTE)]))


@shared_stories.scenario("Filter Callouts Like The Graph", "A link to a heading not there, in a file left out, says nothing")  # id:st-fszg88 id:sc-rg0w5x
def _(s):
    @s.given("a markdown file of no practice links to a heading the kanban's class model does not have")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(MISLINKED_NOTE, MISLINKED_NOTE_TEXT)

    @s.when("the Person views it with Clean Engineering turned off, then with the class model listed")
    def _(world):
        session = session_of(world)
        world.turned_off = world.data_of(session.file(path=MISLINKED_NOTE, paths=STORIES_LISTED))["callouts"]
        world.listed = world.data_of(session.file(path=MISLINKED_NOTE, paths=STORIES_AND_CODE_LISTED))["callouts"]

    @s.then("with Clean Engineering off, the line carries no callout")
    def _(world):
        expect(world.turned_off).to(equal([]))

    @s.then("with the class model listed, the line's callout says the model has no heading no-such-heading")
    def _(world):
        expect([callout["missing"] for callout in world.listed]).to(equal([f"{KANBAN_MODEL} has no heading #no-such-heading"]))


@shared_stories.scenario("Filter Callouts Like The Graph", "A link to a file not there says so whatever is turned off")  # id:st-fszg88 id:sc-k073o8
def _(s):
    @s.given("a markdown file links to nowhere/gone.md, a file not there")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(GONE_LINK_NOTE, GONE_LINK_NOTE_TEXT)

    @s.when("the Person views it with every practice turned off, so no file is listed")
    def _(world):
        world.callouts = world.data_of(session_of(world).file(path=GONE_LINK_NOTE, paths=[]))["callouts"]

    @s.then("the line's callout says nowhere/gone.md is not there")
    def _(world):
        expect([callout["missing"] for callout in world.callouts]).to(equal(["nowhere/gone.md is not there"]))


# --- Filter Step Callouts By Node Filter --------------------------------------------------------------------------


@shared_stories.scenario("Filter Callouts Like The Graph", "A read that sends no filter holds every callout")  # id:st-fszg88 id:sc-5yroqr
def _(s):
    @s.given("the Files app shows checkout-flow's graph of Delete Ticket's Python shared story test")
    def _(world):
        seed_step_story_graph(world)

    @s.when("an agent reads the shared story test, sending no files listed and no node filter")
    def _(world):
        world.reached = reached_by_steps(world, paths=None)

    @s.then("the When's line carries delete and the Then's line carries CHECKOUT_TICKET")
    def _(world):
        expect(world.reached).to(equal({STEP_STORY_WHEN_LINE: ["delete"], STEP_STORY_THEN_LINE: ["CHECKOUT_TICKET"]}))
