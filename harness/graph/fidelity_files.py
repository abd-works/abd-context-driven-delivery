"""FidelityFiles: which files one practice's fidelity is written in, answered from the nodes the knowledge graph read
from each file, never from a folder search or a declared pattern."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.file_node import FILE_NODE_TYPE

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading


class FidelityFiles:
    """The files one practice's nodes were read from, each at the fidelity it is written at: the highest fidelity of the
    practice that a node written in it shows (``PracticeReading.fidelities_shown``). A model document and a code file
    whose classes have no bodies are at the model fidelity; a code file with a body is at the code fidelity. A file the
    practice read no node from is at none. Each file is named as the graph names it, from the graph's folder. Worked
    out once, from the nodes the practice holds when it is made, so a reader asking about many files reads the nodes
    once."""

    def __init__(self, reading: PracticeReading) -> None:
        self._order = [fidelity.name for fidelity in reading.practice.fidelities]
        self._nodes_by_file: dict[str, list[Node]] = {}
        self._fidelity_by_file: dict[str, str] = {}
        for node in reading.in_graph.nodes():
            if node.type == FILE_NODE_TYPE:
                continue
            for file, fidelity in reading.fidelities_shown(node).items():
                self._nodes_by_file.setdefault(file, []).append(node)
                self._raise_to(file, fidelity)

    @property
    def placed(self) -> list[str]:
        """Every file placed at a fidelity, sorted."""
        return sorted(self._fidelity_by_file)

    def of(self, fidelity: str) -> list[str]:
        """The files written at fidelity, sorted."""
        return sorted(file for file, written_at in self._fidelity_by_file.items() if written_at == fidelity)

    def fidelity_of(self, file: str) -> str:
        """The fidelity file is written at; empty when the practice read no node from it."""
        return self._fidelity_by_file.get(file, "")

    def nodes_of(self, fidelity: str) -> list[Node]:
        """The nodes read from the files written at fidelity."""
        return [node for file in self.of(fidelity) for node in self._nodes_by_file[file]]

    def _raise_to(self, file: str, fidelity: str) -> None:
        """Hold file at fidelity when that is higher, in the practice's order, than the fidelity it holds it at."""
        if fidelity not in self._order:
            return
        held = self._fidelity_by_file.get(file, "")
        if not held or self._order.index(fidelity) > self._order.index(held):
            self._fidelity_by_file[file] = fidelity

