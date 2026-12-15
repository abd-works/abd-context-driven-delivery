"""The writes of a node edit in its other formats, made after the edit is answered: a drawing's write lets go of the graph
while it renders, so the next edit is made meanwhile, and each drawing is still written in the order the edits were
(card 31d9b81ec20e). On tools-model.md 44 arrows behind its drawing, the drawing's write after an edit routed every
missing arrow, 65 s, and the next edit waited for it."""

import logging
import threading
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

from expects import be_false, be_true, contain, equal, expect, have_len, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, WaitedLock
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.change_log import ChangeLog
from harness.graph.graph_reads import GraphReads
from harness.graph.writes_after_answer import DrawingsAwaitedInsideATurn, WritesAfterAnswer

# How long an example waits for a thread it started before it fails, rather than hang.
_WAIT_SECONDS = 5.0
# Long enough for a thread started at once to have made its write.
_STARTED_AT_ONCE_SECONDS = 0.03


@contextmanager
def _holding(graph):
    """Hold graph's turn and reads, as an edit does."""
    turn, reads = graph.changes.taking_turns, graph.reads.changing
    turn.acquire()
    reads.take()
    try:
        yield
    finally:
        reads.release()
        turn.release()


def _failed_drawing(edit: str) -> None:
    raise OSError(f"the drawing of {edit} could not be written")


def _failed_write(edit: str) -> None:
    raise LookupError(f"python could not write {edit}")


class _LogsKept(logging.Handler):
    """The messages logged while it is attached, each with its error."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(f"{record.getMessage()} {record.exc_info[1] if record.exc_info else ''}")


class _EditsOfAGraph:
    """A graph's Change Log and reads, the writes after its edits' answers, and what each write and edit did, in order."""

    def __init__(self) -> None:
        self.graph = SimpleNamespace(changes=ChangeLog(None), scope=SimpleNamespace(folder=Path("work-folder-moved-from")), practices=SimpleNamespace(let_go=lambda: None))
        self.graph.reads = GraphReads(self.graph)
        self.writes = WritesAfterAnswer(self.graph.changes)
        self.done: list[str] = []
        self.rendering = threading.Event()
        self.rendered = threading.Event()
        # Whether the thread rendering slowly was a run in the background that gives way to calls alone, as it rendered.
        self.gave_way_to_calls_alone: bool | None = None

    def answered(self, edit: str, drawn_slowly: bool = False) -> None:
        """Answer edit, leaving its writes in its other formats, and in its drawing, to be made after its answer."""
        self.writes.add(lambda: self.done.append(f"{edit} written"), lambda: self._drawn(edit, drawn_slowly))

    def answered_failing(self, edit: str) -> None:
        """Answer edit, whose drawing's write fails, as a drawing whose file cannot be written does."""
        self.writes.add(lambda: self.done.append(f"{edit} written"), lambda: _failed_drawing(edit))

    def answered_unwritten(self, edit: str) -> None:
        """Answer edit, whose write in a format besides its drawings fails, as one its code refuses does."""
        self.writes.add(lambda: _failed_write(edit), lambda: self._drawn(edit, False))

    def _drawn(self, edit: str, slowly: bool) -> None:
        """Draw edit's drawing, rendering it with the graph let go, until told it rendered when drawn slowly."""
        with _holding(self.graph), WritesAfterAnswer.graph_let_go(self.graph):
            if slowly:
                self.gave_way_to_calls_alone = any(run.thread == threading.get_ident() and run.gives_way_to_calls_alone for run in BACKGROUND_RUNS.now)
                self.rendering.set()
                self.rendered.wait(_WAIT_SECONDS)
        self.done.append(f"{edit} drawn")

    def edited_meanwhile(self, edit: str) -> None:
        """Make edit as an edit is made: holding the graph's turn and reads, once the writes waiting before it are made."""
        with _holding(self.graph):
            self.writes.write_waiting_before_an_edit()
            self.done.append(f"{edit} made")


