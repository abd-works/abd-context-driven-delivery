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
from harness.chat.chat import Chat, ChatNotConnectedError
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, ChangeLog
from harness.graph.drawings_in_git import DrawingsInGit
from harness.graph.edits_taken_out import EditsTakenOutTold
from harness.graph.graph import Graph, Node
from harness.graph.write_failures import FailedWrite, HandEdit, KeptByHand, PutBackOn, WriteFailuresLogged, WriteFailuresTold
from harness.graph.writes_after_answer import WritesAfterAnswer
from harness.graph.lines_reached import LinesReached, ReachedOn
from harness.graph.node_filter import FilterRequest
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraph, SavedPractice
from harness.graph.violation import UNKNOWN_LOCATION
from harness.guidance.guidance import PracticeGuidance
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.process.background_worker import WorkerJob
from space.session.practices.files_filter import ALL_FILES
from space.session.validation.violation_identity import ViolationIdentity
from space.work_state import SESSIONS_FOLDER

# How long a session's graph is kept once nothing asks for it: a server holds every session it works in while it
# runs, and each graph held keeps its nodes in the server.
IDLE_GRAPH_SECONDS = 30 * 60

if TYPE_CHECKING:
    from harness.graph.violation import Violation
    from harness.graph.whole_check import BrokenInFile
    from harness.graph.graph_rebuilt import GraphRebuilt
    from space.session.checkout_graph import CheckoutGraph
    from space.session.session import Session
    from harness.guidance.practices import Practices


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
        # What each file's own read found broken, as it was last read, kept after the graph reads another file.
        self._found: dict[Path, list[Violation]] = {}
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
            saved = SavedGraph.from_graph(self._graph)
            self._found[path.resolve()] = [violation for violation in saved.violations() if violation.location and (folder / violation.location).resolve() == path.resolve()]
            return saved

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

    def files_found(self, practice: str) -> dict[Path, list[Violation]]:
        """Each file read so far that is still there, by its whole path, with what its own read found on the nodes of
        practice, by its key, as it was last read: none for a file whose read found nothing. A file deleted or renamed
        since is no longer kept."""
        with self._lock:
            for gone in [path for path in self._found if not path.is_file()]:
                del self._found[gone]
            return {path: [violation for violation in found if violation.practice == practice] for path, found in self._found.items()}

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

    def close(self) -> None:
        """Remove the folder documents' text was read from."""
        with self._lock:
            if self._folder is not None:
                shutil.rmtree(self._folder, ignore_errors=True)
                self._folder = None


