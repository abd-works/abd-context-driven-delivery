"""WholeCheck. The graph a check of the whole working copy reads, beside a graph opened by names: every file read and
every rule run. A graph opened by names (``GraphReads.open_names``) holds the name of everything with most files unread and
no rule run, so it answers no violation wherever nothing looked for one."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, NamedTuple, TypeVar

from harness.agent_tools.thread_waits import WaitedTurn
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.graph.graph_manifest import content_hash
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedFiles, SavedGraphUnusable
from harness.graph.seed_graph import SeedGraph
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph

Read = TypeVar("Read")

# The folder, in the one a graph opened by names is kept in, that keeps the graph of its whole checks: apart, since each
# graph trims the change log beside the file it saves.
WHOLE_CHECK_FOLDER = "whole-check"


class FileJudged(NamedTuple):
    """What a check said of one file by the rules of one practice: the file's content then, whether the practice read any
    node from it, or wrote one's place in it as a module's card, without which no rule ran on it, and whether a rule is
    broken in a node read from it."""

    content_hash: str
    has_nodes: bool
    is_broken: bool


class WholeCheck:
    """The whole checks of a graph opened by names. "Names read" and "rules run" are two facts:
    ``GraphReads.holds_whole_read`` tells the first, so a tool finds any node by its path, and only this class the second,
    so a caller that finds no violation may say there is none. It holds them in a graph of its own, with its own
    practices, since reading the whole takes minutes: every edit and view goes on in the graph opened by names, which
    stays as small and quick as it was. The graph is made for the first whole check, saved in a folder of its own, and
    for each next one only the files changed since are read again. Where none was saved yet, as in a new ticket worktree,
    it starts from the one the repository's main checkout saved (``starts_from``, CDR 0007): read whole, this repository
    took four minutes."""

    def __init__(self, names: Graph) -> None:
        self._names = names
        self._graph: Graph | None = None
        # What each check that named files said of each of them, by practice, until the file changes (*FileJudged*).
        self._judged: dict[tuple[str, Path], FileJudged] = {}
        # The ids of the nodes of the graph opened by names that hold what a check found, not what their own rules did.
        self._told: set[str] = set()
        # One whole check reads at a time, its wait counted as waiting; the next finds what the one before read.
        self._reading = WaitedTurn()
        # The whole check another checkout saved, which the first one here starts from.
        self._seed: SeedGraph | None = None

    def starts_from(self, kept_in: Path, checkout: Path) -> None:
        """Have the first whole check start from the one checkout saved beside the graph it keeps in kept_in, and read
        again only the files that differ (*SeedGraph*)."""
        self._seed = SeedGraph(kept_in / WHOLE_CHECK_FOLDER / GRAPH_FILE_NAME, checkout)

    def held(self, apart: bool) -> Graph:
        """The graph holding every file as it is now with every rule run on it, built where apart says."""
        with self._reading:
            self._graph = graph = self._graph or self._opened()
            graph.reads.made_whole(apart)
            return graph

    def checked_at(self, paths: list[str], practices: list[str] | None, checked: Path, apart: bool) -> int:
        """Check the files and folders at paths by the rules of practices, or of every practice, and write their nodes at
        checked, as ``GraphReads.checked_at`` says; how many files changed since the check before are left to be read
        after the call. What it found is kept for the filter for broken rules, which then says what the report says, whatever
        the files read after the call leave for the rules to run again."""
        with self._reading:
            self._graph = graph = self._graph or self._opened()
            left = graph.reads.checked_at(paths, practices, checked, apart)
            with graph.reads.taken():
                files = graph.reads.files_at(paths)
                for key in graph.practices.opened:
                    if practices is None or key in practices:
                        self._judged.update({(key, file): judged for file, judged in self._judged_now(key, files).items()})
            return left

    def _judged_now(self, practice: str, files: list[Path]) -> dict[Path, FileJudged]:
        """What the rules of practice found in each of files, as the whole holds them."""
        in_graph, key = self._graph.practices.named(practice).reading.in_graph, self._graph.manifest.file_key
        judged = {}
        for file in files:
            named = in_graph.loading.from_root([file])
            nodes = [node for each in named for node in in_graph.naming_lines_of(each)]
            judged[file] = FileJudged(key.state_of(key.name_of(file)).content_hash, bool(nodes), any(node.violations for node in nodes if node.source_file in named))
        return judged

    def tell_names(self, paths: list[str] | None = None) -> None:
        """Give each node the graph opened by names read what this check found on it, where both read its file with the same
        content, or a folder it stands for, as a module's: its broken rules are shown, and its other rules pass. A node
        under paths, what a validate just checked, takes it whatever it held; any other takes it when its own rules have not
        run, or it held what a check before found. One whose rules are to run again is not checked."""
        whole, names = self._graph, self._names
        if whole is None or whole.manifest is None or names.manifest is None:
            return
        checked, read = whole.manifest.file_key, names.manifest.file_key
        alike = {name for name in read.names & checked.names if read.state_of(name).content_hash == checked.state_of(name).content_hash}
        named = SavedFiles(paths or [])
        for key, practice in names.practices.opened.items():
            in_whole, root = whole.practices.named(key).reading.in_graph, practice.reading.in_graph.source_root_path or names.folder
            not_run = RulesNotRun(in_whole.root)
            waiting, checks_wait = not_run.nodes, bool(not_run.checks) or not_run.made_by is None
            for node in practice.reading.in_graph.nodes():
                if node.source is None or not node.source.file:
                    continue
                covered = paths is not None and named.reads(node)
                if node.rules_have_run and not covered and node.node_id not in self._told:
                    continue
                found, file = in_whole.node(node.node_id), Path(root, node.source.file)
                name = checked.name_of(file)
                if found is None or not (name in alike or file.is_dir()):
                    continue
                if node.node_id not in waiting and (covered or not checks_wait or self._stands(key, file)):
                    node.rules_ran_as_on(found)
                    self._told.add(node.node_id)
                elif node.node_id in self._told:
                    node.rules_wait()
                    self._told.discard(node.node_id)

    def found_in(self, practice: str, files: list[Path]) -> dict[Path, FileJudged]:
        """What this check found the rules of practice say of each of files, of those that stand as it read them; a file
        changed since, or one whose rules have not all run, is left out."""
        whole = self._graph
        if whole is None or whole.manifest is None:
            return {}
        found = {file: self._judged[practice, file] for file in files if self._stands(practice, file)}
        in_graph = whole.practices.named(practice).reading.in_graph
        not_run = RulesNotRun(in_graph.root)
        if not_run.any_not_run or not_run.made_by is None:
            return found
        key = whole.manifest.file_key
        changed = set(key.changed_among(files))
        root = in_graph.source_root_path or whole.folder
        broken = {key.name_of(Path(root, node.source.file)) for node in in_graph.ruled_nodes() if node.source is not None and node.violations}
        for file in files:
            if file not in found and (name := key.name_of(file)) not in changed:
                found[file] = FileJudged(key.state_of(name).content_hash, True, name in broken)
        return found

    def broken_under(self, folders: list[str]) -> list[Path]:
        """Each file a check covered under one of folders, from the graph's folder, that a rule is broken in, sorted."""
        tops = [whole_path(Path(self._names.folder) / folder) for folder in folders]
        return sorted({file for (_practice, file), judged in self._judged.items() if judged.is_broken and any(top in file.parents for top in tops)})

    def without_nodes(self, practice: str) -> list[Path]:
        """Each file a check named that reads now as it did then, and that practice read no node from."""
        return [file for (key, file), judged in self._judged.items() if key == practice and not judged.has_nodes and self._stands(key, file)]

    def _stands(self, practice: str, file: Path) -> bool:
        """Whether a check that named file said what the rules of practice find in it as it reads now."""
        judged = self._judged.get((practice, file))
        return judged is not None and file.is_file() and content_hash(file) == judged.content_hash

    def read_saved(self, read: Callable[[Graph], Read], apart: bool) -> Read | None:
        """What read answers from the whole, when the graph opened by names has a saved file a graph of the whole working
        copy was saved in: that graph no longer writes it, so it says what was broken as an earlier server left it. None
        when there is no such file, or it keeps no manifest of the files it was read from, as a graph put there to be
        checked: the caller then checks that file, or what the fidelities wrote."""
        try:
            saved = self._names.saved_file.read()
        except SavedGraphUnusable:
            return None
        if saved.manifest is None:
            return None
        return self.held(apart).reads.read_whole(read)

    def let_go(self) -> None:
        """Let go of the graph of the whole checks once no check reads it, what it holds saved, with its worker."""
        with self._reading:
            graph, self._graph, self._judged = self._graph, None, {}
        if graph is None:
            return
        graph.reads.put_off.stop()
        graph.reads.saving.wait_until_saved()
        graph.build.stop_worker()
        graph.reads.let_go()

    def _opened(self) -> Graph:
        """A graph of the same practices, with instances of its own, on the same folder, patterns and overlays, opened
        from what the last whole check saved, here or, where none did, in the checkout it starts from."""
        names = self._names
        graph = type(names)([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key in names.practices.held])
        graph.kept_in = (names.kept_in or names.folder / ".context") / WHOLE_CHECK_FOLDER
        graph.failures_told = names.failures_told
        graph.reads.gives_way_to = names.reads
        # A check judges what the screens show: the files that wait are those of the graph whose edits wrote them.
        graph.files_waiting = names.files_waiting
        if names.patterns_project is not None:
            graph.use_patterns_of(names.patterns_project)
        graph.overlays = names.overlays
        graph.kept_in.mkdir(parents=True, exist_ok=True)
        graph.reads.open_saved(names.scope.folder, self._seed)
        return graph
