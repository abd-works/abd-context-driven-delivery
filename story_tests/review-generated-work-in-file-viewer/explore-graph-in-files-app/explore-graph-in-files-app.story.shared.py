"""Explore Graph In Files App: the shared scenarios the Python tiers replay.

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
from space.kanban.graph_view_examples import BOARD_CODE, LISTED, STORY_MAP, TICKET_CODE, node_id_of, opened_entries, seed_checkout_flow_with_graph_files, session_of
from space.kanban.graph_view_rule_examples import (
    CHECKOUT_FLOW_WITH_DDD,
    LERN,
    LERN_DOMAIN_TIER_RULES,
    LISTED_WITH_DOMAIN_TIER,
    NO_NODE_FILTER,
    OPERATIONS,
    OPERATIONS_ON_INVOKES,
    TICKET_DOMAIN_TIER,
    names_read_from,
    rule_slugs_on,
    seed_checkout_flow_with_both_tickets,
)

shared_stories = SharedStories("Explore Graph In Files App")


# --- Expand Practice Tree In Files App ----------------------------------------------------------------------------


@shared_stories.scenario("Expand Practice Tree In Files App", "Opening a node shows one level of its children")  # id:st-7vjd68 id:sc-s29435
def _(s):
    @s.given("the Files app shows checkout-flow's graph with the Clean Engineering tree collapsed")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens Ticket")
    def _(world):
        world.ticket = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, "Ticket", LISTED), paths=LISTED))

    @s.then("Ticket shows its operations and its dependsOn group, but their own children stay hidden until they are opened")
    def _(world):
        shown = world.ticket["children"]
        parts = [node_sent(child)["name"] for child in shown if not child["edge"]]
        groups = list(dict.fromkeys(child["edge"]["kind"] for child in shown if child["edge"]))
        shown_below = [grandchild for child in shown for grandchild in child["children"]]
        expect((parts, groups, shown_below)).to(equal((["activate", "close", "delete"], ["dependsOn"], [])))


# --- Follow Relationships Under Node In Files App -----------------------------------------------------------------


@shared_stories.scenario("Follow Relationships Under Node In Files App", "An operation lists the operations it invokes")  # id:st-rjajgp id:sc-dkvhcq
def _(s):
    @s.given("the Files app shows checkout-flow's graph with Ticket opened")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person opens Ticket.delete")
    def _(world):
        world.delete = world.data_of(session_of(world).graph_branch(node_id=node_id_of(world, "delete", LISTED), paths=LISTED))

    @s.then("Ticket.delete shows an invokes group holding Board.reread")
    def _(world):
        invoked = [node_sent(child)["name"] for child in world.delete["children"] if (child["edge"] or {}).get("kind") == "invokes"]
        expect(invoked).to(equal(["reread"]))


@shared_stories.scenario("Follow Relationships Under Node In Files App", "Selecting a related node opens the related node alone, in its own file")  # id:st-rjajgp id:sc-ryspfz
def _(s):
    @s.given("Ticket.delete is selected and ticket.py is open")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session = session_of(world)
        delete = world.data_of(session.graph_branch(node_id=node_id_of(world, "delete", LISTED), paths=LISTED))
        world.invoked = next(child for child in delete["children"] if (child["edge"] or {}).get("kind") == "invokes")

    @s.when("the Person selects Board.reread under Ticket.delete's invokes")
    def _(world):
        ranges = world.data_of(session_of(world).graph_node_ranges(node_id=node_sent(world.invoked)["node_id"], paths=LISTED))
        world.lines = [(found["path"], found["start_line"], found["end_line"]) for found in ranges]

    @s.then("board.py opens at Board.reread, but ticket.py, which holds Ticket.delete, is no longer open")
    def _(world):
        expect(world.lines).to(equal([(BOARD_CODE, 2, 3)]))


# --- Filter Graph By Node Type And Connector In Files App ---------------------------------------------------------

# Seed: the Files app listing ticket.py but not board.py.
TICKET_LISTED = [STORY_MAP, TICKET_CODE]


@shared_stories.scenario("Filter Graph By Node Type And Connector In Files App", "Choosing a node type keeps only those nodes")  # id:st-pupww7 id:sc-l8j6d7
def _(s):
    @s.given("the Files app shows checkout-flow's graph with Clean Engineering on")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person filters the graph to operations")
    def _(world):
        world.operations = names_read_from(world, "Operation", LISTED, OPERATIONS)
        world.parameters = names_read_from(world, "Parameter", LISTED, OPERATIONS)
        world.choices = world.data_of(session_of(world).graph_filter_choices(practices=[], node_types=OPERATIONS["types"]))

    @s.then("the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread")
    def _(world):
        expect((world.operations, world.parameters)).to(equal(({"activate", "close", "delete", "reread"}, set())))

    # The session's graph holds the whole working copy, so the steps of checkout-flow's story tests invoke Ticket.delete
    # even though the page lists none of them: operations carry invokedBy, and a step's invokes edge reaches them.
    @s.then("the connectors and rules offered narrow to the ones operations carry")
    def _(world):
        operation_rules = [rule for rule in world.choices["rules"] if rule.split(".")[-2] == "Operation"]
        expect((world.choices["relationships"], operation_rules == world.choices["rules"])).to(equal((["invokes", "owns", "hasParameter", "invokedBy", "returns"], True)))


@shared_stories.scenario("Filter Graph By Node Type And Connector In Files App", "Choosing a connector keeps the nodes on that edge")  # id:st-pupww7 id:sc-whpnf2
def _(s):
    @s.given("the Files app shows checkout-flow's graph filtered to operations")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person filters the graph to the invokes connector")
    def _(world):
        world.operations = names_read_from(world, "Operation", LISTED, OPERATIONS_ON_INVOKES)

    @s.then("the tree holds Ticket.delete and Board.reread, but not Ticket.activate or Ticket.close")
    def _(world):
        expect(world.operations).to(equal({"delete", "reread"}))


@shared_stories.scenario("Filter Graph By Node Type And Connector In Files App", "A node filter narrows only the files listed")  # id:st-pupww7 id:sc-vtad9g
def _(s):
    @s.given("the Files app lists ticket.py but not board.py")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person filters the graph to operations")
    def _(world):
        world.operations = names_read_from(world, "Operation", TICKET_LISTED, OPERATIONS)

    @s.then("the Clean Engineering tree holds Ticket.activate, Ticket.close and Ticket.delete, but not Board.reread")
    def _(world):
        expect(world.operations).to(equal({"activate", "close", "delete"}))


@shared_stories.scenario("Filter Graph By Node Type And Connector In Files App", "Changing the file list keeps the node filter")  # id:st-pupww7 id:sc-zm0ftr
def _(s):
    @s.given("the graph is filtered to operations and the Files app lists ticket.py alone")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        names_read_from(world, "Operation", TICKET_LISTED, OPERATIONS)

    @s.when("the Person lists board.py too")
    def _(world):
        world.operations = names_read_from(world, "Operation", LISTED, OPERATIONS)
        world.parameters = names_read_from(world, "Parameter", LISTED, OPERATIONS)

    @s.then("Board.reread joins the Clean Engineering tree, and the graph stays filtered to operations")
    def _(world):
        expect((world.operations, world.parameters)).to(equal(({"activate", "close", "delete", "reread"}, set())))


@shared_stories.scenario("Filter Graph By Node Type And Connector In Files App", "None clears a filter list")  # id:st-pupww7 id:sc-8hmeuk
def _(s):
    @s.given("the graph is filtered to operations")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        names_read_from(world, "Operation", LISTED, OPERATIONS)

    @s.when("the Person clears the node types with None")
    def _(world):
        world.classes = names_read_from(world, "OoadClass", LISTED, NO_NODE_FILTER)
        world.parameters = names_read_from(world, "Parameter", LISTED, NO_NODE_FILTER)

    @s.then("the graph view holds every node of the files listed again")
    def _(world):
        expect((world.classes, world.parameters)).to(equal(({"Ticket", "Board"}, {"board"})))


# --- Apply Pattern Overlays In Files App -------------------------------------------------------------------------


@shared_stories.scenario("Apply Pattern Overlays In Files App", "The graph view shows the overlays the session chose")  # id:st-kdfgq4 id:sc-a1weep
def _(s):
    @s.given("checkout-flow's session has the LERN overlay chosen on the chat bar")
    def _(world):
        seed_checkout_flow_with_both_tickets(world)
        world.Ticket.load(CHECKOUT_FLOW_WITH_DDD.name).choose_overlays(overlays=[LERN])

    @s.when("the Person switches the file bar to the graph view")
    def _(world):
        world.on_typescript = rule_slugs_on(world, "Ticket", TICKET_DOMAIN_TIER, LISTED_WITH_DOMAIN_TIER)
        world.on_python = rule_slugs_on(world, "Ticket", TICKET_CODE, LISTED_WITH_DOMAIN_TIER)

    @s.then("Ticket in ticket.ts carries LERN's Domain tier rules among its rules, but Ticket in ticket.py carries none")
    def _(world):
        expect((world.on_typescript.issuperset(LERN_DOMAIN_TIER_RULES), world.on_python & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))


@shared_stories.scenario("Apply Pattern Overlays In Files App", "An overlay taken off leaves the graph view")  # id:st-kdfgq4 id:sc-722eyt
def _(s):
    @s.given("the Files app shows checkout-flow's graph with LERN applied")
    def _(world):
        seed_checkout_flow_with_both_tickets(world)
        world.Ticket.load(CHECKOUT_FLOW_WITH_DDD.name).choose_overlays(overlays=[LERN])
        world.before = rule_slugs_on(world, "Ticket", TICKET_DOMAIN_TIER, LISTED_WITH_DOMAIN_TIER)

    @s.when("the Person takes LERN off the session")
    def _(world):
        world.chips = world.data_of(world.Ticket.load(CHECKOUT_FLOW_WITH_DDD.name).choose_overlays(overlays=[]))

    @s.then("the LERN rules on Ticket in ticket.ts leave the graph view")
    def _(world):
        after = rule_slugs_on(world, "Ticket", TICKET_DOMAIN_TIER, LISTED_WITH_DOMAIN_TIER)
        expect((world.before.issuperset(LERN_DOMAIN_TIER_RULES), after & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))

    @s.then("the chat bar's LERN chip shows off")
    def _(world):
        expect({chip["pattern"]: chip["is_chosen"] for chip in world.chips}[LERN]).to(equal(False))


# --- Open Calls Across Files In Files App -------------------------------------------------------------------------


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
