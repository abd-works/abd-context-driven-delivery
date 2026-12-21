"""graph.synch over many changes of its change log: each format's passes are held while the synch runs, as a batch of
edits holds them, and kept on disk when it ends, every format's position in one line with one flush,
never a line and a flush for every change passed; a write that fails keeps the passes made before it,
and is told once, its format not synched again by the synch's later passes (issue #201: a
synch over hundreds of changes held a server thread for over a minute, appending and syncing one line per change)."""

import shutil
import threading
import time
from contextlib import AbstractContextManager, nullcontext
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

from expects import be_below, contain, contain_exactly, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.drawio.drawio import UnreadableDrawio
from harness.graph import change_log
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.graph.change_log import ChangeLog, EditTurn, FidelityFormat, NodeChange
from harness.graph.graph import Graph
from harness.graph.load_scope import LoadScope
from harness.graph.persistent_node import PersistentNode, PersistentNodeNotFound
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices a graph opens
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_MARKDOWN = FidelityFormat("shop", "map", "markdown")
_HTML = FidelityFormat("shop", "map", "html")
_DRAWING = FidelityFormat("shop", "map", "drawio")
_PYTHON = FidelityFormat("shop", "tests", "python")
_CHANGES = 40
# A change log of a project worked on for weeks, and how long a synch may take to go over it when none can be written.
_WEEKS_OF_CHANGES = 3000
_WEEKS_HELD_SECONDS = 5


class _GoneNode(PersistentNode):
    """A kind of node every format holds the removal of once it is gone from the graph."""

    @classmethod
    def removal_replayed_in(cls, graph, change: NodeChange, format: str, call: ToolCall) -> bool:
        return True


class _UnwrittenNode(PersistentNode):
    """A kind of node whose removal no format can write once it is gone from the graph."""

    @classmethod
    def removal_replayed_in(cls, graph, change: NodeChange, format: str, call: ToolCall) -> bool:
        return False


class _RaisingNode(PersistentNode):
    """A kind of node whose removal raises as it is written in a format, the node gone from the graph."""

    @classmethod
    def removal_replayed_in(cls, graph, change: NodeChange, format: str, call: ToolCall) -> bool:
        raise LookupError("no scenario is called so")


