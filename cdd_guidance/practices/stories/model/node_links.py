"""NodeLinks. Where an epic or a story of a story map drawn from the knowledge graph links: the places its node there
gives it, carried on the part itself, so every format that draws the map, in the server or in a worker process, reads
its links from the part and never looks for a file."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


@dataclass(frozen=True)
class LinkTarget:
    """One place a part links to: the file, the anchor of its heading there when the file is markdown and the part is
    one of several written in it, and the line, counted from 1, that heading or the part's first mention sits on."""

    path: Path
    anchor: str = ""
    line: int = 1

    def record(self) -> Dict[str, Any]:
        """This place as JSON data: the file's path, its anchor when it has one, and its line."""
        return {"path": self.path.as_posix(), **({"anchor": self.anchor} if self.anchor else {}), "line": self.line}

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "LinkTarget":
        return cls(Path(record["path"]), str(record.get("anchor") or ""), int(record.get("line") or 1))


@dataclass(frozen=True)
class NodeLinks:
    """The links a part's node gives it: its entry in the story map it was read from (``entry``), a story's own file,
    or the heading that names it in a file holding others, else its story test in code (``file``), and each screen the
    story is shown on with the prototype that screen is kept in (``screens``). A part no node made has none."""

    entry: Optional[LinkTarget] = None
    file: Optional[LinkTarget] = None
    screens: Tuple[Tuple[str, Path], ...] = ()

    def record(self) -> Dict[str, Any]:
        """These links as JSON data, each one held and no other."""
        record: Dict[str, Any] = {}
        if self.entry is not None:
            record["entry"] = self.entry.record()
        if self.file is not None:
            record["file"] = self.file.record()
        if self.screens:
            record["screens"] = [{"name": name, "path": path.as_posix()} for name, path in self.screens]
        return record

    @classmethod
    def from_record(cls, record: Optional[Dict[str, Any]]) -> "NodeLinks":
        """The links record holds; none for no record."""
        if not record:
            return cls()
        screens: List[Dict[str, str]] = list(record.get("screens") or [])
        return cls(
            LinkTarget.from_record(record["entry"]) if record.get("entry") else None,
            LinkTarget.from_record(record["file"]) if record.get("file") else None,
            tuple((screen["name"], Path(screen["path"])) for screen in screens),
        )
