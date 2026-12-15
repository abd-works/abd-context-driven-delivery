"""WholeCheck. The graph a check of the whole working copy reads, beside a graph opened by names: every file read and
every rule run. A graph opened by names (``GraphReads.open_names``) holds the name of everything with most files unread and
no rule run, so it answers no violation wherever nothing looked for one."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Callable, TypeVar

from harness.agent_tools.thread_waits import WaitedTurn
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraphUnusable
from harness.graph.seed_graph import SeedGraph

if TYPE_CHECKING:
    from harness.graph.graph import Graph

Read = TypeVar("Read")

# The folder, in the one a graph opened by names is kept in, that keeps the graph of its whole checks: apart, since each
# graph trims the change log beside the file it saves.
WHOLE_CHECK_FOLDER = "whole-check"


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
        # Whether every rule has run in that graph, so what it holds no violation on was found with none.
        self._all_ran = False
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
            graph = self._graph or self._opened()
            self._graph, self._all_ran = graph, False
            graph.reads.made_whole(apart)
            self._all_ran = True
            return graph

    def refreshed(self, paths: list[str], checked: Path, apart: bool) -> None:
        """Read the files at paths again in the whole, as ``GraphReads.refreshed`` says, for a call that had the whole
        held first (``GraphReads.hold_whole``); held now for one that did not."""
        (self._graph or self.held(apart)).reads.refreshed(paths, checked, apart)

    def tell_names(self) -> None:
        """Give each node the graph opened by names read what this check found on it, in every file both read with the same
        content: the rules ran on that file as it stands there, so its broken rules are shown, and its other rules pass."""
        whole, names = self._graph, self._names
        if whole is None or not self._all_ran or whole.manifest is None or names.manifest is None:
            return
        checked, read = whole.manifest.file_key, names.manifest.file_key
        alike = {name for name in read.names & checked.names if read.state_of(name).content_hash == checked.state_of(name).content_hash}
        for key, practice in names.practices.opened.items():
            in_whole, root = whole.practices.named(key).reading.in_graph, practice.reading.in_graph.source_root_path or names.folder
            unchecked = [node for node in practice.reading.in_graph.nodes() if not node.rules_have_run and node.source is not None and node.source.file]
            for node in unchecked:
                found = in_whole.node(node.node_id)
                if found is not None and checked.name_of(Path(root, node.source.file)) in alike:
                    node.rules_ran_as_on(found)

    def found_in(self, practice: str, files: list[Path]) -> dict[Path, bool]:
        """Whether this check found a rule of practice broken in each of files, of those that stand as it read them; a file
        changed since, or one no whole check read, is left out."""
        whole = self._graph
        if whole is None or not self._all_ran or whole.manifest is None:
            return {}
        key = whole.manifest.file_key
        changed = set(key.changed_among(files))
        in_graph = whole.practices.named(practice).reading.in_graph
        root = in_graph.source_root_path or whole.folder
        broken = {key.name_of(Path(root, node.source.file)) for node in in_graph.ruled_nodes() if node.source is not None and node.violations}
        return {file: name in broken for file in files if (name := key.name_of(file)) not in changed}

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
            graph, self._graph, self._all_ran = self._graph, None, False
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
        # A check judges what the screens show: the files that wait are those of the graph whose edits wrote them.
        graph.files_waiting = names.files_waiting
        if names.patterns_project is not None:
            graph.use_patterns_of(names.patterns_project)
        graph.overlays = names.overlays
        graph.kept_in.mkdir(parents=True, exist_ok=True)
        graph.reads.open_saved(names.scope.folder, self._seed)
        return graph
