from __future__ import annotations

from pathlib import Path

from expects import contain, equal, expect

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph holds
from cdd_guidance.practices.stories.model.fixtures import bookshop_project
from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopProject
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from story_test import and_, given, scenario, story, then, when

# The bookshop project (cdd_guidance/practices/stories/model/fixtures/bookshop) and its domain model, which the
# scenarios' linked terms name; and the ticket files of step_call_reach_spec.py, whose story tests call operations.
ADD_BOOK = "story_tests/fill-cart/add-books/add_book_to_cart_story.test.md"
ADD_BOOK_WHEN = "when the Customer adds ++Book++ ++Tiny Tales++ to the ++Cart++"
BOOK = "ddd:EntityRoot:.context/domain-model.md:Book"
CART = "ddd:EntityRoot:.context/domain-model.md:Cart"
CART_RULE = "a cart holds at most one line for each book"
# The kinds of class of the domain model an example can demonstrate; a rule written on a card is none of them.
CLASS_KINDS = ("EntityRoot", "Entity", "ValueObject")
BOOKSHOP = Path(bookshop_project.__file__).resolve().parent / "bookshop"

TICKET = "class Ticket:\n    def delete(self, board) -> None:\n        board.reread()\n"
BOARD = "class Board:\n    def reread(self) -> None:\n        return None\n\n    def delete(self) -> None:\n        return None\n"
EXAMPLES = (
    "from space.kanban.ticket import Ticket\n\n\n"
    'def ticket_on_board(world) -> str:\n    return "checkout"\n\n\n'
    "def a_ticket() -> Ticket:\n    return Ticket()\n"
)
# A class of another package, which no import of the story tests below leads to, with operations of the same names.
ARCHIVE = "class Archive:\n    def delete(self) -> None:\n        return None\n\n    def reread(self) -> None:\n        return None\n"
THROUGH_A_SEED = (
    "from space.kanban.story_test import SharedStories\n"
    "from space.kanban.ticket_story_examples import ticket_on_board\n\n"
    'shared_stories = SharedStories("Remove Tickets")\n\n'
    '@shared_stories.scenario("Delete Ticket", "a ticket on the board is deleted")\n'
    "def _(s):\n"
    '    @s.given("a ticket on the board")\n'
    "    def _(world):\n"
    "        world.ticket = ticket_on_board(world)\n\n"
    '    @s.when("the Person deletes it")\n'
    "    def _(world):\n"
    "        world.ticket.reread()\n"
)
FROM_A_TYPED_SEED = (
    "from space.kanban.board import Board\n"
    "from space.kanban.ticket_story_examples import a_ticket\n"
    "from story_test import given, scenario, story, when\n\n"
    'with story("Bin Ticket"):\n'
    '    with scenario("a seeded ticket is binned"):\n'
    '        with given("a seeded ticket"):\n'
    "            ticket = a_ticket()\n"
    '        with when("the Person bins it"):\n'
    "            ticket.delete(Board())\n"
)
BUILT_IN_THE_FILE = (
    "from space.kanban.board import Board\n"
    "from space.kanban.ticket import Ticket\n"
    "from story_test import given, scenario, story, when\n\n"
    'with story("Clear Board"):\n'
    '    with scenario("a board is cleared"):\n'
    '        with given("a board"):\n'
    "            self.board = Board()\n"
    '        with when("the Person clears it"):\n'
    "            self.board.delete()\n"
)
UNKNOWN_AMONG_TWO = BUILT_IN_THE_FILE.replace("self.board = Board()", "self.board = seeded()").replace("Clear Board", "Empty Board").replace("clears it", "empties it")
NOTHING_IN_REACH = (
    "from story_test import given, scenario, story, when\n\n"
    'with story("Drop Ticket"):\n'
    '    with scenario("a ticket is dropped"):\n'
    '        with when("the Person drops it"):\n'
    "            self.ticket.delete(self.board)\n"
)
TICKET_FILES = {
    "space/kanban/ticket.py": TICKET,
    "space/kanban/board.py": BOARD,
    "space/kanban/ticket_story_examples.py": EXAMPLES,
    "space/archive/archive.py": ARCHIVE,
}


