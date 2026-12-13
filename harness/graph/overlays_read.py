"""OverlaysRead - the overlays a graph's builds read last, and whether what each recorded still holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.pattern_overlays import GraphOverlay


class OverlaysRead:
    """The graph overlays a build read last, and the graph's revision once they had read it (*GraphBuild*
    ``revision``, which counts every change to the nodes, edges and facts the graph holds). An overlay records facts
    worked out over the whole graph, so read again on a graph that has not changed since it read, it records what it
    recorded: a build that reads no file, as each batch of the rules a catch-up runs is, keeps what the overlays it
    read before recorded, and reads only those it never read. Each batch read the TDD supplement's and the CDD
    architecture pattern's overlays over the whole graph again, about 0.1 s of a batch whose rules took 0.05 s
    (card 0a45fcb26c4c)."""

    def __init__(self) -> None:
        # The revision of the graph once the overlays in _held read it; none before any build read one.
        self._read_at: int | None = None
        self._held: list[GraphOverlay] = []
        # Whether what the overlays in _held recorded holds for the build under way.
        self._still_hold = False

    def build_began(self, since: int, reads_files: bool) -> None:
        """A build began on the graph at revision since, reading files or none: what the overlays read last recorded
        holds for it when it reads no file and the graph has not changed since they read it."""
        self._still_hold = not reads_files and since == self._read_at

    def left_to_read(self, overlays: list[GraphOverlay]) -> list[GraphOverlay]:
        """Those of overlays the build under way reads: each, unless what it recorded still holds."""
        if not self._still_hold:
            return list(overlays)
        return [overlay for overlay in overlays if not any(overlay is held for held in self._held)]

    def read(self, overlays: list[GraphOverlay], revision: int) -> None:
        """Note that overlays have read the graph, now at revision, and that what the others recorded still holds."""
        held = self._held if self._still_hold else []
        self._held = [*held, *(overlay for overlay in overlays if not any(overlay is kept for kept in held))]
        self._read_at = revision
