"""WritesAfterAnswer - the writes of a node edit in its other formats, made after the edit is answered."""

from __future__ import annotations

import logging
import threading
import weakref
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.graph.graph_reads import GraphLetGo

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog

_LOG = logging.getLogger(__name__)

# The run in the background a thread drawing after edits' answers is while it has let go of the graph (``graph_let_go``).
_DRAWING_RUN = "drawing a drawing after an edit's answer, the graph let go"

# Whether this thread is drawing the drawings waiting after edits' answers, so it may let go of the graph while it renders.
_DRAWING_AFTER_ANSWERS: ContextVar[bool] = ContextVar("drawing_after_answers", default=False)


class DrawingsAwaitedInsideATurn(RuntimeError):
    """The drawings waiting after edits' answers were asked for (*WritesAfterAnswer* ``write_waiting``) by a thread that
    holds the Change Log's turn: they are drawn on a thread of their own, which takes the turn and the graph's reads back
    once it renders, so a caller waiting for them while holding the turn, and the reads every edit and read of the graph
    takes after it (*GraphReads* ``unchanging``), would wait forever."""

    def __init__(self, log: Path | None) -> None:
        self.log = log
        kept = f" of {log}" if log is not None else ""
        super().__init__(f"The drawings waiting after edits' answers were asked for while this thread holds the Change Log's turn{kept}: they are drawn on a thread of their own that takes the turn and the graph's reads back, so ask for them outside every edit and read of the graph.")


