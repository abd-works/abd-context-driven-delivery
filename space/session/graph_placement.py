"""GraphPlacement: the fidelity of one practice each of a session's files is written at, as the session's knowledge graph
placed it from the nodes it read from the file."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.graph import Graph
    from harness.guidance.guidance import PracticeGuidance


class GraphPlacement:
    """What a session's graph, as it is held, says of the files of one practice: the fidelity each file holding a node
    of the practice is written at (``FidelityFiles``), each named as a path in the graph's folder. The graph decides the
    fidelity of every file it placed. A file it placed at none, because the practice's reading does not read it into
    nodes, such as a drawing of a story map beside the markdown map it reads, or because the graph has not read it yet,
    is not the graph's to decide: a fidelity's file list still finds it by the pattern the fidelity declares."""

    def __init__(self, graph: Graph, practice: PracticeGuidance) -> None:
        folder = Path(graph.folder)
        self._files = practice.reading.fidelity_files
        self._folder = folder
        self._placed = {folder / file: file for file in self._files.placed}

    def places(self, file: Path) -> bool:
        """Whether the graph placed file, a path in the graph's folder, at a fidelity of the practice."""
        return file in self._placed

    def placed_at(self, fidelity: str) -> list[Path]:
        """The files written at fidelity, each a path in the graph's folder."""
        return [self._folder / file for file in self._files.of(fidelity)]

    def fidelity_of(self, file: Path) -> str:
        """The fidelity file, a path in the graph's folder, is written at; empty when the graph placed it at none."""
        placed = self._placed.get(file)
        return self._files.fidelity_of(placed) if placed is not None else ""
