"""UncheckedFiles. The files a filter for broken rules reaches that no check has run the rules on, so an answer that names
no broken rule there says it was not looked for."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from harness.graph.files_naming import FilesNaming
from harness.graph.graph_sources import GraphSources
from harness.installation.context_config import CONFIG_NAME

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_manifest import GraphManifest
    from harness.graph.node_filter import Filter
    from harness.guidance.guidance import PracticeGuidance

# How many of the files an answer names; it counts the rest.
_NAMED = 5
_NOT_CHECKED, _NOT_SHOWN, _NOT_READ, _UNREAD, _CHANGED = "not checked", "with broken rules not shown", "no graph rule ran on", "not read", "changed since the whole check"


def _counted(files: list[str], what: str) -> str:
    return f"{len(files):,} {'file' if len(files) == 1 else 'files'} {what}"


def _first_of(files: list[str]) -> str:
    more = f" and {len(files) - _NAMED:,} more" if len(files) > _NAMED else ""
    return f"{', '.join(files[:_NAMED])}{more}"


class FilesNotRead:
    """The files each practice reads that a graph opened by names has not read yet. Whether a practice reads a file is
    told by the file's name and place, and is kept once asked: asking it of 3,300 files took 3 s of every answer."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._reads_it: dict[tuple[str, Path], bool] = {}
        # Whether a practice has a file not read yet, by its key, while the graph reads no file.
        self._is_any: dict[str, bool] = {}
        self._told_at: GraphManifest | None = None

    def of(self, practice: PracticeGuidance) -> list[Path]:
        return list(self._unread(practice))

    def is_any_of(self, practice: PracticeGuidance) -> bool:
        """Whether practice has a file the graph has not read yet, told once for each read of the graph, since a tree asks
        it of every node it shows."""
        manifest = self._graph.manifest
        if manifest is None:
            return False
        if self._told_at is not manifest:
            self._told_at, self._is_any = manifest, {}
        if practice.key not in self._is_any:
            self._is_any[practice.key] = any(True for _file in self._unread(practice))
        return self._is_any[practice.key]

    def _unread(self, practice: PracticeGuidance) -> Iterator[Path]:
        """Those that may hold a node of practice: the project's config, which chooses its tools and limits, holds none."""
        reads = self._graph.reads
        files = (file for file in GraphSources(self._graph).files_of([practice.key]) if file.name != CONFIG_NAME)
        return (file for file in files if not reads.has_read(file) and self.is_read_by(practice, file))

    def is_read_by(self, practice: PracticeGuidance, file: Path) -> bool:
        """Whether practice reads the file at file, read by the graph or not."""
        key = (practice.key, file)
        if key not in self._reads_it:
            self._reads_it[key] = practice.reading.may_read([file])
        return self._reads_it[key]


