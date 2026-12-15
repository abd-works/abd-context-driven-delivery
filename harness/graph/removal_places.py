"""RemovalPlaces. Where a removed node was written in each format besides its own, as its removal's change keeps it.

A removal takes the node off the knowledge graph, so a format that writes the removal after, right after the edit is
answered or later through ``graph.synch``, cannot ask the node where it was written. The change keeps it instead
(``NodeChange.written_at``), read while the node was still on the graph, in three kinds of place, each written its own
way (*RemovalWritten*): what each drawing drew of it, the code files that declared it, and the file that wrote its own
lines besides the file its tools named, such as the card a model document gives a class code declares. A rename's
change keeps what each drawing drew too, and a change of either keeps what each other drawing its practice keeps draws of
it, such as a story map's thin slice, which the practice writes the edit in itself."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from harness.process.whole_path import whole_path

# The names a change kept the Claude artifact format by before CDR 0006 made the whiteboard and the design canvas one
# format, read as the format is named now, so a change logged before the rename is written by it (issue #226).
CLAUDE_ARTIFACT = "claude_artifact"
NAMED_BEFORE_CLAUDE_ARTIFACT = frozenset({"whiteboard", "claude_design"})


def format_named_now(format: str) -> str:
    """format as it is named now: the Claude artifact for a name it had before CDR 0006, any other as it is."""
    return CLAUDE_ARTIFACT if format in NAMED_BEFORE_CLAUDE_ARTIFACT else format


@dataclass(frozen=True)
class RemovalPlaces:
    """Where a removed node was written besides its own file, each path from the project's root, by format: what each
    drawing drew before the removal (``DrawnBefore.said``), each code format's files that declared it, and each other
    format's file that wrote its own lines, its card; and what each other drawing the node's practice names draws before
    the edit, by the drawing's name and its format, such as the thin slice beside a story map
    (``PersistentNode.other_drawings_before``)."""

    drawings: dict[str, dict[str, Any]] = field(default_factory=dict)
    code: dict[str, list[str]] = field(default_factory=dict)
    cards: dict[str, str] = field(default_factory=dict)
    other_drawings: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)

    @classmethod
    def of(cls, root: Path, *, drawings: dict[str, Any], code: dict[str, list[Path]], cards: dict[str, Path], other_drawings: dict[str, dict[str, Any]] | None = None) -> RemovalPlaces:
        """The places of a node about to be removed, from what each drawing drew of it (*DrawnBefore*), each code
        format's files that declare it and each other format's file that writes its own lines, by format, each path
        made one from root; and what each other drawing its practice names drew (other_drawings, *DrawnBefore* by the
        drawing's name and its format)."""
        return cls(
            {format: before.said() for format, before in drawings.items()},
            {format: [_relative(file, root) for file in files] for format, files in code.items() if files},
            {format: _relative(file, root) for format, file in cards.items()},
            {name: {format: before.said() for format, before in drawn.items()} for name, drawn in (other_drawings or {}).items() if drawn},
        )

    def __bool__(self) -> bool:
        return bool(self.drawings or self.code or self.cards or self.other_drawings)

    def other_drawing(self, name: str, format: str) -> dict[str, Any] | None:
        """What the other drawing name, in format, drew before the edit (*DrawnBefore* ``said``); none when the change
        kept nothing of it."""
        return self.other_drawings.get(name, {}).get(format)

    def said(self) -> dict[str, Any]:
        """These places as a change keeps them in the log, each kind of place it holds."""
        kinds = (("drawings", self.drawings), ("code", self.code), ("cards", self.cards), ("other_drawings", self.other_drawings))
        return {name: held for name, held in kinds if held}

    @classmethod
    def from_said(cls, said: dict[str, Any]) -> RemovalPlaces:
        """The places a change kept in the log (``said``), each drawing by its format's name now (``format_named_now``)."""
        return cls(
            {format_named_now(str(format)): dict(drawn) for format, drawn in said.get("drawings", {}).items()},
            {str(format): [str(file) for file in files] for format, files in said.get("code", {}).items()},
            {str(format): str(card) for format, card in said.get("cards", {}).items()},
            {str(name): {format_named_now(str(format)): dict(drawn) for format, drawn in kept.items()} for name, kept in said.get("other_drawings", {}).items()},
        )


def _relative(path: Path, root: Path) -> str:
    return whole_path(path).relative_to(whole_path(root)).as_posix()
