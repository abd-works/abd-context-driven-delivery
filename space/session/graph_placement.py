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
    of the practice is written at (``FidelityFiles``), each named as a path in the folder the practice is read from. The graph decides the
    fidelity of every file it placed. A file it placed at none, because the practice's reading does not read it into
    nodes, such as a drawing of a story map beside the markdown map it reads, or because the graph has not read it yet,
    is not the graph's to decide: a fidelity's file list still finds it by the pattern the fidelity declares, unless the
    practice's reading says the file holds none of its model (``PracticeReading.holds_none_of_its_model``). A practice
    whose files are placed by what they hold (``PracticeReading.places_files_by_content``) has each placed file listed
    at its fidelity whatever the fidelity's declared paths call it."""

    def __init__(self, graph: Graph, practice: PracticeGuidance) -> None:
        # A practice's nodes name their files from the folder it reads from, such as Stories from a project's .context,
        # which may lie below the graph's own.
        folder = Path(practice.reading.in_graph.source_root or graph.folder)
        self._reading = practice.reading
        self._files = self._reading.fidelity_files
        self._folder = folder
        self._placed = {folder / file: file for file in self._files.placed}

    def places(self, file: Path) -> bool:
        """Whether the graph placed file, a path in the checkout, at a fidelity of the practice."""
        return file in self._placed

    def placed_at(self, fidelity: str) -> list[Path]:
        """The files written at fidelity, each a path in the checkout."""
        return [self._folder / file for file in self._files.of(fidelity)]

    def fidelity_of(self, file: Path) -> str:
        """The fidelity file, a path in the checkout, is written at; empty when the graph placed it at none."""
        placed = self._placed.get(file)
        return self._files.fidelity_of(placed) if placed is not None else ""

    @property
    def by_content(self) -> bool:
        """Whether a placed file is its fidelity's whatever the paths that fidelity declares call it."""
        return self._reading.places_files_by_content

    def holds_none_of(self, file: Path) -> bool:
        """Whether file, a path in the checkout the graph placed at no fidelity, holds none of the practice's model,
        as its reading reads it: no fidelity of the practice lists or holds it."""
        return file not in self._placed and self._reading.holds_none_of_its_model(file)
