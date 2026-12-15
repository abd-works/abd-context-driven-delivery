"""What a graph reads, and when: the reads a call asks of a graph, each run alone. The graph makes its reads once and
keeps them (``graph.reads``); its MCP operations choose what to read and hand the read to them. Whether a build runs
apart, in a worker process, is said by the graph's toolset from the call it answers, so no read takes the call."""

from __future__ import annotations

import logging
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterator, TypeVar

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS, WaitedLock
from harness.agent_tools.worker_process import WorkerStopped
from harness.graph.change_log import ChangeLogUnreadable, NodeChange
from harness.graph.changed_uses import ChangedUses
from harness.graph.explorer import GraphLoaded
from harness.graph.files_naming import FilesNaming
from harness.graph.file_lines import long_path
from harness.graph.graph_build import SERVER_TURN, BuildOrderNotWritten, BuildStep, BuildTask, CheckedFiles, WorkerAnswerNotWritten, answers_a_chat
from harness.graph.graph_manifest import CheckoutCommits, FileKey, GraphManifest, content_hash
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.graph_sources import GraphSources
from harness.graph.load_scope import LoadScope
from harness.graph.skipped_folders import WALKS
from harness.graph.edits_left_halfway import EditsLeftHalfway
from harness.graph.put_off_reads import PutOffReads
from harness.graph.put_off_save import PutOffSave
from harness.graph.save_turns import SAVE_TURNS, SaveGaveWay
from harness.graph.reads_ahead import ReadsAhead
from harness.graph.rules_code import RULES_CODE
from harness.graph.rules_not_run import RULES_OF_READ_FILES_NOT_YET_RUN, BatchSizes, RulesBatchNotYetRun, RulesLeft, RulesNotRun
from harness.graph.saved_graph import SavedFiles, SavedGraph, SavedGraphFile, SavedGraphUnusable, SavedPractice
from harness.graph.seed_graph import CheckoutMove, SeedGraph
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.views_first import ViewsFirst
from harness.graph.unchecked_files import FilesNotRead
from harness.graph.whole_check import BrokenInFile, WholeCheck
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_manifest import GraphKey, ManifestCheck
    from harness.graph.practice_reading import PracticeReading
    from harness.guidance.guidance import PracticeGuidance


Read = TypeVar("Read")


# Every whole read says why when it starts, in the server's log, so a restart that reads everything is never silent.
_LOG = logging.getLogger(__name__)
# How often a read run in the background looks whether the calls it gives way to still wait (``GraphReads.give_way``).
_GIVE_WAY_LOOK_SECONDS = 0.01


class GraphLetGo(Exception):
    """A call reached a graph its holder let go of (``GraphReads.let_go``), such as a session's graph made on the root
    or work folder the session has since moved from: the practices it was made with hold none of its nodes any more, so
    the call stops here, naming the graph, rather than read nodes no practice holds. The call asks its holder for the
    graph it holds now."""

    def __init__(self, folder: Path | None) -> None:
        self.folder = folder
        super().__init__(f"The graph of {folder} was let go of, so no read or change of it is made: ask for the graph held now")


class JoinedRefresh:
    """The after-edit refreshes waiting for one graph, built where apart says, carried out as one: the first of them to
    take the graph refreshes the files of every check that joined it (checks) in one build and answers each, so the
    rest find it done (taken). A build that fails fails each of them (failure). A check that finds it taken waits until
    the refresh has answered (``answered``): its build lets the graph's reads go while the worker runs, so a check that
    took the reads meanwhile would read its checked file before the refresh wrote it."""

    def __init__(self, apart: bool) -> None:
        self.apart = apart
        self.checks: list[CheckedFiles] = []
        self.taken = False
        self.failure: Exception | None = None
        self._answered = threading.Event()

    @property
    def paths(self) -> list[str]:
        """The files of every check that joined, each once."""
        return list(dict.fromkeys(path for check in self.checks for path in check.paths))

    def answered(self) -> None:
        """The refresh has written every check's file, or failed."""
        self._answered.set()

    @property
    def is_answered(self) -> bool:
        """Whether the refresh has written every check's file, or failed."""
        return self._answered.is_set()

    def answer(self) -> None:
        """Wait until the refresh has answered, then pass on the failure of the build that carried it out, when it
        failed."""
        with THREAD_WAITS.waiting():
            self._answered.wait()
        if self.failure is not None:
            raise self.failure


class RefreshedFiles:
    """The files a graph's last refresh read, each as it was when read (its content hash, a folder as a folder, a file
    gone as gone), the graph's count of changes once it held what that refresh read (``GraphBuild.revision``), and
    whether it ran the rules on them. A refresh of the same files, still as they were, with nothing changed in the graph
    since, would read them into the graph as it already holds them: the after-edit check reads its file before choosing
    its fidelities, and each fidelity's validate then asks for the same refresh, which on a large graph costs minutes
    (Ripple-3). A refresh that runs the rules is never held by one that ran none, as a restart or a view reads the
    files it found changed, or a validate after it would find no violation on them."""

    def __init__(self) -> None:
        self._states: dict[Path, str | None] = {}
        self._revision: int | None = None
        self._checked = False

    @staticmethod
    def states_of(files: list[Path]) -> dict[Path, str | None]:
        """Each of files as it is now: a file by its content hash, a folder as a folder, a path that is not there as
        none."""
        return {path: content_hash(path) if long_path(path).is_file() else ("folder" if long_path(path).is_dir() else None) for path in files}

    def keep(self, states: dict[Path, str | None], revision: int, checked: bool = True) -> None:
        """The graph now holds the files states names, read as states says, with the rules run on them when checked,
        and has counted revision changes."""
        self._states = dict(states)
        self._revision = revision
        self._checked = checked

    def ruled(self, since: int, revision: int, finished: bool) -> None:
        """A step of the rules stage of an after-edit check ran the rules on the files the last refresh read, taking the
        graph from revision since to revision: when nothing else changed the graph since that refresh, it holds them as
        read at revision, and checked once the stage has finished (*RulesLeft*); otherwise the next refresh reads them
        again."""
        if since != self._revision:
            return
        self._revision = revision
        self._checked = finished

    def hold(self, files: list[Path], revision: int, checks: bool = True) -> bool:
        """Whether the graph holds files as they are now: the last refresh read exactly them, they are as it read them,
        the graph has not changed since, and it ran the rules on them when checks asks for them."""
        if revision != self._revision or not files or set(files) != set(self._states) or (checks and not self._checked):
            return False
        return self.states_of(files) == self._states


# The most files a page's list opens at once: about a second of reading on this repository, while every other call
# waits; a page listing a folder of hundreds of files leaves the rest not read yet until it opens them.
FILES_OPENED_AT_ONCE = 10
# The most files a check reads only around, those changed that bear on them (*ChangedUses*): more of them are used by most
# of what changed, and a check of a folder that size asks for the whole.
FILES_READ_AROUND = 20


