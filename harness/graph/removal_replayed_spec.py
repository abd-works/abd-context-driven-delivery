"""A removal the graph replays from its change log once the node is gone from the graph: a format that kept no file of
the node's own besides the file the removal was made in, as markdown keeps none for a screen of a UX map's JSON
document, has nothing to take out, so it counts the removal as written; a file of a format the node was written in that
no longer holds it counts it as written too. Neither leaves the change waiting for the format, nor tells a failure
(issue #199: markdown could not write change 382, the removal of a screen ux.json already held, and every later change
of the map waited behind it)."""

from pathlib import Path
from types import SimpleNamespace

from expects import be_empty, equal, expect
from mamba import before, context, description, it

from harness.agent_tools.tool_call import ToolCall
from harness.graph.change_log import FidelityFormat, NodeChange
from harness.graph.graph import Graph
from harness.graph.persistent_node import PersistentNode, PersistentNodeNotFound
from harness.graph.removal_places import RemovalPlaces
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices
from cdd_guidance.practices.ux.model.json.nodes import JsonScreen  # noqa: E402

_SCREEN = "guidance-page/guidance-page-work-in-a-session-2"
_MAP_FILE = "harness/.context/ux/ux.json"
_UX_MARKDOWN = FidelityFormat("ux", "ia", "markdown")


def _screen_removed() -> NodeChange:
    """The removal of a screen made in the UX map's JSON document, kept with no other file of the screen's own."""
    return NodeChange(f"{JsonScreen.__module__}.{JsonScreen.__qualname__}", _SCREEN, _MAP_FILE, "remove", node_name="Guidance page — Work in a session 2", practice="ux")


class _Told(WriteFailuresTold):
    """Who is told the graph's write failures, as a chat is: each kept to be read."""

    def __init__(self) -> None:
        self.told: list = []

    def failed(self, failure: FailedWrite) -> None:
        self.told.append(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self.told.append(edit)


class _GraphWithMarkdownChosen(Graph):
    """A graph whose one active format is markdown, chosen for the UX map's information architecture, and which holds
    the removed screen no longer, as the graph reads ux.json after the removal."""

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [_UX_MARKDOWN]

    def _found_for(self, change: NodeChange, call: ToolCall) -> tuple[PersistentNode, bool]:
        raise PersistentNodeNotFound(change.file, change.node_path, JsonScreen)


class _CardedNode(PersistentNode):
    """A kind of node written on a card besides the file its tools name, which its card no longer holds."""

    @classmethod
    def load(cls, file: str, read_path: str, *, call: ToolCall) -> PersistentNode:
        raise PersistentNodeNotFound(file, read_path, cls)


class _Reads:
    """The graph's reading of files: each file read again, read into nothing."""

    def refresh(self, paths: list[str], apart: bool, checks: bool = True) -> None:
        """Read nothing."""


with description("a removal replayed from the change log, its node gone from the graph"):
    with context("in a format that kept no file of the node's own, as markdown keeps none for a UX map's JSON screen"):
        with it("should count the removal as written there"):
            expect(JsonScreen.removal_replayed_in(Graph(), _screen_removed(), "markdown", ToolCall())).to(equal(True))

        with context("as the graph synchs its formats"):
            with before.all:
                self.graph = _GraphWithMarkdownChosen()
                self.graph.failures_told = _Told()
                self.graph.changes.append(_screen_removed())
                self.synched = self.graph.synch(ToolCall())

            with it("should leave no change waiting for the format"):
                expect(self.graph.changes.waiting_for(_UX_MARKDOWN)).to(be_empty)

            with it("should tell no failed write"):
                expect(self.graph.failures_told.told).to(be_empty)

    with context("in a card that no longer holds the node"):
        with it("should count the removal as written there"):
            change = NodeChange(f"{_CardedNode.__module__}.{_CardedNode.__qualname__}", "m/order", "order.py", "remove", practice="cart", written_at=RemovalPlaces(cards={"markdown": "model.md"}))
            graph = SimpleNamespace(practices=SimpleNamespace(named=lambda key: SimpleNamespace(reading=SimpleNamespace(in_graph=SimpleNamespace(source_root=".")))), reads=_Reads())
            expect(_CardedNode.removal_replayed_in(graph, change, "markdown", ToolCall())).to(equal(True))
