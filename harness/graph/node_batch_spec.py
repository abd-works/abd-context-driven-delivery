"""A batch of node edits made in one call: each edit answered by the tool its name publishes, in order, through the
server that answers the call, stopping at the first that fails; each file written once, at the end, and one changed by
hand meanwhile told and left waiting. The server is faked at the MCP host the call names."""

import os
import shutil
import typing
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.change_log import ChangeLog, ChangeSource, FidelityFormat, NodeChange
from harness.graph.file_texts import FileTexts
from harness.graph.graph_practices import GraphPractices
from harness.graph.graph_reads import GraphHeldElsewhere
from harness.graph.node_batch import BATCH_WAITS_FOR_GRAPH, EditAnswered, NodeBatch
from harness.graph.node_batch import logger as node_batch_logger
from harness.graph.persistent_node import PersistentNode
from harness.graph.refused_writes_spec_support import NoFilesWait, NothingTakenOut
from harness.process.file_swap import FileSwap
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE, UnknownPractice
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ux.ux import Ux
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MARKDOWN = FidelityFormat("stories", "story_map", "markdown")
_DRAWIO = FidelityFormat("stories", "story_map", "drawio")
# The practices the edited graph holds: Stories and Clean Engineering, made once, as a session makes them once.
_HELD = [practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")]
# The node class each tool's prefix is published on, as a node toolset names its practice (``ModelNode.practice_class``).
_PRACTICE_OF_TOOL = {"story.": Stories, "ooad-class.": CleanEngineering, "screen.": Ux}


class _FailuresHeard(WriteFailuresTold):
    """The chat a write failure is told to, which keeps what it heard."""

    def __init__(self) -> None:
        self.hand_edits: list[HandEdit] = []
        self.failed_writes: list[FailedWrite] = []

    def failed(self, failure: FailedWrite) -> None:
        self.failed_writes.append(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self.hand_edits.append(edit)


class _Reads:
    """The graph's reads, held unchanging by taking the change log's turn, as no file is read into this graph; the
    practices each block named kept."""

    def __init__(self, changes: ChangeLog) -> None:
        self._changes = changes
        self.named: list[list[str] | None] = []
        # How long each block waited for the graph at most, and what holds the graph past that, when another call does.
        self.waited_within: list[float | None] = []
        self.held_by = ""

    @contextmanager
    def unchanging(self, practices, within=None):
        self.named.append(practices)
        self.waited_within.append(within)
        if self.held_by:
            raise GraphHeldElsewhere(self.held_by, within)
        turns = self._changes.taking_turns
        turns.acquire()
        try:
            yield
        finally:
            turns.release()


class _EditedGraph:
    """The graph a batch edits: its change log kept in memory, the text of its files, and who hears its failures."""

    def __init__(self) -> None:
        self.changes = ChangeLog(None)
        self.reads = _Reads(self.changes)
        self.file_texts = FileTexts()
        self.files_waiting = NoFilesWait()
        self.edits_taken_out = NothingTakenOut()
        self.failures_told = _FailuresHeard()
        self.answers_put_off = False
        # The practices the graph holds, Stories and Clean Engineering, none of them open.
        self.practices = GraphPractices(self, _HELD)
        self.active_fidelity_formats = [_MARKDOWN, _DRAWIO]

    def fidelity_formats_declaring(self, path: str, format: str) -> list[FidelityFormat]:
        """The fidelity format whose outputs name path: the markdown file the story map's, the drawing its drawio."""
        return {"map.md": [_MARKDOWN], "map.drawio": [_DRAWIO]}.get(path, [])

    # No practice is open, so the nodes an edit made and the nodes the graph no longer holds are given by the example.
    made: list = []
    gone: set = set()

    def made_in_tree(self, nodes: list) -> list:
        """The entries of the nodes the example says the edit made, none by default."""
        return self.made

    def changed_in_tree(self, node_id: str) -> list:
        """The entry of node_id, as the tree shows it now, or none for a node the graph no longer holds."""
        return [] if node_id in self.gone else [f"entry of {node_id}"]


class _NodeLeavingLines(PersistentNode):
    """A node whose edit left lines as they were, which it tells with its answer."""

    def __init__(self, left: list[str]) -> None:
        self._left = left

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        return {"lines_left": self._left}


class _NodeAnsweredAs(PersistentNode):
    """A node an edit changed, answered by its id as a node tool answers it (``PersistentNode.as_answered``)."""

    def __init__(self, node_id: str) -> None:
        self._id = node_id

    def as_answered(self) -> object:
        return {"node_id": self._id}

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        return {}


class _Toolsets:
    """The checkout's toolsets as the MCP host answers each tool: an edit keeps one change in the log, adds its name as
    a line of the markdown file and of the drawing beside it, and passes each format; it answers whether its answer was
    put off. A tool named "missing" fails, one named "by hand" changes the markdown file by hand first, and one named
    "drawn only" changes the markdown file by hand and writes only the drawing. One named "leaves lines" notes a node
    that tells the lines its edit left. A screen's tool fails as a node tool
    does whose practice the graph does not hold."""

    def __init__(self, graph: _EditedGraph, root: Path) -> None:
        self._graph = graph
        self._root = root
        self.answered: list[str] = []

    def enrolled(self, tool: str) -> SimpleNamespace:
        """The tool published as tool: on the node class of the practice its prefix names (``_PRACTICE_OF_TOOL``), else
        on no node class of a practice."""
        kind = next((kind for prefix, kind in _PRACTICE_OF_TOOL.items() if tool.startswith(prefix)), None)
        return SimpleNamespace(toolset=SimpleNamespace(practice_class=kind) if kind is not None else SimpleNamespace())

    def answer(self, tool: str, call: ToolCall) -> object:
        self.answered.append(tool)
        if tool == "missing":
            raise LookupError("no node at that path")
        if tool == "changes":
            return self._changed(call.arguments)
        if tool == "taken back":
            self._written_and_taken_back(self._root / "map.md", call.arguments["name"])
        if tool.startswith("screen."):
            raise UnknownPractice("Ux", tuple(self._graph.practices.held))
        if tool in ("by hand", "drawn only"):
            _changed_by_hand(self._root / "map.md")
        position = self._graph.changes.append(NodeChange("stories.Story", "add-book", "map.md", "rename", {"name": call.arguments["name"]}, ChangeSource.CHAT, practice="stories")).position
        files = (("map.drawio", _DRAWIO),) if tool == "drawn only" else (("map.md", _MARKDOWN), ("map.drawio", _DRAWIO))
        for file, written in files:
            path = self._root / file
            self._graph.file_texts.write(path, [*self._graph.file_texts.of(path), call.arguments["name"] + "\n"])
            self._graph.changes.passed(written, position)
        # As a node tool notes the node it changed on the call being answered (PersistentNode.persist).
        if CALLS_BEING_ANSWERED.current is not None:
            CALLS_BEING_ANSWERED.current.edited = _NodeLeavingLines([call.arguments["name"]]) if tool == "leaves lines" else {"story": call.arguments["name"]}
        return {"named": call.arguments["name"], "put_off": self._graph.answers_put_off}


    def _changed(self, arguments: dict) -> object:
        """Keep each change arguments names, as a node tool's edit keeps its changes, and note the node it edited."""
        for change in arguments["changes"]:
            self._graph.changes.append(NodeChange("stories.Story", change["path"], "map.md", change["operation"], change.get("arguments", {}), ChangeSource.CHAT, practice="stories", new_path=change.get("new_path", "")))
        CALLS_BEING_ANSWERED.current.edited = _NodeAnsweredAs(arguments["edited"])
        return {}

    def _written_and_taken_back(self, path: Path, name: str) -> None:
        """Write name as a line of the file at path, then fail, putting the file back as it was, as a node tool's edit
        that fails after writing its lines is taken back (``FileTexts.put_back``)."""
        before = self._graph.file_texts.of(path)
        self._graph.file_texts.write(path, [*before, name + "\n"])
        self._graph.file_texts.write_held()
        self._graph.file_texts.write(path, before)
        raise KeyError(("path", "customer", "credentials"))


class _Host:
    def __init__(self, toolsets: _Toolsets) -> None:
        self.checkout_toolsets = toolsets


def _changed_by_hand(path: Path) -> None:
    """Change the file as another hand does, a moment later than it was kept, so its modification time moves."""
    path.write_text("By hand\n", encoding="utf-8")
    later = path.stat().st_mtime_ns + 2_000_000_000
    os.utime(path, ns=(later, later))


class _MarkdownUnwritable(FileSwap):
    """The whole-file write of a system that will not write the markdown file, as Windows refuses one another process
    maps into memory: every other file is written."""

    def write_bytes(self, data: bytes) -> None:
        if self._target.name == "map.md":
            raise OSError(22, "Invalid argument")
        super().write_bytes(data)


def _node_telling_its_unwritten_formats(graph: _EditedGraph) -> SimpleNamespace:
    """A node on graph that tells a failed write of the markdown format as a persistent node does after an edit's
    answer (PersistentNode._told_unwritten), the format being behind each change."""
    node = SimpleNamespace(persisted_on=graph, _other_formats=lambda drawings: ["markdown"], fidelity_formats_on=lambda format: [_MARKDOWN], file_in=lambda format: "map.md")
    node._told_failed = lambda failure, log: PersistentNode._told_failed(node, failure, log)
    return node


def _edit(name: str, tool: str = "story.rename") -> dict:
    return {"tool": tool, "arguments": {"name": name}}


with description("a batch of node edits made in one call"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made()).resolve()
        (self.root / "map.md").write_text("", encoding="utf-8")
        (self.root / "map.drawio").write_text("", encoding="utf-8")
        self.graph = _EditedGraph()
        self.toolsets = _Toolsets(self.graph, self.root)
        self.call = ToolCall({}, self.root, ToolRequest(tool="graph.batch", mcp_host=_Host(self.toolsets)))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that every edit makes"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two"), _edit("Three")])

        with it("should answer each edit by its tool, in order"):
            expect(self.toolsets.answered).to(equal(["story.rename", "story.rename", "story.rename"]))

        with it("should answer the position each edit kept its change at"):
            expect([edit.position for edit in self.answer.edits]).to(equal([1, 2, 3]))

        with it("should answer the first and last positions the batch kept"):
            expect((self.answer.first_position, self.answer.last_position)).to(equal((1, 3)))

        with it("should put off every edit's answer but the last's"):
            expect([edit.answered["put_off"] for edit in self.answer.edits]).to(equal([True, True, False]))

        with it("should answer what the last edit answered"):
            expect(self.answer.answer).to(equal({"named": "Three", "put_off": False}))

        with it("should no longer put off an edit's answer once it is made"):
            expect(self.graph.answers_put_off).to(equal(False))

        # So a batch of Stories and UX edits is made while the rest of a whole read is read, and any other waits for it.
        with it("should hold the graph unchanging for the practice of its edits' nodes"):
            expect(self.graph.reads.named).to(equal([["stories"]]))

        with it("should name each file written once, from the project's root"):
            expect(self.answer.files_written).to(equal(["map.md", "map.drawio"]))

        with it("should name the format of each file written"):
            expect(self.answer.formats_written).to(equal(["markdown", "drawio"]))

        with it("should write each file as its edits left it"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal("One\nTwo\nThree\n"))

        with it("should keep where each format stands on disk"):
            expect(self.graph.changes.position_of(_DRAWIO)).to(equal(3))

    # Card 39a63bad59b9: a chat's graph.batch was sent the last edit's whole model, as a node tool answers it, though a
    # chat's call of one edit is sent only the node it changed; card 5fa4d5351c19: a view's was, several MB of a story map
    # for one story renamed.
    with context("that a call makes, each edit noting the node it changed"):
        with before.each:
            with CALLS_BEING_ANSWERED.answering(self.call):
                self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two")])

        with it("should answer the node the last edit changed"):
            expect(self.answer.answer).to(equal({"story": "Two"}))

        with it("should answer each edit's changed node in place of its tool's answer"):
            expect([edit.answered for edit in self.answer.edits]).to(equal([{"story": "One"}, {"story": "Two"}]))

    with context("that a chat's call makes, an edit before the last leaving lines its node tells"):
        with before.each:
            with CALLS_BEING_ANSWERED.answering(self.call):
                self.answer = NodeBatch(self.graph, self.call).answered([_edit("One", "leaves lines"), _edit("Two")])

        with it("should tell with each edit what its node tells"):
            expect([edit.told for edit in self.answer.edits]).to(equal([{"lines_left": ["One"]}, {}]))

    # Card d0a4d2f67de2, 2026-12-19: the person's rename of a sub-epic in the Knowledge Graph said Saving for minutes and
    # never answered, its graph.batch waiting for the graph behind another call's read of it.
    with context("while another call holds the graph past the batch's wait"):
        with before.each:
            self.graph.reads.held_by = "session.graph_branch"
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two")])

        with it("should wait for the graph no longer than a page waits for an edit's answer"):
            expect(self.graph.reads.waited_within).to(equal([BATCH_WAITS_FOR_GRAPH]))

        with it("should make no edit"):
            expect(self.toolsets.answered).to(equal([]))

        with it("should answer its first edit failed, naming what held the graph, so the page shows it as a failure"):
            expect([(edit.tool, edit.failure, edit.refusal) for edit in self.answer.edits]).to(equal([("story.rename", f"GraphHeldElsewhere: The graph was held by session.graph_branch for longer than {BATCH_WAITS_FOR_GRAPH:g} s, so the edit was not made: try it again once that is done.", "")]))

        with it("should keep no position"):
            expect((self.answer.first_position, self.answer.last_position)).to(equal((0, 0)))

    with context("that an edit fails part way"):
        with before.each:
            with patch.object(node_batch_logger, "error") as self.logged:
                self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Lost", "missing"), _edit("Two")])

        with it("should make no edit after it"):
            expect(self.toolsets.answered).to(equal(["story.rename", "missing"]))

        with it("should hold the graph unchanging for no named practice, as one tool is published on no node class"):
            expect(self.graph.reads.named).to(equal([None]))

        with it("should name its failure"):
            expect(self.answer.edits[-1].failure).to(equal("LookupError: no node at that path"))

        with it("should say the batch failed"):
            expect(self.answer.failed).to(equal(True))

        # Card c03d9fe96bb4: a batch's failed edit left nothing in the server's log, so an AttributeError a chat saw
        # (issue 302) could not be followed to the line that raised it.
        with it("should log its failure in the server's log with where it was raised"):
            expect([(call.args[1], type(call.kwargs.get("exc_info")).__name__) for call in self.logged.call_args_list]).to(equal([("MCP tool graph.batch failed at missing: LookupError: no node at that path", "LookupError")]))

        with it("should keep the edits before it in their files"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal("One\n"))

    # Card bcdb56d26ba1: a batch whose one edit failed after writing its lines, which were taken back, said it wrote
    # the file, so the chat read the failed edit as written.
    with context("that its first edit fails after writing its lines and taking them back"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("Lost", "taken back")])

        with it("should leave the file as it was"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal(""))

        with it("should name no file written"):
            expect(self.answer.files_written).to(equal([]))

    with context("that an edit fails after writing its lines and taking them back, behind one it kept"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Lost", "taken back")])

        with it("should keep the edit before it in its file"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal("One\n"))

        with it("should name the files the kept edit wrote"):
            expect(self.answer.files_written).to(equal(["map.md", "map.drawio"]))

    with context("that its edits change the nodes of two practices"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Cart", "ooad-class.rename")])

        # A batch naming Clean Engineering waits for the rest of a whole read that read Stories and UX first.
        with it("should hold the graph unchanging for both practices"):
            expect(self.graph.reads.named).to(equal([["stories", "clean_engineering"]]))

        with it("should open neither practice to name it"):
            expect(list(self.graph.practices.opened)).to(equal([]))

    # Card ae5f4f980a07: naming the practices opened each one, before the batch held the graph's reads, and a tool whose
    # practice the graph does not hold refused the whole batch with UnknownPractice.
    with context("that an edit changes the node of a practice the graph does not hold"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Home", "screen.rename")])

        with it("should hold the graph unchanging for no named practice"):
            expect(self.graph.reads.named).to(equal([None]))

        with it("should make the edits before it"):
            expect(self.toolsets.answered).to(equal(["story.rename", "screen.rename"]))

        with it("should answer that edit by its failure"):
            expect(self.answer.edits[-1].failure.split(":")[0]).to(equal("UnknownPractice"))

    with context("that a file is changed by hand while the batch holds its writes"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two", "by hand"), _edit("Three")])

        with it("should keep the hand edit in the file"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal("By hand\n"))

        with it("should name the file waiting for graph.synch"):
            expect(self.answer.files_waiting).to(equal(["map.md"]))

        with it("should still write every other file"):
            expect(self.answer.files_written).to(equal(["map.drawio"]))

        with it("should tell the chat the hand edit, from the first change the file did not take"):
            expect([(edit.format, edit.change.position) for edit in self.graph.failures_told.hand_edits]).to(equal([("markdown", 1)]))

        with it("should leave its format waiting for every edit of the batch"):
            expect(self.graph.changes.behind(_MARKDOWN)).to(equal(3))

        with it("should keep every edit in the change log"):
            expect(self.graph.changes.last_position).to(equal(3))

        with it("should not say the batch failed"):
            expect(self.answer.failed).to(equal(False))

    # Card ff092ef022bc: a graph.batch whose write of one story test file Windows refused (OSError Errno 22) stopped
    # writing there, so the files after it were never written though the log kept them passed.
    with context("that the system will not write a file once the edits are made"):
        with before.each:
            with patch("harness.graph.file_texts.FileSwap", _MarkdownUnwritable):
                self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two")])

        with it("should keep the file as it was"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal(""))

        with it("should still write every other file"):
            expect((self.root / "map.drawio").read_text(encoding="utf-8")).to(equal("One\nTwo\n"))

        with it("should name the file waiting for graph.synch"):
            expect(self.answer.files_waiting).to(equal(["map.md"]))

        with it("should tell the chat the failed write, from the first change the file did not take"):
            expect([(failed.format, failed.change.position) for failed in self.graph.failures_told.failed_writes]).to(equal([("markdown", 1)]))

        with it("should leave its format waiting for every edit of the batch"):
            expect(self.graph.changes.behind(_MARKDOWN)).to(equal(2))

        with it("should hold the failure told for every change of the batch, so no later write tells it again"):
            expect([self.graph.changes.failure_covers("markdown", position) for position in (1, 2)]).to(equal([True, True]))

        # Card 1d01cf80a60d: each change of the batch the drawing's write failed for told the chat again.
        with it("should tell the chat the failed write once, when each change of the batch then reaches the write after its answer"):
            node = _node_telling_its_unwritten_formats(self.graph)
            for change in self.graph.changes.after(0):
                PersistentNode._told_unwritten(node, change, True, KeyError("the drawing cannot be drawn"))
            expect([(failed.format, failed.change.position) for failed in self.graph.failures_told.failed_writes]).to(equal([("markdown", 1)]))

        with it("should not hold the failure told for a change after the batch"):
            expect(self.graph.changes.failure_covers("markdown", 3)).to(equal(False))

        with it("should leave the format of the file written where it stood"):
            expect(self.graph.changes.behind(_DRAWIO)).to(equal(0))

    with context("that a file is changed by hand while later edits write only another fidelity's file"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two", "drawn only")])

        with it("should leave the format of the fidelity whose file was refused waiting from the change it missed"):
            expect(self.graph.changes.position_of(_MARKDOWN)).to(equal(0))

        with it("should keep the change that wrote no file of that fidelity as one it took"):
            expect(self.graph.changes.has_taken(_MARKDOWN, 2)).to(equal(True))

        with it("should leave the format of the fidelity whose file was written where it stood"):
            expect(self.graph.changes.position_of(_DRAWIO)).to(equal(2))

    # GitHub #193: a UX batch answered a Clean Engineering drawing among its files written, and held a server thread
    # for over a minute: an earlier edit's drawing, waiting to be drawn after its answer, was drawn inside the batch's
    # held writes, by the first edit the batch made.
    with context("that comes while an earlier edit's drawing still waits to be drawn after its answer"):
        with before.each:
            self.made: list[str] = []
            earlier = self.root / "earlier.drawio"

            def earlier_write() -> None:
                self.made.append("earlier drawing")
                self.graph.file_texts.write(earlier, ["Drawn\n"])

            original = self.toolsets.answer

            def answered(tool: str, call: ToolCall) -> object:
                self.made.append(call.arguments["name"])
                return original(tool, call)

            self.toolsets.answer = answered
            with patch("harness.graph.writes_after_answer.threading.Thread"):
                WRITES_AFTER_ANSWER.of(self.graph.changes).add(earlier_write)
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two")])
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should make its own edits without waiting for the drawing"):
            expect(self.made).to(equal(["One", "Two", "earlier drawing"]))

        with it("should name only the files its own edits wrote"):
            expect(self.answer.files_written).to(equal(["map.md", "map.drawio"]))

        with it("should leave the earlier edit's drawing as it was drawn"):
            expect((self.root / "earlier.drawio").read_text(encoding="utf-8")).to(equal("Drawn\n"))

    # Card 38c7226e5cc5: an edit answers the node it edited as changed, at the entry the tree shows it at now, when it
    # made nothing or gave a node another path (NodeBatch._made), so the page draws it where the graph holds it.
    with context("that a chat's call makes, each edit changing a node"):
        with before.each:
            self.graph.made, self.graph.gone = [], set()

        def changed_by(self, edited: str, *changes: dict) -> list:
            with CALLS_BEING_ANSWERED.answering(self.call):
                return NodeBatch(self.graph, self.call).answered([{"tool": "changes", "arguments": {"edited": edited, "changes": list(changes)}}]).edits[0].changed

        with it("should answer a node renamed to its own name as changed, where it stands"):
            expect(self.changed_by("sell/add-book", {"path": "sell/add-book", "operation": "rename", "arguments": {"name": "Add Book"}, "new_path": "sell/add-book"})).to(equal(["entry of sell/add-book"]))

        with it("should answer nothing changed for a node it removed"):
            self.graph.gone = {"sell/add-book"}
            expect(self.changed_by("sell/add-book", {"path": "sell/add-book", "operation": "remove"})).to(equal([]))

        with it("should answer a node moved beside its siblings as changed, where it stands"):
            expect(self.changed_by("sell/add-book", {"path": "sell/add-book", "operation": "move_before", "arguments": {"other": "sell/pay"}})).to(equal(["entry of sell/add-book"]))

        with it("should answer the node it edited as changed beside the nodes it made, when it moved another node"):
            self.graph.made = ["entry of sell/add-book/one-book"]
            expect(self.changed_by("sell/add-book", {"path": "sell/add-book/one-book", "operation": "new_scenario"}, {"path": "sell/old-book", "operation": "rename", "arguments": {"name": "New Book"}, "new_path": "sell/new-book"})).to(equal(["entry of sell/add-book"]))

        with it("should answer no node changed when it only made nodes"):
            self.graph.made = ["entry of sell/add-book/one-book"]
            expect(self.changed_by("sell/add-book", {"path": "sell/add-book/one-book", "operation": "new_scenario"})).to(equal([]))

    with context("that no server answers"):
        with before.each:
            self.answer = NodeBatch(self.graph, ToolCall({}, self.root)).answered([_edit("One")])

        with it("should name the missing server as the failure"):
            expect(self.answer.edits[0].failure.split(":")[0]).to(equal("NoServerToAnswer"))

    with context("that holds no edit"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([])

        with it("should keep no position"):
            expect((self.answer.first_position, self.answer.last_position, self.answer.answer)).to(equal((0, 0, None)))


with description("an edit's answer, as the installer reads it to write the language adapters"):
    with it("should name every type of its arguments, so its hints can be evaluated"):
        expect(sorted(typing.get_type_hints(EditAnswered.__init__))).to(equal(["answer", "changed", "edited", "failure", "made", "position", "refusal", "return", "told", "tool"]))

    with it("should name the type of the nodes it made"):
        expect(str(typing.get_type_hints(EditAnswered.made.fget)["return"])).to(equal("list[harness.graph.explorer.MadeInTree]"))
