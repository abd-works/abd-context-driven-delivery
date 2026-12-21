"""What a graph reads, and when: the reads a call asks of a graph, each run alone. The graph makes its reads once and
keeps them (``graph.reads``); its MCP operations choose what to read and hand the read to them. Whether a build runs
for a chat's call is said by the graph's toolset from the call it answers, so no read takes the call."""

from __future__ import annotations

import logging
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Callable, Iterator

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import THREAD_WAITS, WaitedLock
from harness.graph.change_log import ChangeLogUnreadable
from harness.graph.explorer import GraphLoaded
from harness.graph.files_naming import FilesNaming
from harness.graph.file_lines import long_path
from harness.graph.graph_build import BuildStep, BuildTask, CheckedFiles, answers_a_chat
from harness.graph.graph_manifest import FileKey, GraphManifest, ManifestCheck, content_hash, overlay_names
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.hand_edits import FileNodesHeld, HandEdits, HandEditsFound
from harness.graph.graph_sources import GraphSources
from harness.graph.load_scope import LoadScope
from harness.graph.skipped_folders import WALKS
from harness.graph.edits_left_halfway import EditsLeftHalfway
from harness.graph.put_off_save import PutOffSave
from harness.graph.reads_ahead import ReadsAhead
from harness.graph.rules_code import RULES_OF_PRACTICES
from harness.graph.rules_not_run import BatchSizes, RulesBatchNotYetRun, RulesLeft, RulesNotRun
from harness.graph.saved_graph import SavedFiles, SavedGraph, SavedGraphUnusable
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.unchecked_files import FilesNotRead
from harness.graph.uses_around import UsesAround
from harness.graph.whole_check import BrokenInFile, WholeCheck
from harness.process.background_worker import BACKGROUND_WORKER
from harness.process.folder_changes import FolderChanges
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.every_file_read import EveryFileRead
    from harness.graph.graph import Graph, Node
    from harness.graph.practice_reading import PracticeReading
    from harness.graph.render_stamps import SavedStamps
    from harness.guidance.guidance import PracticeGuidance


# What a read could not do, such as list the names of several files together, in the server's log.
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


class GraphHeldElsewhere(Exception):
    """An edit that waited for the graph longer than its limit (``GraphReads.unchanging`` within): another call, named
    by holder, held the Change Log's turn or the graph's reads all that time, so the edit is not made and says so, where
    it waited on with no end: a rename in the Knowledge Graph said Saving for minutes and never answered (card
    d0a4d2f67de2)."""

    def __init__(self, holder: str, seconds: float) -> None:
        self.holder = holder or "another call"
        self.seconds = seconds
        super().__init__(f"The graph was held by {self.holder} for longer than {seconds:g} s, so the edit was not made: try it again once that is done.")


class JoinedRefresh:
    """The after-edit refreshes waiting for one graph, carried out as one: the first of them to
    take the graph refreshes the files of every check that joined it (checks) in one build and answers each, so the
    rest find it done (taken). A build that fails fails each of them (failure). A check that finds it taken waits until
    the refresh has answered (``answered``), so it never reads its checked file before the refresh wrote it."""

    def __init__(self) -> None:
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
# The most reads one opening of a node makes for the overlays applied to it: a tool's file, then its shared bases' files,
# then theirs.
OVERLAY_READS_AT_ONCE = 3


