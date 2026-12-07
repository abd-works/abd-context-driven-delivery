"""Open Links In Place In Content Viewer: the shared scenarios the Python tiers replay.

Scenarios: story_tests/review-generated-work-in-file-viewer/explore-graph-in-files-app/
explore_graph_in_files_app_story.test.md. Map: .context/story-map.md, (E) Explore Graph In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. Only the scenarios built so far are here: Expand Practice Tree In Files App, Follow
Relationships Under Node In Files App, Filter Graph By Node Type And Connector In Files App, Apply Pattern Overlays In
Files App and Open Calls Across Files In Files App. Covered by the Files app's own specs (`harness/files_app/app/files/files-graph.spec.ts`),
not here, because only the page shows them: each node's kind mark, the load steps while the graph reads, and a call
opened in place in the source view. The Thens below check what the session answers the page for each.
"""

from __future__ import annotations

from expects import equal, expect

from space.kanban.story_test import SharedStories
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import LISTED, STORY_MAP, TICKET_CODE, node_id_of, opened_entries, seed_checkout_flow_with_graph_files, session_of

from expects import equal, expect
from space.kanban.story_test import SharedStories
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import (
    opened_entries,
    CHECKOUT_FLOW_IN_SPACE,
    EXAMPLES_SCENARIOS,
    EXAMPLES_SCENARIOS_SECOND_LINES,
    EXAMPLES_SCENARIOS_TEXT,
    LISTED,
    STORY_MAP,
    STORY_MAP_WITH_REOPEN_TEXT,
    SCENARIOS,
    SCENARIOS_GIVEN_LINE,
    SCENARIOS_SCENARIO_LINE,
    SCENARIOS_STORY_LINE,
    SCENARIOS_THEN_LINE,
    SCENARIOS_WHEN_LINE,
    KANBAN_MODEL,
    STEP_STORY,
    STEP_STORY_HELPER_WHEN,
    STORY_MAP_DELETE_LINE,
    TICKET_CODE,
    node_id_of,
    seed_checkout_flow_with_graph_files,
    session_of,
)

shared_stories = SharedStories("Open Links In Place In Content Viewer")


# --- Expand Practice Tree In Files App ----------------------------------------------------------------------------


BOOKSHOP_MODEL = "bookshop/.context/bookshop-model.md"
BOOKSHOP_MODEL_TEXT = (
    "# bookshop\n\n## **Cart** <<Entity>>\n\nThe Cart holds the lines a customer picks.\n\n"
    "- **Lines.** The Cart adds a Line for each book.\n- **Price.** The Cart totals its lines.\n\n"
    "+ Cart()\n------\n+ id: str\n\n// Lines\n+ << composition >> lines: Line[]\n+ addLine(book: Book): Line\n\n// Price\n+ total: int\n\n"
    "## **Line** <<Entity>>\n\nA book in the cart, at its price.\n\n+ Line()\n------\n+ price: int\n----\n+ cost(): int\n"
)
BOOKSHOP_LISTED = [BOOKSHOP_MODEL]


def _seed_bookshop_model(world) -> None:
    seed_checkout_flow_with_graph_files(world)
    world.project.seed_file(BOOKSHOP_MODEL, BOOKSHOP_MODEL_TEXT)


def _class_opened(world, name: str) -> dict:
    """The class called name at its home in the Clean Engineering tree, as its branch answers it once the Person opens
    it: the entry that lists its members, not a copy of it under a relationship such as an operation's returns."""
    return next(entry for entry, _above in opened_entries(world, BOOKSHOP_LISTED) if node_sent(entry)["type"] == "OoadClass" and node_sent(entry)["name"] == name and entry["children"])


def _opened(world, entry: dict) -> dict:
    """entry as its branch answers it once the Person opens it."""
    return world.data_of(session_of(world).graph_branch(node_id=node_sent(entry)["node_id"], paths=BOOKSHOP_LISTED))


def _shown(entry: dict) -> list:
    """Each entry entry shows below it: the kind of the relationship that puts it there, else its type, and its name."""
    return [((child["edge"] or {}).get("kind") or node_sent(child)["type"], node_sent(child)["name"]) for child in entry["children"]]


def story_map_lines(world, name: str) -> list[tuple[str, int, int]]:
    listed = [STORY_MAP, SCENARIOS]
    ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, name, listed), paths=listed))
    return [(found["path"], found["start_line"], found["end_line"]) for found in ranges]


REOPEN_LISTED = [STORY_MAP, EXAMPLES_SCENARIOS]


