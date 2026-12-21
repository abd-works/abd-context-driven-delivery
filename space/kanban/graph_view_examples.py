"""Examples for the Files app's graph view: checkout-flow's code and story maps as the session's graph reads them, and the
session's answers a scenario reads its nodes through. Shared by the story tests of Switch Files App Between Files And
Graph and Explore Graph In Files App."""

from __future__ import annotations

from collections.abc import Iterator

from space.kanban.session_board_examples import SessionSeed
from harness.graph.spec_support import node_sent

# Seed: checkout-flow working in the whole project with Stories and Clean Engineering on, its story map in the project's
# .context, its scenarios and story tests in story_tests beside it.
CHECKOUT_FLOW = SessionSeed(
    "checkout-flow",
    "Checkout flow",
    fields={
        "practices": {key: {"enabled": False} for key in ("ux", "ddd", "bdd")},
        # Every stage chosen: the ticket stands in Discovery, which shows no class's operation and no scenario.
        "guidance": {"version": 1, "stages": ["discovery", "specification", "implementation", "hardening"]},
    },
)
# Seed: checkout-flow as above, working in the folder space, so its story tests under story_tests sit outside the
# session's folder, as a ticket working in harness keeps its story tests in the project's story_tests.
CHECKOUT_FLOW_IN_SPACE = SessionSeed(
    "checkout-flow",
    "Checkout flow",
    workpath="space",
    fields={
        "practices": {key: {"enabled": False} for key in ("ux", "ddd", "bdd")},
    },
)
# Seed: checkout-flow as above with Clean Engineering off as well, so its graph reads Stories alone and holds no
# operation a step can invoke, as the main session reads it.
CHECKOUT_FLOW_READING_NO_CODE = SessionSeed(
    CHECKOUT_FLOW.name,
    CHECKOUT_FLOW.title,
    fields={**CHECKOUT_FLOW.fields, "practices": {key: {"enabled": False} for key in ("ux", "ddd", "bdd", "clean_engineering")}},
)
# Seed: the ticket code the branch changed, Ticket with its operations, delete invoking Board.reread.
TICKET_CODE = "space/kanban/ticket.py"
TICKET_TEXT = (
    "class Ticket:\n"
    "    def activate(self) -> None:\n"
    "        return None\n"
    "\n"
    "    def close(self) -> None:\n"
    "        return None\n"
    "\n"
    "    def delete(self, board: Board) -> None:\n"
    "        board.reread()\n"
)
# Seed: the board code the branch did not change, Board with its operation.
BOARD_CODE = "space/kanban/board.py"
BOARD_TEXT = "class Board:\n    def reread(self) -> None:\n        return None\n"
# Seed: checkout-flow's story map, in the project's .context.
STORY_MAP = ".context/story-map.md"
# Its Delete Ticket, on line 5, links to the Story: Delete Ticket heading of its scenarios, as the project's own map does.
STORY_MAP_TEXT = (
    "# Story Map\n\n(E) Manage Tickets\n    (E) Remove Tickets\n"
    "        (S) Person --> [Delete Ticket](../story_tests/manage-tickets/remove-tickets/remove_tickets_story.test.md#story-delete-ticket)\n"
)
STORY_MAP_DELETE_LINE = 5
# Seed: a story map left in a folder's .context from before maps moved to the project's .context.
OLD_MAP = "harness/.context/stories/story-map.md"
OLD_MAP_TEXT = "# Story Map\n\n(E) Run Old Layout\n    (S) Person --> Open Old Map\n"
# Seed: Delete Ticket's story test, in code, in story_tests under its epic and sub-epic.
STORY_TEST = "story_tests/manage-tickets/remove-tickets/delete-ticket/delete_ticket_story.test.py"
STORY_TEST_TEXT = (
    "from story_test import given, scenario, story\n"
    "\n"
    'with story("Delete Ticket"):\n'
    '    with scenario("a ticket is deleted"):\n'
    '        with given("a ticket"):\n'
    "            pass\n"
)
# Seed: Delete Ticket's scenarios, in markdown, in story_tests under its epic and sub-epic: its story's heading on line
# 3, its scenario on lines 5 to 9, its Given on line 7, and its Then on line 9 naming the board, linked to the model.
SCENARIOS = "story_tests/manage-tickets/remove-tickets/remove_tickets_story.test.md"
SCENARIOS_TEXT = (
    "# Sub-epic: Remove Tickets\n"
    "\n"
    "## Story: Delete Ticket\n"
    "\n"
    "#### Scenario: a ticket is deleted\n"
    "\n"
    "*Given* a [ticket](../../../space/kanban/ticket.py) on the board  \n"
    "*When* the Person deletes the ticket's card  \n"
    "*Then* the ticket's card leaves the [board](../../../space/kanban/.context/kanban-model.md#board)\n"
)
SCENARIOS_GIVEN_LINE = 7
# Its When, on line 8, holds an apostrophe, as prose does, which code's quotes would read as a string left open.
SCENARIOS_WHEN_LINE = 8
SCENARIOS_STORY_LINE = 3
SCENARIOS_SCENARIO_LINE = 5
SCENARIOS_THEN_LINE = 9
# Seed: the kanban's class model, in markdown, its Board section on lines 3 to 5.
KANBAN_MODEL = "space/kanban/.context/kanban-model.md"
KANBAN_MODEL_TEXT = "# Kanban Model\n\n### Board\n\n- The board shows every ticket not yet deleted.\n\n### Ticket\n\n- A ticket moves through the stages.\n"
# Seed: Restore Ticket's story test, in code, for a story the markdown map does not have yet.
RESTORE_TEST = "story_tests/manage-tickets/remove-tickets/restore-ticket/restore_ticket_story.test.py"
RESTORE_TEST_TEXT = (
    STORY_TEST_TEXT.replace("Delete Ticket", "Restore Ticket").replace("deleted", "restored")
    .replace("st-dlttkt", "st-rsttkt").replace("sc-tktdel", "sc-tktrst")
)
# Seed: Remove Tickets' shared story test, in Python, its scenarios and steps decorated functions: Delete Ticket's
# first scenario on lines 7 to 15, its Given on lines 9 to 11, its second scenario on lines 18 to 22.
SHARED_STORY = "story_tests/manage-tickets/remove-tickets/remove-tickets.story.shared.py"
SHARED_STORY_TEXT = (
    '"""Remove Tickets: the shared scenarios."""\n'
    'from space.kanban.story_test import SharedStories\n'
    '\n'
    'shared_stories = SharedStories("Remove Tickets")\n'
    '\n'
    '\n'
    '@shared_stories.scenario("Delete Ticket", "a ticket is deleted")\n'
    'def _(s):\n'
    '    @s.given("a ticket on the board")\n'
    '    def _(world):\n'
    '        world.ticket = "checkout"\n'
    '\n'
    '    @s.when("the Person deletes it")\n'
    '    def _(world):\n'
    '        world.deleted = True\n'
    '\n'
    '\n'
    '@shared_stories.scenario("Delete Ticket", "a deleted ticket leaves the board")\n'
    'def _(s):\n'
    '    @s.then("the board no longer shows it")\n'
    '    def _(world):\n'
    '        world.shown = False\n'
)
LISTED = [STORY_MAP, TICKET_CODE, BOARD_CODE]
# Seed: checkout-flow's story map drawn in drawio beside its markdown, as a render draws it.
STORY_MAP_DRAWIO = ".context/story-map.drawio"
# Seed: the scenarios of Delete Ticket that only its story tests in code hold, none of them in its markdown.
CODE_ONLY_SCENARIOS = ("a ticket on the board is deleted", "a deleted ticket is looked up", "a deleted ticket leaves the board")
# Seed: the examples the story test below takes its ticket from, a function of its module, not a class's operation,
# answering a Ticket, so a step's call on the ticket it keeps reaches Ticket's operation, and the constant its Then
# observes, CHECKOUT_TICKET on line 5.
TICKET_EXAMPLES = "space/kanban/ticket_story_examples.py"
TICKET_EXAMPLES_TEXT = 'from space.kanban.ticket import Ticket\ndef ticket_on_board(world) -> Ticket:\n    return Ticket()\n\nCHECKOUT_TICKET = "checkout"\n'
TICKET_EXAMPLES_CONSTANT_LINE = 5
# Seed: Delete Ticket's Python shared story test, its docstring naming the class Ticket on line 1, its Given on line 9
# calling the seed ticket_on_board, its When on line 13 calling Ticket.delete, its Then on line 17 observing the example
# CHECKOUT_TICKET, which its code reads, imported from the examples module, and compared through the file's own helper
# ticket_left; neither the seed nor the helper is code a step invokes.
STEP_STORY = "story_tests/manage-tickets/remove-tickets/delete-ticket.story.shared.py"
# Seed: the link to the Ticket that Then writes.
TICKET_LINK = "[Ticket](../../../.context/domain-model.md#ticket-aggregate-root-entity)"
# Seed: that Then, as the graph names it.
STEP_STORY_THEN = f"then the {TICKET_LINK} checkout ticket is gone"
STEP_STORY_TEXT = (
    '"""Delete Ticket: a Ticket leaves the board."""\n'
    "from space.kanban.story_test import SharedStories\n"
    "from space.kanban.ticket_story_examples import CHECKOUT_TICKET, ticket_on_board\n"
    "\n"
    'shared_stories = SharedStories("Remove Tickets")\n'
    "\n"
    '@shared_stories.scenario("Delete Ticket", "a ticket on the board is deleted")\n'
    "def _(s):\n"
    '    @s.given("a ticket on the board")\n'
    "    def _(world):\n"
    "        world.ticket = ticket_on_board(world)\n"
    "\n"
    '    @s.when("the Person deletes it")\n'
    "    def _(world):\n"
    "        world.ticket.delete(world.board)\n"
    "\n"
    f'    @s.then("the {TICKET_LINK} checkout ticket is gone")\n'
    "    def _(world):\n"
    "        assert ticket_left(world) == CHECKOUT_TICKET\n"
    "\n"
    "\n"
    "def ticket_left(world) -> str:\n"
    "    return world.ticket\n"
    "\n"
    "\n"
    '@shared_stories.scenario("Delete Ticket", "a deleted ticket is looked up")\n'
    "def _(s):\n"
    '    @s.when("the Person looks up the deleted ticket")\n'
    "    def _(world):\n"
    "        world.found = ticket_left(world)\n"
)
# Seed: that story test's second scenario, its When on line 28 calling only the file's own helper ticket_left, so it
# invokes no code it tests.
STEP_STORY_HELPER_WHEN = "when the Person looks up the deleted ticket"
STEP_STORY_DOCSTRING_LINE = 1
STEP_STORY_GIVEN_LINE = 9
STEP_STORY_WHEN_LINE = 13
# The line of the When that calls Ticket.delete, where the callout to it sits.
STEP_STORY_WHEN_CALL_LINE = 15
STEP_LISTED = [STEP_STORY, TICKET_CODE, BOARD_CODE, TICKET_EXAMPLES]
# Seed: Archive Ticket's Python story test, its steps `with` blocks, its When calling Ticket.delete on the ticket its
# Given holds, as the serve-cdd-code-in-lanes story tests call `self.lanes.for_project(...)`. Like them it imports the
# class it tests, since a step invokes only code its story file's imports lead to.
WITH_STORY = "story_tests/manage-tickets/remove-tickets/archive-ticket/archive_ticket_story.test.py"
WITH_STORY_TEXT = (
    "from space.kanban.ticket import Ticket\n"
    "from story_test import given, scenario, story, when\n"
    "\n"
    'with story("Archive Ticket"):\n'
    '    with scenario("a ticket on the board is archived"):\n'
    '        with given("a ticket on the board"):\n'
    '            self.ticket = Ticket()\n'
    '        with when("the Person archives it"):\n'
    "            # Person -> Ticket.delete(board)\n"
    "            self.ticket.delete(self.board)\n"
)
WITH_LISTED = [WITH_STORY, TICKET_CODE, BOARD_CODE]
# Seed: Reopen Ticket's scenarios, in markdown, with an Examples table the story's two scenarios share: the table's
# examples on lines 9 and 10, its first scenario on lines 14 to 18 and its second on lines 20 to 24. Each Given links
# the example it observes by its path, its story's path and its own name, since words that spell an example link nothing.
EXAMPLES_SCENARIOS = "story_tests/manage-tickets/remove-tickets/reopen-ticket/reopen_ticket_story.test.md"
EXAMPLES_SCENARIOS_TEXT = (
    "## Story: Reopen Ticket\n"
    "\n"
    "### Examples\n"
    "\n"
    "#### ticket\n"
    "\n"
    "| ticket | example | stage |\n"
    "| --- | --- | --- |\n"
    "| ticket | closed ticket | done |\n"
    "| ticket | open ticket | doing |\n"
    "\n"
    "### Behaviors\n"
    "\n"
    "#### Scenario: Reopen a closed ticket\n"
    "\n"
    "*Given* the board holds [closed ticket](#manage-tickets/remove-tickets/reopen-ticket/closed-ticket)  \n"
    "*When* the Person reopens it  \n"
    "*Then* the ticket is back in doing\n"
    "\n"
    "#### Scenario: Refuse a ticket still open\n"
    "\n"
    "*Given* the board holds [open ticket](#manage-tickets/remove-tickets/reopen-ticket/open-ticket)  \n"
    "*When* the Person reopens it  \n"
    "*Then* the board refuses, since the ticket is still open\n"
)
EXAMPLES_SCENARIOS_SECOND_LINES = (20, 24)
# Seed: checkout-flow's story map with Reopen Ticket on it, linked to those scenarios, so the graph places them.
STORY_MAP_WITH_REOPEN_TEXT = STORY_MAP_TEXT + f"        (S) Person --> [Reopen Ticket](../{EXAMPLES_SCENARIOS}#story-reopen-ticket)\n"


