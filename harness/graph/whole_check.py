"""WholeCheck. The checks of a graph opened by names, run on that graph itself: a graph opened by names holds the name of
everything with most files unread and no rule run there, so a check reads the files it names that no rule has judged as
they are now, what they use and what uses them, and runs the rules on them; what the rules found stays on the nodes,
and is saved with them in the graph's file, so the next server opens the graph with it (the person, 2026-12-16)."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

from harness.graph.every_file_read import EveryFileRead
from harness.graph.files_since_check import FilesSinceCheck
from harness.graph.graph_manifest import content_hash
from harness.graph.graph_sources import GraphSources
from harness.graph.practice_rule import SCOPE_ALL
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.uses_around import FileUses, UsesAround
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_manifest import FileKey
    from harness.graph.graph_rules_collection import GraphRule
    from harness.graph.violation import Violation
    from harness.guidance.guidance import PracticeGuidance


def files_left_said(left: int, every_file: str = "") -> str:
    """What a check of named files says of the files a practice reads that its graph has not read, which the rules that
    compare files did not see, then every_file, what the read of every file a check at hardening or with the Cross-file
    switch on began says of itself (*EveryFileRead*); nothing for neither."""
    files = "1 file was" if left == 1 else f"{left} files were"
    said = f"{files} not read, so the rules that compare files did not see them." if left else ""
    return " ".join(part for part in (said, every_file) if part)


class BrokenInFile(NamedTuple):
    """Each rule, of every practice and across files, a graph with every rule run finds broken in one file, with how many
    files changed since it was last read whole were left out."""

    violations: list[Violation]
    files_left: int

    @classmethod
    def in_graph(cls, graph: Graph, file: Path, files_left: int = 0) -> BrokenInFile:
        practices = [practice.reading.in_graph for practice in graph.practices.opened.values()]
        nodes = [node for in_graph in practices for named in in_graph.loading.from_root([file]) for node in in_graph.naming_lines_of(named)]
        return cls([violation for node in nodes for violation in node.violations], files_left)


class WholeCheck:
    """The checks of a graph opened by names, on that graph. "Names read" and "rules run" are two facts:
    ``GraphReads.holds_whole_read`` tells the first, so a tool finds any node by its path, and ``Node.rules_have_run``
    the second, so a caller that finds no violation may say there is none. A check reads only the files under its paths
    no rule has judged as they are now (``_judged``), then what they use and what uses them (``GraphReads.checked_at``),
    never every file: a file judged as it is now keeps what its rules found, in this process and, saved in the graph's
    file, in the next, so a check of the repository is a check of the files changed since the last. A read of every file
    took this repository four minutes (card 23b4b00b0916), so it is made only at hardening or with the Cross-file switch
    on, in the background (*EveryFileRead*), and a check that asks for it answers without waiting.

    A rule that reads more than its node's own file may find otherwise once one of those files changed: the files
    changed since the last check (*FilesSinceCheck*) say so (``is_behind``)."""

    def __init__(self, names: Graph) -> None:
        self._names = names
        # What changed since the last check, as the last look at the working copy found it.
        self._since = FilesSinceCheck(names)
        # The files the graph held as read once the last check of this process ended, which the files changed since are
        # compared with; none before the first.
        self._checked_as: FileKey | None = None
        # What each file a check judged bears on beside itself (*FileUses*), until it is judged again.
        self._uses: dict[Path, FileUses] = {}
        # The files a check named that a practice read no node from, by its key, each with its content then.
        self._without_nodes: dict[str, dict[Path, str]] = {}
        # The read of every file a check at hardening, or with the Cross-file switch on, begins in the background.
        self.every_file_read = EveryFileRead(names, self._every_file_read_ended)
        # Whether the graph was opened from a saved file whose rules had run on some node (``checked_as_saved``).
        self._saved_check_held = False

    def checked_at(self, paths: list[str], practices: list[str] | None, checked: Path | None, every_file: bool = False) -> int:
        """Run the rules of practices, or of every practice, on what is at paths, as ``GraphReads.checked_at`` does, reading
        only the files no rule has judged as they are now and those a changed file bears on, and write their nodes at
        checked; how many files a practice reads the graph has not read, which the rules that compare files did not see.
        With every_file, as a check at hardening or with the Cross-file switch on asks, begin the read of every file in
        the background first (*EveryFileRead*), unless it runs already, and answer without waiting for it: once it ended,
        the rules that compare files saw every file, and none is left."""
        if every_file:
            self.every_file_read.start()
        names = self._names
        keys = [key for key in names.practices.held if practices is None or key in practices]
        under = self._files_under(paths)
        named = [file for file in under if not self._judged(file)]
        standing = [file for file in under if file not in named]
        left = names.reads.checked_at([*named, *self._changed_around(standing, keys)], paths, practices, checked)
        with names.reads.taken():
            files = names.reads.files_at(paths)
            self._uses.update(UsesAround(names, files).of_each())
            asked = {whole_path(Path(names.folder) / path) for path in paths}
            for key in keys:
                self._without_nodes_kept(key, files, asked)
            self._checked_as = names.manifest.file_key if names.manifest is not None else None
            self._look()
        return left

    def _every_file_read_ended(self) -> None:
        """Every file is read and every rule has run on it: the files changed since are those changed from now."""
        names = self._names
        self._checked_as = names.manifest.file_key if names.manifest is not None else None
        self._look()

    def checked_as_saved(self, key: FileKey, checked: bool) -> None:
        """The graph was opened from its saved file, whose manifest is key, saved after a check when checked, or holding
        a node the rules ran on: what its rules found was found on the files as key keeps them, so the files changed
        since are those changed since it was saved."""
        self._checked_as = key
        self._saved_check_held = checked or any(node.rules_have_run for practice in self._names.practices.opened.values() for node in practice.reading.in_graph.nodes())
        self._look()

    @property
    def saved_check_held(self) -> bool:
        """Whether the graph was opened from a saved file that holds what a check found: the rules had run on some node
        when it was saved. A session whose Rules are on checks again, in the background, only the files changed since
        (*SessionGraph.count_rules_over_every_file*); a save no check ran on starts none, since a first read of every
        file takes minutes and waits for the person to turn Rules on."""
        return self._saved_check_held

    def broken_in(self, file: Path, every_file: bool = False) -> BrokenInFile:
        """What the rules find broken in file as it reads now, for a view of it, with the changed files that bear on it read
        first and the others left out, as a check that names it does (``checked_at``), every_file as it asks."""
        path = Path(os.path.relpath(file, self._names.folder)).as_posix()
        left = self.checked_at([path], None, None, every_file)
        with self._names.reads.taken():
            return BrokenInFile.in_graph(self._names, file, left)

    def _judged(self, file: Path) -> bool:
        """Whether every rule that checks a node read from file ran on it as the file is now: the graph read it, and holds
        it as it is now, and no node of it waits for its rules."""
        names = self._names
        if names.manifest is None or not self._kept_as_is(names.manifest.file_key, file):
            return False
        for practice in names.practices.opened.values():
            in_graph = practice.reading.in_graph
            for read in in_graph.loading.from_root([file]):
                if any(not node.rules_have_run for node in in_graph.naming_lines_of(read) if node.source_file == read):
                    return False
        return True

    def _kept_as_is(self, key: FileKey, file: Path) -> bool:
        """Whether key keeps file with the content it holds now: hashed only when its size or time is another than key
        keeps, since a check of the repository asks it of every file."""
        kept = key.state_of(key.name_of(file))
        if kept is None:
            return False
        try:
            stat = os.stat(file)
        except OSError:
            return False
        return (stat.st_size, stat.st_mtime_ns) == (kept.size, kept.mtime_ns) or content_hash(file) == kept.content_hash

    def _changed_around(self, standing: list[Path], practices: list[str]) -> list[Path]:
        """Each of standing, files judged as they are now, that a file the rules of practices read and that changed, came
        or went since the last check bears on, with each such file still there: one the check found it linked with, or
        one that names what it declares (*FileUses*). Read with the files a check names, so a finding that stands on its
        own file but no longer on the file beside it is found again, as an operation whose only caller no longer calls
        it, or that a new file calls (review of card 23b4b00b0916)."""
        names = self._names
        if not standing or self._checked_as is None:
            return []
        self._look()
        held, folder = names.practices.held, Path(names.folder)
        changed = {name for key in practices for name, _now in self._since.of(held[key])}
        if not changed:
            return []
        texts = _ChangedTexts(folder, changed)
        found: set[Path] = set()
        for file in standing:
            uses = self._uses.get(file, FileUses())
            bearing = (uses.linked & changed) | texts.naming(uses.declares)
            if bearing:
                found |= {file, *(whole_path(folder / name) for name in bearing if (folder / name).is_file())}
        return sorted(found)

    def _files_under(self, paths: list[str]) -> list[Path]:
        """Each file at paths, a file or a folder from the graph's folder, that a practice the graph holds reads, whether
        or not it is one of practices: the rules of one practice judge nodes another reads, as DDD's tactics judge the
        classes Clean Engineering reads from code, so a check by DDD's rules alone of a code file read nothing and found
        nothing (validate_spec)."""
        names = self._names
        held, is_read_by = names.practices.held, names.reads.files_not_read.is_read_by
        tops = [whole_path(Path(names.folder) / path) for path in paths]
        files = (file for file in map(whole_path, GraphSources(names).files_of(list(held))) if any(file == top or top in file.parents for top in tops))
        return [file for file in files if any(is_read_by(practice, file) for practice in held.values())]

    def _without_nodes_kept(self, practice: str, files: list[Path], asked: set[Path]) -> None:
        """Keep each of files the check asked for by name that practice read no node from, with its content now; let go of
        each of files that has nodes now."""
        in_graph, kept = self._names.practices.named(practice).reading.in_graph, self._without_nodes.setdefault(practice, {})
        for file in files:
            read = in_graph.loading.from_root([file])
            if any(node.source_file in read for each in read for node in in_graph.naming_lines_of(each)) or whole_path(file) not in asked:
                kept.pop(file, None)
            elif file.is_file():
                kept[file] = content_hash(file)

    def without_nodes(self, practice: str) -> list[Path]:
        """Each file a check named that reads now as it did then, and that practice read no node from."""
        return [file for file, hashed in self._without_nodes.get(practice, {}).items() if file.is_file() and content_hash(file) == hashed]

    def file_written(self, path: Path) -> None:
        """The graph opened by names wrote the file at path for an edit made on its nodes: what a check found on a node in
        it was found in another text, so its rules wait to run again, as after a change by hand, whose read makes the
        nodes anew, and the next check runs them."""
        if not self._names.reads.opened_by_names:
            return
        for practice in self._names.practices.opened.values():
            in_graph = practice.reading.in_graph
            waiting = set()
            for file in in_graph.loading.from_root([path]):
                for node in in_graph.naming_lines_of(file):
                    if node.source_file == file and node.rules_have_run:
                        node.rules_wait()
                        waiting.add(node.node_id)
            if waiting:
                RulesNotRun(in_graph.root).add(set(), waiting)

    def look_again(self) -> None:
        """Before a view shows what rules found: find the files changed since the last check."""
        if self._names.reads.opened_by_names and self._checked_as is not None:
            self._look()

    def _look(self) -> None:
        self._since.look(self._checked_as)

    def files_changed_since(self, practice: PracticeGuidance) -> list[str]:
        """The files a rule of practice that looks at the whole working copy reads, by their paths from the graph's folder,
        that changed, came or went since the last check, as the last look found them."""
        return sorted(name for name, _now in self._since.of(practice))

    def is_behind(self, rule: GraphRule) -> bool:
        """Whether what rule found on its node, or that it found nothing, may no longer be so, while its node's own file
        stands: it is a check over the whole practice left to run again, or it looks at the whole working copy, or its
        node stands for a folder, and a file it reads changed since the last check, or since the graph was saved when it
        was opened from its saved file; a rule over the whole working copy before any check or save is."""
        node = rule.node
        if rule.slug in RulesNotRun(node.practice.reading.in_graph.root).checks:
            return True
        if self._checked_as is None:
            return rule.scope == SCOPE_ALL
        changed = {name for name, _now in self._since.of(node.practice)}
        if not changed:
            return False
        if rule.scope == SCOPE_ALL:
            return True
        folder = self._folder_of(node)
        if folder:
            return any(name.startswith(f"{folder}/") for name in changed)
        return not self._linked_files(node).isdisjoint(changed)

    def _folder_of(self, node: Node) -> str:
        """The folder node stands for, from its practice's root, as a module does; nothing for a node read from a file."""
        if node.source is None or not node.source.file:
            return ""
        root = node.practice.reading.in_graph.source_root_path or self._names.folder
        return node.source.file.rstrip("/") if Path(root, node.source.file).is_dir() else ""

    def _linked_files(self, node: Node) -> set[str]:
        """The files, by their paths from the graph's folder, of each node an edge other than one that places a node
        under another links node with, either way, but node's own: what a rule of node may read beside its own file,
        as an interaction reads the steps it pairs."""
        names = self._names
        if names.manifest is None:
            return set()
        key, own = names.manifest.file_key, node.source_file
        indexes = [practice.reading.in_graph.edge_index for practice in names.practices.opened.values()]
        edges = [*node.practice.reading.in_graph.edge_index.leaving(node), *(edge for index in indexes for edge in index.reaching(node))]
        linked = (edge.child if edge.parent is node else edge.parent for edge in edges if edge.display != "direct")
        return {key.name_of(Path(each.practice.reading.in_graph.source_root_path or names.folder, each.source.file))
                for each in linked if each.source is not None and each.source.file and each.source_file != own}


class _ChangedTexts:
    """The text of each file changed since the last check, by its path from folder, read once and only when asked."""

    def __init__(self, folder: Path, changed: set[str]) -> None:
        self._folder = folder
        self._changed = changed
        self._texts: dict[str, str] | None = None

    def naming(self, names: frozenset[str]) -> set[str]:
        """Those changed files, still there, whose text holds one of names as a word of its own."""
        if not names:
            return set()
        word = re.compile(r"(?<![\w])(?:" + "|".join(map(re.escape, sorted(names))) + r")(?![\w])")
        return {name for name, text in self._read().items() if word.search(text)}

    def _read(self) -> dict[str, str]:
        if self._texts is None:
            self._texts = {}
            for name in self._changed:
                try:
                    self._texts[name] = (self._folder / name).read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
        return self._texts