class WritesAfterAnswer:
    """The writes of the edits a view made, in every format but the node's own, waiting to be made after the edit was
    answered: the view shows the edit once the change log and the graph hold it, and each format's badge stays yellow
    until its file holds it, since writing drawings and code took longer than the person should wait for the view.

    The writes are made in the order the edits were, each while the change log's turn is held, as every edit is made:
    a thread made for them takes the turn once the edit's call lets it go, and any other edit, or anything else that
    takes the turn and asks first (``write_waiting_before_an_edit``), makes the writes still waiting itself, so a format
    never writes an edit after a later one, and the next edit finds every file as the last one left it. A write the
    process ends before is a change a format has not written, which the change log keeps and ``graph.synch`` writes.

    The drawings' writes wait apart, and an edit does not make them first: one thread at a time draws them, in the order
    the edits were, and lets go of the graph while it renders a model drawn apart from it (``graph_let_go``), so the next
    edit is made meanwhile. No edit writes a drawing in its answer, so each drawing is still written in the order the
    edits were. A class diagram 44 arrows behind its model routed every one of them, 65 s, and the next edit waited for it
    (card 31d9b81ec20e).

    A write that fails is logged and the writes after it are still made (``_made``), so neither ``write_waiting`` nor the
    next edit raises it: the chat hears of it through the graph's *WriteFailuresTold*, which the node's write after the
    answer tells before the failure reaches this log (``PersistentNode._written_unchanging``), its change waiting in the
    change log for ``graph.synch`` (card 875265a2c6b8)."""

    def __init__(self, log: ChangeLog) -> None:
        self._log = log
        self._waiting: deque[Callable[[], None]] = deque()
        self._drawings: deque[Callable[[], None]] = deque()
        self._drawings_behind: deque[Callable[[], bool]] = deque()
        # Held by the one thread drawing the drawings waiting, taken before the change log's turn.
        self._drawing = threading.Lock()

    def add(self, write: Callable[[], None], drawn: Callable[[], None] | None = None) -> None:
        """Make write, then drawn, the edit's drawings, once the call that made the edit is answered
        (``CallsBeingAnswered.once_answered``) and the change log's turn is free. An edit may work on after it is logged
        and its turn is over: an aggregate's rename moves the folder of its code then, and a thread started at once
        wrote that code halfway through the move, in the file the rename was taking away, so the write was told as
        failed one time in fifteen (card d8a4494eed73)."""
        self._waiting.append(write)
        if drawn is not None:
            self._drawings.append(drawn)
        CALLS_BEING_ANSWERED.once_answered(threading.Thread(target=self._written_then_drawn, name="formats written after an edit's answer", daemon=True).start)

    def add_drawings_behind(self, drawn: list[Callable[[], bool]]) -> None:
        """Make each of drawn after the call being answered, again for as long as it says another drawing waits: the
        drawings a graph found behind as it loaded (``Graph.replayed_from_log``). They wait behind the drawings of every
        edit, those made later too, so no edit's drawing waits for one that catches up."""
        if not drawn:
            return
        self._drawings_behind.extend(drawn)
        CALLS_BEING_ANSWERED.once_answered(threading.Thread(target=self._written_then_drawn, name="drawings written after a graph's load", daemon=True).start)

    def write_waiting_before_an_edit(self) -> None:
        """Make every write still waiting but the drawings', in the order they were added, while holding the change
        log's turn: what an edit makes before it is made. One that fails is not raised here, where it would refuse the
        next edit for a change not its own: it is told to the chat and logged (``_made``)."""
        with self._log.taking_turns:
            while self._waiting:
                self._made(self._waiting.popleft())

    def write_waiting(self) -> None:
        """Make every write still waiting, the drawings' too, in the order they were added; a drawing another thread is
        drawing is waited for. Refused for a thread that holds the change log's turn (*DrawingsAwaitedInsideATurn*), since
        the thread drawing takes the turn and the graph's reads back to write. A write that fails is not raised here: it
        is told to the chat and logged (``_made``)."""
        if self._log.holds_turn:
            raise DrawingsAwaitedInsideATurn(self._log.file)
        self.write_waiting_before_an_edit()
        self._draw_waiting()

    @staticmethod
    def draws_after_answers() -> bool:
        """Whether this thread draws the drawings waiting after edits' answers, so it may let go of the graph while it
        renders (``graph_let_go``)."""
        return _DRAWING_AFTER_ANSWERS.get()

    @staticmethod
    @contextmanager
    def graph_let_go(graph: Any) -> Iterator[None]:
        """Let go of graph's reads and its change log's turn while the block runs, when this thread draws the drawings
        waiting after edits' answers (``draws_after_answers``), then take them back, in the order an edit takes them;
        nothing for another thread. Stopped with *GraphLetGo* when the graph's holder let go of it meanwhile
        (``GraphReads.let_go``), as a session does when its root or work folder moves: the practices hold none of its
        nodes then, and the drawing written after failed on in_graph None (card 6c9326c23bcb).

        While the graph is let go the thread is a run in the background that gives way to calls alone (*BackgroundRuns*),
        so a render that goes through its work given way (``BACKGROUND_RUNS.through``), as a class diagram's arrow search
        does, pauses for the calls answered beside it, and beside none goes on unpaused: a render holding the
        interpreter made each system call of the next edit's answer wait for it back, and an edit made while a class
        diagram caught up answered in 1.9 s rather than 0.07 s (card 64dc09dd646f). Only while the graph is let go, since a call waiting for the turn or the reads the thread holds
        otherwise is not marked waiting, and the render would give way to the call waiting for it."""
        if not _DRAWING_AFTER_ANSWERS.get():
            yield
            return
        with graph.reads.changing.let_go(), graph.changes.turn_let_go(), BACKGROUND_RUNS.running(_DRAWING_RUN, gives_way_to_calls_alone=True):
            yield
        graph.reads.refused_once_let_go()

    def _written_then_drawn(self) -> None:
        self.write_waiting_before_an_edit()
        token = _DRAWING_AFTER_ANSWERS.set(True)
        try:
            self._draw_waiting()
        finally:
            _DRAWING_AFTER_ANSWERS.reset(token)

    def _draw_waiting(self) -> None:
        """Make every drawing's write still waiting, in the order they were added, then the drawings behind, each while
        holding the change log's turn, once no other thread draws them."""
        with self._drawing:
            while True:
                with self._log.taking_turns:
                    if self._drawings:
                        self._made(self._drawings.popleft())
                    elif self._drawings_behind:
                        self._made(self._next_drawn_behind)
                    else:
                        return

    def _next_drawn_behind(self) -> None:
        """Draw the next drawing behind; what draws it is kept for as long as it says another one waits, and let go of
        when it raises."""
        draw = self._drawings_behind.popleft()
        if draw():
            self._drawings_behind.appendleft(draw)

    def _made(self, write: Callable[[], None]) -> None:
        """Make write, logging one that fails, with its error, so the writes after it are still made: this thread is the
        last that could catch it, and one failure ended it with every later drawing left waiting (card 5503fe95fede),
        or, in a format besides the drawings, left its own edit's drawing undrawn and refused the next edit (issue
        #230). The node's write has told the chat of it already (*WriteFailuresTold*,
        ``PersistentNode._written_unchanging``). A write of a graph its holder let go of meanwhile stops with
        *GraphLetGo*, logged naming the graph: its change waits in the log for the graph the holder makes next."""
        try:
            write()
        except GraphLetGo as let_go:
            _LOG.warning("A write after an edit's answer stopped: %s", let_go)
        except Exception:  # noqa: BLE001 - the thread writing after edits' answers logs what no caller is left to catch.
            _LOG.exception("A write after an edit's answer failed; the writes after it are still made")


class WritesAfterAnswerOfLogs:
    """The *WritesAfterAnswer* of each change log the process holds, made the first time a log asks and let go of with
    it. The process keeps one (``WRITES_AFTER_ANSWER``)."""

    def __init__(self) -> None:
        self._writes: weakref.WeakKeyDictionary[ChangeLog, WritesAfterAnswer] = weakref.WeakKeyDictionary()
        self._guard = threading.Lock()

    def of(self, log: ChangeLog) -> WritesAfterAnswer:
        """The writes waiting on log."""
        with self._guard:
            writes = self._writes.get(log)
            if writes is None:
                writes = self._writes[log] = WritesAfterAnswer(log)
            return writes


WRITES_AFTER_ANSWER = WritesAfterAnswerOfLogs()
