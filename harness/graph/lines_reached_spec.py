"""What the lines of a source open in place, as the story Open Calls Across Files In Files App asks
(story_tests/read-files-in-content-viewer/open-links-in-place-in-content-viewer/): each member a node written on them calls
and each class it reaches, on the line of its file the graph's invokes and dependsOn edges keep (``named_on``)."""

from types import SimpleNamespace

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.graph.lines_reached import LinesReached

# Seed: space/kanban/ticket.py holds the class Ticket on lines 1 to 9, its close on lines 2 to 3 and its delete on lines 5
# to 9, which calls self.close() on line 6, the module function reread_all on line 7, and Board.reread on line 8; Ticket
# reaches the class Board on lines 5 and 8; reread_all, on lines 12 to 13, calls on a board of no known class, which the
# graph joined to nothing. Board and its reread are in space/kanban/board.py. A step of a story test, on lines 8 to 10 of
# its file, calls Ticket.delete on line 10. Ticket.close's own line 2 is kept by an edge reaching it, as a property's
# assignment on its own line is.
TICKET = "space/kanban/ticket.py"
BOARD_FILE = "space/kanban/board.py"
STORY = "story_tests/manage-tickets/remove-tickets/delete-ticket.story.shared.py"
CODE = SimpleNamespace(key="clean_engineering")


class _Edges:
    def __init__(self) -> None:
        self.kept: dict[tuple[str, str], list[SimpleNamespace]] = {}

    def from_parent(self, kind: str, parent: SimpleNamespace) -> list[SimpleNamespace]:
        return self.kept.get((kind, parent.node_id), [])

    def keep(self, kind: str, parent: SimpleNamespace, child: SimpleNamespace, lines: list[int]) -> None:
        self.kept.setdefault((kind, parent.node_id), []).append(SimpleNamespace(kind=kind, child=child, child_id=child.node_id, named_on=lines))


EDGES = _Edges()
GRAPH = SimpleNamespace(edges=EDGES)


def _node(node_id: str, file: str, start_line: int, end_line: int) -> SimpleNamespace:
    return SimpleNamespace(node_id=node_id, practice=CODE, graph=GRAPH, source=SimpleNamespace(file=file, start_line=start_line, end_line=end_line))


TICKET_CLASS = _node("Ticket", TICKET, 1, 9)
CLOSE = _node("Ticket.close", TICKET, 2, 3)
DELETE = _node("Ticket.delete", TICKET, 5, 9)
REREAD_ALL = _node("reread_all", TICKET, 12, 13)
BOARD = _node("Board", BOARD_FILE, 1, 3)
REREAD = _node("Board.reread", BOARD_FILE, 2, 3)
STEP = _node("When the Person deletes it", STORY, 8, 10)
EDGES.keep("dependsOn", TICKET_CLASS, BOARD, [5, 8])
EDGES.keep("invokes", DELETE, CLOSE, [6])
EDGES.keep("invokes", DELETE, REREAD_ALL, [7])
EDGES.keep("invokes", DELETE, REREAD, [8])
EDGES.keep("invokes", CLOSE, CLOSE, [2])
EDGES.keep("invokes", TICKET_CLASS, CLOSE, [2])
EDGES.keep("invokes", STEP, DELETE, [10])
NODES = [TICKET_CLASS, CLOSE, DELETE, REREAD_ALL, BOARD, REREAD, STEP]


def _opened(reaches: list, line: int) -> list[str]:
    return [reach.node_id for reach in reaches if reach.line == line]


with description("the lines of a source"):
    with before.all:
        self.reached = LinesReached(NODES)

    with context("that are a class's, holding its members"):
        with before.all:
            self.class_reaches = self.reached.of(TICKET_CLASS)

        with it("should never open the class it sits in, nor a member on its own lines"):
            expect(_opened(self.class_reaches, 2)).to(equal([]))

        with it("should open another class once, on the first line that reaches it"):
            expect([reach.line for reach in self.class_reaches if reach.node_id == "Board"]).to(equal([5]))

        with it("should open on each line the members it calls there, before the classes"):
            expect([(reach.line, reach.node_id, reach.kind) for reach in self.class_reaches if reach.line in (6, 7, 8)]).to(equal([(6, "Ticket.close", "call"), (7, "reread_all", "call"), (8, "Board.reread", "call")]))

    with context("that are a member's, inside a class that reaches another class on them"):
        with it("should open the class its class reaches on its lines"):
            expect(_opened(self.reached.of(DELETE), 5)).to(equal(["Board"]))

    with context("that call nothing the graph joined"):
        with it("should open nothing"):
            expect(self.reached.of(REREAD_ALL)).to(equal([]))

    with context("that are a step of a story test whose invokes edge keeps the line that calls the operation"):
        with it("should open the operation on that line"):
            expect([(reach.line, reach.node_id) for reach in self.reached.of(STEP)]).to(equal([(10, "Ticket.delete")]))

    with context("that are a whole file's"):
        with it("should open what every node written in the file reaches"):
            expect([reach.node_id for reach in self.reached.within(TICKET, 1, 13)]).to(contain("Board", "Ticket.close", "reread_all", "Board.reread"))
