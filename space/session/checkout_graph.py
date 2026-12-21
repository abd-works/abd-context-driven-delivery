"""CheckoutGraph - the one knowledge graph of a checkout, which every session working on the whole checkout holds."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.agent_tools.thread_waits import WaitedTurn
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, ChangeLog
from harness.graph.drawings_in_git import DrawingsInGit
from harness.graph.drawings_last_drawn import LAST_DRAWN_FOLDER
from harness.graph.graph import Graph
from harness.graph.render_stamps_file import RENDER_STAMPS_FILE_NAME
from harness.graph.write_failures import FailedWrite, HandEdit, KeptByHand, PutBackOn, WriteFailuresTold
from harness.graph.writes_after_answer import WritesAfterAnswer
from space.session.session import MAIN_SESSION_NAME, Session
from space.session.session_graph import IDLE_GRAPH_SECONDS
from space.work_state import SESSIONS_FOLDER

if TYPE_CHECKING:
    from harness.graph.edits_taken_out import EditsTakenOutTold
    from harness.graph.graph_rebuilt import GraphRebuilt
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
    from harness.guidance.practice import Fidelity, Practice
    from space.session.sessions import Sessions


class CheckoutGraph(WriteFailuresTold):
    """*CheckoutGraph* is the one knowledge graph of a checkout (CDR 0007 of harness/graph, section 3; the person,
    2026-12-16: "we don't create session specific graphs anymore"). Its *Sessions*, one for each checkout, make it once
    and keep it, and every session working on the whole checkout holds it (``SessionGraph.graph``), so a second session
    of the same folder adds its own objects and its filter, never a second graph.

    It is made with the practices of the checkout's main session, which always exists and works on the checkout's top,
    opened there by names, and saved, its change log kept and its drawings stamped, in ``.sessions/main``. What differs
    from one session to another is asked of the session the call being answered is for, the main session when no call
    is answered: the practices switched on (``working``), the areas (``shown_areas``) and the formats chosen for each
    fidelity (``chosen_formats``). It tells a failure to the calling session's chat and a move to every session holding
    it, and it is let go once no session has asked for it in ``IDLE_GRAPH_SECONDS``."""

    def __init__(self, sessions: Sessions) -> None:
        self._sessions = sessions
        self._graph: Graph | None = None
        # The main session's practices the graph was made with: made again on its new root or work folder, they hold
        # none of the graph, so it is made again with them (``_is_of_its_practices``).
        self._made_with: list[Practice] | None = None
        # The main session, loaded once: the practices the graph is made with are its own.
        self._main: Session | None = None
        # Taken around the graph held, forgotten and let go of; the graph itself is made under a turn of its own
        # (``_making``), so a call asking only whether it is made never waits out a restore.
        self._lock = threading.RLock()
        self._making = WaitedTurn()
        # The graph this thread is making, given to it when what the making does asks for the graph again, as a hand edit
        # a restore finds loads its node through the session: waiting for the turn it held, it waited for ever (card
        # bdf717056bba).
        self._being_made = threading.local()
        # How many times the graph was forgotten, so a graph made on practices forgotten meanwhile is not kept.
        self._forgotten = 0
        # When any session last asked for the graph, so one nobody asks for is let go (``let_go_when_idle``).
        self._asked_at = time.monotonic()
        # The session that last asked for the graph, which what is read or written outside any call answered, as a
        # spec or a script asks in process, is for: the main session until one asks (``asked_by``).
        self._last_asked_by: Session | None = None
        # Why the graph last made was opened by names rather than held as saved, until a session's read takes it
        # to its log (``dropped_once``).
        self._dropped: GraphRebuilt | None = None

    # Making the Graph

    @property
    def graph(self) -> Graph:
        """The checkout's one graph, made the first time a session asks for it, and again after it was let go of: every
        ask counts as one, which the idle sweep reads."""
        self._asked_at = time.monotonic()
        graph = self._graph
        if graph is not None and self._is_of_its_practices:
            return graph
        being_made = getattr(self._being_made, "graph", None)
        if being_made is not None:
            return being_made
        if graph is not None:
            self.forget()
        with self._making:
            made = None
            while made is None:
                made = self._made_unless_forgotten()
            return made

    def asked_by(self, session: Session) -> Graph:
        """The graph, asked for by session, which what is read or written outside any call answered is then for."""
        self.asked_for(session)
        return self.graph

    def asked_for(self, session: Session) -> None:
        """Make session the one what is read or written outside any call answered is for, the graph made or not: a
        session reading its own choices in process, such as the rules its guidance selection shows, before it has asked
        for the graph."""
        self._last_asked_by = session

    @property
    def made(self) -> Graph | None:
        """The graph once it is made, never making it: what a count that must not wait for a graph reads."""
        return self._graph

    @property
    def _is_of_its_practices(self) -> bool:
        """Whether the main session still has the practices the graph was made with: a move of its root or work folder
        makes them again (``Session._forget_practices``), and the graph's are then nobody's."""
        return self.main.practices.every is self._made_with

    @property
    def shared_practices(self) -> list[Practice]:
        """The main session's practices, which the graph is made with and every other session holding it shares, each
        asking this graph for what the calling session has of it (*SessionOutputs*) from the moment it is shared, before
        the graph is made too: a session's rules switched on before its first graph went to the main session's record."""
        practices = self.main.practices.every
        for output in practices:
            if output.guidance.outputs_asked_of is not self:
                output.guidance.outputs_asked_of = self
        return practices

    @property
    def main(self) -> Session:
        """The checkout's main session, whose practices the graph is made with: loaded once, the one object the sessions
        hold for its folder."""
        if self._main is None:
            self._main = self._sessions.held.load(self._sessions.folder_of(MAIN_SESSION_NAME))
        return self._main

    @property
    def folder(self) -> Path:
        """``.sessions/main`` of the checkout: where the graph is saved, its change log kept and its drawings stamped."""
        return Path(self.main.checkout.root) / SESSIONS_FOLDER / MAIN_SESSION_NAME

    @property
    def changes(self) -> ChangeLog:
        """The graph's change log: the graph's own once it is made, else the one it will open, read from its file once a
        session's log is taken in (``_logs_taken_in``), so a page that changes one choice never makes the graph."""
        graph = self._graph
        if graph is not None:
            return graph.changes
        with self._lock:
            self._logs_taken_in()
        return ChangeLog(self.folder / CHANGE_LOG_FILE_NAME)

    def _graph_made(self, practices: list[Practice]) -> Graph:
        """The checkout's graph, made with practices, the main session's, kept and saved in ``.sessions/main``, asking the
        calling session for what differs by session."""
        main = self.main
        self._logs_taken_in()
        graph = Graph(output.guidance for output in practices)
        graph.practices.switched_on_by = self
        graph.practices.narrowed_by = self
        graph.kept_in = graph.saved_in = self.folder
        graph.failures_told = self
        graph.moves_told = self
        graph.use_patterns_of(main.context_config.root)
        graph.keeps_saved_overlays = True
        # Laid before the graph opens, so it opens with them: laid after, they let go of the manifest of the files the
        # graph read by names (card a4f1ebb9cc14).
        graph.overlays = self._overlays_chosen
        # git lists the drawings while the saved graph is restored, for their stamps once it is.
        in_git = DrawingsInGit(main.work_root)
        in_git.start()
        self._being_made.graph = graph
        try:
            self._dropped = graph.reads.open_names(main.work_root)
        finally:
            self._being_made.graph = None
        graph.render_stamps.opened_on(in_git)
        graph.render_stamps.places.opened_on(main.checkout.root, main.repo.main_clone.root, Path(SESSIONS_FOLDER) / MAIN_SESSION_NAME)
        return graph

    def dropped_once(self) -> GraphRebuilt | None:
        """Why the graph was opened by names rather than held as its saved file, such as a save cut short or in an older
        shape, answered to the first read that asks after the graph was made, and none after: the graph is opened as it
        is made, before any read, so the read that makes it current drops no save itself, and the session's log would
        otherwise never say why the save was dropped (``SessionGraph.current``; card 7ea70c23e3e6)."""
        with self._lock:
            dropped, self._dropped = self._dropped, None
        return dropped

    # Asking the Calling Session

    @property
    def working(self) -> list[str]:
        """The keys of the practices the calling session switches on (*SwitchedOn*)."""
        return self._calling.practices.working

    @property
    def shown_areas(self) -> dict[str, list[str]]:
        """The node paths of every area the calling session holds, by practice key (*NarrowedBy*)."""
        return self._calling.filter.shown_areas

    def practice_output_of(self, practice: PracticeGuidance) -> Practice | None:
        """What practice, one of the graph's, has in the calling session (*SessionOutputs*): that session, its folder and
        its log. None for the main session, whose output the practice works in, and for a session holding another
        instance of the practice."""
        calling = self._calling
        if calling is self.main:
            return None
        return next((output for output in calling.practices.every if output.guidance is practice), None)

    def session_output_of(self, fidelity: FidelityGuidance) -> Fidelity | None:
        """What fidelity, of one of the graph's practices, has in the calling session (*SessionOutputs*): the formats it
        chose, its folders and its reports. None where its practice has no output of the calling session's own
        (``practice_output_of``)."""
        practice = fidelity.practice_guidance
        output = self.practice_output_of(practice) if practice is not None else None
        return output.of_fidelity(fidelity) if output is not None else None

    def overlay(self) -> None:
        """Lay on the graph, when it is made, the overlays every session holding it chose, together; a graph made later
        reads them as it is made."""
        with self._lock:
            if self._graph is not None:
                self._graph.overlays = self._overlays_chosen

    def lay(self, overlays: list[str]) -> None:
        """Lay overlays on the graph, once it is made, beside those laid already, though no session holding it chose
        them, as a call that only reads asks (*Session.overlay_for_call*)."""
        with self._lock:
            if self._graph is not None:
                self._graph.lay_overlays_beside(overlays)

    @property
    def _overlays_chosen(self) -> list[str]:
        """The overlays laid on the graph already, then those every session holding it chose, the main session's first,
        each pattern once: an overlay stays laid while the graph lives, and a graph opened from its save keeps the
        overlays it was saved with (``Graph.keeps_saved_overlays``). Which sessions hold the graph changes as chats open
        them, fewer just after a restart, and a session turning off an overlay another still chose changed the overlays
        too; each change let go of what the graph read and read the whole working copy again (card 9b39e3b56078)."""
        holding = [self.main, *(session for session in self._sessions.held.holding(self) if session is not self.main)]
        laid = self._graph.overlays if self._graph is not None else []
        chosen = [*laid, *(overlay for session in holding for overlay in session.overlays)]
        by_pattern: dict[str, str] = {}
        for overlay in chosen:
            by_pattern.setdefault(Path(overlay).name, overlay)
        return list(by_pattern.values())

    @property
    def _calling(self) -> Session:
        """The session the call being answered is for: the one whose chat's edit this thread draws after its answer, worked
        out once for each drawing (*WritesAfterAnswer* ``kept_while_drawn``), else the one the call works for, the
        session it names or else its chat's (``ToolCall.session_worked_for``); outside any call, the session that last asked for the graph, else main; the main session when
        that session holds another graph."""
        drawn_for = WritesAfterAnswer.drawn_for()
        call = CALLS_BEING_ANSWERED.current
        if drawn_for is not None:
            session = WritesAfterAnswer.kept_while_drawn((id(self), drawn_for), lambda: self._sessions.opened.current(drawn_for))
        elif call is not None and call.project is not None:
            session = call.session_worked_for
        else:
            session = self._last_asked_by
            if session is None:
                return self.main
        if session is None or session.session_graph.checkout_graph is not self:
            return self.main
        return session

    # Telling the Sessions

    def failed(self, failure: FailedWrite) -> None:
        self._calling.session_graph.failed(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self._calling.session_graph.hand_edit(edit)

    def taken_back(self, said: str, chat: str) -> None:
        self._calling.session_graph.taken_back(said, chat)

    def places_put_back(self, put_back: PutBackOn) -> None:
        self._calling.session_graph.places_put_back(put_back)

    def kept_by_hand(self, kept: KeptByHand) -> None:
        self._calling.session_graph.kept_by_hand(kept)

    def edits_taken_out(self, told: EditsTakenOutTold) -> None:
        self._calling.session_graph.edits_taken_out(told)

    def not_utf8(self, files: list[str]) -> None:
        self._calling.session_graph.not_utf8(files)

    def names_not_listed(self, files: list[str]) -> None:
        self._calling.session_graph.names_not_listed(files)

    def moved(self, practice: str, moved_to: Callable[[str], str]) -> None:
        """A node of practice was renamed or moved (*MovesTold*): followed in the idea file of every session holding the
        graph, since each may name it."""
        for session in self._sessions.held.holding(self):
            session.session_graph.moved(practice, moved_to)

    # Letting Go

    def let_go_when_idle(self, now: float) -> None:
        """Let go of the graph when no session has asked for it in ``IDLE_GRAPH_SECONDS`` by now, a ``time.monotonic``
        reading, writing the changes its file does not hold yet: the next ask restores it from ``.sessions/main``.
        Letting go cuts each node's ties, so reference counting frees it at once (``GraphReads.let_go``)."""
        with self._lock:
            graph = self._graph
            if graph is None or now - self._asked_at < IDLE_GRAPH_SECONDS:
                return
            self._graph = None
        graph.reads.saving.wait_until_saved()
        graph.reads.let_go()

    def forget(self) -> None:
        """The main session's practices, which the graph holds, were made again on its new root or work folder
        (``_is_of_its_practices``), so the graph is made again with them when next asked for; its changes not saved are
        not written, as the old folder may be going."""
        with self._lock:
            graph, self._graph = self._graph, None
            self._forgotten += 1
        if graph is not None:
            graph.reads.let_go()

    def let_go(self) -> None:
        """Let go of the checkout's sessions, such as a spec's project being removed: wait for the save a call put off,
        once the graph is made, so no write is left of a folder that is going."""
        graph = self._graph
        if graph is not None:
            graph.reads.saving.wait_until_saved()

    # Carrying over a Session's Log

    def _logs_taken_in(self) -> None:
        """Take in the change log, render stamps and last drawings a session of the checkout kept in its own work folder
        before there was one graph: the newest such log is moved as it is into ``.sessions/main`` when that keeps none,
        so every position, waiting file and edit left halfway stays as it was and the saved graph's log position stays
        a position of the log it is read with. Any other is kept where it is, and when it still waits on a hand edit or
        holds an edit left halfway, its session's chat is told its file, so nothing CDD wrote is lost."""
        folder = self.folder
        kept = self._session_logs()
        if not kept:
            return
        if not (folder / CHANGE_LOG_FILE_NAME).is_file():
            moved = max(kept, key=lambda each: (each[1] / CHANGE_LOG_FILE_NAME).stat().st_mtime)
            self._moved_in(moved[1], folder)
            kept = [each for each in kept if each is not moved]
        for session, work_folder in kept:
            log = ChangeLog(work_folder / CHANGE_LOG_FILE_NAME)
            # Read first: what waits on a file is what the log held as it was last read.
            if log.left_halfway or log.files_waiting:
                session.session_graph.log_kept(log.file)

    def _session_logs(self) -> list[tuple[Session, Path]]:
        """Each session holding the graph that keeps a change log in a work folder of its own, with that folder: read from
        the checkout's ``.sessions``, so only the sessions with one are loaded."""
        found: list[tuple[Session, Path]] = []
        checkout_sessions = self.folder.parent
        for log in sorted(checkout_sessions.glob(f"*/{CHANGE_LOG_FILE_NAME}")):
            name = log.parent.name
            if name == MAIN_SESSION_NAME or name.startswith("_"):
                continue
            session = self._sessions.named(name)
            if session is None or session.session_graph.checkout_graph is not self or Path(session.work_folder).resolve() != log.parent.resolve():
                continue
            found.append((session, log.parent))
        return found

    def _moved_in(self, work_folder: Path, folder: Path) -> None:
        """Move the change log of work_folder into folder as it is, with its render stamps and each last drawing folder
        does not hold yet."""
        folder.mkdir(parents=True, exist_ok=True)
        os.replace(work_folder / CHANGE_LOG_FILE_NAME, folder / CHANGE_LOG_FILE_NAME)
        stamps = work_folder / RENDER_STAMPS_FILE_NAME
        if stamps.is_file() and not (folder / RENDER_STAMPS_FILE_NAME).exists():
            os.replace(stamps, folder / RENDER_STAMPS_FILE_NAME)
        drawn = work_folder / LAST_DRAWN_FOLDER
        if drawn.is_dir():
            (folder / LAST_DRAWN_FOLDER).mkdir(exist_ok=True)
            for each in drawn.iterdir():
                if each.is_file() and not (folder / LAST_DRAWN_FOLDER / each.name).exists():
                    os.replace(each, folder / LAST_DRAWN_FOLDER / each.name)

    def _made_unless_forgotten(self) -> Graph | None:
        """The graph held, else one made with the main session's practices and kept; none when the graph was forgotten
        while it was made, since the practices it was made with are then nobody's, and the caller makes it again."""
        with self._lock:
            if self._graph is not None:
                return self._graph
            forgotten = self._forgotten
        practices = self.shared_practices
        made = self._graph_made(practices)
        with self._lock:
            if forgotten != self._forgotten:
                return None
            self._graph, self._made_with = made, practices
        return made