class _Told(WriteFailuresTold):
    """Who is told the graph's write failures, as a chat is: each kept to be read."""

    def __init__(self) -> None:
        self.told: list = []

    def failed(self, failure: FailedWrite) -> None:
        self.told.append(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self.told.append(edit)


class _ShopGraph(Graph):
    """A graph whose change log is kept in a file of a folder of its own, whose active formats are the shop map's
    markdown and HTML, and which holds no node any change names, as once each was removed."""

    def __init__(self, folder: Path) -> None:
        super().__init__()
        self._log = ChangeLog(folder / "change-log.jsonl")
        self.failures_told = _Told()

    @property
    def changes(self) -> ChangeLog:
        return self._log

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [_MARKDOWN, _HTML]

    def _found_for(self, change: NodeChange, call: ToolCall):
        raise PersistentNodeNotFound(change.file, change.node_path, PersistentNode)


class _FiledGraph(_ShopGraph):
    """The shop map's graph, which places no node, so a change goes by the file its tools named."""

    def __init__(self, folder: Path) -> None:
        super().__init__(folder)
        shop = SimpleNamespace(reading=SimpleNamespace(in_graph=SimpleNamespace(nodes_at_path=lambda path: [])))
        self.practices = SimpleNamespace(named=lambda practice: shop, roots_by_key={}, held={})


class _BehindNode:
    """A node the graph holds that the shop map's HTML is behind on, its own markdown having written its change: each
    format graph.synch writes it in through the node's write of a format behind kept to be read."""

    lines_format = "markdown"

    def __init__(self, changes: ChangeLog) -> None:
        self._changes = changes
        self.written_behind: list[str] = []

    def fidelity_formats_of(self, format: str) -> list[FidelityFormat]:
        return [FidelityFormat("shop", "map", format)]

    def holds_addition(self, change: NodeChange) -> bool:
        return False

    def write_in(self, format: str, change: NodeChange) -> None:
        self._changes.passed(FidelityFormat("shop", "map", format), change.position)

    def written_behind_in(self, format: str, change: NodeChange) -> None:
        self.written_behind.append(format)
        self.write_in(format, change)


class _HeldGraph(_ShopGraph):
    """The shop map's graph, holding the node each change names."""

    def __init__(self, folder: Path) -> None:
        super().__init__(folder)
        self.node = _BehindNode(self.changes)

    def _found_for(self, change: NodeChange, call: ToolCall):
        return self.node, False


def _is_free(turn: EditTurn) -> bool:
    """Whether another thread could take turn now, as an edit another call makes takes it."""
    free: list[bool] = []

    def take() -> None:
        free.append(turn.acquire(blocking=False))
        if free[0]:
            turn.release()

    edit = threading.Thread(target=take)
    edit.start()
    edit.join()
    return free[0]


class _ReadsSeen:
    """The reads of a graph that holds its whole working copy, reading nothing: each read a synch asks for kept to be
    read, with whether the turn edits take was free while it ran."""

    opened_by_names = False

    def __init__(self, changes: ChangeLog) -> None:
        self._changes = changes
        self.made_current: list[tuple[list[str], list[str]]] = []
        self.read_again: list[list[str]] = []
        self.free_while_read: list[bool] = []

    def made_current_waiting(self, practices: list[str], files: list[Path]) -> None:
        self.free_while_read.append(_is_free(self._changes.taking_turns))
        self.made_current.append((practices, [file.as_posix() for file in files]))

    @property
    def holds_whole_read(self) -> bool:
        return bool(self.made_current)

    def refresh(self, files: list[str], checks: bool) -> None:
        self.free_while_read.append(_is_free(self._changes.taking_turns))
        self.read_again.append(files)


class _EditedMeanwhileNode(_BehindNode):
    """A node the shop map's HTML is behind on, each change it writes kept to be read by its position; an edit of
    another call starts to wait for the turn while it writes the first, and is kept beside them once it has it."""

    def __init__(self, changes: ChangeLog) -> None:
        super().__init__(changes)
        self.made: list[int | str] = []
        self.edit = threading.Thread(target=self._edited, daemon=True)

    def _edited(self) -> None:
        turn = self._changes.taking_turns
        with turn:
            self.made.append("the edit")

    def write_in(self, format: str, change: NodeChange) -> None:
        if not self.made:
            self.edit.start()
            deadline = time.monotonic() + 0.05
            while not THREAD_WAITS.is_waiting(self.edit.ident) and time.monotonic() < deadline:
                time.sleep(0.001)
        self.made.append(change.position)
        super().write_in(format, change)


class _RenamedNode(PersistentNode):
    """A kind of node two files still name as before its rename, each read again by the graph before the next."""

    @classmethod
    def names_left_written(cls, graph, renames: list[NodeChange], format: str):
        yield ["shop/cart_test.py"]
        yield ["shop/basket_test.py"]


class _DrawnGraph(_ShopGraph):
    """The shop map's graph, whose active formats are its markdown and a drawing that shows none of its changes, as one
    never drawn."""

    def __init__(self, folder: Path) -> None:
        super().__init__(folder)
        self.reads = SimpleNamespace(unchanging=lambda practices: nullcontext())
        shop = SimpleNamespace(fidelities=[], reading=SimpleNamespace(in_graph=SimpleNamespace(source_root=str(folder))))
        self.practices = SimpleNamespace(named=lambda practice: shop, roots_by_key={}, held={})

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [_MARKDOWN, _DRAWING]


class _CodedGraph(_HeldGraph):
    """The shop map's graph, whose one active format is its tests' Python."""

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [_PYTHON]


def _removal(kind: type, at: int) -> NodeChange:
    return NodeChange(f"{kind.__module__}.{kind.__qualname__}", f"shop/screen-{at}", "shop/map.json", "remove", practice="shop")


class _Syncs:
    """Each sync of the change log's file to disk, counted, as the operating system is asked for it."""

    def __init__(self) -> None:
        self.count = 0
        self._sync = change_log.os.fsync

    def __enter__(self) -> "_Syncs":
        change_log.os.fsync = self._counted
        return self

    def __exit__(self, *raised) -> None:
        change_log.os.fsync = self._sync

    def _counted(self, descriptor: int) -> None:
        self.count += 1
        self._sync(descriptor)


class _HeldOnlyGraph(_FiledGraph):
    """The shop map's graph, whose one active format is its markdown, and whose first change no format can write."""

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [_MARKDOWN]

    def synch_turn(self) -> AbstractContextManager:
        return nullcontext()


# GitHub #249: the files of every earlier waiting change were worked out again for each change, each from the whole log:
# a synch of 4,184 changes stood at 2,145 after 27 minutes.
with description("graph.synch over weeks of changes that wait behind the first, of their own file"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())
        self.graph = _HeldOnlyGraph(self.folder)
        lines = [_removal(_UnwrittenNode, at).at(at).line for at in range(1, _WEEKS_OF_CHANGES + 1)]
        (self.folder / "change-log.jsonl").write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
        began = time.perf_counter()
        self.graph.replayed_from_log()
        self.seconds = time.perf_counter() - began

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should hold them all in seconds"):
        expect(self.seconds).to(be_below(_WEEKS_HELD_SECONDS))

    with it("should try the first alone"):
        expect(len(self.graph.failures_told.told)).to(equal(1))

    with it("should keep them all waiting"):
        expect(self.graph.changes.behind(_MARKDOWN)).to(equal(_WEEKS_OF_CHANGES))


with description("graph.synch over many changes of its change log"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that every active format writes"):
        with before.all:
            self.graph = _ShopGraph(self.folder / "written")
            for at in range(1, _CHANGES + 1):
                self.graph.changes.append(_removal(_GoneNode, at))
            self.lines_before = len((self.folder / "written" / "change-log.jsonl").read_text(encoding="utf-8").splitlines())
            with _Syncs() as syncs:
                self.graph.synch(ToolCall())
            self.syncs = syncs.count
            self.lines_after = len((self.folder / "written" / "change-log.jsonl").read_text(encoding="utf-8").splitlines())

        with it("should keep every format's position on disk in one line"):
            expect(self.lines_after - self.lines_before).to(equal(1))

        with it("should sync the change log's file to disk once"):
            expect(self.syncs).to(equal(1))

        with it("should keep each format at the last change, read back by another log of the file"):
            again = ChangeLog(self.folder / "written" / "change-log.jsonl")
            expect((again.position_of(_MARKDOWN), again.position_of(_HTML))).to(equal((_CHANGES, _CHANGES)))

    with context("whose last change no format can write"):
        with before.all:
            self.graph = _ShopGraph(self.folder / "failed")
            for at in range(1, _CHANGES):
                self.graph.changes.append(_removal(_GoneNode, at))
            self.graph.changes.append(_removal(_UnwrittenNode, _CHANGES))
            self.graph.synch(ToolCall())

        with it("should keep the passes before the failed write, read back by another log of the file"):
            again = ChangeLog(self.folder / "failed" / "change-log.jsonl")
            expect((again.position_of(_MARKDOWN), again.position_of(_HTML))).to(equal((_CHANGES - 1, _CHANGES - 1)))

        with it("should tell each format's failed write once"):
            expect([failure.format for failure in self.graph.failures_told.told]).to(equal(["markdown", "html"]))

        with it("should tell it as a failed write, never as a hand edit to put back"):
            expect({type(failure).__name__ for failure in self.graph.failures_told.told}).to(equal({"FailedWrite"}))

    # A removal of an example whose scenario a person had taken out raised as Stories wrote it, which ended graph.synch
    # for every chat with nothing after it written.
    with context("one of whose removals raises as its kind writes it"):
        with before.all:
            self.graph = _FiledGraph(self.folder / "raised")
            for at, (kind, file) in enumerate([(_RaisingNode, "shop/map.json"), (_GoneNode, "shop/map.json"), (_GoneNode, "shop/other.json")], start=1):
                self.graph.changes.append(replace(_removal(kind, at), file=file))
            self.graph.synch(ToolCall())

        with it("should keep why it was not written as each format's failed write"):
            expect([failure.said for failure in self.graph.failures_told.told]).to(contain_exactly(contain("LookupError: no scenario is called so"), contain("LookupError: no scenario is called so")))

        with it("should write the change of another file"):
            expect([self.graph.changes.holds(_MARKDOWN, at) for at in (1, 3)]).to(equal([False, True]))

        with it("should hold the later change of the same file behind it"):
            expect(self.graph.changes.holds(_MARKDOWN, 2)).to(equal(False))

    # Card 02de9f06659d: a rename waiting behind a hand edit that renamed its node, synched before the person put the
    # name back, told only that no node was found, and kept the file as its change names it, from the project, so the
    # synch after the name was put back never read the file again and the badge stayed red.
    with context("whose change was made on a node its file, changed by hand, no longer holds"):
        with before.all:
            self.graph = _ShopGraph(self.folder / "conflict")
            self.graph.scope = LoadScope(self.folder / "conflict")
            kind = f"{_GoneNode.__module__}.{_GoneNode.__qualname__}"
            self.graph.changes.append(NodeChange(kind, "shop/basket", "shop/map.json", "rename", {"name": "Trolley"}, node_name="Basket", practice="shop"))
            self.graph.synch(ToolCall())
            self.said = self.graph.changes.failure_of("markdown")

        with it("should say the file was changed by hand and no longer holds the node"):
            expect(self.said).to(contain("shop/map.json was changed by hand and no longer holds Basket"))

        with it("should say that putting the node back in the file writes the change"):
            expect(self.said).to(contain("put Basket back in shop/map.json as it was, and the next synch writes the change"))

        with it("should tell the chat the same"):
            expect(self.graph.failures_told.told[0].said).to(equal(self.said))

        with it("should keep the file on disk, so the next synch reads it again once it is changed back"):
            expect(self.graph.changes.failures_at("markdown")).to(equal({1: self.folder / "conflict" / "shop" / "map.json"}))

        with it("should keep the change waiting"):
            expect(self.graph.changes.behind(_MARKDOWN)).to(equal(1))

    # Issue #218: at a restart, the replay of the Change Log as the graph loaded told a move "changed by hand and no
    # longer holds" its scenario, though the replay reads no file again and so cannot know the file was changed by hand.
    with context("whose change was made on a node the graph did not find as it loaded"):
        with before.all:
            self.graph = _ShopGraph(self.folder / "loaded")
            self.graph.scope = LoadScope(self.folder / "loaded")
            kind = f"{_GoneNode.__module__}.{_GoneNode.__qualname__}"
            self.graph.changes.append(NodeChange(kind, "shop/basket", "shop/map.json", "move_before", {"other": "shop/till"}, node_name="Basket", practice="shop"))
            self.graph.replayed_from_log()
            self.said = self.graph.changes.failure_of("markdown")

        with it("should never say the file was changed by hand"):
            expect(self.said).not_to(contain("changed by hand"))

        with it("should say the change waits for graph.synch, which reads the file again"):
            expect(self.said).to(contain("waits for graph.synch, which reads shop/map.json again and writes it"))

        with it("should tell the chat a failed write, never a hand edit to put back"):
            expect({type(failure).__name__ for failure in self.graph.failures_told.told}).to(equal({"FailedWrite"}))

        with it("should keep the file on disk, so graph.synch reads it again"):
            expect(self.graph.changes.failures_at("markdown")).to(equal({1: self.folder / "loaded" / "shop" / "map.json"}))

        with it("should keep the change waiting"):
            expect(self.graph.changes.behind(_MARKDOWN)).to(equal(1))

    # Card 5c6e41f3dd59: a file a batch's write failed on that still cannot be read when the next synch reads it again
    # was recorded as failed at the batch's first change only, so the batch's later changes were told again.
    with context("whose file a batch's write failed on stays unreadable"):
        with before.all:
            self.graph = _DrawnGraph(self.folder / "unreadable")
            self.drawing = self.folder / "unreadable" / "shop" / "map.drawio"
            for at in range(1, 4):
                self.graph.changes.append(_removal(_GoneNode, at))

            def unreadable(files: list[str], **options) -> None:
                raise UnreadableDrawio("map.drawio is not a drawing")

            self.graph.manifest = SimpleNamespace(file_key=SimpleNamespace(changed_since_read=lambda path: True))
            self.graph.reads = SimpleNamespace(refresh=unreadable)
            self.graph.changes.failed("drawio", "map.drawio is open elsewhere", self.drawing, 1, through=3)
            self.graph.changes.passed(_MARKDOWN, 3)
            self.synched = self.graph.synch(ToolCall())

        with it("should write no change"):
            expect(self.synched.written).to(equal(0))

        with it("should say the file cannot be read"):
            expect(self.graph.changes.failure_of("drawio")).to(equal("map.drawio is not a drawing"))

        with it("should keep the failure told for every change of the batch"):
            covered = [self.graph.changes.failure_covers("drawio", position) for position in (1, 2, 3, 4)]
            expect(covered).to(equal([True, True, True, False]))

    # An edit whose write failed in a format left its finish, such as a story's move of its story files, to the synch
    # that writes it there, and the synch wrote that format without ever finishing it.
    with context("whose change a format other than the node's own is behind on"):
        with before.all:
            self.graph = _HeldGraph(self.folder / "behind")
            kind = f"{_GoneNode.__module__}.{_GoneNode.__qualname__}"
            change = self.graph.changes.append(NodeChange(kind, "shop/basket", "shop/map.json", "rename", {"name": "Trolley"}, node_name="Basket", practice="shop"))
            self.graph.changes.passed(_MARKDOWN, change.position)
            self.graph.synch(ToolCall())

        with it("should write it through the node's write of a format behind, which finishes it once no format is behind"):
            expect(self.graph.node.written_behind).to(equal(["html"]))

    # Issue #232: a synch read each changed file it needed holding the turn edits take, so no edit of any practice was made
    # for over four minutes after a restart.
    with context("whose changes were made in files changed since the graph read them"):
        with before.all:
            self.graph = _HeldGraph(self.folder / "changed")
            self.reads = self.graph.reads = _ReadsSeen(self.graph.changes)
            for at, file in enumerate(["shop/map.json", "shop/cart.json", "shop/map.json"], start=1):
                kind = f"{_GoneNode.__module__}.{_GoneNode.__qualname__}"
                self.graph.changes.append(NodeChange(kind, f"shop/screen-{at}", file, "rename", {"name": f"Screen {at}"}, practice="shop"))
            self.graph.changes.passed(_MARKDOWN, 3)
            self.synched = self.graph.synch(ToolCall())

        with it("should leave the turn edits take free while the files are read"):
            expect(self.reads.free_while_read).to(equal([True]))

        with it("should read the files of every change waiting in one read of their practice"):
            expect(self.reads.made_current).to(equal([(["shop"], ["shop/map.json", "shop/cart.json"])]))

        with it("should write every change once they are read"):
            expect((self.synched.written, self.synched.waiting)).to(equal((3, [])))

        # Issue 288: graph.synch answered written 1 and named no file, and so did not say which format took the change.
        with it("should say how many changes each format took"):
            expect(self.synched.formats_written).to(equal({"shop/map/html": 3}))

    with context("that an edit waits for while it writes"):
        with before.all:
            self.graph = _HeldGraph(self.folder / "waited")
            self.node = self.graph.node = _EditedMeanwhileNode(self.graph.changes)
            for at in range(1, 5):
                self.graph.changes.append(_removal(_GoneNode, at))
            self.graph.changes.passed(_MARKDOWN, 4)
            self.graph.synch(ToolCall())
            self.node.edit.join()

        # The person, 2026-12-20: no lock-yielding. A synch writes every change waiting in one hold of the turn, and an
        # edit waiting for the turn is made once it ends.
        with it("should make the edit once every change is written"):
            expect(self.node.made.index("the edit")).to(equal(4))

        with it("should write the changes in the order made"):
            expect([made for made in self.node.made if made != "the edit"]).to(equal([1, 2, 3, 4]))

    with context("that finds files still naming a node as before its rename"):
        with before.all:
            self.graph = _CodedGraph(self.folder / "left")
            self.reads = self.graph.reads = _ReadsSeen(self.graph.changes)
            kind = f"{_RenamedNode.__module__}.{_RenamedNode.__qualname__}"
            self.graph.changes.append(NodeChange(kind, "shop/basket", "shop/map.json", "rename", {"name": "Trolley"}, node_name="Basket", practice="shop"))
            self.graph.changes.passed(_PYTHON, 1)
            self.graph.synch(ToolCall())

        with it("should leave the turn edits take free while it reads those files again"):
            expect((self.reads.read_again, self.reads.free_while_read)).to(equal(([["shop/cart_test.py"], ["shop/basket_test.py"]], [True, True])))


class _LoadedInACall:
    """The shop map's graph, its drawing behind on three changes its markdown wrote, replayed as it loads while answering
    answers a call: how many changes the drawing waited for when the call was answered, then once every drawing left was drawn. The
    turn edits take is held from the replay to the look, as the call's own edit holds it, so nothing left
    for after the answer is drawn before it."""

    def __init__(self, folder: Path, answering: AbstractContextManager) -> None:
        self.graph = _DrawnGraph(folder)
        for at in range(1, 4):
            self.graph.changes.append(_removal(_GoneNode, at))
        self.graph.changes.passed(_MARKDOWN, 3)
        turns = self.graph.changes.taking_turns
        with turns, answering:
            self.graph.replayed_from_log()
            self.behind_at_answer = self.graph.changes.behind(_DRAWING)
        WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()
        self.behind_once_drawn = self.graph.changes.behind(_DRAWING)


# GitHub #235: the first edit after a cdd server restart loads the graph, and the replay drew every class diagram behind
# inside that call: over 20 s, with every other chat's call waiting for the interpreter.
with description("the replay of the change log as a graph loads, a drawing behind on three changes"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made())

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("while a call is being answered"):
        with before.all:
            self.loaded = _LoadedInACall(self.folder / "call", CALLS_BEING_ANSWERED.answering(ToolCall({}, None)))

        with it("should leave the drawing behind when the call is answered"):
            expect(self.loaded.behind_at_answer).to(equal(3))

        with it("should bring the drawing up to date once the call is answered"):
            expect(self.loaded.behind_once_drawn).to(equal(0))

    with context("while no call is being answered"):
        with it("should bring the drawing up to date before it ends, since nothing may run after it"):
            expect(_LoadedInACall(self.folder / "alone", nullcontext()).behind_at_answer).to(equal(0))
