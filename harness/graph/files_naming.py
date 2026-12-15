"""FilesNaming. The files whose text gives a name to something, found by reading their text alone, so a search by name on a
graph opened by names finds what stands in a file the graph has not read."""

from __future__ import annotations

import re
from pathlib import Path

from harness.graph.file_lines import bytes_at, long_path

# How a line that gives a name starts: a class, function or type of code, a heading, or an item of a list, such as a step.
_NAMING_LINE = rb"^[ \t]*(?:(?:(?:export|default|abstract|public|async)[ \t]+)*(?:class|def|function|interface|type|enum|const)[ \t]+|#+[ \t]|[-*+][ \t]|(?:with[ \t]+)?(?:description|describe|context|it)\()"


class FilesNaming:
    """Those of some files whose text gives a name holding text, whatever the case of its letters."""

    def __init__(self, files: list[Path], text: str) -> None:
        self._files = files
        wanted = re.escape(text.strip().encode("utf-8"))
        self._names = re.compile(_NAMING_LINE + rb"[^\r\n]*" + wanted, re.IGNORECASE | re.MULTILINE)
        self._names_it_alone = re.compile(_NAMING_LINE + wanted + rb"\b", re.IGNORECASE | re.MULTILINE)

    @property
    def best_first(self) -> list[Path]:
        """The files that name something text alone, then those that name something holding it."""
        alone, holding = [], []
        for file in self._files:
            held = long_path(file)
            content = bytes_at(file) if held.is_file() else b""
            if self._names_it_alone.search(content):
                alone.append(file)
            elif self._names.search(content):
                holding.append(file)
        return [*alone, *holding]