class SessionGraph(WriteFailuresTold):
    """*SessionGraph* is a session's knowledge graph. A session working on the whole checkout holds its checkout's one
    graph (*CheckoutGraph*, ``checkout_graph``) and makes none of its own; a session working in a folder of its own
    (``workpath``) makes one whole graph of every practice it has, switched on or off, opened on its root, made once and
    kept until the root or work folder moves (``forget``), and saved in its work folder (``saved_file``), until that
    folder is a filter on the checkout's graph too (CDR 0007 of harness/graph). Before it is read it is made current (``current``):
    only the files changed since it was read are read again, so a file a viewer shows or a page lists is always as it is
    now. A view never builds it: a practice switched off, a stage, a format, a node filter, or the files a page lists
    only narrow it (``viewed``, the filter its views keep its nodes with). The graph's own views, the Graph app's,
    show only the practices switched on too: the session's practices switch them on (``graph.practices.switched_on_by``).
    It holds the *DocumentGraph* a viewer reads one file into on its own. Calls from several chats reach the one session
    at once; it is made under the reentrant lock its *Practices* make the practices under, so a session never
    holds two. The graph is made, a saved graph restored into it, under a turn of its own (``_making``), not under that
    lock, so a call asking only for the session's practices never waits out a restore."""

    def __init__(self, session: Session, practices: Practices) -> None:
        self._session = session
        self._practices = practices
        self._graph: Graph | None = None
        # Whether the graph held now was made current once (``_first_read_marked``).
        self._was_current = False
        # The turn the graph is made under, one call at a time, whose wait counts as waiting: a restore of a saved graph
        # takes seconds, and made under the practices' lock it held every call asking for the session's practices, as
        # board.overview does for each ticket's column, for the whole restore, read as running Python (#214).
        self._making = WaitedTurn()
        # The graph this thread is making, given to it when what the making does asks for the graph again, as a hand edit
        # a restore finds loads its node through the session: waiting for the turn it held, it waited for ever (card
        # bdf717056bba).
        self._being_made = threading.local()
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
        # The thread that waits for the read of every file and its rules, begun as Rules was turned on, to tell the pages.
        self.rules_counting: WorkerJob | None = None
        self._warm_call = ToolCall()
        # The checkout's one graph this session holds, with the checkout it was found for (``checkout_graph``).
        self._checkout_graph_held: tuple[Path, CheckoutGraph | None] | None = None

    @property
    def checkout_graph(self) -> CheckoutGraph | None:
        """The checkout's one graph, which this session holds when it works on the whole checkout: that of the sessions
        that loaded it when they serve its checkout, else of those the process serves for its checkout, such as its own
        worktree's; none for a session working in a folder of its own."""
        session = self._session
        root = session.work_root
        held = self._checkout_graph_held
        if held is not None and held[0] == root:
            return held[1]
        found = self._checkout_graph_of(root)
        self._checkout_graph_held = (root, found)
        return found

    @property
    def _checkout_graph_asked(self) -> CheckoutGraph | None:
        """The checkout's one graph once this session has asked for it, never finding it: a count, a sweep and a let go
        read the session's record no more, which may be gone or half written by then."""
        held = self._checkout_graph_held
        return held[1] if held is not None else None

    def _checkout_graph_of(self, root: Path) -> CheckoutGraph | None:
        """The one graph of the checkout whose top is root, when the session works there; none when root is a folder
        of its own. Found once for each root the session works on, since every practice asked for asks it: a move to
        another root or work folder forgets it (``forget``)."""
        session = self._session
        checkout = session.paths.resolved(Path(session.checkout.root))
        if checkout != root:
            return None
        sessions = session.sessions
        if session.paths.resolved(Path(sessions.root)) != checkout:
            from space.session.sessions import SERVED_SESSIONS

            sessions = SERVED_SESSIONS.of_project(checkout)
        return sessions.graph

    @property
    def made(self) -> Graph | None:
        """The graph once it is made, never making it: what a count that must not wait for a graph reads."""
        checkout_graph = self._checkout_graph_asked
        return checkout_graph.made if checkout_graph is not None else self._graph

    @property
    def graph(self) -> Graph:
        """The graph of every practice the session has (``Practices.every``), opened on its root: made once, so
        switching a practice on or off never makes it again: the checkout's one graph for a session working on the whole
        checkout."""
        checkout_graph = self.checkout_graph
        if checkout_graph is not None:
            return checkout_graph.asked_by(self._session)
        self._asked_at = time.monotonic()
        graph = self._graph if self._graph is not None else getattr(self._being_made, "graph", None)
        if graph is not None:
            return graph
        with self._making:
            made = None
            while made is None:
                made = self._made_unless_forgotten()
            return made

    @property
    def changes(self) -> ChangeLog:
        """The change log of the session's graph: the graph's own once it is made, else the one it will open, read from
        its file, so a page that changes one choice of a session nobody has open never makes its graph."""
        checkout_graph = self.checkout_graph
        if checkout_graph is not None:
            return checkout_graph.changes
        graph = self._graph
        if graph is not None:
            return graph.changes
        folder = self._session.work_folder
        return ChangeLog(folder / CHANGE_LOG_FILE_NAME if folder is not None else None)

    @property
    def node_counter(self) -> Callable[[], int] | None:
        """What counts the nodes the graph holds, when it is made; none when it is not, and asking never makes it."""
        graph = self.made
        if graph is None:
            return None
        return lambda: sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())

    def let_go_when_idle(self, now: float) -> None:
        """Let go of the graph when nothing has asked for it in ``IDLE_GRAPH_SECONDS`` by now, a ``time.monotonic``
        reading, and write the changes its file does not hold yet (``PutOffSave``): it is saved in the
        work folder, and the next ask opens it from there again. Its practices, the session's, then hold none of it, and
        nothing settles the heap whole: its practices cut the graph's ties, so reference counting frees it at once
        (``_let_go_of``). The checkout's one graph is let go by its own sweep, once no session asks for it."""
        checkout_graph = self._checkout_graph_asked
        if checkout_graph is not None:
            checkout_graph.let_go_when_idle(now)
            return
        with self._practices.lock:
            graph = self._graph
            if graph is None or now - self._asked_at < IDLE_GRAPH_SECONDS:
                return
            self._graph = None
        graph.reads.saving.wait_until_saved()
        self._let_go_of(graph)

    def _let_go_of(self, graph: Graph) -> None:
        """Have the session's practices hold nothing of graph, which it no longer holds, once no call reads or changes
        it (``GraphReads.let_go``): it keeps them for its next graph, and their readings held the one let go of whole
        (card e7b35642083b). A call that began on graph finishes on it first, and one that reaches it after stops with
        *GraphLetGo* (card ef3fb5c98c36). Letting go cuts each node's ties, so the graph is freed at once and asks no
        whole walk of the settled heap (card f1085a819f66)."""
        graph.reads.let_go()

    def let_go(self) -> None:
        """Let go of the session, such as a spec's project being removed: wait for the save a call put off, once the
        graph is made (``PutOffSave``), so no write is left of a folder that is going."""
        checkout_graph = self._checkout_graph_asked
        if checkout_graph is not None:
            checkout_graph.let_go()
        with self._practices.lock:
            graph = self._graph
        if graph is not None:
            graph.reads.saving.wait_until_saved()

    def _graph_made(self) -> Graph:
        """A graph of every practice the session has, created for it and saved in its work folder: a graph saved
        anywhere else is not the session's."""
        from space.session.session import MAIN_SESSION_NAME

        session = self._session
        graph = Graph(output.guidance for output in self._practices.every)
        graph.practices.switched_on_by = self._practices
        graph.practices.narrowed_by = session.filter
        graph.kept_in = session.work_folder
        graph.saved_in = self._saved_in
        graph.failures_told = self
        graph.moves_told = self
        graph.use_patterns_of(session.context_config.root)
        # Laid before the graph opens, so it opens with them: laid after, they let go of the manifest of the files the
        # graph read by names, and a graph opened by names with no manifest takes every file for read, so no filter read
        # one and graph.return_nodes answered [] for every class (card a4f1ebb9cc14).
        graph.overlays = session.overlays
        # git lists the drawings while the saved graph is restored, for their stamps once it is.
        in_git = DrawingsInGit(session.work_root)
        in_git.start()
        self._being_made.graph = graph
        try:
            graph.reads.open_names(session.work_root)
        finally:
            self._being_made.graph = None
        graph.render_stamps.opened_on(in_git)
        graph.render_stamps.places.opened_on(session.checkout.root, session.repo.main_clone.root, Path(SESSIONS_FOLDER) / MAIN_SESSION_NAME)
        return graph

    def moved(self, practice: str, moved_to: Callable[[str], str]) -> None:
        """A node of practice was renamed or moved (*MovesTold*): each `Story:` link of the session's idea file, which
        names a story the ticket covers by its path, is led to the path moved_to gives it, in the same edit."""
        if practice == "stories":
            self._session.idea_file.follow_story_links(moved_to)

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
        """Tell the chat what a drawing holds that its model no longer does, so the chat draws it again from the model: a
        drawing is generated, so the model stands, and a line left on it is most often an earlier render's."""
        self._told(kept.said, "The drawing is generated from its model, so the model stands: render the drawing again with render.render, without asking the person. Only when the person says they drew that line themselves, make the change in the model with a node tool instead.")

    def edits_taken_out(self, told: EditsTakenOutTold) -> None:
        """Tell the chat which edits files saved outside the session took out, so it makes those still wanted again."""
        self._told(told.said, told.way_out)

    def not_utf8(self, files: list[str]) -> None:
        """Tell the chat which files the graph read with bytes that are not UTF-8, so it saves them again."""
        self._told(" ".join(files), "The graph shows a replacement character for each such byte. Save each file as UTF-8, then call graph.refresh with it.")

    def names_not_listed(self, files: list[str]) -> None:
        """Tell the chat which files' classes or specs the graph could not list, so their old names pass for no new ones."""
        self._told(f"The graph could not list what these files declare, and still shows what it last listed of them: {'; '.join(files)}", "Fix the cause; the graph lists each file again on the next call that shows it.")

    def log_kept(self, kept: Path) -> None:
        """Tell the chat that the change log kept in this session's work folder before its checkout had one graph still
        waits on a hand edit or holds an edit left halfway, so it is kept where it is, and its edits are not written."""
        self._told(f"The change log {kept} was kept by this session before its checkout had one graph, and still waits on a hand edit or an edit left halfway; the checkout's graph keeps its log in .sessions/main.", "Nothing is lost: the log stays where it is. Make the edits it waits on again with the node tools, then remove the file.")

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

    def current_of(self, practice_key: str, files: list[Path], call: ToolCall | None = None, linked: bool = True) -> GraphRebuilt | None:
        """Load the session's graph for the objects of the practice keyed practice_key, checking only files, the files
        of the nodes asked for, when it is not loaded yet (``GraphReads.current``); a graph already loaded reads none.
        Not linked, for a call that only shows the practice's nodes, the links the practice owes are left to be made."""
        return self._made_current(call, [practice_key], files, linked)

    def count_rules_over_every_file(self) -> None:
        """Give the background worker the read of every file the graph has not read and the running of every rule not yet
        run (``EveryFileRead``), as turning Rules on asks: work long by nature, which reuses the nodes the graph holds and
        takes its reads one file at a time, so no call waits on it. While it runs the counts show as not yet counted
        (``is_counting``); once it ended, what its rules found is written into the graph's file and the guidance
        selection's version is raised, so each page reads the counts again and draws nothing else anew. A graph opened by
        names has run no rule, so its counts stay zero until this has run once (the person, 2026-12-17: "Yes, run it
        once"); its results are saved with the graph, and a later start reads only the files changed since. Asked again
        while it runs, it starts nothing."""
        with self._practices.lock:
            if self.is_counting:
                return
            graph = self.graph
            self.rules_counting = graph.reads.every_file_read.start(then=lambda: self._counts_told(graph))
        self._session.guidance_version.changed()

    @property
    def is_counting(self) -> bool:
        """Whether the rules are being counted over every file now (``count_rules_over_every_file``)."""
        return self.rules_counting is not None and self.rules_counting.is_alive()

    def _counts_told(self, graph: Graph) -> None:
        """Write what the rules found into the graph's file, then raise the guidance selection's version. The save is
        otherwise put off until the process ends (*PutOffSave*), so a server stopped or let go of before then lost
        minutes of checking, and the next opened a graph with no count and read every file again (card f2646756f570). A
        graph let go of meanwhile writes nothing."""
        graph.reads.saving.wait_until_saved()
        self._session.guidance_version.changed()

    def _counts_kept_current(self) -> None:
        """With Rules on, check in the background the files changed since the graph's saved check, as the session's
        graph opens from it (*WholeCheck.saved_check_held*), so its counts are right with no one turning Rules on again
        (card f2646756f570); the files the check judged as they are now are not read again."""
        if self._session.rules.are_counted and self.graph.reads.whole_check.saved_check_held:
            self.count_rules_over_every_file()

    def warm(self, call: ToolCall | None = None) -> None:
        """Start making the session's graph current (``current``) on a thread of its own, as a chat opens the session,
        so the whole read a first view would wait for is under way before any view asks. The read takes the graph's
        reads lock as any read does, and a ``current`` asked for while it runs waits for it, then reads only what
        changed since; a warm asked for while one runs starts nothing. call is the call that opened the session."""
        with self._practices.lock:
            if self._warming is not None and self._warming.is_alive():
                return
            self._warm_call = ToolCall(call.arguments, call.project, call.request) if call is not None else ToolCall()
            self._warming = threading.Thread(target=self._warmed, args=(call,), name=f"warm-graph-{self._session.name}", daemon=True)
            self._warming.start()

    def _warmed(self, call: ToolCall | None) -> None:
        """Make the graph current on the warm thread; a failure no call is waiting to hear is written to the session's
        error log, then raised. It is a run in the background (``BACKGROUND_RUNS``), which the server watch names
        (#207), and the open sessions' warm reads take turns (``BACKGROUND_RUNS.one_at_a_time``), so one session's graph
        is opened at a time, never every one at once as the server starts (#211). It makes the graph current and
        nothing more, since every call made current waits for it: the names of every file of code (``list_every_name``)
        are listed by the first search by name, and a practice's tree is placed by the first call that reads a place in
        it (``GraphPractices.place_trees``). Both done here held each call waiting for the warm read about 4.3 s longer
        on this repository, a graph.batch among them (card bdf717056bba, E)."""
        with BACKGROUND_RUNS.running(f"warm-graph-{self._session.name}, making the {self._session.name} session's graph current"), self._first_read_marked():
            with BACKGROUND_RUNS.one_at_a_time():
                self._warmed_here(call)
            self._counts_kept_current()

    def _warmed_here(self, call: ToolCall | None) -> None:
        """Open the graph by names and make it current on this thread, within the warm's call, as a chat's call, restoring
        no practice from its saved file: each is restored on the thread of the call that first names it (card
        bdf717056bba)."""
        try:
            with CALLS_BEING_ANSWERED.answering(self._warm_call):
                self._made_current(call, [], linked=False)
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
        (#211)."""
        warming = self._warming
        reads = self.graph.reads
        if warming is None or warming is threading.current_thread() or reads.holds_whole_read or self._takes_the_log_turn:
            return
        with THREAD_WAITS.waiting():
            BACKGROUND_RUNS.joined(warming, lambda: report_progress(self._warm_waited_for), WAIT_REPORT_SECONDS)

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

    def _made_current(self, call: ToolCall | None, practices: list[str] | None, files: list[Path] | None = None, linked: bool = True) -> GraphRebuilt | None:
        self._waited_for_warming()
        with self._first_read_marked():
            rebuilt = self.graph.load_json(self._session.work_root, call, practices, files, linked)
            checkout_graph = self._checkout_graph_asked
            # The checkout's graph is opened as it is made, before this read: why it dropped its save is answered once.
            return self._logged(call, rebuilt or (checkout_graph.dropped_once() if checkout_graph is not None else None))

    @contextmanager
    def _first_read_marked(self) -> Iterator[None]:
        """Mark what is done inside as a first read (``FIRST_READS``) when the graph held now was never made current: the
        server watch then tells no call as slow for having waited for it."""
        if self.made is not None and self._was_current:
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

    def changed_in_place(self, files: list[Path], change: Callable[[], bool]) -> bool:
        """Make change on the session's graph in place of reading again files, which the call has just written, as a
        story map move moves the nodes it read from them (``GraphReads.changed_in_place``); whether change was made. Each file stays placed at the fidelity it was, since change moves what
        the files hold, not the files."""
        return self.graph.reads.changed_in_place(files, change)

    def read_again(self, files: list[Path]) -> None:
        """Read again exactly files, which the call has just written, into the session's graph (``Graph.refresh``),
        waiting while another call changes the graph. *current* reads the graph as last held while another call changes
        it, such as the Story UI's read every two seconds or the check after an edit, so a call that reads back what
        it wrote reads these first, or it is answered the files as they were before it wrote them. No rule runs on
        them: the call that wrote them shows no violations, and a validate runs the rules when a person asks."""
        self.graph.reads.refresh([str(file) for file in files], checks=False)

    def viewed(self, listed: list[str], node_filter: FilterRequest | None = None, *, every_type: bool = False) -> FilterRequest | None:
        """The filter a view of the session's graph keeps its nodes with, the one way a view narrows the graph: the node
        filter's choices, kept to the practices switched on for the session (of those the node filter chooses, when it
        chooses any), to the files listed, each named from the project, which the filter names as the graph names its
        files, from its folder, a file above it with ``..``, to the node types and the format groups the session's
        guidance selection shows (``node_types_shown``, ``Formats.shown``), of every type for a view that follows a node
        already chosen (every_type), and to the session's areas when it holds any (*Filter* ``areas``). None when the view keeps no node: no
        file is listed, or no practice it would show is switched on."""
        practices = self._shown_practices(node_filter or {})
        graph = self.graph
        if not listed or not practices:
            return None
        folder = graph.folder
        paths = self._session.paths.named_from(folder, listed)
        chosen = {key: value for key, value in (node_filter or {}).items() if key not in ("practice", "practices", "path", "paths", "formats")}
        files_filter = self._session.files_filter
        is_narrowed = files_filter.value != ALL_FILES
        # The stages narrow the node types whatever files show: All files widens the files and formats alone.
        types = [] if every_type else files_filter.node_types_shown
        wanted = chosen.pop("types", None) or ([chosen.pop("type")] if chosen.get("type") else [])
        if types and wanted:
            types = [node_type for node_type in types if node_type in wanted]
            if not types:
                return None
        areas = chosen.get("areas") or self._session.filter.shown_areas
        left_out = self._overlays_left_out
        return {**chosen, "practices": practices, "paths": paths, "types": types or wanted, "formats": self._session.formats.shown if is_narrowed else [], **({"areas": areas} if areas else {}), **({"overlays_left_out": left_out} if left_out else {})}

    @property
    def _overlays_left_out(self) -> list[str]:
        """The pattern overlays laid on the graph that this session did not choose, by name: the checkout's one graph keeps
        an overlay laid while it lives, so as not to read the working copy again when a session takes it off (card
        9b39e3b56078), and a view of this session leaves out the node types and rules only they add."""
        chosen = {Path(overlay).name for overlay in self._session.overlays}
        return [name for name in dict.fromkeys(Path(overlay).name for overlay in self.graph.overlays) if name not in chosen]

    def viewed_whole(self) -> FilterRequest | None:
        """The filter a read of the session's trees keeps its nodes with: every node of the practices switched on, in the
        folder the session works in and in its areas, but what only an overlay it did not choose adds; never narrowed by
        the guidance selection's stages, formats or files shown, which a page keeps the trees it holds to by each entry's
        files and format groups (``ExplorerEntry.files``), so a press of the panel reads nothing (card 9b39e3b56078).
        None when no practice is switched on."""
        practices = self._shown_practices({})
        if not practices:
            return None
        folder = self.graph.folder
        work = Path(os.path.relpath(self._session.work_root, folder)).as_posix() if folder else "."
        areas = self._session.filter.shown_areas
        left_out = self._overlays_left_out
        return {"practices": practices, **({"paths": [work]} if work != "." else {}), **({"areas": areas} if areas else {}), **({"overlays_left_out": left_out} if left_out else {})}

    def _shown_practices(self, node_filter: FilterRequest) -> list[str]:
        """The practices a view shows: those of the graph this session switches on, never those of the session a call
        happens to answer for, kept to those node_filter chooses when it chooses any."""
        chosen = list(node_filter.get("practices") or ([node_filter["practice"]] if node_filter.get("practice") else []))
        working = self._practices.working
        return [key for key in self.graph.practices.held if key in working and (not chosen or key in chosen)]

    def overlay(self, overlays: list[str]) -> None:
        """Lay overlays on the graph at once when it has been made; a graph made later reads them from the session. The
        checkout's one graph lays those of every session holding it."""
        checkout_graph = self.checkout_graph
        if checkout_graph is not None:
            checkout_graph.overlay()
            return
        with self._practices.lock:
            if self._graph is not None:
                self._graph.overlays = list(overlays)

    def lay(self, overlays: list[str]) -> None:
        """Lay overlays on the graph beside those laid already, making it when it is not made yet, without the session
        choosing them: a later choice of the session's overlays keeps them laid, as the checkout's one graph keeps every
        overlay laid on it while it lives."""
        graph = self.graph
        checkout_graph = self.checkout_graph
        if checkout_graph is not None:
            checkout_graph.lay(overlays)
            return
        with self._practices.lock:
            graph.lay_overlays_beside(overlays)

    def forget(self) -> None:
        """The graph was made on the session's old root or in its old work folder, so it is made again when next asked
        for; its practices hold none of it once it is let go of (``_let_go_of``). Its changes not saved are not written either, as the old work folder may be going.
        The checkout's one graph, which other sessions hold, is not forgotten: it is made again only once the main
        session's practices it holds are (``CheckoutGraph.graph``)."""
        with self._practices.lock:
            graph, self._graph = self._graph, None
            self._forgotten += 1
            self._checkout_graph_held = None
        if graph is None:
            return
        self._let_go_of(graph)

    @property
    def saved_file(self) -> Path:
        """The graph file of the session's checkout (``_saved_in``)."""
        return self._saved_in / GRAPH_FILE_NAME

    @property
    def _saved_in(self) -> Path:
        """The folder the session's graph is saved in: one folder of its checkout that every session working on the
        whole checkout shares, ``.sessions/main``, as the places drawings were drawn at are (*DrawnPlaces*), so each
        opens from the graph any of them saved and none keeps a graph of its own (the person, 2026-12-16: "we don't
        create session specific graphs anymore"). Its change log stays in its work folder. A session working in a
        folder of its own (``workpath``) has its graph rooted there, so keeps it in its work folder, until that folder
        is a filter on the checkout's graph."""
        from space.session.session import MAIN_SESSION_NAME

        session = self._session
        checkout = Path(session.checkout.root)
        if session.paths.resolved(checkout) != session.work_root:
            return Path(session.work_folder)
        return checkout / SESSIONS_FOLDER / MAIN_SESSION_NAME

    @property
    def alone(self) -> DocumentGraph:
        """The graph a viewer reads one file into on its own, with its own instance of each practice the session works
        on, made again when that set changes."""
        working = sorted(self._practices.working)
        with self._alone_lock:
            if self._alone is None or self._alone[0] != working:
                self._alone = (working, DocumentGraph.of_practices(working))
            return self._alone[1]

    def violations_held(self, practice: str) -> list[Violation]:
        """Every violation the live graph holds on the nodes of practice, by its key, each once, as the board counts them:
        those its checks found or its saved file kept, a file's own read (*DocumentGraph*) taking the place of what they
        found in that file, since it is newer; never a candidate a rule that requires a judge listed, a violation a
        person accepted, or one in a file deleted since. It makes no graph and reads no file, so none are held while
        neither was made."""
        alone = self._alone[1].files_found(practice) if self._alone is not None else {}
        whole = _WholePaths(Path(self._session.work_root))
        checked = [(whole.of(violation), violation) for violation in self._checked_on(practice)]
        found = [*((file, violation) for file, violation in checked if file not in alone or violation.runs_over_all), *((file, violation) for file, held in alone.items() for violation in held)]
        held: dict[tuple, Violation] = {}
        there: dict[Path, bool] = {}
        for file, violation in found:
            if violation.is_candidate or (file is not None and not there.setdefault(file, file.is_file())):
                continue
            held.setdefault(ViolationIdentity(violation, file).key, violation)
        return self._session.accepted_violations.open_among(list(held.values()))

    def _checked_on(self, practice: str) -> list[Violation]:
        """What the live graph's checks found or its saved file kept on the nodes of practice."""
        graph = self.made
        opened = graph.practices.opened.get(practice) if graph is not None else None
        return [violation for node in opened.reading.in_graph.ruled_nodes() for violation in node.violations] if opened is not None else []

    def broken_over_all(self, file: Path) -> BrokenInFile:
        """What every rule, run over the working copy, finds broken in file as it is now: what the rules that link files and
        practices find for a file a viewer shows. Read by the whole check beside the session's graph, which has run no rule
        on the files it opened by names (*WholeCheck*). As the guidance panel's Cross-file switch asks it, it begins the read
        of every file in the background first (*EveryFileRead*), and answers without waiting for it."""
        self.current()
        return self.graph.reads.broken_in(file, every_file=True)

    def node_at(self, practice: str, path: str) -> Node | None:
        """The node of the practice keyed practice at path, the files that hold it and those above it read first, since
        a graph opened by names holds a scenario or a class only once its file is read (``GraphReads.open_path``); none
        when no node is at path now, such as one removed since a pane drew it."""
        self.graph.reads.open_path(practice, path)
        return self.graph.practices.named(practice).reading.in_graph.node_at_path(path)

    def _made_unless_forgotten(self) -> Graph | None:
        """The session's own graph held, else one made and kept, not yet made current; none when the graph was forgotten
        while it was made, as a move of the session's root forgets it, and the caller makes it again."""
        with self._practices.lock:
            if self._graph is not None:
                return self._graph
            forgotten = self._forgotten
        made = self._graph_made()
        with self._practices.lock:
            if forgotten != self._forgotten:
                return None
            self._graph, self._was_current = made, False
        return made


class _WholePaths:
    """The whole path of each file violations name from root, asked of the disk once for each file: a practice's graph
    holds thousands of violations in a few hundred files, and asking the disk for each violation took most of a board
    read (card 688da649aba9)."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._by_location: dict[str, Path] = {}

    def of(self, violation: Violation) -> Path | None:
        """The whole path of the file violation names; none when it names no file."""
        location = violation.location
        if location == UNKNOWN_LOCATION:
            return None
        if location not in self._by_location:
            self._by_location[location] = (self._root / location).resolve()
        return self._by_location[location]

