"""WritesAfterAnswer - the drawings of a node edit, drawn after the edit is answered."""

from __future__ import annotations

import logging
import threading
import time
import weakref
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.agent_tools.thread_waits import BACKGROUND_RUNS, CALL_LOOK_SECONDS, THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.graph.graph_reads import GraphLetGo

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog

_LOG = logging.getLogger(__name__)

# The run in the background a thread drawing after edits' answers is while it has let go of the graph (``graph_let_go``).
_DRAWING_RUN = "drawing a drawing after an edit's answer, the graph let go"

# How long no call may have been answered before the thread drawing after edits' answers takes the Change Log's turn
# for the next drawing: a chat's next edit, or a batch's, made just after an answer goes first, rather than wait behind a
# drawing nobody waits for (card 4a59321f0013: a story renamed and named back at once waited 0.3 s on the story map's
# drawings here, and 3.7 s on the dev lane).
QUIET_SECONDS_BEFORE_DRAWING = 0.05
# The longest a drawing waits for such a quiet moment, so pages asking the server all the time do not hold it back.
QUIET_AWAITED_AT_MOST_SECONDS = 1.0

# Whether this thread is drawing the drawings waiting after edits' answers, so it may let go of the graph while it renders.
_DRAWING_AFTER_ANSWERS: ContextVar[bool] = ContextVar("drawing_after_answers", default=False)
# The chat whose call asked for what this thread draws, empty when a page or nothing did; none while it draws nothing.
_DRAWN_FOR: ContextVar[str | None] = ContextVar("drawn_for", default=None)
# What the drawing this thread draws now worked out once for itself (``kept_while_drawn``); none while it draws none.
_KEPT_WHILE_DRAWN: ContextVar[dict[object, Any] | None] = ContextVar("kept_while_drawn", default=None)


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
    """The drawings of the edits made, waiting to be drawn after each edit was answered: every other format is written
    before the answer (``PersistentNode.persist``), and a drawing's badge stays yellow until its file holds the edit,
    since drawing took longer than the person should wait for a view.

    One thread at a time draws them, in the order the edits were, each while the change log's turn is held, as every edit
    is made, and lets go of the graph while it renders a model drawn apart from it (``graph_let_go``), so the next edit is
    made meanwhile. It takes the turn for each drawing at a quiet moment, no call answered and none just ended, so an edit
    asked for just after another's answer is made first (card 4a59321f0013). No edit writes a drawing in its answer, so
    each drawing is still written in the order the edits were.
    A class diagram 44 arrows behind its model routed every one of them, 65 s, and the next edit waited for it (card
    31d9b81ec20e). A drawing the process ends before is a change its format has not written, which the change log keeps
    and the next load of the graph, or ``graph.synch``, draws.

    A write that fails is logged and the writes after it are still made (``_made``), so ``write_waiting`` does not raise
    it: the chat hears of it through the graph's *WriteFailuresTold*, which the node's write after the
    answer tells before the failure reaches this log (``PersistentNode._drawn_unchanging``), its change waiting in the
    change log for ``graph.synch`` (card 875265a2c6b8). By then no call of that chat is being answered, so each drawing
    is kept with the chat its edit came from (``drawn_for``): what it has to say went to whichever chat the checkout was
    assigned to, or to the server's log alone (card 9b99bbcde8f2)."""

    def __init__(self, log: ChangeLog) -> None:
        self._log = log
        # Each with the chat whose call asked for it (``_asking``): the writes of every format but the drawings first, then
        # the drawings.
        self._files: deque[tuple[str, Callable[[], None]]] = deque()
        self._drawings: deque[tuple[str, Callable[[], None]]] = deque()
        self._drawings_behind: deque[tuple[str, Callable[[], bool]]] = deque()
        # Held by the one thread drawing the drawings waiting, taken before the change log's turn.
        self._drawing = threading.Lock()

    def add(self, drawn: Callable[[], None]) -> None:
        """Draw an edit's drawings (drawn) once the call that made the edit is answered
        (``CallsBeingAnswered.once_answered``) and the change log's turn is free. An edit may work on after it is logged
        and its turn is over: an aggregate's rename moves the folder of its code then, and a thread started at once wrote
        halfway through the move (card d8a4494eed73)."""
        self._drawings.append((self._asking(), drawn))
        CALLS_BEING_ANSWERED.once_answered(threading.Thread(target=self._drawn_after_answers, name="drawings written after an edit's answer", daemon=True).start)

    def add_files(self, written: Callable[[], None]) -> None:
        """Write an edit's files in every format but its own and the drawings (written) once the call that made the edit
        is answered, before any drawing and with no quiet moment awaited, in the order the edits were made: the answer
        waits only for the change log and the node's own file, every pane showing the edit from the graph at once, and
        the other files land just after (card c03d9fe96bb4). The next edit writes those still waiting first
        (``files_written_now``), so it is made on top of them."""
        self._files.append((self._asking(), written))
        CALLS_BEING_ANSWERED.once_answered(threading.Thread(target=self._drawn_after_answers, name="files written after an edit's answer", daemon=True).start)

    def files_written_now(self) -> None:
        """Make every write of files still waiting after an edit's answer (``add_files``) on this thread, in order, each
        while holding the change log's turn, as the thread writing after answers does: an edit about to be made calls
        this, since one of those files may be its own, which would otherwise be behind the earlier edit and keep it
        waiting."""
        while self._files:
            with self._log.taking_turns:
                if not self._files:
                    return
                self._made(*self._files.popleft())

    def add_drawings_behind(self, drawn: list[Callable[[], bool]]) -> None:
        """Make each of drawn after the call being answered, again for as long as it says another drawing waits: the
        drawings a graph found behind as it loaded (``Graph.replayed_from_log``). They wait behind the drawings of every
        edit, those made later too, so no edit's drawing waits for one that catches up."""
        if not drawn:
            return
        asking = self._asking()
        self._drawings_behind.extend((asking, each) for each in drawn)
        CALLS_BEING_ANSWERED.once_answered(threading.Thread(target=self._drawn_after_answers, name="drawings written after a graph's load", daemon=True).start)

    def write_waiting(self) -> None:
        """Draw every drawing still waiting, in the order they were added; a drawing another thread is
        drawing is waited for. Refused for a thread that holds the change log's turn (*DrawingsAwaitedInsideATurn*), since
        the thread drawing takes the turn and the graph's reads back to write. A write that fails is not raised here: it
        is told to the chat and logged (``_made``)."""
        if self._log.holds_turn:
            raise DrawingsAwaitedInsideATurn(self._log.file)
        self._draw_waiting()

    @staticmethod
    def _asking() -> str:
        """The chat whose call is being answered; empty for a page's call, or none."""
        call = CALLS_BEING_ANSWERED.current
        return call.chat_id if call is not None else ""

    @staticmethod
    def drawn_for() -> str | None:
        """The chat whose edit, or load of the graph, asked for what this thread draws now, whichever call it is drawn
        in: another chat's call may draw every drawing waiting (``write_waiting``). Empty when a page's did; none while
        this thread draws none."""
        return _DRAWN_FOR.get()

    @staticmethod
    def kept_while_drawn(key: object, made: Callable[[], Any]) -> Any:
        """What made answers, made once for each drawing this thread draws and kept by key until it is drawn, such as the
        session it is drawn for: worked out again for every format each node asked of it, that took 2 s of a story's
        rename on the dev lane (card 4a59321f0013). Made each time it is asked outside a drawing."""
        kept = _KEPT_WHILE_DRAWN.get()
        if kept is None:
            return made()
        if key not in kept:
            kept[key] = made()
        return kept[key]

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

    def _drawn_after_answers(self) -> None:
        """Draw every drawing waiting, each at a quiet moment (``_quiet_awaited``)."""
        token = _DRAWING_AFTER_ANSWERS.set(True)
        try:
            while self._is_waiting:
                if not self._files:
                    self._quiet_awaited()
                if not self._drew_next():
                    return
        finally:
            _DRAWING_AFTER_ANSWERS.reset(token)

    def _draw_waiting(self) -> None:
        """Make every drawing's write still waiting, in the order they were added, then the drawings behind."""
        while self._drew_next():
            pass

    @property
    def _is_waiting(self) -> bool:
        return bool(self._files or self._drawings or self._drawings_behind)

    def _drew_next(self) -> bool:
        """Make the next drawing's write, the drawings of edits before those behind, while holding the change log's turn,
        once no other thread draws one; whether one waited. A drawing another thread is drawing is waited for."""
        with self._drawing, self._log.taking_turns:
            if self._files:
                self._made(*self._files.popleft())
            elif self._drawings:
                self._made(*self._drawings.popleft())
            elif self._drawings_behind:
                self._made(self._drawings_behind[0][0], self._next_drawn_behind)
            else:
                return False
            return True

    def _quiet_awaited(self) -> None:
        """Wait, for at most ``QUIET_AWAITED_AT_MOST_SECONDS``, until no call is answered and none was for
        ``QUIET_SECONDS_BEFORE_DRAWING`` (*BackgroundRuns* ``is_quiet``): an edit asked for just after an answer takes
        the turn first, and its drawing is written with the others after it."""
        given_up = time.monotonic() + QUIET_AWAITED_AT_MOST_SECONDS
        with THREAD_WAITS.waiting():
            while not BACKGROUND_RUNS.is_quiet(QUIET_SECONDS_BEFORE_DRAWING) and time.monotonic() < given_up:
                time.sleep(CALL_LOOK_SECONDS)

    def _next_drawn_behind(self) -> None:
        """Draw the next drawing behind; what draws it is kept for as long as it says another one waits, and let go of
        when it raises."""
        asking, draw = self._drawings_behind.popleft()
        if draw():
            self._drawings_behind.appendleft((asking, draw))

    def _made(self, asking: str, write: Callable[[], None]) -> None:
        """Make write, which the chat asking asked for (``drawn_for``), logging one that fails, with its error, so the writes after it are still made: this thread is the
        last that could catch it, and one failure ended it with every later drawing left waiting (card 5503fe95fede).
        The node's write has told the chat of it already (*WriteFailuresTold*,
        ``PersistentNode._drawn_unchanging``). A write of a graph its holder let go of meanwhile stops with
        *GraphLetGo*, logged naming the graph: its change waits in the log for the graph the holder makes next."""
        drawn_for, kept = _DRAWN_FOR.set(asking), _KEPT_WHILE_DRAWN.set({})
        try:
            write()
        except GraphLetGo as let_go:
            _LOG.warning("A write after an edit's answer stopped: %s", let_go)
        except Exception:  # noqa: BLE001 - the thread writing after edits' answers logs what no caller is left to catch.
            _LOG.exception("A write after an edit's answer failed; the writes after it are still made")
        finally:
            _KEPT_WHILE_DRAWN.reset(kept)
            _DRAWN_FOR.reset(drawn_for)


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
