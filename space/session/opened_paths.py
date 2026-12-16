"""OpenedPaths - the node paths of a session's areas whose files its graph has read, so they are looked for on the disk
once and not again for every list."""

from __future__ import annotations

import weakref
from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from harness.process.whole_path import whole_paths_kept

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from space.session.files.session_files import FileStamps


class OpenedPaths:
    """*OpenedPaths* are the node paths whose files the graph was asked to read, each by its practice, with the files it
    read for them. A graph opened by names holds a scenario or a class only once the file behind it is read, and finding
    that file searches the text of every file beside it: over 4 s for the 499 paths of one session's areas, on every
    list. A path stays opened while the graph keeps the files read for it and holds a node at it. One no node is at is
    looked for again once a file its practice may read is added or changed, since that file may hold it now."""

    def __init__(self) -> None:
        # The graph the paths were opened in, held so it can be let go of.
        self._graph: weakref.ref[Graph] | None = None
        # The files on the disk when the paths were opened, each with its stamp.
        self._stamps: FileStamps = {}
        # The files the graph read for each path, by its practice.
        self._read_for: dict[str, dict[str, list[Path]]] = {}

    def open(self, graph: Graph, paths_by_practice: dict[str, list[str]], stamps: FileStamps) -> None:
        """Have graph read what holds the nodes at paths_by_practice, where it has not; stamps are the files on the disk
        now."""
        if self._graph is None or self._graph() is not graph:
            self._graph, self._read_for = weakref.ref(graph), {}
        # A practice switched off since is asked nothing, and its paths are opened again when it is back.
        self._read_for = {key: opened for key, opened in self._read_for.items() if key in paths_by_practice}
        self._forget_unfound(graph, stamps)
        self._stamps = stamps
        unread = {
            key: [path for path in paths if not self._is_open(graph, key, path)]
            for key, paths in paths_by_practice.items()
        }
        if self._read(graph, unread):
            # A path below one whose file was only read now, such as a class of a package just read, is looked for once more.
            self._read(graph, {key: self._unfound(graph, key, paths) for key, paths in unread.items() if paths})

    def _is_open(self, graph: Graph, key: str, path: str) -> bool:
        read = self._read_for.get(key, {}).get(path)
        return read is not None and all(map(graph.reads.has_read, read))

    def _unfound(self, graph: Graph, key: str, paths: Iterable[str]) -> list[str]:
        """Those of paths the graph holds no node of the practice called key at."""
        in_graph = graph.practices.named(key).reading.in_graph
        return [path for path in paths if not in_graph.nodes_at_path(path)]

    def _read(self, graph: Graph, paths_by_practice: dict[str, list[str]]) -> bool:
        """Have graph read the files behind every one of paths_by_practice together, and answer whether it read any: it
        links what it holds again after each read, so the paths of one session's areas, read one after another, took two
        minutes of the first list."""
        reads = graph.reads
        wanted = [(key, path) for key, paths in paths_by_practice.items() for path in paths]
        # Each practice is opened in the graph first, as a call that names it does.
        for key in dict.fromkeys(key for key, _path in wanted):
            graph.practices.named(key)
        with whole_paths_kept():
            behind = {each: reads.files_toward(*each) if reads.opened_by_names else [] for each in wanted}
        unread = [file for file in dict.fromkeys(file for files in behind.values() for file in files) if not reads.has_read(file)]
        if unread:
            reads.open_files(unread)
        for (key, path), files in behind.items():
            self._read_for.setdefault(key, {})[path] = [file for file in files if reads.has_read(file)]
        return bool(unread)

    def _forget_unfound(self, graph: Graph, stamps: FileStamps) -> None:
        """Forget the paths no node is at, of each practice that may read a file added or changed since they were opened."""
        news = [path for path, stamp in stamps.items() if self._stamps.get(path) != stamp] if stamps is not self._stamps else []
        if not news:
            return
        for key, opened in self._read_for.items():
            unfound = self._unfound(graph, key, opened)
            if unfound and graph.practices.named(key).reading.may_read(news):
                for path in unfound:
                    del opened[path]
