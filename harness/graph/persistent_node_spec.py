"""A persistent node: the base node of every practice, whose edits are kept in its graph's change log before they are
made, then written in its own format, and in each other format active for it. The same behaviours run for the node of
each practice."""

from pathlib import Path

from expects import be_empty, contain, equal, expect, raise_error
from mamba import before, context, description, included_context, it, shared_context

from harness.graph.change_log import ChangeLog
from harness.graph.file_texts import FileChangedOutside
from harness.graph.persistent_node import NodeNotReplayable, persisted
from harness.graph.write_failures import EditWaitsInChangeLog, FailedWrite, HandEdit, WriteFailuresTold
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices
from cdd_guidance.practices.bdd.model.bdd_model import BddModel  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode  # noqa: E402
from cdd_guidance.practices.ddd.model.building_blocks import InvariantObject  # noqa: E402
from cdd_guidance.practices.source_code.code_read_with import CodeReadWith  # noqa: E402
from cdd_guidance.practices.ux.model.ux_node import UxNode  # noqa: E402

# The node of each practice, made with the arguments its class takes.
PRACTICE_NODES = {
    "clean engineering": (OoadNode, lambda kind: kind("Cart", 1)),
    "ddd": (InvariantObject, lambda kind: kind("Cart", 1)),
    "ux": (UxNode, lambda kind: kind("Cart", 1)),
    "bdd": (BddModel, lambda kind: kind()),
    "source code": (CodeReadWith, lambda kind: kind("Cart", 1)),
}


class _Told(WriteFailuresTold):
    """Who is told a graph's write failures, as a chat is: each failure kept to be read."""

    def __init__(self) -> None:
        self.told: list = []

    def failed(self, failure: FailedWrite) -> None:
        self.told.append(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self.told.append(edit)


class _GraphKept:
    """The part of a graph a persistent node persists on: its change log, its active formats, and who is told."""

    def __init__(self) -> None:
        self.changes = ChangeLog(None)
        self.active_formats = ["markdown", "drawio"]
        self.failures_told = _Told()


def _failure(call) -> Exception | None:
    """What call raised; none when it raised nothing."""
    try:
        call()
    except Exception as failure:  # noqa: BLE001 - the examples check what was raised
        return failure
    return None


def _again(failure: Exception | None) -> None:
    """Raise failure again, so an example checks what a call raised."""
    if failure is not None:
        raise failure


def _edited_node(base: type, made) -> object:
    """A node of base whose rename persists itself and writes markdown as a file of its practice does, on a graph kept
    apart from any session."""
    graph = _GraphKept()
    outcome = {"written": True}

    def rename(self, name: str) -> object:
        if outcome["written"] is FileChangedOutside:
            raise FileChangedOutside(Path("cart.md"), ["# Cart\n"], ["# Cart by hand\n"])
        if outcome["written"] is ValueError:
            raise ValueError("the name is refused")
        self.name = name
        return self

    kind = type(f"Edited{base.__name__}", (base,), {
        "persisted_on": property(lambda self: graph),
        "change_file": property(lambda self: "cart.md"),
        "change_path": property(lambda self: "cart"),
        "formats_active": property(lambda self: ["markdown"]),
        "rename": persisted(rename),
    })
    node = made(kind)
    return node, graph, outcome


with shared_context("a persistent node of a practice"):
    with before.each:
        self.node, self.graph, self.outcome = _edited_node(*PRACTICE_NODES[self.practice])
        self.first_name = self.node.name

    with context("that is renamed"):
        with before.each:
            self.node.rename("Basket")

        with it("should keep the change in its graph's log"):
            expect([(change.operation, change.arguments) for change in self.graph.changes.after(0)]).to(equal([("rename", {"name": "Basket"})]))

        with it("should make the change"):
            expect(self.node.name).to(equal("Basket"))

        with it("should record its own format passed the change"):
            expect(self.graph.changes.position_of("markdown")).to(equal(1))

    with context("that is renamed while a format active for the graph does not write it"):
        with before.each:
            self.node.rename("Basket")

        with it("should pass the change in that format, which holds nothing of the node"):
            expect(self.graph.changes.position_of("drawio")).to(equal(1))

    with context("that is renamed in a file changed by hand"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.renaming = _failure(lambda: self.node.rename("Basket"))

        with it("should refuse the rename for the chat that asked, saying it waits in the log"):
            expect(lambda: _again(self.renaming)).to(raise_error(EditWaitsInChangeLog, contain("waits in the change log")))

        with it("should tell the hand edit with its difference"):
            expect([type(each).__name__ for each in self.graph.failures_told.told]).to(equal(["HandEdit"]))

        with it("should keep the change in the log for a synch"):
            expect(self.graph.changes.behind("markdown")).to(equal(1))

        with it("should write no later change before the synch"):
            self.outcome["written"] = True
            _failure(lambda: self.node.rename("Trolley"))
            expect(self.node.name).to(equal(self.first_name))

    with context("that is renamed with a name its edit refuses"):
        with before.each:
            self.outcome["written"] = ValueError

        with it("should raise the refusal"):
            expect(lambda: self.node.rename("Basket")).to(raise_error(ValueError))

        with it("should take the change out of the log"):
            try:
                self.node.rename("Basket")
            except ValueError:
                pass
            expect(self.graph.changes.after(0)).to(be_empty)

    with context("whose format active for it cannot write one node's lines"):
        with before.each:
            type(self.node).formats_active = property(lambda node: ["markdown", "drawio"])
            self.node.rename("Basket")

        with it("should tell the chat the format failed, never skipping it in silence"):
            expect([each.format for each in self.graph.failures_told.told]).to(equal(["drawio"]))

        with it("should keep the change waiting for that format"):
            expect(self.graph.changes.behind("drawio")).to(equal(1))



with shared_context("a persistent node of a practice not yet finding its nodes again"):
    with before.each:
        self.node, self.graph, self.outcome = _edited_node(*PRACTICE_NODES[self.practice])

    with context("whose change a synch replays"):
        with it("should refuse to replay it, naming the change"):
            change = self.node.change("rename", {"name": "Basket"})
            expect(lambda: type(self.node).replayed_at(change, None)).to(raise_error(NodeNotReplayable))


with description("a persistent node of each practice"):
    with context("of clean engineering"):
        with before.each:
            self.practice = "clean engineering"

        with included_context("a persistent node of a practice"):
            pass

    with context("of ddd"):
        with before.each:
            self.practice = "ddd"

        with included_context("a persistent node of a practice"):
            pass

    with context("of ux"):
        with before.each:
            self.practice = "ux"

        with included_context("a persistent node of a practice"):
            pass

        with included_context("a persistent node of a practice not yet finding its nodes again"):
            pass

    with context("of bdd"):
        with before.each:
            self.practice = "bdd"

        with included_context("a persistent node of a practice"):
            pass

        with included_context("a persistent node of a practice not yet finding its nodes again"):
            pass

    with context("of source code"):
        with before.each:
            self.practice = "source code"

        with included_context("a persistent node of a practice"):
            pass

        with included_context("a persistent node of a practice not yet finding its nodes again"):
            pass
