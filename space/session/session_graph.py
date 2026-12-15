"""SessionGraph - a session's knowledge graph, the one owner of the graph file saved in its work folder; and
DocumentGraph, the one reader of a single document into a graph of its own."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterator

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, FIRST_READS, THREAD_WAITS, WAIT_REPORT_SECONDS, WaitedTurn
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.agent_tools.worker_process import WorkerStopped
from harness.chat.chat import Chat, ChatNotConnectedError, Chats
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, ChangeLog
from harness.graph.drawings_in_git import DrawingsInGit
from harness.graph.edits_taken_out import EditsTakenOutTold
from harness.graph.graph import Graph
from harness.graph.write_failures import FailedWrite, HandEdit, KeptByHand, PutBackOn, WriteFailuresLogged, WriteFailuresTold
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.graph.lines_reached import LinesReached, ReachedOn
from harness.graph.node_filter import FilterRequest
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraph, SavedPractice
from harness.guidance.guidance import PracticeGuidance
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.work_state import SESSIONS_FOLDER

# How long a session's graph is kept once nothing asks for it: a server holds every session it works in while it
# runs, and each graph held keeps its nodes in the server and a copy in its worker process.
IDLE_GRAPH_SECONDS = 30 * 60
# The turn the sessions' graphs warm their kept workers in, one session at a time: each warmed worker holds a whole graph
# in a process of its own, and several made at once as a server starts filled a nearly full disk's page file.
_WORKER_WARMS = WaitedTurn()

if TYPE_CHECKING:
    from harness.graph.whole_check import BrokenInFile
    from harness.graph.graph_rebuilt import GraphRebuilt
    from space.session.session import Session
    from space.session.practices.session_practices import SessionPractices


class DocumentGraph:
    """*DocumentGraph* reads one document at a time into a graph of its own, apart from a session's knowledge graph, with
    its own instance of each practice it was made with: a file a viewer shows, read on its own so only its own rules
    run, or a document's text a diagnosis compares across formats, written into a folder of its own. Reading a file
    takes a second or two, so a file is read again only once it changed."""

    def __init__(self, practices: list[PracticeGuidance]) -> None:
        self._graph = Graph(practices)
        self._keys = [practice.key for practice in practices]
        # The file the graph last read with its modification time, so the same file unchanged is not read again.
        self._read: tuple[Path, float] | None = None
        # The folder a document's text is written into to be read, made the first time one is.
        self._folder: Path | None = None
        self._lock = threading.Lock()

    @classmethod
    def of_practices(cls, keys: list[str]) -> DocumentGraph:
        """A document graph with a new instance of each practice whose key is in keys."""
        return cls([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in keys])

    def read(self, folder: Path, path: Path) -> SavedGraph:
        """The file at path read on its own as it is now, its nodes named from folder, with only its own rules run: no
        other file is read or linked to it."""
        with self._lock:
            self._read_now(folder, path)
            return SavedGraph.from_graph(self._graph)

    def reached_in(self, folder: Path, path: Path, last_line: int) -> list[ReachedOn]:
        """What lines 1 to last_line of the file at path open in place, read on its own as it is now, its nodes named
        from folder (*LinesReached*): each member its code calls and each class it reaches that the file itself
        declares. No other file is read, so a call into another file opens only once the session's whole graph is
        read, as a read with cross_file reads it."""
        named = Path(os.path.relpath(path, folder)).as_posix()
        with self._lock:
            self._read_now(folder, path)
            held = [node for node in self._graph.member_nodes() if node.source is not None and node.source.file == named]
            return LinesReached(held).within(named, 1, last_line)

    def _read_now(self, folder: Path, path: Path) -> None:
        """Read the file at path into the graph on its own, unless it holds the file as it is now already."""
        modified = path.stat().st_mtime if path.is_file() else -1.0
        if self._read != (path, modified):
            self._graph.load_files(str(folder), self._keys, [str(path)])
            self._read = (path, modified)

    def read_text(self, practice: PracticeGuidance, text: str, placed_at: str) -> SavedPractice:
        """What practice reads from text, a document placed at placed_at, its path from the project: written into the
        graph's own folder, read, and removed again."""
        with self._lock:
            if self._folder is None:
                self._folder = Path(tempfile.mkdtemp(prefix="cdd-document-graph-"))
            document = self._folder / placed_at
            document.parent.mkdir(parents=True, exist_ok=True)
            document.write_text(text, encoding="utf-8")
            try:
                self._graph.load_files(str(self._folder), [practice.key], [placed_at])
                self._read = None
                return SavedGraph.from_graph(self._graph).practices.get(practice.key) or SavedPractice(practice.key)
            finally:
                document.unlink()

    def stop_worker(self) -> None:
        """End the worker that holds this graph's last read, as when the session makes another document graph."""
        self._graph.build.stop_worker()

    def close(self) -> None:
        """Remove the folder documents' text was read from."""
        with self._lock:
            if self._folder is not None:
                shutil.rmtree(self._folder, ignore_errors=True)
                self._folder = None