BROKEN_LINKS = "notes/broken-links.md"
BROKEN_LINKS_TEXT = (
    "# Notes\n"
    "\n"
    "See the [missing heading](../space/kanban/.context/kanban-model.md#no-such-heading).\n"
    "See the [missing file](../nowhere/gone.md#board).\n"
)

# A story map written with headings, as Stories writes it: Delete Ticket's heading, on line 3, holds a link.
HEADED_MAP = "notes/headed-map.md"
HEADED_MAP_TEXT = "# Story Map\n\n### (S) Person --> [Delete Ticket](../story_tests/manage-tickets/remove-tickets/remove_tickets_story.test.md)\n\nThe Person removes a ticket.\n\n### (S) Person --> Restore Ticket\n"
LINKS_TO_HEADED_MAP = "notes/links-to-headed-map.md"
LINKS_TO_HEADED_MAP_TEXT = "See the [story map](headed-map.md#s-person----delete-ticket) for where this story sits.\n"
# A story test in Python whose Given, on line 5, links a domain term, and whose When calls code that reads as a link.
LINKING_STORY_TEST = "story_tests/manage-tickets/remove-tickets/linking_story.test.py"
LINKING_STORY_TEST_TEXT = (
    "from story_test import given, scenario, story, when\n"
    "\n"
    'with story("Delete Ticket"):\n'
    '    with scenario("a ticket is deleted"):\n'
    '        with given("a [board](../../../space/kanban/.context/kanban-model.md#board) with a ticket"):\n'
    "            pass\n"
    '        with when("the Person deletes it"):\n'
    "            handlers[name](event)\n"
    "# Model: ../../../space/kanban/.context/kanban-model.md\n"
)
LINKING_STORY_TEST_GIVEN_LINE = 5
LINKING_STORY_TEST_MODEL_LINE = 9


def callouts_of(world, path: str) -> list[tuple[int, str, int, int]]:
    """Each callout session.file answers for path that opens something: the line it sits on, and the file and lines it opens."""
    found = world.data_of(session_of(world).file(path=path))["callouts"]
    return [(callout["line"], callout["section"]["path"], callout["section"]["start_line"], callout["section"]["end_line"]) for callout in found if not callout["missing"]]


def missing_of(world, path: str) -> list[tuple[int, str]]:
    """Each callout session.file answers for path whose link names something not there: its line and what it says is missing."""
    found = world.data_of(session_of(world).file(path=path))["callouts"]
    return [(callout["line"], callout["missing"]) for callout in found if callout["missing"]]


@shared_stories.scenario("Open Calls Across Files In Files App", "A call to an operation in another file opens in place")  # id:st-9gxd7y id:sc-m99tjy
def _(s):
    @s.given("the Files app shows checkout-flow's graph and ticket.py is open")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).graph_trees(paths=LISTED)

    @s.when("the source view reads the members it opens calls from")
    def _(world):
        world.members = {node_sent(member)["name"]: member for member in world.data_of(session_of(world).graph_members())}

    @s.then("Board.reread, from board.py, is among them with its lines, so the call to it in Ticket.delete opens in place")
    def _(world):
        reread = world.members["reread"]
        # Ticket.delete's lines open it on line 9 of ticket.py, the line its invokes edge keeps (named_on); the class Board,
        # which Ticket reaches on a line of delete, opens there too, as a class, not a call.
        reached = [(reach["edge"]["child"], reach["line"]) for reach in world.members["delete"]["reaches"] if reach["edge"]["kind"] == "invokes"]
        expect((reread["node"]["source"]["file"].endswith("board.py"), reread["owner"], reached)).to(equal((True, "Board", [(node_sent(reread)["node_id"], 9)])))


@shared_stories.scenario("Open Calls Across Files In Files App", "Calls open in place only once the graph is read")  # id:st-9gxd7y id:sc-zae958
def _(s):
    @s.given("the Files app lists checkout-flow's files and the graph view was never shown")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens ticket.py")
    def _(world):
        world.members = world.data_of(session_of(world).graph_members())

    @s.then("its calls show as written, with no fold to open them")
    def _(world):
        expect(world.members).to(equal([]))


# --- Expand A Class's Concepts In Files App -----------------------------------------------------------------------

