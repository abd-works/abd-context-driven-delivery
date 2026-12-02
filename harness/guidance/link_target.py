"""LinkTarget and HeadingTargets: the place in a file a part of a rendered model links to, as the knowledge graph gives
it, which every practice's drawing writes as a link from the folder it is drawn in, and which crosses to a render's
worker process with the model."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from harness.markdown.markdown import MarkdownText


@dataclass(frozen=True)
class LinkTarget:
    """One place a part links to: the file, the anchor of its heading there when the file is markdown and the part has
    one, and the line, counted from 1, the part starts on."""

    path: Path
    anchor: str = ""
    line: int = 1

    def record(self) -> Dict[str, Any]:
        """This place as JSON data: the file's path, its anchor when it has one, and its line."""
        return {"path": self.path.as_posix(), **({"anchor": self.anchor} if self.anchor else {}), "line": self.line}

    @classmethod
    def from_record(cls, record: Dict[str, Any]) -> "LinkTarget":
        return cls(Path(record["path"]), str(record.get("anchor") or ""), int(record.get("line") or 1))


class HeadingTargets:
    """The place of a heading in a markdown file, by its line, with the anchor GitHub and VS Code give it; each file's
    headings are read once, the first time a place in it is asked for."""

    def __init__(self) -> None:
        self._anchors: Dict[Path, Dict[int, str]] = {}

    def at(self, path: Path, line: int) -> LinkTarget:
        """The heading on line of the markdown file at path; a place with no anchor when no heading sits on that line,
        or the file is not there."""
        if path not in self._anchors:
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            self._anchors[path] = {section.start_line: section.anchor for section in MarkdownText(text).sections()}
        return LinkTarget(path, self._anchors[path].get(line, ""), line)
