"""UncheckedFiles. The files a filter for broken rules reaches that no check has run the rules on, so an answer that names
no broken rule there says it was not looked for."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph_sources import GraphSources

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.node_filter import Filter
    from harness.guidance.guidance import PracticeGuidance

# How many of the files an answer names; it counts the rest.
_NAMED = 5


class FilesNotRead:
    """The files each practice reads that a graph opened by names has not read yet. Whether a practice reads a file is
    told by the file's name and place, and is kept once asked: asking it of 3,300 files took 3 s of every answer."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._reads_it: dict[tuple[str, Path], bool] = {}

    def of(self, practice: PracticeGuidance) -> list[Path]:
        reads = self._graph.reads
        return [file for file in GraphSources(self._graph).files_of([practice.key]) if not reads.has_read(file) and self._is_read_by(practice, file)]

    def _is_read_by(self, practice: PracticeGuidance, file: Path) -> bool:
        key = (practice.key, file)
        if key not in self._reads_it:
            self._reads_it[key] = practice.reading.may_read([file])
        return self._reads_it[key]


class UncheckedFiles:
    """The files of each practice a filter reaches on a graph opened by names whose rules have not run there: a file the
    graph has not read, or one it read for a view (``Node.rules_have_run``). None for a filter that does not ask for
    broken rules, nor on a graph read whole, whose rules all ran."""

    def __init__(self, wanted: Filter) -> None:
        self._wanted = wanted
        self._graph = wanted.graph

    def said(self, practice: PracticeGuidance) -> str:
        """The files of practice not checked, counted, the first few named, and how to check them; empty when every file
        the filter reaches was."""
        files = self.of(practice)
        if not files:
            return ""
        more = f" and {len(files) - _NAMED:,} more" if len(files) > _NAMED else ""
        return f"{self.counted(practice)}: {', '.join(files[:_NAMED])}{more}. A rule broken there is not shown: call validate.validate on them."

    def counted(self, practice: PracticeGuidance) -> str:
        """How many files of practice are not checked, as a tree's root says it; empty for none."""
        count = len(self.of(practice))
        return f"{count:,} {'file' if count == 1 else 'files'} not checked" if count else ""

    def of(self, practice: PracticeGuidance) -> list[str]:
        """The files of practice not checked, each named from the graph's folder, sorted."""
        if not self._wanted.violations or not self._graph.reads.opened_by_names:
            return []
        if self._wanted.practices and practice.key not in self._wanted.practices:
            return []
        return sorted(self._not_read(practice) | self._read_for_a_view(practice))

    def _not_read(self, practice: PracticeGuidance) -> set[str]:
        """The files practice reads that the graph has not."""
        return {named for file in self._graph.reads.files_not_read.of(practice) if self._is_reached(named := self._named(file))}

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
