"""JsonParts - a JSON document written to a file a part at a time, never held as one text; JsonPartsRead - one read
back a part at a time, never decoded in one call."""

from __future__ import annotations

import codecs
import itertools
import json
import re
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, TextIO

from harness.process.file_swap import FileSwap

# The separators every graph file is written with: no spaces, as ``json.dumps(..., separators=(",", ":"))`` writes it.
_SEPARATORS = (",", ":")
# What starts each part written on its own inside an object or array: a line of its own, so a diff of two saves of a
# graph shows only the records that changed, where a graph written as one line shows the whole file changed.
_RECORD_START = "\n"
# How much text the file gathers before it writes to disk.
_BUFFER_BYTES = 1 << 20
# How much text a read decodes from its bytes, or takes from its text, at once: a few milliseconds of the interpreter.
_PIECE = 1 << 20
# The decoder that decodes each part a read takes whole.
_DECODER = json.JSONDecoder()
# The white space JSON allows between its tokens, as characters and as a run of them.
_WHITE_SPACE = " \t\n\r"
_SPACE = re.compile(r"[ \t\n\r]*")
# Where a read hands the items of an array on instead of keeping them (``JsonPartsRead`` sinks): given the keys down to
# an object's array, and the objects being read from the document's own down to the one holding it, as far as each is
# read, what takes each item as it is read; none keeps the items in the array.
Sinks = Callable[[tuple[str, ...], list[dict]], Callable[[Any], None] | None]


class JsonParts:
    """A JSON document written to a file a part at a time: each object and array down to depth levels is written key by
    key and item by item, and each part below them is encoded on its own. A graph of hundreds of megabytes is written
    this way because ``json.dumps`` makes its whole text as one string and writing that string makes a second, encoded
    copy, beside the graph and its document already in memory: a build of a big graph so ran out of memory
    (card 06ab4d2fc3ae). The file holds the text ``json.dumps`` writes with compact separators, but that each part written
    on its own starts a line of its own, so a record of the graph is one line of the file and a diff of two saves shows
    only the records that changed (the person, 2026-12-16).

    A part encodes in microseconds, so the interpreter changes threads between parts as it does between any two lines of
    Python, where ``json.dumps`` of a whole graph is one call into C that holds it for every thread of the process until
    it ends: the cdd server's own save of a 223 MB graph held every call for seconds (#217). The write goes through the
    turns ``through`` gives it after each part, which a run in the background pauses in (``BackgroundRuns.through``)."""

    def __init__(self, document: Any, depth: int, through: Callable[[Iterable[int]], Iterable[int]] = iter) -> None:
        self._document = document
        self._depth = depth
        self._turns = iter(through(itertools.count()))

    def written_at(self, file: str | Path) -> Path:
        """Write the document as the whole of file, making its folder when there is none; the file written."""
        path = Path(file)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="", buffering=_BUFFER_BYTES) as out:
            self.written_to(out)
        return path

    def swapped_in_at(self, file: Path) -> Path:
        """Write the document as the whole of file, written beside it and swapped in, so a reader, such as another
        cdd server opening a saved graph, never meets half of it (*FileSwap*); the file written."""
        FileSwap(file).write_through(self.written_to, _BUFFER_BYTES)
        return file

    def written_to(self, out: TextIO) -> None:
        """Write the document to out, a part at a time: no single write holds more than one part below depth."""
        self._write(self._document, out, self._depth)

    def _write(self, value: Any, out: TextIO, depth: int) -> None:
        if depth > 0 and isinstance(value, dict):
            out.write("{")
            for index, (key, item) in enumerate(value.items()):
                if index:
                    out.write(",")
                if not self._opens(item, depth - 1):
                    out.write(_RECORD_START)
                # A key is written as json.dumps writes it, whatever its type: the text before the value of {key: 0}.
                out.write(json.dumps({key: 0}, separators=_SEPARATORS)[1:-2])
                self._write(item, out, depth - 1)
            out.write("}")
        elif depth > 0 and isinstance(value, (list, tuple)):
            out.write("[")
            for index, item in enumerate(value):
                if index:
                    out.write(",")
                if not self._opens(item, depth - 1):
                    out.write(_RECORD_START)
                self._write(item, out, depth - 1)
            out.write("]")
        else:
            out.write(json.dumps(value, separators=_SEPARATORS))
            next(self._turns)

    def _opens(self, value: Any, depth: int) -> bool:
        """Whether value is written as an object or array opened part by part, rather than as one part."""
        return depth > 0 and isinstance(value, (dict, list, tuple))


