"""SessionGraph - a session's knowledge graph, the one owner of the graph file saved in its work folder; and
DocumentGraph, the one reader of a single document into a graph of its own."""

from __future__ import annotations

import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.graph.graph import Graph
from harness.graph.lines_reached import LinesReached, ReachedOn
from harness.graph.node_filter import FilterRequest
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraph, SavedPractice
from harness.guidance.guidance import PracticeGuidance
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.process.answer_reads import HeldForAnswer
from space.session.graph_placement import GraphPlacement

# How long a session's graph is kept once nothing asks for it: a server holds every session it works in while it
# runs, and each graph held keeps its nodes in the server and a copy in its worker process.
IDLE_GRAPH_SECONDS = 30 * 60

if TYPE_CHECKING:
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


class SessionGraph:
    """*SessionGraph* is a session's knowledge graph: one whole graph of every practice the session has, switched on or
    off, opened on its root, made once and kept until the root or work folder moves (``forget``), and saved in the
    session's work folder (``saved_file``), whose one owner it is. Before it is read it is made current (``current``):
    only the files changed since it was read are read again, so a file a viewer shows or a page lists is always as it is
    now. A view never builds it: a practice switched off, a stage, a format, a node filter, or the files a page lists
    only narrow it (``viewed``, the filter its views keep its nodes with). The graph's own views, the Graph app's,
    show only the practices switched on too: the session's practices switch them on (``graph.practices.switched_on_by``).
    It holds the *DocumentGraph* a viewer reads one file into on its own. Calls from several chats reach the one session
    at once; it is made under the reentrant lock its *SessionPractices* make the practices under, so a session never
    holds two."""

    def __init__(self, session: Session, practices: SessionPractices) -> None:
        self._session = session
        self._practices = practices
        self._graph: Graph | None = None
        # When the graph was last asked for, so one nobody asks for is let go (``let_go_when_idle``).
        self._asked_at = time.monotonic()
        # The graph a viewer reads one file into on its own, and the practices it was made with.
        self._alone: tuple[list[str], DocumentGraph] | None = None
        self._alone_lock = threading.Lock()
        # Where the graph placed each practice's files, held for the answer it was worked out in.
        self._placements: dict[str, HeldForAnswer[GraphPlacement]] = {}
        # The thread making the graph current as the session opened (``warm``), while it runs.
        self._warming: threading.Thread | None = None

    @property
    def graph(self) -> Graph:
        """The graph of every practice the session has (``SessionPractices.every``), opened on its root: made once, so
        switching a practice on or off never makes it again."""
        with self._practices.lock:
            self._asked_at = time.monotonic()
            if self._graph is None:
                self._graph = self._graph_made()
            return self._graph

    def let_go_when_idle(self, now: float) -> None:
        """Let go of the graph when nothing has asked for it in ``IDLE_GRAPH_SECONDS`` by now, a ``time.monotonic``
        reading, write the changes its file does not hold yet (``PutOffSave``), and end its worker: it is saved in the
        work folder, and the next ask opens it from there again."""
        with self._practices.lock:
            graph = self._graph
            if graph is None or now - self._asked_at < IDLE_GRAPH_SECONDS:
                return
            self._graph = None
            self._placements = {}
        graph.reads.put_off.stop()
        graph.reads.saving.wait_until_saved()
        graph.build.stop_worker()

    def stop_reads_put_off(self) -> None:
        """Stop the graph, once it is made, reading the files calls put off reading (``PutOffReads.stop``), and wait for
        the save a call put off (``PutOffSave``), so a session let go of, such as a spec's project being removed, has no
        read or write left of a folder that is going."""
        with self._practices.lock:
            graph = self._graph
        if graph is not None:
            graph.reads.put_off.stop()
            graph.reads.saving.wait_until_saved()

    def _graph_made(self) -> Graph:
        """A graph of every practice the session has, created for it and saved in its work folder: a graph saved
        anywhere else is not the session's."""
        session = self._session
        graph = Graph(output.guidance for output in self._practices.every.values())
        graph.practices.switched_on_by = self._practices
        graph.kept_in = session.work_folder
        graph.use_patterns_of(session.context_config.root)
        graph.reads.open_saved(session.work_root)
        if session.overlays:
            graph.overlays = session.overlays
        return graph

    def placement(self, practice_key: str) -> GraphPlacement | None:
        """Where the graph, as it is held, placed the files of the practice with practice_key (*GraphPlacement*), worked
        out once for each answer the session gives, since a page asks it of every fidelity; none for a practice the
        graph does not hold. The graph is never read for it: a file the graph has not read is placed at no fidelity."""
        graph = self.graph
        if practice_key not in graph.practices.held:
            return None
        practice = graph.practices.named(practice_key)
        with self._practices.lock:
            held = self._placements.setdefault(practice_key, HeldForAnswer[GraphPlacement]())
        return held.get(self._session.answer, lambda: GraphPlacement(graph, practice))

    def place_again(self) -> None:
        """Work out again where the graph places each practice's files when next asked, though the answer that asked
        before is still being given: a refresh within it has read files again, which may now be placed elsewhere."""
        with self._practices.lock:
            self._placements = {}

    def current(self, call: ToolCall | None = None) -> GraphRebuilt | None:
        """Make the session's graph hold its working copy as it is now before it is read (``Graph.load_json``): held from
        the JSON file it was saved in, as after a restart of the cdd server, with only the files changed since it was
        read read again. When the whole graph had to be read again, write a ``graph`` line in the session log, pointing
        at the chat whose call read it, so a rebuild is never silent, and answer why."""
        return self._made_current(call, None)

    def current_of(self, practice_key: str, call: ToolCall | None = None) -> GraphRebuilt | None:
        """Make the session's graph hold the files of the practice keyed practice_key as they are now, as a view drawing
        that practice alone needs, such as the Story UI: only its changed files are read again, never the code a repin
        brought, which the next *current* reads. The whole graph is read again only when it cannot be trusted, logged
        as *current* logs it."""
        return self._made_current(call, [practice_key])

    def warm(self, call: ToolCall | None = None) -> None:
        """Start making the session's graph current (``current``) on a thread of its own, as a chat opens the session,
        so the whole read a first view would wait for is under way before any view asks. The read takes the graph's
        reads lock as any read does, and a ``current`` asked for while it runs waits for it, then reads only what
        changed since; a warm asked for while one runs starts nothing. call is the call that opened the session: a
        chat's call builds in a worker process, so the server keeps answering every other chat."""
        with self._practices.lock:
            if self._warming is not None and self._warming.is_alive():
                return
            self._warming = threading.Thread(target=self._warmed, args=(call,), name=f"warm-graph-{self._session.name}", daemon=True)
            self._warming.start()

    def _warmed(self, call: ToolCall | None) -> None:
        """Make the graph current on the warm thread; a failure no call is waiting to hear is written to the session's
        error log, then raised. A chat's call is answered on this thread as a call of its own, which no one listens to
        any more, so the read builds in a worker and the changes it makes are written to the graph's file once they stop
        (#157): a restart that comes later then loads them instead of reading the same files again."""
        try:
            if call is None:
                self._made_current(None, None)
                return
            with CALLS_BEING_ANSWERED.answering(ToolCall(call.arguments, call.project, call.request)):
                self._made_current(call, None)
        except Exception as failure:
            self._session.log.by(call.request.chat if call is not None else None).failure(failure, tool="session graph warm")
            raise

    def _waited_for_warming(self) -> None:
        """Wait for the warm read running on its own thread, unless this is that thread."""
        warming = self._warming
        if warming is None or warming is threading.current_thread():
            return
        with THREAD_WAITS.waiting():
            warming.join()

    def _made_current(self, call: ToolCall | None, practices: list[str] | None) -> GraphRebuilt | None:
        self._waited_for_warming()
        rebuilt = self.graph.load_json(self._session.work_root, call, practices)
        if rebuilt is not None:
            self._session.log.by(call.request.chat if call is not None else None).graph_rebuilt(rebuilt)
        return rebuilt

    def changed_in_place(self, files: list[Path], change: Callable[[], bool]) -> bool:
        """Make change on the session's graph in place of reading again files, which the call has just written, as a
        story map move moves the nodes it read from them (``GraphReads.changed_in_place``); whether change was made. Each
        file stays placed at the fidelity it was, since change moves what the files hold, not the files."""
        return self.graph.reads.changed_in_place(files, change)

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
        files, from its folder, a file above it with ``..``, and to the format groups the session's guidance selection
        chose, so a view shows only what those formats hold (*Filter* ``formats``). None when the view keeps no node: no
        file is listed, or no practice it would show is switched on."""
        practices = self._shown_practices(node_filter or {})
        if not listed or not practices:
            return None
        folder = self.graph.folder
        paths = [Path(os.path.relpath(named, folder)).as_posix() for named in self._session.paths.paths_named(listed)]
        chosen = {key: value for key, value in (node_filter or {}).items() if key not in ("practice", "practices", "path", "paths", "formats")}
        formats = [group.label for group in self._session.guidance.formats if group.is_chosen]
        return {**chosen, "practices": practices, "paths": paths, "formats": formats}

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
        for."""
        with self._practices.lock:
            graph, self._graph = self._graph, None
            self._placements = {}
        if graph is not None:
            graph.build.stop_worker()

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

    def as_saved(self) -> SavedGraph:
        """The session's whole graph made current (``current``), as it saves, so the rules that link files and practices
        hold for a file a viewer shows."""
        self.current()
        return SavedGraph.from_graph(self.graph)