class TicketFiles:
    """The ticket files with one story test beside them, in a folder of their own, read by a graph for Stories and
    Clean Engineering; the folder goes when they are left."""

    def __init__(self, story_test: str, text: str) -> None:
        self._made = SPEC_FOLDERS.since()
        root = Path(SPEC_FOLDERS.temporary().name).resolve()
        for relative, written in {**TICKET_FILES, story_test: text}.items():
            (root / relative).parent.mkdir(parents=True, exist_ok=True)
            (root / relative).write_text(written, encoding="utf-8")
        self.root = root
        self.graph = Graph()

    def read(self) -> None:
        self.graph.load_files(str(self.root), ["stories", "clean_engineering"], ["space", "story_tests"])

    def invoked_by(self, when: str) -> list[str]:
        """What the When called when invokes, each as its file and its class's operation."""
        stories = self.graph.practices.named("stories").reading.in_graph
        step = next(node for node in stories.nodes("When") if node.name == when)
        return sorted(f"{edge.child.source.file}:{edge.child.get_fact('owner')}.{edge.child.name}" for edge in self.graph.edges.from_parent("invokes", step))

    def leave(self) -> None:
        self._made.remove()


def _named_by(project: BookshopProject, step) -> list[str]:
    """The ids of the nodes step has a names edge to."""
    return sorted(edge.child.node_id for edge in project.graph.edges.from_parent("names", step))


def _naming(project: BookshopProject, class_id: str) -> list[str]:
    """The ids of the nodes that name the class class_id, as its edges back to them keep them."""
    model = project.graph.practices.named("ddd").reading.in_graph.node(class_id)
    return sorted(edge.child.node_id for kind in ("namedBy", "names") for edge in project.graph.edges.from_parent(kind, model))


# Epic: Link Practice Trees Across Practices
# Orders: 0.11.5.2.2

