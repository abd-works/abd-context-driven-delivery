"""UsesAround. The files a check of named files reads beside them on a graph opened by names: what they use and what
uses them, and no other file, so the rules that compare files see what bears on the files named without a read of every
file of the working copy."""

from __future__ import annotations

import tempfile
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.git.git import Git
from harness.graph.changed_uses import FileInGraph, HoldersInGraph
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node


class UsesAround:
    """The files beside named, files a graph opened by names has read: those their nodes link to, either way, other than
    by placing one node under another, and those whose text names a class, a function or a heading one of them declares,
    as ``git grep -w`` finds them over the working copy, untracked files too and ignored ones not. A file may name one
    and use another of that name; reading it too costs one file, where leaving out a file that uses one leaves a broken
    rule unseen."""

    def __init__(self, graph: Graph, named: list[Path]) -> None:
        self._graph = graph
        self._named = {whole_path(Path(path)) for path in named}

    @property
    def files(self) -> list[Path]:
        """What the named files use and what uses them, each a file, none of them named."""
        return sorted(file for file in {*self._used, *self._using} if file not in self._named and file.is_file())

    @cached_property
    def _read(self) -> list[FileInGraph]:
        graph = self._graph
        if graph.manifest is None:
            return []
        holding, key = HoldersInGraph(graph), graph.manifest.file_key
        return [FileInGraph(graph, holding, path, key.name_of(path), None) for path in sorted(self._named)]

    @property
    def _used(self) -> set[Path]:
        indexes = [practice.reading.in_graph.edge_index for practice in self._graph.practices.opened.values()]
        found = set()
        for node in (node for file in self._read for node in file.nodes):
            edges = [*node.practice.reading.in_graph.edge_index.leaving(node), *(edge for index in indexes for edge in index.reaching(node))]
            found |= {self._file_of(edge.child if edge.parent is node else edge.parent) for edge in edges if edge.display != "direct"}
        return found - {None}

    def _file_of(self, node: Node) -> Path | None:
        if node.source is None or not node.source.file:
            return None
        return whole_path(Path(node.practice.reading.in_graph.source_root_path or self._graph.folder, node.source.file))

    @property
    def _using(self) -> set[Path]:
        names = sorted({name for file in self._read for name in file.named_alone if name.strip()})
        if not names:
            return set()
        folder = Path(self._graph.folder)
        with tempfile.TemporaryDirectory() as held:
            # The names go in a file of patterns, since a document declares more than a command line holds.
            patterns = Path(held, "names")
            patterns.write_text("\n".join(names) + "\n", encoding="utf-8")
            found = Git(folder).found("grep", "--no-index", "--exclude-standard", "-l", "-w", "-F", "-f", str(patterns))
        return {whole_path(folder / name) for name in found}
