"""A node moved after another in one edit (``PersistentNode.moved_after``): its kind's move before other, then other's
move before it, the call naming the node moved as the one it edited."""


from expects import equal, expect, raise_error
from mamba import before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.node_move import NodeNotMovable
from harness.graph.persistent_node import PersistentNode


class _Refused(Exception):
    pass


class _Shelf:
    """A node of a kind that moves before another under the same parent and refuses another parent, as a declared kind's
    move_before refuses one (*OwnLinesNotWritten*): each move made is kept in moves, and the call being answered names
    the shelf moved as the node it edited, as a persisted edit does."""

    def __init__(self, path: str, moves: list[tuple[str, str]]) -> None:
        self.path, self.change_path, self.type = path, path, "Shelf"
        self.moves = moves

    def again(self) -> "_Shelf":
        return self

    def held_where_it_is(self, call: ToolCall | None) -> "_Shelf":
        return self

    def move_before(self, other: "_Shelf") -> str:
        if other.path.rpartition("/")[0] != self.path.rpartition("/")[0]:
            raise _Refused(f"{other.path} is under another bookcase")
        self.moves.append((self.path, other.path))
        CALLS_BEING_ANSWERED.current.edited = self.path
        return f"moved {self.path}"


class _Lamp:
    """A node of a kind that moves before no other."""

    change_path, type, name = "room/lamp", "Lamp", "Lamp"


with description("a node moved after another in one edit"):
    with before.each:
        self.moves = []
        self.call = ToolCall()

    def moved_after(self, path: str, other: str) -> object:
        with CALLS_BEING_ANSWERED.answering(self.call):
            return PersistentNode.moved_after(_Shelf(path, self.moves), _Shelf(other, self.moves))

    with context("of the same parent"):
        with it("should move it before other, then other before it"):
            self.moved_after("case/shelf-1", "case/shelf-2")
            expect(self.moves).to(equal([("case/shelf-1", "case/shelf-2"), ("case/shelf-2", "case/shelf-1")]))

        with it("should name the node moved as the one the call edited, not the node it was moved after"):
            self.moved_after("case/shelf-1", "case/shelf-2")
            expect(self.call.edited).to(equal("case/shelf-1"))

        with it("should answer what the second move answered"):
            expect(self.moved_after("case/shelf-1", "case/shelf-2")).to(equal("moved case/shelf-2"))

    with context("of another parent, which its kind's move before refuses"):
        with it("should be refused as its move before is"):
            expect(lambda: self.moved_after("case/shelf-1", "other-case/shelf-2")).to(raise_error(_Refused))

        with it("should change nothing"):
            try:
                self.moved_after("case/shelf-1", "other-case/shelf-2")
            except _Refused:
                pass
            expect(self.moves).to(equal([]))

    with context("of a kind that moves no node before another"):
        with it("should be refused, naming the kind"):
            expect(lambda: PersistentNode.moved_after(_Lamp(), _Lamp())).to(raise_error(NodeNotMovable))
