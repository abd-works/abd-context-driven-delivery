"""Which operation a step of a story test in code invokes, as its story file's parsed code reaches it: the class the
file built the receiver as, the class its seed returns, and never a class the file cannot reach, nor one guessed because
it alone declares the operation's name."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TICKET = "class Ticket:\n    def delete(self, board) -> None:\n        board.reread()\n"
_BOARD = "class Board:\n    def reread(self) -> None:\n        return None\n\n    def delete(self) -> None:\n        return None\n"
_EXAMPLES = (
    "from space.kanban.ticket import Ticket\n\n\n"
    'def ticket_on_board(world) -> str:\n    return "checkout"\n\n\n'
    "def a_ticket() -> Ticket:\n    return Ticket()\n"
)
# A class of another package, which no import of the story tests below leads to, with operations of the same names.
_ARCHIVE = "class Archive:\n    def delete(self) -> None:\n        return None\n\n    def reread(self) -> None:\n        return None\n"

# The shape of Delete Ticket's shared story test: it imports its seed from the package of the code it tests, and calls
# the operation on what the world holds, whose class no line of the file names.
_THROUGH_A_SEED = (
    "from space.kanban.story_test import SharedStories\n"
    "from space.kanban.ticket_story_examples import ticket_on_board\n"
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
    "        world.ticket.reread()\n"
)
# A story test whose Given takes a ticket from a seed whose return hint names its class, and whose When deletes it.
_FROM_A_TYPED_SEED = (
    "from space.kanban.board import Board\n"
    "from space.kanban.ticket_story_examples import a_ticket\n"
    "from story_test import given, scenario, story, when\n"
    "\n"
    'with story("Bin Ticket"):\n'
    '    with scenario("a seeded ticket is binned"):\n'
    '        with given("a seeded ticket"):\n'
    "            ticket = a_ticket()\n"
    '        with when("the Person bins it"):\n'
    "            ticket.delete(Board())\n"
)
# The same package holds two classes with a delete; the file builds the receiver as one of them.
_BUILT_IN_THE_FILE = (
    "from space.kanban.board import Board\n"
    "from space.kanban.ticket import Ticket\n"
    "from story_test import given, scenario, story, when\n"
    "\n"
    'with story("Clear Board"):\n'
    '    with scenario("a board is cleared"):\n'
    '        with given("a board"):\n'
    "            self.board = Board()\n"
    '        with when("the Person clears it"):\n'
    "            self.board.delete()\n"
)
# Two classes in reach declare delete, and no line of the file says which the receiver is.
_UNKNOWN_AMONG_TWO = (
    _BUILT_IN_THE_FILE.replace("self.board = Board()", "self.board = seeded()").replace("Clear Board", "Empty Board").replace("clears it", "empties it")
)
# No import of the file leads to any code that declares the operation.
_NOTHING_IN_REACH = (
    "from story_test import given, scenario, story, when\n"
    "\n"
    'with story("Drop Ticket"):\n'
    '    with scenario("a ticket is dropped"):\n'
    '        with when("the Person drops it"):\n'
    "            self.ticket.delete(self.board)\n"
)

_FILES = {
    "space/kanban/ticket.py": _TICKET,
    "space/kanban/board.py": _BOARD,
    "space/kanban/ticket_story_examples.py": _EXAMPLES,
    "space/archive/archive.py": _ARCHIVE,
    "story_tests/manage-tickets/remove-tickets/delete-ticket.story.shared.py": _THROUGH_A_SEED,
    "story_tests/manage-tickets/clear-board/clear_board_story.test.py": _BUILT_IN_THE_FILE,
    "story_tests/manage-tickets/empty-board/empty_board_story.test.py": _UNKNOWN_AMONG_TWO,
    "story_tests/manage-tickets/drop-ticket/drop_ticket_story.test.py": _NOTHING_IN_REACH,
    "story_tests/manage-tickets/bin-ticket/bin_ticket_story.test.py": _FROM_A_TYPED_SEED,
}


def _invoked_by(graph: Graph, when: str) -> list[str]:
    """What the When called when invokes, each as its file and its class's operation."""
    stories = graph.practices.named("stories").reading.in_graph
    step = next(node for node in stories.nodes("When") if node.name == when)
    return sorted(f"{edge.child.source.file}:{edge.child.get_fact('owner')}.{edge.child.name}" for edge in graph.edges.from_parent("invokes", step))



def _named_on(graph: Graph, when: str) -> list[int]:
    """The lines of its story test each invokes edge of the When called when is named on."""
    stories = graph.practices.named("stories").reading.in_graph
    step = next(node for node in stories.nodes("When") if node.name == when)
    return [line for edge in graph.edges.from_parent("invokes", step) for line in edge.named_on]

with description("a step of a story test in code that calls an operation") as self:
    with before.all:
        self.made_all = SPEC_FOLDERS.since()
        self.folder = SPEC_FOLDERS.temporary()
        root = Path(self.folder.name).resolve()
        for relative, text in _FILES.items():
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_text(text, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(root), ["stories", "clean_engineering"], ["space", "story_tests"])

    with after.all:
        made = getattr(self, "made_all", None)
        if made is not None:
            made.remove()

    with context("on what its world holds, whose class no line of the file gives"):
        with it("should invoke nothing, not the one class of the seed's package that declares the operation's name"):
            expect(_invoked_by(self.graph, "when the Person deletes it")).to(equal([]))

    with context("on a local its Given took from a seed whose return hint names its class"):
        with it("should invoke the operation of that class"):
            expect(_invoked_by(self.graph, "when the Person bins it")).to(equal(["space/kanban/ticket.py:Ticket.delete"]))

    with context("that two classes it imports declare, on a receiver the file builds as one of them"):
        with it("should invoke the operation of the class the file built the receiver as"):
            expect(_invoked_by(self.graph, "when the Person clears it")).to(equal(["space/kanban/board.py:Board.delete"]))

        with it("should keep on the invokes edge the line of its block that calls the operation"):
            expect(_named_on(self.graph, "when the Person clears it")).to(equal([10]))

    with context("that two classes it imports declare, on a receiver no line of the file gives a class"):
        with it("should invoke neither"):
            expect(_invoked_by(self.graph, "when the Person empties it")).to(equal([]))

    with context("that no file its imports lead to declares"):
        with it("should invoke nothing"):
            expect(_invoked_by(self.graph, "when the Person drops it")).to(equal([]))

    # The schema's scenario and story invokes are the union of what their steps invoke (round-2 gap G-7).
    with context("in a scenario of a story"):
        with it("should have its scenario invoke the operation"):
            expect(_invoked_by_node(self.graph, "Scenario", "a board is cleared")).to(equal(["space/kanban/board.py:Board.delete"]))

        with it("should have its story invoke the operation"):
            expect(_invoked_by_node(self.graph, "Story", "Clear Board")).to(equal(["space/kanban/board.py:Board.delete"]))


def _invoked_by_node(graph: Graph, type: str, name: str) -> list[str]:
    """What the node of type called name invokes, each as its file and its class's operation."""
    stories = graph.practices.named("stories").reading.in_graph
    node = next(each for each in stories.nodes(type) if each.name == name)
    return sorted(f"{edge.child.source.file}:{edge.child.get_fact('owner')}.{edge.child.name}" for edge in graph.edges.from_parent("invokes", node))