def seed_checkout_flow_with_graph_files(world, seed: SessionSeed = CHECKOUT_FLOW) -> None:
    world.project.seed_session(seed)
    for path, text in ((TICKET_CODE, TICKET_TEXT), (BOARD_CODE, BOARD_TEXT), (STORY_MAP, STORY_MAP_TEXT), (OLD_MAP, OLD_MAP_TEXT), (STORY_TEST, STORY_TEST_TEXT), (RESTORE_TEST, RESTORE_TEST_TEXT), (SCENARIOS, SCENARIOS_TEXT), (SHARED_STORY, SHARED_STORY_TEXT), (KANBAN_MODEL, KANBAN_MODEL_TEXT), (TICKET_EXAMPLES, TICKET_EXAMPLES_TEXT), (STEP_STORY, STEP_STORY_TEXT), (WITH_STORY, WITH_STORY_TEXT)):
        world.project.seed_file(path, text)


def seed_story_map_drawing(world) -> None:
    """Seed: checkout-flow's story map drawn in drawio beside its markdown, as the Stories practice renders it: from
    the map the session's knowledge graph holds of the markdown."""
    from harness.guidance.practice_formats import RenderRequest

    stories = session_of(world).practices["stories"].guidance
    story_map = next(fidelity for fidelity in stories.fidelities if fidelity.name == "story_map")
    world.project.seed_file(STORY_MAP_DRAWIO, RenderRequest.from_files(story_map, "drawio", [STORY_MAP], "markdown").render().content)


