"""GraphSources. What a graph is read from now (CDR 0005 §2): its graph key, which a saved graph's manifest is compared
with, and its candidate files, every file a full read of it reads, whose content hashes the manifest keeps."""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.graph_manifest import GraphKey
from harness.graph.saved_graph import SAVED_SHAPE_VERSION
from harness.graph.skipped_folders import WALKS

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
        """The key of the graph a full read makes now: the shape it is saved in, each chosen practice on its root and
        the folders it reads under, and the overlays applied."""
        graph = self._graph
        return GraphKey.now(SAVED_SHAPE_VERSION, graph.practices.roots_by_key, graph.overlays, graph.practices.folders_read_by_key)

    @cached_property
    def files(self) -> list[Path]:
        """Every file a full read of the graph reads, once each, sorted: each chosen practice's candidate files under its
        root, and each overlay's under the graph's folder, from one walk of each folder (``WALKS.walked_once``). None when
        no folder is open."""
        folder = self._graph.scope.folder
        if folder is None:
            return []
        with WALKS.walked_once():
            found = {path for practice in self._graph.practices.chosen for path in self._candidates_of(practice, folder)}
            found.update(path for overlay in self.overlays for path in overlay.candidate_files(folder))
        return sorted(found)

    def files_of(self, practices: list[str]) -> list[Path]:
        """Every candidate file of the chosen practices keyed practices under their roots, once each, sorted. None when
        no folder is open."""
        folder = self._graph.scope.folder
        if folder is None:
            return []
        with WALKS.walked_once():
            return sorted({path for practice in self._chosen(practices) for path in self._candidates_of(practice, folder)})

    def read_by(self, practices: list[str], files: list[Path]) -> list[Path]:
        """Those of files the chosen practices keyed practices may read (``PracticeReading.may_read``): Stories lists
        every code file a story test could be written in, and reads only the story tests among them. Asked only of
        files that changed, since asking costs a resolve of the practice's folders for each file."""
        chosen = self._chosen(practices)
        with WALKS.walked_once():
            return [path for path in files if any(practice.reading.may_read([path]) for practice in chosen)]

    def _chosen(self, practices: list[str]) -> list:
        return [practice for practice in self._graph.practices.chosen if practice.key in practices]

    def _candidates_of(self, practice, folder: Path) -> list[Path]:
        """Every file a full read of practice reads under its root, or folder when it names none."""
        reading = practice.reading
        return reading.files_read(reading.in_graph.source_root_path or folder)
