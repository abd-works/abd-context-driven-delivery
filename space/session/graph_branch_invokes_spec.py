"""Specs for what an operation's branch of the session's graph invokes, opened the way the Files app's graph view opens it:
the practice, the package, the class, then the operation, with the trees read whole and no file read for them
(734cdb721). The e2e spec Render Practice Graph In Practice Explorer proves the same in a real browser; this holds its
case in the unit tier."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns a session overlays on its graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, which a ticket's stage reads
from harness.graph.explorer import ExplorerEntry
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

PRACTICE_CATALOGUE.create_all()

# The file of the ticket code, as the checkout-flow seeds name it.
TICKET_CODE = "space/kanban/ticket.py"

# Seed: the ticket code the Files app's browser examples seed (story_tests/files_app_browser.py): Ticket.delete calls
# self.close(), the module function reread_all, and Board.reread on the class Board named outright, which board.py
# declares beside it and ticket.py does not import.
BROWSER_TICKET_TEXT = (
    "class Ticket:\n"
    "    def close(self) -> None:\n"
    "        return None\n"
    "\n"
    "    def delete(self, board: Board) -> None:\n"
    "        self.close()\n"
    "        reread_all(board)\n"
    "        Board.reread(board)\n"
    "        return None\n"
    "\n"
    "\n"
    "def reread_all(board) -> None:\n"
    "    board.reread()\n"
)


def _entry_in_file(session, entries: list, file: str, name: str):
    """The first entry called name read from file, opening only the branches on the way to it, as a person opens one
    class's operation: a class or member of another file is passed by unopened, so its file is never read for it."""
    for entry in entries:
        source = entry.node.source.file if entry.node.source is not None else ""
        if entry.node.type in ("OoadClass", "Operation", "Property") and source != file:
            continue
        if entry.node.name == name:
            return entry
        branch = session.graph_branch(entry.node.node_id) if entry.children_left_out or not entry.children else entry
        found = _entry_in_file(session, [child for child in (branch.children if branch else []) if isinstance(child, ExplorerEntry)], file, name)
        if found is not None:
            return found
    return None

def _seeded_project(world):
    """The session checkout-flow of a throwaway board project, its ticket code the browser examples' and board.py
    beside it, with Stories and Clean Engineering switched on and nothing of it read yet."""
    from space.kanban import graph_view_examples as views
    from space.kanban.board_project_examples import open_board_project

    open_board_project(world)
    views.seed_checkout_flow_with_graph_files(world)
    world.project.seed_file(TICKET_CODE, BROWSER_TICKET_TEXT)
    return views.session_of(world)


def _trees_of(trees: list, practice: str) -> list:
    """The trees of practice alone, keyed as its node ids start, so a walk opens only that practice's branches."""
    return [tree for tree in trees if tree.node.node_id.startswith(f"{practice}:")]


def _invoked(branch) -> list[str]:
    """The names of what branch's operation invokes, as its invokes group shows them."""
    return [child.node.name for child in branch.children if isinstance(child, ExplorerEntry) and child.edge is not None and child.edge.type.kind == "invokes"]


with description("an operation's branch of the session's graph") as self:
    # Card 1a9155e3a5cb: the e2e spec's "Selecting a related node opens the related node alone" found Ticket.delete's
    # invokes without Board.reread once the trees were read whole (734cdb721): opening the operation read ticket.py
    # alone, while Board, in board.py, was held by its name only. Opening a class or a member now reads the files of
    # the classes its own code names (e73c464db), and a file read after its caller links the call (279fb9aba).
    with context("with Stories and Clean Engineering switched on, whose call in ticket.py names Board, of an unopened file, outright"):
        with context("that the Person opens the operation through its package and its class, as the graph view opens it"):
            with before.all:
                session = _seeded_project(self)
                delete = _entry_in_file(session, _trees_of(session.graph_trees().trees, "clean_engineering"), TICKET_CODE, "delete")
                self.invoked = _invoked(session.graph_branch(delete.node.node_id))

            with after.all:
                self.project.close()

            with it("should list the class's operation it invokes under the operation"):
                expect(self.invoked).to(contain("reread"))

        # The When of the Delete Ticket story test invokes Ticket.delete, so the Stories tree shows the operation under
        # the step, where it opens with its package never opened: none of the names of its folder were listed, so
        # Board was not held even by its name and the call joined nothing.
        with context("that the Person opens the operation under the story step that invokes it"):
            with before.all:
                session = _seeded_project(self)
                delete = _entry_in_file(session, _trees_of(session.graph_trees().trees, "stories"), TICKET_CODE, "delete")
                self.invoked = _invoked(session.graph_branch(delete.node.node_id))

            with after.all:
                self.project.close()

            with it("should list the class's operation it invokes under the operation"):
                expect(self.invoked).to(contain("reread"))
