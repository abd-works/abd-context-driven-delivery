"""RemovalPlaces. Where a removed node was written in each format besides its own, as its removal's change keeps it.

A removal takes the node off the knowledge graph, so a format that writes the removal after, right after the edit is
answered or later through ``graph.synch``, cannot ask the node where it was written. The change keeps it instead
(``NodeChange.written_at``), read while the node was still on the graph, in three kinds of place, each written its own
way (*RemovalWritten*): what each drawing drew of it, the code files that declared it, and the file that wrote its own
lines besides the file its tools named, such as the card a model document gives a class code declares."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class RemovalPlaces:
    """Where a removed node was written besides its own file, each path from the project's root, by format: what each
    drawing drew before the removal (``DrawnBefore.said``), each code format's files that declared it, and each other
    format's file that wrote its own lines, its card."""

    drawings: dict[str, dict[str, Any]] = field(default_factory=dict)
    code: dict[str, list[str]] = field(default_factory=dict)
    cards: dict[str, str] = field(default_factory=dict)

    @classmethod
    def of(cls, root: Path, *, drawings: dict[str, Any], code: dict[str, list[Path]], cards: dict[str, Path]) -> RemovalPlaces:
        """The places of a node about to be removed, from what each drawing drew of it (*DrawnBefore*), each code
        format's files that declare it and each other format's file that writes its own lines, by format, each path
        made one from root."""
        return cls(
            {format: before.said() for format, before in drawings.items()},
            {format: [_relative(file, root) for file in files] for format, files in code.items() if files},
            {format: _relative(file, root) for format, file in cards.items()},
        )

    def __bool__(self) -> bool:
        return bool(self.drawings or self.code or self.cards)

    def said(self) -> dict[str, Any]:
        """These places as a change keeps them in the log, each kind of place it holds."""
        return {name: held for name, held in (("drawings", self.drawings), ("code", self.code), ("cards", self.cards)) if held}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> RemovalPlaces:
        """The places a change kept in the log (``said``)."""
        return cls(
            {str(format): dict(drawn) for format, drawn in said.get("drawings", {}).items()},
            {str(format): [str(file) for file in files] for format, files in said.get("code", {}).items()},
            {str(format): str(card) for format, card in said.get("cards", {}).items()},
        )


def _relative(path: Path, root: Path) -> str:
    return Path(path).resolve().relative_to(root.resolve()).as_posix()
