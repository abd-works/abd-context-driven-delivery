"""JsonParts - a JSON document written to a file a part at a time, never held as one text."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TextIO

# The separators every graph file is written with: no spaces, as ``json.dumps(..., separators=(",", ":"))`` writes it.
_SEPARATORS = (",", ":")
# How much text the file gathers before it writes to disk.
_BUFFER_BYTES = 1 << 20


class JsonParts:
    """A JSON document written to a file a part at a time: each object and array down to depth levels is written key by
    key and item by item, and each part below them is encoded on its own. A graph of hundreds of megabytes is written
    this way because ``json.dumps`` makes its whole text as one string and writing that string makes a second, encoded
    copy, beside the graph and its document already in memory: a worker answering a big graph so ran out of memory
    (card 06ab4d2fc3ae). The file holds exactly the text ``json.dumps`` writes with compact separators."""

    def __init__(self, document: Any, depth: int) -> None:
        self._document = document
        self._depth = depth

    def written_at(self, file: str | Path) -> Path:
        """Write the document as the whole of file, making its folder when there is none; the file written."""
        path = Path(file)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="", buffering=_BUFFER_BYTES) as out:
            self.written_to(out)
        return path

    def written_to(self, out: TextIO) -> None:
        """Write the document to out, a part at a time: no single write holds more than one part below depth."""
        self._write(self._document, out, self._depth)

    def _write(self, value: Any, out: TextIO, depth: int) -> None:
        if depth > 0 and isinstance(value, dict):
            out.write("{")
            for index, (key, item) in enumerate(value.items()):
                if index:
                    out.write(",")
                # A key is written as json.dumps writes it, whatever its type: the text before the value of {key: 0}.
                out.write(json.dumps({key: 0}, separators=_SEPARATORS)[1:-2])
                self._write(item, out, depth - 1)
            out.write("}")
        elif depth > 0 and isinstance(value, (list, tuple)):
            out.write("[")
            for index, item in enumerate(value):
                if index:
                    out.write(",")
                self._write(item, out, depth - 1)
            out.write("]")
        else:
            out.write(json.dumps(value, separators=_SEPARATORS))
