"""OpenedPaths - the node paths of a session's areas whose files its graph has read, so they are looked for on the disk
once and not again for every list."""

from __future__ import annotations

import weakref
from pathlib import Path
from typing import TYPE_CHECKING

from harness.process.whole_path import whole_paths_kept

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from space.session.files.session_files import FileStamps


class OpenedPaths:
    """*OpenedPaths* are the node paths whose files the graph was asked to read, each by its practice, with the files it
    read for them. A graph opened by names holds a scenario or a class only once the file behind it is read, and finding
    that file searches the text of every file beside it: over 4 s for the 499 paths of one session's areas, on every
    list. A path stays opened while the graph keeps the files read for it. What the graph has not read can come to hold a
    node of it once a file is added or changed, so a practice's paths are opened again when it may read such a file; what
    it has read, its own refresh keeps right."""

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
        self._forget_changed(graph, stamps)
        self._stamps = stamps
        for key, paths in paths_by_practice.items():
            opened = self._read_for.setdefault(key, {})
            for path in paths:
                if path not in opened or not all(map(graph.reads.has_read, opened[path])):
                    opened[path] = self._files_read(graph, key, path)

    def _files_read(self, graph: Graph, key: str, path: str) -> list[Path]:
        reads = graph.reads
        # The practice is opened in the graph first, as a call that names it does.
        graph.practices.named(key)
        if not reads.opened_by_names:
            return []
        with whole_paths_kept():
            files = reads.files_toward(key, path)
        reads.open_files(files)
        return [file for file in files if reads.has_read(file)]

    def _forget_changed(self, graph: Graph, stamps: FileStamps) -> None:
        """Forget the paths of each practice that may read a file added or changed since they were opened, and that the
        graph has not read."""
        if stamps is self._stamps or not self._read_for:
            return
        news = [path for path, stamp in stamps.items() if self._stamps.get(path) != stamp and not graph.reads.has_read(path)]
        for key in [key for key in self._read_for if news and graph.practices.named(key).reading.may_read(news)]:
            del self._read_for[key]