class PathsOpened:
    """The paths whose files ``GraphReads.open_path`` read, kept while the graph holds the same files and nothing it
    holds changed since (``GraphBuild.revision``): asked again, a path's files are all read, and working them out again
    walked the story folders of every story a screen links for each look-up of it, as an edit's load, its writes before
    the answer and the drawing after it each make (card 4a59321f0013)."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        # What the graph held as the paths were opened, and the paths, each with the practice keying it.
        self._held: tuple[int, frozenset[str] | None] | None = None
        # Each with whether the files its links reach were read with it (``GraphReads.open_path``'s linked).
        self._paths: set[tuple[str, str, bool]] = set()

    def holds(self, practice_key: str, read_path: str, linked: bool = True) -> bool:
        """Whether the files of read_path, in the practice keyed practice_key, were read while the graph held what it
        holds now, with the files its links reach when linked; a path opened with them holds it without them too."""
        opened = (practice_key, read_path, True) in self._paths or (not linked and (practice_key, read_path, False) in self._paths)
        return opened and self._held == self._held_now

    def add(self, practice_key: str, read_path: str, linked: bool = True) -> None:
        """Keep read_path as opened, with the files its links reach when linked, the graph holding what it holds now;
        the paths kept before anything changed are let go of."""
        held = self._held_now
        if held != self._held:
            self._held, self._paths = held, set()
        self._paths.add((practice_key, read_path, linked))

    @property
    def _held_now(self) -> tuple[int, frozenset[str] | None]:
        manifest = self._graph.manifest
        return self._graph.build.revision, manifest.file_key.names if manifest is not None else None


class GraphReads:
    """The reads a call asks of one graph, which the graph makes once and keeps (``graph.reads``). A graph is read one
    way (the person, 2026-12-16): opened by names on its folder (``open_names``), from its saved graph when there is one
    it can use, the files holding the hierarchy read again when they changed, and every other file read once a node it
    holds is opened; then made current before it is read (``current``). Beside that, a call may read only the files it
    names (``edited_files``, ``practice_roots``), into a graph that holds those files and nothing more. A refresh, and a
    write each run alone: calls in one session can arrive at once, so a caller that chooses what to read first holds
    ``changing`` while it chooses and reads. A refresh that fails leaves the graph stale (``stale_because``), and the
    next refresh or current opens it by names again, or reads again the files it was named, and says why, so no call is
    answered from a partial graph. An after-edit check's refresh is the exception: it reads just the edited files and
    leaves the graph stale, since a failed one would be started again by every edit.

    Each read keeps the graph's manifest (``graph.manifest``, CDR 0005 §2) true to what the graph holds: a graph opened
    by names keeps the files it read; a refresh hashes the files it reads again before reading them; a read of only the
    files a call names keeps none."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        # A call waiting here for another call's build holds no interpreter, so the server watch does not count it.
        self.changing = WaitedLock()
        # Whether the changes its Change Log keeps were replayed once the graph held the files as they are (``current``).
        self._replayed = False
        # The thread replaying the Change Log now, whose node loads make the graph current again and read nothing.
        self._replaying_on: threading.Thread | None = None
        self._stale_because: GraphRebuilt | None = None
        self._joining = threading.Lock()
        self._waiting: JoinedRefresh | None = None
        self._refreshed = RefreshedFiles()
        # The files the last load of the practices' session roots read, each as it was then (``practice_roots``).
        self._roots_read = RefreshedFiles()
        # The threads whose reads run in the background, giving way to every call (``in_background``), and how many
        # times each is marked so.
        self._background: dict[int, int] = {}
        self._background_guard = threading.Lock()
        # The save of the graph's changes, put off until they stop or its file is read (``PutOffSave``).
        self.saving = PutOffSave(self, graph)
        # The refreshes whose files the manifest keeps as read before the graph holds what they read.
        self._ahead = ReadsAhead()
        # How many nodes each batch of the rules a whole check runs takes, sized by the time it takes.
        self._batch_sizes = BatchSizes()
        # Whether the graph's holder let go of it (``let_go``), so every read or change of it from then on is refused.
        self._let_go = False
        # Whether the graph was opened by names (``open_names``): it reads a node's files when the node is opened, in
        # this process, and saves what it read with the manifest of those files alone.
        self.opened_by_names = False
        # The checks of a graph opened by names, which read into it what they check and run the rules there.
        self.whole_check = WholeCheck(graph)
        self.files_not_read = FilesNotRead(graph)
        # The folders the names were read from (``_folders_held``).
        self._folders_named: list[Path] = []
        # The files written under the graph's folder since it was last made current, as Windows tells them
        # (*FolderChanges*), begun before the first check of every file; and whether the manifest held keeps the files
        # as that check found them, with every change told since read, so making the graph current looks at the files
        # told alone. A manifest saved by an earlier process, or opened again by names, is checked whole first.
        self._changes: FolderChanges | None = None
        self._changes_told_since_check = False
        # The files the last load of named files named (``edited_files``, ``load_practice_roots``), with every file a
        # refresh named since, kept apart from the graph's scope, which keeps only its last read's: a stale graph not
        # opened by names reads them all again (``_named_read_again_stale``), so a failed refresh, which left the scope
        # naming only its own files, never drops the nodes of the others (the review of card 48f115024e9d).
        self._loaded_named = LoadScope(None, [])
        # Why each file whose names could not be held last was not, by its path, so its chat is told once.
        self._names_not_listed: dict[str, str] = {}
        # The files an edit wrote since the graph opened by names last read them, each whole: what the edit's nodes hold is
        # written, but what a read works out of a whole file, as a class's measures, is as before (``written_by_edit``).
        self._written_unread: set[Path] = set()
        self._paths_opened = PathsOpened(graph)

    def let_go(self) -> None:
        """Let go of the graph, as a session does of a graph it no longer holds: once no call reads or changes it, its
        practices hold none of its nodes (``GraphPractices.let_go``), and every read or change of it from then on stops
        with *GraphLetGo*. The graph's reads are taken first, so a call reading or changing it now finishes on the graph
        it began on: the practices were let go of at once, and a call still reading found none of their nodes (card
        ef3fb5c98c36). A save left waiting is dropped, since the graph would write none of its practices over its file;
        its holder writes the save it wants kept before (``wait_until_saved``)."""
        with self.changing:
            self._let_go = True
            self.saving.drop()
            self._graph.practices.let_go()

    @contextmanager
    def taken(self) -> Iterator[None]:
        """The graph's reads, taken for a read or change of it, waiting while another call holds them; refused once the
        graph is let go of, also for a call that waited for them while it was."""
        with self.changing, self._graph.files_waiting.read_here():
            self.refused_once_let_go()
            yield

    @contextmanager
    def _taken_by(self, wait: _WaitLimit | None) -> Iterator[None]:
        """The graph's reads, as ``taken``, waited for no longer than wait leaves, when one is given: past it the call
        stops with *GraphHeldElsewhere*, naming what holds them."""
        if wait is None:
            with self.taken():
                yield
            return
        with self.changing.waiting_in_line():
            taken = self.changing.take_within(wait.left)
        if not taken:
            raise GraphHeldElsewhere(self.changing.held_by, wait.seconds)
        try:
            with self._graph.files_waiting.read_here():
                self.refused_once_let_go()
                yield
        finally:
            self.changing.release()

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
            self._loaded_named = graph.scope
            graph.manifest = None
            self._changes_told_since_check = False
            self.opened_by_names = False
            EditsLeftHalfway(graph).settled()
            if graph.files_waiting.graph is graph:
                graph.files_waiting.tried()
                graph.edits_taken_out.every_file_told()
            graph.practices.choose({practice: folder for practice in graph.practices.held.values()})
            graph.practices.open_chosen()

    def open_names(self, folder: Path) -> GraphRebuilt | None:
        """Open the graph on folder by names, the same way every time (the person, 2026-12-16): from its saved graph
        when there is one it can use (``_restored_by_names``), else holding names only, what each practice's first read
        takes from the few files that hold the hierarchy (``PracticeReading.files_of_names``), in this process, with no
        rule run. The manifest keeps only the files read, so every other file is one the graph has not read yet
        (``has_read``) until a node it holds is opened. Why a graph saved there was not held, told in the progress too,
        so a save is never dropped without a word (card 7ea70c23e3e6); none when it was held, or none is saved. A save
        not held is written over once the put-off save is made, so the next open holds it (card 58d7af762e6b)."""
        graph = self._graph
        self.open(folder)
        with self.taken():
            with WALKS.walked_once():
                named_by = {practice.key: practice.reading.files_of_names() for practice in graph.practices.chosen}
                files = sorted({whole_path(path) for named in named_by.values() for path in named})
                self._named_on(folder, files)
                dropped = self._restored_by_names(folder, files)
                if dropped is not None:
                    manifest = GraphManifest.made(folder, GraphSources(graph).key, files)
                    graph.build.run(BuildTask(BuildStep.NAMES, checks=False))
                    graph.manifest = manifest
                    self._no_rule_run_yet()
                    if graph.saved_file.is_saved:
                        # The file holds a save this graph cannot use, so it is behind the graph: written over it once
                        # the put-off save is made, the next open holds it rather than dropping it again.
                        self.changed_unsaved()
            self._stale_because = None
            self._folders_named = self._folders_held()
        if dropped is None or not graph.saved_file.is_saved:
            return None
        report_progress(dropped.progress)
        return dropped

    def _no_rule_run_yet(self) -> None:
        """Have each practice of a graph opened by names from nothing say that none of its rules has run yet, on any
        node or over the whole practice, and that every result they find from now on is made by the rules as they are
        now (*RulesNotRun*), which each save keeps: a graph opened again from that save then holds what the rules found,
        where before it kept no code the results were made by, let every saved violation go as made by other rules, and
        so showed none (card fb88b0275e0d)."""
        whole_checks = self._whole_checks_opened()
        for key, practice in self._graph.practices.opened.items():
            in_graph = practice.reading.in_graph
            not_run = RulesNotRun(in_graph.root)
            not_run.add(set(whole_checks[key]), {node.node_id for node in in_graph.nodes()})
            not_run.keep_made_by(self._rules_code_of(key))

    def _rules_code_of(self, key: str) -> str:
        """What the rules of the practice of key run over the graph's project are made by now: its own rule files' versions
        (``RulesOfPractices.with_choices_of``), so a restart, or a commit to another practice's rules, runs none of its
        rules again (card c40dd5ee40a3)."""
        return RULES_OF_PRACTICES.with_choices_of(self._graph.patterns_project or self._graph.scope.folder, key, frozenset(self._graph.practices.opened))

    def _named_on(self, folder: Path, names: list[Path]) -> None:
        """Have the graph, open on folder, stand on the whole working copy opened by names, naming names, the files
        holding the hierarchy: set before anything is read, so the first read, as every later one, reads only what is
        named."""
        self._graph.scope = LoadScope(folder, names, over_whole=True)
        self.opened_by_names = True

    def _restored_by_names(self, folder: Path, names: list[Path]) -> GraphRebuilt | None:
        """Hold the graph saved for folder when it holds the practices chosen, on the same roots, with the same overlays,
        and keeps the manifest of what it read under the graph key a read makes now; then read again the files of names,
        those holding the hierarchy, that changed, were added or are gone since, and forget the nodes of every other file
        changed since, which is read again when a node of it is opened. Why the saved graph was not held, none when it
        was: when it was not, the graph is open on folder again by names (``_named_on``), holding no node."""
        graph = self._graph
        chosen, overlays = graph.practices.roots_by_key, list(graph.overlays)
        held_before = sum(len(practice.reading.in_graph.nodes()) for practice in graph.practices.opened.values())
        with SETTLED_HEAP.paused():
            try:
                saved = graph.practices.reopen_from(graph.saved_file)
            except SavedGraphUnusable as unusable:
                self._keep_stamps_of(unusable.rendered)
                return unusable.rebuilt
            graph.build.heap_settled_unwalked(held_before)
        overlays = self._overlays_held_with(saved, overlays)
        check = self._saved_checked(saved, chosen, overlays, names)
        if check.manifest is None:
            graph.overlays = overlays
            # The saved graph's nodes let go: open on folder again holding no node, still opened by names on names.
            self.open(folder)
            self._named_on(folder, names)
            self._keep_stamps_of(saved.rendered)
            return check.rebuilt
        self._take_manifest_of(saved)
        self._names_changed_read(check, {check.manifest.file_key.name_of(path) for path in names})
        self._rules_ran_as_saved()
        self.whole_check.checked_as_saved(saved.manifest.file_key)
        return None

    def _overlays_held_with(self, saved: SavedGraph, overlays: list[str]) -> list[str]:
        """The overlays the graph holds saved with: the saved graph's own, laid on the graph, when the graph keeps a saved
        graph's overlays (``Graph.keeps_saved_overlays``) and saved applied every one of overlays; else overlays, as
        asked. A checkout's one graph lays the overlays of every session holding it, fewer just after a restart than when
        it was saved, so asking for exactly those threw the save away and read the whole working copy (card
        9b39e3b56078)."""
        graph = self._graph
        asked = set(overlay_names(overlays))
        if not graph.keeps_saved_overlays or not asked <= set(overlay_names(saved.overlays)):
            return overlays
        graph.overlays = overlay_names(saved.overlays)
        return list(graph.overlays)

    def _saved_checked(self, saved: SavedGraph, chosen: dict[str, Path], overlays: list[str], names: list[Path]) -> ManifestCheck:
        """The manifest saved keeps checked against the files of names as they are now and those it read; with no
        manifest, and why the saved graph cannot be held, when it keeps none, or holds other practices, roots or
        overlays than chosen and overlays."""
        if saved.manifest is None:
            return ManifestCheck(GraphRebuilt("the saved graph keeps no manifest of the files it was read from"), None, None)
        differences = saved.differences_from(chosen, overlays)
        if differences:
            return ManifestCheck(GraphRebuilt.from_reasons(differences), None, None)
        return saved.manifest.check(GraphSources(self._graph).key, self._candidates_of(saved.manifest, names))

    def _rules_ran_as_saved(self) -> None:
        """Have each node held as it was saved whose rules ran, by the rules made as they are now, say so: what they found
        is saved on it (*RulesNotRun* keeps the nodes they have not run on, and what made them), so a check finds it
        judged and reads its file no more, and a view shows it passing or broken rather than unchecked. What rules made
        otherwise found is let go of, so no node shows it. The files changed since are those changed since saved."""
        for key, practice in self._graph.practices.opened.items():
            not_run = RulesNotRun(practice.reading.in_graph.root)
            nodes = practice.reading.in_graph.nodes()
            if not_run.made_by != self._rules_code_of(key):
                for node in nodes:
                    node.rules_wait()
                continue
            waiting = not_run.nodes
            for node in nodes:
                if node.node_id not in waiting:
                    node.rules_were_run()

    def _candidates_of(self, manifest: GraphManifest, names: list[Path]) -> list[Path]:
        """The files a saved graph opened by names is checked against: those holding the hierarchy as they are listed
        now, and each the saved graph read that is still there, so one gone since is found removed."""
        kept = [manifest.project / name for name in manifest.file_key.paths]
        return sorted(set(names) | {path for path in kept if path.exists()})

    def _names_changed_read(self, check: ManifestCheck, names: set[str]) -> None:
        """Read again what check found changed among names, those holding the hierarchy, and each file gone since; forget
        the nodes of every other changed file, and keep it out of the manifest, so it is read when a node of it is
        opened. A file added since outside names is not read, as on a graph opened by names it never was."""
        found = check.files
        project = check.manifest.project
        to_read = [name for name in found.files_to_read if name in names or name in found.removed]
        to_forget = [name for name in found.changed if name not in names]
        manifest = check.manifest.without(to_forget + [name for name in found.added if name not in names])
        if to_forget:
            self._graph.build.forget([project / name for name in to_forget])
        if not to_read:
            self._graph.manifest = manifest
            return
        self._refresh([str(project / name) for name in to_read], BuildTask(BuildStep.REFRESH, checks=False), manifest)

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
        node no practice holds, or a group of a node's links, has nothing of its own to read. An area of a practice's
        root reads only what the overlays hang in it (``GraphOverlay.files_viewed``), such as the CDD annotations."""
        if self.opened_by_names and node.practice is not None and node.is_area:
            self._open_overlays_viewed(node)
            return
        if self.opened_by_names and node.practice is not None and not node.is_group:
            reading = node.practice.reading
            if reading.names_listed.add(reading.folders_listed_by(node)):
                self._names_held_again()
            viewed = reading.files_viewed(node)
            self.open_files(viewed)
            if node.type in reading.types_showing_links:
                self.open_files(self._linked_in(viewed, node))
            self._read_written_again(viewed)
            self._open_overlays_viewed(node)

    def _linked_in(self, files: list[Path], node: Node) -> list[Path]:
        """The files those of files link, by each practice switched on (``PracticeReading.files_linked_in``), such as the
        code a story test imports, which its steps invoke and observe: the trees are read with no file named (card
        9b39e3b56078), so a step opened with its story test links what it reaches only once these are read too. Only a
        node of ``types_showing_links`` reads them, such as a scenario, whose steps show with their links: a story or a
        sub-epic shows only names, so opening it reads no code. A class or a member of the code reads what the names its
        own code writes lead to (card ae4342470feb)."""
        return [linked for practice in self._graph.practices.opened.values() for linked in practice.reading.files_linked_in(files, node)]

    def _open_overlays_viewed(self, node: Node) -> None:
        """Read the files each overlay applied to node's practice names for what it hangs under node
        (``GraphOverlay.files_viewed``), asking again after each read, since what one read holds, such as a tool's
        shared base, names the next file; at most ``OVERLAY_READS_AT_ONCE`` times, so an overlay that names a file the
        read cannot take never holds the view."""
        overlays = self._graph.applied_patterns.overlays_for(node.practice)
        for _ in range(OVERLAY_READS_AT_ONCE):
            unread = [file for overlay in overlays for file in overlay.files_viewed(node) if not self.has_read(file)]
            if not unread:
                return
            self.open_files(unread)

    def written_by_edit(self, path: Path) -> None:
        """An edit made on the graph's nodes wrote the file at path: on a graph opened by names, the next view showing it
        reads it again, so what a read works out of the whole file, as how many methods a class has, is shown as it is
        now. Read at the view, not at the next edit, so a batch of edits of one file reads it once."""
        if self.opened_by_names:
            self._written_unread.add(whole_path(path))

    def _read_written_again(self, files: list[Path]) -> None:
        """Read again each of files an edit wrote since the graph read it (``written_by_edit``), as a refresh does."""
        written = [file for file in dict.fromkeys(whole_path(Path(each)) for each in files) if file in self._written_unread]
        if not written:
            return
        self._written_unread.difference_update(written)
        with self.taken():
            with self._graph.files_waiting.opened_beside(self._graph):
                self.refresh([str(file) for file in written if file.is_file()], checks=False)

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

    def open_path(self, practice_key: str, read_path: str, linked: bool = True) -> None:
        """Read what the node at read_path holds, and of each node above it what holds the path below it
        (``PracticeReading.files_toward``), as an edit of that node asks before it writes: an edit of a story's notes on
        the story map writes its scenarios file too, a step under a story is held only once the story's scenarios file
        is read, and a class card is joined to its class only once the code declaring it is read. Unless linked is false,
        what an edit of the node checks among the files its links reach is read too. A path opened while the graph held
        what it holds now reads nothing again (*PathsOpened*)."""
        if not self.opened_by_names or self._paths_opened.holds(practice_key, read_path, linked):
            return
        self.open_files(self.files_toward(practice_key, read_path, linked))
        self._paths_opened.add(practice_key, read_path, linked)

    def files_toward(self, practice_key: str, read_path: str, linked: bool = True) -> list[Path]:
        """What ``open_path`` reads for read_path, and what a practice whose nodes link to it names with its own files: of
        each node above it and at it, what holds the path below it, and, when linked, what an edit of the node at it
        checks among the files its links reach (``PracticeReading.files_linked_from``)."""
        reading = self._graph.practices.named(practice_key).reading
        parts = read_path.split("/")
        toward = [path for end in range(1, len(parts) + 1) for node in reading.in_graph.nodes_at_path("/".join(parts[:end])) for path in reading.files_toward(node, "/".join(parts[end:]))]
        if not linked:
            return toward
        return [*toward, *(path for node in reading.in_graph.nodes_at_path(read_path) for path in reading.files_linked_from(node))]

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

    def open_files_linked(self, files: list[Path]) -> None:
        """Read files as ``open_files`` does, then make at once the links that read owes the practices that read after
        them (*LinksOwed*), for an edit that needs those links before it answers: a relink of a UX map's link that waits
        for a story file nobody opened, which only that practice's read again settles."""
        with self.taken():
            self.open_files(files)
            self._owed_links_made()

    def open_files_linked_after(self, files: list[Path]) -> None:
        """Read files as an edit's read reads them (``open_files``), only the practices that may read them, holding the
        graph's reads for that alone, then take the reads again to make the links that read owes the practices reading
        after them (*LinksOwed*), so a call waits on one of the two, never on both: the read of every file on the
        background worker reads each file so. Read as one build, a new file of three lines held the reads 14 s, and one
        many others import 135 s (card bdf717056bba)."""
        self.open_files(files, links_after=True)
        with self.taken():
            self._owed_links_made()

    def open_files(self, files: list[Path], links_after: bool = False) -> None:
        """Read each of files the graph has not read yet and some practice reads, in this process and with no rule run.
        A file it has read is left as the graph holds it. With links_after, on a graph opened by names, only the
        practices that may read them are read, the links of the rest owed (*LinksOwed*) for the caller to make."""
        unread = [path for path in files if Path(path).is_file() and not self.has_read(path)]
        if not unread:
            return
        with self.taken():
            chosen = self._graph.practices.chosen
            unread = [*unread, *(found for path in unread for practice in chosen for found in practice.reading.files_read_with(Path(path)) if not self.has_read(found))]
            unread = [str(path) for path in unread if not self.has_read(path) and any(practice.reading.may_read([path]) for practice in chosen)]
            if unread and links_after and self.opened_by_names:
                with self._graph.files_waiting.opened_beside(self._graph):
                    self._refresh(unread, BuildTask(BuildStep.REFRESH, checks=False, links_after=True))
            elif unread:
                with self._graph.files_waiting.opened_beside(self._graph):
                    self.refresh(unread, checks=False)

    def _keep_stamps_of(self, rendered: SavedStamps | None) -> None:
        """Hold the render stamps a saved graph the graph could not use keeps, those whose drawing still matches: they say
        what is on disk, not what the graph was made under, so a UX drawing is still listed at its fidelity after an
        upgrade, and the next save keeps them (card 9fc3aeeed014)."""
        if rendered is not None:
            self._graph.render_stamps.restored_still_matching(rendered.stamps)

    def _take_manifest_of(self, saved: SavedGraph) -> None:
        """Hold the manifest saved keeps as the graph's, the graph now holding what it says, and the render stamps it
        keeps, when it keeps them, each as it was saved: a drawing a render wrote is listed at that render's fidelity
        again, and one changed by hand while no server ran is refused (card 264a2f807953)."""
        graph = self._graph
        graph.manifest = saved.manifest
        if saved.rendered is not None:
            graph.render_stamps.restored(saved.rendered.stamps)

    def load_saved(self, folder: Path, practices: list[str] | None = None, files: list[Path] | None = None) -> GraphRebuilt | None:
        """Open the graph on folder by names, unless it is open on folder already, then make it current (``current``),
        of practices alone when named, reading files, the files of the nodes a view shows. Why the graph was opened again
        rather than held as saved, or made current: none when nothing was dropped."""
        opened = self._graph.scope.folder
        dropped = None
        if opened is None or whole_path(opened) != whole_path(folder):
            dropped = self.open_names(folder)
        return self.current(practices, files) or dropped

    def edited_files(self) -> GraphLoaded:
        """Build each chosen practice from only the files the graph's scope names, as they are now, and run its rules
        on them; the saved graph is never touched."""
        with self.taken():
            self._loaded_named = self._graph.scope
            return GraphLoaded(f"Loaded {self._read_named('Reading the edited files')} edited files.")

    def practice_roots(self) -> GraphLoaded:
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
            graph.scope = self._loaded_named = scope
            graph.practices.choose(chosen)
            states = RefreshedFiles.states_of(scope.named or [])
            read = self._read_named("Reading the practice roots")
            self._roots_read.keep(states, graph.build.revision)
            return GraphLoaded(f"Loaded {read} files under the practice roots.")

    def _holds_roots(self, scope: LoadScope, chosen: dict[PracticeGuidance, Path]) -> bool:
        """Whether the graph holds the practices chosen read from exactly the files scope names, as they are now: its
        last load of the practices' roots read them, and nothing changed in the graph since."""
        graph = self._graph
        if graph.practices.chosen != list(chosen) or graph.practices.roots_by_key != {practice.key: root for practice, root in chosen.items()}:
            return False
        return graph.scope.named == scope.named and self._roots_read.hold(scope.named or [], graph.build.revision)

    def current(self, practices: list[str] | None = None, files: list[Path] | None = None) -> GraphRebuilt | None:
        """Make a graph opened by names hold the working copy as it is now before it is read (``_made_current_by_names``),
        of practices alone when named, reading files, the files of the nodes a call names; why it was opened by names
        again, or none. A graph not opened by names holds the files a call named and nothing else, so nothing is read
        into it. The changes its Change Log keeps are replayed once."""
        self.refused_once_let_go()
        rebuilt = self._made_current_by_names(practices, files) if self.opened_by_names else None
        self._replayed_once()
        return rebuilt

    def _made_current_by_names(self, practices: list[str] | None, files: list[Path] | None) -> GraphRebuilt | None:
        """Make a graph opened by names current, in this process: once for each practice, read again each file it has
        read that changed since, and the files of names added since, such as a new module card; opened by names again
        when the practices or overlays it was read for changed, saying why. Then read files, the files of the nodes a
        call asks for, that it has not read yet. One of files the graph read, changed by hand since, is not read again
        here: an edit takes the hand edit as it writes and tells the chat when they conflict, and a node tool that finds
        no node at the path it names reads it then (``read_changed_by_hand``), as after a merge renamed the node (card
        556ebd3823f5). A node the Change Log's replay loads reads nothing: the replay runs against
        the graph made current before it, and a story change replayed loaded the story
        map, whose files read then took 27 s of a node edit's 1 s (card 68a06042552d)."""
        if self._replaying_on is threading.current_thread():
            return None
        with self.taken():
            graph = self._graph
            folder = graph.scope.folder
            if folder is None or not graph.practices.held:
                return None
            self._choose_every_practice(folder)
            rebuilt = self._opened_again_if_stale()
            if rebuilt is None and (graph.manifest is None or practices is None or not self.holds_whole_read):
                rebuilt = self._names_read_again(folder)
        self.open_files(files or [] if practices is not None else self._opened_at_once(files or []))
        if practices is None or self._owes_links_to(practices):
            # A call naming no practice, such as a view drawing the whole graph, finds every practice linked, and a call
            # naming a practice that owes its links finds it linked.
            with self.taken():
                self._owed_links_made()
        return rebuilt

    def _opened_again_if_stale(self) -> GraphRebuilt | None:
        """Open a graph opened by names by names again when a failed refresh left it stale, which may have left it
        holding neither the old nodes of a file nor the new: why, or none when it was not stale. Nothing is read whole:
        the nodes opened since are read again as they are opened."""
        rebuilt = self._stale_because
        if rebuilt is None:
            return None
        report_progress(rebuilt.progress)
        self.open_names(self._graph.scope.folder)
        return rebuilt

    def _opened_at_once(self, files: list[Path]) -> list[Path]:
        """The first ``FILES_OPENED_AT_ONCE`` of files, those a view lists, that a practice reads and the graph has not
        read (``waiting_among``): the rest stay not read yet until a view opens them. A file no practice reads is never
        among them, since ``open_files`` reads nothing of it: ten notes listed first were taken on every call, and the
        code listed after them was never read (card 14a76208644d). Asked once the graph is current, since one just given
        other overlays holds no manifest to tell what it read."""
        return self.waiting_among(files)[:FILES_OPENED_AT_ONCE]

    def waiting_among(self, files: list[Path]) -> list[Path]:
        """Those of files, which a view lists, that a practice switched on reads and the graph has not read yet. A
        practice switched off is held and read all the same, but no view shows it, so it reads nothing for a view: with
        Stories alone on, BDD, which names no file of its own, had every code file listed read ten a call and named the
        rest waiting, and the count never went down (card e7d15976627e)."""
        if not self.opened_by_names:
            return []
        shown, is_read_by = self._graph.practices.shown.values(), self.files_not_read.is_read_by
        return [file for file in files if file.is_file() and not self.has_read(file) and any(is_read_by(practice, file) for practice in shown)]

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
            return self.open_names(folder)
        if self._changes_told_read(sources):
            return None
        self._changes_watched(graph.manifest.project)
        gone = [str(folder) for folder in self._folders_named if not folder.is_dir()]
        if gone:
            self._folders_named = [folder for folder in self._folders_named if folder.is_dir()]
            self.refresh(gone, checks=False)
        with WALKS.walked_once():
            names = {whole_path(path) for practice in graph.practices.chosen for path in practice.reading.files_of_names()}
        kept = [graph.manifest.project / name for name in graph.manifest.file_key.paths]
        check = graph.manifest.check(sources.key, sorted(names | {path for path in kept if path.exists()}))
        if check.manifest is None:
            self.open_names(folder)
            return check.rebuilt
        self._read_changed(check)
        self._names_held_again()
        self._changes_told_since_check = self._changes is not None
        return None

    def _changes_watched(self, project: Path) -> None:
        """Begin taking the files written under project from now on, before every file is checked, so a file written
        while the check runs is told at the next; the changes told before are let go of, since the check looks at
        every file."""
        changes = self._changes
        if changes is not None and changes.folder == project:
            changes.taken()
            return
        if changes is not None:
            changes.close()
        self._changes = FolderChanges.of(project)

    def _changes_told_read(self, sources: GraphSources) -> bool:
        """Read again the files Windows told written since the graph was last made current (*FolderChanges*), in place
        of looking at every file: those the manifest keeps, and those added that hold a practice's names; whether that
        made the graph current. Not when no check of every file ran while the changes were taken, Windows lost some, a
        folder holding a kept file was renamed or removed, or the practices or overlays the graph was read for
        changed: every file is then checked, as before. With none told, the manifest held is kept as it is, so what a
        reading worked out from it still holds (*FilesNotRead* ``is_any_of``)."""
        graph, changes = self._graph, self._changes
        manifest = graph.manifest
        if not self._changes_told_since_check or changes is None or changes.folder != manifest.project or sources.key.differences_from(manifest.graph_key):
            return False
        told = changes.taken()
        if told is None:
            return False
        key, project = manifest.file_key, manifest.project
        kept, added = [], []
        for name in told:
            if name == ".git" or name.startswith(".git/"):
                continue
            if key.state_of(name) is not None:
                kept.append(name)
                continue
            path = project / name
            if path.is_file():
                added.append(name)
            elif not path.is_dir() and key.holds_under(name):
                return False
        if added:
            with WALKS.walked_once():
                names = {whole_path(path) for practice in graph.practices.chosen for path in practice.reading.files_of_names()}
            kept += [name for name in added if whole_path(project / name) in names]
        if kept:
            self._read_changed(manifest.checked_among([project / name for name in kept]))
        if kept or added:
            self._names_held_again()
        return True

    def _read_changed(self, check: ManifestCheck) -> None:
        """Read again the files check found changed, added, or removed, in one refresh whose save, with the manifest
        check made, is put off; with none, keep that manifest, whose times are the files' now, and read nothing. No rule
        runs on them: making the graph current is for showing it, and a validate runs the rules when a person asks, so
        a restart onto a few changed files does not hold the graph for the minutes the rules take."""
        files = check.files.files_to_read
        if not files:
            self._graph.manifest = check.manifest
            return
        project = check.manifest.project
        self._refresh([str(project / name) for name in files], BuildTask(BuildStep.REFRESH, checks=False, links_after=self._links_after(False)), check.manifest)
        self._owed_links_after_answer()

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

    def _replayed_once(self) -> None:
        """The first time the graph holds the files as they are now, replay every change its Change Log keeps that an
        active format has not written (``Graph.replayed_from_log``), such as a change kept before a stopped server wrote
        it: the files hold each change their format has passed, and the graph read them as they are, so no change is
        made twice. A log that cannot be read refuses the load, and it is replayed again on the next.

        The practices whose changes wait are made current first, once, as the call that loads
        the graph builds: a call naming another practice, such as a UX screen's, checked only its own files. Only the
        files those changes were made in are named, as a view names the files it shows (``_read_changed_of``). It waits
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
                    self.made_current_waiting([practice], files)
            self._replaying_on = threading.current_thread()
            try:
                graph.replayed_from_log()
            finally:
                self._replaying_on = None
        except ChangeLogUnreadable:
            self._replayed = False
            raise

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
            self.refresh(changed, checks=False)
        return bool(changed)

    def _created_since_read(self, key: FileKey, path: Path) -> bool:
        """Whether path is a file key never kept, on disk now, that a chosen practice may read (``may_read``, which each
        practice tells by the file's name and place): once read, the manifest keeps it, so this is asked again only of
        a file no practice reads (card 641b33513776)."""
        return key.added_since_read(path) and any(practice.reading.may_read([path]) for practice in self._graph.practices.chosen)

    @property
    def holds_whole_read(self) -> bool:
        """Whether the graph, opened by names, holds the whole working copy, with the manifest of what it read and no
        failed refresh since. It says a node is found where it is, never that a rule looked at it: a graph opened by names
        holds the whole working copy with most files unread and no rule run, and a caller that says there is no violation
        asks its whole check instead (*WholeCheck*)."""
        graph = self._graph
        return graph.manifest is not None and graph.scope.over_whole and self._stale_because is None

    def _choose_every_practice(self, folder: Path) -> None:
        """Choose every practice the graph holds on folder, as a current graph reads them; a graph that held others, or
        held them on other roots, no longer holds what its manifest says."""
        graph = self._graph
        every = {practice: folder for practice in graph.practices.held.values()}
        wanted = {practice.key: whole_path(folder) for practice in every}
        if {key: whole_path(root) for key, root in graph.practices.roots_by_key.items()} != wanted:
            graph.manifest = None
            graph.practices.choose(every)

    @contextmanager
    def unchanging(self, practices: list[str] | None, within: float | None = None) -> Iterator[None]:
        """Keep every other call from changing what the graph holds while the block runs: the Change Log's turn, which
        each edit takes, then the graph's reads, which a refresh holds while it drops a file's nodes and reads them
        again, always taken in this order. A node tool finds its node, and an edit is made
        from finding its nodes to changing them, in such a block: the first story call after a restart, whose own
        thread read again a story test changed since, found the story with none of its scenarios, and was told the story
        is on no story map (card a8f3f31312ab). The links owed to practices, the keys of the practices the block edits,
        are made before it takes the turn. A thread that holds the reads already, as an after-edit check does, waits for
        no turn: no edit is being made while it holds them, and an edit waiting for them may have the turn. within, when
        given, is how many seconds the block waits for the turn and the reads together: past it, it stops with
        *GraphHeldElsewhere* having changed nothing, as a page's edit does, which would otherwise say Saving with no end
        while a long read holds the graph (card d0a4d2f67de2)."""
        wait = _WaitLimit(within) if within is not None else None
        if self.changing.is_held_here:
            with self.taken():
                yield
            return
        turn_held_before = self._graph.changes.holds_turn
        while True:
            if not turn_held_before:
                self._owed_links_made_holding_no_turn(practices)
            with self._turn_taken(wait), self._taken_by(wait):
                if not turn_held_before and self._owes_links_to_named(practices):
                    # A read left links owed while this thread waited for the turn: the turn is let go for the links too.
                    continue
                if turn_held_before:
                    # An edit of a batch, which made the links it owed before it took its turn: only those a read inside
                    # the batch left owed since, on a practice it edits.
                    self._owed_links_made_for(practices)
                yield
                return

    @contextmanager
    def _turn_taken(self, wait: _WaitLimit | None) -> Iterator[None]:
        """The Change Log's turn, waited for no longer than wait leaves, when one is given: past it the call stops with
        *GraphHeldElsewhere*, naming the call that holds it."""
        turns = self._graph.changes.taking_turns
        if not turns.acquire(timeout=wait.left if wait is not None else -1):
            raise GraphHeldElsewhere(turns.held_by, wait.seconds if wait is not None else 0)
        try:
            yield
        finally:
            turns.release()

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

    def changed_in_place(self, files: list[Path], change: Callable[[], bool]) -> bool:
        """Make change on what the graph holds, waiting while another call changes it, and when change says it made
        it, keep files, just written, as read as they are now, so the next current reads none of them again: change
        made on the graph what reading them would. Whether change was made; when it was not, files are left to be read.

        The explorer trees are not placed for change: a node's parent and children place them as they are read
        (``Node.parent``), and a change that moves a node queues its practice's tree to be placed again, so an edit
        answers without placing every node of a practice it never reads the tree of."""
        with self.taken():
            if not change():
                return False
            manifest = self._graph.manifest
            if manifest is not None:
                self._graph.manifest = manifest.read_with_added(files)
            self.changed_unsaved()
            return True

    def changed_unsaved(self) -> None:
        """The graph changed and its file does not hold the change: write it once the changes stop, or before the file
        is read (``saving``), when the graph holds the whole working copy as read, as a restarted server trusts. A graph
        opened by names saves too: its manifest keeps only the files it read, so the next open by names reads again what
        changed of those and the rest when a node of theirs is opened."""
        if self.holds_whole_read:
            self.saving.add()

    @property
    def manifest_held(self) -> GraphManifest | None:
        """The graph's manifest as true to what the graph holds now: the files of each refresh under way, which keeps
        them as read before it has read them, kept as the manifest kept them before it (*ReadsAhead*), so a save while
        a refresh reads never tells the next server the graph holds files it does not (card 4f01d4c31b2c)."""
        return self._ahead.held(self._graph.manifest)

    def save_whole(self) -> None:
        """Write the graph to its JSON file with its manifest when it holds the whole working copy as read, and nothing
        when it holds less, or may hold half a failed refresh: a restarted server trusts what the file holds. A file a
        refresh under way reads is saved as the manifest kept it before (``manifest_held``)."""
        with self.taken():
            if self.holds_whole_read:
                self._graph.save_json()

    def refresh(self, paths: list[str], checks: bool = True) -> GraphLoaded:
        """Read again exactly the files at paths into the graph held in memory, running the rules on them unless checks
        is off, as for a view that shows no violations. On a graph opened by names a refresh that runs no rule, as an
        edit's read of the files it opens or writes for a chat's call, reads only the practices that may read them, and
        the links of the practices that read after those are made after the call answers (*LinksOwed*)."""
        with self.taken():
            loaded = self._refresh(paths, BuildTask(BuildStep.REFRESH, checks=checks, links_after=self._links_after(checks)))
            self._owed_links_after_answer()
            return loaded

    def _links_after(self, checks: bool) -> bool:
        """Whether a refresh running the rules as checks says reads only the practices its files name, the links of the
        rest made after the call answers: one for a chat's call on a graph opened by names that runs no rule, as an
        edit's read of the files it opens. Any other caller, such as a spec or a command, waits for its own read, so it
        reads every practice in one build."""
        return self.opened_by_names and not checks and answers_a_chat()

    def _owed_links_after_answer(self) -> None:
        """Have the links refreshes for edits owe made (*LinksOwed*): for a chat's call, on the process's background
        worker once the call lets the graph's reads go, so an edit answers without reading every practice that links to
        the file it opened (card 68a06042552d); for any other caller, such as a spec or a command, at once, so its next
        read finds every practice linked. Only a graph opened by names owes links. A call arriving while the build runs
        waits for it, about 0.6 s for a new code file on this repository."""
        if not self.opened_by_names:
            return
        owed = self._graph.build.links_owed
        if not owed.owed:
            return
        if not answers_a_chat():
            self._owed_links_made()
            return
        if owed.starts_thread():
            BACKGROUND_WORKER.run("links owed, linking the practices an edit's read left to what it read", self._owed_links_made_in_background)

    def _owed_links_made_in_background(self) -> None:
        """Make the links owed on the process's background worker (*BackgroundWorker*), holding the graph's reads for
        that build alone; a graph let go of meanwhile owes nothing any more."""
        try:
            with self.taken():
                self._owed_links_made()
        except GraphLetGo:
            self._graph.build.links_owed.dropped()

    def _owed_links_made(self) -> None:
        """Read again, in one build over the files the refreshes for edits read, every practice that owes its links
        (*LinksOwed*, ``BuildStep.LINK``), running no rule, holding the graph's reads. None owing, as on any graph not
        opened by names, nothing is read. A build that fails puts the graph's scope back and owes nothing any more: it
        marks the graph stale (``_build_or_mark_stale``), so the next read opens it by names again, every practice linked."""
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

    def run_rules_batch_not_yet_run(self) -> bool:
        """Run the next batch of the rules the graph's refreshes that ran none have not yet run (*RulesNotRun*, *RulesBatchNotYetRun*),
        as a refresh of no files that runs the rules: one check over the whole of a
        practice whose reads those refreshes changed, or the node rules of a few hundred nodes they reached, as the next
        refresh with the rules would. A catch-up runs them a batch at a time, giving way between
        batches to the calls waiting for the graph: a running of all of it in one refresh held the graph a
        minute, so a check arriving meanwhile waited it out (card c62eddea46ce). Whether it ran a batch: none for a graph that has no rule not yet run, does not hold the whole working copy
        as read, or whose batch stayed not yet run, as a build that failed leaves it, so the running never goes on for ever."""
        with self.taken():
            if not self.holds_whole_read:
                return False
            # Results another code made, as a graph opened again from a save made before the code changed holds, are run
            # again by this code first, as a check runs them (``_read_around``).
            self._forget_rules_made_otherwise()
            rules_batch = RulesBatchNotYetRun.from_rules_not_run(self._roots_opened(), self._whole_checks_opened(), self._batch_sizes)
            if rules_batch is None:
                return False
            started = time.monotonic()
            self._rules_batch_run(rules_batch)
            ran = RulesBatchNotYetRun.from_rules_not_run(self._roots_opened(), self._whole_checks_opened(), self._batch_sizes) != rules_batch
            self._batch_sizes.took(rules_batch, time.monotonic() - started)
            return ran

    def _rules_batch_run(self, rules_batch: RulesBatchNotYetRun) -> None:
        """Run rules_batch as a refresh of no files that runs the rules."""
        graph = self._graph
        report_progress(f"Running the rules not yet run, {rules_batch.practice}")
        graph.scope = graph.scope.refreshing([])
        self._build_or_mark_stale(BuildTask(BuildStep.REFRESH, checks=True, rules_batch=rules_batch))
        self.changed_unsaved()

    def _has_rules_not_run(self) -> bool:
        """Whether the rules of a practice the graph holds open have not yet run its refreshes that ran none (*RulesNotRun*)."""
        return any(RulesNotRun(root).any_not_run for root in self._roots_opened().values())

    def _whole_checks_opened(self) -> dict[str, frozenset[str]]:
        """The slugs of the checks over the whole practice of each practice the graph holds open, by the practice's key:
        what a batch of a whole check runs of the rules not yet run by name."""
        return {
            key: frozenset(slug for slug, check in practice.reading.checks().items() if check.checks_whole_practice)
            for key, practice in self._graph.practices.opened.items()
        }

    def _roots_opened(self) -> dict[str, Node]:
        """The root of each practice the graph holds open, by the practice's key, which keeps what its rules have not yet run."""
        return {key: practice.reading.in_graph.root for key, practice in self._graph.practices.opened.items()}

    @contextmanager
    def in_background(self) -> Iterator[None]:
        """Run this thread's reads in the background while inside, as the links an edit's read left are made: they give
        way to every call waiting for the graph's reads (``give_way``, ``must_give_way``)."""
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
        """Whether this thread runs its reads in the background and a call waits now for the graph's reads: a thread
        that is not run in the background, other runs in the background left out, since two of them giving way to each
        other would take turns for ever."""
        thread = threading.get_ident()
        with self._background_guard:
            background = set(self._background)
        if thread not in background:
            return False
        return bool(self.changing.waiters - background)

    def give_way(self) -> None:
        """On a thread whose reads run in the background, let the graph's reads go while a call waits for them
        (``must_give_way``), and take them back once none does: a call that waited behind a restart's
        whole catch-up waited minutes (card 01e03b756548). Nothing on any other thread."""
        if not self.must_give_way:
            return
        with self.changing.let_go(), THREAD_WAITS.waiting():
            while self.must_give_way:
                time.sleep(_GIVE_WAY_LOOK_SECONDS)

    def holds_none_of(self, files: list[str | Path]) -> bool:
        """Whether a refresh of files, each absolute or from the graph's folder as a refresh names them, would give the graph nothing, so a caller that only reads what the
        graph holds of them need not wait on one (card 16954ff0f043):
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

    def broken_in(self, file: Path, every_file: bool = False) -> BrokenInFile:
        """What every rule, those that link files and practices too, finds broken in file, for a caller that shows it: on a
        graph opened by names once its whole check read the file and what bears on it (*WholeCheck*), with the read of
        every file begun first when every_file asks it, as the Cross-file switch does; and on any other graph as it holds
        it."""
        return self.whole_check.broken_in(file, every_file) if self.opened_by_names else BrokenInFile.in_graph(self._graph, file)

    @property
    def every_file_read(self) -> EveryFileRead:
        """The read of every file a check at hardening, or with the Cross-file switch on, begins (*EveryFileRead*)."""
        return self.whole_check.every_file_read

    @property
    def every_file_said(self) -> str:
        """What a check says of the read of every file: how far it is while it runs, or that it failed; nothing on a graph
        not opened by names, before it began, or once it ended well."""
        return self.every_file_read.said if self.opened_by_names else ""

    def checked_at(self, named: list[Path], paths: list[str], practices: list[str] | None, checked: Path | None) -> int:
        """Check named, the files at paths no rule has judged as they are now, on this graph, opened by names: read again each file it read that changed since, read named, then what
        they use and what uses them (*UsesAround*), and no other file; run the rules of practices, by their keys, or of
        every practice, on the nodes at paths, and each check over a whole practice on what was read; and write at
        checked, when the caller reads a document, the nodes at paths with every broken rule found in them. Answers how
        many files a practice reads the graph has not read, which the checks over a whole practice did not see: a read of
        every file took this repository four minutes, while every call beside it waited (card 23b4b00b0916)."""
        with self.taken():
            self._made_current_by_names(None, None)
            read_before = [file for file in {*named, *self.files_at(paths)} if self.has_read(file)] if self._rules_made_otherwise() else []
            self.open_files(named)
            self.open_files(UsesAround(self._graph, named).files)
            self._read_around([self._graph.manifest.file_key.name_of(file) for file in read_before], paths, practices)
            if checked is not None:
                CheckedFiles(paths, checked).write(self._graph)
            return len(self.waiting_among(GraphSources(self._graph).files))

    def files_at(self, paths: list[str], changed: list[str] = []) -> list[Path]:
        """The files the graph has read at paths, each a file or a folder, with those of changed, files it has yet to read,
        in the order of their names, so what a check keeps of them is written in the same order every run."""
        folder = Path(self._graph.folder)
        tops = [whole_path(folder / path) for path in paths]
        read = [self._graph.manifest.project / name for name in sorted({*self._graph.manifest.file_key.names, *changed})] if self._graph.manifest else []
        return [file for file in read if any(file == top or top in file.parents for top in tops)]

    def _read_around(self, names: list[str], paths: list[str], practices: list[str] | None) -> None:
        """Read again the files of names, then run the rules of practices the nodes at paths are judged by and that have
        not yet run."""
        files = [str(self._graph.manifest.project / name) for name in names]
        self._forget_rules_made_otherwise()
        if files:
            self._refresh(files, BuildTask(BuildStep.REFRESH, checks=False))
        kept = SavedFiles(paths)
        opened = {key: practice for key, practice in self._graph.practices.opened.items() if practices is None or key in practices}
        kept.survey([practice.reading.in_graph for practice in opened.values()])
        for key, practice in opened.items():
            not_run = RulesNotRun(practice.reading.in_graph.root)
            checks = not_run.checks & self._whole_checks_opened()[key]
            nodes_not_run = not_run.nodes
            nodes = frozenset(node.node_id for node in practice.reading.in_graph.nodes() if node.node_id in nodes_not_run and kept.reads(node)) if nodes_not_run else frozenset()
            if checks or nodes:
                self._rules_batch_run(RulesBatchNotYetRun("batch", key, nodes=nodes, checks=checks))

    def _rules_made_otherwise(self) -> bool:
        """Whether the rules of a practice the graph holds are made otherwise now than when they last ran, such as by a
        limit the project's configuration changed: what a file read before measured was measured for the old rules, so
        a check reads the files it names again (``_forget_rules_made_otherwise`` forgets the measures)."""
        return any(RulesNotRun(practice.reading.in_graph.root).made_by != self._rules_code_of(key) for key, practice in self._graph.practices.opened.items())

    def _forget_rules_made_otherwise(self) -> None:
        """Have every rule of each practice whose results another code made run again, on what it reads now: what is left
        of them is kept as not yet run, and the results from now on as made by the practice's rules now."""
        whole_checks = self._whole_checks_opened()
        for key, practice in self._graph.practices.opened.items():
            in_graph = practice.reading.in_graph
            not_run = RulesNotRun(in_graph.root)
            code = self._rules_code_of(key)
            if not_run.made_by != code:
                practice.reading.forget_measures()
                not_run.add(set(whole_checks[key]), {node.node_id for node in in_graph.nodes()})
                not_run.keep_made_by(code)
                self.changed_unsaved()

    def refreshed(self, paths: list[str], checked: Path, joins: bool = False, practices: list[str] | None = None, every_file: bool = False) -> int:
        """Refresh the graph with exactly the files at paths and write the nodes read from them, as they save, at
        checked, as one change: no other call's load or refresh comes between the two, so a call that checks the files
        it names sees the graph its own refresh left, whatever other calls in the session do at the same time. The build
        writes them.

        A refresh that joins, as the check after each edit asks, joins the refreshes waiting for the graph that join
        too (``JoinedRefresh``): the first of them to take the graph refreshes every waiting one's files in one build and
        writes each one's own nodes at its own checked file, so a burst of edits that arrive while another refresh runs
        costs one more build, not one for each edit (defect #129). A check that joined a refresh another check carries
        out waits for its answer with the reads let go, however many times it holds them, as a session's check of a
        changed artifact holds them for its whole check: the check carrying it out takes the reads back to carry it
        out, and waited for ever behind the check waiting on it (card 9dff947f583e).

        A refresh that joins runs in the background (``in_background``): it reads its files with no rule run, then runs
        their rules a step at a time (``_read_then_ruled``, *RulesLeft*), giving way before it starts and before each
        step to every call waiting for the graph's reads, so an edit goes ahead of after-edit checks rather than wait
        out a whole check, about 24 s each on the cdd server's graph (card 9eb5fa46b8a1). A call arriving during one
        step, such as the TDD overlay's read, waits for that step.

        On a graph opened by names, a refresh that joins reads and checks its files in that graph, against what it has
        read; one that does not asks for a whole check, which reads them, and what bears on them, into that graph too,
        for the rules of practices alone when the call judges no other (``WholeCheck.checked_at``), beginning the read of every
        file in the background first when every_file asks it, as a validate at hardening does (*EveryFileRead*). Answers how
        many files changed since the last check were left out of it; none for any other refresh."""
        if not joins and self.opened_by_names:
            return self.whole_check.checked_at(paths, practices, checked, every_file)
        if not joins:
            with self.taken():
                self._refresh(paths, BuildTask(BuildStep.REFRESH, checked=CheckedFiles(paths, checked)))
            return 0
        joined = self._join(CheckedFiles(paths, checked, edited_only=True))
        with self.in_background(), self.taken():
            self.give_way()
            self._carry_out_joined(joined)
        self._answered_with_reads_let_go(joined)
        return 0

    def _answered_with_reads_let_go(self, joined: JoinedRefresh) -> None:
        """Wait for joined to answer, letting the reads go while it has not: the check carrying it out takes them to
        carry it out. A check whose own refresh answered it keeps them, so no other call takes the graph
        before the check ends (#135)."""
        if joined.is_answered:
            joined.answer()
            return
        with self.changing.let_go():
            joined.answer()

    def _join(self, checked: CheckedFiles) -> JoinedRefresh:
        """The joined refresh waiting for the graph, with checked added to it; a new one when
        none waits."""
        with self._joining:
            if self._waiting is None:
                self._waiting = JoinedRefresh()
            joined = self._waiting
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
            if self._waiting is joined:
                self._waiting = None
        try:
            self._read_then_ruled(joined.paths)
            for check in joined.checks:
                check.write(self._graph)
        except Exception as failure:
            joined.failure = failure
        finally:
            joined.answered()

    def _read_then_ruled(self, paths: list[str]) -> None:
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
            self._refresh(paths, BuildTask(BuildStep.REFRESH, checks=False), keeps_stale=True)
        self._rules_left_run(paths, left)

    def _holds_checked_as_they_are(self, paths: list[str]) -> bool:
        """Whether the graph's last refresh read exactly the files at paths, with those read with them, as they are now,
        and ran their rules, with nothing changed since (*RefreshedFiles*)."""
        graph = self._graph
        scope = graph.scope.refreshing(paths)
        if not scope.named or not graph.practices.chosen:
            return False
        return self._refreshed.hold(scope.also_naming(self._read_with(scope.named)).named or [], graph.build.revision)

    def _rules_left_run(self, paths: list[str], left: RulesLeft) -> None:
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
                self._rules_step_run(scope.also_naming(self._read_with(scope.named)), left)
        finally:
            self.changed_unsaved()

    def _rules_step_run(self, scope: LoadScope, left: RulesLeft) -> None:
        """Build the next steps of the rules stage over scope until a call waits for the graph's reads (*RulesLeft*),
        with the graph's scope put back once the build ends. A step that fails leaves the files as read and the graph
        not stale, since the read before it held them whole; the rules it did not run stay not run for the next check
        or the next whole check (``PracticeRuleRun.check``), and the failure is passed on to the check."""
        graph = self._graph
        before = graph.scope
        graph.scope = scope
        since = graph.build.revision
        try:
            self._build_or_mark_stale(BuildTask(BuildStep.RULES, rules_left=left))
        finally:
            graph.scope = before
        self._refreshed.ruled(since, graph.build.revision, left.finished)

    def apply_overlays(self, overlays: list[str]) -> Graph:
        """Apply pattern overlays and, when a folder is open with practices chosen, read it again with them: opened by
        names again where it was opened by names, else the files the graph was named read again; answer the graph, which
        now applies them."""
        graph = self._graph
        with self.taken():
            graph.overlays = list(overlays or [])
            if self.opened_by_names:
                self.open_names(graph.scope.folder)
            elif graph.scope.folder is not None and graph.practices.chosen and graph.scope.named:
                self._read_named("Reading the files again with the overlays")
        return graph

    def made_current_waiting(self, practices: list[str], files: list[Path] | None) -> None:
        """Make the graph current for practices as ``current`` does, waiting for a change another call is making, since
        what follows writes from it."""
        if self.opened_by_names:
            with self.taken():
                self._made_current_by_names(practices, files)

    def _read_named(self, progress: str) -> int:
        """Build each chosen practice from only the files the graph's scope names, as they are now, and run its rules on
        them, telling the caller progress first; answer how many files were read."""
        graph = self._graph
        report_progress(progress)
        graph.practices.open_chosen()
        graph.manifest = None
        graph.build.run(BuildTask(BuildStep.READ))
        return len(graph.scope.edited_files or [])

    def _refresh(self, paths: list[str], task: BuildTask, manifest: GraphManifest | None = None, keeps_stale: bool = False) -> GraphLoaded:
        """Read again the files at paths, as ``_refreshed_once`` does. The files a practice reads faster alone
        (``reads_apart``) are read first, in a build of their own (``BuildTask.reading_again``): a story map read with a
        few story tests read every story test again, 25 s of a refresh of 50 files (card f872a04f3ef5)."""
        first, rest = self._read_apart_first(paths)
        if first:
            self._refreshed_once(first, task.reading_again(), keeps_stale=keeps_stale)
        return self._refreshed_once(rest, task, manifest, keeps_stale)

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
        A stale graph is opened by names again first, or a graph not opened by names has every file it was named read again
        (``_named_read_again_stale``), unless the refresh keeps it stale, refreshing just those files. Files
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
            if self.opened_by_names:
                rebuilt = self._opened_again_if_stale()
                return GraphLoaded(self._refreshed_once(paths, task).message, rebuilt)
            return self._named_read_again_stale(scope, task)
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
            if not self.opened_by_names:
                self._loaded_named = self._loaded_named.also_naming(refreshing.named or [])
            states = RefreshedFiles.states_of(refreshing.named or [])
            held = self._held_before_hand_edits(scope.named or [])
            self._built_reading_ahead(task, manifest if manifest is not None else self._read_again(graph.scope.named or []))
            found = self._hand_edits_made(held, scope.named or [])
            # The hand edits' writes read the files that hold their nodes, each read naming its own files.
            graph.scope = refreshing
            self.changed_unsaved()
            self._refreshed.keep(states, graph.build.revision, task.checks)
            graph.edits_taken_out.were_read(refreshing.named or [])
            return GraphLoaded(" ".join([f"Refreshed {len(scope.named)} files.", *found.said]))
        if task.checked is not None:
            task.checked.write(graph)
        if scope.folder is None or not graph.practices.chosen:
            return GraphLoaded("No graph is open, so nothing was refreshed.")
        return GraphLoaded("None of those files is in the graph's folder, so nothing was refreshed.")

    def _held_before_hand_edits(self, named: list[Path]) -> FileNodesHeld | None:
        """The nodes each file a refresh names holds before it reads it, of the files changed since the graph read them,
        to tell what a person changed in them by hand. A file CDD wrote is kept in the manifest as written
        (``Graph._written_as_is``), so reading it again after an edit or a synch finds no hand edit in it; one a
        format's write failed on is left out, since the graph holds there the change the file never took. None for a
        refresh an edit makes while it runs (``ChangeLog.edit_made_here``), and for a graph that keeps no manifest of
        what it read, such as one loaded from named files, which cannot tell a hand edit from a write."""
        graph, log = self._graph, self._graph.changes
        if log.edit_made_here is not None or log.is_making or graph.manifest is None:
            return None
        failed = {whole_path(path) for each in graph.active_fidelity_formats for path in log.failures_at(each.format).values()}
        changed = [path for path in named if graph.manifest.file_key.changed_since_read(path) and whole_path(path) not in failed]
        return FileNodesHeld.of(graph, changed) if changed else None

    def _hand_edits_made(self, held: FileNodesHeld | None, named: list[Path]) -> HandEditsFound:
        """Make what a person changed by hand in the files named since held as node edits (*HandEdits*), in one edit of
        the change log, each written in every other format as graph.synch writes it."""
        if held is None:
            return HandEditsFound()
        graph = self._graph
        found = FileNodesHeld.of(graph, list(named)).edits_since(held)
        if not found.any_made:
            return found
        # The edit a node tool makes is kept whole in the change log; the module of edits imports the graph's reads.
        from harness.graph.files_of_edit import edit_whole

        with edit_whole(graph):
            HandEdits(graph).made(found)
        # What the place leaves unsettled is told of the graph the renames leave, every format holding them: while one
        # format held a node at its new path and the others at its old, the nodes beside it were read as only the
        # others held them.
        return FileNodesHeld.of(graph, list(named)).edits_since(held)

    def _built_reading_ahead(self, task: BuildTask, manifest: GraphManifest | None) -> None:
        """Have the graph keep manifest, which keeps the files its scope names as read, then carry the refresh task out:
        until it ends, a save keeps those files as the manifest kept them before (*ReadsAhead*)."""
        graph = self._graph
        reading = self._ahead.started(list(graph.scope.named or []), graph.manifest)
        graph.manifest = manifest
        try:
            self._build_or_mark_stale(task)
        finally:
            self._ahead.ended(reading)

    def _build_or_mark_stale(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        """Carry the refresh task out; when it fails, mark the graph stale with the reason before passing the failure on,
        since a refresh that stopped part way may have changed some practices and not others. A build from state starts
        from that graph, not the one held.
        A step of an after-edit check's rules stage (``BuildStep.RULES``) that fails leaves the graph not stale either:
        the read before it held the files whole, and the rules it did not run stay not run (*RulesLeft*)."""
        try:
            self._graph.build.run(task, state)
        except Exception as failure:
            if task.step is not BuildStep.RULES:
                self._stale_because = GraphRebuilt.from_failure(failure)
            raise

    def _named_read_again_stale(self, scope: LoadScope, task: BuildTask) -> GraphLoaded:
        """Read again every file the stale graph, not opened by names, was named by its last load and each refresh
        since (``_loaded_named``), with those of scope, instead of refreshing the files in scope alone, saying why, then
        write the nodes read from the files task checks. Naming only the last read's files dropped every other file's
        nodes (the reviews of cards 4a228d61e170 and 48f115024e9d)."""
        graph = self._graph
        rebuilt = self._stale_because
        report_progress(rebuilt.progress)
        graph.scope = self._loaded_named = self._loaded_named.also_naming(scope.named or [])
        read = self._read_named(rebuilt.progress)
        self._stale_because = None
        if task.checked is not None:
            task.checked.write(graph)
        return GraphLoaded(f"Read the {read} files again.", rebuilt)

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


class _WaitLimit:
    """How long a call waits for the graph at most, counted from when it began to wait (``GraphReads.unchanging``)."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        self._ends = time.monotonic() + seconds

    @property
    def left(self) -> float:
        """The seconds of the wait still left, none once it is over."""
        return max(0.0, self._ends - time.monotonic())