def session_of(world):
    return world.Ticket.load(CHECKOUT_FLOW.name).session


def opened_entries(world, paths: list[str], node_filter: dict | None = None) -> Iterator[tuple[dict, list[str]]]:
    """Each entry of the trees the session answers that the page keeps, in tree order, as its branch answers it once the
    page opens it, with the names of the entries above it from its tree's root down. The session answers its trees
    whole (card 9b39e3b56078), so paths, the files the example lists, narrow nothing: the page keeps the trees to what
    the guidance panel chose (``Session.graph_filter``) and to node_filter by what each entry names of itself
    (``shown_by_page``), and every entry is opened on the way, as a person opening the trees reads the files below each."""
    session = session_of(world)
    panel = world.data_of(session.graph_filter())
    if panel is None:
        # No file shows, so no node does.
        return
    chosen = {**panel, **(node_filter or {})}
    practices = chosen.get("practices")
    roots = [entry for entry in world.data_of(session.graph_trees())["trees"] if not practices or node_sent(entry)["practice"] in practices]
    for root in roots:
        yield from _kept_below(world, root, [], chosen)


def _kept_below(world, entry: dict, above: list[str], chosen: dict) -> list[tuple[dict, list[str]]]:
    """entry, opened as the page opens it, and each entry below it, with the names above each, of those the page keeps:
    one it shows (``shown_by_page``), or one it keeps as the way to one it shows."""
    if entry["children_left_out"]:
        entry = world.data_of(session_of(world).graph_branch(node_id=node_sent(entry)["node_id"])) or entry
    below = [kept for child in entry["children"] for kept in _kept_below(world, child, [*above, node_sent(entry)["name"]], chosen)]
    return [(entry, above), *below] if below or shown_by_page(entry, chosen) else []