# Story: Find The Class A Step Calls
# Actor: Knowledge Graph
with story("Find The Class A Step Calls"):
    with scenario("Link a step to the class its linked domain term names"):
        with given("a When of `add_book_to_cart_story.test.md` links Book to `domain-model.md#book-aggregate-root-entity` and Cart to `domain-model.md#cart-aggregate-root-entity`"):
            expect([link in (BOOKSHOP / ADD_BOOK).read_text(encoding="utf-8") for link in ("domain-model.md#book-aggregate-root-entity", "domain-model.md#cart-aggregate-root-entity")]).to(equal([True, True]))
        with when("the Knowledge Graph reads the bookshop project for Stories and DDD"):
            self.project = BookshopProject((".context", "story_tests"), ("stories", "ddd"))
            self.when = self.project.node_named("When", ADD_BOOK_WHEN, ADD_BOOK)[0]
        with then("the When names the root Book and the root Cart of `.context/domain-model.md`"):
            expect(_named_by(self.project, self.when)).to(equal([BOOK, CART]))
        with and_("each of those roots is named by the When"):
            expect([self.when.node_id in _naming(self.project, root) for root in (BOOK, CART)]).to(equal([True, True]))
    with scenario("Leave a link to a heading the domain model does not hold without an edge"):
        with given("a When links Cart to `domain-model.md#basket-aggregate-root-entity`, a heading `.context/domain-model.md` does not hold"):
            self.project = BookshopProject((".context", "story_tests"), ("stories", "ddd"))
            scenarios = self.project.root / ADD_BOOK
            scenarios.write_text(scenarios.read_text(encoding="utf-8").replace("#cart-aggregate-root-entity", "#basket-aggregate-root-entity"), encoding="utf-8")
        with when("the Knowledge Graph reads the bookshop project for Stories and DDD"):
            self.project.graph.refresh([ADD_BOOK])
            self.when = self.project.node_named("When", ADD_BOOK_WHEN, ADD_BOOK)[0]
        with then("the When names no class for that link"):
            expect(_named_by(self.project, self.when)).not_to(contain(CART))
        with and_("it still names the root Book, whose link names a heading the model holds"):
            expect(_named_by(self.project, self.when)).to(equal([BOOK]))
    with scenario("Link nothing for a call on what a seed gave, though one class of its package declares the operation"):
        with given("a story test imports only the seed `ticket_on_board` from `space/kanban/ticket_story_examples.py`"):
            self.files = TicketFiles("story_tests/manage-tickets/remove-tickets/delete-ticket.story.shared.py", THROUGH_A_SEED)
        with and_("its When calls `world.ticket.reread()`, on a receiver no line of the file gives a class"):
            expect(THROUGH_A_SEED).to(contain("world.ticket.reread()"))
        with when("the Knowledge Graph reads the files for Stories and Clean Engineering"):
            self.files.read()
        with then("the When invokes no operation, not `reread` of Board in `space/kanban/board.py`"):
            expect(self.files.invoked_by("when the Person deletes it")).to(equal([]))
        with and_("it invokes nothing in `space/archive/archive.py`"):
            expect([each for each in self.files.invoked_by("when the Person deletes it") if each.startswith("space/archive/")]).to(equal([]))
            self.files.leave()
    with scenario("Link a step to the class the story file built the receiver as"):
        with given("a story test imports Board and Ticket, which both declare `delete`"):
            self.files = TicketFiles("story_tests/manage-tickets/clear-board/clear_board_story.test.py", BUILT_IN_THE_FILE)
        with and_("its Given writes `self.board = Board()` and its When calls `self.board.delete()`"):
            expect(BUILT_IN_THE_FILE).to(contain("self.board = Board()"))
        with when("the Knowledge Graph reads the files for Stories and Clean Engineering"):
            self.files.read()
        with then("the When invokes `delete` of Board"):
            expect(self.files.invoked_by("when the Person clears it")).to(equal(["space/kanban/board.py:Board.delete"]))
        with and_("it does not invoke `delete` of Ticket"):
            expect(self.files.invoked_by("when the Person clears it")).not_to(contain("space/kanban/ticket.py:Ticket.delete"))
            self.files.leave()
    with scenario("Link nothing when two classes in reach declare the operation and the receiver's class is not written"):
        with given("a story test imports Board and Ticket, which both declare `delete`"):
            self.files = TicketFiles("story_tests/manage-tickets/empty-board/empty_board_story.test.py", UNKNOWN_AMONG_TWO)
        with and_("its When calls `self.board.delete()` on a receiver a seed returned"):
            expect(UNKNOWN_AMONG_TWO).to(contain("self.board = seeded()"))
        with when("the Knowledge Graph reads the files for Stories and Clean Engineering"):
            self.files.read()
        with then("the When invokes no operation"):
            expect(self.files.invoked_by("when the Person empties it")).to(equal([]))
            self.files.leave()
    with scenario("Link a step to the class its term names, not the rules written at its heading"):
        with given("a When links Cart to `domain-model.md#cart-aggregate-root-entity`, whose card writes the rule *a cart holds at most one line for each book*, which the domain model reads at the card's heading line"):
            self.project = BookshopProject((".context", "story_tests"), ("stories", "ddd"))
            expect((self.project.root / ".context/domain-model.md").read_text(encoding="utf-8")).to(contain(CART_RULE))
        with when("the Knowledge Graph reads the bookshop project for Stories and DDD"):
            self.when = self.project.node_named("When", ADD_BOOK_WHEN, ADD_BOOK)[0]
        with then("the When names the root Cart and none of its rules, and an example that demonstrates Cart demonstrates none of them either"):
            named = [edge.child for edge in self.project.graph.edges.from_parent("names", self.when)]
            expect((CART in [each.node_id for each in named], sorted({each.type for each in named}))).to(equal((True, ["EntityRoot"])))
            examples = {parent for parent, child in self.project.edges("demonstrates") if child == CART}
            shown = sorted({child.split(":")[1] for parent, child in self.project.edges("demonstrates") if parent in examples})
            expect((bool(examples), [kind for kind in shown if kind not in CLASS_KINDS])).to(equal((True, [])))
    with scenario("Link a step to the class its seed's return hint names"):
        with given("a story test imports Board and the seed `a_ticket` from `space/kanban/ticket_story_examples.py`, whose return hint is Ticket"):
            self.files = TicketFiles("story_tests/manage-tickets/bin-ticket/bin_ticket_story.test.py", FROM_A_TYPED_SEED)
        with and_("its Given writes `ticket = a_ticket()` and its When calls `ticket.delete(Board())`"):
            expect(EXAMPLES).to(contain("def a_ticket() -> Ticket:"))
            expect(FROM_A_TYPED_SEED).to(contain("ticket = a_ticket()"))
        with when("the Knowledge Graph reads the files for Stories and Clean Engineering"):
            self.files.read()
        with then("the When invokes `delete` of Ticket in `space/kanban/ticket.py`"):
            expect(self.files.invoked_by("when the Person bins it")).to(equal(["space/kanban/ticket.py:Ticket.delete"]))
            self.files.leave()
    with scenario("Link nothing for a call no import of the story test leads to"):
        with given("a story test imports nothing but `story_test`, and its When calls `self.ticket.delete(self.board)`, a call that names no class"):
            self.files = TicketFiles("story_tests/manage-tickets/drop-ticket/drop_ticket_story.test.py", NOTHING_IN_REACH)
        with when("the Knowledge Graph reads the files for Stories and Clean Engineering"):
            self.files.read()
        with then("the When invokes no operation, though Ticket and Board in `space/kanban` both declare `delete`"):
            expect(self.files.invoked_by("when the Person drops it")).to(equal([]))
            self.files.leave()
