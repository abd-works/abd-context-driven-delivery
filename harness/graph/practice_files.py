"""PracticeFiles: the files one practice is written in, each at the fidelity it is written at, answered from the nodes the
knowledge graph read from each file, never from a folder search or a declared pattern."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Iterator

from harness.graph.file_node import FILE_NODE_TYPE

if TYPE_CHECKING:
    from harness.graph.practice_reading import PracticeReading


class PracticeFiles:
    """The files one practice's nodes were read from, each at the fidelity it is written at: the highest fidelity of the
    practice that a node written in it shows (``PracticeReading.fidelities_shown``). A model document and a code file
    whose classes have no bodies are at the model fidelity; a code file with a body is at the code fidelity. Each file is
    a path in the checkout: the practice's nodes name their files from the folder it is read from, such as Stories from
    a project's ``.context``, which may lie below the graph's own, so each is joined to that folder.

    A file the practice read no node from is at none. That happens when the practice's reading does not read it into
    nodes, such as a drawing of a story map beside the markdown map it reads, or when the graph has not read it yet; such
    a file is not the graph's to decide, and a session still finds it by the pattern its fidelity declares, unless the
    reading says it holds none of the practice's model (``holds_none_of``). Worked out once, from the nodes the practice
    holds when it is made, so a reader asking about many files reads the nodes once."""

    def __init__(self, reading: PracticeReading) -> None:
        self._reading = reading
        self._order = [fidelity.name for fidelity in reading.practice.fidelities]
        self._fidelity_by_file: dict[Path, str] = {}
        if reading.graph is None or reading.in_graph is None:
            return
        folder = Path(reading.in_graph.source_root or reading.graph.folder)
        for node in reading.in_graph.nodes():
            if node.type == FILE_NODE_TYPE:
                continue
            for file, fidelity in reading.fidelities_shown(node).items():
                self._raise_to(folder / file, fidelity)

    def __iter__(self) -> Iterator[Path]:
        """Every file placed at a fidelity, sorted."""
        return iter(sorted(self._fidelity_by_file, key=Path.as_posix))

    def __contains__(self, file: Path) -> bool:
        """Whether the graph placed file, a path in the checkout, at a fidelity of the practice."""
        return file in self._fidelity_by_file

    def at(self, fidelity: str) -> list[Path]:
        """The files written at fidelity, sorted: what ``FidelityGuidance.files`` answers."""
        return sorted((file for file, written_at in self._fidelity_by_file.items() if written_at == fidelity), key=Path.as_posix)

    def fidelity_of(self, file: Path) -> str:
        """The fidelity file, a path in the checkout, is written at; empty when the practice read no node from it."""
        return self._fidelity_by_file.get(file, "")

    def holds_none_of(self, file: Path) -> bool:
        """Whether file, a path in the checkout the graph placed at no fidelity, holds none of the practice's model, as
        its reading reads it (``PracticeReading.holds_none_of_its_model``): no fidelity of the practice lists or holds it."""
        return file not in self._fidelity_by_file and self._reading.holds_none_of_its_model(file)

    def _raise_to(self, file: Path, fidelity: str) -> None:
        """Hold file at fidelity when that is higher, in the practice's order, than the fidelity it holds it at."""
        higher = higher_fidelity(self._order, self._fidelity_by_file.get(file, ""), fidelity)
        if higher:
            self._fidelity_by_file[file] = higher


def higher_fidelity(order: list[str], held: str, fidelity: str) -> str:
    """The higher of held and fidelity in order, a practice's fidelities first to last: held when fidelity is none of
    them, and empty when neither is."""
    if fidelity not in order:
        return held
    return fidelity if not held or order.index(fidelity) > order.index(held) else held
