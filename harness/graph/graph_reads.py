"""What a graph reads, and when: the reads a call asks of a graph, each run alone. The graph makes its reads once and
keeps them (``graph.reads``); its MCP operations choose what to read and hand the read to them. Whether a build runs
apart, in a worker process, is said by the graph's toolset from the call it answers, so no read takes the call."""

from __future__ import annotations

import logging
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Callable, TypeVar

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import THREAD_WAITS, WaitedLock
from harness.graph.change_log import ChangeLogUnreadable
from harness.graph.explorer import GraphLoaded
from harness.graph.file_lines import long_path
from harness.graph.graph_build import SERVER_TURN, BuildStep, BuildTask, CheckedFiles, answers_a_chat
from harness.graph.graph_manifest import GraphManifest, content_hash
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.graph_sources import GraphSources
from harness.graph.load_scope import LoadScope
from harness.graph.put_off_reads import PutOffReads
from harness.graph.put_off_save import PutOffSave
from harness.graph.saved_graph import SavedGraphUnusable
from harness.graph.settled_heap import SETTLED_HEAP

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.graph_manifest import GraphKey, ManifestCheck
    from harness.guidance.guidance import PracticeGuidance
    from harness.graph.saved_graph import SavedGraph


Read = TypeVar("Read")


# Every whole read says why when it starts, in the server's log, so a restart that reads everything is never silent.
_LOG = logging.getLogger(__name__)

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

    def hold(self, files: list[Path], revision: int, checks: bool = True) -> bool:
        """Whether the graph holds files as they are now: the last refresh read exactly them, they are as it read them,
        the graph has not changed since, and it ran the rules on them when checks asks for them."""
        if revision != self._revision or not files or set(files) != set(self._states) or (checks and not self._checked):
            return False
        return self.states_of(files) == self._states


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
        # A call waiting here for another call's build holds no interpreter, so the slow-call watch does not count it.
        self.changing = WaitedLock()
        # Whether the changes its Change Log keeps were replayed once the graph held the files as they are (``current``).
        self._replayed = False
        # The thread replaying the Change Log now, whose node loads make the graph current again and read nothing.
        self._replaying_on: threading.Thread | None = None
        self._stale_because: GraphRebuilt | None = None
        # Whether the whole working copy is being read: the practices are opened empty before the read, so the graph
        # holds nothing whole to be read from until it ends.
        self._reading_whole = False
        self._joining = threading.Lock()
        self._waiting: dict[bool, JoinedRefresh] = {}
        # Files edits wrote and changed the graph for while another call's worker built, read again once its answer is
        # held, so the answer, made from the graph as it was before them, does not undo them.
        self._edited_beside_build: list[Path] = []
        # Held while an edit on another thread notes a file in that list, or the call holding the reads takes it.
        self._noting = threading.Lock()
        self._refreshed = RefreshedFiles()
        # The practices of a graph held as it was saved whose files no current has checked since: a server restarted
        # while another still held edits it had not saved holds a graph older than the files.
        self._unchecked: set[str] = set()
        # The files the last load of the practices' session roots read, each as it was then (``practice_roots``).
        self._roots_read = RefreshedFiles()
        # The files calls asked the graph to read after answering (``read_later``).
        self.put_off = PutOffReads(self)
        # The save of the graph's changes, put off until they stop or its file is read (``PutOffSave``).
        self.saving = PutOffSave(self, graph)

    @property
    def stale_because(self) -> GraphRebuilt | None:
        """Why the next read of the graph rebuilds it whole: a refresh that failed, which may have left it holding
        neither the old graph nor the new one. None when the graph is not stale."""
        return self._stale_because

    def open(self, folder: Path) -> None:
        """Open the graph on folder with every practice it holds rooted there, holding no node yet."""
        graph = self._graph
        with self.changing:
            # Holding no node yet, the graph stands on none of the working copy until a load reads it.
            graph.scope = LoadScope(folder, [])
            graph.manifest = None
            graph.practices.choose({practice: folder for practice in graph.practices.held.values()})
            graph.practices.open_chosen()

    def open_saved(self, folder: Path) -> None:
        """Open the graph on folder, then read back the graph saved in its ``.context`` when there is one, each saved
        practice on the source root it was read from, with the violations it was saved with: a session opened again
        shows what was loaded in it before. Its rules run again on the next load or refresh, which a call makes and
        which builds where that call says; opening a session runs no build. A folder with nothing saved opens holding
        no node until a load reads it. The saved graph held, the heap is settled without walking it
        (``GraphBuild.heap_settled_after_restore``), so an edit after a restart is never held by a collection walking
        it; the collector waits until then (``SETTLED_HEAP.paused``), since the objects read set off thousands of
        collections."""
        graph = self._graph
        held_before = sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())
        self.open(folder)
        with self.changing, SETTLED_HEAP.paused():
            try:
                saved = graph.saved_file.read()
            except SavedGraphUnusable:
                return
            graph.overlays = list(saved.overlays)
            graph.practices.reopen(saved)
            graph.build.heap_settled_after_restore(held_before)
            if saved.holds(graph.practices.roots_by_key, graph.overlays):
                graph.scope = LoadScope(folder)
                graph.manifest = saved.manifest
                self._unchecked = set(graph.practices.roots_by_key)
                # The graph holds what its saved file holds, so the first build in a worker names that file.
                graph.build.saved_as(graph.saved_file.path, graph.saved_file.stamp_held, graph.build.revision)
            saved.let_go()

    def load_saved(self, folder: Path, apart: bool, practices: list[str] | None = None, files: list[Path] | None = None) -> GraphRebuilt | None:
        """Hold the graph saved in its JSON file for folder, unless the graph is open on folder already, then read again
        only the files changed since it was written (``current``), of practices alone when named; why the whole working
        copy was read instead, when the file cannot be used. A graph open on folder is made current as ``current`` makes
        it, read as last held while another call changes it."""
        opened = self._graph.scope.folder
        if opened is None or opened.resolve() != folder.resolve():
            self.open_saved(folder)
        return self.current(apart, practices, files)

    def load(self, force: bool, apart: bool) -> GraphLoaded:
        """Read each chosen practice from its root, with the graph's overlays: from the saved graph when it holds every
        one of them on the same root with the same overlays and the load is not forced, else from the working copy,
        which is then saved; in a worker process when apart."""
        graph = self._graph
        with self.changing:
            report_progress("Checking the saved graph")
            if force:
                report_progress("Scanning the folder")
                return self._read_whole(None, apart, None)
            try:
                saved = self._saved_to_load()
            except SavedGraphUnusable as unusable:
                report_progress(unusable.rebuilt.progress)
                return self._read_whole(unusable.rebuilt, apart, None)
            report_progress("Loading the saved graph")
            self._hold_saved(saved, apart)
            return GraphLoaded("Loaded the saved graph.")

    def _hold_saved(self, saved: SavedGraph, apart: bool) -> None:
        """Hold the chosen practices saved keeps and run their rules, in a worker process when apart; the graph then holds
        what saved was read from, which its manifest says, when it keeps one."""
        graph = self._graph
        graph.manifest = None
        graph.build.run(BuildTask(BuildStep.CHECK, apart=apart), state=saved.of_practices(list(graph.practices.roots_by_key)))
        graph.manifest = saved.manifest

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
        try:
            graph.practices.open_chosen()
            graph.manifest = manifest
            self._build_or_mark_stale(BuildTask(BuildStep.READ, saves=True, apart=apart))
        finally:
            self._reading_whole = False
        self._stale_because = None
        return GraphLoaded("Loaded the working copies.", rebuilt)

    def edited_files(self, apart: bool) -> GraphLoaded:
        """Build each chosen practice from only the files the graph's scope names, as they are now, and run its rules
        on them; the saved graph is never touched."""
        with self.changing:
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
        already holds them so, and reading a whole repository's roots again takes minutes (Ryder-3)."""
        graph = self._graph
        with self.changing:
            folder = graph.scope.folder
            roots = {practice: folders for practice in graph.practices.shown.values() if (folders := [root for root in practice.session_roots if root.is_dir()])}
            if folder is None or not roots:
                return GraphLoaded("No practice root of a session is there to read, so nothing was loaded.")
            scope = LoadScope.of_paths(folder, [str(root) for folders in roots.values() for root in folders])
            chosen = {practice: folder.resolve() for practice in roots}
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

    def current(self, apart: bool, practices: list[str] | None = None, files: list[Path] | None = None) -> GraphRebuilt | None:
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
        files among those it names are read before it answers, and the rest after (``_read_changed_of``)."""
        rebuilt = self._made_current(apart, practices, files)
        self._replayed_once(apart)
        return rebuilt

    def _replayed_once(self, apart: bool) -> None:
        """The first time the graph holds the files as they are now, replay every change its Change Log keeps that an
        active format has not written (``Graph.replayed_from_log``), such as a change kept before a stopped server wrote
        it: the files hold each change their format has passed, and the graph read them as they are, so no change is
        made twice. A log that cannot be read refuses the load, and it is replayed again on the next.

        The practices whose changes wait are made current first, once, built where apart says, as the call that loads
        the graph builds: a call naming another practice, such as a UX screen's, checked only its own files. It waits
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
            waiting = graph.practices_behind_on_log()
            if waiting:
                # Held here, so a load another call makes now is waited for, never read as last held.
                with self.changing:
                    self._made_current(apart, waiting, None)
            self._replaying_on = threading.current_thread()
            try:
                graph.replayed_from_log()
            finally:
                self._replaying_on = None
        except ChangeLogUnreadable:
            self._replayed = False
            raise

    def _made_current(self, apart: bool, practices: list[str] | None, files: list[Path] | None) -> GraphRebuilt | None:
        graph = self._graph
        if self._replaying_on is threading.current_thread():
            # A node the Change Log's replay loads: the replay runs against the graph as made current before it.
            return None
        if practices is not None and self.holds_whole_read and not self._unchecked.intersection(practices):
            # Objects loaded through the API from a graph already loaded and checked read no file: every edit changes
            # the nodes and writes the files from them, and files are read only on load, when a command asks for a
            # refresh, or when a view shows a file changed by hand (``read_changed_by_hand``). A graph held as it was
            # saved is checked once for each practice, every file of it.
            return None
        if self.changing.is_held_elsewhere and self.holds_whole_read:
            report_progress("Reading the graph as last held, while another call changes it")
            return None
        with self.changing:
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
                self._rebuild(rebuilt, sources, check, apart)
                return rebuilt
            self._read_changed(check, apart)
            return None

    def read_changed_by_hand(self, files: list[Path]) -> bool:
        """Read again, with no rules, as a view's read runs none, each of files, the files a view shows, that changed by
        hand since the graph read it: its content no longer what the manifest keeps (``changed_since_read``); whether
        any was. A person allowed to edit the story map by hand then sees the edit the next time the Story editor
        shows it, every other file staying as the graph holds it. An edit reads no file this way: it takes a hand edit
        as it writes, so a hand edit that conflicts with it is told. Nothing is read for a graph that holds no
        manifest, or while another call changes the graph: the next view reads it."""
        manifest = self._graph.manifest
        if manifest is None or self.changing.is_held_elsewhere:
            return False
        changed = [str(path) for path in files if manifest.file_key.changed_since_read(Path(path))]
        if changed:
            self.refresh(changed, apart=False, checks=False)
        return bool(changed)

    @property
    def holds_whole_read(self) -> bool:
        """Whether the graph holds the whole working copy as some current read it, with the manifest of that read and
        no failed refresh since; never while the whole working copy is read again, which opens every practice empty
        before it reads, so a call reading it then would find none of its nodes."""
        graph = self._graph
        return graph.manifest is not None and graph.scope.over_whole and self._stale_because is None and not self._reading_whole

    def _choose_every_practice(self, folder: Path) -> None:
        """Choose every practice the graph holds on folder, as a current graph reads them; a graph that held others, or
        held them on other roots, no longer holds what its manifest says."""
        graph = self._graph
        every = {practice: folder for practice in graph.practices.held.values()}
        wanted = {practice.key: folder.resolve() for practice in every}
        if {key: Path(root).resolve() for key, root in graph.practices.roots_by_key.items()} != wanted:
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
            return unusable.rebuilt
        report_progress("Loading the saved graph")
        graph.scope = LoadScope(graph.scope.folder)
        graph.practices.hold(saved.of_practices(list(graph.practices.roots_by_key)))
        graph.manifest = saved.manifest
        self._unchecked = set(graph.practices.roots_by_key)
        return None

    def _rebuild(self, rebuilt: GraphRebuilt, sources: GraphSources, check: ManifestCheck | None, apart: bool) -> None:
        """Read the whole working copy again, saying why, and save it with the manifest of its files: the one the check
        made, or one made now, hashed before the read, so a file changed while it is read is found by the next check."""
        graph = self._graph
        report_progress(rebuilt.progress)
        folder = graph.scope.folder
        graph.scope = LoadScope(folder)
        manifest = check.manifest if check is not None and check.manifest is not None else GraphManifest.made(folder, sources.key, sources.files)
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
            kept = graph.manifest.read_with_added(read)
            self._refresh([str(path) for path in read], BuildTask(BuildStep.REFRESH, apart=apart, checks=False), kept)
            graph.manifest = kept
        return None

    def _read_now_or_later(self, changed: list[Path], named: list[Path] | None) -> tuple[list[Path], list[Path]]:
        """changed split into the files to read now and those to read after the call answers: for a chat's call that
        names files, those among named now and the rest later; every one now for a call that names none, or for no
        chat, as a spec's or a command's, whose next read must find them read."""
        if named is None or not answers_a_chat():
            return changed, []
        shown = {Path(path).resolve() for path in named}
        return [path for path in changed if path.resolve() in shown], [path for path in changed if path.resolve() not in shown]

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
        self._refresh([str(project / name) for name in files], BuildTask(BuildStep.REFRESH, apart=apart, checks=False), check.manifest)

    def changed_in_place(self, files: list[Path], change: Callable[[], bool]) -> bool:
        """Make change on what the graph holds, waiting while another call changes it, and when change says it made
        it, keep files, just written, as read as they are now, so the next current reads none of them again: change
        made on the graph what reading them would. Whether change was made; when it was not, files are left to be read.

        While another call's worker builds, as the warm read after a restart reads the changed code for minutes, the
        edit is made at once in the server's turn rather than waiting for it: the graph changes only as the worker's
        answer is taken, and the files are read again after that (``_changed_meanwhile``). An edit that began
        waiting before the other call's build went to its worker, as an after-edit check's refresh does once it has
        chosen its files, stops waiting then and is made beside it too, so the edit, and every call waiting for the
        change log's turn it holds, never waits out the worker.

        The explorer trees are not placed for change: a node's parent and children place them as they are read
        (``Node.parent``), and a change that moves a node queues its practice's tree to be placed again, so an edit
        answers without placing every node of a practice it never reads the tree of."""
        if self._beside_a_build() or not self.changing.taken_unless(self._beside_a_build):
            with SERVER_TURN:
                return self._changed_beside_build(files, change)
        try:
            return self._changed_holding(files, change)
        finally:
            self.changing.release()

    def _changed_holding(self, files: list[Path], change: Callable[[], bool]) -> bool:
        """Make change on the graph while holding its reads, keeping files as read when it was made."""
        since = self._graph.build.revision
        if not change():
            return False
        self._graph.build.changed_by(files, since)
        manifest = self._graph.manifest
        if manifest is not None:
            self._graph.manifest = manifest.read_with_added(files)
        self.changed_unsaved()
        return True

    def _beside_a_build(self) -> bool:
        """Whether another call holds the graph while its worker builds, and the graph holds the whole working copy, so
        an edit can change it in place in the server's turn instead of waiting for the build."""
        return self.changing.is_held_elsewhere and self._graph.build.running_apart and self.holds_whole_read

    def _changed_beside_build(self, files: list[Path], change: Callable[[], bool]) -> bool:
        """Make change on the graph while another call's worker builds, keeping files as read, and note them to be read
        again once the worker's answer is held."""
        if not change():
            return False
        manifest = self._graph.manifest
        if manifest is not None:
            self._graph.manifest = manifest.read_with_added(files)
        self._edited_beside_build.extend(files)
        return True

    def noted_beside_build(self, files: list[Path]) -> None:
        """Note files, which an edit of a node writes, and changes the graph for in place, while another call holds the
        graph's reads, to be read again once that call's build is held (``_changed_meanwhile``): its build read the
        files, or its worker the graph, before the edit, so the nodes it puts in the graph would undo the edit, as a
        check's refresh running beside screen.move_shown_to left the screen showing none of the 32 links it moved
        there (card 2f5349326f11)."""
        if self.changing.is_held_elsewhere:
            with self._noting:
                self._edited_beside_build.extend(files)

    def _changed_meanwhile(self) -> list[str]:
        """The files edits changed the graph for while a worker built, handed over once to be read again, since the
        worker's answer was made from the graph before them; none for a refresh made beside another call's build, which
        that call reads again once it holds its worker's answer."""
        if not self.changing.is_held_here or not self._edited_beside_build:
            return []
        with self._noting:
            files = sorted({str(file) for file in self._edited_beside_build})
            self._edited_beside_build = []
        return files

    def changed_unsaved(self) -> None:
        """The graph changed and its file does not hold the change: write it once the changes stop, or before the file
        is read (``saving``), when the graph holds the whole working copy as read, as a restarted server trusts."""
        if self.holds_whole_read:
            self.saving.add()

    def save_whole(self) -> None:
        """Write the graph to its JSON file with its manifest when it holds the whole working copy as read, and nothing
        when it holds less, or may hold half a failed refresh: a restarted server trusts what the file holds."""
        with self.changing:
            if self.holds_whole_read:
                self._graph.save_json()

    def refresh(self, paths: list[str], apart: bool, checks: bool = True) -> GraphLoaded:
        """Read again exactly the files at paths into the graph held in memory, running the rules on them unless checks
        is off, as for a view that shows no violations. A few files read with no rules while another call's worker
        builds are read at once in the server's turn, as an edit's change in place is (``changed_in_place``), when the
        build reads them in this process: one a worker would carry out takes the server's turn itself, so it waits for the
        other call's build instead of waiting on the turn its own thread holds."""
        if not checks and self._beside_a_build() and self._reads_in_process(paths):
            with SERVER_TURN:
                loaded = self._refresh(paths, BuildTask(BuildStep.REFRESH, apart=False, checks=False))
                self._edited_beside_build.extend(Path(path) for path in paths)
                return loaded
        with self.changing:
            return self._refresh(paths, BuildTask(BuildStep.REFRESH, apart=apart, checks=checks))

    def read_put_off(self, paths: list[str], checks: bool) -> GraphLoaded:
        """Read again the files at paths a chat's call put off until after it answered (*PutOffReads*), running the
        rules on them when checks is on, in a worker that builds with the graph's reads let go of
        (``BuildTask.lets_reads_go``), as an after-edit check builds: the next chat's call reads and changes the graph
        meanwhile rather than wait out the build, and a file it changes meanwhile is read again once the answer is
        taken."""
        with self.changing:
            return self._refresh(paths, BuildTask(BuildStep.REFRESH, apart=True, checks=checks, lets_reads_go=True))

    def _reads_in_process(self, paths: list[str]) -> bool:
        """Whether a refresh of paths, with the files each practice reads together with them, is read in this process."""
        named = self._graph.scope.refreshing(paths).named or []
        return self._graph.build.reads_in_process([*named, *self._read_with(named)])

    def holds_none_of(self, files: list[str | Path]) -> bool:
        """Whether a refresh of files, each absolute or from the graph's folder as a refresh names them, would give the graph nothing, so a caller that only reads what the
        graph holds of them need not wait on one, which for a chat's call is a build in a worker (card 16954ff0f043):
        the graph holds the whole working copy, is not stale, holds no node read from any of them, and has read each as
        it is now, or no practice reads it. A file a practice may read that the graph's manifest does not keep as it is
        now, such as one written since outside CDD or one put off to read later, may give a node, so then it says no."""
        graph = self._graph
        if not files or graph.scope.folder is None or not graph.scope.over_whole or self._stale_because is not None:
            return False
        resolved = [(graph.scope.folder / file).resolve() for file in files]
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
        if answers_a_chat():
            self.put_off.add(paths)
            return
        self.refresh(paths, apart=False)

    def hold_whole(self, apart: bool = False) -> None:
        """Make sure the graph holds the whole working copy across every practice it holds, reading it, or the saved
        graph when that holds it, when it does not yet: a validate judges links across practices, which a graph holding
        only some files cannot."""
        graph = self._graph
        with self.changing:
            if graph.scope.folder is None or (graph.scope.over_whole and self._stale_because is None):
                return
            graph.scope = LoadScope(graph.scope.folder)
            self.load(False, apart)

    def read_whole(self, read: Callable[[Graph], Read], apart: bool = False) -> Read:
        """What read answers from the graph holding the whole working copy. A graph that holds it already is read as it
        is, between a build's changes: a build changes the graph only as it takes its worker's answer, never while the
        worker runs, so the read does not wait the minutes another call's build, such as a validate's, takes (#137). A
        graph that does not hold it yet, or is stale, is read whole first, in its turn."""
        graph = self._graph
        if graph.scope.folder is None or not graph.scope.over_whole or self._stale_because is not None:
            self.hold_whole(apart)
        with SERVER_TURN:
            return read(graph)

    def read_held(self, read: Callable[[Graph], Read]) -> Read | None:
        """What read answers from the graph as this process holds it, between a build's changes, when it holds the whole
        working copy as a current read left it (``holds_whole_read``); none when it does not, so the caller reads the
        graph's saved file instead, without this call reading anything. The saved file holds what this graph holds,
        since a read of it first writes the changes the graph keeps unsaved (*UnsavedGraphs*), so a validate of the
        session's graph reads it here: writing and parsing a saved graph of two hundred megabytes took about three
        seconds of a five-second validate on this repository (card 2f5349326f11)."""
        if not self.holds_whole_read:
            return None
        with SERVER_TURN:
            return read(self._graph) if self.holds_whole_read else None

    def refreshed(self, paths: list[str], checked: Path, apart: bool = False, joins: bool = False) -> None:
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
        once the answer is taken, since the answer was made from the graph before that change."""
        if not joins:
            with self.changing:
                self._refresh(paths, BuildTask(BuildStep.REFRESH, checked=CheckedFiles(paths, checked), apart=apart))
            return
        joined = self._join(CheckedFiles(paths, checked), apart)
        self._graph.build.wait_for_worker()
        with self.changing:
            self._carry_out_joined(joined)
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
        between them."""
        with self.changing:
            if not self.holds_whole_read or not self._graph.build.stands_on_saved_file:
                return
            manifest, opened = self._graph.manifest, list(self._graph.practices.opened.values())
        # Chosen without holding the graph's reads: asking each practice of each file written last whether it may read it
        # takes a few tenths of a second on this repository, which every call waiting for the graph would wait out.
        for file in self._written_last_by_practice(manifest, opened):
            with self.changing:
                self._refresh([str(file)], BuildTask(BuildStep.REFRESH, apart=True, lets_reads_go=True, warms=True))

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
        checks = joined.checks
        try:
            if len(checks) == 1:
                self._refresh(checks[0].paths, BuildTask(BuildStep.REFRESH, checked=checks[0], apart=joined.apart, lets_reads_go=True), keeps_stale=True)
                return
            self._refresh(joined.paths, BuildTask(BuildStep.REFRESH, apart=joined.apart, lets_reads_go=True), keeps_stale=True)
            for check in checks:
                check.write(self._graph)
        except Exception as failure:
            joined.failure = failure
        finally:
            joined.answered()

    def apply_overlays(self, overlays: list[str], apart: bool) -> Graph:
        """Apply pattern overlays and, when a folder is open with practices chosen, load it again with them; answer the
        graph, which now applies them."""
        graph = self._graph
        with self.changing:
            graph.overlays = list(overlays or [])
            if graph.scope.folder is not None and graph.practices.chosen:
                graph.scope = LoadScope(graph.scope.folder)
                self.load(False, apart)
        return graph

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
        built (``_changed_meanwhile``), each time in a build of their own, as task builds (``BuildTask.reading_again``),
        until none was changed meanwhile: one after another, never one refresh inside another, and for a chat's call
        never on a server thread (card b1069f11a6e8)."""
        loaded = self._refreshed_once(paths, task, manifest, keeps_stale)
        again = self._changed_meanwhile()
        while again:
            self._refreshed_once(again, task.reading_again(), keeps_stale=keeps_stale)
            again = self._changed_meanwhile()
        return loaded

    def _refreshed_once(self, paths: list[str], task: BuildTask, manifest: GraphManifest | None = None, keeps_stale: bool = False) -> GraphLoaded:
        """Read again the files at paths in the graph's folder, and the files a practice reads together with them; when
        task checks files, write the nodes read from the files it names, whether or not anything was refreshed. The
        graph then holds manifest, when a check made it, else its own with the files read again hashed before the read.
        A stale graph is read whole again instead, unless the refresh keeps it stale, refreshing just those files. Files
        the graph's last refresh read, still as they were, with nothing changed in the graph since, are not read again
        (*RefreshedFiles*): the graph already holds them so. An overlay whose folder is gone, as a project's renamed
        pattern folder leaves it, is no longer applied, and its folder is read again with paths, so its nodes drop."""
        graph = self._graph
        # A read is of the files on disk, so a batch of edits holding its writes writes them first.
        graph.file_texts.write_held()
        scope = graph.scope.refreshing([*paths, *graph.applied_patterns.drop_gone()])
        if scope.named and graph.practices.chosen and self._stale_because is not None and not keeps_stale:
            return self._rebuild_stale(scope, task)
        if scope.named and graph.practices.chosen:
            refreshing = scope.also_naming(self._read_with(scope.named))
            if self._refreshed.hold(refreshing.named or [], graph.build.revision, task.checks):
                if task.checked is not None:
                    task.checked.write(graph)
                return GraphLoaded(f"The {len(scope.named)} files are held as they are now, so nothing was refreshed.")
            report_progress(f"Refreshing {len(scope.named)} files")
            graph.scope = refreshing
            states = RefreshedFiles.states_of(refreshing.named or [])
            graph.manifest = manifest if manifest is not None else self._read_again(graph.scope.named or [])
            self._build_or_mark_stale(task)
            self.changed_unsaved()
            self._refreshed.keep(states, graph.build.revision, task.checks)
            return GraphLoaded(f"Refreshed {len(scope.named)} files.")
        if task.checked is not None:
            task.checked.write(graph)
        if scope.folder is None or not graph.practices.chosen:
            return GraphLoaded("No graph is open, so nothing was refreshed.")
        return GraphLoaded("None of those files is in the graph's folder, so nothing was refreshed.")

    def _build_or_mark_stale(self, task: BuildTask) -> None:
        """Carry the refresh task out; when it fails, mark the graph stale with the reason before passing the failure on,
        since a refresh that stopped part way may have changed some practices and not others."""
        try:
            self._graph.build.run(task)
        except Exception as failure:
            self._stale_because = GraphRebuilt.from_failure(failure)
            raise
        self._edited_beside_build.extend(self._graph.build.read_again_after_build())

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
