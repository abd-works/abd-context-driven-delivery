"""What a practice reads of a practice it reads after, and whether a refresh's change so far there reaches it."""
from expects import be_false, be_true, expect
from mamba import before, context, describe, it

from harness.graph.earlier_reads import EarlierReads
from harness.graph.graph import Source
from harness.graph.rule_reach import ChangeSoFar

# The facts the graph's overlays write again once every practice has read, which no change counts.
_OVERLAY_FACTS = frozenset({"reached_by_a_test"})


class _Read:
    """A node of a practice as a refresh holds it, at its lines of its file."""

    def __init__(self, start_line: int, file: str = "src/cart.py") -> None:
        self.source = Source(file, start_line, start_line + 1)


def _change(facts: set[str] = frozenset(), moved_in: str = "", joined: set[str] | None = frozenset(), edge_facts: set[str] = frozenset(), types: set[str] = frozenset()) -> ChangeSoFar:
    """A change so far of one node read again under its identity, moved by a line in the file moved_in when given."""
    file = moved_in or "src/cart.py"
    pair = (_Read(3, file), _Read(4 if moved_in else 3, file))
    edges = None if joined is None else set(joined) | set(edge_facts)
    return ChangeSoFar([pair], set(types), set(facts), edges, None if joined is None else set(joined), set())


def _changes(declared: EarlierReads, change: ChangeSoFar) -> bool:
    return declared.changed_by(change, _OVERLAY_FACTS)


with describe("what a practice reads of a practice it reads after"):
    with context("that may read every fact, edge and line there"):
        with before.all:
            self.reads = EarlierReads.every()

        with context("after a refresh that left each node it read again at the same lines with the same facts and edges"):
            with it("is not reached"):
                expect(_changes(self.reads, _change())).to(be_false)

        with context("after a refresh that changed only a fact an overlay writes once every practice has read"):
            with it("is not reached, since the overlay writes that fact again"):
                expect(_changes(self.reads, _change({"reached_by_a_test"}))).to(be_false)

        with context("after a refresh that changed a fact"):
            with it("is reached"):
                expect(_changes(self.reads, _change({"body_text"}))).to(be_true)

        with context("after a refresh that moved a node to other lines"):
            with it("is reached"):
                expect(_changes(self.reads, _change(moved_in="src/cart.py"))).to(be_true)

        with context("after a refresh that joined other nodes by an edge"):
            with it("is reached"):
                expect(_changes(self.reads, _change(joined={"invokes"}))).to(be_true)

        with context("after a refresh that changed only the facts of an edge"):
            with it("is reached"):
                expect(_changes(self.reads, _change(edge_facts={"invokes"}))).to(be_true)

        with context("after a refresh whose edges' log could not keep what changed"):
            with it("is reached"):
                expect(_changes(self.reads, _change(joined=None))).to(be_true)

    with context("that reads the facts owner and return_type, the ends of owns edges and the lines of markdown files"):
        with before.all:
            self.reads = EarlierReads(facts=frozenset({"owner", "return_type"}), edge_kinds=frozenset({"owns"}), lines_in=frozenset({".md"}))

        with context("after a statement added to a body changed its text and moved the members below it"):
            with it("is not reached"):
                expect(_changes(self.reads, _change({"body_text", "line_count"}, moved_in="src/cart.py", edge_facts={"invokes"}))).to(be_false)

        with context("after a refresh that changed a return type it reads"):
            with it("is reached"):
                expect(_changes(self.reads, _change({"return_type"}))).to(be_true)

        with context("after a refresh that moved a node of a model document to other lines"):
            with it("is reached"):
                expect(_changes(self.reads, _change(moved_in=".context/cart-model.md"))).to(be_true)

        with context("after a refresh that joined other nodes by an owns edge"):
            with it("is reached"):
                expect(_changes(self.reads, _change(joined={"owns"}))).to(be_true)

        with context("after a refresh that joined other nodes by an invokes edge, which it does not read"):
            with it("is not reached"):
                expect(_changes(self.reads, _change(joined={"invokes"}))).to(be_false)

        with context("after a refresh that brought or dropped a node"):
            with it("is reached"):
                expect(_changes(self.reads, _change(types={"Operation"}))).to(be_true)

    with context("that reads the facts of invokes edges"):
        with before.all:
            self.reads = EarlierReads(edge_fact_kinds=frozenset({"invokes"}))

        with context("after a refresh that changed the facts of an invokes edge and kept its ends"):
            with it("is reached"):
                expect(_changes(self.reads, _change(edge_facts={"invokes"}))).to(be_true)
