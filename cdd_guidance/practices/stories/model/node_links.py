"""NodeLinks. Where an epic or a story of a story map drawn from the knowledge graph links: the places its node there
gives it, carried on the part itself, so every format that draws the map, in the server or in a worker process, reads
its links from the part and never looks for a file."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

from harness.guidance.link_target import LinkTarget


class NodeLinks:
    """The links a part's node gives it: its entry in the story map it was read from (``entry``), a story's own file,
    or the heading that names it in a file holding others, else its story test in code (``file``), and each screen the
    story is shown on with the prototype that screen is kept in (``screens``). A part no node made has none.

    ``file`` is given as it is, or as what looks for it, asked once a drawing or a page first reads it: looked for as a map
    was made, the files of 740 stories this repository's graph had not read took one second of each map, and an edit,
    which reads none of them, makes the map twice."""

    def __init__(self, entry: Optional[LinkTarget] = None, file: Union[LinkTarget, Callable[[], Optional[LinkTarget]], None] = None, screens: Tuple[Tuple[str, Path], ...] = ()) -> None:
        self.entry = entry
        self.screens = screens
        self._file = file

    @property
    def file(self) -> Optional[LinkTarget]:
        if callable(self._file):
            self._file = self._file()
        return self._file

    def with_entry(self, entry: Optional[LinkTarget]) -> "NodeLinks":
        """These links with entry in place of theirs, the file still looked for when it is."""
        return type(self)(entry, self._file, self.screens)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, NodeLinks) and (self.entry, self.file, self.screens) == (other.entry, other.file, other.screens)

    def __hash__(self) -> int:
        return hash((self.entry, self.file, self.screens))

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