# The bookshop's model document: Cart writes id first, then lines and addLine under Lines and total under Price; Line
# writes no concept heading.
@shared_stories.scenario("Expand A Class's Concepts In Files App", "A class opens to its concepts, each to the members that serve it")  # id:st-gchpu1 id:sc-s6f9rb
def _(s):
    @s.given("the Files app lists the bookshop's model document, whose Cart writes id first, then lines and addLine under // Lines and total under // Price, and the graph is read")
    def _(world):
        _seed_bookshop_model(world)

    @s.when("the Person opens Cart in the graph view's Clean Engineering tree")
    def _(world):
        world.cart = _class_opened(world, "Cart")

    @s.then("Cart shows its members under no concept, then Lines, then Price")
    def _(world):
        shown = _shown(world.cart)
        expect([entry for entry in shown if entry[0] == "Concept"]).to(equal([("Concept", "Lines"), ("Concept", "Price")]))
        expect(shown.index(("Concept", "Lines")) > [kind for kind, _name in shown].index("properties")).to(equal(True))

    @s.then("opening Lines shows lines and addLine, and no member shows both under Lines and straight under Cart")
    def _(world):
        lines = next(child for child in world.cart["children"] if node_sent(child).get("name") == "Lines")
        under_lines = [name for _type, name in _shown(_opened(world, lines))]
        under_cart = [name for _type, name in _shown(world.cart)]
        expect((under_lines, [name for name in under_lines if name in under_cart])).to(equal((["lines", "addLine"], [])))


@shared_stories.scenario("Expand A Class's Concepts In Files App", "A class with no concepts opens to its members as before")  # id:st-gchpu1 id:sc-adatdp
def _(s):
    @s.given("the Files app lists the bookshop's model document, whose Cart holds Line, which writes no concept heading, and the graph is read")
    def _(world):
        _seed_bookshop_model(world)

    @s.when("the Person opens Line in the graph view's Clean Engineering tree")
    def _(world):
        world.line = _class_opened(world, "Line")

    @s.then("Line shows its members straight under it, with no concept")
    def _(world):
        expect(_shown(world.line)).to(equal([("Operation", "Line"), ("Operation", "cost"), ("properties", "price")]))

@shared_stories.scenario("Open Story Scenarios Across Files", "Selecting a story map story opens its scenarios file too")  # id:st-uedp4x id:sc-7ffph9
def _(s):
    @s.given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the story Delete Ticket")
    def _(world):
        world.lines = story_map_lines(world, "Delete Ticket")

    @s.then("the story map opens at Delete Ticket's line, and the scenarios file below it from Delete Ticket's heading through its scenario")
    def _(world):
        expect(world.lines).to(equal([(STORY_MAP, STORY_MAP_DELETE_LINE, STORY_MAP_DELETE_LINE), (SCENARIOS, SCENARIOS_STORY_LINE, SCENARIOS_THEN_LINE)]))


@shared_stories.scenario("Open Story Scenarios Across Files", "Selecting a story map sub-epic opens its scenarios file from its heading")  # id:st-uedp4x id:sc-3nd2ys
def _(s):
    @s.given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the sub-epic Remove Tickets")
    def _(world):
        world.lines = story_map_lines(world, "Remove Tickets")

    @s.then("the scenarios file opens from its Sub-epic: Remove Tickets heading, on line 1, through its last scenario")
    def _(world):
        scenarios = [lines for lines in world.lines if lines[0] == SCENARIOS]
        expect(scenarios).to(equal([(SCENARIOS, 1, SCENARIOS_THEN_LINE)]))


@shared_stories.scenario("Open Story Scenarios Across Files", "Selecting a markdown scenario spans its heading through its last step")  # id:st-uedp4x id:sc-k0j34l
def _(s):
    @s.given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the scenario a ticket is deleted")
    def _(world):
        world.lines = story_map_lines(world, "a ticket is deleted")

    @s.then("the scenarios file opens at lines 5 to 9, its heading through its Then")
    def _(world):
        expect(world.lines).to(equal([(SCENARIOS, SCENARIOS_SCENARIO_LINE, SCENARIOS_THEN_LINE)]))


# Seed: the Files app listing the story map and Reopen Ticket's scenarios.
@shared_stories.scenario("Open Story Scenarios Across Files", "Selecting a markdown story's second scenario spans its own lines, not the examples the story declares")  # id:st-uedp4x id:sc-98qiav
def _(s):
    @s.given("the Files app shows the Stories tree of Reopen Ticket's scenarios, whose Examples table both of its scenarios use")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(EXAMPLES_SCENARIOS, EXAMPLES_SCENARIOS_TEXT)
        world.project.seed_file(STORY_MAP, STORY_MAP_WITH_REOPEN_TEXT)

    @s.when("the Person selects the scenario Refuse a ticket still open")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_id_of(world, "Refuse a ticket still open", REOPEN_LISTED), paths=REOPEN_LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("the scenarios file opens at lines 20 to 24, its heading through its Then, but not from the first scenario or the Examples table")
    def _(world):
        expect(world.lines).to(equal([(EXAMPLES_SCENARIOS, *EXAMPLES_SCENARIOS_SECOND_LINES)]))