class SessionGraph(WriteFailuresTold):
    """*SessionGraph* is a session's knowledge graph: one whole graph of every practice the session has, switched on or
    off, opened on its root, made once and kept until the root or work folder moves (``forget``), and saved in the
    session's work folder (``saved_file``), whose one owner it is. Before it is read it is made current (``current``):
    only the files changed since it was read are read again, so a file a viewer shows or a page lists is always as it is
    now. A view never builds it: a practice switched off, a stage, a format, a node filter, or the files a page lists
    only narrow it (``viewed``, the filter its views keep its nodes with). The graph's own views, the Graph app's,
    show only the practices switched on too: the session's practices switch them on (``graph.practices.switched_on_by``).
    It holds the *DocumentGraph* a viewer reads one file into on its own. Calls from several chats reach the one session
    at once; it is made under the reentrant lock its *SessionPractices* make the practices under, so a session never
    holds two. The graph is made, a saved graph restored into it, under a turn of its own (``_making``), not under that
    lock, so a call asking only for the session's practices never waits out a restore."""

    def __init__(self, session: Session, practices: SessionPractices) -> None:
        self._session = session
        self._practices = practices
        self._graph: Graph | None = None
        # Whether the graph held now was made current once (``_first_read_marked``).
        self._was_current = False
        # The turn the graph is made under, one call at a time, whose wait counts as waiting: a restore of a saved graph
        # takes seconds, and made under the practices' lock it held every call asking for the session's practices, as
        # board.overview does for each ticket's column, for the whole restore, read as running Python (#214).
        self._making = WaitedTurn()
        # How many times the graph was forgotten (``forget``), so a graph made on the old root while it was is not kept.
        self._forgotten = 0
        # When the graph was last asked for, so one nobody asks for is let go (``let_go_when_idle``).
        self._asked_at = time.monotonic()
        # The graph a viewer reads one file into on its own, and the practices it was made with.
        self._alone: tuple[list[str], DocumentGraph] | None = None
        self._alone_lock = threading.Lock()
        # The thread making the graph current as the session opened (``warm``), while it runs, and the call it answers,
        # whose last progress a call waiting for it tells its own caller.
        self._warming: threading.Thread | None = None
        self._warm_call = ToolCall()

    @property
    def graph(self) -> Graph:
        """The graph of every practice the session has (``SessionPractices.every``), opened on its root: made once, so
        switching a practice on or off never makes it again."""
        self._asked_at = time.monotonic()
        graph = self._graph
        if graph is not None:
            return graph
        with self._making:
            while True:
                with self._practices.lock:
                    if self._graph is not None:
                        return self._graph
                    forgotten = self._forgotten
                made = self._graph_made()
                with self._practices.lock:
                    if forgotten == self._forgotten:
                        self._graph, self._was_current = made, False
                        return made
                made.build.stop_worker()

    @property
    def changes(self) -> ChangeLog:
        """The change log of the session's graph: the graph's own once it is made, else the one it will open, read from
        its file, so a page that changes one choice of a session nobody has open never makes its graph."""
        graph = self._graph
        if graph is not None:
            return graph.changes
        folder = self._session.work_folder
        return ChangeLog(folder / CHANGE_LOG_FILE_NAME if folder is not None else None)

    @property
    def node_counter(self) -> Callable[[], int] | None:
        """What counts the nodes the graph holds, when it is made; none when it is not, and asking never makes it."""
        graph = self._graph
        if graph is None:
            return None
        return lambda: sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())

    def let_go_when_idle(self, now: float) -> None:
        """Let go of the graph when nothing has asked for it in ``IDLE_GRAPH_SECONDS`` by now, a ``time.monotonic``
        reading, write the changes its file does not hold yet (``PutOffSave``), and end its worker: it is saved in the
        work folder, and the next ask opens it from there again. Its practices, the session's, then hold none of it, and
        nothing settles the heap whole: its practices cut the graph's ties, so reference counting frees it at once
        (``_let_go_of``)."""
        with self._practices.lock:
            graph = self._graph
            if graph is None or now - self._asked_at < IDLE_GRAPH_SECONDS:
                return
            self._graph = None
        graph.reads.put_off.stop()
        graph.reads.saving.wait_until_saved()
        graph.build.stop_worker()
        self._let_go_of(graph)

    def _let_go_of(self, graph: Graph) -> None:
        """Have the session's practices hold nothing of graph, which it no longer holds, once no call reads or changes
        it (``GraphReads.let_go``): it keeps them for its next graph, and their readings held the one let go of whole
        (card e7b35642083b). A call that began on graph finishes on it first, and one that reaches it after stops with
        *GraphLetGo* (card ef3fb5c98c36). Letting go cuts each node's ties, so the graph is freed at once and asks no
        whole walk of the settled heap (card f1085a819f66)."""
        graph.reads.let_go()

    def let_go(self) -> None:
        """Let go of the session, such as a spec's project being removed: stop the graph, once it is made, reading the
        files calls put off reading (``PutOffReads.stop``), wait for the save a call put off (``PutOffSave``), so no read
        or write is left of a folder that is going, and end the kept workers of the graph and of the graph a viewer reads
        one file into, which otherwise ran until the collector reached the graph or the process ended: a story test's run
        kept one for each of its 53 examples' projects at once, about 2.6 GB (card 8cb4fcca706d)."""
        with self._practices.lock:
            graph = self._graph
        if graph is not None:
            graph.reads.put_off.stop()
            graph.reads.saving.wait_until_saved()
            graph.build.stop_worker()
            graph.reads.whole_check.let_go()
        with self._alone_lock:
            if self._alone is not None:
                self._alone[1].stop_worker()

    def _graph_made(self) -> Graph:
        """A graph of every practice the session has, created for it and saved in its work folder: a graph saved
        anywhere else is not the session's."""
        from space.session.session import MAIN_SESSION_NAME

        session = self._session
        graph = Graph(output.guidance for output in self._practices.every.values())
        graph.practices.switched_on_by = self._practices
        graph.practices.narrowed_by = session.filter
        graph.kept_in = session.work_folder
        graph.failures_told = self
        graph.use_patterns_of(session.context_config.root)
        graph.reads.open_names(session.work_root)
        self._start_whole_check_of(graph)
        graph.render_stamps.opened_on(DrawingsInGit(session.work_root))
        graph.render_stamps.places.opened_on(session.checkout.root, session.repo.main_clone.root, Path(SESSIONS_FOLDER) / MAIN_SESSION_NAME)
        if session.overlays:
            graph.overlays = session.overlays
        return graph

    def _start_whole_check_of(self, graph: Graph) -> None:
        """Have graph's first whole check start from the main clone's main session's (CDR 0007), so a new ticket worktree
        or a new session reads only the files that differ from it. A session working on a folder of its checkout starts
        from none: a graph of the whole checkout cannot be moved onto it."""
        from space.session.session import MAIN_SESSION_NAME

        session = self._session
        if Path(session.work_root).resolve() != Path(session.checkout.root).resolve():
            return
        main_clone = Path(session.repo.main_clone.root)
        graph.reads.whole_check.starts_from(main_clone / SESSIONS_FOLDER / MAIN_SESSION_NAME, main_clone)

    def failed(self, failure: FailedWrite) -> None:
        """Tell the chat that a format could not write a change, so it fixes the file or the code and calls graph.synch,
        which writes every change the format missed."""
        self._told(failure.said, failure.way_out)

    def hand_edit(self, edit: HandEdit) -> None:
        """Tell the chat that a file was edited by hand and was not written over, with the difference, and what to do so the
        change is written (``HandEdit.way_out``)."""
        self._told(edit.said, f"{edit.way_out}. The hand edit:\n{edit.difference}" if edit.difference else edit.way_out)

    def taken_back(self, said: str, chat: str) -> None:
        """Tell chat, whose call was cut off as the server ended, that its edit was taken back."""
        self._told(said, "Make the same call again if it is still wanted.", chat)

    def places_put_back(self, put_back: PutBackOn) -> None:
        """Tell the chat which places a person gave the cards of a drawing an edit's draw did not keep, so the person
        puts back by hand those they want."""
        self._told(put_back.said, "Tell the person: nothing is lost but the places, and nothing needs fixing. A card dragged again stays while it is under its own sub-epic's bar.")

    def kept_by_hand(self, kept: KeptByHand) -> None:
        """Tell the chat what a person changed on a drawing that the model changed too, so the person says which stands."""
        self._told(kept.said, "Ask the person which stands. For theirs, make the change in the model with a node tool; for the model's, render the drawing again with render.render.")

    def edits_taken_out(self, told: EditsTakenOutTold) -> None:
        """Tell the chat which edits files saved outside the session took out, so it makes those still wanted again."""
        self._told(told.said, told.way_out)

    def no_space(self, said: str) -> None:
        """Tell the chat that the graph's reads in the background could not write a file for lack of space, so the
        person frees space on the drive; the reads try again on their own."""
        self._told(said, "Free space on the drive; nothing needs calling again.")

    def not_utf8(self, files: list[str]) -> None:
        """Tell the chat which files the graph read with bytes that are not UTF-8, so it saves them again."""
        self._told(" ".join(files), "The graph shows a replacement character for each such byte. Save each file as UTF-8, then call graph.refresh with it.")

    def names_not_listed(self, files: list[str]) -> None:
        """Tell the chat which files' classes or specs the graph could not list, so their old names pass for no new ones."""
        self._told(f"The graph could not list what these files declare, and still shows what it last listed of them: {'; '.join(files)}", "Fix the cause; the graph lists each file again on the next call that shows it.")

    def _told(self, failure: str, context: str, chat: str = "") -> None:
        """failure sent to chat when it is given, else to the chat whose edit is being drawn after its answer, else to the
        chat the call came from, else the session's chat, as a page's failure is shown on its chat bar; the server's log
        keeps it when no chat is live."""
        call, drawn_for = CALLS_BEING_ANSWERED.current, WritesAfterAnswer.drawn_for()
        asking = drawn_for if drawn_for is not None else call.chat_id if call is not None else ""
        chat = chat or asking or self._session.checkout.assigned_chat
        try:
            if not chat:
                raise ChatNotConnectedError(chat)
            Chat.load(chat).send("failure", json.dumps({"failure": failure, "context": context}))
        except ChatNotConnectedError:
            WriteFailuresLogged().failed_said(failure, context)

    def current(self, call: ToolCall | None = None, files: list[Path] | None = None) -> GraphRebuilt | None:
        """Make the session's graph hold its working copy as it is now before it is read (``Graph.load_json``): held from
        the JSON file it was saved in, as after a restart of the cdd server, with only the files changed since it was
        read read again. When the whole graph had to be read again, write a ``graph`` line in the session log, pointing
        at the chat whose call read it, so a rebuild is never silent, and answer why. files, those a view shows, are
        read when the graph has not read them yet (``GraphReads.open_files``)."""
        return self._made_current(call, None, files)

    def current_drawing(self, practices: list[str], call: ToolCall | None = None) -> bool:
        """Make the session's graph current, as ``current`` does, for a view that draws the practices keyed practices and
        whatever of the rest of the graph they link to, such as the design canvas, which draws Stories and UX and the
        classes its steps name: while a whole read reads those practices first, the view is answered as soon as the graph
        holds them. Whether the graph holds the rest as well; when it does not, ``after_rest`` calls the view back once it
        does."""
        self._waited_for_warming()
        with self._first_read_marked():
            self._logged(call, self.graph.load_drawing(self._session.work_root, practices, call))
        return not self.graph.reads.shows_first(practices)

    def after_rest(self, then: Callable[[], None]) -> None:
        """Call then once the rest of the session's graph is read, after a view drawn while only the practices read first
        were held (``current_drawing``), on the thread that read it (``GraphReads.after_rest``)."""
        self.graph.reads.after_rest(then)

    def current_of(self, practice_key: str, files: list[Path], call: ToolCall | None = None) -> GraphRebuilt | None:
        """Load the session's graph for the objects of the practice keyed practice_key, checking only files, the files
        of the nodes asked for, when it is not loaded yet (``GraphReads.current``); a graph already loaded reads none."""
        return self._made_current(call, [practice_key], files)

    def warm(self, call: ToolCall | None = None) -> None:
        """Start making the session's graph current (``current``) on a thread of its own, as a chat opens the session,
        so the whole read a first view would wait for is under way before any view asks. The read takes the graph's
        reads lock as any read does, and a ``current`` asked for while it runs waits for it, then reads only what
        changed since; a warm asked for while one runs starts nothing. call is the call that opened the session: a
        chat's call builds in a worker process, so the server keeps answering every other chat."""
        with self._practices.lock:
            if self._warming is not None and self._warming.is_alive():
                return
            self._warm_call = ToolCall(call.arguments, call.project, call.request) if call is not None else ToolCall()
            self._warming = threading.Thread(target=self._warmed, args=(call,), name=f"warm-graph-{self._session.name}", daemon=True)
            self._warming.start()

    def _warmed(self, call: ToolCall | None) -> None:
        """Make the graph current on the warm thread; a failure no call is waiting to hear is written to the session's
        error log, then raised. A chat's call is answered on this thread as a call of its own, which no one listens to
        any more, so the read builds in a worker and the changes it makes are written to the graph's file once they stop
        (#157): a restart that comes later then loads them instead of reading the same files again. It is a run in the
        background (``BACKGROUND_RUNS``): a saved graph it restores gives way to the calls beside it, and the slow-call
        watch names it (#207). The open sessions' warm reads take turns (``BACKGROUND_RUNS.one_at_a_time``), so one
        session's saved graph is restored at a time, never every one at once as the server starts (#211). Once the graph
        is current, the graph's kept worker is warmed (``_worker_warmed``) on a thread of its own, while the warm read
        holds the names the files of code give (``GraphReads.list_every_name``), which the first search waited for, and
        places the practices' explorer trees (``GraphPractices.place_each_tree``) within its turn, giving way as it
        goes, and the warm read ends once both are done. The first call that read a tree, such as graph.return_nodes,
        placed every tree on its own thread, about 8 s of Python on this repository that every other call waited behind
        (#216); placed before the worker was warmed, they added their 6 s to the warm's 27-29 s, though the worker's
        warm mostly waits on the worker process (card b14fc4051d25). The graph takes each of the worker's answers holding
        the trees' lock (``GraphPractices.take``), so no tree is placed from nodes half changed. Then every file changed
        since the graph was saved is read, in the background, and the graph saved again (``_caught_up``)."""
        with BACKGROUND_RUNS.running(f"warm-graph-{self._session.name}, making the {self._session.name} session's graph current"), self._first_read_marked():
            with BACKGROUND_RUNS.one_at_a_time():
                self._warmed_here(call)
                worker = threading.Thread(target=self._worker_warmed, args=(call,), name=f"warm-worker-{self._session.name}", daemon=True)
                worker.start()
                self.graph.reads.list_every_name()
                self.graph.practices.place_each_tree()
            with THREAD_WAITS.waiting():
                worker.join()
            self._caught_up(call)

    def _caught_up(self, call: ToolCall | None) -> None:
        """Have the graph read every file changed since it was saved, after the warm and in the background, a batch at a
        time and giving way to every call, then save it (``GraphReads.catch_up``), as the call that opened the session
        would: a graph held as saved was otherwise made current only for the practice each view names, and saved only as
        the server's process ended, which a swap cut short, so each restart, and every check after it, read again the
        same files and more (card 01e03b756548). A failure no call is waiting to hear is written to the session's error
        log, then raised."""
        try:
            with CALLS_BEING_ANSWERED.answering(self._warm_call):
                self.graph.reads.catch_up()
        except Exception as failure:
            self._session.log.by(call.request.chat if call is not None else None).failure(failure, tool="session graph catch-up")
            raise

    def _worker_warmed(self, call: ToolCall | None) -> None:
        """Warm the graph's kept worker (``GraphReads.warm_worker``), in the worker process, so the first check after a
        start costs what a later one does (card 2f5349326f11): only while a live chat has the session open
        (``_open_in_a_live_chat``), asked once its turn comes, and one session's worker at a time (``_WORKER_WARMS``),
        since each holds a whole graph in a process of its own. A session no live chat has open warms its worker when a
        chat opens it, which warms the graph again. A failure no call is waiting to hear is written to the session's
        error log, then raised; a warm the server's stop cut off (*WorkerStopped*) is the server ending, not a failure,
        so it is written as a graph line, since an error line on every restart teaches everyone to ignore that log."""
        with BACKGROUND_RUNS.running(f"warm-worker-{self._session.name}, warming the {self._session.name} session graph's kept worker"), _WORKER_WARMS:
            if not self._open_in_a_live_chat:
                return
            log = self._session.log.by(call.request.chat if call is not None else None)
            try:
                self.graph.reads.warm_worker()
            except WorkerStopped:
                log.graph_event("kept worker's warm cut off: the cdd server is stopping")
            except Exception as failure:
                log.failure(failure, tool="session graph worker warm")
                raise

    @property
    def _open_in_a_live_chat(self) -> bool:
        """Whether a live chat (``Chats.list``, one that checked in lately) working in the session's checkout, or a
        folder inside it, has the session open (``OpenSessions.name_for``)."""
        sessions = self._session.sessions
        root = Path(sessions.root).resolve()
        for chat in Chats.load().list():
            folder = Path(chat.folder).resolve() if chat.folder else None
            if folder is not None and (folder == root or root in folder.parents) and sessions.opened.name_for(chat.id) == self._session.name:
                return True
        return False

    def _warmed_here(self, call: ToolCall | None) -> None:
        """Open the graph by names and make it current on this thread, within the warm's call, as a chat's call."""
        try:
            with CALLS_BEING_ANSWERED.answering(self._warm_call):
                self._made_current(call, None)
        except Exception as failure:
            self._session.log.by(call.request.chat if call is not None else None).failure(failure, tool="session graph warm")
            raise

    def _waited_for_warming(self) -> None:
        """Wait for the warm read running on its own thread, unless this is that thread, this thread holds the Change Log's
        turn (``_takes_the_log_turn``), or the graph already holds the whole working copy as saved: a view then answers from it at once, as ``GraphReads.current`` reads a graph as
        last held while another call changes it, and the warm read's changed files reach the next read. While it waits,
        it tells its own caller every few seconds what the warm read last said it is doing, so a client waiting minutes
        for a whole read begun as the server started hears progress and does not give up on the call. A warm read still
        waiting its turn behind another session's is not waited for: the call makes the graph current itself, at once
        (#211). Nor is a warm read whose whole read reads some practices first (``GraphReads.reads_some_first``): the
        warm goes on, warming the worker and catching up, until the rest is read, while a view of the practices read
        first is answered as soon as the graph holds them, so the call waits on the graph's reads instead."""
        warming = self._warming
        reads = self.graph.reads
        if warming is None or warming is threading.current_thread() or reads.holds_whole_read or self._takes_the_log_turn:
            return
        with THREAD_WAITS.waiting():
            BACKGROUND_RUNS.joined(warming, lambda: report_progress(self._warm_waited_for), WAIT_REPORT_SECONDS,
                                   needed=lambda: not reads.reads_some_first)

    @property
    def _takes_the_log_turn(self) -> bool:
        """Whether this thread holds the Change Log's turn (``ChangeLog.taking_turns``), as an edit does from keeping
        its change to writing it in every format: the warm read's replay of the log takes that turn for each change it
        makes, so waiting for the warm read while holding it waits for ever, every other call waiting behind both (card
        f9404bdee491). Such a call makes the graph current itself instead, waiting only for the graph's reads, which the
        warm read lets go of before it replays."""
        return self.graph.changes.holds_turn

    @property
    def _warm_waited_for(self) -> str:
        """What a call waiting for the warm read tells its caller: what that read last said it is doing."""
        doing = self._warm_call.last_progress
        return f"Waiting for the session's graph read begun as it opened{': ' + doing if doing else ''}"

    def _made_current(self, call: ToolCall | None, practices: list[str] | None, files: list[Path] | None = None) -> GraphRebuilt | None:
        self._waited_for_warming()
        with self._first_read_marked():
            return self._logged(call, self.graph.load_json(self._session.work_root, call, practices, files))

    @contextmanager
    def _first_read_marked(self) -> Iterator[None]:
        """Mark what is done inside as a first read (``FIRST_READS``) when the graph held now was never made current: the
        server watch then tells no call as slow for having waited for it."""
        if self._graph is not None and self._was_current:
            yield
            return
        forgotten = self._forgotten
        with FIRST_READS.reading():
            yield
        with self._practices.lock:
            # One forgotten meanwhile was made current for nothing: the graph made in its place never was.
            self._was_current = self._was_current or forgotten == self._forgotten

    def _logged(self, call: ToolCall | None, rebuilt: GraphRebuilt | None) -> GraphRebuilt | None:
        """rebuilt, written to the session log as a ``graph`` line pointing at call's chat when the whole graph was read."""
        if rebuilt is not None:
            self._session.log.by(call.request.chat if call is not None else None).graph_rebuilt(rebuilt)
        return rebuilt

    def changed_in_place(self, files: list[Path], change: Callable[[], bool], practices: list[str]) -> bool:
        """Make change on the session's graph in place of reading again files, which the call has just written, as a
        story map move moves the nodes it read from them (``GraphReads.changed_in_place``), change an edit of the nodes of
        practices, keyed; whether change was made. Each file stays placed at the fidelity it was, since change moves what
        the files hold, not the files."""
        return self.graph.reads.changed_in_place(files, change, practices)

    def read_again(self, files: list[Path]) -> None:
        """Read again exactly files, which the call has just written, into the session's graph (``Graph.refresh``),
        waiting while another call changes the graph. *current* reads the graph as last held while another call changes
        it, such as the Story UI's read every two seconds or the check after an edit, so a call that reads back what
        it wrote reads these first, or it is answered the files as they were before it wrote them. No rule runs on
        them: the call that wrote them shows no violations, and a validate runs the rules when a person asks."""
        self.graph.reads.refresh([str(file) for file in files], apart=False, checks=False)

    def viewed(self, listed: list[str], node_filter: FilterRequest | None = None) -> FilterRequest | None:
        """The filter a view of the session's graph keeps its nodes with, the one way a view narrows the graph: the node
        filter's choices, kept to the practices switched on for the session (of those the node filter chooses, when it
        chooses any), to the files listed, each named from the project, which the filter names as the graph names its
        files, from its folder, a file above it with ``..``, to the format groups the session's guidance selection
        chose, so a view shows only what those formats hold (*Filter* ``formats``), and to the session's areas when it
        holds any (*Filter* ``areas``). None when the view keeps no node: no
        file is listed, or no practice it would show is switched on."""
        practices = self._shown_practices(node_filter or {})
        if not listed or not practices:
            return None
        folder = self.graph.folder
        paths = [Path(os.path.relpath(named, folder)).as_posix() for named in self._session.paths.paths_named(listed)]
        chosen = {key: value for key, value in (node_filter or {}).items() if key not in ("practice", "practices", "path", "paths", "formats")}
        formats = [group.label for group in self._session.guidance.formats if group.is_chosen]
        return self.graph.practices.narrowed({**chosen, "practices": practices, "paths": paths, "formats": formats})

    def _shown_practices(self, node_filter: FilterRequest) -> list[str]:
        """The practices a view shows: those the graph's views show, the ones switched on (``graph.practices.shown``),
        kept to those node_filter chooses when it chooses any."""
        chosen = list(node_filter.get("practices") or ([node_filter["practice"]] if node_filter.get("practice") else []))
        return [key for key in self.graph.practices.shown if not chosen or key in chosen]

    def overlay(self, overlays: list[str]) -> None:
        """Lay overlays on the graph at once when it has been made; a graph made later reads them from the session."""
        with self._practices.lock:
            if self._graph is not None:
                self._graph.overlays = list(overlays)

    def forget(self) -> None:
        """The graph was made on the session's old root or in its old work folder, so it is made again when next asked
        for; its practices hold none of it once it is let go of (``_let_go_of``). The files a catch-up put off are not read into it: the one under way is read on it,
        then the catch-up ends (``PutOffReads.stop``), since a catch-up that went on read a graph its practices had let
        go of (card ef3fb5c98c36). Its changes not saved are not written either, as the old work folder may be going."""
        with self._practices.lock:
            graph, self._graph = self._graph, None
            self._forgotten += 1
        if graph is None:
            return
        graph.reads.put_off.stop()
        graph.build.stop_worker()
        self._let_go_of(graph)

    @property
    def saved_file(self) -> Path:
        """The graph file saved in the session's work folder."""
        return Path(self._session.work_folder) / GRAPH_FILE_NAME

    @property
    def alone(self) -> DocumentGraph:
        """The graph a viewer reads one file into on its own, with its own instance of each practice the session works
        on, made again when that set changes."""
        working = sorted(self._practices.working)
        with self._alone_lock:
            if self._alone is None or self._alone[0] != working:
                if self._alone is not None:
                    self._alone[1].stop_worker()
                self._alone = (working, DocumentGraph.of_practices(working))
            return self._alone[1]

    def broken_over_all(self, file: Path) -> BrokenInFile:
        """What every rule, run over the working copy, finds broken in file as it is now: what the rules that link files and
        practices find for a file a viewer shows. Read by the whole check beside the session's graph, which has run no rule
        on the files it opened by names (*WholeCheck*)."""
        self.current()
        return self.graph.reads.broken_in(file)
