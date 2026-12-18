"""A persistent node: the base node of every practice, whose edits are kept in its graph's change log before they are
made, then written in its own format, and in each other format active for it. The same behaviours run for the node of
each practice."""

import tempfile
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from expects import be, be_empty, contain, equal, expect, raise_error
from mamba import after, before, context, description, included_context, it, shared_context

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.edit_write import EditWrite
from harness.graph.change_log import ChangeLog, ChangeSource, FidelityFormat, NodeChange
from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.graph.graph_reads import GraphLetGo
from harness.graph.moves_told import MovesTold
from harness.graph.persistent_node import OwnLinesNotWritten, persisted
from harness.graph.refused_writes_spec_support import NoFilesWait, NothingTakenOut
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.graph.node_rename import NodeNotRenamable
from harness.graph.write_failures import EditNotSaved, EditWaitsInChangeLog, FailedWrite, HandEdit, NodeLeftAsItWas, WriteFailuresTold
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices
from cdd_guidance.practices.bdd.model.bdd_model import BddModel  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode  # noqa: E402
from cdd_guidance.practices.ddd.model.building_blocks import InvariantObject  # noqa: E402
from cdd_guidance.practices.source_code.code_read_with import CodeReadWith  # noqa: E402
from cdd_guidance.practices.ux.model.ux_node import UxNode  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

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


class _Written:
    """Where a fidelity's files are written: a drawing beside none of them."""

    def saved_beside(self, file, format: str) -> None:
        return None


class _Chosen:
    """What a session keeps for one fidelity: the formats switched on for it, and where its files are written."""

    def __init__(self, formats: list[str]) -> None:
        self.chosen_formats = formats
        self.written = _Written()


class _Fidelity:
    """A fidelity of the node's practice, as a session has it: its name, its practice, and the formats chosen for it."""

    def __init__(self, name: str, formats: list[str]) -> None:
        self.name = name
        # Its practice's formats name no adapter of a format for each fidelity, so every fidelity draws a drawing alike.
        self.practice_guidance = type("Practice", (), {"key": "cart", "formats": SimpleNamespace(chosen_by_fidelity=lambda format: False)})()
        self.session_output = _Chosen(formats)


MARKDOWN = FidelityFormat("cart", "model", "markdown")
DRAWIO = FidelityFormat("cart", "model", "drawio")
WHITEBOARD = FidelityFormat("cart", "model", "claude_artifact")


class _Reads:
    """The graph's reading of files: each file read again into it, and what reading one changes. It reads every file
    whole, never by names."""

    opened_by_names = False

    def __init__(self) -> None:
        self.refreshed: list[list[str]] = []
        self.on_refresh = lambda: None
        # Whether the graph is held unchanging now, and whether it was while each change was made.
        self.held = False
        self.held_as_changed: list[bool] = []

    @contextmanager
    def unchanging(self, practices):
        held, self.held = self.held, True
        try:
            yield
        finally:
            self.held = held

    def unchanging_after_answer(self, practices):
        return self.unchanging(practices)

    def refresh(self, paths: list[str], checks: bool = True) -> None:
        self.refreshed.append(paths)
        self.on_refresh()


class _Practices:
    """The practices of a graph, as a rename finds the nodes its practice holds at a path: none, until an example puts a
    node at a path."""

    def __init__(self) -> None:
        self.at_paths: dict[str, list] = {}
        # The practices read into the graph, whose nodes may link the node an edit renames or moves: none.
        self.opened: dict[str, object] = {}

    def of(self, kind: type) -> SimpleNamespace:
        return SimpleNamespace(reading=SimpleNamespace(in_graph=SimpleNamespace(nodes_at_path=lambda path: list(self.at_paths.get(path, [])))))

    def key_of(self, kind: type) -> str:
        return "fake"


class _GraphKept:
    """The part of a graph a persistent node persists on: its change log, its active formats, who is told, and its
    reading of files."""

    def __init__(self) -> None:
        self.changes = ChangeLog(None)
        self.active_formats = ["markdown", "drawio"]
        self.failures_told = _Told()
        self.moves_told = MovesTold()
        self.reads = _Reads()
        self.file_texts = FileTexts()
        self.files_waiting = NoFilesWait()
        self.edits_taken_out = NothingTakenOut()
        # Whether the graph replays its log as it loads, as Graph.replayed_from_log marks it.
        self.replaying_log = False
        # The node the graph holds now, which a write made after an edit's answer finds its change's node by.
        self.held: object | None = None
        self.practices = _Practices()
        # The file that still holds the node as it was once a format wrote an edit; none by default.
        self.left_in_file = ""

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [FidelityFormat("cart", "model", format) for format in self.active_formats]

    def refuse_left_in(self, change, format) -> None:
        if self.left_in_file:
            raise NodeLeftAsItWas(change, self.left_in_file)

    def node(self, node_id: str) -> None:
        """The node called node_id the graph holds: none, since this part of a graph holds no nodes, so a node edited
        is the node in hand."""
        return None

    def node_changed_by(self, change, call) -> object:
        if self.held is None:
            raise LookupError(f"no node at {change.node_path} in {change.file}")
        return self.held


def _names_a_practice(node) -> None:
    """Have node's kind name a practice, as every kind a practice reads does: the source code base names none of its own,
    so a rename of it has no practice's nodes to find a sibling among."""
    if type(node).practice_class is None:
        type(node).practice_class = _Practices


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