class GraphReads:
    """The reads a call asks of one graph, which the graph makes once and keeps (``graph.reads``): open it on a folder,
    with or without its saved graph; load the practices chosen, from the saved graph when it holds them; read only the
    files being edited; load its practices' session roots; refresh the files an action wrote; make sure it holds the
    whole working copy; apply pattern overlays; and make it current before it is read (``current``). A load, a
    refresh, and a write each run alone: calls in one session can arrive at once, so a caller that chooses what to read
    first holds ``changing`` while it chooses and reads. A refresh that fails leaves the graph stale (``stale_because``),
    and the next load, refresh, hold of the whole working copy, or current reads it whole again and says why, so no call
    is answered from the old graph or a partial one. An after-edit check's refresh is the exception: it reads just the
    edited files and leaves the graph stale, since a whole read takes minutes and a failed one would be started again by
    every edit.

    Each read keeps the graph's manifest (``graph.manifest``, CDR 0005 §2) true to what the graph holds: a read made
    current, or a saved graph held, sets it; a refresh hashes the files it reads again before reading them; a read of
    only some files, or a whole read no check asked for, leaves the graph with none, so the next current reads the
    saved graph, or the whole working copy, again."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        # A call waiting here for another call's build holds no interpreter, so the server watch does not count it.
        self.changing = WaitedLock()
        # Whether the changes its Change Log keeps were replayed once the graph held the files as they are (``current``).
        self._replayed = False
        # The thread replaying the Change Log now, whose node loads make the graph current again and read nothing.
        self._replaying_on: threading.Thread | None = None
        self._stale_because: GraphRebuilt | None = None
        # Whether the whole working copy is being read: the practices are opened empty before the read, so the graph
        # holds nothing whole to be read from until it ends.
        self._reading_whole = False
        # The practices a whole read for a chat's call reads first, held while the rest is read after it answers.
        self._views_first = ViewsFirst()
        # The thread reading the rest after the practices read first, which never waits for itself (``_rest_waited_for``).
        self._rest_read_on: threading.Thread | None = None
        self._joining = threading.Lock()
        self._waiting: dict[bool, JoinedRefresh] = {}
        self._refreshed = RefreshedFiles()
        # The practices of a graph held as it was saved whose files no current has checked since: a server restarted
        # while another still held edits it had not saved holds a graph older than the files.
        self._unchecked: set[str] = set()
        # The files the last load of the practices' session roots read, each as it was then (``practice_roots``).
        self._roots_read = RefreshedFiles()
        # The threads whose reads run in the background, giving way to every call (``in_background``), and how many
        # times each is marked so.
        self._background: dict[int, int] = {}
        self._background_guard = threading.Lock()
        # The files calls asked the graph to read after answering (``read_later``).
        self.put_off = PutOffReads(self)
        # The commits of the graph's checkout, as git tells them (``read_landed``); none reads them from the graph's
        # folder, and a spec gives its own.
        self.checkout_commits: CheckoutCommits | None = None
        # The commit that landed last, kept as the one the graph was read from once its files are read (``_landed_kept``).
        self._landed: str | None = None
        # The save of the graph's changes, put off until they stop or its file is read (``PutOffSave``).
        self.saving = PutOffSave(self, graph)
        # The refreshes whose files the manifest keeps as read before the graph holds what they read.
        self._ahead = ReadsAhead()
        # How many nodes each batch of the rules a catch-up runs in the background takes, sized by the time it takes.
        self._batch_sizes = BatchSizes()
        # Whether the graph's holder let go of it (``let_go``), so every read or change of it from then on is refused.
        self._let_go = False
        # Whether the graph was opened by names (``open_names``): it reads a node's files when the node is opened, in
        # this process, and saves nothing, since what it holds is not the whole working copy.
        self.opened_by_names = False
        # The graph holding the whole working copy with its rules run, which a whole check of a graph opened by names reads.
        self.whole_check = WholeCheck(graph)
        self.files_not_read = FilesNotRead(graph)
        # The folders the names were read from (``_folders_held``).
        self._folders_named: list[Path] = []
        # Why each file whose names could not be held last was not, by its path, so its chat is told once.
        self._names_not_listed: dict[str, str] = {}

    def let_go(self) -> None:
        """Let go of the graph, as a session does of a graph it no longer holds: once no call reads or changes it, its
        practices hold none of its nodes (``GraphPractices.let_go``), and every read or change of it from then on stops
        with *GraphLetGo*. The graph's reads are taken first, so a call reading or changing it now finishes on the graph
        it began on: the practices were let go of at once, and a call still reading found none of their nodes (card
        ef3fb5c98c36). A save left waiting is dropped, since the graph would write none of its practices over its file;
        its holder writes the save it wants kept before (``wait_until_saved``). The reads put off and the graph's worker
        are its holder's to stop first (``put_off``, ``GraphBuild.stop_worker``): the put-off reads wait for the reads,
        and a build in the worker lets them go while it runs."""
        self.whole_check.let_go()
        with self.changing:
            self._let_go = True
            self.saving.drop()
            self._graph.practices.let_go()

    @contextmanager
    def taken(self) -> Iterator[None]:
        """The graph's reads, taken for a read or change of it, waiting while another call holds them; refused once the
        graph is let go of, also for a call that waited for them while it was. While a whole read that read some
        practices first reads the rest (*ViewsFirst*), the call lets them go again and waits until the rest is read,
        whether it took them now, as a load that chooses the practices does (``Graph.load_working_copy``,
        ``load_files``), or held them already, as the check after an edit does (``ChangedArtifact.check``, which takes
        them when it finds them free, then refreshes the edited file): the graph holds only the practices read first,
        which only their views and edits read and change meanwhile (``_taken_beside_views``), and a refresh made from
        them would be taken after the rest and saved as the whole graph."""
        with self._taken_beside_views():
            self._rest_waited_for()
            yield

    @contextmanager
    def _taken_beside_views(self) -> Iterator[None]:
        """The graph's reads, taken as ``taken`` takes them, without waiting for the rest of a whole read that reads
        some practices first: for a view of those practices (``_made_current``) or an edit of their nodes
        (``unchanging``, ``changed_in_place``), which each wait for the rest themselves when they name another
        practice, and for the read itself (``_rest_read``)."""
        with self.changing, self._graph.files_waiting.read_here():
            self.refused_once_let_go()
            yield

    def _rest_waited_for(self) -> None:
        """Wait until no whole read reads the rest after the practices read first, holding none of the graph's reads
        meanwhile, though this thread may hold them before and after: never on the thread reading the rest, and never
        while the practices read first are read, when only the thread reading them holds the reads."""
        while self._views_first.reads_rest and threading.current_thread() is not self._rest_read_on:
            with self.changing.let_go():
                self._views_first.wait()
        self.refused_once_let_go()

    def _rest_waited_for_holding_nothing(self, practices: list[str] | None) -> None:
        """Wait until the graph holds the practices an edit names, or the rest for one naming none, before it takes the
        Change Log's turn or the graph's reads: an edit that waited for the rest holding the turn kept every other edit
        waiting, those of the practices read first too, two minutes on this repository (card 9eb5fa46b8a1)."""
        while self._waits_for_rest(practices):
            self._views_first.wait(practices)
        self.refused_once_let_go()

    def _waits_for_rest(self, practices: list[str] | None) -> bool:
        """Whether an edit of the nodes of practices waits for a whole read under way that reads some practices first:
        until the graph holds them all, read first, or the rest; never on the thread reading the rest."""
        if not self._views_first.under_way or threading.current_thread() is self._rest_read_on:
            return False
        return practices is None or not self._views_first.shows(practices)

    def _rest_waited_for_unless_shown(self, practices: list[str] | None, held_before: bool) -> None:
        """Wait for the rest as ``_rest_waited_for`` does, for an edit of the nodes of practices, unless the graph holds
        them all, read first: an edit naming another practice would look its node up on a graph that holds none. An
        edit naming none inside a block that held the reads already goes on as that block decided, as each edit a batch
        makes inside its own (*NodeBatch*); any other naming none waits."""
        if practices is None and held_before:
            return
        if practices is not None and self._views_first.shows(practices):
            return
        self._rest_waited_for()

    def refused_once_let_go(self) -> None:
        """Stop the call with *GraphLetGo* when the graph's holder let go of it (``let_go``): also asked by a thread
        that took the reads back after letting them go, as a drawing rendered after an edit's answer does
        (*WritesAfterAnswer* ``graph_let_go``), since taking them back is no read the graph refuses."""
        if self._let_go:
            raise GraphLetGo(self._graph.scope.folder)

    @property
    def stale_because(self) -> GraphRebuilt | None:
        """Why the next read of the graph rebuilds it whole: a refresh that failed, which may have left it holding
        neither the old graph nor the new one. None when the graph is not stale."""
        return self._stale_because

    def open(self, folder: Path) -> None:
        """Open the graph on folder with every practice it holds rooted there, holding no node yet."""
        graph = self._graph
        with self.taken():
            # Holding no node yet, the graph stands on none of the working copy until a load reads it.
            graph.scope = LoadScope(folder, [])
            graph.manifest = None
            self.opened_by_names = False
            EditsLeftHalfway(graph).taken_back()
            if graph.files_waiting.graph is graph:
                graph.files_waiting.tried()
                graph.edits_taken_out.every_file_told()
            graph.practices.choose({practice: folder for practice in graph.practices.held.values()})
            graph.practices.open_chosen()

    def open_names(self, folder: Path) -> None:
        """Open the graph on folder holding names only: what each practice's first read takes from the few files that
        hold them (``PracticeReading.files_of_names``), in this process, with no rule run. The manifest keeps those files
        alone, so every other file is one the graph has not read yet (``has_read``) until a node it holds is opened."""
        graph = self._graph
        self.open(folder)
        with self.taken():
            with WALKS.walked_once():
                files = sorted({whole_path(path) for practice in graph.practices.chosen for path in practice.reading.files_of_names()})
                graph.scope = LoadScope(folder, files, over_whole=True)
                manifest = GraphManifest.made(folder, GraphSources(graph).key, files)
                # Opened by names before the names are read, so this read, as every later one, runs in this process
                # even for a chat's call, never in a kept worker.
                self.opened_by_names = True
                graph.build.run(BuildTask(BuildStep.NAMES, checks=False))
            graph.manifest = manifest
            self._folders_named = self._folders_held()
            self.whole_check.tell_names()

    def _folders_held(self) -> list[Path]:
        """Each folder a node of the graph was read from, such as a module or a package, which no manifest keeps: one
        gone since is read again, so its nodes go (``_names_read_again``)."""
        graph = self._graph
        found = set()
        for practice in graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            root = Path(in_graph.source_root)
            found |= {root / node.source.file for kind in practice.reading.folder_types for node in in_graph.nodes(kind) if node.source is not None and node.source.file}
        return sorted(found)

    def has_read(self, file: str | Path) -> bool:
        """Whether the graph has read file, a path from its folder or absolute: the manifest keeps each file it read, and
        what the graph holds of any other says nothing of what the file writes. A graph that keeps no manifest, as one
        loaded from the files a call names, was asked for those alone and waits for no other."""
        manifest = self._graph.manifest
        return manifest is None or manifest.file_key.keeps(manifest.project / file)

    def open_node(self, practice_key: str, node: Node) -> None:
        """Read what node holds (``PracticeReading.files_behind``), as a view opening it or a tool naming something under
        it asks, unless the graph has read it."""
        self.open_files(self._graph.practices.named(practice_key).reading.files_behind(node))

    def open_viewed(self, node: Node) -> None:
        """Read what a view showing node shows of it (``PracticeReading.files_viewed``), unless the graph has read it. A
        node no practice holds, or a group of a node's links, has nothing of its own to read."""
        if self.opened_by_names and node.practice is not None and not node.is_group:
            reading = node.practice.reading
            if reading.names_listed.add(reading.folders_listed_by(node)):
                self._names_held_again()
            self.open_files(reading.files_viewed(node))

    def list_every_name(self) -> None:
        """Hold each name the text of a practice's files gives (``PracticeReading.names_listed``), as a search by name and
        an answer of every node of a type ask, since a class of a folder nobody opened is not held before."""
        if self.opened_by_names and any([practice.reading.names_listed.add_every() for practice in self._graph.practices.chosen]):
            self._names_held_again()

    def open_own_file(self, node: Node) -> None:
        """Read the one file node is written in (``PracticeReading.own_file``), unless the graph has read it: all the
        source of a node shows, such as a story's lines on its map, whose scenarios a view reads as it opens the story."""
        if self.opened_by_names and node.practice is not None and not node.is_group:
            self.open_files(node.practice.reading.own_file(node))

    def open_path(self, practice_key: str, read_path: str) -> None:
        """Read what the node at read_path holds, and of each node above it what holds the path below it
        (``PracticeReading.files_toward``), as an edit of that node asks before it writes: an edit of a story's notes on
        the story map writes its scenarios file too, a step under a story is held only once the story's scenarios file
        is read, and a class card is joined to its class only once the code declaring it is read."""
        if not self.opened_by_names:
            return
        self.open_files(self.files_toward(practice_key, read_path))

    def files_toward(self, practice_key: str, read_path: str) -> list[Path]:
        """What ``open_path`` reads for read_path, and what a practice whose nodes link to it names with its own files: of each node above it and at it, what holds the path below it."""
        reading = self._graph.practices.named(practice_key).reading
        parts = read_path.split("/")
        return [path for end in range(1, len(parts) + 1) for node in reading.in_graph.nodes_at_path("/".join(parts[:end])) for path in reading.files_toward(node, "/".join(parts[end:]))]

    def holds_path_as_read(self, practice_key: str, file: Path, read_path: str) -> bool:
        """Whether what the graph holds now, without its reads, is what a node tool naming read_path in file would find
        once it held them, so a tool that finds no node there may refuse at once: a refusal writes nothing, and another
        call may hold the reads for minutes, as a refresh beside a check did while ooad-class.new_member waited over a
        minute to be told 'ddd-reading' named no class (issue 241). So only when the graph holds the whole working copy
        (``holds_whole_read``), has replayed its Change Log, owes the practice no links (``holds_practice_linked``), and
        holds file, and each file ``open_path`` would read for read_path, as it is now, a refresh under way keeping its
        files as before it (``manifest_held``). Each file is hashed whole, so it is asked only of a path no node was found
        at: asked before every edit, it hashed 69 files 10,795 times in a batch of seven (card 33c0429ed024)."""
        if not self.holds_practice_linked(practice_key):
            return False
        toward = self.files_toward(practice_key, read_path) if self.opened_by_names else []
        manifest = self.manifest_held
        return manifest is not None and all(manifest.file_key.keeps_as_is(each) for each in {whole_path(each) for each in [file, *toward]})

    def holds_practice_linked(self, practice_key: str) -> bool:
        """Whether the graph holds the whole working copy, the changes of its Change Log made on it, with no link owed to
        the practice keyed practice_key, so a node looked for without the graph's reads is found when it is there."""
        self.refused_once_let_go()
        return self._replayed and self.holds_whole_read and not self._owes_links_to([practice_key])

    def open_files_naming(self, text: str) -> None:
        """Read the files the graph has not read yet that give something a name holding text (*FilesNaming*), so a search
        for a node by its name finds one in a file nothing opened before: a graph opened by names holds no class of
        code, and answered that there was none. At most ``FILES_OPENED_AT_ONCE``, those naming text alone first."""
        if not self.opened_by_names or not text.strip():
            return
        self.list_every_name()
        unread = [file for file in GraphSources(self._graph).files if not self.has_read(file)]
        self.open_files(FilesNaming(unread, text).best_first[:FILES_OPENED_AT_ONCE])

    def open_files(self, files: list[Path]) -> None:
        """Read each of files the graph has not read yet and some practice reads, in this process and with no rule run.
        A file it has read is left as the graph holds it."""
        unread = [path for path in files if Path(path).is_file() and not self.has_read(path)]
        if not unread:
            return
        with self.taken():
            chosen = self._graph.practices.chosen
            unread = [*unread, *(found for path in unread for practice in chosen for found in practice.reading.files_read_with(Path(path)) if not self.has_read(found))]
            unread = [str(path) for path in unread if not self.has_read(path) and any(practice.reading.may_read([path]) for practice in chosen)]
            if unread:
                with self._graph.files_waiting.opened_beside():
                    self.refresh(unread, apart=False, checks=False)
                self.whole_check.tell_names()

    def open_saved(self, folder: Path, seed: SeedGraph | None = None) -> None:
        """Open the graph on folder, then read back the graph saved in its ``.context`` when there is one, each saved
        practice on the source root it was read from, with the violations it was saved with: a session opened again
        shows what was loaded in it before. Its rules run again on the next load or refresh, which a call makes and
        which builds where that call says; opening a session runs no build. A folder with nothing saved opens holding
        no node until a load reads it. The saved graph held, the heap is settled without walking it
        (``GraphBuild.heap_settled_unwalked``), so an edit after a restart is never held by a collection walking
        it; the collector waits until then (``SETTLED_HEAP.paused``), since the objects read set off thousands of
        collections.

        For a chat's call, whose builds go to a worker, the bytes read are kept in a file of the graph's own as well
        (``GraphBuild.copy_for_open``), which the first build in a worker names: the cdd server a restart replaces saves
        the shared file again as it stops, after this one opened it (#217).

        A graph with no saved file of its own starts from seed, the repository's saved graph, when one is named and
        there (``_open_seeded``, CDR 0007), so a new ticket worktree or a new session never reads the whole repository."""
        graph = self._graph
        if seed is not None and self._starts_from(seed):
            self._open_seeded(folder, seed)
            return
        held_before = sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())
        self.open(folder)
        with self.taken(), SETTLED_HEAP.paused():
            copy = graph.build.copy_for_open() if answers_a_chat() else None
            try:
                saved = graph.practices.reopen_from(graph.saved_file, copy)
            except SavedGraphUnusable:
                if copy is not None:
                    graph.build.let_go(copy)
                return
            graph.overlays = list(saved.overlays)
            graph.build.heap_settled_unwalked(held_before)
            if saved.holds(graph.practices.roots_by_key, graph.overlays):
                graph.scope = LoadScope(folder)
                self._take_manifest_of(saved)
                self._unchecked = set(graph.practices.roots_by_key)
                self._stand_on_opened(copy)
            elif copy is not None:
                graph.build.let_go(copy)

    def _starts_from(self, seed: SeedGraph) -> bool:
        """Whether the graph starts from seed: it keeps no saved file of its own, and seed is another file, there."""
        own = self._graph.saved_file.path
        return not long_path(own).is_file() and seed.is_there() and whole_path(seed.path) != whole_path(own)

    def _open_seeded(self, folder: Path, seed: SeedGraph) -> None:
        """Open the graph on folder holding seed's graph moved under folder (*CheckoutMove*), its manifest with it, then
        save it as the graph's own file, which the first build in a worker names and the next open reads; the next
        ``current`` hashes every file and reads again only those whose content differs from what seed was read from.
        A seed that cannot be used, was saved by another checkout than it names, or holds other practices, roots or
        overlays, leaves the graph open holding no node, as a folder with nothing saved opens, and says why."""
        graph = self._graph
        held_before = sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())
        self.open(folder)
        move = seed.move_to(folder)
        report_progress(f"Starting from the repository's saved graph {seed.path}, then reading only the files that differ")
        with self.taken(), SETTLED_HEAP.paused():
            try:
                kept = graph.practices.reopen_from(SavedGraphFile(folder, report_progress, seed.path), move=move)
            except SavedGraphUnusable as unusable:
                _LOG.warning("the repository's saved graph %s cannot be started from: %s", seed.path, unusable.rebuilt.reason)
                return
            saved = move.saved(kept)
            graph.overlays = list(saved.overlays)
            graph.build.heap_settled_unwalked(held_before)
            unusable_because = self._seed_differences(kept, saved, move)
            if not unusable_because:
                graph.scope = LoadScope(folder)
                self._take_manifest_of(saved)
                self._unchecked = set(graph.practices.roots_by_key)
        if unusable_because:
            _LOG.warning("the repository's saved graph %s cannot be started from: %s", seed.path, "; ".join(unusable_because))
            self.open(folder)
            return
        self.save_whole()

    def _seed_differences(self, kept: SavedGraph, saved: SavedGraph, move: CheckoutMove) -> list[str]:
        """Each reason a seed's graph, kept as the file keeps it and saved as move moved it, is not the graph this one
        would read: no manifest, a manifest of another checkout than the one move moves from, or other practices, roots
        or overlays; none when it can be started from."""
        if kept.manifest is None:
            return ["it keeps no manifest of the files it was read from"]
        if kept.manifest.project != move.made_in:
            return [f"it was saved by {kept.manifest.project}, not {move.made_in}"]
        return saved.differences_from(self._graph.practices.roots_by_key, self._graph.overlays)

    def _take_manifest_of(self, saved: SavedGraph) -> None:
        """Hold the manifest saved keeps as the graph's, the graph now holding what it says, and the render stamps it
        keeps, when it keeps them, each as it was saved: a drawing a render wrote is listed at that render's fidelity
        again, and one changed by hand while no server ran is refused (card 264a2f807953)."""
        graph = self._graph
        graph.manifest = saved.manifest
        if saved.rendered is not None:
            graph.render_stamps.restored(saved.rendered.stamps)

    def _keep_stamps_of(self, unusable: SavedGraphUnusable) -> None:
        """Hold the render stamps the saved graph unusable refused keeps, those whose drawing still matches, as a graph
        read whole again keeps them: they say what is on disk, not what the graph was made under, so a UX drawing is
        still listed at its fidelity after an upgrade, and the next save keeps them (card 9fc3aeeed014)."""
        if unusable.rendered is not None:
            self._graph.render_stamps.restored_still_matching(unusable.rendered.stamps)

    def _stand_on_opened(self, copy: Path | None) -> None:
        """The graph holds what the file it was opened from holds, so the first build in a worker names that file: the
        copy kept of its bytes when one was, else the saved file itself, while it holds them still."""
        graph = self._graph
        if copy is not None:
            graph.build.opened_from(copy, graph.build.revision)
            return
        graph.build.saved_as(graph.saved_file.path, graph.saved_file.stamp_held, graph.build.revision)

    def load_saved(self, folder: Path, apart: bool, practices: list[str] | None = None, files: list[Path] | None = None,
                   drawn: list[str] | None = None) -> GraphRebuilt | None:
        """Hold the graph saved in its JSON file for folder, unless the graph is open on folder already, then read again
        only the files changed since it was written (``current``), of practices alone when named; why the whole working
        copy was read instead, when the file cannot be used. A graph open on folder is made current as ``current`` makes
        it, read as last held while another call changes it; drawn as ``current`` takes it."""
        opened = self._graph.scope.folder
        if opened is None or whole_path(opened) != whole_path(folder):
            self.open_names(folder)
        return self.current(apart, practices, files, drawn)

    def load(self, force: bool, apart: bool) -> GraphLoaded:
        """Read each chosen practice from its root, with the graph's overlays: from the saved graph when it holds every
        one of them on the same root with the same overlays and the load is not forced, else from the working copy,
        which is then saved; in a worker process when apart."""
        with self.taken():
            report_progress("Checking the saved graph")
            if force:
                report_progress("Scanning the folder")
                return self._read_whole(None, apart, self._manifest_before_read(GraphSources(self._graph)))
            try:
                saved = self._saved_to_load()
            except SavedGraphUnusable as unusable:
                report_progress(unusable.rebuilt.progress)
                self._keep_stamps_of(unusable)
                return self._read_whole(unusable.rebuilt, apart, self._manifest_before_read(GraphSources(self._graph)))
            report_progress("Loading the saved graph")
            self._hold_saved(saved, apart)
            return GraphLoaded("Loaded the saved graph.")

    def _hold_saved(self, saved: SavedGraph, apart: bool) -> None:
        """Hold the chosen practices saved keeps and run their rules, in a worker process when apart; the graph then holds
        what saved was read from, which its manifest says, when it keeps one."""
        graph = self._graph
        graph.manifest = None
        graph.build.run(BuildTask(BuildStep.CHECK, apart=apart), state=saved.of_practices(list(graph.practices.roots_by_key)))
        self._take_manifest_of(saved)

    def _saved_to_load(self) -> SavedGraph:
        """The saved graph a load reads: ``SavedGraphUnusable`` with the reason when the graph is stale, since the files
        the failed refresh read changed after the graph was saved, or the saved graph does not hold what is chosen."""
        graph = self._graph
        if self._stale_because is not None:
            raise SavedGraphUnusable(graph.saved_file.path, self._stale_because)
        return graph.saved_file.holding(graph.practices.roots_by_key, graph.overlays)

    def _read_whole(self, rebuilt: GraphRebuilt | None, apart: bool, manifest: GraphManifest | None) -> GraphLoaded:
        """Read each chosen practice from the whole working copy and save it with manifest, what it is read from, hashed
        before the read; the graph is then no longer stale. A read that fails leaves the graph stale, since it forgot
        every node before it read."""
        graph = self._graph
        _LOG.warning("reading the whole graph of %s: %s", graph.scope.folder, rebuilt.reason if rebuilt is not None else "a load asked for it")
        self._reading_whole = True
        self.opened_by_names = False
        try:
            graph.practices.open_chosen()
            graph.manifest = manifest
            self._build_or_mark_stale(BuildTask(BuildStep.READ, saves=True, apart=apart))
        finally:
            self._reading_whole = False
        self._stale_because = None
        return GraphLoaded("Loaded the working copies.", rebuilt)

    def _reads_views_first(self, apart: bool, held_before: bool) -> bool:
        """Whether a whole read reads the practices whose reading says it is read first before the rest (*ViewsFirst*):
        for a chat's call building apart, when the graph chooses some practices read first and some that are not. A
        spec's or a command's read, which no chat waits on, reads the whole working copy before it answers, as its next
        read expects. So does a call that held the graph's reads before it made the graph current, or holds the Change
        Log's turn, as a batch of edits does from its first edit to its last (*NodeBatch*): its next edit naming another
        practice would let the reads go for the rest, and the rest would read the first edit's file again before the
        batch wrote it, so the graph lost that edit."""
        chosen = self._graph.practices.chosen
        first = [practice for practice in chosen if practice.reading.read_first]
        alone = not held_before and not self._graph.changes.holds_turn
        return apart and alone and answers_a_chat() and bool(first) and len(first) < len(chosen)

    def _read_views_first(self, rebuilt: GraphRebuilt, manifest: GraphManifest) -> None:
        """Read the practices read first from the whole working copy, with no rules, starting from nothing of them, and
        hold them, so the call answers once they are read, then read the rest after it answers, on a thread of its own
        (``_read_rest``). The graph holds no part of the working copy whole, and saves nothing, until the rest is read."""
        graph = self._graph
        first = [practice for practice in graph.practices.chosen if practice.reading.read_first]
        _LOG.warning("reading %s of %s first, the rest after: %s", ", ".join(practice.key for practice in first), graph.scope.folder, rebuilt.reason)
        since = graph.changes.last_position
        self._views_first.began([practice.key for practice in first])
        self._reading_whole = True
        self.opened_by_names = False
        try:
            graph.manifest = None
            self._build_or_mark_stale(BuildTask(BuildStep.READ, apart=True, checks=False), self._nothing_read_of(first))
        except BaseException:
            self._views_first.ended()
            raise
        finally:
            self._reading_whole = False
        self._views_first.shown()
        threading.Thread(target=self._read_rest, args=(manifest, since), name="read-rest-of-graph", daemon=True).start()

    def _read_rest(self, manifest: GraphManifest, since: int) -> None:
        """Read the whole working copy with the rules, every practice starting from nothing of it, and save it with
        manifest, after the call that read the practices read first has answered, the graph holding those meanwhile. It
        is the read ``_read_whole`` makes, so each node holds the identity a whole read gives it, and the practices read
        first are read again with their links to the rest. It runs in the background (``BACKGROUND_RUNS``), holding the
        graph's reads only to make its worker's order and take its answer (``BuildTask.beside_views``): meanwhile a call
        naming only the practices read first reads the graph as held, an edit of their nodes is made on it, and every
        other call waits for the whole read, as for any read of it (``taken``). Once the answer is taken, the files the
        changes the Change Log kept after since name are read again (``_changed_since_read_again``). A failure leaves the
        graph stale, as a failed whole read does, so the next current reads it whole again and says why, and calls
        nothing that waited for the rest. Once the rest is read, it calls what waited for it (``after_rest``), each in
        turn, on this thread."""
        graph = self._graph
        self._rest_read_on = threading.current_thread()
        try:
            with BACKGROUND_RUNS.running("reading the rest of the graph after the practices read first"):
                read_again = self._rest_read(manifest, since)
        except BaseException:
            self._views_first.ended()
            _LOG.exception("reading the rest of the graph of %s failed", graph.scope.folder)
            raise
        finally:
            self._rest_read_on = None
        waiting = self._views_first.ended()
        if read_again:
            # The graph read files again after its worker saved it, so its file no longer holds what it holds.
            self.changed_unsaved()
        for then in waiting:
            then()

    def _rest_read(self, manifest: GraphManifest, since: int) -> bool:
        """The rest of the graph read, as ``_read_rest`` says, holding the graph's reads except while its worker reads;
        whether a file changed since was read again."""
        graph = self._graph
        with self._taken_beside_views():
            graph.manifest = manifest
            task = BuildTask(BuildStep.READ, saves=True, apart=True, beside_views=True)
            self._build_or_mark_stale(task, self._nothing_read_of(graph.practices.chosen))
            self._stale_because = None
            return self._changed_since_read_again(since, task)

    def _changed_since_read_again(self, since: int, task: BuildTask) -> bool:
        """Read again, with no rules, each file a change the Change Log kept after since names, and each file an edit
        wrote while the worker read (``GraphBuild.read_again_after_build``), the whole read's answer taken: its worker may
        have read a file before an edit beside the views wrote it, and the answer replaced every node such an edit
        changed. Each change is taken from the file that holds it, never made again, so none is made twice and every
        node holds the identity a read of its file gives it. Whether any file was read again."""
        changed = {str(self._file_of(change)) for change in self._graph.changes.after(since)}
        files = sorted(changed | {str(file) for file in self._graph.build.read_again_after_build()})
        if not files:
            return False
        self._refresh(files, task.reading_again())
        return True

    def _file_of(self, change: NodeChange) -> Path:
        """The file change was made in, on disk: the change names it from its practice's source root, as its nodes do."""
        graph = self._graph
        root = graph.practices.roots_by_key.get(change.practice) or graph.scope.folder
        return Path(change.file) if root is None else Path(root) / change.file

    def _nothing_read_of(self, practices: list[PracticeGuidance]) -> SavedGraph:
        """The graph holding each of practices on its root with nothing read of it, as a whole read starts from: sent as
        the build's state, so the graph keeps what it holds for the views until it takes the build's answer."""
        return SavedGraph(self._graph.overlays, {practice.key: SavedPractice(practice.key, practice.reading.in_graph.source_root) for practice in practices})

    def edited_files(self, apart: bool) -> GraphLoaded:
        """Build each chosen practice from only the files the graph's scope names, as they are now, and run its rules
        on them; the saved graph is never touched."""
        with self.taken():
            return GraphLoaded(f"Loaded {self._read_named('Reading the edited files', apart)} edited files.")

    def practice_roots(self, apart: bool) -> GraphLoaded:
        """Read each practice the graph holds from the files under the folders its session names for it, as a load of
        those same files does (``graph.load_files``): every practice is opened on the graph's folder, the session's
        project, so each node's file is named from the project's root, and the files read are those under every
        practice's roots, so a practice that reads what another practice read, as DDD reads Clean Engineering's
        classes, sees the code under its own roots too. A practice with no root, or whose folders are not written yet,
        is left out; nothing is saved, since the graph holds only the files under the roots.

        A load made again, as each open of the Graph app makes it, of the same practices and the same files under their
        roots, each still as the last load read it, with nothing changed in the graph since, reads nothing: the graph
        already holds them so, and reading a whole repository's roots again takes minutes (Ryder-3).

        A graph opened by names, as a session's is, holds the names of every practice and reads a file once a node it
        holds is opened (``open_viewed``), so this load makes it current and reads no file more: read whole, this
        repository took over 9 minutes before the page showed a tree (card 33c0429ed024)."""
        graph = self._graph
        with self.taken():
            folder = graph.scope.folder
            roots = {practice: folders for practice in graph.practices.shown.values() if (folders := [root for root in practice.session_folders if root.is_dir()])}
            if folder is None or not roots:
                return GraphLoaded("No practice root of a session is there to read, so nothing was loaded.")
            if self.opened_by_names:
                return GraphLoaded("The graph holds the names of every practice as the files are now; a file is read once a node it holds is opened.", self._made_current_by_names(None, None))
            scope = LoadScope.of_paths(folder, [str(root) for folders in roots.values() for root in folders])
            chosen = {practice: whole_path(folder) for practice in roots}
            if self._holds_roots(scope, chosen):
                return GraphLoaded(f"The {len(scope.edited_files)} files under the practice roots are held as they are now, so nothing was read again.")
            graph.scope = scope
            graph.practices.choose(chosen)
            states = RefreshedFiles.states_of(scope.named or [])
            read = self._read_named("Reading the practice roots", apart)
            self._roots_read.keep(states, graph.build.revision)
            return GraphLoaded(f"Loaded {read} files under the practice roots.")

    def _holds_roots(self, scope: LoadScope, chosen: dict[PracticeGuidance, Path]) -> bool:
        """Whether the graph holds the practices chosen read from exactly the files scope names, as they are now: its
        last load of the practices' roots read them, and nothing changed in the graph since."""
        graph = self._graph
        if graph.practices.chosen != list(chosen) or graph.practices.roots_by_key != {practice.key: root for practice, root in chosen.items()}:
            return False
        return graph.scope.named == scope.named and self._roots_read.hold(scope.named or [], graph.build.revision)

    def current(self, apart: bool, practices: list[str] | None = None, files: list[Path] | None = None,
                drawn: list[str] | None = None) -> GraphRebuilt | None:
        """Make the graph hold every practice it holds read from its folder as the working copy is now, before it is
        read (CDR 0005 §3-§5): hash the files a full read reads and compare them with the graph's manifest, or the saved
        graph's when the graph holds none, then read again only the files changed, added, or removed, in one refresh
        whose save, with the new manifest, is put off (``saving``). The rule results the saved graph holds stand, whatever code saved
        it, so a cdd server restarted onto other code runs no rule on what it did not read again. Read the whole working copy again instead when the graph is stale,
        the saved graph cannot be used, its graph key differs, or more than a quarter of the files changed, and answer
        why; none when only the changed files were read, or none had changed. A graph open on no folder reads nothing.

        While another call is changing a graph that already holds the whole working copy, such as a refresh an
        after-edit check started, the graph is read as last held and nothing is read again: that change may run for
        minutes, and the files changed since are read by the next current once it ends (#121). A graph holding less,
        or being read whole again, waits for the change, since it has nothing whole to be read from yet.

        With practices named, as a view drawing one practice names its own, only the files those practices read are
        checked, and only those changed are read again: a repin that changed code reads nothing for the story map. The
        other files stay as the manifest kept them, so the next current naming no practice finds them changed and reads
        them. The whole working copy is still read again when what the graph was read from changed. A practice held as
        it was saved is checked whole the first time one is named; for a chat's call naming files, only the changed
        files among those it names are read before it answers, and the rest after (``_read_changed_of``).

        With drawn named and no practice, as a view drawing those practices and whatever of the rest of the graph they
        link to names them, such as the design canvas, Stories and UX with the classes its steps name, the graph is made
        current as for a call naming no practice; but while a whole read reads those practices first, the call is
        answered once the graph holds them (*ViewsFirst*), and ``shows_first`` says the rest is still being read."""
        self.refused_once_let_go()
        if self.opened_by_names:
            rebuilt = self._made_current_by_names(practices, files)
        else:
            rebuilt = self._made_current(apart, practices, files, drawn)
        self._replayed_once(apart)
        return rebuilt

    def _made_current_by_names(self, practices: list[str] | None, files: list[Path] | None) -> GraphRebuilt | None:
        """Make a graph opened by names current, in this process: once for each practice, read again each file it has
        read that changed since, and the files of names added since, such as a new module card; opened by names again
        when the practices or overlays it was read for changed, saying why. Then read files, the files of the nodes a
        call asks for, that it has not read yet. A node the Change Log's replay loads reads nothing, as ``_made_current``
        says: the replay runs against the graph made current before it, and a story change replayed loaded the story
        map, whose files read then took 27 s of a node edit's 1 s (card 68a06042552d)."""
        if self._replaying_on is threading.current_thread():
            return None
        with self.taken():
            graph = self._graph
            folder = graph.scope.folder
            if folder is None or not graph.practices.held:
                return None
            self._choose_every_practice(folder)
            rebuilt = None
            if graph.manifest is None or practices is None or not self.holds_checked(practices):
                rebuilt = self._names_read_again(folder)
                self._unchecked -= set(practices or graph.practices.roots_by_key)
        self.open_files(files or [] if practices is not None else self._opened_at_once(files or []))
        if practices is None or self._owes_links_to(practices):
            # A call naming no practice, such as a view drawing the whole graph, finds every practice linked, and a call
            # naming a practice that owes its links finds it linked.
            with self.taken():
                self._owed_links_made()
        return rebuilt

    def _opened_at_once(self, files: list[Path]) -> list[Path]:
        """The first ``FILES_OPENED_AT_ONCE`` of files, those a view lists, that the graph has not read: the rest stay not
        read yet until a view opens them. Asked once the graph is current, since one just given other overlays holds no
        manifest to tell what it read."""
        return [path for path in files if path.is_file() and not self.has_read(path)][:FILES_OPENED_AT_ONCE]

    def waiting_among(self, files: list[Path]) -> list[Path]:
        """Those of files, which a view lists, that a practice reads and the graph has not read yet."""
        if not self.opened_by_names:
            return []
        chosen, is_read_by = self._graph.practices.chosen, self.files_not_read.is_read_by
        return [file for file in files if file.is_file() and not self.has_read(file) and any(is_read_by(practice, file) for practice in chosen)]

    def _owes_links_to(self, practices: list[str]) -> bool:
        """Whether a practice keyed in practices owes its links (*LinksOwed*): a call naming it right after an edit's
        read would see it without its links to what that read read, so a node tool following a link could fail or edit
        the wrong node (card 204fa5da6bd6). A practice that reads after one that owes owes too unless the read read it
        (``PracticesReadAgain``), and its read made its own links, so a call naming it waits for no other practice's:
        an observation.rename on a spec file made DDD's, Stories' and UX's links first, since BDD reads after them, and
        DDD's read walked every folder of the repository, over 30 s beside other calls (card 9eb5fa46b8a1). Clean
        Engineering, read before every practice that owes, owes none."""
        owed = self._graph.build.links_owed
        return owed.owed and owed.owes_any(set(practices))

    def _names_read_again(self, folder: Path) -> GraphRebuilt | None:
        """Read again what changed of the files the graph has read, and the files of names added since; open the graph
        by names again, and answer why, when it was opened for other practices or overlays, or holds no manifest."""
        graph = self._graph
        sources = GraphSources(graph)
        if graph.manifest is None:
            self.open_names(folder)
            return None
        gone = [str(folder) for folder in self._folders_named if not folder.is_dir()]
        if gone:
            self._folders_named = [folder for folder in self._folders_named if folder.is_dir()]
            self.refresh(gone, apart=False, checks=False)
        with WALKS.walked_once():
            names = {whole_path(path) for practice in graph.practices.chosen for path in practice.reading.files_of_names()}
        kept = [graph.manifest.project / name for name in graph.manifest.file_key.paths]
        check = graph.manifest.check(sources.key, sorted(names | {path for path in kept if path.exists()}))
        if check.manifest is None:
            self.open_names(folder)
            return check.rebuilt
        self._read_changed(check, False)
        self._names_held_again()
        return None

    def _names_held_again(self) -> None:
        """Hold the names the listed files of each practice give in their text as they are now
        (``PracticeReading.hold_names``), searching only those written, added, gone or listed since they were searched; a
        file the graph has read is none of them, since the read of what it changed says what it holds. A file whose names
        cannot be held keeps those held before, the others are held all the same, and the graph's chat is told of it once
        (``_names_held_of``)."""
        graph = self._graph
        with self.taken():
            changed_in, failed = [], {}
            for practice in graph.practices.chosen:
                reading = practice.reading
                changed = [file for file in reading.names_listed.changed() if not self.has_read(file)]
                if changed:
                    failed |= self._names_held_of(reading, changed)
                    reading.in_graph.put_in_source_order()
                    changed_in.append(practice)
            if changed_in:
                graph.build.changed()
                graph.practices.rebuild_trees(changed_in)
                self._folders_named = self._folders_held()
            new = sorted(file for file, why in failed.items() if self._names_not_listed.get(file) != why)
            self._names_not_listed = failed
        if new:
            graph.failures_told.names_not_listed([f"{file}: {failed[file]}" for file in new])

    def _names_held_of(self, reading: PracticeReading, files: list[Path]) -> dict[str, str]:
        """Hold the names files give, of reading's practice; why each file whose names cannot be held is not, by its path
        from the graph's folder. Such a file is listed again at the next call, and is found by holding each on its own."""
        try:
            reading.hold_names(files)
        except Exception as refused:  # noqa: BLE001 - whatever one file does, the names of the others are held
            if len(files) > 1:
                _LOG.warning("The names of %d files cannot be listed together, so each is listed on its own", len(files), exc_info=refused)
                return {file: why for each in files for file, why in self._names_held_of(reading, [each]).items()}
            return {next(iter(reading.in_graph.loading.from_root(files))): f"{type(refused).__name__}: {refused}"}
        reading.names_listed.note_held(files)
        return {}

    def _replayed_once(self, apart: bool) -> None:
        """The first time the graph holds the files as they are now, replay every change its Change Log keeps that an
        active format has not written (``Graph.replayed_from_log``), such as a change kept before a stopped server wrote
        it: the files hold each change their format has passed, and the graph read them as they are, so no change is
        made twice. A log that cannot be read refuses the load, and it is replayed again on the next.

        The practices whose changes wait are made current first, once, built where apart says, as the call that loads
        the graph builds: a call naming another practice, such as a UX screen's, checked only its own files. For a chat's
        call only the files those changes were made in are read now, and every other file of theirs changed since the
        graph was saved after it answers (``_read_now_or_later``): read first, they kept the first edit after a restart
        waiting over a minute on this repository (card 9eb5fa46b8a1). It waits
        for a change another call is making, rather than read the graph as last held, since the replay writes from it;
        the graph's reads are let go of before the replay, whose edits take the change log's turn and then the reads,
        as every edit takes them. The replay
        then runs against the graph as it holds them: each node it loads makes the graph current again (``current_of``),
        and on the replaying thread that reads nothing, so a log of many changes never reads the working copy again for
        each one, in this process, while the call that loaded the graph waits."""
        graph = self._graph
        if self._replayed or graph.scope.folder is None or not self.holds_whole_read:
            return
        # Set before the replay, whose node loads make the graph current again, so they do not replay it a second time.
        self._replayed = True
        try:
            for practice, files in graph.files_behind_on_log().items():
                if practice in graph.practices.roots_by_key:
                    self.made_current_waiting(apart, [practice], files)
            self._replaying_on = threading.current_thread()
            try:
                graph.replayed_from_log()
            finally:
                self._replaying_on = None
        except ChangeLogUnreadable:
            self._replayed = False
            raise

    @property
    def reads_some_first(self) -> bool:
        """Whether a whole read is under way that reads some practices first and the rest after (*ViewsFirst*): a call
        then waits on the graph's own reads for what it needs, the practices read first or the rest, never on the call or
        thread that began the read, which may go on long after the practices read first are held."""
        return self._views_first.under_way

    def shows_first(self, practices: list[str]) -> bool:
        """Whether the graph holds the practices keyed practices, read first by a whole read, while it reads the rest
        (*ViewsFirst*): a view drawn from them then draws nothing of the rest they link to."""
        return self._views_first.shows(practices)

    def after_rest(self, then: Callable[[], None]) -> None:
        """Call then once the whole read under way, which read some practices first, has read the rest, as a view drawn
        from those practices that also draws what they link to of the rest asks, to be drawn again with it. With no such
        read under way, as when the rest was read since the view was drawn, then is called at once on a thread of its
        own, since the caller is answering a call. A read of the rest that fails calls nothing: the graph is then stale,
        and the next view reads it whole."""
        if not self._views_first.after_rest(then):
            threading.Thread(target=then, name="after-rest-of-graph", daemon=True).start()

    def _read_first_or_waited(self, practices: list[str] | None) -> bool:
        """Whether the practices a call names, or draws when it names none, were all read first by a whole read under
        way, so the call reads the graph as it holds them (*ViewsFirst*): it waits, holding none of the graph's reads,
        until they are held. Any other call waits so until the rest is read, then makes the graph current as ever. A
        thread holding the reads already, as the check after an edit or a batch of edits does, waits for the rest alone,
        letting them go meanwhile (``_rest_waited_for``), unless the graph holds the practices it names: a batch naming
        Clean Engineering found its node on a graph holding Stories and UX alone and failed. The thread reading the
        practices first, or the rest, never waits here."""
        if not self.changing.is_held_here:
            self._views_first.wait(practices)
        elif not (practices is not None and self._views_first.shows(practices)):
            self._rest_waited_for()
        return practices is not None and self._views_first.shows(practices)

    def _made_current(self, apart: bool, practices: list[str] | None, files: list[Path] | None, drawn: list[str] | None = None) -> GraphRebuilt | None:
        """Make the graph current as ``current`` says. A call that took the graph's reads while a whole read that reads
        some practices first began, as one waiting while the files were hashed, lets them go and is answered as a call
        arriving then is (``_read_first_or_waited``), unless it held them already, when it waits for the rest unless it
        names only the practices read first. A call that began such a read itself
        is answered so too once the practices read first are held: at once when it names or draws only those, else once
        the rest is read, since a call naming no practice was answered a graph holding only Stories and UX."""
        if self._replaying_on is threading.current_thread():
            # A node the Change Log's replay loads: the replay runs against the graph as made current before it.
            return None
        held_before = self.changing.is_held_here
        while True:
            if self._read_first_or_waited(practices if practices is not None else drawn):
                return None
            if practices is not None and self.holds_checked(practices):
                # Objects loaded through the API from a graph already loaded and checked read no file: every edit changes
                # the nodes and writes the files from them, and files are read only on load, when a command asks for a
                # refresh, or when a view shows a file changed by hand (``read_changed_by_hand``). A graph held as it was
                # saved is checked once for each practice, every file of it.
                return None
            if self.changing.is_held_elsewhere and self.holds_whole_read:
                report_progress("Reading the graph as last held, while another call changes it")
                return None
            with self._taken_beside_views():
                if self._views_first.under_way and not held_before:
                    continue
                rebuilt = self._made_current_held(apart, practices, files, held_before)
            self._read_first_or_waited(practices if practices is not None else drawn)
            return rebuilt

    def _made_current_held(self, apart: bool, practices: list[str] | None, files: list[Path] | None, held_before: bool) -> GraphRebuilt | None:
        """``_made_current`` once the graph's reads are taken, by a call that held them before, as held_before says, or
        took them now."""
        graph = self._graph
        if graph.scope.folder is None or not graph.practices.held:
            return None
        self._choose_every_practice(graph.scope.folder)
        sources = GraphSources(graph)
        report_progress("Checking the files the graph was read from")
        rebuilt = self._stale_because or self._hold_manifest(sources.key)
        if rebuilt is None and practices is not None:
            # A practice held as it was saved is checked whole once, whatever files the view names.
            checks_every = bool(self._unchecked.intersection(practices))
            rebuilt = self._read_changed_of(practices, sources, apart, files, checks_every)
            if rebuilt is None:
                self._unchecked -= set(practices)
                return None
        check = None if rebuilt is not None else graph.manifest.check(sources.key, sources.files)
        if check is not None:
            rebuilt = check.rebuilt
        self._unchecked = set()
        if rebuilt is not None:
            self._rebuild(rebuilt, sources, check, apart, held_before)
            return rebuilt
        self._read_changed(check, apart)
        return None

    def read_changed_by_hand(self, files: list[Path]) -> bool:
        """Read again, with no rules, as a view's read runs none, each of files, the files a view shows, that changed by
        hand since the graph read it: its content no longer what the manifest keeps (``changed_since_read``), or, for a
        file the manifest never kept, on disk now at a place a chosen practice reads (``_created_since_read``), as a
        thin slice written beside a story map the graph read without one; whether any was. A person allowed to edit the
        story map by hand then sees the edit the next time the Story editor shows it, every other file staying as the
        graph holds it. An edit reads no file this way: it takes a hand edit as it writes, so a hand edit that
        conflicts with it is told. Nothing is read for a graph that holds no manifest, or while another call changes
        the graph: the next view reads it."""
        self.refused_once_let_go()
        manifest = self._graph.manifest
        if manifest is None or self.changing.is_held_elsewhere:
            return False
        key = manifest.file_key
        changed = [str(path) for path in files if key.changed_since_read(Path(path)) or self._created_since_read(key, Path(path))]
        if changed:
            self.refresh(changed, apart=False, checks=False)
        return bool(changed)

    def _created_since_read(self, key: FileKey, path: Path) -> bool:
        """Whether path is a file key never kept, on disk now, that a chosen practice may read (``may_read``, which each
        practice tells by the file's name and place): once read, the manifest keeps it, so this is asked again only of
        a file no practice reads (card 641b33513776)."""
        return key.added_since_read(path) and any(practice.reading.may_read([path]) for practice in self._graph.practices.chosen)

    @property
    def holds_whole_read(self) -> bool:
        """Whether the graph holds the whole working copy as some current read it, with the manifest of that read and
        no failed refresh since; never while the whole working copy is read again, which opens every practice empty
        before it reads, so a call reading it then would find none of its nodes; nor while it holds only the practices a
        whole read reads first (*ViewsFirst*). It says a node is found where it is, never that a rule looked at it: a
        graph opened by names holds the whole working copy with most files unread and no rule run, and a caller that
        says there is no violation asks its whole check instead (*WholeCheck*)."""
        graph = self._graph
        return graph.manifest is not None and graph.scope.over_whole and self._stale_because is None and not self._reading_whole and not self._views_first.under_way

    def _choose_every_practice(self, folder: Path) -> None:
        """Choose every practice the graph holds on folder, as a current graph reads them; a graph that held others, or
        held them on other roots, no longer holds what its manifest says."""
        graph = self._graph
        every = {practice: folder for practice in graph.practices.held.values()}
        wanted = {practice.key: whole_path(folder) for practice in every}
        if {key: whole_path(root) for key, root in graph.practices.roots_by_key.items()} != wanted:
            graph.manifest = None
            graph.practices.choose(every)

    def _hold_manifest(self, key: GraphKey) -> GraphRebuilt | None:
        """Make sure the graph holds the whole working copy with the manifest of what it was read from: as it does, or
        by holding the saved graph when that was made under key, as it was saved, with its rule results, so no rule runs
        on it. Why the whole graph is read again when it cannot."""
        graph = self._graph
        if graph.manifest is not None and graph.scope.over_whole:
            return None
        try:
            saved = graph.saved_file.kept_for(key)
        except SavedGraphUnusable as unusable:
            self._keep_stamps_of(unusable)
            return unusable.rebuilt
        report_progress("Loading the saved graph")
        graph.scope = LoadScope(graph.scope.folder)
        graph.practices.hold(saved.of_practices(list(graph.practices.roots_by_key)))
        self._take_manifest_of(saved)
        self._unchecked = set(graph.practices.roots_by_key)
        return None

    def _rebuild(self, rebuilt: GraphRebuilt, sources: GraphSources, check: ManifestCheck | None, apart: bool, held_before: bool) -> None:
        """Read the whole working copy again, saying why, and save it with the manifest of its files: the one the check
        made, or one made now, hashed before the read, so a file changed while it is read is found by the next check;
        the practices read first before the rest when ``_reads_views_first`` says, for a call that did not hold the
        graph's reads before, as held_before says."""
        graph = self._graph
        report_progress(rebuilt.progress)
        folder = graph.scope.folder
        graph.scope = LoadScope(folder)
        manifest = check.manifest if check is not None and check.manifest is not None else self._manifest_before_read(sources)
        if self._reads_views_first(apart, held_before):
            self._read_views_first(rebuilt, manifest)
            return
        self._read_whole(rebuilt, apart, manifest)

    def _read_changed_of(self, practices: list[str], sources: GraphSources, apart: bool, files: list[Path] | None = None, checks_every: bool = False) -> GraphRebuilt | None:
        """Read again the files the practices keyed practices read that changed since the manifest kept them, hashed
        before the read, running no rules on them, since a view of those practices shows no violations; why the whole graph is read again instead, when it was read from other practices, roots or
        overlays. The manifest keeps every other file as it was, and keeps those read, a file added since it was made
        too, so the next read of the practices does not find it added and read it again; a file it kept that is gone is
        read again too, so its nodes go, and the manifest no longer keeps it.

        A view names files, the files of the nodes it shows, and only those are checked, unless checks_every says the
        practices are held as they were saved and not checked since: every file of theirs is checked then. For a chat's
        call only the changed files among those it names are read now, and the others are read after it answers
        (*PutOffReads*), so a node load after a restart never waits on a worker reading what changed elsewhere while no
        server held the graph, which on a repository this size takes minutes (card b9893a823107)."""
        graph = self._graph
        reasons = sources.key.differences_from(graph.manifest.graph_key)
        if reasons:
            return GraphRebuilt.from_reasons(reasons)
        project = graph.manifest.project
        if files is not None and not checks_every:
            # A view checks only the files of the nodes it shows, as the Story UI shows the map's epics and stories.
            changed = graph.manifest.file_key.changed_among(files)
        else:
            listed = sources.files_of(practices)
            changed = [*graph.manifest.file_key.changed_among(listed), *graph.manifest.file_key.gone_outside(listed)]
        read, later = self._read_now_or_later(sources.read_by(practices, [project / name for name in changed]), files)
        if later:
            self.put_off.add([str(path) for path in later], checks=False)
        if read:
            # The refresh keeps it before it builds, which lets the graph's reads go while a worker builds: an edit made
            # meanwhile keeps the file it wrote in the same manifest.
            self._refresh([str(path) for path in read], BuildTask(BuildStep.REFRESH, apart=apart, checks=False), graph.manifest.read_with_added(read))
        return None

    def _read_now_or_later(self, changed: list[Path], named: list[Path] | None) -> tuple[list[Path], list[Path]]:
        """changed split into the files to read now and those to read after the call answers: for a chat's call that
        names files, those among named now and the rest later; every one now for a call that names none, or for no
        chat, as a spec's or a command's, whose next read must find them read."""
        if named is None or not answers_a_chat():
            return changed, []
        shown = {whole_path(path) for path in named}
        return [path for path in changed if whole_path(path) in shown], [path for path in changed if whole_path(path) not in shown]

    def _read_changed(self, check: ManifestCheck, apart: bool) -> None:
        """Read again the files check found changed, added, or removed, in one refresh whose save, with the manifest
        check made, is put off; with none, keep that manifest, whose times are the files' now, and read nothing. No rule
        runs on them: making the graph current is for showing it, and a validate runs the rules when a person asks, so
        a restart onto a few changed files does not hold the graph for the minutes the rules take."""
        files = check.files.files_to_read
        if not files:
            self._graph.manifest = check.manifest
            return
        project = check.manifest.project
        self._refresh([str(project / name) for name in files], BuildTask(BuildStep.REFRESH, apart=apart, checks=False, links_after=self._links_after(False)), check.manifest)
        self._owed_links_after_answer()

    @contextmanager
    def unchanging(self, practices: list[str] | None) -> Iterator[None]:
        """Keep every other call from changing what the graph holds while the block runs: the Change Log's turn, which
        each edit takes, then the graph's reads, which a refresh holds while it drops a file's nodes and reads them
        again, or takes its worker's answer, always taken in this order. A node tool finds its node, and an edit is made
        from finding its nodes to changing them, in such a block: the first story call after a restart, whose own
        thread read again a story test changed since, found the story with none of its scenarios, and was told the story
        is on no story map (card a8f3f31312ab). A refresh in a worker lets the reads go while the worker runs
        (``BuildTask.lets_reads_go``), and so does the read of the rest after the practices read first (*ViewsFirst*),
        so the block waits for no worker but one that reads the whole working copy before any view: an edit of a story
        or a screen, naming its practice among practices, the keys of the practices whose nodes the block reads or
        changes, is made on the practices read first, whose node it found once the graph held them, and the read of the
        rest reads its file again once its answer is taken (``_changed_since_read_again``), where it waited about 150 s
        for the rest on this repository (card 959d64528f45). A block naming another practice, or none, waits for the
        rest holding neither the turn nor the reads (``_rest_waited_for_holding_nothing``), so the edits that need not
        wait are made meanwhile: a batch naming Clean Engineering looked its node up on a graph holding none. Only a
        block inside one that holds the turn already waits holding it, with the reads let go
        (``_rest_waited_for_unless_shown``). A thread that holds the reads already, as an after-edit
        check does, waits for no turn: no edit is being made while it holds them, and an edit waiting for them may have
        the turn; naming no practice, it goes on as the block that took them decided.

        What the block changes is noted as made by the files of the nodes it touched (``GraphBuild.editing_in_place``), so
        the kept worker takes only those files' nodes for the next refresh, whichever practice's nodes were edited."""
        held_before = self.changing.is_held_here
        if held_before:
            with self._taken_beside_views():
                self._rest_waited_for_unless_shown(practices, held_before)
                with self._graph.build.editing_in_place():
                    yield
            return
        turn_held_before = self._graph.changes.holds_turn
        while True:
            if not turn_held_before:
                self._rest_waited_for_holding_nothing(practices)
                self._owed_links_made_holding_no_turn(practices)
            with self._graph.changes.taking_turns, self._taken_beside_views():
                if not turn_held_before and (self._waits_for_rest(practices) or self._owes_links_to_named(practices)):
                    # A whole read began, or a read left links owed, while this thread waited for the turn: the turn
                    # is let go for the wait, or for the links, too.
                    continue
                self._rest_waited_for_unless_shown(practices, held_before)
                if turn_held_before:
                    # An edit of a batch, which made the links it owed before it took its turn: only those a read inside
                    # the batch left owed since, on a practice it edits.
                    self._owed_links_made_for(practices)
                with self._graph.build.editing_in_place():
                    yield
                return

    @contextmanager
    def unchanging_after_answer(self, practices: list[str] | None) -> Iterator[None]:
        """``unchanging``, for the thread writing drawings after edits' answers, which holds the Change Log's turn as
        it writes each (*WritesAfterAnswer*): while another call holds the graph's reads it waits for them with the turn
        let go, so the edits behind it take the turn meanwhile. Holding the turn, it kept a batch of 12 edits waiting
        about 19 s while a put-off after-edit check held the reads (card 9eb5fa46b8a1). The reads are taken while the
        turn is held, as an edit takes them, so a free moment taken by an edit is waited for again."""
        while not self.changing.take_if_free():
            with self._graph.changes.turn_let_go(), self.changing:
                pass
        try:
            with self.unchanging(practices):
                yield
        finally:
            self.changing.release()

    def changed_in_place(self, files: list[Path], change: Callable[[], bool], practices: list[str] | None) -> bool:
        """Make change on what the graph holds, waiting while another call changes it, and when change says it made
        it, keep files, just written, as read as they are now, so the next current reads none of them again: change
        made on the graph what reading them would. Whether change was made; when it was not, files are left to be read.
        Files changed while another call's worker builds are read again once its answer is taken, since the answer was
        made from the graph before them (*ChangedMeanwhile*).

        The explorer trees are not placed for change: a node's parent and children place them as they are read
        (``Node.parent``), and a change that moves a node queues its practice's tree to be placed again, so an edit
        answers without placing every node of a practice it never reads the tree of. It is an edit of the nodes of
        practices, the keys of the practices whose nodes change makes, made beside the views while the rest of a whole
        read is read only when the graph holds them all, read first, as ``unchanging`` says."""
        held_before = self.changing.is_held_here
        with self._taken_beside_views():
            self._rest_waited_for_unless_shown(practices, held_before)
            since = self._graph.build.revision
            if not change():
                return False
            self._graph.build.changed_by(files, since)
            manifest = self._graph.manifest
            if manifest is not None:
                self._graph.manifest = manifest.read_with_added(files)
            self.changed_unsaved()
            return True

    def changed_unsaved(self) -> None:
        """The graph changed and its file does not hold the change: write it once the changes stop, or before the file
        is read (``saving``), when the graph holds the whole working copy as read, as a restarted server trusts."""
        if self.holds_whole_read and not self.opened_by_names:
            self.saving.add()

    @property
    def manifest_held(self) -> GraphManifest | None:
        """The graph's manifest as true to what the graph holds now: the files of each refresh under way, which keeps
        them as read before its worker has read them, kept as the manifest kept them before it (*ReadsAhead*), so a
        save while a worker reads, such as a catch-up's or a swapped-out server's, never tells the next server the graph
        holds files it does not (card 4f01d4c31b2c)."""
        return self._ahead.held(self._graph.manifest)

    def save_whole(self) -> None:
        """Write the graph to its JSON file with its manifest when it holds the whole working copy as read, and nothing
        when it holds less, or may hold half a failed refresh: a restarted server trusts what the file holds. A file a
        refresh under way reads is saved as the manifest kept it before (``manifest_held``)."""
        with self.taken():
            if self.holds_whole_read:
                self._graph.save_json()

    def refresh(self, paths: list[str], apart: bool, checks: bool = True) -> GraphLoaded:
        """Read again exactly the files at paths into the graph held in memory, running the rules on them unless checks
        is off, as for a view that shows no violations. On a graph opened by names a refresh that runs no rule, as an
        edit's read of the files it opens or writes for a chat's call, reads only the practices that may read them, and
        the links of the practices that read after those are made after the call answers (*LinksOwed*)."""
        with self.taken():
            loaded = self._refresh(paths, BuildTask(BuildStep.REFRESH, apart=apart, checks=checks, links_after=self._links_after(checks)))
            self._owed_links_after_answer()
            return loaded

    def _links_after(self, checks: bool) -> bool:
        """Whether a refresh running the rules as checks says reads only the practices its files name, the links of the
        rest made after the call answers: one for a chat's call on a graph opened by names that runs no rule, as an
        edit's read of the files it opens. Any other caller, such as a spec or a command, waits for its own read, so it
        reads every practice in one build."""
        return self.opened_by_names and not checks and answers_a_chat()

    def _owed_links_after_answer(self) -> None:
        """Have the links refreshes for edits owe made (*LinksOwed*): for a chat's call, on a thread of its own once the
        call lets the graph's reads go, giving way to every call waiting for them, so an edit answers without reading
        every practice that links to the file it opened (card 68a06042552d); for any other caller, such as a spec or a
        command, at once, so its next read finds every practice linked. Only a graph opened by names owes links. The
        build reads in this process, as every build of a graph opened by names does, so it lets no reads go while it
        runs (``BuildTask.lets_reads_go`` is for a worker's build): it gives way before it starts, and a call arriving
        during it waits for it, about 0.07 s on this repository."""
        if not self.opened_by_names:
            return
        owed = self._graph.build.links_owed
        if not owed.owed:
            return
        if not answers_a_chat():
            self._owed_links_made()
            return
        if owed.starts_thread():
            threading.Thread(target=self._owed_links_made_in_background, name="links owed after an edit's answer", daemon=True).start()

    def _owed_links_made_in_background(self) -> None:
        """Make the links owed, in the background (``in_background``), once no call waits for the graph's reads; a graph
        let go of meanwhile owes nothing any more."""
        try:
            with BACKGROUND_RUNS.running("links owed, linking the practices an edit's read left to what it read"), self.in_background(), self.taken():
                self.give_way()
                self._owed_links_made()
        except GraphLetGo:
            self._graph.build.links_owed.dropped()

    def _owed_links_made(self) -> None:
        """Read again, in one build over the files the refreshes for edits read, every practice that owes its links
        (*LinksOwed*, ``BuildStep.LINK``), running no rule, holding the graph's reads. None owing, as on any graph not
        opened by names, nothing is read. A build that fails puts the graph's scope back and owes nothing any more: it
        marks the graph stale (``_build_or_mark_stale``), so the next read reads it whole, every practice linked."""
        graph = self._graph
        if not self.opened_by_names or not graph.build.links_owed.owed:
            return
        owed = graph.build.links_owed
        scope = graph.scope
        try:
            graph.scope = graph.scope.refreshing([str(path) for path in owed.files])
            self._build_or_mark_stale(BuildTask(BuildStep.LINK, checks=False))
        finally:
            # The scope of the read the caller made stays the graph's, as a call naming DDD after an edit reads it.
            graph.scope = scope
            owed.settled()

    def _owed_links_made_for(self, practices: list[str] | None) -> None:
        """Make the links owed first (``_owed_links_made``) for an edit of the nodes of practices when one of them owes
        them (``_owes_links_to``); an edit naming none goes on as the block holding the graph's reads decided."""
        if self._owes_links_to_named(practices):
            self._owed_links_made()

    def _owes_links_to_named(self, practices: list[str] | None) -> bool:
        """Whether an edit naming practices owes their links first (``_owes_links_to``); one naming none never does."""
        return practices is not None and self._owes_links_to(practices)

    def _owed_links_made_holding_no_turn(self, practices: list[str] | None) -> None:
        """Make the links an edit of the nodes of practices owes (``_owed_links_made_for``) before it takes the Change
        Log's turn, holding only the graph's reads: made inside the turn, the build kept every other edit waiting for it
        (the review of 44d0f8eac). The thread writing drawings after an edit's answer, which holds the turn and the
        reads already, makes none: its node was edited already."""
        if self._owes_links_to_named(practices):
            with self.taken():
                self._owed_links_made_for(practices)

    def catch_up(self) -> None:
        """After a restart, read every file changed since the graph was saved, in every practice, after this call
        answers (*PutOffReads*, no rules run on them), a batch at a time, giving way to the calls waiting for the graph,
        then save the graph, so the next restart catches up only what changed after it (card 01e03b756548), and run the
        rules those reads, and those the saved graph had not yet run, a batch at a time (``run_rules_batch_not_yet_run``), even with no file changed. A graph held
        as it was saved is otherwise made current only for the practice a view or a node load names, and its saved file
        written only as the server's process ends, which a swap cut short: the main session's file was hours and 241
        files behind, and every restart, and every check after it, read them again. Only for a chat's call, whose reads
        go to a worker; nothing for a graph that does not hold the whole working copy, or whose saved graph cannot be
        compared with the working copy, which the next ``current`` then reads whole, saying why."""
        if self.opened_by_names:
            return
        if not answers_a_chat():
            return
        graph = self._graph
        with self.taken():
            if graph.scope.folder is None or not self.holds_whole_read:
                return
            self._choose_every_practice(graph.scope.folder)
            if not self.holds_whole_read:
                return
            sources = GraphSources(graph)
            check = graph.manifest.check(sources.key, sources.files)
            if check.rebuilt is not None:
                return
            changed = [str(check.manifest.project / name) for name in check.files.files_to_read]
            has_not_run = self._has_rules_not_run()
        if changed or has_not_run:
            self.put_off.add(changed, checks=False, saves=True)

    def run_rules_batch_not_yet_run(self, apart: bool = True) -> bool:
        """Run the next batch of the rules the graph's refreshes that ran none have not yet run (*RulesNotRun*, *RulesBatchNotYetRun*), in the
        graph's worker unless apart is off, as a refresh of no files that runs the rules: one check over the whole of a
        practice whose reads those refreshes changed, or the node rules of a few hundred nodes they reached, as the next
        refresh with the rules would. A catch-up after a restart runs them a batch at a time once it has read its files
        (*PutOffReads*), in the background, giving way between batches to the calls waiting for the graph: the first
        edit after a restart ran every node of 26 000 the catch-up reached (card b0242b16771f), and a running of all of
        it in one refresh held the graph's worker a minute, so a check arriving meanwhile waited it out (card
        c62eddea46ce). Whether it ran a batch: none for a graph that has no rule not yet run, does not hold the whole working copy
        as read, or whose batch stayed not yet run, as a build that failed leaves it, so the running never goes on for ever."""
        graph = self._graph
        with self.taken():
            if not self.holds_whole_read:
                return False
            rules_batch = RulesBatchNotYetRun.from_rules_not_run(self._roots_opened(), self._whole_checks_opened(), self._batch_sizes)
            if rules_batch is None:
                return False
            started = time.monotonic()
            self._rules_batch_run(rules_batch, apart)
            ran = RulesBatchNotYetRun.from_rules_not_run(self._roots_opened(), self._whole_checks_opened(), self._batch_sizes) != rules_batch
            self._batch_sizes.took(rules_batch, time.monotonic() - started)
            return ran

    def _rules_batch_run(self, rules_batch: RulesBatchNotYetRun, apart: bool) -> None:
        """Run rules_batch as a refresh of no files that runs the rules, then read again what another call changed
        meanwhile."""
        graph = self._graph
        report_progress(f"Running the rules not yet run, {rules_batch.practice}")
        graph.scope = graph.scope.refreshing([])
        task = BuildTask(BuildStep.REFRESH, apart=apart, checks=True, stays_apart=True, rules_batch=rules_batch)
        self._build_or_mark_stale(task)
        self.changed_unsaved()
        while again := sorted(str(file) for file in graph.build.read_again_after_build()):
            self._refreshed_once(again, task.reading_again())

    def _has_rules_not_run(self) -> bool:
        """Whether the rules of a practice the graph holds open have not yet run its refreshes that ran none (*RulesNotRun*)."""
        return any(RulesNotRun(root).any_not_run for root in self._roots_opened().values())

    def _whole_checks_opened(self) -> dict[str, frozenset[str]]:
        """The slugs of the checks over the whole practice of each practice the graph holds open, by the practice's key:
        what a batch of a catch-up runs of the rules not yet run by name."""
        return {
            key: frozenset(slug for slug, check in practice.reading.checks().items() if check.checks_whole_practice)
            for key, practice in self._graph.practices.opened.items()
        }

    def _roots_opened(self) -> dict[str, Node]:
        """The root of each practice the graph holds open, by the practice's key, which keeps what its rules have not yet run."""
        return {key: practice.reading.in_graph.root for key, practice in self._graph.practices.opened.items()}

    def tell_no_space(self, refused: OSError, retry_seconds: float) -> None:
        """Tell the graph's chat (``Graph.failures_told``) that its reads in the background could not write a file for
        lack of space, as refused says, and that they try again every retry_seconds (*PutOffReads*)."""
        file = refused.filename or "a file"
        self._graph.failures_told.no_space(
            f"The graph's reads in the background could not write {file}: {refused.strerror}. "
            f"What they read is kept, and they try again every {retry_seconds:g} seconds: free space on that drive.")

    def save_caught_up(self) -> None:
        """Write the graph to its file as far as a catch-up has read, once it has read every file it put off and every
        few minutes before (*PutOffReads*), after giving way to the calls waiting for the graph. A build another call
        runs in a worker meanwhile does not hold it back: the files that build reads are saved as they were before it
        (``manifest_held``). It is a run in the background (``BACKGROUND_RUNS``), since writing a whole graph takes a
        few seconds of Python, and it gives way to calls: a call that waits for the graph meanwhile stops the save, which
        writes nothing and starts again once no call waits (*SaveTurns*), since the 3 to 7 s it holds the graph's reads
        kept a check arriving meanwhile waiting 17 s (card c62eddea46ce). The graph's kept worker writes it instead
        when it can hold what the graph holds (``_saved_by_worker``): written here, this repository's 245 MB graph took
        the interpreter 7 s, twice in each catch-up, while every call beside it, board.overview and a ping among them,
        waited for the interpreter (card a173d234a52f)."""
        self._landed_kept()
        with BACKGROUND_RUNS.running("saving the graph caught up after a restart"), SAVE_TURNS.giving_way_while(lambda: self.must_give_way):
            while True:
                self.give_way()
                try:
                    if not self._saved_by_worker():
                        self.saving.wait_until_saved()
                    return
                except SaveGaveWay:
                    continue

    def _saved_by_worker(self) -> bool:
        """Whether the graph's file holds every change once its kept worker has saved it (``GraphBuild.saved_by_worker``):
        at once when nothing waits to be saved; never for a graph that does not hold the whole working copy as read,
        whose file a restarted server would trust, nor for one changed by something no file read again accounts for,
        which this process then writes."""
        if not self.saving.is_waiting:
            return True
        with self.taken():
            return self.holds_whole_read and self._graph.build.saved_by_worker()

    @contextmanager
    def in_background(self) -> Iterator[None]:
        """Run this thread's reads in the background while inside, as a catch-up's and a worker's warm are: they give
        way to every call waiting for the graph's reads or its worker (``give_way``, ``must_give_way``)."""
        thread = threading.get_ident()
        with self._background_guard:
            self._background[thread] = self._background.get(thread, 0) + 1
        try:
            yield
        finally:
            with self._background_guard:
                self._background[thread] -= 1
                if not self._background[thread]:
                    del self._background[thread]

    @property
    def must_give_way(self) -> bool:
        """Whether this thread runs its reads in the background and a call waits now for the graph's reads or its
        worker: a thread that is not run in the background, other runs in the background left out, since two of them
        giving way to each other would take turns for ever."""
        background = self._in_background
        return threading.get_ident() in background and bool((self.changing.waiters | self._graph.build.worker_waiters) - background)

    @property
    def _in_background(self) -> set[int]:
        with self._background_guard:
            return set(self._background)

    def give_way(self) -> None:
        """On a thread whose reads run in the background, let the graph's reads go while a call waits for them or for
        the graph's worker (``must_give_way``), and take them back once none does: a call that waited behind a restart's
        whole catch-up waited minutes (card 01e03b756548). Nothing on any other thread."""
        if not self.must_give_way:
            return
        with self.changing.let_go(), THREAD_WAITS.waiting():
            while self.must_give_way:
                time.sleep(_GIVE_WAY_LOOK_SECONDS)

    def read_put_off(self, paths: list[str], checks: bool) -> GraphLoaded:
        """Read again the files at paths a chat's call put off until after it answered (*PutOffReads*), running the
        rules on them when checks is on, in a worker however few they are, which builds with the graph's reads let go of
        (``BuildTask.lets_reads_go``): the call that put them off and the next ones read and change the graph meanwhile
        rather than wait out the build, and a file one changes meanwhile is read again once the answer is taken. One
        story test read in the server's own process took its interpreter for 17 s (card a8f3f31312ab)."""
        with self.taken():
            return self._refresh(paths, BuildTask(BuildStep.REFRESH, apart=True, checks=checks, stays_apart=True))

    def holds_none_of(self, files: list[str | Path]) -> bool:
        """Whether a refresh of files, each absolute or from the graph's folder as a refresh names them, would give the graph nothing, so a caller that only reads what the
        graph holds of them need not wait on one, which for a chat's call is a build in a worker (card 16954ff0f043):
        the graph holds the whole working copy, is not stale, holds no node read from any of them, and has read each as
        it is now, or no practice reads it. A file a practice may read that the graph's manifest does not keep as it is
        now, such as one written since outside CDD or one put off to read later, may give a node, so then it says no."""
        self.refused_once_let_go()
        graph = self._graph
        if not files or graph.scope.folder is None or not graph.scope.over_whole or self._stale_because is not None:
            return False
        resolved = [whole_path(graph.scope.folder / file) for file in files]
        opened = list(graph.practices.opened.values())
        if any(practice.reading.in_graph.loading.holds_any_of(resolved) for practice in opened):
            return False
        return all(self._read_as_is(file, opened) for file in resolved)

    def _read_as_is(self, file: Path, opened: list[PracticeGuidance]) -> bool:
        """Whether the graph read file as it is now, or no practice of opened reads it; never for a file that is gone,
        which a refresh reads again in every practice."""
        if not file.exists():
            return False
        manifest = self._graph.manifest
        if manifest is not None and manifest.file_key.keeps_as_is(file):
            return True
        return not any(practice.reading.may_read([file]) for practice in opened)

    def read_later(self, paths: list[str]) -> None:
        """Read exactly the files at paths into the graph, as a refresh does, for a call that found the graph had not
        read them, such as a file listing. A chat's call, which the cdd server answers, answers from what the graph
        holds now and the files are read after it, in a worker process (``put_off``), so the server never holds a chat
        waiting on the read. A call answered in this process for no chat, such as a spec's or a command's, reads them
        now: no other chat waits on it, and its next read finds them read rather than half read."""
        self.refused_once_let_go()
        if answers_a_chat():
            self.put_off.add(paths)
            return
        self.refresh(paths, apart=False)

    def hold_whole(self, apart: bool = False) -> None:
        """Make sure the whole working copy is held across every practice with its rules run, as a validate asks: it
        judges links across practices, which a graph holding only some files cannot. A graph opened by names has its
        whole check hold it (*WholeCheck*), for ``refreshed`` to read; any other holds it itself."""
        if self.opened_by_names:
            self.whole_check.held(apart)
            return
        self._whole_held(apart)

    def broken_in(self, file: Path) -> BrokenInFile:
        """What every rule, those that link files and practices too, finds broken in file, for a caller that shows it: asked
        of the whole check of a graph opened by names (*WholeCheck*), and of any other graph itself."""
        return self.whole_check.broken_in(file, answers_a_chat()) if self.opened_by_names else BrokenInFile.in_graph(self._graph, file)

    def made_whole(self, apart: bool) -> None:
        """Make this graph, the one a whole check reads, hold every file as it is now with every rule run, however many
        changed since it was saved. Its reads are held throughout, so a chat's call waits for the whole rather than be
        answered once the practices a view reads first are held (``_reads_views_first``). A result another code made is
        found again, with no file read again (*RulesCode*)."""
        with self.taken():
            read_again = self._made_current(apart, None, None) is not None
            made_by = RULES_CODE.with_choices_of(self._graph.patterns_project or self._graph.scope.folder)
            if not read_again:
                self._forget_rules_run_by_other_than(made_by)
            while self.run_rules_batch_not_yet_run(apart):
                self.give_way()
            self._keep_rules_made_by(made_by)

    def checked_at(self, paths: list[str], practices: list[str] | None, checked: Path | None, apart: bool) -> int:
        """Write at checked, when the caller reads a document, the nodes of this graph, the one a whole check reads,
        read from the files and folders at paths, with every broken rule of practices, by their keys, or of every
        practice, found in them as they read now.
        The changed files that bear on them are read again first (*ChangedUses*), then each check those practices make
        over the whole of them runs where it has not yet run on what was read, and their node rules on the nodes written.
        Answers how many other changed files were left as they were read before, for the check that needs them to read:
        read after the answer, they kept the server's one interpreter at work for half an hour after each validate, and
        an edit beside them took 22 s (card 33c0429ed024). None is left when the whole is read (``made_whole``): for a call
        that answers no chat, whose next read must find it read, for paths that hold more than ``FILES_READ_AROUND``, and
        for a graph that cannot be held as it was saved."""
        with self.taken():
            changed = None if not answers_a_chat() else self._changed_since_held()
            named = self.files_at(paths, changed or [])
            if changed is None or len(named) > FILES_READ_AROUND:
                self.made_whole(apart)
                changed = now = []
            else:
                now = ChangedUses(self._graph, named).bearing_on_named(changed)
                self._read_around(now, paths, practices, apart)
            if checked is not None:
                CheckedFiles(paths, checked).write(self._graph)
            return len(set(changed) - set(now))

    def _changed_since_held(self) -> list[str] | None:
        """The files changed, added or gone since this graph read them, each by its path from the project; none when the
        whole has to be read again, since no graph of it is held or saved. However many they are, reading those that bear on
        the files a check names is quicker than reading the whole, which a server does while every call beside it waits."""
        self._choose_every_practice(Path(self._graph.scope.folder))
        sources = GraphSources(self._graph)
        if self._stale_because is not None or self._hold_manifest(sources.key) is not None:
            return None
        check = self._graph.manifest.check(sources.key, sources.files)
        return None if check.files is None else sorted(check.files.files_to_read)

    def files_at(self, paths: list[str], changed: list[str] = []) -> list[Path]:
        """The files the graph has read at paths, each a file or a folder, with those of changed, files it has yet to read."""
        folder = Path(self._graph.folder)
        tops = [whole_path(folder / path) for path in paths]
        read = [self._graph.manifest.project / name for name in {*self._graph.manifest.file_key.names, *changed}] if self._graph.manifest else []
        return [file for file in read if any(file == top or top in file.parents for top in tops)]

    def _read_around(self, names: list[str], paths: list[str], practices: list[str] | None, apart: bool) -> None:
        """Read again the files of names, then run the rules of practices the nodes at paths are judged by and that have
        not yet run."""
        files = [str(self._graph.manifest.project / name) for name in names]
        self._forget_rules_run_by_other_than(RULES_CODE.with_choices_of(self._graph.patterns_project or self._graph.scope.folder))
        if files:
            self._refresh(files, BuildTask(BuildStep.REFRESH, apart=apart, checks=False))
        kept = SavedFiles(paths)
        opened = {key: practice for key, practice in self._graph.practices.opened.items() if practices is None or key in practices}
        kept.survey([practice.reading.in_graph for practice in opened.values()])
        for key, practice in opened.items():
            not_run = RulesNotRun(practice.reading.in_graph.root)
            checks = not_run.checks & self._whole_checks_opened()[key]
            nodes_not_run = not_run.nodes
            nodes = frozenset(node.node_id for node in practice.reading.in_graph.nodes() if node.node_id in nodes_not_run and kept.reads(node)) if nodes_not_run else frozenset()
            if checks or nodes:
                self._rules_batch_run(RulesBatchNotYetRun("batch", key, nodes=nodes, checks=checks), apart)

    def _forget_rules_run_by_other_than(self, code: str) -> None:
        """Have every rule of each practice whose results another code made run again, on what it reads now: what is left
        of them is kept as not yet run, and the results from now on as made by code."""
        whole_checks = self._whole_checks_opened()
        for key, practice in self._graph.practices.opened.items():
            in_graph = practice.reading.in_graph
            not_run = RulesNotRun(in_graph.root)
            if not_run.made_by != code:
                practice.reading.forget_measures()
                not_run.add(set(whole_checks[key]), {node.node_id for node in in_graph.nodes()})
                not_run.keep_made_by(code)
                self.changed_unsaved()

    def _keep_rules_made_by(self, code: str) -> None:
        """Keep that every rule of each practice has run, by code, for the next whole check, in this process or the next."""
        kept = [RulesNotRun(root) for root in self._roots_opened().values()]
        if any(not_run.made_by != code for not_run in kept):
            for not_run in kept:
                not_run.keep_made_by(code)
            self.changed_unsaved()

    def _whole_held(self, apart: bool) -> None:
        """Make sure the graph holds the whole working copy as some read left it, reading it, or the saved graph when
        that holds it, when it does not yet; a whole read under way that read some practices first is waited for as the
        graph's reads are taken (``taken``), which lets them go meanwhile for a caller that held them already."""
        graph = self._graph
        with self.taken():
            if graph.scope.folder is None or (graph.scope.over_whole and self._stale_because is None):
                return
            graph.scope = LoadScope(graph.scope.folder)
            self.load(False, apart)

    def read_whole(self, read: Callable[[Graph], Read], apart: bool = False) -> Read:
        """What read answers from the graph holding the whole working copy. A graph that holds it already is read as it
        is, between a build's changes: a build changes the graph only as it takes its worker's answer, never while the
        worker runs, so the read does not wait the minutes another call's build, such as a validate's, takes (#137). A
        graph that does not hold it yet, or is stale, is read whole first, in its turn, and one read whole with some
        practices first is waited for as ``_whole_held`` takes the graph's reads (``taken``), never while this thread
        holds them, since the read of the rest takes them to take its answer. A graph opened by names is read as it is:
        read opens the files it needs, and may not take no violation for none there."""
        self.refused_once_let_go()
        graph = self._graph
        if graph.scope.folder is None or not graph.scope.over_whole or self._stale_because is not None or self._views_first.under_way:
            self._whole_held(apart)
        with SERVER_TURN:
            return read(graph)

    def read_held(self, read: Callable[[Graph], Read]) -> Read | None:
        """What read answers from the graph as this process holds it, between a build's changes, when it holds the whole
        working copy as a current read left it (``holds_whole_read``); none when it does not, so the caller reads the
        graph's saved file instead, without this call reading anything. The saved file holds what this graph holds,
        since a read of it first writes the changes the graph keeps unsaved (*UnsavedGraphs*), so a validate of the
        session's graph reads it here: writing and parsing a saved graph of two hundred megabytes took about three
        seconds of a five-second validate on this repository (card 2f5349326f11). A graph opened by names writes no
        saved file and has run no rule, so its whole check answers (``WholeCheck.read_saved``)."""
        self.refused_once_let_go()
        if self.opened_by_names:
            return self.whole_check.read_saved(read, answers_a_chat())
        if not self.holds_whole_read:
            return None
        with SERVER_TURN:
            return read(self._graph) if self.holds_whole_read else None

    def refreshed(self, paths: list[str], checked: Path, apart: bool = False, joins: bool = False, practices: list[str] | None = None) -> int:
        """Refresh the graph with exactly the files at paths and write the nodes read from them, as they save, at
        checked, as one change: no other call's load or refresh comes between the two, so a call that checks the files
        it names sees the graph its own refresh left, whatever other calls in the session do at the same time. The build
        writes them, in its worker when apart, so the server answering chats never serialises them.

        A refresh that joins, as the check after each edit asks, joins the refreshes waiting for the graph that join
        too (``JoinedRefresh``): the first of them to take the graph refreshes every waiting one's files in one build and
        writes each one's own nodes at its own checked file, so a burst of edits that arrive while another refresh runs
        costs one more build, not one for each edit (defect #129). A check waits for the graph's worker before it takes
        the graph, still open to join, since a check's build lets the graph go while its worker runs and each check
        that arrived behind it would otherwise queue a build of its own (#196). Its worker builds with the graph's
        reads let go of (``BuildTask.lets_reads_go``), so every tool call reads and changes the graph meanwhile rather
        than wait out the build: the worker writes the checked file from the graph it built, which holds the files as
        the refresh read them, and when another call changed the graph meanwhile the refreshed files are read again
        once the answer is taken, since the answer was made from the graph before that change. A check that joined a
        refresh another check carries out waits for its answer with the reads let go, however many times it holds them,
        as a session's check of a changed artifact holds them for its whole check: the check carrying it out takes the
        reads back once its worker answers, and waited for ever behind the check waiting on it (card 9dff947f583e).

        A refresh that joins runs in the background (``in_background``): it reads its files with no rule run, then runs
        their rules a step at a time (``_read_then_ruled``, *RulesLeft*), giving way before it starts and before each
        step to every call waiting for the graph's reads, so an edit goes ahead of after-edit checks rather than wait
        out a whole check, about 24 s each on the cdd server's graph (card 9eb5fa46b8a1). A call arriving during one
        step, such as the TDD overlay's read, waits for that step.

        On a graph opened by names, a refresh that joins reads and checks its files in that graph, against what it has
        read; one that does not asks for a whole check, so its whole check's graph reads them, for the rules of practices
        alone when the call judges no other (``WholeCheck.checked_at``). Answers how many files changed since the last check
        were left out of it; none for any other refresh."""
        if not joins and self.opened_by_names:
            left = self.whole_check.checked_at(paths, practices, checked, apart)
            self._take_checked(paths)
            return left
        if not joins:
            with self.taken():
                self._refresh(paths, BuildTask(BuildStep.REFRESH, checked=CheckedFiles(paths, checked), apart=apart))
            return 0
        joined = self._join(CheckedFiles(paths, checked, edited_only=True), apart)
        self._graph.build.wait_for_worker()
        with self.in_background(), self.taken():
            self.give_way()
            self._carry_out_joined(joined)
        self._answered_with_reads_let_go(joined)
        return 0

    def _take_checked(self, paths: list[str]) -> None:
        """Have this graph, opened by names, hold what its whole check found in the files at paths, and in every other file
        it has read: those of paths it read and that changed since are read again, as a validate of a file mended by hand
        finds them, and the first ``FILES_OPENED_AT_ONCE`` are opened for it, as a view of them is: those paths name, then
        those under its folders a rule is broken in."""
        folder = Path(self._graph.folder)
        named = [folder / path for path in paths if (folder / path).is_file()]
        self.open_files([*named, *self.whole_check.broken_under(paths)][:FILES_OPENED_AT_ONCE])
        with self.taken():
            changed = [str(file) for file in self.files_at(paths) if self._graph.manifest.file_key.changed_since_read(file)]
            if changed:
                self.refresh(changed, apart=False, checks=False)
            self.whole_check.tell_names(paths)

    def _answered_with_reads_let_go(self, joined: JoinedRefresh) -> None:
        """Wait for joined to answer, letting the reads go while it has not: the check carrying it out takes them back
        once its worker answers. A check whose own refresh answered it keeps them, so no other call takes the graph
        before the check ends (#135)."""
        if joined.is_answered:
            joined.answer()
            return
        with self.changing.let_go():
            joined.answer()

    def warm_worker(self) -> None:
        """Have the graph's kept worker hold the graph and read again, running the rules, the file each open practice
        warms its caches with that the working copy wrote last (Clean Engineering's newest code file), each in a refresh
        of its own, as the check after an edit reads its file:
        only while the graph stands on its saved file, as a start opens it, and holds the whole working copy, so no
        build has given the worker the graph yet. The first check after a start otherwise made the worker's graph from
        the saved file and read with every cache cold, about 13 s on this repository against about 3 s for the check
        after it (card 2f5349326f11). Each refresh lets the graph's reads go while the worker reads, as a check does, so
        every call reads and changes the graph meanwhile, and a check that arrives between two of them is carried out
        between them. The warm runs in the background (``in_background``): a call waiting for the graph's worker takes it
        before the next refresh of the warm."""
        if self.opened_by_names:
            return
        with self.taken():
            if not self.holds_whole_read or not self._graph.build.stands_on_saved_file:
                return
            manifest, opened = self._graph.manifest, list(self._graph.practices.opened.values())
        # Chosen without holding the graph's reads: asking each practice of each file written last whether it may read it
        # takes a few tenths of a second on this repository, which every call waiting for the graph would wait out.
        with self.in_background():
            for file in self._written_last_by_practice(manifest, opened):
                with self.taken():
                    self._refresh([str(file)], BuildTask(BuildStep.REFRESH, apart=True, warms=True, rules_batch=RULES_OF_READ_FILES_NOT_YET_RUN))

    @staticmethod
    def _written_last_by_practice(manifest: GraphManifest, opened: list[PracticeGuidance]) -> list[Path]:
        """The file each practice of opened warms its caches with (``PracticeReading.warms_caches_with``) that manifest
        says was written last, each once, the one written last first: the file a person is working on is the one checked
        next."""
        left = list(opened)
        files: list[Path] = []
        for file in manifest.file_key.written_last_first():
            reading = [practice for practice in left if practice.reading.warms_caches_with(file)]
            if reading:
                files.append(file)
                left = [practice for practice in left if practice not in reading]
            if not left:
                break
        return files

    def _join(self, checked: CheckedFiles, apart: bool) -> JoinedRefresh:
        """The joined refresh waiting for the graph, built where apart says, with checked added to it; a new one when
        none waits."""
        with self._joining:
            joined = self._waiting.setdefault(apart, JoinedRefresh(apart))
            joined.checks.append(checked)
            return joined

    def _carry_out_joined(self, joined: JoinedRefresh) -> None:
        """Carry out joined, unless a refresh that joined it already has: one refresh of every waiting check's files,
        then each check's own nodes written at its file. A refresh that arrives from now on waits for the next one. On a
        stale graph it refreshes just those files and leaves the graph stale: an after-edit check never reads the whole
        working copy, which takes minutes, and a whole read that failed is not started again by every edit (#135)."""
        with self._joining:
            if joined.taken:
                return
            joined.taken = True
            if self._waiting.get(joined.apart) is joined:
                del self._waiting[joined.apart]
        try:
            self._read_then_ruled(joined.paths, joined.apart)
            for check in joined.checks:
                check.write(self._graph)
        except Exception as failure:
            joined.failure = failure
        finally:
            joined.answered()

    def _read_then_ruled(self, paths: list[str], apart: bool) -> None:
        """Read the files at paths again with no rule run, then run their rules a step at a time (``_rules_left_run``),
        as an after-edit check's refresh does: an edit waits out the read of the files, not the rules too, which took
        about 24 s on the cdd server's graph while every edit arriving meanwhile waited (card 9eb5fa46b8a1). Files the
        graph holds as they are, checked, are neither read nor checked again (*RefreshedFiles*). A batch's writes held in
        memory are written first, since whether the files are as the graph holds them is read from disk: a batch's edit
        was otherwise answered checked with its rules never run (the review of 003d555dc)."""
        graph = self._graph
        graph.file_texts.write_held()
        if self._holds_checked_as_they_are(paths):
            return
        with graph.build.rules_left_kept() as left:
            self._refresh(paths, BuildTask(BuildStep.REFRESH, apart=apart, checks=False), keeps_stale=True)
        self._rules_left_run(paths, left, apart)

    def _holds_checked_as_they_are(self, paths: list[str]) -> bool:
        """Whether the graph's last refresh read exactly the files at paths, with those read with them, as they are now,
        and ran their rules, with nothing changed since (*RefreshedFiles*)."""
        graph = self._graph
        scope = graph.scope.refreshing(paths)
        if not scope.named or not graph.practices.chosen:
            return False
        return self._refreshed.hold(scope.also_naming(self._read_with(scope.named)).named or [], graph.build.revision)

    def _rules_left_run(self, paths: list[str], left: RulesLeft, apart: bool) -> None:
        """Run the rules the read of the files at paths left not run (*RulesLeft*), a build of the rules step at a time,
        each stopping before its next step while a call waits for the graph's reads, which are given way to before each
        build (``give_way``), as this thread runs its reads in the background (``refreshed``). Each build names the
        files again, since a call given way to may have refreshed others, and puts the graph's scope back once it ends,
        as the read for the link step does (``_owed_links_made``). What the steps ran is kept to be saved however the
        stage ends: a call given way to that leaves the files out of the graph's folder ends it, and so does a step that
        fails (``_rules_step_run``)."""
        graph = self._graph
        try:
            while not left.finished:
                self.give_way()
                scope = graph.scope.refreshing(paths)
                if not scope.named or not graph.practices.chosen:
                    return
                self._rules_step_run(scope.also_naming(self._read_with(scope.named)), left, apart)
        finally:
            self.changed_unsaved()

    def _rules_step_run(self, scope: LoadScope, left: RulesLeft, apart: bool) -> None:
        """Build the next steps of the rules stage over scope until a call waits for the graph's reads (*RulesLeft*),
        with the graph's scope put back once the build ends. A step that fails leaves the files as read and the graph
        not stale, since the read before it held them whole; the rules it did not run stay not run for the next check
        or the catch-up (``PracticeRuleRun.check``), and the failure is passed on to the check."""
        graph = self._graph
        before = graph.scope
        graph.scope = scope
        since = graph.build.revision
        try:
            self._build_or_mark_stale(BuildTask(BuildStep.RULES, apart=apart, rules_left=left))
        finally:
            graph.scope = before
        self._refreshed.ruled(since, graph.build.revision, left.finished)

    def apply_overlays(self, overlays: list[str], apart: bool) -> Graph:
        """Apply pattern overlays and, when a folder is open with practices chosen, load it again with them, by names where
        it was opened by names; answer the graph, which now applies them."""
        graph = self._graph
        with self.taken():
            graph.overlays = list(overlays or [])
            if self.opened_by_names:
                self.open_names(graph.scope.folder)
            elif graph.scope.folder is not None and graph.practices.chosen:
                graph.scope = LoadScope(graph.scope.folder)
                self.load(False, apart)
        return graph

    def made_current_waiting(self, apart: bool, practices: list[str], files: list[Path] | None) -> None:
        """Make the graph current for practices as ``current`` does, waiting for a change another call is making rather
        than read the graph as last held, since what follows writes from it."""
        with self.taken():
            self._made_current(apart, practices, files)

    def holds_checked(self, practices: list[str]) -> bool:
        """Whether the graph holds the whole working copy as read, with every file of practices checked since it was
        opened on its saved graph, so loading a node of theirs reads no file."""
        return self.holds_whole_read and not self._unchecked.intersection(practices)

    def _read_named(self, progress: str, apart: bool) -> int:
        """Build each chosen practice from only the files the graph's scope names, as they are now, and run its rules on
        them, telling the caller progress first; answer how many files were read."""
        graph = self._graph
        report_progress(progress)
        graph.practices.open_chosen()
        graph.manifest = None
        graph.build.run(BuildTask(BuildStep.READ, apart=apart))
        return len(graph.scope.edited_files or [])

    def _refresh(self, paths: list[str], task: BuildTask, manifest: GraphManifest | None = None, keeps_stale: bool = False) -> GraphLoaded:
        """Read again the files at paths, as ``_refreshed_once`` does, then the files other calls changed while its worker
        built (``GraphBuild.read_again_after_build``), each time in a build of their own, as task builds (``BuildTask.reading_again``),
        until none was changed meanwhile: one after another, never one refresh inside another, and for a chat's call
        never on a server thread (card b1069f11a6e8). The files a practice reads faster alone (``reads_apart``) are read
        first, in a build of their own as the files changed meanwhile are: a story map read with a few story tests read
        every story test again, 25 s of a refresh of 50 files (card f872a04f3ef5)."""
        first, rest = self._read_apart_first(paths)
        if first:
            self._refreshed_once(first, task.reading_again(), keeps_stale=keeps_stale)
        loaded = self._refreshed_once(rest, task, manifest, keeps_stale)
        while again := sorted(str(file) for file in self._graph.build.read_again_after_build()):
            self._refreshed_once(again, task.reading_again(), keeps_stale=keeps_stale)
        return loaded

    def _read_apart_first(self, paths: list[str]) -> tuple[list[str], list[str]]:
        """Those of paths a chosen practice reads faster alone (``PracticeReading.reads_apart``), and the rest; none
        first when they are all of paths, or the graph is stale or holds no practice, as its refresh reads them all as
        one then."""
        graph = self._graph
        if self._stale_because is not None or graph.scope.folder is None or not graph.practices.chosen:
            return [], paths
        folder = Path(graph.scope.folder)
        absolute = {path: whole_path(folder / path) for path in paths}
        apart = {found for practice in graph.practices.chosen for found in practice.reading.reads_apart(sorted(set(absolute.values())))}
        first = [path for path, full in absolute.items() if full in apart]
        if not first or len(first) == len(paths):
            return [], paths
        return first, [path for path in paths if absolute[path] not in apart]

    def _refreshed_once(self, paths: list[str], task: BuildTask, manifest: GraphManifest | None = None, keeps_stale: bool = False) -> GraphLoaded:
        """Read again the files at paths in the graph's folder, and the files a practice reads together with them; when
        task checks files, write the nodes read from the files it names, whether or not anything was refreshed. The
        graph then holds manifest, when a check made it, else its own with the files read again hashed before the read.
        A stale graph is read whole again instead, unless the refresh keeps it stale, refreshing just those files. Files
        the graph's last refresh read, still as they were, with nothing changed in the graph since, are not read again
        (*RefreshedFiles*): the graph already holds them so. An overlay whose folder is gone, as a project's renamed
        pattern folder leaves it, is no longer applied, and its folder is read again with paths, so its nodes drop."""
        graph = self._graph
        if not task.links_after:
            # A refresh that runs the rules, or reads for anything but an edit, finds every practice linked first.
            self._owed_links_made()
        # A read is of the files on disk, so a batch of edits holding its writes writes them first.
        graph.file_texts.write_held()
        scope = graph.scope.refreshing([*paths, *graph.applied_patterns.drop_gone()])
        if scope.named and graph.practices.chosen and self._stale_because is not None and not keeps_stale:
            return self._rebuild_stale(scope, task)
        if scope.named and graph.practices.chosen:
            refreshing = scope.also_naming(self._read_with(scope.named))
            if self._refreshed.hold(refreshing.named or [], graph.build.revision, task.checks):
                if manifest is not None:
                    graph.manifest = manifest
                if task.checked is not None:
                    task.checked.write(graph)
                return GraphLoaded(f"The {len(scope.named)} files are held as they are now, so nothing was refreshed.")
            report_progress(f"Refreshing {len(scope.named)} files")
            graph.scope = refreshing
            states = RefreshedFiles.states_of(refreshing.named or [])
            self._built_reading_ahead(task, manifest if manifest is not None else self._read_again(graph.scope.named or []))
            self.changed_unsaved()
            self._refreshed.keep(states, graph.build.revision, task.checks)
            graph.edits_taken_out.were_read(refreshing.named or [])
            return GraphLoaded(f"Refreshed {len(scope.named)} files.")
        if task.checked is not None:
            task.checked.write(graph)
        if scope.folder is None or not graph.practices.chosen:
            return GraphLoaded("No graph is open, so nothing was refreshed.")
        return GraphLoaded("None of those files is in the graph's folder, so nothing was refreshed.")

    def _built_reading_ahead(self, task: BuildTask, manifest: GraphManifest | None) -> None:
        """Have the graph keep manifest, which keeps the files its scope names as read, then carry the refresh task out:
        until it ends, a save keeps those files as the manifest kept them before (*ReadsAhead*). When the server's stop
        ended its worker, or the disk refused its order or its worker's answer, the graph took nothing from it, so they
        are put back so, and the failure passed on."""
        graph = self._graph
        reading = self._ahead.started(list(graph.scope.named or []), graph.manifest)
        graph.manifest = manifest
        try:
            self._build_or_mark_stale(task)
        except (WorkerStopped, BuildOrderNotWritten, WorkerAnswerNotWritten):
            graph.manifest = self._ahead.stopped(reading, graph.manifest)
            raise
        finally:
            self._ahead.ended(reading)

    def _build_or_mark_stale(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        """Carry the refresh task out; when it fails, mark the graph stale with the reason before passing the failure on,
        since a refresh that stopped part way may have changed some practices and not others. A build whose worker the
        server's stop ended changed nothing, as a worker's answer is taken only once it comes, so the graph is not
        stale then, and can be saved as far as it read (card 4f01d4c31b2c); a read of the whole working copy is, since
        it opened every practice empty before its worker read. A build whose order the disk refused, as a full disk does,
        ran no worker, so it is the same (card 239bd14224e3), and so is one whose worker had no space to write its
        answer, which the graph never took (card 7e9689727958). A build from state starts from that graph, not the one held.
        A step of an after-edit check's rules stage (``BuildStep.RULES``) that fails leaves the graph not stale either:
        the read before it held the files whole, and the rules it did not run stay not run (*RulesLeft*)."""
        try:
            self._graph.build.run(task, state)
        except (WorkerStopped, BuildOrderNotWritten, WorkerAnswerNotWritten) as stopped:
            if task.step is BuildStep.READ:
                self._stale_because = GraphRebuilt.from_failure(stopped)
            raise
        except Exception as failure:
            if task.step is not BuildStep.RULES:
                self._stale_because = GraphRebuilt.from_failure(failure)
            raise

    def _rebuild_stale(self, scope: LoadScope, task: BuildTask) -> GraphLoaded:
        """Read the stale graph whole again instead of refreshing the files in scope, saying why, then write the nodes
        read from the files task checks."""
        graph = self._graph
        rebuilt = self._stale_because
        report_progress(rebuilt.progress)
        graph.scope = LoadScope(scope.folder)
        loaded = self._read_whole(rebuilt, task.apart, None)
        if task.checked is not None:
            task.checked.write(graph)
        return loaded

    def _read_again(self, files: list[Path]) -> GraphManifest | None:
        """The graph's manifest with files hashed now, before a refresh reads them again; none for a graph that keeps
        none."""
        manifest = self._graph.manifest
        return None if manifest is None else manifest.read_with_added(files)

    def _read_with(self, files: list[Path]) -> list[Path]:
        """The files each chosen practice reads together with files, which a refresh of files then reads again too: a
        practice that builds one tree from several files, read from only some of them, would leave a different graph
        than the load that read them all."""
        return [path for practice in self._graph.practices.chosen for path in practice.reading.read_with(files)]

    def read_landed(self) -> None:
        """Read, after this call answers, only the files the commits that landed on the branch the graph's checkout has
        checked out changed since the commit the graph was read from (``CheckoutCommits.changed_between``), those a
        practice reads (``_landed_files``), with no rules run, as a catch-up reads them (*PutOffReads*), and save the
        graph once they are read, keeping the commit its checkout is at now as the one it was read from
        (``_landed_kept``). The cdd server calls it each time it sees the main clone's HEAD move: nothing read committed
        changes until a call asked, so main's saved graph was 664 files behind, and a ticket's worktree seeded from it
        (CDR 0007) read 689 files, minutes holding every chat (card fd5a40a82018). A commit git no longer knows is caught
        up as after a restart (``catch_up``), every file compared. Only for a chat's call, whose reads go to a worker;
        nothing for a graph that does not hold the whole working copy, or whose checkout is still at its commit."""
        if self.opened_by_names or not answers_a_chat():
            return
        graph = self._graph
        with self.taken():
            if graph.scope.folder is None or not self.holds_whole_read:
                return
            self._choose_every_practice(graph.scope.folder)
            if not self.holds_whole_read:
                return
            commits = self.checkout_commits or CheckoutCommits(graph.manifest.project)
            since, head = graph.manifest.git_key.commit, commits.head
            if since == head:
                return
            changed = commits.changed_between(since, head)
            files = None if changed is None else self._landed_files(changed)
            self._landed = None if changed is None else head
        if files is None:
            self.catch_up()
            return
        self.put_off.add(files, checks=False, saves=True)

    def _landed_files(self, changed: list[str]) -> list[str]:
        """Of changed, the files a commit changed by their path from the graph's folder, each the graph must read
        again, absolute: one its manifest keeps whose content is not what it keeps, or that is gone, and one it does not
        keep that a chosen practice may read (``_created_since_read``). A file a node edit read before it was committed
        is kept as it is, so it is not read twice."""
        manifest = self._graph.manifest
        key = manifest.file_key
        paths = [manifest.project / name for name in changed]
        kept = [path for path in paths if key.keeps(path)]
        gone = [path for path in kept if not long_path(path).exists()]
        read_again = [manifest.project / name for name in key.changed_among(kept)]
        added = [path for path in paths if self._created_since_read(key, path)]
        return sorted({str(path) for path in [*read_again, *gone, *added]})

    def _landed_kept(self) -> None:
        """Keep the commit that landed last as the one the graph was read from (``GraphManifest.landed_at``) once
        nothing put off is left to read, the graph then holding every file it changed, and have the graph saved with it
        (``changed_unsaved``). While files are left, as a long catch-up's save now and then finds them, the commit read
        from before stays, so a restart meanwhile reads again what the commit changed."""
        graph = self._graph
        with self.taken():
            if self._landed is None or graph.manifest is None or self.put_off.waiting:
                return
            graph.manifest = graph.manifest.landed_at(self._landed)
            self._landed = None
            self.changed_unsaved()

    def _manifest_before_read(self, sources: GraphSources) -> GraphManifest:
        """The manifest of every file a whole read of sources reads, hashed before the read, so a file changed while it
        is read is found by the next check. A whole read saved with no manifest is read whole again by the next current:
        after a forced load, 103 s on a slice of this repository (card 972d1a5df1db)."""
        return GraphManifest.made(self._graph.scope.folder, sources.key, sources.files)