with description("the writes of node edits made after each edit's answer") as self:
    with before.each:
        self.edits = _EditsOfAGraph()

    with after.each:
        self.edits.rendered.set()

    with context("with an edit's drawing still rendering"):
        with before.each:
            self.edits.answered("first", drawn_slowly=True)
            self.edits.rendering.wait(_WAIT_SECONDS)
            made = threading.Thread(target=self.edits.edited_meanwhile, args=("second",), daemon=True)
            made.start()
            made.join(_WAIT_SECONDS)
            self.before_drawn = list(self.edits.done)

        with it("should make the next edit before the drawing is written"):
            expect(self.before_drawn).to(equal(["first written", "second made"]))

        # Card 64dc09dd646f: a class diagram's render held the interpreter, and an edit answered beside it waited for it
        # after each system call: 1.9 s rather than 0.07 s.
        with it("should render as a run in the background that gives way to the calls answered beside it"):
            expect(self.edits.gave_way_to_calls_alone).to(be_true)

        with it("should write the drawing once it rendered"):
            self.edits.rendered.set()
            self.edits.writes.write_waiting()
            expect(self.edits.done[-1]).to(equal("first drawn"))

    with context("with a second edit answered while the first edit's drawing renders"):
        with before.each:
            self.edits.answered("first", drawn_slowly=True)
            self.edits.rendering.wait(_WAIT_SECONDS)
            self.edits.answered("second")
            self.edits.rendered.set()
            self.edits.writes.write_waiting()

        with it("should write each edit's drawing in the order the edits were made"):
            expect([done for done in self.edits.done if done.endswith("drawn")]).to(equal(["first drawn", "second drawn"]))

    # An aggregate's rename moves the folder of its code once its edit is logged: a write started meanwhile wrote that
    # code halfway through the move.
    with context("with the call that made the edit still at work"):
        with before.each:
            self.written = threading.Event()
            with CALLS_BEING_ANSWERED.answering(ToolCall()):
                self.edits.writes.add(self.written.set)
                self.written_meanwhile = self.written.wait(_STARTED_AT_ONCE_SECONDS)

        with it("should wait for the call to be answered, then make the write"):
            expect([self.written_meanwhile, self.written.wait(_WAIT_SECONDS)]).to(equal([False, True]))

    with context("with no drawing rendering"):
        with it("should make every write still waiting, the drawings' too, when asked for every write"):
            self.edits.answered("first")
            self.edits.writes.write_waiting()
            expect(sorted(self.edits.done)).to(equal(["first drawn", "first written"]))

    # Card 549a3053d6cb: the drawings waiting are drawn on a thread of their own, which takes the Change Log's turn and
    # the graph's reads back once it renders, so a caller that waited for them while holding both waited forever.
    with context("asked for every write while holding the Change Log's turn, as an edit or a read of the graph does"):
        with it("should refuse, saying the drawings are drawn on a thread that needs the turn"):
            self.edits.answered("first")
            turn = self.edits.graph.changes.taking_turns
            turn.acquire()
            try:
                expect(self.edits.writes.write_waiting).to(raise_error(DrawingsAwaitedInsideATurn))
            finally:
                turn.release()

    # Card 5503fe95fede: a drawing's write that raised ended the thread drawing them, and the drawings after it waited.
    with context("with an edit's drawing whose write fails"):
        with before.each:
            self.logs = _LogsKept()
            logging.getLogger("harness.graph.writes_after_answer").addHandler(self.logs)
            self.edits.answered_failing("first")
            self.edits.answered("second")
            self.edits.writes.write_waiting()

        with after.each:
            logging.getLogger("harness.graph.writes_after_answer").removeHandler(self.logs)

        with it("should log the failure, naming its error"):
            expect([message for message in self.logs.messages if "the drawing of first could not be written" in message]).to(have_len(1))

        with it("should draw the next edit's drawing"):
            expect(self.edits.done).to(contain("second drawn"))

    # Issue #230: a write that raised left its edit's drawing undrawn, and raised in the next edit's own call, which was
    # refused for a change not its own.
    with context("with an edit whose write in another format fails"):
        with before.each:
            self.logs = _LogsKept()
            logging.getLogger("harness.graph.writes_after_answer").addHandler(self.logs)
            # The turn is held while both edits are answered, so both writes wait for the next edit, which makes them.
            with _holding(self.edits.graph):
                self.edits.answered_unwritten("first")
                self.edits.answered("second")
                self.edits.edited_meanwhile("third")
            self.edits.writes.write_waiting()

        with after.each:
            logging.getLogger("harness.graph.writes_after_answer").removeHandler(self.logs)

        with it("should make the write behind it, then the next edit"):
            expect([done for done in self.edits.done if not done.endswith("drawn")]).to(equal(["second written", "third made"]))

        with it("should draw the edit's own drawing"):
            expect(self.edits.done).to(contain("first drawn"))

        with it("should log the failure, naming its error"):
            expect([message for message in self.logs.messages if "python could not write first" in message]).to(have_len(1))

    # Card 6c9326c23bcb: a session lets go of its graph as its root or work folder moves (GraphReads.let_go), and a
    # drawing still rendering with the graph let go of took its reads back after and wrote on a graph no practice holds,
    # failing on in_graph None.
    with context("with an edit's drawing still rendering when its session lets go of the graph"):
        with before.each:
            self.logs = _LogsKept()
            logging.getLogger("harness.graph.writes_after_answer").addHandler(self.logs)
            self.edits.answered("first", drawn_slowly=True)
            self.edits.rendering.wait(_WAIT_SECONDS)
            self.edits.graph.reads.let_go()
            self.edits.rendered.set()
            self.edits.writes.write_waiting()

        with after.each:
            logging.getLogger("harness.graph.writes_after_answer").removeHandler(self.logs)

        with it("should not write the drawing"):
            expect("first drawn" in self.edits.done).to(be_false)

        with it("should log that the drawing stopped, naming the graph let go of"):
            expect([message for message in self.logs.messages if "work-folder-moved-from was let go of" in message]).to(have_len(1))