# --- Open Linked Sections In Place --------------------------------------------------------------------------------

@shared_stories.scenario("Open Linked Sections In Place", "A story map story opens its scenarios in place")  # id:st-ht4x9d id:sc-9vn27g
def _(s):
    @s.given("checkout-flow's story map links Delete Ticket to the Story: Delete Ticket heading of its scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the story map")
    def _(world):
        world.callouts = callouts_of(world, STORY_MAP)

    @s.then("line 5 carries a callout to the scenarios file's lines 3 to 9, holding Delete Ticket and its scenario")
    def _(world):
        expect(world.callouts).to(equal([(STORY_MAP_DELETE_LINE, SCENARIOS, SCENARIOS_STORY_LINE, SCENARIOS_THEN_LINE)]))


@shared_stories.scenario("Open Linked Sections In Place", "A scenario's domain term opens its class in the markdown model")  # id:st-ht4x9d id:sc-ix84p2
def _(s):
    @s.given("Delete Ticket's Then links the board to the Board section of the kanban's class model")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the scenarios file")
    def _(world):
        world.callouts = callouts_of(world, SCENARIOS)

    @s.then("line 9 carries a callout to the model's lines 3 to 5, the Board section")
    def _(world):
        expect([callout for callout in world.callouts if callout[0] == SCENARIOS_THEN_LINE]).to(equal([(SCENARIOS_THEN_LINE, KANBAN_MODEL, 3, 5)]))


@shared_stories.scenario("Open Linked Sections In Place", "A link to a whole file opens the file in place")  # id:st-ht4x9d id:sc-9ina3r
def _(s):
    @s.given("Delete Ticket's Given links the ticket to space/kanban/ticket.py, naming no heading")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the scenarios file")
    def _(world):
        world.callouts = callouts_of(world, SCENARIOS)

    @s.then("line 7 carries a callout to ticket.py's lines 1 to 9, the whole file")
    def _(world):
        expect([callout for callout in world.callouts if callout[0] == SCENARIOS_GIVEN_LINE]).to(equal([(SCENARIOS_GIVEN_LINE, TICKET_CODE, 1, 9)]))


@shared_stories.scenario("Open Linked Sections In Place", "A link to a heading that holds a link opens the heading's section")  # id:st-ht4x9d id:sc-2f5etb
def _(s):
    @s.given("a story map's heading for Delete Ticket holds a link to its scenarios, and a markdown file links to that heading")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(HEADED_MAP, HEADED_MAP_TEXT)
        world.project.seed_file(LINKS_TO_HEADED_MAP, LINKS_TO_HEADED_MAP_TEXT)

    @s.when("the Person views the linking file")
    def _(world):
        world.callouts = callouts_of(world, LINKS_TO_HEADED_MAP)

    @s.then("line 1 carries a callout to the map's lines 3 to 5, the heading's section")
    def _(world):
        expect(world.callouts).to(equal([(1, HEADED_MAP, 3, 5)]))


@shared_stories.scenario("Open Linked Sections In Place", "A link to a heading or a file not there says what is not there")  # id:st-ht4x9d id:sc-pidgx5
def _(s):
    @s.given("a markdown file links to a heading its target does not have, and to a file not there")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(BROKEN_LINKS, BROKEN_LINKS_TEXT)

    @s.when("the Person views it")
    def _(world):
        world.missing = missing_of(world, BROKEN_LINKS)

    @s.then("line 3's callout says the kanban model has no heading no-such-heading, and line 4's that nowhere/gone.md is not there")
    def _(world):
        expect(world.missing).to(equal([(3, f"{KANBAN_MODEL} has no heading #no-such-heading"), (4, "nowhere/gone.md is not there")]))


