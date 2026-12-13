"""ReadsAhead - the refreshes whose files a graph's manifest keeps as read before the graph holds what they read."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph_manifest import GraphManifest


class ReadAhead:
    """One refresh under way: the files it reads, and the manifest the graph kept before it kept them as read (before),
    none when the graph kept none."""

    def __init__(self, files: list[Path], before: GraphManifest | None) -> None:
        self.files = list(files)
        self.before = before

    def kept_before(self, manifest: GraphManifest | None) -> GraphManifest | None:
        """manifest with this refresh's files kept as the manifest before it kept them; none when either is none."""
        if manifest is None or self.before is None:
            return None
        return manifest.kept_as_by(self.before, self.files)


class ReadsAhead:
    """The refreshes of one graph whose files its manifest keeps as read before the graph holds what they read: a
    refresh hashes the files it reads into the manifest before its worker reads them, so a file changed during the read
    is found by the next check, while the graph takes the worker's answer only once it comes. A save meanwhile keeps
    their files as the manifest kept them before (``held``), so a restarted server reads them again rather than trust a
    graph that never held them; a refresh whose worker the server's stop ended puts them back so (``stopped``), and the
    graph, which took nothing, is not stale (card 4f01d4c31b2c)."""

    def __init__(self) -> None:
        self._under_way: list[ReadAhead] = []
        self._guard = threading.Lock()

    def started(self, files: list[Path], before: GraphManifest | None) -> ReadAhead:
        """A refresh of files starts, the graph having kept before as its manifest until now."""
        reading = ReadAhead(files, before)
        with self._guard:
            self._under_way.append(reading)
        return reading

    def ended(self, reading: ReadAhead) -> None:
        """The refresh reading has ended: the graph holds what it read, or it put its files back."""
        with self._guard:
            if reading in self._under_way:
                self._under_way.remove(reading)

    def held(self, manifest: GraphManifest | None) -> GraphManifest | None:
        """manifest as true to what the graph holds now: the files of each refresh under way kept as the manifest kept
        them before it, the latest refresh first, so a file two refreshes read is kept as before the first."""
        with self._guard:
            under_way = list(self._under_way)
        for reading in reversed(under_way):
            manifest = reading.kept_before(manifest)
        return manifest

    def stopped(self, reading: ReadAhead, manifest: GraphManifest | None) -> GraphManifest | None:
        """manifest with the files of reading, whose worker the server's stop ended, put back as the manifest kept them
        before it; each later refresh's manifest before it is put back so too, since it was kept from reading's."""
        with self._guard:
            later = self._under_way[self._under_way.index(reading) + 1:] if reading in self._under_way else []
        for each in later:
            each.before = reading.kept_before(each.before)
        return reading.kept_before(manifest)