def _renamed_in_a_call(node, name: str, seen, chat: bool = False, from_a_view: bool = False, call: ToolCall | None = None):
    """Rename node in a call a view made, or a chat, or in call, holding the log's turn until the call answers, as the
    cdd server's call does, and answer what seen sees when it answers."""
    call = call or ToolCall(request=ToolRequest(answers_a_chat=chat, from_a_view=from_a_view))
    turns, answering = node.persisted_on.changes.taking_turns, CALLS_BEING_ANSWERED.answering(call)
    turns.acquire()
    answering.__enter__()
    try:
        node.rename(name)
        return seen()
    finally:
        answering.__exit__(None, None, None)
        turns.release()


def _edited_node(base: type, made) -> object:
    """A node of base whose rename persists itself and writes markdown as a file of its practice does, on a graph kept
    apart from any session."""
    graph = _GraphKept()
    outcome = {"written": True, "drawn": 0}

    def rename(self, name: str) -> object:
        graph.reads.held_as_changed.append(graph.reads.held)
        if outcome["written"] is FileChangedOutside:
            raise FileChangedOutside(Path("cart.md"), ["# Cart\n"], ["# Cart by hand\n"])
        if outcome["written"] is ValueError:
            raise ValueError("the name is refused")
        if outcome["written"] is PermissionError:
            raise PermissionError(13, "Permission denied", "cart.md")
        if outcome["written"] is OwnLinesNotWritten:
            raise OwnLinesNotWritten(self, "rename")
        self.name = name
        return self

    def incorporate(self, format: str, change: NodeChange) -> bool:
        # No fidelity's session keeps a drawing beside cart.md, and none is there, so drawio has no cell of it to write;
        # a drawing kept by a fidelity is counted as drawn, and one that cannot be opened raises an OSError naming no file.
        # A drawing format may be given its own outcome, by its name.
        outcome["drawn"] += 1
        outcome.setdefault("drawn_by", []).append(id(self))
        draws = outcome.get("draws", False)
        draws = draws.get(format, False) if isinstance(draws, dict) else draws
        if draws is OSError:
            raise OSError("the drawing is open in another program")
        if draws is KeyError:
            raise KeyError("cell cart-1 is drawn twice")
        if draws is FileChangedOutside:
            raise FileChangedOutside(Path("cart.drawio"), ["<mxfile/>\n"], ["<mxfile>by hand</mxfile>\n"])
        if draws is GraphLetGo:
            raise GraphLetGo("the session let go of the graph")
        if draws is OwnLinesNotWritten:
            raise OwnLinesNotWritten(self, "rename", 0)
        return draws

    def written_everywhere(self, change: NodeChange) -> None:
        # Each change finished, as a kind of node finishes one, such as a story's move moving its story files.
        outcome.setdefault("finished", []).append(change.operation)

    def refused_before_logging(self, edit: str, arguments) -> None:
        # A kind that tells from its file's lines that the edit would refuse it, as a class a concept of a name it has;
        # its lines read from a file changed by hand since the graph read it are refused as the write refuses them.
        if outcome.get("checked") is FileChangedOutside:
            raise FileChangedOutside(Path("cart.md"), ["# Cart\n"], ["# Cart by hand\n"])
        if outcome.get("refused_before_logging"):
            raise ValueError(f"{edit} to {arguments['name']} is refused before it is logged")

    kind = type(f"Edited{base.__name__}", (base,), {
        "persisted_on": property(lambda self: graph),
        "change_file": property(lambda self: "cart.md"),
        "change_path": property(lambda self: "cart"),
        "fidelities_writing": property(lambda self: self.__dict__.setdefault("_fidelities", [_Fidelity("model", ["markdown"])])),
        "incorporate": incorporate,
        "written_everywhere": written_everywhere,
        "refused_before_logging": refused_before_logging,
        "written_file": property(lambda self: Path(tempfile.gettempdir()) / "no-drawing-beside" / "cart.md"),
        "rename": persisted(rename),
    })
    node = made(kind)
    graph.held = node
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

        # Card 4d716955f33b: the log followed a renamed node to a path made from its name argument.
        with it("should keep on the change the path the graph gives it under its new name"):
            expect([change.new_path for change in self.graph.changes.after(0)]).to(equal(["basket"]))

        with it("should make the change"):
            expect(self.node.name).to(equal("Basket"))

        with it("should record its own format passed the change"):
            expect(self.graph.changes.position_of(MARKDOWN)).to(equal(1))

        # Card a8f3f31312ab: a read of files on another thread dropped a story's scenarios while an edit added one.
        with it("should be made while no read of files changes the graph"):
            expect(self.graph.reads.held_as_changed).to(equal([True]))

    # Card 354188e4ae03: an edit tool answers its whole model, a story's its story map of nearly a million characters,
    # which a chat is sent only the node edited in place of.
    with context("that is renamed in a chat's call whose answer is its whole model"):
        with before.each:
            self.call = ToolCall(request=ToolRequest(answers_a_chat=True))
            _renamed_in_a_call(self.node, "Basket", lambda: None, call=self.call)
            self.whole_model = PRACTICE_NODES[self.practice][1](type(self.node))

        with it("should offer the chat the node the call edited in place of the whole model, read once into what is sent"):
            from harness.installation.data_class import data_of

            expect(self.whole_model.for_chat(self.call)).to(equal(data_of(self.node)))

    with context("that is answered to a chat's call that edited nothing"):
        with it("should offer the chat itself"):
            expect(self.node.for_chat(ToolCall(request=ToolRequest(answers_a_chat=True)))).to(be(self.node))

    with context("that is renamed while a format active for the graph is switched off for its fidelity"):
        with before.each:
            self.node.rename("Basket")

        with it("should keep the change waiting for that fidelity's format, never passing it"):
            expect(self.graph.changes.behind(DRAWIO)).to(equal(1))

        with context("that the format is switched on for its fidelity and the change written again, as a synch does"):
            with before.each:
                self.outcome["draws"] = True
                self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
                self.node.write_in("drawio", self.graph.changes.after(0)[0])

            with it("should catch the fidelity's format up"):
                expect(self.graph.changes.behind(DRAWIO)).to(equal(0))

    with context("with another fidelity that has the format switched on and wrote the change"):
        with before.each:
            self.outcome["draws"] = True
            self.node.fidelities_writing.append(_Fidelity("code", ["drawio"]))
            self.node.rename("Basket")
            self.drawn = self.outcome["drawn"]

        with context("that the format is switched on for the first fidelity and the change written again"):
            with before.each:
                self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
                self.node.write_in("drawio", self.graph.changes.after(0)[0])

            with it("should catch the first fidelity's format up"):
                expect(self.graph.changes.behind(DRAWIO)).to(equal(0))

            with it("should not write the change in the node's files a second time"):
                expect(self.outcome["drawn"]).to(equal(self.drawn))

    with context("with another fidelity that has the format switched on and writes files the node is not written in"):
        with before.each:
            self.outcome["draws"] = True
            self.node.fidelities_writing.append(_Fidelity("code", ["drawio"]))
            # The graph places the node in drawio in a file of the first fidelity, which has drawio switched off.
            type(self.node).fidelities_writing_in = lambda node, format: node.fidelities_writing[:1]
            self.node.rename("Basket")

        with it("should not write the change in that fidelity's files"):
            expect(self.outcome["drawn"]).to(equal(0))

        with it("should pass the change for that fidelity's format, which holds nothing of the node"):
            expect(self.graph.changes.position_of(FidelityFormat("cart", "code", "drawio"))).to(equal(1))

        with it("should keep the change waiting for the first fidelity's format"):
            expect(self.graph.changes.behind(DRAWIO)).to(equal(1))

        with context("that the format is switched on for the first fidelity and the change written again, as a synch does"):
            with before.each:
                self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
                self.node.write_in("drawio", self.graph.changes.after(0)[0])

            with it("should write the change in the first fidelity's files"):
                expect(self.outcome["drawn"]).to(equal(1))

            with it("should catch the first fidelity's format up"):
                expect(self.graph.changes.behind(DRAWIO)).to(equal(0))

    with context("that is renamed from a view, with another format active for it"):
        with before.each:
            self.outcome["draws"] = True
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.drawn_at_answer, self.behind_at_answer = _renamed_in_a_call(self.node, "Basket", lambda: (self.outcome["drawn"], self.graph.changes.behind(DRAWIO)))

        with it("should answer before the other format is written"):
            expect(self.drawn_at_answer).to(equal(0))

        with it("should keep the change waiting for the other format when it answers, so its badge shows it behind"):
            expect(self.behind_at_answer).to(equal(1))

        with it("should write the change in the other format after it answers"):
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()
            expect(self.graph.changes.behind(DRAWIO)).to(equal(0))

        with context("that is renamed again before the other format is written"):
            with before.each:
                _renamed_in_a_call(self.node, "Trolley", lambda: None)

            # Card 31d9b81ec20e: a drawing far behind its model took 65 s to catch up after an edit, and the next edit
            # waited for it; a drawing is drawn apart, in the order the edits were, and no edit waits for it
            # (writes_after_answer_spec), so the second may answer before or after the first is drawn.
            with it("should draw each change once the writes after the answers are made"):
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()
                expect(self.outcome["drawn"]).to(equal(2))

            with it("should leave the other format behind in no change once the writes after the answers are made"):
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()
                expect(self.graph.changes.behind(DRAWIO)).to(equal(0))

    with context("that is renamed from a view, and held by the graph as another node once answered"):
        with before.each:
            self.outcome["draws"] = True
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.graph.held = PRACTICE_NODES[self.practice][1](type(self.node))
            self.graph.held.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            _renamed_in_a_call(self.node, "Basket", lambda: None)
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should write the other format on the node the graph holds then"):
            expect(self.outcome["drawn_by"]).to(equal([id(self.graph.held)]))

    with context("that is renamed from a view, and no longer held by the graph once answered"):
        with before.each:
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.graph.held = None
            _renamed_in_a_call(self.node, "Basket", lambda: None)
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should tell the other format failed, the change waiting in the log"):
            expect([(each.format, self.graph.changes.behind(DRAWIO)) for each in self.graph.failures_told.told]).to(equal([("drawio", 1)]))

    with context("that is renamed from a view the cdd server answers for a chat, as the Story editor's board server sends it"):
        with before.each:
            _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True, from_a_view=True)

        with it("should keep the change as a view's"):
            expect([change.source for change in self.graph.changes.after(0)]).to(equal([ChangeSource.UI]))

    # Story UI spec "A delete the story map file refuses", 2026-12-09: a Story editor edit whose own file could not be
    # written was answered as if it waited, so the page showed no failed save.
    with context("that is renamed from a view, in its own file that cannot be written"):
        with before.each:
            self.outcome["written"] = PermissionError
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True, from_a_view=True))

        with it("should refuse the rename for the view, saying it was not saved"):
            expect(lambda: _again(self.renaming)).to(raise_error(EditNotSaved, contain("Permission denied")))

        with it("should keep no change in the log, so later edits are not held behind it"):
            expect(self.graph.changes.after(0)).to(equal([]))

    with context("that is renamed from a chat, with another format active for it"):
        with before.each:
            self.outcome["draws"] = True
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.drawn_at_answer = _renamed_in_a_call(self.node, "Basket", lambda: self.outcome["drawn"], chat=True)

        with it("should answer before the other format is written"):
            expect(self.drawn_at_answer).to(equal(0))

    with context("that is renamed from a chat into a format that cannot write it"):
        with before.each:
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True)
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should tell the chat the format failed once it is written after the answer"):
            expect([each.format for each in self.graph.failures_told.told]).to(equal(["drawio"]))

    # Card e8ba6f4fecb3: code stopped being written after some edits' answers, and no failed write said so.
    with context("that is renamed from a chat into a format that is not written and gives no reason"):
        with before.each:
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.node.write_in = lambda format, change: None
            _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True)
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should tell the chat that the format was not written"):
            expect([(each.format, "nothing said why" in each.error) for each in self.graph.failures_told.told]).to(equal([("drawio", True)]))

    # Card d8a4494eed73: a rename that found no line to write in a file still holding the old name passed as written.
    with context("that is renamed into a format whose file holds it by its old name after the write"):
        with before.each:
            self.graph.left_in_file = "cart.drawio"
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True)
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should keep the change waiting for that format"):
            expect(self.graph.changes.behind(DRAWIO)).to(equal(1))

        with it("should tell the chat which file still holds it"):
            expect([(each.format, each.file) for each in self.graph.failures_told.told]).to(equal([("drawio", "cart.drawio")]))

    # Card 875265a2c6b8: a drawing's write after the answer that raised an error no write names was logged by the
    # thread drawing it and dropped, so no chat heard of it, though no caller was left to catch it.
    with context("that is renamed from a view, into a drawing whose write raises an error no write names"):
        with before.each:
            self.outcome["draws"] = KeyError
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            _renamed_in_a_call(self.node, "Basket", lambda: None, from_a_view=True)
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

        with it("should tell the chat the drawing failed, naming its error"):
            expect([(each.format, each.error) for each in self.graph.failures_told.told]).to(equal([("drawio", "KeyError: 'cell cart-1 is drawn twice'")]))

        with it("should keep the change waiting for the drawing, saying what failed there"):
            expect((self.graph.changes.behind(DRAWIO), self.graph.changes.failure_of("drawio"))).to(equal((1, "drawio could not write change 1 (rename on cart) to cart.md: KeyError: 'cell cart-1 is drawn twice'")))

    # Card 538f6faa5e6e: a drawing whose write failed and was told, followed by another whose write raised an error no
    # write names, was told twice, its own failure replaced by the other's.
    with context("that is renamed from a view, into two drawings"):
        with before.each:
            self.node.fidelities_writing[0].session_output.chosen_formats.extend(["drawio", "claude_artifact"])
            self.graph.active_formats.append("claude_artifact")

        with context("the first of which cannot be opened and the second raises an error no write names"):
            with before.each:
                self.outcome["draws"] = {"drawio": OSError, "claude_artifact": KeyError}
                _renamed_in_a_call(self.node, "Basket", lambda: None, from_a_view=True)
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

            with it("should tell the chat each drawing's failure once"):
                expect([(each.format, each.error) for each in self.graph.failures_told.told]).to(equal([("drawio", "the drawing is open in another program"), ("claude_artifact", "KeyError: 'cell cart-1 is drawn twice'")]))

            with it("should keep the change waiting for the first drawing, saying its own failure"):
                expect((self.graph.changes.behind(DRAWIO), self.graph.changes.failure_of("drawio"))).to(equal((1, "drawio could not write change 1 (rename on cart) to cart.md: the drawing is open in another program")))

        with context("the first of which draws it and the second raises an error no write names"):
            with before.each:
                self.outcome["draws"] = {"drawio": True, "claude_artifact": KeyError}
                _renamed_in_a_call(self.node, "Basket", lambda: None, from_a_view=True)
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

            with it("should tell the chat only the second drawing failed"):
                expect([each.format for each in self.graph.failures_told.told]).to(equal(["claude_artifact"]))

        with context("the first of which was changed by hand and the second raises an error no write names"):
            with before.each:
                self.outcome["draws"] = {"drawio": FileChangedOutside, "claude_artifact": KeyError}
                _renamed_in_a_call(self.node, "Basket", lambda: None, from_a_view=True)
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

            with it("should tell the first drawing as a hand edit only, and the second as a failed write"):
                expect([(type(each).__name__, each.format) for each in self.graph.failures_told.told]).to(equal([("HandEdit", "drawio"), ("FailedWrite", "claude_artifact")]))

        with context("the first of which cannot be opened and the second finds the graph let go of"):
            with before.each:
                self.outcome["draws"] = {"drawio": OSError, "claude_artifact": GraphLetGo}
                _renamed_in_a_call(self.node, "Basket", lambda: None, from_a_view=True)
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

            with it("should tell the chat only the first drawing's own failure"):
                expect([(each.format, each.error) for each in self.graph.failures_told.told]).to(equal([("drawio", "the drawing is open in another program")]))

            with it("should keep the change waiting for the second drawing"):
                expect(self.graph.changes.behind(WHITEBOARD)).to(equal(1))

    # Card 8de08893cbec: a rename took a name a sibling had, which an add and a move refuse, so a later removal took the
    # wrong one out of its file while the graph kept it.
    with context("that is renamed to the name another node under its parent has, at the path that name gives it"):
        with before.each:
            _names_a_practice(self.node)
            self.sibling = PRACTICE_NODES[self.practice][1](type(self.node))
            self.sibling.name = "Basket"
            self.graph.practices.at_paths[self.node.path_named("Basket")] = [self.sibling]
            self.renaming = _failure(lambda: self.node.rename("Basket"))

        with it("should refuse the rename, naming the node that has the name"):
            expect(lambda: _again(self.renaming)).to(raise_error(NodeNotRenamable, contain(self.sibling.path)))

        with it("should keep nothing of it in the log"):
            expect(self.graph.changes.after(0)).to(equal([]))

        with it("should leave its name as it was"):
            expect(self.node.name).to(equal(self.first_name))

    with context("that is renamed to the name a node under another parent has"):
        with before.each:
            _names_a_practice(self.node)
            other = PRACTICE_NODES[self.practice][1](type(self.node))
            other.name = "Basket"
            self.graph.practices.at_paths[f"till/{self.node.path_named('Basket')}"] = [other]
            self.node.rename("Basket")

        with it("should rename it"):
            expect(self.node.name).to(equal("Basket"))

    with context("that is renamed in a file changed by hand"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.renaming = _failure(lambda: self.node.rename("Basket"))

        with it("should refuse the rename for the chat that asked, saying it waits in the log"):
            expect(lambda: _again(self.renaming)).to(raise_error(EditWaitsInChangeLog, contain("waits in the change log")))

        with it("should tell the hand edit with its difference"):
            expect([type(each).__name__ for each in self.graph.failures_told.told]).to(equal(["HandEdit"]))

        with it("should keep the change in the log for a synch"):
            expect(self.graph.changes.behind(MARKDOWN)).to(equal(1))

        with it("should write no later change before the synch"):
            self.outcome["written"] = True
            _failure(lambda: self.node.rename("Trolley"))
            expect(self.node.name).to(equal(self.first_name))

    with context("that is renamed from a chat in a file changed by hand"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.graph.reads.on_refresh = lambda: self.outcome.__setitem__("written", True)
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should read the file changed by hand into the graph again"):
            expect(self.graph.reads.refreshed).to(equal([["cart.md"]]))

        with it("should make the rename on the node the graph holds then, taking the hand edit"):
            expect(self.graph.held.name).to(equal("Basket"))

        with it("should answer the chat without refusing"):
            expect(self.renaming).to(equal(None))

        with it("should tell no hand edit"):
            expect(self.graph.failures_told.told).to(equal([]))

        with it("should keep its own format written up to the change"):
            expect(self.graph.changes.behind(MARKDOWN)).to(equal(0))

    # Card 99d89c16ccf8: the chat was sent the node the call loaded, which the read of the file replaced, so it heard the
    # old name, the old line and a path of the node's own name alone.
    with context("that is renamed from a chat in a file changed by hand, the graph holding a new node of it once read again"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.graph.reads.on_refresh = lambda: self.outcome.__setitem__("written", True)
            self.graph.held = PRACTICE_NODES[self.practice][1](type(self.node))
            self.call = ToolCall(request=ToolRequest(answers_a_chat=True))
            _renamed_in_a_call(self.node, "Basket", lambda: None, call=self.call)

        with it("should answer the chat the node the graph holds then, under its new name"):
            expect((self.call.edited is self.graph.held, self.call.edited.name)).to(equal((True, "Basket")))

    with context("that is replayed from the log, as its graph loads inside a chat's call, into a file changed by hand"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.graph.replaying_log = True
            self.graph.reads.on_refresh = lambda: self.outcome.__setitem__("written", True)
            self.replaying = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should read nothing again, so the call that loaded the graph does not wait on a build"):
            expect(self.graph.reads.refreshed).to(equal([]))

        with it("should tell the hand edit"):
            expect([type(each).__name__ for each in self.graph.failures_told.told]).to(equal(["HandEdit"]))

        with it("should keep the change waiting in the log for a synch"):
            expect(self.graph.changes.behind(MARKDOWN)).to(equal(1))

    # Card 728debd590c3: a change replayed from the log that its own file's lines cannot take stopped graph.synch,
    # every format after it waiting behind the error.
    with context("that is replayed from the log into lines its own file cannot take"):
        with before.each:
            kind = type(self.node)
            self.change = self.graph.changes.append(NodeChange(f"{kind.__module__}.{kind.__qualname__}", "cart", "cart.md", "rename", {"name": "Basket"}))
            self.outcome["written"] = OwnLinesNotWritten
            self.replaying = _failure(lambda: self.node.replay(self.change))

        with it("should raise nothing, so the replay goes on"):
            expect(self.replaying).to(equal(None))

        with it("should tell the chat its own format failed"):
            expect([(type(each).__name__, each.format) for each in self.graph.failures_told.told]).to(equal([("FailedWrite", "markdown")]))

        with it("should keep the change waiting in the log for its own format"):
            expect(self.graph.changes.behind(MARKDOWN)).to(equal(1))

    with context("that is renamed from a chat in a file whose hand edit renamed the node"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.graph.reads.on_refresh = lambda: setattr(self.graph.held, "name", "Renamed By Hand")
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should refuse the rename for the chat, saying it waits in the log"):
            expect(lambda: _again(self.renaming)).to(raise_error(EditWaitsInChangeLog, contain("waits in the change log")))

        with it("should tell the hand edit"):
            expect([type(each).__name__ for each in self.graph.failures_told.told]).to(equal(["HandEdit"]))

    with context("that is renamed from a chat in a file whose hand edit removed the node"):
        with before.each:
            self.outcome["written"] = FileChangedOutside
            self.graph.reads.on_refresh = lambda: setattr(self.graph, "held", None)
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should refuse the rename for the chat, saying it waits in the log"):
            expect(lambda: _again(self.renaming)).to(raise_error(EditWaitsInChangeLog, contain("waits in the change log")))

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

    # Card 216e8e8cf16c: a concept or column edit its kind could tell it refused was kept in the change log, then
    # withdrawn, so a change kept behind an earlier one waited there, and the log moved for an edit nobody made.
    with context("that is renamed with a name its kind refuses before the edit is made"):
        with before.each:
            self.outcome["refused_before_logging"] = True
            self.renaming = _failure(lambda: self.node.rename("Basket"))

        with it("should raise the refusal"):
            expect(lambda: _again(self.renaming)).to(raise_error(ValueError, contain("refused before it is logged")))

        with it("should give the change log no change"):
            expect(self.graph.changes.last_position).to(equal(0))

        with it("should leave its name as it was"):
            expect(self.node.name).to(equal(self.first_name))

    # Card 8e895d62f399: the check read the file as it is now, before an earlier change of it still waiting was written,
    # so it judged text the edit would never be made on.
    with context("that is renamed with a name its kind refuses, behind an earlier change of its file still waiting"):
        with before.each:
            _names_a_practice(self.node)
            self.outcome["written"] = FileChangedOutside
            _failure(lambda: self.node.rename("Basket"))
            self.outcome["written"], self.outcome["refused_before_logging"] = True, True
            self.renaming = _failure(lambda: self.node.rename("Trolley"))

        with it("should not judge it on the text the waiting change has not written, answering the chat that it waits"):
            expect(lambda: _again(self.renaming)).to(raise_error(EditWaitsInChangeLog, contain("waits behind it")))

        with it("should keep it in the log behind the waiting change, for a synch to make and judge"):
            expect(self.graph.changes.behind(MARKDOWN)).to(equal(2))

    # Card 8e895d62f399: a check whose lines came from a file changed by hand failed the edit with the write's bare
    # refusal, outside the hand-edit handling every edit has.
    with context("that is renamed from a chat in a file changed by hand, which its kind's check reads"):
        with before.each:
            self.outcome["checked"] = FileChangedOutside
            self.graph.reads.on_refresh = lambda: self.outcome.__setitem__("checked", None)
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should read the file changed by hand into the graph again"):
            expect(self.graph.reads.refreshed).to(equal([["cart.md"]]))

        with it("should answer the chat without refusing"):
            expect(self.renaming).to(equal(None))

        with it("should make the rename on the node the graph holds then, taking the hand edit"):
            expect(self.graph.held.name).to(equal("Basket"))

    # From the review of 8e895d62f399: the check made again on the node read in could meet a file changed by hand once
    # more, as one edited again while it was read, and its bare refusal reached the chat.
    with context("that is renamed from a chat in a file changed by hand, which its kind's check reads, changed by hand again while it is read"):
        with before.each:
            self.outcome["checked"] = FileChangedOutside
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should answer the chat without the check's refusal, leaving the check to the edit"):
            expect(self.renaming).to(equal(None))

        with it("should make the rename"):
            expect(self.graph.held.name).to(equal("Basket"))

    with context("that is renamed from a chat in a file changed by hand, which its kind's check reads, while the graph replays its log"):
        with before.each:
            self.outcome["checked"] = FileChangedOutside
            self.graph.replaying_log = True
            self.renaming = _failure(lambda: _renamed_in_a_call(self.node, "Basket", lambda: None, chat=True))

        with it("should not read the file again"):
            expect(self.graph.reads.refreshed).to(equal([]))

        with it("should leave the check to the edit, answering without its refusal"):
            expect(self.renaming).to(equal(None))

    with context("that is renamed in a file changed by hand, which its kind's check reads, with no call to read it again for"):
        with before.each:
            self.outcome["checked"] = FileChangedOutside
            self.outcome["written"] = FileChangedOutside
            self.renaming = _failure(lambda: self.node.rename("Basket"))

        with it("should tell the hand edit, as the edit's write tells it"):
            expect([type(each).__name__ for each in self.graph.failures_told.told]).to(equal(["HandEdit"]))

        with it("should keep the change in the log for a synch"):
            expect(self.graph.changes.behind(MARKDOWN)).to(equal(1))

    with context("whose format active for it cannot write one node's lines"):
        with before.each:
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.node.rename("Basket")

        with it("should tell the chat the format failed, never skipping it in silence"):
            expect([each.format for each in self.graph.failures_told.told]).to(equal(["drawio"]))

        with it("should keep the change waiting for that format"):
            expect(self.graph.changes.behind(DRAWIO)).to(equal(1))

    with context("whose format active for it refuses the rename, the node held at no line of that format's file"):
        with before.each:
            self.outcome["draws"] = OwnLinesNotWritten
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")
            self.node.rename("Basket")

        with it("should tell the chat the format's refusal, naming the line the node is held at"):
            expect([(each.format, "held at line 0" in each.error) for each in self.graph.failures_told.told]).to(equal([("drawio", True)]))

        with it("should keep the change waiting for that format, for graph.synch to write"):
            expect(self.graph.changes.behind(DRAWIO)).to(equal(1))

    # A format that refused or failed an edit was left behind while the edit was finished, so a story's move moved its
    # story files with a format still to write them where they were.
    with context("that is renamed with a format besides the drawings active for it"):
        with before.each:
            self.graph.active_formats.append("python")
            self.node.fidelities_writing[0].session_output.chosen_formats.append("python")

        with context("that writes it"):
            with before.each:
                self.outcome["draws"] = {"python": True}
                self.node.rename("Basket")

            with it("should finish the change once"):
                expect(self.outcome.get("finished")).to(equal(["rename"]))

        with context("that refuses it, the node held at no line there"):
            with before.each:
                self.outcome["draws"] = {"python": OwnLinesNotWritten}
                self.node.rename("Basket")

            with it("should not finish the change while that format is behind on it"):
                expect(self.outcome.get("finished")).to(equal(None))

            with context("that graph.synch writes once the format can"):
                with before.each:
                    self.outcome["draws"] = {"python": True}
                    self.node.written_behind_in("python", self.graph.changes.after(0)[0])

                with it("should finish the change once"):
                    expect(self.outcome.get("finished")).to(equal(["rename"]))

        with context("whose file cannot be opened"):
            with before.each:
                self.outcome["draws"] = {"python": OSError}
                self.node.rename("Basket")

            with it("should not finish the change while that format is behind on it"):
                expect(self.outcome.get("finished")).to(equal(None))

    # Card 65dea786592b: a format's failed write named the file the node's tools named it by, a file that format never
    # writes, as markdown's named a class's code file for a repository its model document writes (issue #218).
    with context("that the graph places in a drawing, renamed while drawio is switched on for it"):
        with before.each:
            self.node.data[WRITTEN_IN_FACT] = {"drawio": ["cart.drawio", 1, 4]}
            type(self.node).fidelities_writing_in = lambda node, format: node.fidelities_writing
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")

        with context("that cannot write its lines yet"):
            with before.each:
                self.node.rename("Basket")

            with it("should name the drawing in the failed write"):
                expect([each.file for each in self.graph.failures_told.told]).to(equal(["cart.drawio"]))

        with context("that cannot open the drawing, its failure naming no file"):
            with before.each:
                self.outcome["draws"] = OSError
                self.node.rename("Basket")

            with it("should name the drawing in the failed write"):
                expect([each.file for each in self.graph.failures_told.told]).to(equal(["cart.drawio"]))

        with context("from a view, and no longer held by the graph once answered"):
            with before.each:
                self.graph.held = None
                _renamed_in_a_call(self.node, "Basket", lambda: None)
                WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

            with it("should name the drawing in the failed write"):
                expect([each.file for each in self.graph.failures_told.told]).to(equal(["cart.drawio"]))

    with context("drawn in a drawing beside its file, that the graph places in no drawing, with drawio switched on for it"):
        with before.each:
            self.made = SPEC_FOLDERS.since()
            folder = Path(SPEC_FOLDERS.made(prefix="drawn-beside-"))
            (folder / "cart.md").write_text("# Cart\n", encoding="utf-8")
            (folder / "cart.drawio").write_text("<mxfile/>\n", encoding="utf-8")
            type(self.node).written_file = property(lambda node: folder / "cart.md")
            self.node.fidelities_writing[0].session_output.chosen_formats.append("drawio")

        with after.each:
            made = getattr(self, "made", None)
            if made is not None:
                made.remove()

        with it("should name the drawing as the file a write in drawio fails on"):
            expect(self.node.file_in("drawio")).to(equal("cart.drawio"))




def _rendering_kind(holds_own_lines: bool) -> object:
    """A node of a kind that renders its removal through its format's adapter, written in a spec's Python file, whose
    code holds its own lines when holds_own_lines; each format it is rendered in kept to be read."""
    rendered: list[str] = []

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        if holds_own_lines and format == self.lines_format:
            return EditWrite.OWN_LINES
        return self._renders_in(format, edit) if edit == "remove" else OoadNode.writes_edit_in(self, format, edit)

    kind = type("RenderedDescribe", (OoadNode,), {
        "writes_edit_in": writes_edit_in,
        "lines_format": property(lambda self: "python"),
        "_rendered_in": lambda self, format, change: rendered.append(format) or True,
    })
    node = kind("Cart", 1)
    node.rendered_formats = rendered
    return node


with description("a persistent node whose kind renders an edit through its format's adapter"):
    with context("whose code holds its own lines, as a spec holds its describe tree"):
        with before.each:
            self.node = _rendering_kind(holds_own_lines=True)

        with it("should write the edit in its code file as the edit is made, as markdown does"):
            expect(self.node._writes_own_lines("remove")).to(equal(True))

    with context("whose code is written after the graph takes the edit, as a class's is"):
        with before.each:
            self.node = _rendering_kind(holds_own_lines=False)

        with it("should write no line of the edit in its code file as the edit is made"):
            expect(self.node._writes_own_lines("remove")).to(equal(False))

    with context("whose edit is written in another code file"):
        with before.each:
            self.node = _rendering_kind(holds_own_lines=True)
            self.node.incorporate("typescript", NodeChange("RenderedDescribe", "cart", "cart_spec.py", "remove"))

        with it("should render the edit there, never taking it for a removal code writes no line of"):
            expect(self.node.rendered_formats).to(equal(["typescript"]))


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

    with context("of bdd"):
        with before.each:
            self.practice = "bdd"

        with included_context("a persistent node of a practice"):
            pass

    with context("of source code"):
        with before.each:
            self.practice = "source code"

        with included_context("a persistent node of a practice"):
            pass


# Card 0a377c571e0e: ooad-class.set_stereotypes answered a chat node_id "", practice "" and source {"file": "."}: the
# node the edit stood on, a class of the model, sent its own empty fields in place of its knowledge graph node's.
with description("a persistent node standing on its knowledge graph node, sent as data"):
    with before.all:
        from harness.graph.graph import Graph
        from harness.installation.data_class import data_of

        graph = Graph()
        part = graph.practices.named("clean_engineering").reading.in_graph
        self.held = part.add_file("OoadClass", "m/cart.py", "Cart")
        self.data = data_of(OoadNode("Cart", 1).standing_on(self.held))

    with it("should send the id of its node"):
        expect(self.data["node_id"]).to(equal(self.held.node_id))

    with it("should send the practice its node is held in"):
        expect(self.data["practice"]).to(equal("clean_engineering"))

    with it("should send the place its node was read from"):
        expect(self.data["source"]["file"]).to(equal("m/cart.py"))


def _session_reading(folder: Path) -> SimpleNamespace:
    """A call whose session's knowledge graph reads clean engineering from folder and is current, naming paths as a
    session does."""
    from harness.graph.graph import Graph

    graph = Graph()
    graph.practices.named("clean_engineering").reading.in_graph.source_root_path = folder
    paths = SimpleNamespace(path_named=lambda named: (folder / named).resolve())
    session_graph = SimpleNamespace(graph=graph, current_of=lambda *named: None)
    return SimpleNamespace(session=SimpleNamespace(paths=paths, session_graph=session_graph))


def _loaded(file: str, call: SimpleNamespace) -> Exception | None:
    """What a node tool's load of the class Cart in file raised; none when it raised nothing."""
    try:
        OoadNode.load(file, "Cart", call=call)
    except Exception as failure:  # noqa: BLE001 - the examples check what was raised
        return failure
    return None


# Card 8c1064483884: a node tool called from a chat of one project on another project's file answered that no node was
# at the path, though the file holds it there: the call's session reads only its own project.
with description("a node a tool loads from a file") as self:
    with context("outside the project the call's session graph reads"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.project = Path(SPEC_FOLDERS.made(prefix="own-project-"))
            self.outside = Path(SPEC_FOLDERS.made(prefix="other-project-")) / "cart.py"
            self.outside.write_text("class Cart:\n    pass\n", encoding="utf-8")
            self.failure = _loaded(str(self.outside), _session_reading(self.project))

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should be refused, naming the file, the session's project and that a chat in the file's project calls it"):
            expect(str(self.failure)).to(contain(str(self.outside.resolve()), str(self.project.resolve()), "repos.open"))


def _card_renamed_at(line: int, refused: bool = False) -> object:
    """A node of a kind its code declares, renamed Basket from Cart, whose card in markdown the graph places at line of
    the model document, each rename its card's kind writes there kept to be read; refused, a kind that cannot write a
    rename on its card's lines."""
    renamed: list[str] = []

    def renamed_on_own_lines(self, lines, name: str) -> None:
        if refused:
            raise OwnLinesNotWritten(self, "rename")
        renamed.append(name)

    kind = type("CardedClass", (OoadNode,), {
        "persisted_on": property(lambda self: SimpleNamespace(file_texts=None)),
        "renamed_on_own_lines": renamed_on_own_lines,
    })
    node = kind("Basket", 1)
    node.practice = SimpleNamespace(formats=SimpleNamespace(adapter_class=lambda format: object, chosen_by_fidelity=lambda format: False))
    node.data[WRITTEN_IN_FACT] = {"markdown": ["model.md", line, line]}
    node.renamed = renamed
    return node


# A rename in a format besides the node's own file's built the lines of its place there by hand, so a card the graph
# places at no line of its document was renamed at the file's first or last line.
with description("a persistent node renamed in a format it is written in besides its own file's"):
    with context("whose place there is at no line of the file"):
        with before.each:
            self.node = _card_renamed_at(0)
            self.refused = None
            try:
                self.node._place_renamed("markdown", NodeChange("CardedClass", "cart", "cart.py", "rename", {"name": "Basket"}, node_name="Cart"))
            except OwnLinesNotWritten as refused:
                self.refused = refused

        with it("should refuse the rename, naming the line the card is held at, so the format's failure says why"):
            expect(self.refused.line).to(equal(0))

        with it("should write no rename there"):
            expect(self.node.renamed).to(be_empty)

    # A refusal of the card's kind was answered as a write it could not make yet, while a refusal for its line was told
    # as the refusal: one cause told two ways.
    with context("whose card's kind cannot write the rename on its lines"):
        with before.each:
            self.node = _card_renamed_at(3, refused=True)
            self.refusing = _failure(lambda: self.node._place_renamed("markdown", NodeChange("CardedClass", "cart", "cart.py", "rename", {"name": "Basket"}, node_name="Cart")))

        with it("should refuse the rename, so the format's failure says why"):
            expect(lambda: _again(self.refusing)).to(raise_error(OwnLinesNotWritten, contain("cannot write the rename")))

    with context("whose place there is at a line of the file"):
        with before.each:
            self.node = _card_renamed_at(3)
            self.written = self.node._place_renamed("markdown", NodeChange("CardedClass", "cart", "cart.py", "rename", {"name": "Basket"}, node_name="Cart"))

        with it("should write the rename there"):
            expect(self.node.renamed).to(equal(["Basket"]))


# How each format incorporates an edit of a node (``PersistentNode.writes_edit_in``), whatever practice the node is of:
# no edit waits in the change log with no format's word on it (card 100e3cb8b7f8).
with description("An edit incorporated in each other format of a node") as self:
    with before.each:
        self.node = _rendering_kind(holds_own_lines=False)

    with it("should take a move to another file out of the drawing that showed the node and put it in another"):
        expect(self.node.writes_edit_in("drawio", "move_to")).to(equal(EditWrite.MOVED))

    with it("should take a move under another parent out and put it in in each drawing alike"):
        expect(self.node.writes_edit_in("drawio", "move_under")).to(equal(EditWrite.MOVED))

    with it("should write an edit no kind says how to write over the node's own lines in code, its format's node class writing or refusing it"):
        expect(self.node.writes_edit_in("typescript", "set_bases")).to(equal(EditWrite.RENDERED_ONCE_TAKEN))

    with it("should write such an edit over the node's own lines in markdown"):
        expect(self.node.writes_edit_in("markdown", "set_bases")).to(equal(EditWrite.RENDERED))
