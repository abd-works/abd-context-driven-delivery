"""The drawings of a node edit, drawn after the edit is answered: a drawing's write lets go of the graph
while it renders, so the next edit is made meanwhile, and each drawing is still written in the order the edits were
(card 31d9b81ec20e). On tools-model.md 44 arrows behind its drawing, the drawing's write after an edit routed every
missing arrow, 65 s, and the next edit waited for it."""

import logging
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import be_false, be_true, contain, equal, expect, have_len, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, WaitedLock
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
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
        """Answer edit, leaving its drawing to be drawn after its answer."""
        self.writes.add(lambda: self._drawn(edit, drawn_slowly))

    def answered_failing(self, edit: str) -> None:
        """Answer edit, whose drawing's write fails, as a drawing whose file cannot be written does."""
        self.writes.add(lambda: _failed_drawing(edit))

    def _drawn(self, edit: str, slowly: bool) -> None:
        """Draw edit's drawing, rendering it with the graph let go, until told it rendered when drawn slowly."""
        with _holding(self.graph), WritesAfterAnswer.graph_let_go(self.graph):
            if slowly:
                self.gave_way_to_calls_alone = any(run.thread == threading.get_ident() and run.gives_way_to_calls_alone for run in BACKGROUND_RUNS.now)
                self.rendering.set()
                self.rendered.wait(_WAIT_SECONDS)
        self.done.append(f"{edit} drawn")

    def edited_meanwhile(self, edit: str, looked_up_for: float = 0.0) -> None:
        """Make edit as an edit is made: holding the graph's turn and reads, once it looked up its node for
        looked_up_for seconds."""
        time.sleep(looked_up_for)
        with _holding(self.graph):
            self.done.append(f"{edit} made")


with description("the drawings of node edits drawn after each edit's answer") as self:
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
            expect(self.before_drawn).to(equal(["second made"]))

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

    # Card 4a59321f0013: the drawing after a story's rename held the Change Log's turn 6 s on the dev lane, and the rename
    # that named it back, asked for at once, waited behind it.
    with context("with the next edit asked for just after an edit's answer"):
        with before.each:
            with CALLS_BEING_ANSWERED.answering(ToolCall()):
                self.edits.answered("first")
            with CALLS_BEING_ANSWERED.answering(ToolCall()):
                self.edits.edited_meanwhile("second", looked_up_for=_STARTED_AT_ONCE_SECONDS)
            self.edits.writes.write_waiting()

        with it("should make the next edit before the drawing is written"):
            expect(self.edits.done).to(equal(["second made", "first drawn"]))

    # Card 9b99bbcde8f2: what a drawing written after an edit's answer said went to the chat the checkout was assigned to.
    with context("asked for by a chat's edit"):
        with before.each:
            self.drawn_for, self.drawn = [], threading.Event()
            self.call_of = lambda chat: CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(chat=ChatPointer(chat))))
            self.noted = lambda: (self.drawn_for.append(WritesAfterAnswer.drawn_for()), self.drawn.set()) and None

        with it("should be drawn for that chat once its call is answered"):
            with self.call_of("chat-editing"):
                self.edits.writes.add(self.noted)
            expect([self.drawn.wait(_WAIT_SECONDS), self.drawn_for]).to(equal([True, ["chat-editing"]]))

        with it("should be drawn for that chat in another chat's call, and for none after it"):
            with patch.object(CALLS_BEING_ANSWERED, "once_answered", lambda follow: None):
                with self.call_of("chat-editing"):
                    self.edits.writes.add(self.noted)
                    self.edits.writes.add_drawings_behind([self.noted])
                self.edits.writes.add(self.noted)
            with self.call_of("chat-rendering"):
                self.edits.writes.write_waiting()
            expect([self.drawn_for, WritesAfterAnswer.drawn_for()]).to(equal([["chat-editing", "", "chat-editing"], None]))

    # Card 4a59321f0013: the session a drawing is drawn for was worked out again for every format each node asked of it.
    with context("asking for what it works out once for itself"):
        with before.each:
            self.made = []
            asked = lambda: [WritesAfterAnswer.kept_while_drawn("session", lambda: self.made.append("session") or "main") for _ in range(3)]  # noqa: E731
            self.edits.writes.add(asked)
            self.edits.writes.add(asked)
            self.edits.writes.write_waiting()

        with it("should work it out once for each drawing"):
            expect(self.made).to(equal(["session", "session"]))

    with context("with no drawing rendering"):
        with it("should draw every drawing still waiting when asked for them"):
            self.edits.answered("first")
            self.edits.writes.write_waiting()
            expect(self.edits.done).to(equal(["first drawn"]))

    # Card 549a3053d6cb: the drawings waiting are drawn on a thread of their own, which takes the Change Log's turn and
    # the graph's reads back once it renders, so a caller that waited for them while holding both waited forever.
    with context("asked for every drawing while holding the Change Log's turn, as an edit or a read of the graph does"):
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