def _type_words(node_type: str) -> str:
    return node_type.replace("_", "").replace(" ", "").lower()


def shown_by_page(entry: dict, chosen: dict) -> bool:
    """Whether the page shows entry's node with chosen, the guidance panel's choice and a node filter, as the base keeps
    the trees it holds with no read (``ExplorerTrees.keptTo`` and ``ChosenRules`` in the TypeScript templates): of a type
    chosen, read from or written in a file chosen (``written_in``, ``ExplorerEntry.files``), in a format group chosen
    (``ExplorerEntry.format_groups``) and, while violations or rules are chosen, breaking one of them. A practice's root
    or an area shows only as the way to a node shown; a kind chosen by none keeps every node."""
    node = node_sent(entry)
    if node["type"] in ("Practice", "Area"):
        return node["type"] == "Practice" and not chosen.get("written_in")
    if chosen.get("types") and _type_words(node["type"]) not in {_type_words(each) for each in chosen["types"]}:
        return False
    for kind, held in (("written_in", "files"), ("formats", "format_groups")):
        if chosen.get(kind) and not set(entry.get(held) or []) & set(chosen[kind]):
            return False
    if chosen.get("violations") or chosen.get("rules"):
        failing = [rule for rule in entry["rules"] if rule["status"] in ("violating", "candidate")]
        return any(not chosen.get("rules") or rule["slug"] in chosen["rules"] for rule in failing)
    return True


def opened_entry_named(world, name: str, paths: list[str]) -> tuple[dict, list[str]]:
    """The entry named name in the trees, with the names above it: the first read from or written in one of the files at
    paths (``ExplorerEntry.files``), since the trees hold every file's nodes and one step's words in two files name two
    entries, else the first of that name, such as a practice's root or a folder, which names no file."""
    named = [(entry, above) for entry, above in opened_entries(world, paths) if node_sent(entry)["name"] == name]
    found = next(((entry, above) for entry, above in named if set(entry.get("files") or []) & set(paths)), named[0] if named else None)
    if found is None:
        raise AssertionError(f"no node named {name} in the trees of {paths}")
    return found


def node_id_of(world, name: str, paths: list[str]) -> str:
    """The id of the node named name in the trees answered for paths, opening each branch as the page opens it."""
    return node_sent(opened_entry_named(world, name, paths)[0])["node_id"]