class UncheckedFiles:
    """The files of each practice a filter reaches on a graph opened by names whose rules have not run there: a file the
    graph has not read, or one it read for a view (``Node.rules_have_run``), unless a whole check read the file as it
    stands (*WholeCheck*): that check found it clean, or found a broken rule the graph cannot show until it reads the
    file. A file a validate named that the practice reads no node from, such as an empty one, is said apart, since no rule
    ran on it and a validate runs none. None for a filter that does not ask for broken rules, nor on a graph read whole, whose rules all ran."""

    def __init__(self, wanted: Filter) -> None:
        self._wanted = wanted
        self._graph = wanted.graph

    def said(self, practice: PracticeGuidance) -> str:
        """The files of practice not checked, and those found broken and not shown, each counted, the first few named, and
        what to do about them; empty when the filter shows every broken rule it reaches."""
        unchecked, broken, unread = self.of(practice)
        said = []
        if unchecked:
            said.append(f"{_counted(unchecked, _NOT_CHECKED)}: {_first_of(unchecked)}. A rule broken there is not shown: call validate.validate on them.")
        if broken:
            said.append(f"{_counted(broken, _NOT_SHOWN)}: {_first_of(broken)}. Open them, or read the report of a validate that names them.")
        if changed := self._changed_since(practice):
            said.append(f"{_counted(changed, _CHANGED)}: {_first_of(changed)}. What a rule that looks at the whole working copy found may be out of date: call validate.validate on the node's own file.")
        if unread:
            said.append(f"{_NOT_READ[:1].upper()}{_NOT_READ[1:]} {_counted(unread, '').strip()}: {_first_of(unread)}. The graph read no node from {'it' if len(unread) == 1 else 'them'}.")
        return " ".join(said)

    def counted(self, practice: PracticeGuidance) -> str:
        """How many files of practice are not checked, and how many broken and not shown, as a tree's root says it; for a
        filter by name, relationship or metric, how many are not read, since only a file read tells those. Empty for
        none."""
        if not self._wanted.violations:
            files = self._not_searched(practice)
            return _counted(files, _UNREAD) if files else ""
        unchecked, broken, _unread = self.of(practice)
        return ", ".join(_counted(files, what) for files, what in ((unchecked, _NOT_CHECKED), (broken, _NOT_SHOWN), (self._changed_since(practice), _CHANGED)) if files)

    def of(self, practice: PracticeGuidance) -> tuple[list[str], list[str], list[str]]:
        """The files of practice no check ran its rules on, then those a whole check found a rule broken in that the graph
        has not read, then those a validate named that no node was read from, each named from the graph's folder, sorted."""
        if not self._wanted.violations or not self._graph.reads.opened_by_names:
            return [], [], []
        if self._wanted.practices and practice.key not in self._wanted.practices:
            return [], [], []
        not_read = {file: named for file in self._graph.reads.files_not_read.of(practice) if self._is_reached(named := self._named(file))}
        found = self._graph.reads.whole_check.found_in(practice.key, list(not_read))
        unchecked = {named for file, named in not_read.items() if file not in found}
        return (
            sorted(unchecked | self._read_for_a_view(practice)),
            sorted(not_read[file] for file, judged in found.items() if judged.is_broken),
            sorted(self._without_nodes(practice)),
        )

    def not_read(self, practice: PracticeGuidance) -> str:
        """The files of practice that may hold a node the filter asks for and that the graph has not read, counted, the
        first few named, and how to have them read; empty when the filter finds every node it asks for."""
        files = self._may_hold_more(practice)
        if not files:
            return ""
        return f"{_counted(files, _UNREAD)} yet: {_first_of(files)}. A node of theirs may be missing here: name the file in paths, or ask for the same paths again to read more of them."

    def _not_searched(self, practice: PracticeGuidance) -> list[str]:
        """The files of practice a filter by name, relationship or metric reaches that the graph has not read."""
        return self._may_hold_more(practice) if self._wanted.name or self._wanted.relationships else []

    def _may_hold_more(self, practice: PracticeGuidance) -> list[str]:
        """The files of practice the graph has not read that the filter reaches and that may hold a node it asks for: none
        where it asks for node types the graph holds by their names alone, such as a class."""
        wanted, reads = self._wanted, self._graph.reads
        if not reads.opened_by_names or (wanted.practices and practice.key not in wanted.practices):
            return []
        reading = practice.reading
        types = [node_type for node_type in reading.in_graph.node_types if wanted.is_of_chosen_type(node_type)] if wanted.node_types else []
        if wanted.node_types and not wanted.relationships and all(node_type in reading.types_held_by_name for node_type in types):
            return []
        return sorted(named for file in reads.files_not_read.of(practice) if self._is_reached(named := self._named(file)))

    def files_to_read(self) -> list[Path]:
        """The files the graph has not read that the filter looks for a node in: those its paths name, or hold below them,
        the ones named outright first, and for a filter by name, of those that may hold the node, the ones whose text
        gives something that name."""
        wanted, reads = self._wanted, self._graph.reads
        if not (wanted.paths or wanted.name) or not reads.opened_by_names:
            return []
        practices = [practice for key, practice in self._graph.practices.opened.items() if not wanted.practices or key in wanted.practices]
        if not wanted.paths:
            practices = [practice for practice in practices if self._may_hold_more(practice)]
        unread = {file: named for practice in practices for file in reads.files_not_read.of(practice) if self._is_reached(named := self._named(file))}
        files = sorted(unread, key=lambda file: (not wanted.names_file(unread[file]), file))
        return FilesNaming(files, wanted.name).best_first if wanted.name else files

    def _changed_since(self, practice: PracticeGuidance) -> list[str]:
        """The files changed since the whole check that a rule of practice over the whole working copy reads, wherever the
        filter's paths lie, since a result there depends on files anywhere."""
        if not self._graph.reads.opened_by_names or (self._wanted.practices and practice.key not in self._wanted.practices):
            return []
        return self._graph.reads.whole_check.files_changed_since(practice)

    def _without_nodes(self, practice: PracticeGuidance) -> set[str]:
        """The files a validate named that practice reads by their name and place, and read no node from."""
        files = self._graph.reads.whole_check.without_nodes(practice.key)
        return {named for file in files if self._is_reached(named := self._named(file)) and practice.reading.may_read([file])}

    def _read_for_a_view(self, practice: PracticeGuidance) -> set[str]:
        """The files that hold a node of practice its rules have not run on."""
        unchecked: list[Node] = [node for node in practice.reading.in_graph.nodes() if node.source is not None and node.source.file and not node.rules_have_run]
        files = {Path(root, file) for root, file in {(node.source.root, node.source.file) for node in unchecked}}
        return {named for file in files if file.is_file() and self._is_reached(named := self._named(file))}

    def _is_reached(self, named: str) -> bool:
        return not self._wanted.paths or self._wanted.lists(named)

    def _named(self, file: Path) -> str:
        """file named from the graph's folder, as the filter's paths are; whole when it is outside it."""
        return file.as_posix().removeprefix(self._folder)

    @cached_property
    def _folder(self) -> str:
        return f"{Path(self._graph.folder).resolve().as_posix()}/"