@shared_stories.scenario("Open Linked Sections In Place", "A story test in code opens the domain term a step links")  # id:st-ht4x9d id:sc-quwglh
def _(s):
    @s.given("a Python story test's Given links the board to the Board section of the kanban's class model, its When calls handlers[name](event), and its last line reads # Model: with the model's path")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(LINKING_STORY_TEST, LINKING_STORY_TEST_TEXT)

    @s.when("the Person views the story test")
    def _(world):
        world.callouts = callouts_of(world, LINKING_STORY_TEST)
        world.missing = missing_of(world, LINKING_STORY_TEST)

    @s.then("the Given's line carries a callout to the model's lines 3 to 5, the Board section")
    def _(world):
        expect(world.callouts[0]).to(equal((LINKING_STORY_TEST_GIVEN_LINE, KANBAN_MODEL, 3, 5)))

    @s.and_("its `# Model:` line, which names the kanban's class model, carries a callout to the model's lines 1 to 9, the whole file")
    def _(world):
        expect(world.callouts[1:]).to(equal([(LINKING_STORY_TEST_MODEL_LINE, KANBAN_MODEL, 1, 9)]))

    @s.and_("the call's line carries none, since code that reads as a link to no file is not one")
    def _(world):
        expect(world.missing).to(equal([]))


# --- Follow Story Steps To Code -----------------------------------------------------------------------------------


@shared_stories.scenario("Show Rules Story Tests Break", "A markdown When is not asked to invoke code before a realization names it")  # id:st-lyld5w id:sc-tq5rqc
def _(s):
    @s.given("checkout-flow's Delete Ticket scenarios in markdown, whose When the Person deletes the ticket's card names no code, and Clean Engineering read")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the scenarios file with the rules the whole working copy breaks")
    def _(world):
        world.violations = world.data_of(session_of(world).file(path=SCENARIOS, cross_file=True))["violations"]

    @s.then("the When carries no finding that it invokes nothing, since only a step backed by code can name the code it invokes")
    def _(world):
        found = [found["violation"]["message"] for found in world.violations if "invokes" in found["violation"]["message"]]
        expect(found).to(equal([]))


@shared_stories.scenario("Show Rules Story Tests Break", "A When in a story test that calls none of the code it tests is flagged")  # id:st-lyld5w id:sc-1psdxm
def _(s):
    @s.given("Delete Ticket's Python shared story test, whose When the Person looks up the deleted ticket calls only the file's own helper ticket_left")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the shared story test with its own rules")
    def _(world):
        world.violations = world.data_of(session_of(world).file(path=STEP_STORY, rules=True))["violations"]

    @s.then("that When carries the code-steps-invoke-code finding, and the When that calls Ticket.delete carries none")
    def _(world):
        flagged = [found["violation"]["message"] for found in world.violations if found["violation"]["rule"] == "code-steps-invoke-code"]
        expect((len(flagged), any(STEP_STORY_HELPER_WHEN in message for message in flagged))).to(equal((1, True)))


@shared_stories.scenario("Show Rules Story Tests Break", "A story test outside the session's folder shows the rules it breaks")  # id:st-lyld5w id:sc-4w2pvo
def _(s):
    @s.given("checkout-flow works in the folder space, and Delete Ticket's Python shared story test, under story_tests outside it, has a When that calls only the file's own helper ticket_left")
    def _(world):
        seed_checkout_flow_with_graph_files(world, CHECKOUT_FLOW_IN_SPACE)

    @s.when("the Person views the shared story test with its own rules")
    def _(world):
        world.opened = world.data_of(session_of(world).file(path=STEP_STORY, rules=True))

    @s.then("the story test's steps are read, and that When carries the code-steps-invoke-code finding")
    def _(world):
        flagged = [found["violation"]["message"] for found in world.opened["violations"] if found["violation"]["rule"] == "code-steps-invoke-code"]
        expect((bool(world.opened["folds"]), any(STEP_STORY_HELPER_WHEN in message for message in flagged))).to(equal((True, True)))


@shared_stories.scenario("Open Story Scenarios Across Files", "Selecting a markdown step spans its own line, whatever its prose holds")  # id:st-uedp4x id:sc-ws63nj
def _(s):
    @s.given("the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person selects the When step the Person deletes the ticket's card")
    def _(world):
        world.lines = story_map_lines(world, "when the Person deletes the ticket's card")

    @s.then("the scenarios file opens at the When's own line alone")
    def _(world):
        expect(world.lines).to(equal([(SCENARIOS, SCENARIOS_WHEN_LINE, SCENARIOS_WHEN_LINE)]))


# --- Filter Callouts Like The Graph -------------------------------------------------------------------------------

# Seed: a note of no practice that links to another, and one that links to a heading the kanban's class model lacks.
