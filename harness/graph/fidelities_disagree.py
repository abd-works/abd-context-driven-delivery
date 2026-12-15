"""FidelitiesDisagree. The warning a node keeps when its name at one fidelity differs from the folder or file another
fidelity keeps it in: an epic renamed on the story map whose scenario and test folders keep the old name until the
scenarios are generated again, or a module a person named anew on its card by hand, whose folder keeps the old name.
A rename changes a node at its own fidelity only, so the next fidelity's folders are never moved by it; the warning
says where they still are, and is no violation, since generating the next fidelity is the way to bring them in line."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from harness.installation.data_class import data_field

if TYPE_CHECKING:
    from harness.graph.graph import Node

# The fact a node keeps its warnings in, by fidelity: the file or folder that fidelity keeps the node in, from the source
# root, saved with the node's other facts.
FIDELITIES_DISAGREE_FACT = "fidelities_disagree"


class FidelityWarning:
    """One fidelity keeping a node in a file or folder that no longer follows the node's name."""

    def __init__(self, node: Node, fidelity: str, kept_in: str) -> None:
        self._node = node
        self._fidelity = fidelity
        self._kept_in = kept_in

    @property
    @data_field
    def fidelity(self) -> str:
        """The fidelity that keeps the node under its old name, such as `scenarios` or `code`."""
        return self._fidelity

    @property
    @data_field
    def kept_in(self) -> str:
        """The file or folder that fidelity keeps the node in, from the source root."""
        return self._kept_in

    @property
    @data_field
    def message(self) -> str:
        """What the warning tells a person, and what brings the fidelities in line."""
        return f"{self._node.name} is kept in {self._kept_in} at the {self._fidelity} fidelity, which still follows its old name; generate {self._fidelity} to bring it in line"


class FidelitiesDisagree:
    """The fidelities-disagree warnings node keeps (``FIDELITIES_DISAGREE_FACT``). A practice raises one from the path
    link that joins the node to the next fidelity's file or folder, such as the folder a scenarios file sits in or the
    folder a module card describes, never by matching the node's words with a folder's; it clears one when generating
    that fidelity brings the folder in line, and a warning whose file or folder is gone from the source root, moved or
    taken out, is cleared when the warnings are read."""

    def __init__(self, node: Node) -> None:
        self._node = node

    @property
    def warnings(self) -> list[FidelityWarning]:
        """Each fidelity that keeps the node under its old name, by its file or folder still on the source root."""
        held = self._held()
        kept = {fidelity: kept_in for fidelity, kept_in in held.items() if self._is_there(kept_in)}
        if kept != held:
            self._keep(kept)
        return [FidelityWarning(self._node, fidelity, kept_in) for fidelity, kept_in in kept.items()]

    def raised(self, fidelity: str, kept_in: str) -> None:
        """Warn that fidelity keeps the node in kept_in, a file or folder from the source root, under its old name."""
        self._keep({**self._held(), fidelity: str(kept_in).replace("\\", "/").strip("/")})

    def cleared(self, fidelity: str) -> None:
        """Take fidelity's warning off the node, once generating that fidelity brought its file or folder in line."""
        held = self._held()
        if fidelity in held:
            del held[fidelity]
            self._keep(held)

    def _held(self) -> dict[str, str]:
        return dict(self._node.data.get(FIDELITIES_DISAGREE_FACT) or {})

    def _keep(self, held: dict[str, str]) -> None:
        if held:
            self._node.data[FIDELITIES_DISAGREE_FACT] = held
        else:
            self._node.data.pop(FIDELITIES_DISAGREE_FACT, None)

    def _is_there(self, kept_in: str) -> bool:
        practice = self._node.practice
        return practice is None or (Path(practice.reading.in_graph.source_root) / kept_in).exists()
