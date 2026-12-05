"""GraphSources. What a graph is read from now (CDR 0005 §2): its graph key, which a saved graph's manifest is compared
with, and its candidate files, every file a full read of it reads, whose content hashes the manifest keeps."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph_manifest import CodeFingerprint, GraphKey
from harness.graph.saved_graph import SAVED_SHAPE_VERSION

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.graph.pattern_overlays import GraphOverlay


class GraphSources:
    """What one graph is read from as it is set now: each chosen practice on its root, and the overlays it reads, each
    applied pattern's and each supplement's its practices hold. Each is worked out once; a graph whose practices,
    roots, or overlays change is asked again with a new one."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    @cached_property
    def overlays(self) -> list[GraphOverlay]:
        """Every overlay a read of the graph reads: the applied patterns', then the supplements' its practices hold."""
        applied = self._graph.applied_patterns
        return [*applied.graph_overlays, *applied.supplement_overlays_of(list(self._graph.practices.chosen))]

    @cached_property
    def key(self) -> GraphKey:
        """The key of the graph a full read makes now: the shape it is saved in, the fingerprint of the code that reads
        it, each chosen practice on its root and the folders it reads under, and the overlays applied."""
        graph = self._graph
        code = CodeFingerprint.of_code(graph.practices.chosen, [overlay.pattern for overlay in self.overlays])
        return GraphKey.now(SAVED_SHAPE_VERSION, graph.practices.roots_by_key, graph.overlays, code, graph.practices.folders_read_by_key)

    @cached_property
    def files(self) -> list[Path]:
        """Every file a full read of the graph reads, once each, sorted: each chosen practice's candidate files under its
        root, and each overlay's under the graph's folder. None when no folder is open."""
        graph = self._graph
        folder = graph.scope.folder
        if folder is None:
            return []
        found = {path for practice in graph.practices.chosen for path in practice.reading.candidate_files(practice.reading.in_graph.source_root_path or folder)}
        found.update(path for overlay in self.overlays for path in overlay.candidate_files(folder))
        return sorted(found)