class JsonPartsRead:
    """A JSON document read a part at a time, as ``JsonParts`` writes one: each object and array down to depth levels is
    read key by key and item by item, and each part below them is decoded on its own, from text taken a piece at a time.
    ``json.loads`` decodes a whole document in one call into C, which holds the interpreter every thread of the process
    shares until it ends: a graph of 214 MB held it for seconds, and every call of the cdd server waited behind it
    (#210). A part decodes in microseconds, so the interpreter changes threads between parts as it does between any
    two lines of Python, and the read goes through the turns ``through`` gives it after each part, which a run in the
    background pauses in (``BackgroundRuns.through``). It holds what ``json.loads`` holds, and refuses with ``ValueError``
    what ``json.loads`` refuses.

    With sinks, the items of an array of an object that sinks names are handed on as each is read, and the array is
    answered empty: a saved graph's records are each made into the node or edge they keep as they are read, so the read
    never holds the whole file's records, 1 GB at a server's start (card b9425cd866d9)."""

    def __init__(self, pieces: Iterable[str], depth: int, through: Callable[[Iterable[int]], Iterable[int]] = iter, sinks: Sinks | None = None) -> None:
        self._pieces = iter(pieces)
        self._depth = depth
        self._turns = iter(through(itertools.count()))
        self._sinks = sinks
        # The text taken so far and not yet read, and where the read is in it.
        self._text = ""
        self._at = 0
        self._ended = False

    @classmethod
    def of_text(cls, text: str, depth: int, through: Callable[[Iterable[int]], Iterable[int]] = iter, piece: int = _PIECE, sinks: Sinks | None = None) -> "JsonPartsRead":
        """The document text holds, taken a piece of piece characters at a time."""
        return cls((text[start:start + piece] for start in range(0, len(text), piece)), depth, through, sinks)

    @classmethod
    def of_bytes(cls, data: bytes, depth: int, through: Callable[[Iterable[int]], Iterable[int]] = iter, piece: int = _PIECE, sinks: Sinks | None = None) -> "JsonPartsRead":
        """The document data holds as UTF-8, with or without a byte order mark, decoded a piece of piece bytes at a time."""
        return cls(_decoded(data, piece), depth, through, sinks)

    @classmethod
    def of_file(cls, path: Path, depth: int, through: Callable[[Iterable[int]], Iterable[int]] = iter, piece: int = _PIECE, sinks: Sinks | None = None) -> "JsonPartsRead":
        """The document the file at path holds as UTF-8, with or without a byte order mark, read and decoded a piece of
        piece bytes at a time, so its bytes are never held whole; the file is let go of once the document is read."""
        return cls(_read_from(path, piece), depth, through, sinks)

    def document(self) -> Any:
        """The whole document; ``ValueError`` when it is not one JSON value with nothing after it. The file read from, if
        any, is let go of once it is read, or fails to be."""
        try:
            value = self._value(self._depth, (), [])
            if self._has_more():
                raise json.JSONDecodeError("Extra data", self._text, self._at)
            return value
        finally:
            closed = getattr(self._pieces, "close", None)
            if closed is not None:
                closed()

    def _value(self, depth: int, path: tuple[str, ...] | None, within: list[dict]) -> Any:
        """The value at the read's place; path is the keys down to it through objects alone, none under an array."""
        if not self._has_more():
            raise json.JSONDecodeError("Expecting value", self._text, self._at)
        opening = self._text[self._at]
        if depth > 0 and opening == "{":
            return self._object(depth, path, within)
        if depth > 0 and opening == "[":
            sink = self._sinks(path, within) if self._sinks is not None and path is not None else None
            return self._array(depth, sink)
        return self._part()

    def _object(self, depth: int, path: tuple[str, ...] | None, within: list[dict]) -> dict:
        self._at += 1
        found: dict = {}
        if self._closes("}"):
            return found
        holders = [*within, found]
        while True:
            if not self._has_more() or self._text[self._at] != '"':
                raise json.JSONDecodeError("Expecting property name enclosed in double quotes", self._text, self._at)
            key = self._part()
            self._expect(":")
            found[key] = self._value(depth - 1, None if path is None else (*path, key), holders)
            if self._closes("}"):
                return found
            self._expect(",")

    def _array(self, depth: int, sink: Callable[[Any], None] | None = None) -> list:
        """The array at the read's place; with sink, each item is handed to it as it is read, and the array answered
        empty."""
        self._at += 1
        found: list = []
        kept = found.append if sink is None else sink
        if self._closes("]"):
            return found
        while True:
            if depth == 1 and self._parts_until_closed(kept):
                return found
            kept(self._value(depth - 1, None, []))
            if self._closes("]"):
                return found
            self._expect(",")

    def _parts_until_closed(self, kept: Callable[[Any], None]) -> bool:
        """Read the items of an array that are each decoded whole, handing each to kept, while the text holds each one whole and
        followed by its comma or by the array's closing bracket, in one loop: a saved graph's 500,000 records went
        through four calls each, a third of opening it (card 2f5349326f11). White space around an item, as
        ``json.dumps`` writes with its own separators or indented, is stepped over in the loop: an item that starts with
        it failed to decode, and a decode error counts the lines of all the text before it, so a graph written with
        spaces took time by the square of its length to read, 2 to 3 s for 8,000 nodes (card b88d468e3b24). True once
        the closing bracket is read; False at anything else, such as an item the text taken ends inside, which
        ``_array`` reads its own way from where this loop stopped."""
        decode = _DECODER.raw_decode
        space = _SPACE.match
        text, at = self._text, self._at
        length = len(text)
        while True:
            if at < length and text[at] in _WHITE_SPACE:
                at = space(text, at).end()
            if at >= length:
                break
            try:
                value, end = decode(text, at)
            except json.JSONDecodeError:
                break
            if end < length and text[end] in _WHITE_SPACE:
                end = space(text, end).end()
            if end >= length or text[end] not in ",]":
                break
            kept(value)
            next(self._turns)
            at = end + 1
            if text[end] == "]":
                self._at = at
                return True
        self._at = at
        return False

    def _closes(self, closing: str) -> bool:
        """Whether the next token is closing, read past it when it is."""
        if self._has_more() and self._text[self._at] == closing:
            self._at += 1
            return True
        return False

    def _expect(self, token: str) -> None:
        if not self._has_more() or self._text[self._at] != token:
            raise json.JSONDecodeError(f"Expecting {token!r} delimiter", self._text, self._at)
        self._at += 1

    def _part(self) -> Any:
        """The value at the read's place, decoded whole, taking more text while what is taken ends inside it: a value
        is followed by a delimiter in every document but at its end, so one that reaches the end of the text taken may
        be cut, as a number is."""
        while True:
            try:
                value, end = _DECODER.raw_decode(self._text, self._at)
            except json.JSONDecodeError:
                if self._took_more():
                    continue
                raise
            if end < len(self._text) or not self._took_more():
                self._at = end
                next(self._turns)
                return value

    def _has_more(self) -> bool:
        """Whether a token follows, past any white space, taking more text when the text taken ends first."""
        while True:
            self._at = _SPACE.match(self._text, self._at).end()
            if self._at < len(self._text):
                return True
            if not self._took_more():
                return False

    def _took_more(self) -> bool:
        """Take more text after what is left to read, at least as much as is left, so a part that will not decode takes
        the rest of a big text in a few doublings rather than one piece at a time; False when the text has ended."""
        left = self._text[self._at:]
        taken: list[str] = []
        size = 0
        while not self._ended and (not taken or size < len(left)):
            piece = next(self._pieces, None)
            if piece is None:
                self._ended = True
            else:
                taken.append(piece)
                size += len(piece)
        if not taken:
            return False
        self._text = left + "".join(taken)
        self._at = 0
        return True


def _decoded(data: bytes, piece: int) -> Iterator[str]:
    """data's UTF-8 text a piece at a time, a character cut between two pieces decoded whole, a byte order mark left out."""
    decoder = codecs.getincrementaldecoder("utf-8-sig")()
    view = memoryview(data)
    for start in range(0, len(data), piece):
        yield decoder.decode(view[start:start + piece], final=False)
    yield decoder.decode(b"", final=True)


def _read_from(path: Path, piece: int) -> Iterator[str]:
    """The UTF-8 text of the file at path a piece at a time, read from disk a piece of piece bytes at a time, a character
    cut between two pieces decoded whole, a byte order mark left out; the file is closed once it is read, or the read is
    closed before."""
    decoder = codecs.getincrementaldecoder("utf-8-sig")()
    with open(path, "rb") as file:
        while True:
            data = file.read(piece)
            if not data:
                break
            yield decoder.decode(data, final=False)
    yield decoder.decode(b"", final=True)
